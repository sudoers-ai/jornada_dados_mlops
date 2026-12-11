# -*- coding: utf-8 -*-
"""
A API da imagem de PRODUCAO do antifraude (etapa 1).

    GET  /health     esta viva? que versao?
    GET  /modelo     tudo o que a imagem sabe sobre o modelo que carrega
    POST /predict    pontua pedidos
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
from pathlib import Path

from fastapi import FastAPI
from skops.io import load

from liga.contrato import Entrada, Nota, Saida, quadro

PASTA = Path(__file__).resolve().parent / "modelo"


def carregar(pasta=PASTA):
    """
    Le o modelo da pasta da imagem. Antes de carregar, confere o sha256: um
    arquivo trocado ou corrompido nao vira modelo em producao.
    """
    meta = json.loads((pasta / "modelo.json").read_text(encoding="utf-8"))
    arquivo = pasta / meta["arquivo"]
    if hashlib.sha256(arquivo.read_bytes()).hexdigest() != meta["sha256"]:
        raise RuntimeError("o arquivo %s não é o que foi exportado (sha256 diferente)" % arquivo.name)
    # skops so monta os tipos que alguem declarou confiaveis: os do scikit-learn e os da liga
    return meta, load(arquivo, trusted=meta["tipos_confiaveis"])


META, MODELO = carregar()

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


@app.post("/predict", response_model=Saida, summary="Pontua pedidos")
def predict(entrada: Entrada):
    probabilidades = pontuar(quadro(entrada))
    t = META["threshold"]
    return Saida(
        modelo=META["modelo"], alias=META["alias"], versao=META["versao"], threshold=t,
        resultados=[Nota(id_pedido=p.id_pedido, probabilidade=float(pr), revisar=bool(pr >= t))
                    for p, pr in zip(entrada.pedidos, probabilidades)])
