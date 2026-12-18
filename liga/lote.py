# -*- coding: utf-8 -*-
"""
make lote - previsao em lote: pontua um lote de pedidos com o @champion e grava.

Carrega o modelo que o alias de lote/lote.yaml aponta, pontua os pedidos da
particao `fonte` (a sua funcao de lote/pontuar.py faz a conta) e grava uma
linha por pedido na tabela `destino`. E o padrao de producao que roda de
madrugada, sem ninguem olhando.

    python -m liga.lote     (no container jupyter; o make lote cuida disso)

Grava o resultado na tabela `destino`, um resumo em lote/resultado.md e, para
o make conferir e=13, as contas em .fatos/lote.json.
"""
import json
import os
from datetime import datetime

import mlflow
import yaml
from mlflow import MlflowClient

from liga.banco import C, F, N, R, RAIZ, V, motor
from liga.experimento import MODELO, preparar

CONFIG = os.path.join(RAIZ, "lote", "lote.yaml")
PONTUAR = os.path.join(RAIZ, "lote", "pontuar.py")
RELATORIO = os.path.join(RAIZ, "lote", "resultado.md")
FATO = os.path.join(RAIZ, ".fatos", "lote.json")
FONTES = ("sem_rotulo", "teste", "treino")


class ErroDeConfig(Exception):
    pass


def ler_config(caminho=CONFIG):
    if not os.path.exists(caminho):
        raise ErroDeConfig("o arquivo lote/lote.yaml não existe: você o escreve na seção 13.2")
    try:
        with open(caminho, encoding="utf-8") as fh:
            c = yaml.safe_load(fh) or {}
    except yaml.YAMLError as e:
        raise ErroDeConfig("lote/lote.yaml não é um YAML válido: %s" % str(e).split("\n")[0])
    alias = c.get("alias")
    fonte = c.get("fonte")
    destino = c.get("destino")
    if not alias:
        raise ErroDeConfig("lote/lote.yaml: falta `alias` (o modelo que pontua o lote, ex.: champion)")
    if fonte not in FONTES:
        raise ErroDeConfig("lote/lote.yaml: `fonte` tem que ser uma de %s" % ", ".join(FONTES))
    if not isinstance(destino, str) or "." not in destino:
        raise ErroDeConfig("lote/lote.yaml: `destino` tem que ser uma tabela esquema.nome (ex.: ml.lote)")
    return {"alias": alias, "fonte": fonte, "destino": destino}


def pontuador():
    if not os.path.exists(PONTUAR):
        raise ErroDeConfig("o arquivo lote/pontuar.py não existe: você o escreve na seção 13.3")
    from lote.pontuar import pontuar
    return pontuar


def lote_de(fonte):
    from liga.banco import sql
    from liga.contrato import COLUNAS, arrumar
    df = sql("SELECT * FROM ml.pedidos WHERE particao = :p ORDER BY dt_venda, id_pedido", p=fonte)
    if df.empty:
        raise ErroDeConfig("a partição %s de ml.pedidos está vazia. Rode: make carregar" % fonte)
    return arrumar(df[COLUNAS]).reset_index(drop=True)


def rodar():
    cfg = ler_config()
    pontuar = pontuador()
    preparar()
    cliente = MlflowClient()
    mv = cliente.get_model_version_by_alias(MODELO, cfg["alias"])
    threshold = float(mv.tags["threshold"])
    modelo = mlflow.sklearn.load_model("models:/%s/%s" % (MODELO, mv.version))
    X = lote_de(cfg["fonte"])
    saida = pontuar(X, modelo, threshold)
    faltam = [c for c in ("id_pedido", "probabilidade", "revisar") if c not in getattr(saida, "columns", [])]
    if faltam:
        raise ErroDeConfig("o pontuar() de lote/pontuar.py não devolveu a coluna %s" % ", ".join(faltam))
    saida = saida[["id_pedido", "probabilidade", "revisar"]].copy()
    saida["versao"] = str(mv.version)
    saida["pontuado_em"] = datetime.now()
    esquema, _, tabela = cfg["destino"].partition(".")
    saida.to_sql(tabela, motor(), schema=esquema, if_exists="replace", index=False)
    return cfg, mv, threshold, saida


def escrever(cfg, mv, threshold, saida):
    n = len(saida)
    revisar = int(saida["revisar"].astype(bool).sum())
    corte = ("%.3f" % threshold).replace(".", ",")
    fila = ("%.1f%%" % (100 * revisar / n)).replace(".", ",") if n else "0%"
    os.makedirs(os.path.dirname(FATO), exist_ok=True)
    with open(FATO, "w", encoding="utf-8") as fh:
        json.dump({"champion": str(mv.version), "alias": cfg["alias"], "fonte": cfg["fonte"],
                   "destino": cfg["destino"], "threshold": threshold, "n": n, "revisar": revisar}, fh)
    with open(RELATORIO, "w", encoding="utf-8") as fh:
        fh.write("# Previsão em lote\n\n")
        fh.write("- modelo: @%s (versão %s)\n" % (cfg["alias"], mv.version))
        fh.write("- lote: partição %s (%d pedidos)\n" % (cfg["fonte"], n))
        fh.write("- gravado em: %s (uma linha por pedido)\n" % cfg["destino"])
        fh.write("- mandados para revisão: %d (%s)\n" % (revisar, fila))
        fh.write("- corte usado (threshold do @%s): %s\n" % (cfg["alias"], corte))
    return n, revisar, corte


def main():
    try:
        cfg, mv, threshold, saida = rodar()
    except ErroDeConfig as e:
        print("%s❌ %s%s" % (R, e, F))
        return 1
    n, revisar, corte = escrever(cfg, mv, threshold, saida)
    print()
    print("%sPrevisão em lote%s  %s(@%s v%s)%s" % (N, F, C, cfg["alias"], mv.version, F))
    print("  %d pedidos da partição %s, pontuados e gravados em %s" % (n, cfg["fonte"], cfg["destino"]))
    print("  %d mandados para revisão (corte %s)" % (revisar, corte))
    print("  %sgravado. Confira: make conferir e=13%s" % (V, F))
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
