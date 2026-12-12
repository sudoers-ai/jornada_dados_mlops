# -*- coding: utf-8 -*-
"""
Apaga o modelo `antifraude` e os runs do experimento no MLflow (e os do vigia,
da etapa 8, e os do placar, da etapa 11), a semana que chegou (ml.producao) e a
trilha de auditoria:  make recomecar
"""
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from liga.banco import F, V, executar
from liga.experimento import EXPERIMENTO, MODELO, preparar


def limpar():
    preparar()
    c = MlflowClient()
    try:
        c.delete_registered_model(MODELO)
    except MlflowException:
        pass
    for nome in (EXPERIMENTO, "vigia", "placar"):
        exp = c.get_experiment_by_name(nome)
        if exp is None:
            continue
        token = None
        while True:
            runs = c.search_runs([exp.experiment_id], max_results=500, page_token=token)
            for r in runs:
                c.delete_run(r.info.run_id)
            token = runs.token
            if not token:
                break
    executar("DROP TABLE IF EXISTS ml.producao; DROP SCHEMA IF EXISTS governanca CASCADE", mostrar=False)
    print("%s✅ MLflow limpo:%s sem runs e sem versões de '%s'" % (V, F, MODELO))


if __name__ == "__main__":
    limpar()
