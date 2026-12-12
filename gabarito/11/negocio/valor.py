# -*- coding: utf-8 -*-
"""
O valor de um corte, em R$: o que o modelo evita de fraude, menos o que custa
revisar.

    valor(y, nota, valor_total, corte, premissas) -> dict

    y            1 = fraude, 0 = honesto (um por pedido)
    nota         a probabilidade de fraude que o modelo deu
    valor_total  o valor de cada pedido, em R$
    corte        a partir desta nota (inclusive), o pedido vai para a revisao
    premissas    {"custo_revisao": ..., "perda_fraude": ..., "custo_atrito": ...}

A conta parte de "sem modelo" (toda fraude passa, ninguem e revisado):
a fraude barrada na revisao e perda evitada; cada revisao custa; cada cliente
honesto revisado custa o atrito.
"""
import numpy as np


def valor(y, nota, valor_total, corte, premissas):
    fraude = np.asarray(y) == 1
    revisar = np.asarray(nota) >= corte
    v = np.asarray(valor_total, dtype=float)

    barradas = revisar & fraude
    passaram = ~revisar & fraude
    honestos = revisar & ~fraude

    perda_evitada = v[barradas].sum() * premissas["perda_fraude"]
    custo_revisao = revisar.sum() * premissas["custo_revisao"]
    custo_atrito = honestos.sum() * premissas["custo_atrito"]
    return {
        "revisados": int(revisar.sum()),
        "fraudes_barradas": int(barradas.sum()),
        "fraudes_que_passaram": int(passaram.sum()),
        "perda_evitada": float(perda_evitada),
        "custo_revisao": float(custo_revisao),
        "custo_atrito": float(custo_atrito),
        "saldo": float(perda_evitada - custo_revisao - custo_atrito),
    }
