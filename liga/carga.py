# -*- coding: utf-8 -*-
"""
A carga do make ensaio: pedidos sem parar enquanto a producao troca de versao.

    python -m liga.carga correr URL       manda pedidos ate existir .fatos/carga.parar
    python -m liga.carga resumo MODO ...  conta o que aconteceu e grava .fatos/ensaio.json

Quatro "clientes" ao mesmo tempo, cada um mandando um pedido atras do outro,
como o checkout da loja. Cada resposta e anotada: a hora, o codigo HTTP e a
versao do modelo que respondeu. Erro e qualquer coisa que nao seja um 200.
"""
import json
import os
import sys
import threading
import time
from collections import Counter

from liga.banco import C, F, N, R, RAIZ, V

FATOS = os.path.join(RAIZ, ".fatos")
PARAR = os.path.join(FATOS, "carga.parar")
CLIENTES = 4
LIMITE_S = 300                # se ninguem mandar parar, para sozinho


def correr(url):
    import requests
    with open(os.path.join(RAIZ, "servico", "exemplo.json"), encoding="utf-8") as fh:
        corpo = {"pedidos": json.load(fh)["pedidos"][:1]}
    registros, trava, inicio = [], threading.Lock(), time.time()

    def cliente():
        sessao = requests.Session()
        while not os.path.exists(PARAR) and time.time() - inicio < LIMITE_S:
            t = time.time()
            try:
                r = sessao.post(url + "/predict", json=corpo, timeout=10)
                item = (t, r.status_code, r.json().get("versao") if r.status_code == 200 else None)
            except Exception as e:                       # noqa: BLE001
                item = (t, type(e).__name__, None)
                sessao = requests.Session()
                time.sleep(0.05)
            with trava:
                registros.append(item)

    fios = [threading.Thread(target=cliente) for _ in range(CLIENTES)]
    for f in fios:
        f.start()
    for f in fios:
        f.join()
    with open(os.path.join(FATOS, "carga.json"), "w", encoding="utf-8") as fh:
        json.dump({"url": url, "registros": sorted(registros)}, fh)


def _sha_do_deploy():
    """O producao/deploy.sh deste ensaio: a prova compara com o de agora."""
    import hashlib
    caminho = os.path.join(RAIZ, "producao", "deploy.sh")
    return hashlib.sha256(open(caminho, "rb").read()).hexdigest() if os.path.exists(caminho) else None


def resumo(modo, passos):
    """passos: 'nome=codigo' de cada troca (0 = deu certo)."""
    with open(os.path.join(FATOS, "carga.json"), encoding="utf-8") as fh:
        registros = json.load(fh)["registros"]
    falhas = [r for r in registros if r[1] != 200]
    versoes = []                  # a sequencia de versoes que responderam, sem repeticao seguida
    for _, codigo, v in registros:
        if codigo == 200 and (not versoes or versoes[-1] != v):
            versoes.append(v)
    duracao = registros[-1][0] - registros[0][0] if registros else 0
    fora = (falhas[-1][0] - falhas[0][0]) if falhas else 0
    trocas = dict(p.split("=", 1) for p in passos)
    r = {"modo": modo, "quando": time.time(), "pedidos": len(registros), "falhas": len(falhas),
         "tipos_de_falha": dict(Counter(str(f[1]) for f in falhas)), "versoes": versoes,
         "segundos": round(duracao, 1), "trocas": {k: int(v) for k, v in trocas.items()},
         "deploy_sha256": _sha_do_deploy()}
    with open(os.path.join(FATOS, "ensaio.json" if modo == "azulverde" else "ensaio_ingenuo.json"), "w",
              encoding="utf-8") as fh:
        json.dump(r, fh)
    print()
    print("%sO ensaio%s %s(%s)%s" % (N, F, C, "deploy azul/verde e rollback" if modo == "azulverde"
                                     else "a troca da etapa 4: recriar o container", F))
    print("  pedidos enviados       %d em %s s (%d por segundo)" % (len(registros), r["segundos"],
                                                                   len(registros) / max(duracao, 1)))
    print("  versões que responderam %s" % " → ".join(str(v) for v in versoes))
    for nome, codigo in r["trocas"].items():
        print("  %-22s %s" % (nome, "ok" if codigo == 0 else "%sfalhou (código %d)%s" % (R, codigo, F)))
    if falhas:
        print("  %spedidos que falharam    %d (%.1f%%)%s %s(%s; da primeira à última falha: %.1f s)%s"
              % (R, len(falhas), 100 * len(falhas) / len(registros), F, C,
                 ", ".join("%s: %d" % kv for kv in r["tipos_de_falha"].items()), fora, F))
    else:
        print("  %spedidos que falharam    0%s" % (V, F))
    print()


if __name__ == "__main__":
    if sys.argv[1:2] == ["correr"]:
        correr(sys.argv[2])
    elif sys.argv[1:2] == ["resumo"]:
        resumo(sys.argv[2], sys.argv[3:])
    else:
        raise SystemExit("uso: python -m liga.carga correr URL | resumo MODO passo=codigo ...")
