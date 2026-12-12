# -*- coding: utf-8 -*-
"""
A API da imagem de PRODUCAO do antifraude (etapa 1).

    GET  /health     esta viva? que versao?
    GET  /modelo     tudo o que a imagem sabe sobre o modelo que carrega
    POST /predict    pontua pedidos
    GET  /metrics    os contadores que o Prometheus le (etapa 7)
    GET  /docs       a documentacao interativa

Compare com api/app.py, a API de jornada_dados_ml:

                        api/ (antes)                        servico/ (esta)
  o modelo vem          do MLflow, quando a API sobe        de dentro da imagem
  sem o MLflow          sobe sem modelo                     funciona igual
  trocar de versao      mover o alias e chamar /recarregar  trocar de imagem
  o que esta no ar      o que o alias apontava quando       a imagem vN, que nunca muda
                        alguem chamou /recarregar
  bibliotecas           a caixa de ferramentas inteira      so as necessarias para prever

O pedido passa pelo MESMO contrato do treino (liga.contrato) e pelo MESMO
pipeline (liga.features, liga.codificacao), copiados para dentro da imagem.
"""
import hashlib
import json
import os
import sys
import threading
import time
from pathlib import Path

from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from skops.io import load

from liga.confianca import TIPOS_CONFIAVEIS
from liga.contrato import Entrada, Nota, Saida, quadro

PASTA = Path(__file__).resolve().parent / "modelo"


def carregar(pasta=PASTA):
    """
    Le o modelo da pasta da imagem. Antes de carregar, confere o sha256: um
    arquivo trocado ou corrompido nao vira modelo em producao.

    A lista de tipos confiaveis que vale e a do CODIGO (liga/confianca.py), e
    nao a do modelo.json: quem troca o modelo pode trocar o json junto.
    """
    meta = json.loads((pasta / "modelo.json").read_text(encoding="utf-8"))
    arquivo = pasta / meta["arquivo"]
    if hashlib.sha256(arquivo.read_bytes()).hexdigest() != meta["sha256"]:
        raise RuntimeError("o arquivo %s não é o que foi exportado (sha256 diferente)" % arquivo.name)
    extras = sorted(set(meta.get("tipos_confiaveis", [])) - set(TIPOS_CONFIAVEIS))
    if extras:
        raise RuntimeError("o modelo.json pede confiança em tipos que o código não conhece: %s" % ", ".join(extras))
    # skops so monta os tipos da lista: os do scikit-learn e os da liga
    return meta, load(arquivo, trusted=TIPOS_CONFIAVEIS)


META, MODELO = carregar()
# LOG_PREDICOES=1: cada nota vira uma linha JSON no log do container (o desafiante da etapa 6 usa)
ANOTAR = os.getenv("LOG_PREDICOES") == "1"
_TRAVA = threading.Lock()       # os pedidos chegam em paralelo: uma linha inteira de cada vez

# as metricas que o Prometheus le em /metrics (etapa 7)
PREDICOES = Counter("antifraude_predicoes_total", "Pedidos pontuados, por versão e decisão", ["versao", "revisar"])
NOTA = Histogram("antifraude_probabilidade", "A probabilidade de fraude que o modelo deu", ["versao"],
                 buckets=(.02, .05, .1, .15, .2, .3, .5, .7, .9))
LATENCIA = Histogram("antifraude_latencia_segundos", "Tempo para pontuar um POST /predict", ["versao"],
                     buckets=(.01, .025, .05, .1, .2, .3, .5, 1, 2, 5))

app = FastAPI(
    title="Liga Sudoers - antifraude (imagem de produção)",
    version=META["versao"],
    description="A versão %s do modelo `%s`, dentro da imagem. Não fala com o MLflow." % (META["versao"], META["modelo"]),
)


def pontuar(X):
    """As probabilidades de fraude de um DataFrame ja arrumado."""
    return MODELO.predict_proba(X)[:, 1]


@app.get("/health", summary="Está viva? Que versão?")
def health():
    return {"status": "ok", "modelo": META["modelo"], "versao": META["versao"]}


@app.get("/modelo", summary="O que a imagem sabe sobre o modelo")
def modelo():
    campos = ("modelo", "versao", "alias", "descricao", "threshold", "run_id", "sha256", "exportado_em")
    return {**{k: META[k] for k in campos}, "origem": "imagem"}


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/predict", response_model=Saida, summary="Pontua pedidos")
def predict(entrada: Entrada):
    inicio = time.perf_counter()
    probabilidades = pontuar(quadro(entrada))
    t = META["threshold"]
    resultados = [Nota(id_pedido=p.id_pedido, probabilidade=float(pr), revisar=bool(pr >= t))
                  for p, pr in zip(entrada.pedidos, probabilidades)]
    if ANOTAR:
        linhas = "".join(json.dumps({"evento": "predicao", "versao": META["versao"], "id_pedido": n.id_pedido,
                                     "probabilidade": n.probabilidade, "revisar": n.revisar}) + "\n"
                         for n in resultados)
        with _TRAVA:
            sys.stdout.write(linhas)
            sys.stdout.flush()
    v = META["versao"]
    for n in resultados:
        PREDICOES.labels(v, "sim" if n.revisar else "nao").inc()
        NOTA.labels(v).observe(n.probabilidade)
    LATENCIA.labels(v).observe(time.perf_counter() - inicio)
    return Saida(modelo=META["modelo"], alias=META["alias"], versao=v, threshold=t, resultados=resultados)
