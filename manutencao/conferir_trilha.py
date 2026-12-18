# -*- coding: utf-8 -*-
"""
Prova a regra da trilha completa (make status / make progresso):
a conclusao da trilha exige so as etapas que CONTAM para a disciplina; as
EXTRAS (como a 10) sao opcionais e nao prendem a conclusao.

    python manutencao/conferir_trilha.py

Chama a funcao real do placar (liga.progresso.completa) com o resultado das
conferencias controlado: nenhuma conferencia de verdade e feita.
"""
import sys
from unittest import mock

from liga import progresso
from liga.etapas import ETAPAS, EXTRAS, conta

V, R, F = "\033[92m", "\033[91m", "\033[0m"
PRONTAS = [n for n, _, _, ok in ETAPAS if ok]
CONTAM = [n for n in PRONTAS if conta(n)]
erros = []


def completa_com(feitas):
    feitas = set(feitas)
    with mock.patch.object(progresso, "conferiu", lambda n, *a, **k: n in feitas):
        return progresso.completa()


# a 10 e a unica extra prevista no desenho aprovado
if EXTRAS != (10,):
    erros.append("as etapas extras deviam ser (10,), e sao %r" % (EXTRAS,))

# tudo que conta feito, e a 10 (extra) NAO feita: a trilha esta completa
tudo_menos_10 = [n for n in PRONTAS if n != 10]
if not completa_com(tudo_menos_10):
    erros.append("tudo que conta feito e a 10 nao feita devia dar trilha completa")

# faltando a etapa 13 (que conta): a trilha NAO esta completa
sem_13 = [n for n in tudo_menos_10 if n != 13]
if completa_com(sem_13):
    erros.append("faltando a etapa 13 (que conta), a trilha nao devia estar completa")

# so a extra (10) feita nao basta para completar
if completa_com([10]):
    erros.append("so a extra (10) feita nao devia dar trilha completa")

print("etapas que contam: %s   extras: %s" % (CONTAM, list(EXTRAS)))
for e in erros:
    print("%s❌%s %s" % (R, F, e))
if erros:
    sys.exit(1)
print("%s✅ a trilha completa exige so as etapas que contam; a 10 e opcional.%s" % (V, F))
