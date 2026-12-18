# -*- coding: utf-8 -*-
"""
p3: a semana da campanha "Volta, cliente!" (um cupom para quem tinha sumido).

E a semana normal (make semana tipo=normal), com 6 em cada 10 pedidos vindos de
clientes que nao compravam havia meses. O resto do pedido e o mesmo.
"""
import numpy as np


def campanha():
    from liga.dados import pedidos_novos            # a semana normal (make semana tipo=normal)
    X = pedidos_novos().copy()
    rng = np.random.default_rng(7)
    voltou = X.index[X["dias_desde_ultimo_pedido"].notna()]
    voltou = voltou[rng.random(len(voltou)) < 0.6]
    X.loc[voltou, "dias_desde_ultimo_pedido"] = rng.integers(90, 400, len(voltou)).astype(float)
    return X


def semana(tipo):
    """Os pedidos de uma semana: normal, promocao (a da etapa 8) ou campanha."""
    from liga.semana import pedidos
    return campanha() if tipo == "campanha" else pedidos(tipo)


def relatorio(tipo):
    """O que o make vigiar ve numa semana (liga/vigia.py), com as notas da producao, sem gravar na ml.producao."""
    import json

    import mlflow
    from cenarios.comum import pontuar
    from liga.contrato import BOOLEANAS, CATEGORICAS, NUMERICAS
    from liga.dados import dados, dados_de_teste
    from liga.experimento import MODELO, preparar
    from liga.monitoramento import psi
    Xs = semana(tipo)
    r = pontuar(json.loads(Xs.to_json(orient="records", date_format="iso")))
    r.raise_for_status()
    corpo = r.json()
    notas = [x["probabilidade"] for x in corpo["resultados"]]
    X, _ = dados()
    preparar()
    Xt, _ = dados_de_teste()
    referencia = mlflow.sklearn.load_model("models:/%s@champion" % MODELO).predict_proba(Xt)[:, 1]
    colunas = NUMERICAS + BOOLEANAS + CATEGORICAS
    return {"semana": tipo, "pedidos": len(Xs), "versao": str(corpo["versao"]),
            "fila": float(np.mean([x["revisar"] for x in corpo["resultados"]])),
            "psi": {c: round(psi(X[c], Xs[c]), 4) for c in colunas},
            "psi_nota": round(psi(referencia, notas), 4)}
