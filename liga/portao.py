# -*- coding: utf-8 -*-
"""
make portao - mede o @candidato contra o @champion e aplica as suas regras.

    as regras    treino/portao.yaml   (voce escreve)
    a decisao    treino/portao.py     (voce escreve: decidir(medidas, regras))
    as medidas   este arquivo, nos mesmos pedidos para os dois: o conjunto de teste

A decisao fica gravada na versao do candidato, no Model Registry (tags
portao, portao_motivos, portao_contra, portao_em). O make promover so aceita
um candidato aprovado. Barrado, o comando termina com erro: num pipeline
automatico (etapa 8), e isso que para o caminho ate a producao.
"""
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone

import mlflow
import numpy as np
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from liga.banco import C, F, N, R, RAIZ, V
from liga.dados import dados_de_teste
from liga.experimento import MODELO, preparar
from liga.validacao import medir

REGRAS = {"ap_minimo": (0.3, 0.99), "perda_maxima_de_ap": (0.0, 0.2), "fila_maxima": (0.01, 0.5),
          "latencia_p95_ms": (1, 10000), "tamanho_maximo_mb": (1, 2000)}


class PortaoInvalido(ValueError):
    pass


def ler_regras(caminho="treino/portao.yaml"):
    import yaml
    caminho = os.path.join(RAIZ, caminho)
    if not os.path.exists(caminho):
        raise PortaoInvalido("o arquivo treino/portao.yaml não existe: você o escreve na seção 4.2 do roteiro")
    with open(caminho, encoding="utf-8") as fh:
        try:
            r = yaml.safe_load(fh) or {}
        except yaml.YAMLError as e:
            raise PortaoInvalido("o treino/portao.yaml não é um YAML válido: %s" % str(e).splitlines()[0])
    for nome, (menor, maior) in REGRAS.items():
        valor = r.get(nome)
        if not isinstance(valor, (int, float)) or isinstance(valor, bool):
            raise PortaoInvalido("treino/portao.yaml: falta a regra %s (um número)" % nome)
        if not menor <= valor <= maior:
            raise PortaoInvalido("treino/portao.yaml: %s = %s fora do razoável (entre %s e %s)"
                                 % (nome, valor, menor, maior))
    if not isinstance(r.get("exige_receita"), bool):
        raise PortaoInvalido("treino/portao.yaml: falta a regra exige_receita (true ou false)")
    return r


def _decidir():
    if not os.path.exists(os.path.join(RAIZ, "treino", "portao.py")):
        raise PortaoInvalido("o arquivo treino/portao.py não existe: você o escreve na seção 4.3 do roteiro")
    from treino.portao import decidir
    return decidir


def _alias(cliente, nome):
    try:
        return cliente.get_model_version_by_alias(MODELO, nome)
    except MlflowException:
        return None


def medir_versao(cliente, mv, Xt, yt):
    """As medidas de uma versao no conjunto de teste."""
    with tempfile.TemporaryDirectory() as tmp:
        pasta = mlflow.artifacts.download_artifacts(artifact_uri="models:/%s/%s" % (MODELO, mv.version), dst_path=tmp)
        tamanho = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(pasta) for f in fs) / 1e6
        modelo = mlflow.sklearn.load_model(pasta)
    p = modelo.predict_proba(Xt)[:, 1]
    tempos = []
    for i in np.random.default_rng(0).choice(len(Xt), 60, replace=False):
        inicio = time.perf_counter()
        modelo.predict_proba(Xt.iloc[[i]])
        tempos.append(1000 * (time.perf_counter() - inicio))
    run = cliente.get_run(mv.run_id)
    try:
        mlflow.artifacts.load_dict("runs:/%s/receita.yaml" % mv.run_id)
        tem_receita = True
    except Exception:                                    # noqa: BLE001
        tem_receita = False
    t = float(mv.tags.get("threshold", "nan"))
    return {"ap": medir(yt, p)["ap"], "fila": float((p >= t).mean()), "threshold": t,
            "latencia_p95_ms": float(np.percentile(tempos[10:], 95)), "tamanho_mb": tamanho,
            "tem_receita": tem_receita, "viu_o_teste": "teste" in run.data.params.get("dados.particoes", "")}


