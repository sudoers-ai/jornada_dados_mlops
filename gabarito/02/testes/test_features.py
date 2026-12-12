# -*- coding: utf-8 -*-
"""
Os testes das features (liga/features.py). Cada regra de negocio da etapa 3
de jornada_dados_ml vira uma afirmacao que o computador confere sozinho.
"""
import numpy as np
import pandas as pd

from liga.features import criar_features


def linha(**mudancas):
    """Um pedido minimo, com so as colunas que as features usam."""
    base = {"dt_venda": "2026-09-01 14:00", "valor_total": 100.0, "qtd_itens": 2,
            "valor_medio_pedido": 50.0, "forma_pagamento": "pix"}
    X = pd.DataFrame([{**base, **mudancas}])
    X["dt_venda"] = pd.to_datetime(X["dt_venda"])
    return X


def f(**mudancas):
    """As features de um pedido, como uma linha so."""
    return criar_features(linha(**mudancas)).iloc[0]


def test_a_hora_e_um_circulo():
    # 23h e 0h sao vizinhas; 23h e 12h, nao
    h23, h0, h12 = f(dt_venda="2026-09-01 23:00"), f(dt_venda="2026-09-01 00:00"), f(dt_venda="2026-09-01 12:00")

    def distancia(a, b):
        return np.hypot(a.hora_sen - b.hora_sen, a.hora_cos - b.hora_cos)

    assert distancia(h23, h0) < distancia(h23, h12)
    # 6h e um quarto do dia: o seno vale 1
    assert np.isclose(f(dt_venda="2026-09-01 06:00").hora_sen, 1.0)


def test_madrugada_vai_ate_4h59():
    assert f(dt_venda="2026-09-01 04:59").is_madrugada == 1
    assert f(dt_venda="2026-09-01 05:00").is_madrugada == 0


def test_fim_de_semana():
    assert f(dt_venda="2026-09-05 10:00").is_fim_semana == 1      # sabado
    assert f(dt_venda="2026-09-07 10:00").is_fim_semana == 0      # segunda


def test_razao_e_valor_por_item():
    r = f(valor_total=300.0, qtd_itens=3, valor_medio_pedido=100.0)
    assert r.razao_valor_vs_media == 3
    assert r.valor_por_item == 100


def test_primeira_compra_nao_tem_razao():
    # sem historico nao ha media: o certo e faltar, e nao inventar um numero
    assert np.isnan(f(valor_medio_pedido=np.nan).razao_valor_vs_media)


def test_madrugada_no_credito_precisa_das_duas_coisas():
    assert f(dt_venda="2026-09-01 03:00", forma_pagamento="cartao_credito").madrugada_no_credito == 1
    assert f(dt_venda="2026-09-01 03:00", forma_pagamento="pix").madrugada_no_credito == 0
    assert f(dt_venda="2026-09-01 15:00", forma_pagamento="cartao_credito").madrugada_no_credito == 0


def test_nao_altera_o_pedido_original():
    X = linha()
    antes = X.copy()
    criar_features(X)
    pd.testing.assert_frame_equal(X, antes)
