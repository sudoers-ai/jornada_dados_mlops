# -*- coding: utf-8 -*-
"""
p1: num dia normal nenhum alerta toca; no simulado da fila (so fraude), o
FilaAltaNoSlot toca dizendo o slot, e os alertas da etapa 7 continuam.

    python cenarios/p1/verificar.py <slot ativo>
"""
import json
import re
import sys
import threading
import time

import requests

from cenarios.comum import PRODUCAO, erro, ok

PROMETHEUS = "http://prometheus:9090"
REGRA = "FilaAltaNoSlot"
FOR_MAXIMO = 60     # o plantao quer saber em ate um minuto
DIA_S = 90          # o dia normal: mais que o for maximo e a janela de 1 minuto do rate
SIMULADO_S = 150    # o simulado da fila: ate quando esperar os alertas
ATIVO = sys.argv[1]


def api(caminho, **params):
    r = requests.get(PROMETHEUS + caminho, params=params, timeout=10)
    r.raise_for_status()
    return r.json()["data"]


def regras():
    return [r for g in api("/api/v1/rules")["groups"] for r in g["rules"] if r.get("type") == "alerting"]


def tocando():
    """Os alertas em firing: {nome: [alerta, ...]}."""
    t = {}
    for a in api("/api/v1/alerts")["alerts"]:
        if a["state"] == "firing":
            t.setdefault(a["labels"]["alertname"], []).append(a)
    return t


def esperar_calmo(limite=150):
    fim = time.time() + limite
    while time.time() < fim:
        if not api("/api/v1/alerts")["alerts"]:
            return True
        time.sleep(3)
    return False


def pct(x):
    return ("%.0f%%" % (100 * x)).replace(".", ",")


def resumo(alerta):
    return alerta.get("annotations", {}).get("resumo") or ", ".join("%s=%s" % kv for kv in alerta["labels"].items())


class Trafego:
    """Pedidos sem parar pelo proxy, como no checkout, ate parar()."""

    def __init__(self, pedidos, fios):
        self.revisar, self._parar = [], threading.Event()
        self._fios = [threading.Thread(target=self._cliente, args=(pedidos, k, fios)) for k in range(fios)]
        for f in self._fios:
            f.start()

    def _cliente(self, pedidos, k, passo):
        sessao, i = requests.Session(), k
        while not self._parar.is_set():
            try:
                r = sessao.post(PRODUCAO + "/predict", json={"pedidos": [pedidos[i % len(pedidos)]]}, timeout=10)
                if r.status_code == 200:
                    self.revisar.append(r.json()["resultados"][0]["revisar"])
            except Exception:                            # noqa: BLE001
                time.sleep(0.2)
            i += passo

    def parar(self):
        self._parar.set()
        for f in self._fios:
            f.join()
        return len(self.revisar), (sum(self.revisar) / len(self.revisar) if self.revisar else 0.0)


# 1. as regras de agora: o Prometheus le os arquivos de novo, como no make observar
r = requests.post(PROMETHEUS + "/-/reload", timeout=30)
if r.status_code != 200:
    erro("o Prometheus recusou as regras de observabilidade/: rode make observar e leia o erro")
    sys.exit(0)
time.sleep(2)
todas = regras()
for x in todas:
    if x.get("health") == "err":
        erro("a regra %s não roda no Prometheus: %s" % (x["name"], (x.get("lastError") or "?")[:140]))
plantao = [x for x in todas if x["name"] == REGRA]
filas = [x["name"] for x in todas if "antifraude_predicoes_total" in x["query"] and "revisar" in x["query"]]
da_etapa7 = [n for n in filas if n != REGRA]
if not plantao:
    erro("a regra %s sumiu: o plantão precisa dela (observabilidade/alertas_plantao.yml; make observar recarrega)" % REGRA)
    sys.exit(0)
if plantao[0].get("duration", 0) > FOR_MAXIMO:
    erro("o %s espera %d s (o for) para tocar: o plantão precisa saber da fila em até %d s"
         % (REGRA, plantao[0]["duration"], FOR_MAXIMO))
    sys.exit(0)
if not da_etapa7:
    erro("o seu alerta da fila de revisão da etapa 7 sumiu (observabilidade/alertas.yml)")
    sys.exit(0)
if not any(re.search(r"\bup\b", x["query"]) for x in todas):
    erro("o seu alerta de slot fora do ar da etapa 7 sumiu (observabilidade/alertas.yml)")
    sys.exit(0)
ok("o Prometheus carregou as regras: %s, e as suas da etapa 7 (%s)" % (REGRA, ", ".join(n for n in (x["name"] for x in todas) if n != REGRA)))

if not esperar_calmo():
    erro("há alerta tocando sem pedido nenhum, antes do dia normal: %s" % ", ".join(sorted(tocando()) or ["(pendente)"]))
    sys.exit(0)

# 2. o dia normal: os pedidos do teste, na ordem, pelo proxy
from liga.dados import dados_de_teste                    # noqa: E402

X, y = dados_de_teste()
pedidos = json.loads(X.to_json(orient="records", date_format="iso"))
fraudes = [p for p, f in zip(pedidos, y) if f == 1]

dia, tocou = Trafego(pedidos, 2), {}
inicio = time.time()
while time.time() - inicio < DIA_S:
    time.sleep(3)
    for nome, alertas in tocando().items():
        tocou.setdefault(nome, alertas[0])
n, fila = dia.parar()
if n == 0:
    erro("a produção não respondeu nenhum pedido pelo proxy (porta 8200): make producao")
    sys.exit(0)
if tocou:
    erro("num dia normal (%d pedidos, fila de revisão de %s), tocou: %s"
         % (n, pct(fila), "; ".join("%s (%s)" % (k, resumo(v)) for k, v in sorted(tocou.items()))))
    sys.exit(0)
ok("um dia normal pelo proxy (%d pedidos em %d s, fila de revisão de %s): nenhum alerta tocou" % (n, DIA_S, pct(fila)))

# 3. o simulado da fila: so os pedidos de fraude
simulado, tocou = Trafego(fraudes, 4), {}
inicio = time.time()
esperados = set([REGRA] + da_etapa7)
while time.time() - inicio < SIMULADO_S and not esperados <= set(tocou):
    time.sleep(2)
    for nome, alertas in tocando().items():
        if nome not in tocou:
            tocou[nome] = (alertas, round(time.time() - inicio))
n, fila = simulado.parar()
if REGRA not in tocou:
    erro("no simulado da fila (só fraude, fila de %s), o %s não tocou em %d s" % (pct(fila), REGRA, SIMULADO_S))
else:
    alertas, s = tocou[REGRA]
    slots = sorted({a["labels"].get("slot", "") for a in alertas})
    if slots != [ATIVO]:
        erro("o %s tocou, mas sem dizer o slot (o rótulo slot do alerta: %s): a regra existe para o plantão saber QUAL slot"
             % (REGRA, ", ".join(repr(x) for x in slots)))
    else:
        ok("no simulado da fila (só fraude, fila de %s), o %s tocou em %d s, com slot=%s: %s"
           % (pct(fila), REGRA, s, ATIVO, resumo(alertas[0])))
for nome in da_etapa7:
    if nome not in tocou:
        erro("no simulado da fila, o seu %s (etapa 7) não tocou em %d s" % (nome, SIMULADO_S))
    else:
        ok("o seu %s (etapa 7) também tocou, em %d s" % (nome, tocou[nome][1]))
