# -*- coding: utf-8 -*-
"""
make model-card - o model card do @champion, montado com o que o registry sabe
e com a governanca/ficha.yaml (o que so uma pessoa sabe).

Ninguem escreve o model card a mao: os numeros, a receita, o portao, a imagem
e a trilha saem do MLflow e do banco. A cada promocao, ele e gerado de novo.
Vai para governanca/model_card.md e para os artefatos do run da versao.
"""
import json
import os
import sys
from datetime import datetime, timezone

import mlflow
import yaml
from mlflow import MlflowClient

from liga.banco import C, F, R, RAIZ, V
from liga.experimento import MODELO, preparar

DESTINO = os.path.join(RAIZ, "governanca", "model_card.md")
OBRIGATORIAS = {"finalidade": str, "dono": str, "decisao": str, "base_legal": str, "dados_pessoais": dict,
                "retencao_dias": int, "limitacoes": list, "uso_proibido": list}
PESSOAIS = ("id_pessoa", "device_id", "geohash5")


class FichaInvalida(ValueError):
    pass


def ler_ficha():
    caminho = os.path.join(RAIZ, "governanca", "ficha.yaml")
    if not os.path.exists(caminho):
        raise FichaInvalida("o arquivo governanca/ficha.yaml não existe: você o escreve na seção 9.4 do roteiro")
    with open(caminho, encoding="utf-8") as fh:
        try:
            f = yaml.safe_load(fh) or {}
        except yaml.YAMLError as e:
            raise FichaInvalida("a governanca/ficha.yaml não é um YAML válido: %s" % str(e).splitlines()[0])
    for k, tipo in OBRIGATORIAS.items():
        v = f.get(k)
        if not isinstance(v, tipo) or isinstance(v, bool) or (hasattr(v, "__len__") and not len(v)):
            raise FichaInvalida("governanca/ficha.yaml: falta %s (ou está vazio)" % k)
    faltam = [c for c in PESSOAIS if c not in f["dados_pessoais"]]
    if faltam:
        raise FichaInvalida("governanca/ficha.yaml: dados_pessoais não diz o que acontece com %s" % ", ".join(faltam))
    if not 1 <= f["retencao_dias"] <= 365:
        raise FichaInvalida("governanca/ficha.yaml: retencao_dias entre 1 e 365")
    if "art" not in f["base_legal"].lower():
        raise FichaInvalida("governanca/ficha.yaml: a base_legal cita o artigo da LGPD (ex.: art. 7º, IX)")
    return f


def _f(v, casas=3):
    return ("%.*f" % (casas, v)).replace(".", ",")


def _trilha(versao):
    from liga.auditoria import trilha
    t = trilha()
    return t[(t["para"] == str(versao)) | (t["de"] == str(versao))]


