# -*- coding: utf-8 -*-
"""
make erro - onde o modelo erra: por grupo e ao longo do tempo.

Pontua o conjunto de teste com o @champion, junta o rotulo verdadeiro e
quebra o erro do modelo por grupo (quem) e por periodo (quando), para achar
a fatia onde ele mais erra e o periodo em que piora.

    python -m liga.segmentos     (no container jupyter; o make erro cuida disso)

Le as regras de monitoramento/grupos.yaml e a conta de monitoramento/erro.py
(os dois voce escreve na etapa 12). Grava o relatorio em monitoramento/erro.md
e as contas em .fatos/segmentos.json, para o make conferir e=12.
"""
import hashlib
import json
import os

import mlflow
import pandas as pd
import yaml
from mlflow import MlflowClient

from liga.banco import C, F, N, R, RAIZ, V
from liga.experimento import MODELO, preparar

GRUPOS = os.path.join(RAIZ, "monitoramento", "grupos.yaml")
ERRO = os.path.join(RAIZ, "monitoramento", "erro.py")
RELATORIO = os.path.join(RAIZ, "monitoramento", "erro.md")
FATO = os.path.join(RAIZ, ".fatos", "segmentos.json")
PERIODOS = {"mes": "%Y-%m", "semana": "%Y-sem%W", "dia": "%Y-%m-%d"}
# uma fatia precisa de um minimo de fraudes para entrar no destaque: com poucas
# fraudes, a taxa de fraude que passa e sorte (uma ou duas mudam tudo). E o mesmo
# cuidado do chamado s3 do Senior (fraudes_minimas).
FRAUDES_MINIMAS = 10


class ErroDeConfig(Exception):
    pass


def sha(caminho):
    return hashlib.sha256(open(caminho, "rb").read()).hexdigest()


def ler_regras(caminho=GRUPOS):
    if not os.path.exists(caminho):
        raise ErroDeConfig("o arquivo monitoramento/grupos.yaml não existe: você o escreve na seção 12.2")
    try:
        with open(caminho, encoding="utf-8") as fh:
            r = yaml.safe_load(fh) or {}
    except yaml.YAMLError as e:
        raise ErroDeConfig("monitoramento/grupos.yaml não é um YAML válido: %s" % str(e).split("\n")[0])
    grupos = r.get("grupos")
    if not isinstance(grupos, list) or not grupos:
        raise ErroDeConfig("monitoramento/grupos.yaml: falta a lista `grupos` (as colunas que definem quem)")
    periodo = r.get("periodo")
    if periodo not in PERIODOS:
        raise ErroDeConfig("monitoramento/grupos.yaml: `periodo` tem que ser um de %s" % ", ".join(PERIODOS))
    minimo = r.get("minimo")
    piora = r.get("piora")
    if not isinstance(minimo, int) or minimo < 1:
        raise ErroDeConfig("monitoramento/grupos.yaml: `minimo` tem que ser um inteiro >= 1")
    if not isinstance(piora, (int, float)) or piora <= 1:
        raise ErroDeConfig("monitoramento/grupos.yaml: `piora` tem que ser um número maior que 1")
    return {"grupos": grupos, "periodo": periodo, "minimo": int(minimo), "piora": float(piora)}


def conta():
    """A funcao erro() do aluno."""
    if not os.path.exists(ERRO):
        raise ErroDeConfig("o arquivo monitoramento/erro.py não existe: você o escreve na seção 12.3")
    from monitoramento.erro import erro
    return erro


def _pct(x):
    return ("%.1f%%" % (100 * x)).replace(".", ",")


def _numeros(r):
    """Converte os campos de erro() (que podem vir como tipos do numpy/pandas, se o
    aluno escrever a conta com pandas) para int/float puros, para o JSON e as contas."""
    r = dict(r)
    for k in ("n", "fraudes", "fraude_que_passou", "honesto_revisado", "erros"):
        if k in r:
            r[k] = int(r[k])
    if "taxa" in r:
        r["taxa"] = float(r["taxa"])
    return r


def _passa(r):
    """A fracao das fraudes da fatia que o modelo deixou passar direto: o prejuizo."""
    return (r["fraude_que_passou"] / r["fraudes"]) if r["fraudes"] else 0.0


