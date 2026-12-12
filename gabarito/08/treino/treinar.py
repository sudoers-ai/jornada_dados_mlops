# -*- coding: utf-8 -*-
"""
make treinar: le a receita, treina, mede e registra uma versao nova no MLflow.

Tudo o que decide o modelo fica guardado no run: a receita (params), as
medidas (metrics) e as impressoes digitais dos dados, do codigo e do commit
(tags). Com elas, qualquer pessoa refaz o mesmo modelo: make reproduzir v=N.
"""
import sys

import mlflow
import numpy as np
from mlflow import MlflowClient

from liga import receita as rc
from liga.dados import dados_de_teste
from liga.experimento import MODELO, preparar, salvar_modelo
from liga.validacao import medir, validar


def treinar(caminho="treino/params.yaml"):
    # 1. a receita e os dados que ela pede
    receita = rc.ler(caminho)
    X, y = rc.dados(receita)
    print("receita: %s, semente %s, %d pedidos (%s)"
          % (receita["modelo"], receita["semente"], len(X), "+".join(receita["dados"]["particoes"])))

    # 2. a validacao cruzada temporal mede e escolhe o threshold (a fila da equipe)
    pipe = rc.montar(receita)
    cv = validar(pipe, X, y, mostrar=False)
    threshold = float(np.nanquantile(cv.oof, 1 - receita["threshold"]["fila"]))

    # 3. o modelo final, com todos os dados da receita
    modelo = pipe.fit(X, y)
    if receita["threshold"].get("referencia") == "semana":     # etapa 8: o corte sai da semana que chegou
        threshold = rc.corte_da_semana(modelo, receita["threshold"]["fila"])
    metricas = {**cv.metricas(), "threshold": threshold}
    if "teste" not in receita["dados"]["particoes"]:      # o teste so vale se o modelo nao o viu
        Xt, yt = dados_de_teste()
        metricas.update({"teste_" + k: v for k, v in medir(yt, modelo.predict_proba(Xt)[:, 1]).items()})

    # 4. o run: a receita, as medidas, as impressoes digitais e o modelo
    preparar()
    with mlflow.start_run(run_name="treinar"):
        mlflow.set_tags({"etapa": "3", **rc.impressoes(X, y, receita)})
        mlflow.log_params(rc.achatar(receita))
        mlflow.log_dict(receita, "receita.yaml")
        mlflow.log_metrics(metricas)
        info = salvar_modelo(modelo, X)

    # 5. a versao no Model Registry, com o threshold, e o alias da receita
    descricao = "%s (make treinar)" % receita["modelo"]
    v = mlflow.register_model(info.model_uri, MODELO, tags={"threshold": repr(threshold), "descricao": descricao})
    cliente = MlflowClient()
    cliente.update_model_version(MODELO, v.version, description=descricao)
    cliente.set_registered_model_alias(MODELO, receita["alias"], v.version)

    print("✅ versão %s registrada como @%s (AP %.3f na validação, threshold %.3f)"
          % (v.version, receita["alias"], cv.ap, threshold))
    return v.version


if __name__ == "__main__":
    treinar(*sys.argv[1:2])         # make treinar receita=treino/outra.yaml treina outra receita
