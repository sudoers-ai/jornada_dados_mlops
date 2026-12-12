# -*- coding: utf-8 -*-
"""
make trafego - a semana do conjunto de teste de novo, como se fosse producao.

Os 1481 pedidos do teste passam pelo proxy (porta 8200), na ordem em que
aconteceram, cada um com o cabecalho X-Cliente (o id_pessoa): e por ele que
o canary sorteia o grupo. Cada resposta e anotada (quem respondeu, a nota e a
decisao). Os rotulos ficam de fora: eles so "chegam" no make analise.

    python -m liga.trafego correr URL MODO DESAFIANTE P   (num container, na rede do projeto)
    python -m liga.trafego resumo MODO
"""
import json
import os
import queue
import sys
import threading
import time
from collections import Counter

from liga import privacidade
from liga.banco import C, F, N, R, RAIZ, V

FATOS = os.path.join(RAIZ, ".fatos")
CLIENTES = 4


def correr(url, modo, desafiante, porcento=0):
    import requests
    from liga.dados import dados_de_teste
    X, _ = dados_de_teste()
    fila = queue.Queue()
    for p in json.loads(X.to_json(orient="records", date_format="iso")):
        fila.put(p)
    registros, trava = [], threading.Lock()

    def cliente():
        sessao = requests.Session()
        while True:
            try:
                p = fila.get_nowait()
            except queue.Empty:
                return
            item = {"id_pedido": p["id_pedido"], "cliente": privacidade.cliente(p["id_pessoa"])}
            try:
                r = sessao.post(url + "/predict", json={"pedidos": [p]}, timeout=30,
                                headers={"X-Cliente": item["cliente"]})
                item["status"] = r.status_code
                if r.status_code == 200:
                    corpo = r.json()
                    item.update(versao=corpo["versao"], probabilidade=corpo["resultados"][0]["probabilidade"],
                                revisar=corpo["resultados"][0]["revisar"])
            except Exception as e:                       # noqa: BLE001
                item["status"] = type(e).__name__
            with trava:
                registros.append(item)

    inicio = time.time()
    fios = [threading.Thread(target=cliente) for _ in range(CLIENTES)]
    for f in fios:
        f.start()
    for f in fios:
        f.join()
    destino = os.path.join(FATOS, "trafego_%s.json" % modo)
    with open(destino + ".tmp", "w", encoding="utf-8") as fh:
        json.dump({"modo": modo, "desafiante": desafiante, "p": int(porcento), "quando": time.time(),
                   "segundos": round(time.time() - inicio, 1), "registros": registros}, fh)
    os.replace(destino + ".tmp", destino)


def resumo(modo):
    with open(os.path.join(FATOS, "trafego_%s.json" % modo), encoding="utf-8") as fh:
        t = json.load(fh)
    regs = t["registros"]
    ok = [r for r in regs if r["status"] == 200]
    por_versao = Counter(r["versao"] for r in ok)
    print()
    print("%sO tráfego%s %s(modo %s: %d pedidos em %s s)%s" % (N, F, C, modo, len(regs), t["segundos"], F))
    for v, n in sorted(por_versao.items(), key=lambda kv: -kv[1]):
        quem = "o desafiante" if v == t["desafiante"] else "o campeão"
        print("  versão %-4s respondeu %5d pedidos (%.1f%%)  %s%s%s" % (v, n, 100 * n / max(len(ok), 1), C, quem, F))
    falhas = len(regs) - len(ok)
    if falhas:
        print("  %s%d pedidos falharam%s" % (R, falhas, F))
    if modo == "sombra":
        caminho = os.path.join(FATOS, "sombra.jsonl")
        n = sum(1 for _ in open(caminho, encoding="utf-8")) if os.path.exists(caminho) else 0
        print("  a sombra (versão %s) pontuou %d pedidos, e nenhuma resposta dela chegou ao cliente" % (t["desafiante"], n))
    print()
    print("   %sPróximo passo: make analise%s" % (V, F))
    print()


if __name__ == "__main__":
    if sys.argv[1:2] == ["correr"]:
        correr(*sys.argv[2:6])
    elif sys.argv[1:2] == ["resumo"]:
        resumo(sys.argv[2])
    else:
        raise SystemExit("uso: python -m liga.trafego correr URL MODO DESAFIANTE | resumo MODO")
