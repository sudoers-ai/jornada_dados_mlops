# -*- coding: utf-8 -*-
"""
s2: o "log da Prevencao" e os pedidos do chamado.

    codigo | descodigo      poe (ou tira) a mudanca do colega no servico/app.py
    referencia              as notas de 30 pedidos da semana, pela producao de antes
    trafego                 60 pedidos pelo proxy, como o checkout (X-Cliente com o pseudonimo)
    mandar URL NOME         os 30 pedidos da referencia para URL; as respostas em .cenarios/s2.NOME.json
"""
import json
import sys
from pathlib import Path

import requests

from cenarios.comum import PRODUCAO, gravar, ler, recusa
from liga import privacidade

APP = Path("servico/app.py")
ANTES = '    v = META["versao"]\n    for n in resultados:\n'
COLEGA = '''    # pedido da Prevencao (Marta): de quem e cada nota, para ligar a revisao ao cliente
    registro = "".join(json.dumps({"evento": "nota", "id_pedido": p.id_pedido, "cliente": p.id_pessoa,
                                   "probabilidade": round(n.probabilidade, 4), "revisar": n.revisar}) + "\\n"
                       for p, n in zip(entrada.pedidos, resultados))
    with _TRAVA:
        sys.stdout.write(registro)
        sys.stdout.flush()
'''


def pedidos(inicio, fim):
    from liga.dados import pedidos_novos
    X = pedidos_novos().iloc[inicio:fim]
    return json.loads(X.to_json(orient="records", date_format="iso"))


def mandar(url, lista):
    s, respostas = requests.Session(), []
    for p in lista:
        r = s.post(url + "/predict", json={"pedidos": [p]}, timeout=30,
                   headers={"X-Cliente": privacidade.cliente(p["id_pessoa"])})
        respostas.append({"status": r.status_code, **(r.json() if r.status_code == 200 else {})})
    return respostas


modo = sys.argv[1]
if modo == "codigo":
    t = APP.read_text(encoding="utf-8")
    if t.count(ANTES) != 1:
        recusa("Não achei no servico/app.py o predict original: este chamado parte dele (git diff servico/app.py)")
    APP.write_text(t.replace(ANTES, COLEGA + ANTES), encoding="utf-8")
elif modo == "descodigo":
    t = APP.read_text(encoding="utf-8")
    if COLEGA in t:
        APP.write_text(t.replace(COLEGA, ""), encoding="utf-8")
        print("  A mudança do colega saiu do servico/app.py.")
elif modo == "referencia":
    if privacidade._funcao() is None:
        recusa("Este chamado é da etapa 9: falta o governanca/privacidade.py (o pseudônimo no X-Cliente)")
    lista = pedidos(60, 90)
    r = mandar(PRODUCAO, lista)
    if any(x["status"] != 200 for x in r):
        recusa("A produção não pontuou os pedidos da semana: veja make logs s=azul (ou s=verde)")
    gravar("s2.referencia.json", [{"id_pedido": p["id_pedido"], "id_pessoa": p["id_pessoa"],
                                   "cliente": privacidade.cliente(p["id_pessoa"]),
                                   "probabilidade": x["resultados"][0]["probabilidade"]} for p, x in zip(lista, r)])
elif modo == "trafego":
    r = mandar(PRODUCAO, pedidos(0, 60))
    if any(x["status"] != 200 for x in r):
        recusa("A produção com a mudança do colega não pontuou os pedidos: make logs s=azul (ou s=verde)")
elif modo == "mandar":
    url, nome = sys.argv[2], sys.argv[3]
    ref = {r["id_pedido"] for r in ler("s2.referencia.json")}
    lista = [p for p in pedidos(60, 90) if p["id_pedido"] in ref]
    try:
        gravar("s2.%s.json" % nome, mandar(url, lista))
    except requests.RequestException as e:
        gravar("s2.%s.json" % nome, [{"status": "%s" % type(e).__name__}])
    print("%d pedidos novos para %s, com o pseudônimo no X-Cliente" % (len(lista), url.split("//")[1]))
