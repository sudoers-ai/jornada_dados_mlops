# -*- coding: utf-8 -*-
"""
s3: as semanas com as fraudes confirmadas, e uma piora que so aparece num grupo.

    python cenarios/s3/semanas.py criar      grava ml.semanas_rotuladas e o estado do chamado
    python cenarios/s3/semanas.py apagar     apaga a tabela

A semana 0 e o conjunto de teste, pontuado pela producao: o normal que o portao
aprovou. As semanas 1 a 6 sao a producao das ultimas semanas, com os rotulos que
chegaram depois. A partir da 4, os fraudadores de um grupo aprendem a parecer
cliente bom: o pedido de fraude desse grupo ganha a cara de um pedido legitimo.
"""
import json
import sys

import numpy as np
import pandas as pd
import requests

from cenarios.comum import PRODUCAO, gravar, recusa
from liga import privacidade
from liga.banco import executar, motor, sql
from liga.contrato import COLUNAS, IDENTIFICACAO, arrumar

TABELA = "semanas_rotuladas"
COLUNA = "categoria_principal"
POR_SEMANA = 5000
DISFARCE = {4: 0.35, 5: 0.7, 6: 1.0}     # a fracao das fraudes do grupo que passa a parecer legitima
SEMENTE = 2026


def teste():
    df = sql("SELECT * FROM ml.pedidos WHERE particao = 'teste' ORDER BY dt_venda, id_pedido")
    if df.empty:
        recusa("A ml.pedidos está vazia: rode make carregar")
    return arrumar(df[COLUNAS]).reset_index(drop=True).assign(fraude=df["is_fraude"].astype(int).to_numpy())


def escolher(base):
    """O grupo que piora (o de mais fraudes entre os que tem ate 12% delas: a media esconde) e um segundo, para a prova."""
    fr = base[base["fraude"] == 1][COLUNA].dropna().astype(str).value_counts()
    ordem = list(fr[fr / fr.sum() <= 0.12].index)
    return ordem[0], ordem[1]


def disfarcar(w, grupo, fracao, rng):
    """Uma fracao das fraudes do grupo ganha as colunas de um pedido legitimo do mesmo grupo; o rotulo fica."""
    no_grupo = (w[COLUNA] == grupo).to_numpy()
    fraudes = np.flatnonzero(no_grupo & (w["fraude"].to_numpy() == 1))
    legitimos = np.flatnonzero(no_grupo & (w["fraude"].to_numpy() == 0))
    alvo = rng.choice(fraudes, int(round(fracao * len(fraudes))), replace=False)
    colunas = [c for c in COLUNAS if c not in IDENTIFICACAO]
    w.loc[alvo, colunas] = w.loc[rng.choice(legitimos, len(alvo)), colunas].to_numpy()
    return w


def pontuar(df):
    """As notas da producao, pelo proxy, em lotes."""
    corpo = json.loads(df[COLUNAS].to_json(orient="records", date_format="iso"))
    s, probs, revisar, versoes, limiar = requests.Session(), [], [], set(), None
    for i in range(0, len(corpo), 500):
        r = s.post(PRODUCAO + "/predict", json={"pedidos": corpo[i:i + 500]}, timeout=180)
        if r.status_code != 200:
            recusa("A produção não pontuou as semanas (erro %d): veja make logs s=azul (ou s=verde)" % r.status_code)
        d = r.json()
        versoes.add(d["versao"])
        limiar = d["threshold"]
        probs += [x["probabilidade"] for x in d["resultados"]]
        revisar += [x["revisar"] for x in d["resultados"]]
    if len(versoes) != 1:
        recusa("A produção respondeu com mais de uma versão (%s): desligue o experimento (make experimento modo=nenhum)"
               % ", ".join(sorted(versoes)))
    return probs, revisar, versoes.pop(), limiar


def criar():
    base = teste()
    grupo, outro = escolher(base)
    rng = np.random.default_rng(SEMENTE)
    seg = (base["dt_venda"].max() + pd.Timedelta(days=1)).normalize()
    seg += pd.Timedelta(days=(7 - seg.dayofweek) % 7)                      # a segunda-feira seguinte ao teste
    partes = [base.assign(semana=0)]
    for s in range(1, 7):
        w = base.iloc[rng.choice(len(base), POR_SEMANA, replace=True)].reset_index(drop=True)
        if s in DISFARCE:
            w = disfarcar(w, grupo, DISFARCE[s], rng)
        hora = w["dt_venda"] - w["dt_venda"].dt.normalize()                # o mesmo dia da semana e a mesma hora
        w["dt_venda"] = seg + pd.Timedelta(days=7 * (s - 1)) + pd.to_timedelta(w["dt_venda"].dt.dayofweek, unit="D") + hora
        w["id_pedido"] = 90_000_000 + s * 100_000 + np.arange(len(w))
        partes.append(w.assign(semana=s))
    tudo = pd.concat(partes, ignore_index=True)
    tudo["probabilidade"], tudo["revisar"], versao, limiar = pontuar(tudo)
    tudo["versao"] = versao
    tudo["id_pessoa"] = [privacidade.cliente(v) for v in tudo["id_pessoa"]]   # etapa 9: o pseudonimo, nunca o id
    tudo = tudo.sort_values(["semana", "dt_venda", "id_pedido"])
    tudo[["semana"] + COLUNAS + ["probabilidade", "revisar", "versao", "fraude"]].to_sql(
        TABELA, motor(), schema="ml", if_exists="replace", index=False)
    gravar("s3.json", {"coluna": COLUNA, "grupo": grupo, "outro": outro, "versao": versao, "limiar": limiar})


if __name__ == "__main__":
    if sys.argv[1:2] == ["criar"]:
        criar()
    elif sys.argv[1:2] == ["apagar"]:
        executar("DROP TABLE IF EXISTS ml.%s" % TABELA, mostrar=False)