def gerar():
    ficha = ler_ficha()
    preparar()
    cliente = MlflowClient()
    mv = cliente.get_model_version_by_alias(MODELO, "champion")
    run = cliente.get_run(mv.run_id)
    tags, metricas, vt = run.data.tags, run.data.metrics, mv.tags
    try:
        receita = mlflow.artifacts.load_dict("runs:/%s/receita.yaml" % mv.run_id)
    except Exception:                                    # noqa: BLE001
        receita = None
    medidas = json.loads(vt["portao_medidas"]) if vt.get("portao_medidas") else {}
    agora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    L = []
    w = L.append
    w("# Model card: %s, versão %s" % (MODELO, mv.version))
    w("")
    w("> Gerado por `make model-card` em %s, a partir do Model Registry, da trilha de auditoria e da "
      "`governanca/ficha.yaml`. Não edite à mão: gere de novo." % agora)
    w("")
    w("## Para que serve")
    w("")
    w(ficha["finalidade"].strip())
    w("")
    w("| | |")
    w("|---|---|")
    w("| **Dono** | %s |" % ficha["dono"])
    if ficha.get("contato"):
        w("| **Contato** | %s |" % ficha["contato"])
    w("| **Quem decide** | %s |" % " ".join(ficha["decisao"].split()))
    w("| **Usos proibidos** | %s |" % "; ".join(ficha["uso_proibido"]))
    w("")
    w("## Como decide")
    w("")
    w("| | |")
    w("|---|---|")
    w("| **Modelo** | %s |" % (receita["modelo"] if receita else vt.get("descricao", "?")))
    w("| **Threshold** | %s (a partir daqui, o pedido vai para a revisão) |" % _f(float(vt.get("threshold", "nan"))))
    if receita:
        ref = (receita.get("threshold") or {}).get("referencia", "validacao")
        w("| **De onde saiu o corte** | %s, para uma fila de %s%% |"
          % ("das notas da semana `%s` (etapa 8)" % tags.get("semana", "?") if ref == "semana"
             else "da validação cruzada", _f(100 * receita["threshold"]["fila"], 0)))
        w("| **Hiperparâmetros** | %s |" % (", ".join("%s=%s" % kv for kv in receita.get("hiperparametros", {}).items())
                                            or "os padrões"))
    w("")
    w("## Desempenho")
    w("")
    w("| Medida | Valor | De onde |")
    w("|---|---|---|")
    if "cv_ap" in metricas:
        w("| AP na validação cruzada | %s | run %s |" % (_f(metricas["cv_ap"]), mv.run_id[:8]))
    if medidas:
        w("| AP no teste | %s | portão (etapa 4) |" % _f(medidas.get("ap", float("nan"))))
        w("| Fila de revisão no teste | %s%% | portão (etapa 4) |" % _f(100 * medidas.get("fila", float("nan")), 1))
        w("| Latência p95 | %s ms | portão (etapa 4) |" % _f(medidas.get("latencia_p95_ms", float("nan")), 0))
        w("| Tamanho | %s MB | portão (etapa 4) |" % _f(medidas.get("tamanho_mb", float("nan")), 1))
    w("")
    w("Portão: **%s** em %s, contra a versão %s.%s" % (
        vt.get("portao", "não passou pelo portão"),
        vt.get("portao_em", "?").replace("T", " ").replace("+00:00", " UTC"), vt.get("portao_contra", "?"),
        (" Motivos: %s." % vt["portao_motivos"]) if vt.get("portao_motivos") else ""))
    w("")
    w("## Dados")
    w("")
    w("| | |")
    w("|---|---|")
    w("| **Treino** | %s pedidos, de %s |" % (tags.get("dados_linhas", "?"), tags.get("dados_periodo", "?")))
    w("| **Impressão digital dos dados** | `%s` |" % tags.get("dados_sha256", "?")[:16])
    w("| **Base legal** | %s |" % ficha["base_legal"])
    w("| **Retenção da ml.producao** | %d dias |" % ficha["retencao_dias"])
    w("")
    w("| Dado pessoal | O que acontece com ele |")
    w("|---|---|")
    for c, uso in ficha["dados_pessoais"].items():
        w("| `%s` | %s |" % (c, " ".join(str(uso).split())))
    w("")
    w("## De onde veio")
    w("")
    w("| | |")
    w("|---|---|")
    w("| **Run** | `%s` |" % mv.run_id)
    w("| **Commit** | `%s` |" % tags.get("git_commit", "?"))
    w("| **Código** | `%s` |" % tags.get("codigo_sha256", "?")[:16])
    w("| **Receita** | `%s` |" % tags.get("receita_sha256", "?")[:16])
    w("| **Bibliotecas** | %s |" % tags.get("bibliotecas", "?"))
    w("| **Imagem** | `%s` (`%s`) |" % (vt.get("imagem", "?"), vt.get("imagem_id", "?")[:19]))
    w("")
    w("## Histórico (trilha de auditoria)")
    w("")
    w("| Quando (UTC) | Quem | Alias | De → para | Por quê |")
    w("|---|---|---|---|---|")
    for _, x in _trilha(mv.version).iterrows():
        w("| %s | %s | @%s | %s → %s | %s |" % (x["quando"].strftime("%Y-%m-%d %H:%M"), x["quem"], x["alias"],
                                               x["de"] or "-", x["para"], x["motivo"]))
    w("")
    w("## Limitações")
    w("")
    for item in ficha["limitacoes"]:
        w("- %s" % " ".join(str(item).split()))
    w("")
    texto = "\n".join(L)
    os.makedirs(os.path.dirname(DESTINO), exist_ok=True)
    with open(DESTINO, "w", encoding="utf-8") as fh:
        fh.write(texto)
    cliente.log_artifact(mv.run_id, DESTINO)
    cliente.set_model_version_tag(MODELO, mv.version, "model_card_em",
                                  datetime.now(timezone.utc).isoformat(timespec="seconds"))
    print("%s✅ model card da versão %s (@champion)%s em governanca/model_card.md e nos artefatos do run %s"
          % (V, mv.version, F, mv.run_id[:8]))
    print("   %s%d linhas; abra no seu editor (ou no MLflow: Models → %s → versão %s → run → Artifacts)%s"
          % (C, len(L), MODELO, mv.version, F))
    return True


if __name__ == "__main__":
    try:
        sys.exit(0 if gerar() else 1)
    except FichaInvalida as e:
        print("%s❌ %s%s" % (R, e, F), file=sys.stderr)
        sys.exit(1)
