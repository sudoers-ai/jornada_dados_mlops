# -*- coding: utf-8 -*-
"""
Pontuar um lote de pedidos com um modelo ja treinado.

    pontuar(X, modelo, threshold) -> DataFrame

    X          os pedidos, ja no formato do contrato (liga/contrato.arrumar)
    modelo     o modelo carregado (tem .predict_proba)
    threshold  a partir desta nota (inclusive) o pedido vai para a revisao

Devolve uma linha por pedido, na mesma ordem de X:
    id_pedido, probabilidade (a chance de fraude), revisar (nota >= threshold).
"""
import pandas as pd


def pontuar(X, modelo, threshold):
    proba = modelo.predict_proba(X)[:, 1]
    return pd.DataFrame({
        "id_pedido": X["id_pedido"].to_numpy(),
        "probabilidade": proba,
        "revisar": proba >= threshold,
    })
