# -*- coding: utf-8 -*-
"""p3: se a ml.producao ainda tem a semana da campanha, volta a semana que estava la antes do chamado."""
import pandas as pd

from cenarios.comum import ESTADO
from liga.banco import motor, sql

guardada = ESTADO / "p3.producao.pkl"
try:
    agora = sql("SELECT semana FROM ml.producao LIMIT 1")
except Exception:                                        # noqa: BLE001
    agora = pd.DataFrame()
if guardada.exists() and not agora.empty and str(agora["semana"].iloc[0]) == "campanha":
    antes = pd.read_pickle(guardada)
    antes.to_sql("producao", motor(), schema="ml", if_exists="replace", index=False)
    print("  A ml.producao voltou a ter a semana '%s' (a de antes do chamado)." % antes["semana"].iloc[0])
