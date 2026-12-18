# -*- coding: utf-8 -*-
"""s1: os aliases que ainda apontam para a versao que entrou por fora voltam para a de antes."""
import os

from mlflow import MlflowClient

from cenarios.comum import ESTADO
from liga.auditoria import _atual, _ultimo, mover, trilha
from liga.experimento import MODELO, preparar

e = dict(linha.split("=", 1) for linha in (ESTADO / "s1.env").read_text(encoding="utf-8").split())
preparar()
cliente = MlflowClient()
t = trilha()
for alias, volta in (("champion", e["CAMP"]), ("anterior", e["ANT"])):
    if _atual(cliente, alias) != e["X"]:
        continue
    ultimo = _ultimo(t, alias)
    if ultimo is not None and str(ultimo["para"]) == volta:
        cliente.set_registered_model_alias(MODELO, alias, volta)     # a trilha ja diz isso: so o MLflow volta
    else:
        os.environ.setdefault("QUEM", "make cenario c=0")
        mover(cliente, alias, volta, "make cenario c=0: desfaz o chamado s1")
    print("  O @%s voltou para a versão %s." % (alias, volta))
