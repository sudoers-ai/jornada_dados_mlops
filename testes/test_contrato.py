# -*- coding: utf-8 -*-
"""
Os testes do contrato (liga/contrato.py): o pedido que chega em JSON vira a
linha que o modelo espera.

Este arquivo vem pronto, como exemplo. Repare no formato: cada teste e uma
funcao `test_...` com um nome que diz a regra, e um `assert` que so passa se
a regra valer. Os outros tres (features, modelo e API) voce escreve na etapa 2.
"""
import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from liga.contrato import COLUNAS, Entrada, arrumar, quadro

PEDIDO = {"id_pedido": 1, "dt_venda": "2026-09-01T14:20:00", "valor_total": 1200.0, "qtd_itens": 2,
          "forma_pagamento": "pix", "is_dispositivo_novo": False, "is_fora_da_area": True}


def pedido(**mudancas):
    return {**PEDIDO, **mudancas}


def test_booleanos_viram_zero_ou_um():
    X = arrumar(pd.DataFrame([{"is_fora_da_area": True, "is_dispositivo_novo": False}]))
    assert X["is_fora_da_area"].tolist() == [1.0]
    assert X["is_dispositivo_novo"].tolist() == [0.0]
    assert X["is_fora_da_area"].dtype == float


def test_categoria_nula_vira_nan():
    X = arrumar(pd.DataFrame([{"dispositivo_modelo": None, "forma_pagamento": "pix"}]))
    assert pd.isna(X.loc[0, "dispositivo_modelo"])
    assert X.loc[0, "forma_pagamento"] == "pix"


def test_dt_venda_vira_data_e_hora():
    X = arrumar(pd.DataFrame([{"dt_venda": "2026-09-01T03:10:00"}]))
    assert X.loc[0, "dt_venda"].hour == 3


def test_quadro_tem_todas_as_colunas_na_ordem_do_treino():
    X = quadro(Entrada(pedidos=[pedido()]))
    assert list(X.columns) == COLUNAS


def test_campo_que_nao_veio_vira_nan():
    X = quadro(Entrada(pedidos=[pedido()]))      # o pedido nao manda peso_kg
    assert np.isnan(X.loc[0, "peso_kg"])


def test_pedido_sem_itens_e_recusado():
    with pytest.raises(ValidationError):
        Entrada(pedidos=[pedido(qtd_itens=0)])
