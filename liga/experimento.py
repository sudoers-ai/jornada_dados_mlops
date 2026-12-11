# -*- coding: utf-8 -*-
"""
O caderno de laboratorio: cada tentativa vira um RUN no MLflow.

    r = validar(pipeline, X, y)
    registrar_run("imputacao", etapa=2, resultado=r,
                  params={"imputacao_num": "mediana + indicador"}, pipeline=pipeline)

Sao as mesmas quatro chamadas do MLflow que voce escreve a mao na etapa 1:
set_experiment, start_run, log_params e log_metrics.
"""
import logging
import os

import mlflow

from liga.banco import C, F, V

logging.getLogger("mlflow").setLevel(logging.ERROR)

EXPERIMENTO = "antifraude"      # o experimento (a "pasta" dos runs) no MLflow
MODELO = "antifraude"           # o nome do modelo no Model Registry


def endereco_mlflow():
    """O endereco do MLflow para abrir no navegador."""
    return "http://localhost:%s" % os.getenv("PORTA_MLFLOW", "5050")


def preparar():
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000"))
    return mlflow.set_experiment(EXPERIMENTO)


def registrar_run(nome, etapa, resultado=None, params=None, metricas=None, pipeline=None, tags=None,
                  mostrar=True):
    """
    Grava um run no experimento `antifraude`.

      nome       como o run aparece no MLflow (ex.: "imputacao")
      etapa      o numero da etapa da trilha (vira a tag `etapa`)
      resultado  o que o `validar` devolveu (as medidas viram metricas)
      params     o que voce quer lembrar da tentativa (dicionario)
      pipeline   se passado, o desenho do pipeline e guardado como artefato
    Devolve o run_id.
    """
    preparar()
    with mlflow.start_run(run_name=nome) as run:
        mlflow.set_tags({"etapa": str(etapa), **(tags or {})})
        if params:
            mlflow.log_params(params)
        if resultado is not None:
            mlflow.log_metrics(resultado.metricas())
        if metricas:
            mlflow.log_metrics(metricas)
        if pipeline is not None:
            mlflow.log_text(repr(pipeline), "pipeline.txt")
    if mostrar:
        print("%s✅ run '%s' gravado no MLflow%s %s(%s, experimento %s)%s"
              % (V, nome, F, C, endereco_mlflow(), EXPERIMENTO, F))
    return run.info.run_id


# O MLflow guarda o modelo no formato skops, que so carrega tipos conhecidos.
# Estes sao os nossos: as duas classes da disciplina e as pecas internas das
# arvores. Declarar a lista e dizer "confio nisto, e em mais nada".
TIPOS_CONFIAVEIS = [
    "liga.features.CriarFeatures", "liga.codificacao.TargetEncodingTemporal", "numpy.dtype",
    "sklearn.tree._tree.Tree",
    "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor",
    "sklearn.ensemble._hist_gradient_boosting.binning._BinMapper",
    "sklearn._loss.link.Interval", "sklearn._loss.link.LogitLink", "sklearn._loss.loss.HalfBinomialLoss",
    "sklearn._loss._loss.CyHalfBinomialLoss",
]


def salvar_modelo(pipeline, X_exemplo):
    """Guarda o pipeline treinado no run atual, com a assinatura (o contrato de entrada e saida)."""
    from mlflow.models import infer_signature
    exemplo = X_exemplo.head(5)
    return mlflow.sklearn.log_model(
        pipeline, name="modelo",
        signature=infer_signature(exemplo, pipeline.predict_proba(exemplo)[:, 1]),
        skops_trusted_types=TIPOS_CONFIAVEIS,
        pip_requirements=["scikit-learn==1.7.2", "pandas==2.2.3", "numpy==2.1.3"])


def registrar_versao(nome, etapa, pipeline, X, threshold, descricao, metricas=None, params=None):
    """
    Guarda o modelo num run e cria uma VERSAO dele no Model Registry, com o
    threshold e a descricao como tags da versao. Devolve a versao.
    """
    from mlflow import MlflowClient
    preparar()
    with mlflow.start_run(run_name=nome) as run:
        mlflow.set_tag("etapa", str(etapa))
        if params:
            mlflow.log_params(params)
        if metricas:
            mlflow.log_metrics(metricas)
        mlflow.log_metric("threshold", threshold)
        info = salvar_modelo(pipeline, X)
    v = mlflow.register_model(info.model_uri, MODELO,
                              tags={"threshold": repr(float(threshold)), "descricao": descricao})
    MlflowClient().update_model_version(MODELO, v.version, description=descricao)
    print("%s✅ versão %s de '%s' registrada%s %s(%s, threshold %.3f)%s"
          % (V, v.version, MODELO, F, C, descricao, threshold, F))
    return v.version
