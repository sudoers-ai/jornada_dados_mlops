# -*- coding: utf-8 -*-
"""
A regua da disciplina: validacao cruzada TEMPORAL.

    r = validar(pipeline, X, y)
    r.ap, r.auc, r.pegas_10     # as tres medidas, fora da amostra
    r.treino_ap                 # a mesma medida nas linhas em que o modelo treinou
    r.oof                       # a probabilidade prevista para cada pedido (fora da amostra)

Como funciona (TimeSeriesSplit, 5 divisoes), com o treino em ordem de data:

    divisao 1   [treina]            [valida]
    divisao 2   [treina..........]  [valida]
    divisao 3   [treina.....................]  [valida]
    ...

O modelo sempre e treinado com o passado e avaliado no bloco seguinte, como
vai acontecer em producao. Nenhum pedido e avaliado por um modelo que o viu.
"""
from dataclasses import dataclass, field

import numpy as np
from sklearn.base import clone
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit

from liga.banco import C, F

REVISAO = 0.10       # a equipe antifraude consegue revisar 10% dos pedidos
DIVISOES = 5


def medir(y, p, revisao=REVISAO):
    """
    As tres medidas da disciplina, a partir do rotulo `y` e da nota `p`:

      ap        precisao media (PR-AUC): a principal. Com 7% de fraude, e a que
                enxerga se o topo da lista esta limpo.
      auc       area sob a curva ROC: a chance de uma fraude receber nota maior
                que um pedido legitimo.
      pegas_10  das fraudes que existiam, quantas estavam nos 10% de pedidos com
                maior nota (o que a equipe consegue revisar).
    """
    y = np.asarray(y).astype(int)
    p = np.asarray(p, dtype=float)
    k = max(1, int(round(len(p) * revisao)))
    pegas = y[np.argsort(-p, kind="stable")[:k]].sum() / max(y.sum(), 1)
    return {"ap": float(average_precision_score(y, p)), "auc": float(roc_auc_score(y, p)),
            "pegas_10": float(pegas)}


@dataclass
class Resultado:
    ap: float
    auc: float
    pegas_10: float
    treino_ap: float
    ap_por_divisao: list = field(default_factory=list)
    oof: np.ndarray = None       # nota fora da amostra; NaN no primeiro bloco (nunca e validado)
    y: np.ndarray = None

    @property
    def ap_desvio(self):
        return float(np.std(self.ap_por_divisao))

    def metricas(self):
        """O dicionario que vai para o MLflow."""
        return {"cv_ap": self.ap, "cv_auc": self.auc, "cv_pegas_10": self.pegas_10,
                "cv_ap_desvio": self.ap_desvio, "treino_ap": self.treino_ap}

    def __repr__(self):
        return ("AP %.3f (±%.3f entre divisões) | AUC %.3f | fraudes pegas revisando 10%%: %.0f%% "
                "| AP no próprio treino %.3f"
                % (self.ap, self.ap_desvio, self.auc, 100 * self.pegas_10, self.treino_ap))


def validar(pipeline, X, y, divisoes=DIVISOES, mostrar=True, nome=None):
    """Validacao cruzada temporal de um pipeline. Devolve um Resultado."""
    y = np.asarray(y).astype(int)
    oof = np.full(len(y), np.nan)
    por_divisao, no_treino = [], []
    for treino, valida in TimeSeriesSplit(n_splits=divisoes).split(X):
        modelo = clone(pipeline).fit(X.iloc[treino], y[treino])
        oof[valida] = modelo.predict_proba(X.iloc[valida])[:, 1]
        por_divisao.append(average_precision_score(y[valida], oof[valida]))
        no_treino.append(average_precision_score(y[treino], modelo.predict_proba(X.iloc[treino])[:, 1]))
    avaliados = ~np.isnan(oof)
    m = medir(y[avaliados], oof[avaliados])
    r = Resultado(ap=m["ap"], auc=m["auc"], pegas_10=m["pegas_10"], treino_ap=float(np.mean(no_treino)),
                  ap_por_divisao=[float(v) for v in por_divisao], oof=oof, y=y)
    if mostrar:
        print("%s%s%s" % ((nome + ": ") if nome else "", r, ""))
    return r
