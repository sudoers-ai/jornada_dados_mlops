# -*- coding: utf-8 -*-
"""
p2: a producao voltou ao campeao; o portao do aluno barra o retreino (medido de novo,
no conjunto de teste) e a decisao esta gravada nele; um candidato bom passa; e os
candidatos inventados da etapa 4 continuam certos.
"""
import sys

from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from cenarios.comum import champion, erro, ler, ok, versao_no_ar
from liga import portao
from liga.conferir import _casos_do_portao
from liga.dados import dados_de_teste
from liga.experimento import MODELO, preparar


def pct(x):
    return ("%.1f%%" % (100 * x)).replace(".", ",")


preparar()
cliente = MlflowClient()
estado = ler("p2.json")
ruim, antes = estado.get("ruim"), estado["champion"]
try:
    mv_ruim = cliente.get_model_version(MODELO, ruim)
except MlflowException:
    erro("a versão %s (o retreino mensal) sumiu do registry: é nela que o portão tem que barrar" % ruim)
    sys.exit(0)

# 1. o estrago: a producao e o @champion
camp, noar = champion(), versao_no_ar()
if camp == ruim:
    erro("o @champion ainda é a versão %s, a do retreino, e a fila de revisão continua vazia" % ruim)
elif noar != camp:
    erro("a produção (porta 8200) responde a versão %s, e o @champion é a %s" % (noar, camp))
else:
    ok("a produção (porta 8200) e o @champion estão na versão %s, e não na do retreino" % camp)

# 2. as regras do aluno, nas medidas de agora
try:
    regras = portao.ler_regras()
    decidir = portao._decidir()
except Exception as e:                                   # noqa: BLE001
    erro("o portão não carrega: %s" % e)
    sys.exit(0)
Xt, yt = dados_de_teste()
m_ruim = portao.medir_versao(cliente, mv_ruim, Xt, yt)
m_bom = portao.medir_versao(cliente, cliente.get_model_version(MODELO, antes), Xt, yt)
LATENCIA = regras["latencia_p95_ms"] / 2        # a latencia nao e deste chamado: a de um candidato rapido


def medidas(m, campeao):
    return {"ap": m["ap"], "ap_campeao": campeao["ap"], "fila": m["fila"], "latencia_p95_ms": LATENCIA,
            "tamanho_mb": m["tamanho_mb"], "tem_receita": m["tem_receita"]}


def motivos(m):
    try:
        return list(decidir(dict(m), dict(regras)) or []), None
    except Exception as e:                               # noqa: BLE001
        return None, "%s: %s" % (type(e).__name__, e)


mot, falha = motivos(medidas(m_ruim, m_bom))
if falha:
    erro("o decidir() do treino/portao.py quebrou com a versão %s: %s" % (ruim, falha))
elif not mot:
    erro("o seu portão ainda aprova a versão %s: AP %s (a do campeão de antes: %s), fila de %s no teste"
         % (ruim, ("%.3f" % m_ruim["ap"]).replace(".", ","), ("%.3f" % m_bom["ap"]).replace(".", ","), pct(m_ruim["fila"])))
else:
    ok("o portão barra a versão %s (fila de %s no teste): %s" % (ruim, pct(m_ruim["fila"]), mot[0]))

mot, falha = motivos(medidas(m_bom, m_bom))
if falha:
    erro("o decidir() do treino/portao.py quebrou com um candidato bom: %s" % falha)
elif mot:
    erro("o seu portão barra um candidato bom (a versão %s, fila de %s no teste): %s" % (antes, pct(m_bom["fila"]), mot[0]))
else:
    ok("um candidato bom passa: a versão %s, com a fila de %s no teste" % (antes, pct(m_bom["fila"])))

# 3. o resto do portao: os candidatos inventados da etapa 4
errados = []
for nome, m, barra in _casos_do_portao(regras):
    mot, falha = motivos(m)
    if falha:
        errados.append("%s: o decidir quebrou (%s)" % (nome, falha))
    elif barra and not mot:
        errados.append("%s: passou, e devia ser barrado" % nome)
    elif not barra and mot:
        errados.append("%s: barrado (%s), e devia passar" % (nome, mot[0]))
if errados:
    erro("o portão errou %d dos candidatos inventados da etapa 4: %s" % (len(errados), errados[0]))
else:
    ok("o resto do portão continua certo: os %d candidatos inventados da etapa 4" % len(_casos_do_portao(regras)))

# 4. a decisao gravada: e ela que o make promover le
tags = cliente.get_model_version(MODELO, ruim).tags
if tags.get("portao") != "barrado":
    erro("a versão %s continua gravada como aprovada pelo portão (tag portao): um make promover a põe no ar de novo."
         " Passe-a pelo portão: make portao" % ruim)
else:
    ok("a decisão gravada na versão %s é barrado: %s" % (ruim, (tags.get("portao_motivos") or "?").split(";")[0]))
