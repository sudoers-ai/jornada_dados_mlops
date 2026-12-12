# -*- coding: utf-8 -*-
"""
As pecas que os testes compartilham. O pytest le este arquivo sozinho: um
teste que pede `modelo` como argumento recebe o modelo pronto.

    modelo    o modelo de servico/modelo, carregado como a imagem carrega
    meta      o servico/modelo/modelo.json (versao, threshold, sha256...)
    cliente   a API da imagem (servico/app.py), chamada sem subir servidor
    teste     X, y do conjunto de teste do Data Warehouse

`scope="session"`: cada peca e montada uma vez so, e nao uma vez por teste.
"""
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# a mesma pedra de toque da etapa 1: sem o modelo exportado, nao ha o que testar
if not os.path.exists(os.path.join(RAIZ, "servico", "modelo", "modelo.json")):
    pytest.exit("servico/modelo está vazia: rode antes  make exportar", returncode=4)


@pytest.fixture(scope="session")
def modelo_e_meta():
    from servico.app import carregar
    meta, modelo = carregar()
    return modelo, meta


@pytest.fixture(scope="session")
def modelo(modelo_e_meta):
    return modelo_e_meta[0]


@pytest.fixture(scope="session")
def meta(modelo_e_meta):
    return modelo_e_meta[1]


@pytest.fixture(scope="session")
def cliente():
    from fastapi.testclient import TestClient
    from servico.app import app
    return TestClient(app)


@pytest.fixture(scope="session")
def teste():
    from liga.dados import dados_de_teste
    return dados_de_teste()
