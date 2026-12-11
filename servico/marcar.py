# -*- coding: utf-8 -*-
"""
Anota no Model Registry em que imagem uma versao foi empacotada:

    versao 1 ── imagem         jornada_dados_mlops/antifraude:v1
             ├─ imagem_id      sha256:...
             └─ imagem_commit  o commit do codigo que foi para dentro dela

O `make imagem` chama este script depois do `docker build`. E a linhagem nos
dois sentidos: da imagem se chega a versao (o label liga.modelo.versao), e da
versao se chega a imagem (estas tags, visiveis no MLflow).

    python -m servico.marcar <versao> <tag> <id> <commit>
"""
import sys

from mlflow import MlflowClient

from liga.banco import F, V
from liga.experimento import MODELO, preparar


def marcar(versao, tag, id_imagem, commit):
    preparar()
    cliente = MlflowClient()
    for chave, valor in (("imagem", tag), ("imagem_id", id_imagem), ("imagem_commit", commit)):
        cliente.set_model_version_tag(MODELO, versao, chave, valor)
    print("%s✅ versão %s anotada no MLflow:%s imagem %s" % (V, versao, F, tag))


if __name__ == "__main__":
    marcar(*sys.argv[1:5])
