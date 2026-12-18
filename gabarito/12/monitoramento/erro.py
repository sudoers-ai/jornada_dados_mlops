# -*- coding: utf-8 -*-
"""
O erro do modelo numa fatia de pedidos.

    erro(y, revisar) -> dict

    y        1 = fraude, 0 = honesto (o rotulo que chegou depois)
    revisar  a decisao do modelo: True = mandou revisar (achou fraude)

O modelo erra de dois jeitos:
  - deixa passar uma fraude  (y=1 e revisar=False): o falso negativo, o que custa caro;
  - manda revisar um honesto (y=0 e revisar=True): o falso positivo, o atrito.
A taxa de erro e a fracao dos pedidos da fatia em que o modelo errou.
"""


def erro(y, revisar):
    y = [1 if v else 0 for v in y]
    revisar = [bool(v) for v in revisar]
    n = len(y)
    fraudes = sum(y)
    passou = sum(1 for yi, ri in zip(y, revisar) if yi == 1 and not ri)   # falso negativo
    atrito = sum(1 for yi, ri in zip(y, revisar) if yi == 0 and ri)       # falso positivo
    erros = passou + atrito
    return {
        "n": n,
        "fraudes": fraudes,
        "fraude_que_passou": passou,
        "honesto_revisado": atrito,
        "erros": erros,
        "taxa": (erros / n) if n else 0.0,
    }
