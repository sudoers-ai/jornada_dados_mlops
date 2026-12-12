# -*- coding: utf-8 -*-
"""
O vigia: a semana que chegou pede acao?

    decidir(relatorio, regras) -> motivos para agir (lista vazia = nada a fazer)
    avisos(relatorio, regras)  -> as colunas que mudaram de verdade

O relatorio chega pronto do make vigiar (liga/vigia.py):

    fila       a fracao dos pedidos da semana que o modelo mandou revisar
    psi        {coluna: PSI da semana contra o treino}
    psi_nota   o PSI das notas da semana contra as notas do teste
    pedidos    quantos pedidos a semana teve

Quem decide a acao e a fila: e o que a equipe sente. As colunas explicam o
porque, e viram aviso.
"""


def pct(x):
    return ("%.1f%%" % (100 * x)).replace(".", ",")


def decidir(r, regras):
    motivos = []
    if r["fila"] > regras["fila_maxima"]:
        motivos.append("a fila da semana foi de %s (o máximo é %s)" % (pct(r["fila"]), pct(regras["fila_maxima"])))
    if r["fila"] < regras["fila_minima"]:
        motivos.append("a fila da semana foi de %s (o mínimo é %s)" % (pct(r["fila"]), pct(regras["fila_minima"])))
    return motivos


def avisos(r, regras):
    mudaram = [(c, v) for c, v in r["psi"].items() if c not in regras["ignorar"] and v > regras["psi_maximo"]]
    mudaram.sort(key=lambda cv: -cv[1])
    return ["%s mudou (PSI %s)" % (c, ("%.2f" % v).replace(".", ",")) for c, v in mudaram]
