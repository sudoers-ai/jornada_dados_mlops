# -*- coding: utf-8 -*-
"""
Os testes do modelo exportado (servico/modelo). Dois tipos:

  qualidade      um piso, medido no conjunto de teste: abaixo dele, nao vai para producao
  comportamento  o que o modelo TEM que fazer, seja qual for o algoritmo
"""
import numpy as np
import pandas as pd

from liga.validacao import medir

# a prova final de jornada_dados_ml mediu AP 0,757 no teste: o piso deixa folga para o acaso
AP_MINIMO = 0.70


def test_qualidade_minima_no_teste(modelo, teste):
    X, y = teste
    m = medir(y, modelo.predict_proba(X)[:, 1])
    assert m["ap"] >= AP_MINIMO, "AP %.3f abaixo do piso %.2f" % (m["ap"], AP_MINIMO)


def test_a_fila_de_revisao_cabe_na_equipe(modelo, meta, teste):
    # a equipe revisa 10% dos pedidos; o threshold da versao tem que dar algo perto disso
    X, _ = teste
    fila = (modelo.predict_proba(X)[:, 1] >= meta["threshold"]).mean()
    assert 0.05 <= fila <= 0.20, "o threshold manda %.0f%% dos pedidos para revisão" % (100 * fila)


def test_a_nota_nao_depende_do_numero_do_pedido(modelo, teste):
    X, _ = teste
    amostra = X.head(50)
    outra = amostra.assign(id_pedido=amostra["id_pedido"] + 10**6, id_pessoa=amostra["id_pessoa"] + 10**6)
    np.testing.assert_allclose(modelo.predict_proba(amostra)[:, 1], modelo.predict_proba(outra)[:, 1])


def test_compra_suspeita_tem_nota_maior(modelo, teste):
    # os pedidos mais tranquilos do teste, refeitos com os sinais classicos de fraude
    X, _ = teste
    notas = modelo.predict_proba(X)[:, 1]
    calmos = X.iloc[np.argsort(notas)[:20]]
    suspeitos = calmos.assign(
        dt_venda=calmos["dt_venda"].dt.normalize() + pd.Timedelta(hours=3),
        forma_pagamento="cartao_credito", dispositivo_modelo=np.nan, dispositivo_sistema=np.nan,
        is_dispositivo_novo=1.0, qtd_outras_contas_no_dispositivo=4.0)
    assert modelo.predict_proba(suspeitos)[:, 1].mean() > modelo.predict_proba(calmos)[:, 1].mean()
