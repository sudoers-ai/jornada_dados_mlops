# -*- coding: utf-8 -*-
"""
make incidente tipo=fila|queda - o simulado de incendio da observabilidade.

Provoca o problema de verdade e cronometra quanto tempo o SEU alerta
(observabilidade/alertas.yml) leva para disparar no Prometheus.

    fila    so pedidos de fraude, sem parar: a fila de revisao dispara
    queda   o slot SEM trafego sai do ar (o scripts/incidente.sh o desliga):
            o cliente nao sente nada, mas o alerta tem que perceber

    python -m liga.incidente fila|queda      (num container, na rede do projeto)
    python -m liga.incidente esperar fila|queda

O `esperar` roda antes do problema: um alerta que ainda dispara do simulado
anterior (o Prometheus guarda o estado quando as regras mudam) daria um tempo
de zero segundo, mesmo com uma regra que nunca tocaria.
"""
import hashlib
import json
import os
import re
import sys
import threading
import time

from liga.banco import RAIZ

PROMETHEUS = os.getenv("PROMETHEUS_URL", "http://prometheus:9090")
LIMITE_S = 180


def regras():
    import requests
    grupos = requests.get(PROMETHEUS + "/api/v1/rules", timeout=10).json()["data"]["groups"]
    return [r for g in grupos for r in g["rules"] if r.get("type") == "alerting"]


def regra_do(tipo):
    """A regra do aluno que cuida deste tipo de problema (pela expressao, nao pelo nome)."""
    for r in regras():
        q = r["query"]
        if tipo == "fila" and "antifraude_predicoes_total" in q and "revisar" in q:
            return r["name"]
        if tipo == "queda" and re.search(r"\bup\b", q):
            return r["name"]
        if tipo == "latencia" and "antifraude_latencia_segundos" in q:
            return r["name"]
    return None


def _estados(nome):
    import requests
    alertas = requests.get(PROMETHEUS + "/api/v1/alerts", timeout=10).json()["data"]["alerts"]
    return {a["state"] for a in alertas if a["labels"].get("alertname") == nome}


def disparou(nome):
    return "firing" in _estados(nome)


def sha_das_regras():
    """O observabilidade/alertas.yml do simulado: a prova compara com o de agora."""
    caminho = os.path.join(RAIZ, "observabilidade", "alertas.yml")
    return hashlib.sha256(open(caminho, "rb").read()).hexdigest() if os.path.exists(caminho) else None


def esperar(tipo):
    """Espera o alerta deste tipo sair de pending/firing antes de o problema comecar."""
    nome = regra_do(tipo)
    if nome is None or not _estados(nome):
        return True
    print("o alerta %s ainda está ativo (do simulado anterior): esperando ele voltar a Inactive ..." % nome,
          flush=True)
    inicio = time.time()
    while time.time() - inicio < LIMITE_S:
        time.sleep(2)
        if not _estados(nome):
            return True
    print("❌ o alerta %s continua ativo depois de %d s: o problema já existe antes do simulado" % (nome, LIMITE_S))
    return False


def _fraudes(parar):
    """Manda, sem parar, os pedidos de fraude do conjunto de teste."""
    import requests
    from liga.dados import dados_de_teste
    X, y = dados_de_teste()
    pedidos = json.loads(X[y == 1].to_json(orient="records", date_format="iso"))
    sessao, i = requests.Session(), 0
    while not parar.is_set():
        try:
            sessao.post("http://proxy:80/predict", json={"pedidos": [pedidos[i % len(pedidos)]]}, timeout=10)
        except Exception:                                # noqa: BLE001
            time.sleep(0.2)
        i += 1


def simular(tipo):
    nome = regra_do(tipo)
    r = {"tipo": tipo, "alerta": nome, "disparou": False, "segundos": None, "quando": time.time(),
         "regras_sha256": sha_das_regras()}
    if nome is None:
        print("❌ nenhuma regra de observabilidade/alertas.yml cuida disso (%s)" % tipo)
    else:
        print("alerta esperado: %s (até %d s) ..." % (nome, LIMITE_S), flush=True)
        parar = threading.Event()
        fios = [threading.Thread(target=_fraudes, args=(parar,)) for _ in range(4)] if tipo == "fila" else []
        for f in fios:
            f.start()
        inicio = time.time()
        while time.time() - inicio < LIMITE_S:
            if disparou(nome):
                r.update(disparou=True, segundos=round(time.time() - inicio, 1))
                break
            time.sleep(2)
        parar.set()
        for f in fios:
            f.join()
        if r["disparou"]:
            print("✅ %s disparou em %s s" % (nome, str(r["segundos"]).replace(".", ",")))
        else:
            print("❌ %s não disparou em %d s: confira a expressão e o for da regra" % (nome, LIMITE_S))
    with open(os.path.join(RAIZ, ".fatos", "incidente_%s.json" % tipo), "w", encoding="utf-8") as fh:
        json.dump(r, fh)
    return r["disparou"]


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["esperar"] and args[1:] in (["fila"], ["queda"]):
        sys.exit(0 if esperar(args[1]) else 1)
    if args not in (["fila"], ["queda"]):
        raise SystemExit("uso: python -m liga.incidente [esperar] fila|queda")
    sys.exit(0 if simular(args[0]) else 1)
