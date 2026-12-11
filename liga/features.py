# -*- coding: utf-8 -*-
"""
As features derivadas da etapa 3.

Por que um transformador em um arquivo, e nao celulas soltas no notebook?
Porque ele vai DENTRO do pipeline: o treino, a validacao e a API executam
exatamente o mesmo codigo. Feature calculada em dois lugares diferentes
e uma das causas mais comuns de modelo bom no notebook e ruim em producao.

Todas usam so colunas do proprio pedido: nao aprendem nada com os dados
(o `fit` nao guarda nada) e, por isso, nao tem como vazar informacao.
"""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

FEATURES_CRIADAS = ["hora_sen", "hora_cos", "is_madrugada", "is_fim_semana",
                    "log_valor", "razao_valor_vs_media", "valor_por_item", "madrugada_no_credito"]


def criar_features(X):
    """Devolve X com as oito colunas novas."""
    X = X.copy()
    hora = X["dt_venda"].dt.hour
    # a hora e um circulo: 23h e 0h sao vizinhas. Seno e cosseno preservam isso
    X["hora_sen"] = np.sin(2 * np.pi * hora / 24)
    X["hora_cos"] = np.cos(2 * np.pi * hora / 24)
    X["is_madrugada"] = (hora < 5).astype(float)
    X["is_fim_semana"] = (X["dt_venda"].dt.dayofweek >= 5).astype(float)
    # o valor tem cauda longa: o log aproxima os extremos
    X["log_valor"] = np.log1p(X["valor_total"])
    # quanto este pedido foge do que o cliente costuma gastar (nulo na 1a compra)
    X["razao_valor_vs_media"] = X["valor_total"] / X["valor_medio_pedido"].replace(0, np.nan)
    X["valor_por_item"] = X["valor_total"] / X["qtd_itens"]
    # interacao: nenhuma das duas partes sozinha diz o que as duas juntas dizem
    X["madrugada_no_credito"] = X["is_madrugada"] * (X["forma_pagamento"] == "cartao_credito").astype(float)
    return X


class CriarFeatures(TransformerMixin, BaseEstimator):
    """O `criar_features` como um passo de pipeline."""

    def fit(self, X, y=None):
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X):
        return criar_features(X)
