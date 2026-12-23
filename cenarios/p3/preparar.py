# -*- coding: utf-8 -*-
"""
p3: a semana da campanha chega pela producao e fica na ml.producao (e dela que o
make vigiar le). A semana que estava la fica guardada em .cenarios/, para o desfazer.
"""
import contextlib
import io

import pandas as pd

from cenarios.comum import ESTADO, recusa
from cenarios.p3.campanha import campanha, relatorio
from liga import semana as s
from liga import vigia
from liga.banco import sql

try:
    regras = vigia.ler_regras()
except vigia.VigiaInvalido as e:
    recusa("%s (este chamado é do vigia da etapa 8). 🧭 Travou? Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=8` para ver o que falta e peça ajuda na Recepção da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta." % e)


def pct(x):
    return ("%.1f%%" % (100 * x)).replace(".", ",")


normal = relatorio("normal")
if not regras["fila_minima"] <= normal["fila"] <= regras["fila_maxima"]:
    recusa("Na semana normal, a produção (versão %s) põe %s dos pedidos na fila, fora das regras do vigia (%s a %s):"
           " termine o ciclo da etapa 8 antes (make conferir e=8)"
           % (normal["versao"], pct(normal["fila"]), pct(regras["fila_minima"]), pct(regras["fila_maxima"])))

# a semana que estava na ml.producao, para o desfazer devolver
try:
    antes = sql("SELECT * FROM ml.producao")
except Exception:                                        # noqa: BLE001
    antes = pd.DataFrame()
if not antes.empty and str(antes["semana"].iloc[0]) != "campanha":
    ESTADO.mkdir(exist_ok=True)
    antes.to_pickle(ESTADO / "p3.producao.pkl")

# a campanha passa pelo proxy, como no checkout, e vai para a ml.producao
X = campanha()
s.pedidos = lambda tipo: X
with contextlib.redirect_stdout(io.StringIO()):
    s.chegar("campanha")
