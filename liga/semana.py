# -*- coding: utf-8 -*-
"""
make semana tipo=normal|promocao - a semana nova chega a producao.

Os 186 pedidos da ultima semana (a particao sem_rotulo: ninguem sabe ainda
quais eram fraude) passam pelo proxy, como no checkout. Cada pedido e a nota
que recebeu ficam na tabela ml.producao: e dela que o vigia le (make vigiar).

    normal     a semana como ela foi
    promocao   a simulacao da etapa 11 de jornada_dados_ml: uma promocao
               que dobra o valor dos pedidos e empurra o cartao de credito
"""
import json
import queue
import sys
import threading
from datetime import datetime

import pandas as pd

from liga.banco import C, F, N, R, V, motor
from liga.contrato import COLUNAS
from liga import privacidade

URL = "http://proxy:80"


def pedidos(tipo):
    from liga.dados import pedidos_novos
    X = pedidos_novos()
    if tipo == "promocao":
        X = X.copy()
        X["valor_total"] = X["valor_total"] * 2
        X.loc[X.index % 2 == 0, "forma_pagamento"] = "cartao_credito"
    return X


def chegar(tipo):
    import requests
    X = pedidos(tipo)
    fila, notas, trava = queue.Queue(), {}, threading.Lock()
    for p in json.loads(X.to_json(orient="records", date_format="iso")):
        fila.put(p)

    def cliente():
        s = requests.Session()
        while True:
            try:
                p = fila.get_nowait()
            except queue.Empty:
                return
            r = s.post(URL + "/predict", json={"pedidos": [p]}, timeout=30,
                       headers={"X-Cliente": privacidade.cliente(p["id_pessoa"])})
            r.raise_for_status()
            corpo = r.json()
            with trava:
                notas[p["id_pedido"]] = (corpo["resultados"][0]["probabilidade"], corpo["resultados"][0]["revisar"],
                                         corpo["versao"])

    fios = [threading.Thread(target=cliente) for _ in range(4)]
    for f in fios:
        f.start()
    for f in fios:
        f.join()
    tabela = X[COLUNAS].copy()
    tabela["id_pessoa"] = [privacidade.cliente(v) for v in tabela["id_pessoa"]]     # etapa 9: o pseudonimo, nunca o id
    tabela["probabilidade"] = [notas[i][0] for i in X["id_pedido"]]
    tabela["revisar"] = [notas[i][1] for i in X["id_pedido"]]
    tabela["versao"] = [notas[i][2] for i in X["id_pedido"]]
    tabela["semana"] = tipo
    tabela["recebido_em"] = datetime.now()
    tabela.to_sql("producao", motor(), schema="ml", if_exists="replace", index=False)
    print()
    print("%sA semana chegou%s %s(%s)%s" % (N, F, C, "com a promoção" if tipo == "promocao" else "normal", F))
    print("  %d pedidos pelo proxy, respondidos pela versão %s" % (len(tabela), ", ".join(sorted(set(tabela["versao"])))))
    print("  fila de revisão da semana: %s%%" % ("%.1f" % (100 * tabela["revisar"].mean())).replace(".", ","))
    print("  %sgravados em ml.producao. Próximo passo: make vigiar%s" % (V, F))
    print()


def semana():
    """A ultima semana que chegou (ml.producao), arrumada como o modelo espera."""
    from liga.contrato import arrumar
    from liga.banco import sql
    try:
        df = sql("SELECT * FROM ml.producao")
    except Exception:                                    # noqa: BLE001
        df = pd.DataFrame()
    if df.empty:
        return None, None
    return arrumar(df[COLUNAS]).reset_index(drop=True), df


if __name__ == "__main__":
    if sys.argv[1:2] not in (["normal"], ["promocao"]):
        raise SystemExit("%suso: make semana tipo=normal | tipo=promocao%s" % (R, F))
    chegar(sys.argv[1])
