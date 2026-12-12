# -*- coding: utf-8 -*-
"""
A analise do A/B: o desafiante pega mais fraude que o campeao, ou foi sorte?

    diferenca_com_ic(df) -> (diferenca, ic_baixo, ic_alto)

`df` tem uma linha por pedido do experimento:

    grupo     "campeao" ou "desafiante" (quem respondeu)
    cliente   quem fez o pedido (o proxy sorteia o grupo pelo cliente)
    revisar   o modelo mandou o pedido para a revisao?
    fraude    era fraude? (o rotulo que chegou depois)

A medida e fraudes pegas a cada 100 pedidos. O intervalo de 95% vem do
bootstrap: sorteia CLIENTES com reposicao, dentro de cada grupo, 2000 vezes,
e guarda a diferenca de cada sorteio. Clientes, e nao pedidos, porque foi o
cliente que o proxy sorteou: os pedidos de um mesmo cliente andam juntos.
"""
import numpy as np


def pegas_por_100(pegas, pedidos):
    return 100 * pegas.sum() / pedidos.sum()


def diferenca_com_ic(df, n=2000, semente=0):
    rng = np.random.default_rng(semente)
    pegas = df["revisar"].astype(bool) & df["fraude"].astype(bool)
    por_cliente = df.assign(pegas=pegas, pedidos=1).groupby(["grupo", "cliente"])[["pegas", "pedidos"]].sum()
    camp, desaf = por_cliente.loc["campeao"], por_cliente.loc["desafiante"]

    def medida(grupo, sorteio):
        return pegas_por_100(grupo["pegas"].to_numpy()[sorteio], grupo["pedidos"].to_numpy()[sorteio])

    observada = medida(desaf, np.arange(len(desaf))) - medida(camp, np.arange(len(camp)))
    diferencas = [medida(desaf, rng.integers(0, len(desaf), len(desaf)))
                  - medida(camp, rng.integers(0, len(camp), len(camp))) for _ in range(n)]
    baixo, alto = np.percentile(diferencas, [2.5, 97.5])
    return float(observada), float(baixo), float(alto)
