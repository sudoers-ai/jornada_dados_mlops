# -*- coding: utf-8 -*-
"""
make vigiar - o vigia olha a semana que chegou e, se as suas regras mandarem,
dispara o gatilho.

    1. o relatorio: a fila da semana, o PSI de cada coluna contra o treino e o
       PSI das notas contra as do teste (liga/monitoramento.py)
    2. a decisao: o SEU treino/vigia.py (decidir e avisos), com as regras de
       treino/vigia.yaml
    3. se for para agir, o scripts/vigiar.sh roda o gatilho: make treinar com
       a receita da acao, make portao e, se aprovado, make promover

Cada vigia vira um run no MLflow (experimento `vigia`): quem olhou, o que viu
e o que decidiu. O resultado vai tambem para .fatos/vigia.json.
"""
import json
import os
import sys
import time

import mlflow

from liga.banco import A, C, F, N, R, RAIZ, V
from liga.contrato import BOOLEANAS, CATEGORICAS, NUMERICAS
from liga.experimento import MODELO, preparar

CHAVES = {"ignorar": list, "psi_maximo": (int, float), "fila_minima": (int, float), "fila_maxima": (int, float),
          "acao": str}
AGIR = 3            # o codigo de saida que manda o scripts/vigiar.sh disparar o gatilho


class VigiaInvalido(ValueError):
    pass


def sha_das_regras():
    """O treino/vigia.yaml e o treino/vigia.py juntos: a prova so conta os vigias destas regras."""
    import hashlib
    h = hashlib.sha256()
    for f in ("vigia.yaml", "vigia.py"):
        caminho = os.path.join(RAIZ, "treino", f)
        h.update(open(caminho, "rb").read() if os.path.exists(caminho) else b"")
    return h.hexdigest()


def ler_regras():
    import yaml
    caminho = os.path.join(RAIZ, "treino", "vigia.yaml")
    if not os.path.exists(caminho):
        raise VigiaInvalido("o arquivo treino/vigia.yaml não existe: você o escreve na seção 8.2 do roteiro")
    with open(caminho, encoding="utf-8") as fh:
        r = yaml.safe_load(fh) or {}
    for k, tipo in CHAVES.items():
        if not isinstance(r.get(k), tipo) or isinstance(r.get(k), bool):
            raise VigiaInvalido("treino/vigia.yaml: falta %s (ou o tipo está errado)" % k)
    if not 0 <= r["fila_minima"] < r["fila_maxima"] <= 1:
        raise VigiaInvalido("treino/vigia.yaml: tem que valer 0 ≤ fila_minima < fila_maxima ≤ 1")
    return r


def relatorio():
    """O que a semana mostrou: fila, PSI das colunas e PSI das notas."""
    from liga.dados import dados, dados_de_teste
    from liga.monitoramento import psi
    from liga.semana import semana
    Xs, bruto = semana()
    if Xs is None:
        raise VigiaInvalido("a tabela ml.producao está vazia: rode antes make semana tipo=normal")
    X, _ = dados()
    preparar()
    Xt, _ = dados_de_teste()
    referencia = mlflow.sklearn.load_model("models:/%s@champion" % MODELO).predict_proba(Xt)[:, 1]
    colunas = NUMERICAS + BOOLEANAS + CATEGORICAS
    return {"semana": str(bruto["semana"].iloc[0]), "pedidos": len(Xs),
            "versao": ",".join(sorted(set(bruto["versao"].astype(str)))),
            "fila": float(bruto["revisar"].astype(bool).mean()),
            "psi": {c: round(psi(X[c], Xs[c]), 4) for c in colunas},
            "psi_nota": round(psi(referencia, bruto["probabilidade"]), 4)}