def medir():
    regras = ler_regras()
    erro = conta()
    from liga.dados import dados_de_teste
    preparar()
    cliente = MlflowClient()
    mv = cliente.get_model_version_by_alias(MODELO, "champion")
    threshold = float(mv.tags["threshold"])
    modelo = mlflow.sklearn.load_model("models:/%s/%s" % (MODELO, mv.version))
    X, y = dados_de_teste()
    faltam = [c for c in regras["grupos"] if c not in X.columns]
    if faltam:
        raise ErroDeConfig("monitoramento/grupos.yaml: a coluna %s não existe nos pedidos" % ", ".join(faltam))
    base = pd.DataFrame({"y": list(y)})
    base["revisar"] = modelo.predict_proba(X)[:, 1] >= threshold
    base["periodo"] = pd.to_datetime(X["dt_venda"]).dt.strftime(PERIODOS[regras["periodo"]])
    for c in regras["grupos"]:
        base[c] = X[c].astype(object).where(X[c].notna(), "(sem valor)").astype(str)

    def fatia(df):
        return _numeros(erro(df["y"], df["revisar"]))

    geral = fatia(base)
    geral_passa = _passa(geral)
    por_periodo = {p: fatia(d) for p, d in base.groupby("periodo")}
    por_grupo, piores = {}, []
    for c in regras["grupos"]:
        por_grupo[c] = {}
        for (valor, periodo), d in base.groupby([c, "periodo"]):
            r = fatia(d)
            por_grupo[c].setdefault(str(valor), {})[periodo] = r
            # a pior fatia e a que deixa passar a maior fracao das suas fraudes (o prejuizo);
            # o atrito (honestos revisados) fica a parte, nas colunas do relatorio.
            if (r["n"] >= regras["minimo"] and r["fraudes"] >= FRAUDES_MINIMAS and geral_passa > 0
                    and _passa(r) >= regras["piora"] * geral_passa):
                piores.append({"grupo": c, "valor": str(valor), "periodo": periodo, "n": r["n"],
                               "fraudes": r["fraudes"], "fraude_que_passou": r["fraude_que_passou"],
                               "honesto_revisado": r["honesto_revisado"], "passa": _passa(r)})
    piores.sort(key=lambda x: -x["passa"])
    return regras, {"champion": str(mv.version), "grupos_sha256": sha(GRUPOS), "geral": geral,
                    "por_periodo": por_periodo, "por_grupo": por_grupo, "piores": piores}


def escrever(regras, res):
    os.makedirs(os.path.dirname(FATO), exist_ok=True)
    with open(FATO, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False)
    linhas = ["# Onde o modelo erra", ""]
    g = res["geral"]
    passa = _passa(g)
    honestos = g["n"] - g["fraudes"]
    atrito = (g["honesto_revisado"] / honestos) if honestos else 0.0
    linhas.append("@champion: versão %s · conjunto de teste · %d pedidos" % (res["champion"], g["n"]))
    linhas.append("")
    linhas.append("Fraude que passa direto (o prejuízo): **%s** das %d fraudes."
                  % (_pct(passa), g["fraudes"]))
    linhas.append("")
    linhas.append("Atrito (à parte): %s dos %d honestos foram mandados para revisão (%d pedidos)."
                  % (_pct(atrito), honestos, g["honesto_revisado"]))
    linhas += ["", "## Ao longo do tempo (%s)" % regras["periodo"], "",
               "| período | pedidos | fraudes | fraude que passa | honestos revisados |",
               "|---|---|---|---|---|"]
    for p in sorted(res["por_periodo"]):
        r = res["por_periodo"][p]
        linhas.append("| %s | %d | %d | %s | %d |" % (p, r["n"], r["fraudes"], _pct(_passa(r)), r["honesto_revisado"]))
    linhas += ["", "## As fatias onde a fraude que passa é de %sx o geral"
               % ("%.1f" % regras["piora"]).replace(".", ","), ""]
    if res["piores"]:
        linhas += ["| grupo | valor | período | pedidos | fraudes | fraude que passa | honestos revisados |",
                   "|---|---|---|---|---|---|---|"]
        for x in res["piores"]:
            linhas.append("| %s | %s | %s | %d | %d | %s | %d |"
                          % (x["grupo"], x["valor"], x["periodo"], x["n"], x["fraudes"], _pct(x["passa"]),
                             x["honesto_revisado"]))
    else:
        linhas.append("Nenhuma fatia (com pelo menos %d pedidos e %d fraudes) passou do limite."
                      % (regras["minimo"], FRAUDES_MINIMAS))
    linhas.append("")
    with open(RELATORIO, "w", encoding="utf-8") as fh:
        fh.write("\n".join(linhas))


def main():
    try:
        regras, res = medir()
    except ErroDeConfig as e:
        print("%s❌ %s%s" % (R, e, F))
        return 1
    escrever(regras, res)
    g = res["geral"]
    print()
    print("%sOnde o modelo erra%s  %s(@champion v%s, %d pedidos de teste)%s"
          % (N, F, C, res["champion"], g["n"], F))
    print("  fraude que passa direto (o prejuízo): %s das %d fraudes" % (_pct(_passa(g)), g["fraudes"]))
    if res["piores"]:
        x = res["piores"][0]
        print("  pior fatia: %s=%s em %s — %s das %d fraudes passaram (contra %s no geral)"
              % (x["grupo"], x["valor"], x["periodo"], _pct(x["passa"]), x["fraudes"], _pct(_passa(g))))
    else:
        print("  nenhuma fatia passou do limite: a fraude passa parecido em todo lugar")
    print("  %sgravado em monitoramento/erro.md. Confira: make conferir e=12%s" % (V, F))
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
