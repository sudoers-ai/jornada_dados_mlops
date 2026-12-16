# -*- coding: utf-8 -*-
"""j2: o lote do parceiro (pedidos da semana com a data em fusos variados) e a nota de referencia."""
import json
from datetime import timedelta

from cenarios.comum import gravar, pontuar, recusa
from liga.dados import pedidos_novos

X = pedidos_novos().head(30)
locais = json.loads(X.to_json(orient="records", date_format="iso"))
lote = []
for i, (pedido, dt) in enumerate(zip(locais, X["dt_venda"])):
    q = dict(pedido)
    if i % 3 == 1:
        q["dt_venda"] = dt.strftime("%Y-%m-%dT%H:%M:%S") + "-03:00"
    elif i % 3 == 2:
        q["dt_venda"] = (dt + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%S") + "Z"
    else:
        q["dt_venda"] = dt.strftime("%Y-%m-%dT%H:%M:%S")
    lote.append(q)

ref = pontuar(locais)
if ref.status_code != 200:
    recusa("A produção não pontuou nem os pedidos sem fuso (erro %d): veja make logs s=azul (ou s=verde)" % ref.status_code)
if pontuar(lote).status_code == 200:
    recusa("A produção já pontua pedidos com fuso: este chamado parte do código original de liga/contrato.py (veja git diff liga/)")
gravar("j2.lote.json", {"pedidos": lote})
gravar("j2.referencia.json", {"pedidos": locais, "probabilidades": [x["probabilidade"] for x in ref.json()["resultados"]]})