def vigiar():
    regras = ler_regras()
    if not os.path.exists(os.path.join(RAIZ, "treino", "vigia.py")):
        raise VigiaInvalido("o arquivo treino/vigia.py não existe: você o escreve na seção 8.3 do roteiro")
    from treino.vigia import avisos, decidir
    r = relatorio()
    motivos = list(decidir(dict(r), dict(regras)) or [])
    alertas = list(avisos(dict(r), dict(regras)) or [])
    print()
    print("%sO vigia%s %s(a semana '%s': %d pedidos, respondidos pela versão %s)%s"
          % (N, F, C, r["semana"], r["pedidos"], r["versao"], F))
    print("  fila de revisão     %s%%   %s(regras: entre %.0f%% e %.0f%%)%s"
          % (("%.1f" % (100 * r["fila"])).replace(".", ","), C, 100 * regras["fila_minima"],
             100 * regras["fila_maxima"], F))
    print("  PSI das notas       %s" % ("%.2f" % r["psi_nota"]).replace(".", ","))
    print("  colunas com PSI acima de %s:" % str(regras["psi_maximo"]).replace(".", ","))
    altos = sorted(((c, v) for c, v in r["psi"].items() if v > regras["psi_maximo"]), key=lambda cv: -cv[1])
    for c, v in altos:
        print("    %-34s %5s   %s" % (c, ("%.2f" % v).replace(".", ","),
                                      "%s(ignorada: muda com o calendário)%s" % (C, F) if c in regras["ignorar"] else ""))
    if not altos:
        print("    nenhuma")
    for a in alertas:
        print("  %s⚠️  %s%s" % (A, a, F))
    preparar()
    mlflow.set_experiment("vigia")
    with mlflow.start_run(run_name="vigia %s" % r["semana"]):
        mlflow.set_tags({"semana": r["semana"], "decisao": "agir" if motivos else "nada", "versao_no_ar": r["versao"],
                         "motivos": "; ".join(motivos)[:4900], "avisos": "; ".join(alertas)[:4900],
                         "git_commit": os.getenv("GIT_COMMIT", "desconhecido")})
        mlflow.log_metrics({"fila": r["fila"], "psi_nota": r["psi_nota"], "pedidos": r["pedidos"],
                            **{"psi_" + c: v for c, v in r["psi"].items()}})
    historico = os.path.join(RAIZ, ".fatos", "vigia.json")
    linhas = json.load(open(historico, encoding="utf-8")) if os.path.exists(historico) else []
    linhas.append({"quando": time.time(), "relatorio": r, "motivos": motivos, "avisos": alertas, "acao": None,
                   "regras_sha256": sha_das_regras()})
    os.makedirs(os.path.dirname(historico), exist_ok=True)
    with open(historico, "w", encoding="utf-8") as fh:
        json.dump(linhas, fh)
    print()
    if motivos:
        print("%s🔔 AGIR:%s %s" % (R, F, "; ".join(motivos)))
        if not os.path.exists(os.path.join(RAIZ, regras["acao"])):
            print("%s❌ a receita da ação (%s) não existe:%s você a escreve na seção 8.5 do roteiro"
                  % (R, regras["acao"], F))
            return 1
        print("   o gatilho: make treinar receita=%s, make portao e make promover" % regras["acao"])
        return AGIR
    print("%s✅ nada a fazer:%s a fila está dentro das regras" % (V, F))
    return 0


def registrar(treinou, portao, promoveu):
    """O scripts/vigiar.sh conta o que o gatilho fez."""
    historico = os.path.join(RAIZ, ".fatos", "vigia.json")
    linhas = json.load(open(historico, encoding="utf-8"))
    linhas[-1]["acao"] = {"treinou": treinou, "portao": portao, "promoveu": promoveu == "1"}
    with open(historico, "w", encoding="utf-8") as fh:
        json.dump(linhas, fh)


def _so_a_mensagem(tipo, valor, rastro, _padrao=sys.excepthook):
    if issubclass(tipo, VigiaInvalido):
        print("%s❌ %s%s" % (R, valor, F), file=sys.stderr)
        return
    _padrao(tipo, valor, rastro)


if __name__ == "__main__":
    sys.excepthook = _so_a_mensagem
    if sys.argv[1:2] == ["registrar"]:
        registrar(*sys.argv[2:5])
    else:
        sys.exit(vigiar())
