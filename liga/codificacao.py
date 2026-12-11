# -*- coding: utf-8 -*-
"""
Target encoding (TE): trocar a categoria pela taxa de fraude dela.
Tres formas de fazer a mesma conta - e so a forma muda o resultado:

  TargetEncodingIngenuo    usa o rotulo da propria linha          VAZA
  sklearn TargetEncoder    TE-OOF: usa so as OUTRAS partes (folds)
  TargetEncodingTemporal   TE-OOF no tempo: usa so o PASSADO
"""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


def _colunas(X):
    X = X if isinstance(X, pd.DataFrame) else pd.DataFrame(X)
    return [X.iloc[:, j].astype(object).where(X.iloc[:, j].notna(), "desconhecido").to_numpy()
            for j in range(X.shape[1])]


class TargetEncodingIngenuo(TransformerMixin, BaseEstimator):
    """
    O ERRO: a media do alvo por categoria, calculada e aplicada nas MESMAS
    linhas. Numa categoria com um pedido so, a "media" E o rotulo dele: o
    modelo le a resposta no treino e fica sem ela no futuro.
    Existe aqui para voce ver o estrago na etapa 4. Nao use.
    """

    def fit(self, X, y):
        self.media_geral_ = float(np.mean(y))
        self.medias_ = [pd.Series(np.asarray(y, float)).groupby(c).mean().to_dict() for c in _colunas(X)]
        return self

    def transform(self, X):
        return np.column_stack([[m.get(v, self.media_geral_) for v in c]
                                for c, m in zip(_colunas(X), self.medias_)])


class TargetEncodingTemporal(TransformerMixin, BaseEstimator):
    """
    TE out-of-fold em que o "fold" e o tempo: cada pedido do treino recebe a
    taxa de fraude calculada so com os pedidos ANTERIORES da mesma categoria.

    Pressupoe as linhas em ORDEM DE DATA (e como `dados()` as entrega).

    `suavizacao` = quantos pedidos "imaginarios", com a taxa geral, entram na
    conta. Evita acreditar demais em categoria com poucos pedidos:

        (fraudes da categoria + suavizacao * taxa geral)
        ------------------------------------------------
              (pedidos da categoria + suavizacao)
    """

    def __init__(self, suavizacao=20.0):
        self.suavizacao = suavizacao

    def fit(self, X, y):
        y = np.asarray(y, float)
        self.media_geral_ = float(y.mean())
        self.taxas_ = []
        for c in _colunas(X):
            g = pd.Series(y).groupby(c).agg(["sum", "count"])
            taxa = (g["sum"] + self.suavizacao * self.media_geral_) / (g["count"] + self.suavizacao)
            self.taxas_.append(taxa.to_dict())
        return self

    def transform(self, X):
        # dado NOVO (validacao, teste, API): todo o treino ja e passado
        return np.column_stack([[t.get(v, self.media_geral_) for v in c]
                                for c, t in zip(_colunas(X), self.taxas_)])

    def fit_transform(self, X, y=None):
        # dado de TREINO: cada linha so enxerga as anteriores
        self.fit(X, y)
        y = np.asarray(y, float)
        antes = np.arange(len(y))
        geral = np.r_[0.0, np.cumsum(y)[:-1]]
        geral = np.where(antes > 0, geral / np.maximum(antes, 1), 0.0)     # taxa geral ate ali
        saida = []
        for c in _colunas(X):
            s = pd.Series(y)
            fraudes = s.groupby(c).cumsum().to_numpy() - y
            pedidos = s.groupby(c).cumcount().to_numpy()
            saida.append((fraudes + self.suavizacao * geral) / (pedidos + self.suavizacao))
        return np.column_stack(saida)
