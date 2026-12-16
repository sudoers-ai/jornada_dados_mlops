# -*- coding: utf-8 -*-
"""
O que os scripts Python dos chamados usam. Rodam no container do Jupyter
(o scripts/cenario.sh chama docker compose exec jupyter python ...), na raiz
do repositorio, e falam com o motor por linhas:

  "+ texto"   passou      "- texto"   falhou      "! texto"   falta um pre-requisito
"""
import json
import sys
from pathlib import Path

import requests

ESTADO = Path(".cenarios")
PRODUCAO = "http://proxy:80"     # a porta 8200 da sua maquina, vista de dentro da rede do Docker


def ok(texto):
    print("+ " + texto, flush=True)


def erro(texto):
    print("- " + texto, flush=True)


def recusa(texto):
    print("! " + texto, flush=True)
    sys.exit(0)


def ler(nome):
    return json.loads((ESTADO / nome).read_text(encoding="utf-8"))


def gravar(nome, dados):
    ESTADO.mkdir(exist_ok=True)
    (ESTADO / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def pontuar(pedidos):
    """POST /predict na producao, pelo proxy. Devolve a resposta, sem levantar erro."""
    return requests.post(PRODUCAO + "/predict", json={"pedidos": pedidos}, timeout=60)


def versao_no_ar():
    return str(requests.get(PRODUCAO + "/modelo", timeout=10).json()["versao"])


def champion():
    from mlflow import MlflowClient
    from liga.experimento import MODELO
    return MlflowClient().get_model_version_by_alias(MODELO, "champion").version