def avaliar():
    """Mede, decide e grava. Devolve (aprovado, motivos, medidas), ou None se nao ha o que avaliar."""
    preparar()
    cliente = MlflowClient()
    regras = ler_regras()
    decidir = _decidir()
    cand, camp = _alias(cliente, "candidato"), _alias(cliente, "champion")
    if cand is None:
        raise PortaoInvalido("não há @candidato no registry: rode make treinar")
    print()
    print("%sO portão: versão %s (@candidato) contra a versão %s (@champion)%s"
          % (N, cand.version, camp.version, F))
    if cand.version == camp.version:
        print("   o @candidato já é o @champion: não há o que decidir. Treine outro: make treinar")
        return None
    Xt, yt = dados_de_teste()
    m = medir_versao(cliente, cand, Xt, yt)
    mc = medir_versao(cliente, camp, Xt, yt)
    medidas = {"ap": m["ap"], "ap_campeao": mc["ap"], "fila": m["fila"], "latencia_p95_ms": m["latencia_p95_ms"],
               "tamanho_mb": m["tamanho_mb"], "tem_receita": m["tem_receita"]}
    motivos = list(decidir(dict(medidas), dict(regras)) or [])
    if m["viu_o_teste"]:
        motivos.insert(0, "treinou com o conjunto de teste: a medida do portão não vale para ele")
    print()
    print("  %-22s %12s %12s %14s" % ("", "candidato", "campeão", "regra"))
    def num(x):
        return str(x).replace(".", ",")

    linhas = [("AP no teste", m["ap"], mc["ap"], "≥ %s" % num(regras["ap_minimo"]), "%.3f"),
              ("fila de revisão", 100 * m["fila"], 100 * mc["fila"], "≤ %.0f%%" % (100 * regras["fila_maxima"]), "%.1f%%"),
              ("latência p95 (ms)", m["latencia_p95_ms"], mc["latencia_p95_ms"], "≤ %s" % regras["latencia_p95_ms"], "%.0f"),
              ("tamanho (MB)", m["tamanho_mb"], mc["tamanho_mb"], "≤ %s" % regras["tamanho_maximo_mb"], "%.1f")]
    for nome, a, b, regra, fmt in linhas:
        print("  %-22s %12s %12s %14s" % (nome, (fmt % a).replace(".", ","), (fmt % b).replace(".", ","), regra))
    print("  %-22s %12s %12s %14s" % ("receita no run", "sim" if m["tem_receita"] else "não",
                                      "sim" if mc["tem_receita"] else "não",
                                      "exigida" if regras["exige_receita"] else "-"))
    aprovado = not motivos
    tags = {"portao": "aprovado" if aprovado else "barrado", "portao_motivos": "; ".join(motivos)[:4900],
            "portao_contra": camp.version, "portao_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "portao_medidas": json.dumps({k: (round(v, 6) if isinstance(v, float) else v) for k, v in medidas.items()})}
    for k, v in tags.items():
        cliente.set_model_version_tag(MODELO, cand.version, k, v)
    print()
    if aprovado:
        print("%s✅ APROVADO:%s a versão %s pode virar @champion. Próximo passo: make promover"
              % (V, F, cand.version))
    else:
        print("%s❌ BARRADO:%s a versão %s não vai para produção" % (R, F, cand.version))
        for x in motivos:
            print("   • %s" % x)
    print("   %s(a decisão ficou gravada na versão %s, nas tags portao*)%s" % (C, cand.version, F))
    print()
    return aprovado, motivos, medidas


def _so_a_mensagem(tipo, valor, rastro, _padrao=sys.excepthook):
    if issubclass(tipo, PortaoInvalido):
        print("%s❌ %s%s" % (R, valor, F), file=sys.stderr)
        return
    _padrao(tipo, valor, rastro)


if __name__ == "__main__":
    sys.excepthook = _so_a_mensagem
    r = avaliar()
    sys.exit(0 if r is None or r[0] else 1)
