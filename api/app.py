# -*- coding: utf-8 -*-
"""
A API de jornada_dados_ml, como voce a deixou na etapa 10: le o modelo do
MLflow na hora de subir. Nesta disciplina ela e o "antes". A etapa 1 mostra
os limites dela e constroi a imagem de producao (servico/).

A API do antifraude: recebe pedidos, devolve a probabilidade de fraude e a
decisao (revisar ou nao).

    GET  /health            a API esta viva? tem modelo carregado?
    GET  /modelo            que versoes estao sendo servidas, e com que threshold
    POST /predict           pontua pedidos com o @champion (ou ?alias=challenger)
    POST /recarregar        le o Model Registry de novo (depois de promover uma versao)
    GET  /docs              a documentacao interativa (Swagger): teste pelo navegador

Tres ideias que valem para qualquer API de modelo:

  1. A API NAO conhece o modelo: ela conhece um NOME e um ALIAS no MLflow
     (models:/antifraude@champion). Trocar o modelo em producao e mover o
     alias; nenhuma linha daqui muda.
  2. O threshold viaja COM a versao (uma tag no registry), nao fica solto
     num arquivo. Modelo e threshold sao um par: um nao vale sem o outro.
  3. O pedido passa pela MESMA funcao de tipos do treino (liga.contrato.arrumar)
     e pelo MESMO pipeline (imputacao, features, codificacao, escala). Nada e
     recalculado a mao aqui: e o que evita a diferenca entre treino e producao.
"""
import os
import time
from contextlib import asynccontextmanager

import mlflow
from fastapi import FastAPI, HTTPException, Query
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from liga.contrato import Entrada, Nota, Saida, quadro
from liga.experimento import MODELO

MLFLOW = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")
mlflow.set_tracking_uri(MLFLOW)
ALIASES = ("champion", "challenger")


@asynccontextmanager
async def ao_subir(_):
    for alias in ALIASES:
        try:
            carregar(alias)
        except Exception:           # noqa: BLE001  (sem modelo ainda: a API sobe mesmo assim)
            pass
    yield


app = FastAPI(
    title="Liga Sudoers - API do antifraude",
    version="1.0.0",
    lifespan=ao_subir,
    description="Serve o modelo `antifraude` registrado no MLflow (a API de jornada_dados_ml).",
)


# ------------------------------------------------------ o modelo em memoria
_carregados = {}        # alias -> {"modelo", "versao", "threshold", "run_id", "carregado_em"}


def carregar(alias):
    """Le do Model Registry a versao que o alias aponta. Devolve None se o alias nao existir."""
    cliente = MlflowClient(tracking_uri=MLFLOW)
    try:
        mv = cliente.get_model_version_by_alias(MODELO, alias)
    except MlflowException:
        _carregados.pop(alias, None)
        return None
    if "threshold" not in mv.tags:
        raise HTTPException(503, "A versão %s (@%s) não tem a tag 'threshold'. Rode: make ponto-de-partida"
                            % (mv.version, alias))
    _carregados[alias] = {
        "modelo": mlflow.sklearn.load_model("models:/%s@%s" % (MODELO, alias)),
        "versao": str(mv.version),
        "threshold": float(mv.tags["threshold"]),
        "run_id": mv.run_id,
        "descricao": mv.tags.get("descricao", ""),
        "carregado_em": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    return _carregados[alias]


def obter(alias):
    item = _carregados.get(alias) or carregar(alias)
    if item is None:
        raise HTTPException(
            503, "Nenhuma versão do modelo '%s' tem o alias @%s no MLflow. "
                 "Rode: make ponto-de-partida" % (MODELO, alias))
    return item


def _resumo(alias):
    item = _carregados.get(alias)
    if not item:
        return None
    return {k: item[k] for k in ("versao", "threshold", "run_id", "descricao", "carregado_em")}


# ------------------------------------------------------------- as rotas
@app.get("/health", summary="A API está viva? Tem modelo carregado?")
def health():
    campeao = _carregados.get("champion")
    return {"status": "ok", "modelo_carregado": campeao is not None,
            "versao": campeao["versao"] if campeao else None,
            "aviso": None if campeao else "sem modelo: rode make ponto-de-partida"}


@app.get("/modelo", summary="Que versões estão sendo servidas")
def modelo():
    return {"modelo": MODELO, "mlflow": MLFLOW, **{a: _resumo(a) for a in ALIASES}}


@app.post("/recarregar", summary="Lê o Model Registry de novo")
def recarregar():
    """Chame depois de mover um alias no MLflow (promover ou voltar uma versão)."""
    for alias in ALIASES:
        carregar(alias)
    return modelo()


@app.post("/predict", response_model=Saida, summary="Pontua pedidos")
def predict(entrada: Entrada,
            alias: str = Query("champion", pattern="^(champion|challenger)$",
                               description="qual versão usar: a campeã ou a desafiante")):
    item = obter(alias)
    X = quadro(entrada)
    probabilidades = item["modelo"].predict_proba(X)[:, 1]
    return Saida(
        modelo=MODELO, alias=alias, versao=item["versao"], threshold=item["threshold"],
        resultados=[Nota(id_pedido=p.id_pedido, probabilidade=float(pr), revisar=bool(pr >= item["threshold"]))
                    for p, pr in zip(entrada.pedidos, probabilidades)])
