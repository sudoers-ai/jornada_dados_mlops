# -*- coding: utf-8 -*-
"""
p3: o vigia do aluno (treino/vigia.yaml e treino/vigia.py), nas semanas de agora,
com as notas da producao: avisa a campanha sem mandar retreinar, cala na semana
normal, continua avisando a promocao da etapa 8 e acerta as semanas inventadas.
"""
import importlib
import sys

from cenarios.comum import erro, ok
from cenarios.p3.campanha import relatorio
from liga import vigia
from liga.conferir import _casos_do_vigia

MUDOU = "dias_desde_ultimo_pedido"          # o que a campanha mudou
PROMOCAO = ("valor_total", "forma_pagamento")   # o que a promocao da etapa 8 mudou


def pct(x):
    return ("%.1f%%" % (100 * x)).replace(".", ",")


try:
    regras = vigia.ler_regras()
    modulo = importlib.import_module("treino.vigia")
except Exception as e:                                   # noqa: BLE001
    erro("o vigia não carrega: %s" % e)
    sys.exit(0)


def olhar(r):
    try:
        return (list(modulo.decidir(dict(r), dict(regras)) or []),
                list(modulo.avisos(dict(r), dict(regras)) or []), None)
    except Exception as e:                               # noqa: BLE001
        return None, None, "%s: %s" % (type(e).__name__, e)


# 1. a semana normal: nada a fazer e nenhum aviso
r = relatorio("normal")
motivos, avisos, falha = olhar(r)
if falha:
    erro("o treino/vigia.py quebrou com a semana normal: %s" % falha)
elif motivos or avisos:
    erro("na semana normal (fila de %s), o vigia %s: %s"
         % (pct(r["fila"]), "manda agir" if motivos else "avisa", "; ".join(motivos or avisos)))
else:
    ok("a semana normal (fila de %s): nada a fazer, nenhum aviso" % pct(r["fila"]))

# 2. a campanha: o aviso da coluna que mudou, sem mandar retreinar
r = relatorio("campanha")
motivos, avisos, falha = olhar(r)
if falha:
    erro("o treino/vigia.py quebrou com a semana da \"Volta, cliente!\": %s" % falha)
else:
    if motivos:
        erro("na semana da \"Volta, cliente!\", o vigia manda agir (%s): a fila está em %s, dentro das regras,"
             " e retreinar sem os rótulos não ensina o modelo a ver o que mudou" % ("; ".join(motivos), pct(r["fila"])))
    if not any(MUDOU in a for a in avisos):
        erro("na semana da \"Volta, cliente!\" (fila de %s), o vigia não avisa o que mudou no perfil dos pedidos%s"
             % (pct(r["fila"]), (" (avisa só: %s)" % "; ".join(avisos)) if avisos else ""))
    else:
        ok("a semana da \"Volta, cliente!\" (fila de %s): o vigia avisa, sem mandar retreinar: %s"
           % (pct(r["fila"]), next(a for a in avisos if MUDOU in a)))

# 3. a promocao da etapa 8: os avisos continuam
r = relatorio("promocao")
motivos, avisos, falha = olhar(r)
if falha:
    erro("o treino/vigia.py quebrou com a semana da promoção: %s" % falha)
else:
    faltam = [c for c in PROMOCAO if not any(c in a for a in avisos)]
    if faltam:
        erro("na semana da promoção da etapa 8, o vigia parou de avisar %s" % " e ".join(faltam))
    else:
        ok("a semana da promoção da etapa 8 continua avisando %s" % " e ".join(PROMOCAO))

# 4. o resto do vigia: as semanas inventadas da etapa 8
errados = []
for nome, r, agir, devem_avisar in _casos_do_vigia(regras):
    motivos, avisos, falha = olhar(r)
    if falha:
        errados.append("%s: quebrou (%s)" % (nome, falha))
        continue
    texto = " ".join(avisos)
    if bool(motivos) != agir:
        errados.append("%s: o decidir %s" % (nome, "mandou agir" if motivos else "não mandou agir"))
    for c in devem_avisar:
        if c not in texto:
            errados.append("%s: o avisos não falou de %s" % (nome, c))
    if not devem_avisar and avisos:
        errados.append("%s: o avisos devia ficar quieto (%s)" % (nome, texto))
if errados:
    erro("o vigia errou %d das semanas inventadas da etapa 8: %s" % (len(errados), errados[0]))
else:
    ok("o resto do vigia continua certo: as %d semanas inventadas da etapa 8" % len(_casos_do_vigia(regras)))

ok("mexer no vigia muda as regras dele: para a etapa 8 voltar a passar, refaça o ciclo dela (seções 8.4 a 8.9) e rode make conferir e=8")
