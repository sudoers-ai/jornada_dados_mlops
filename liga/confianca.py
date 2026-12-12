# -*- coding: utf-8 -*-
"""
Os tipos em que o skops pode confiar ao carregar um modelo (etapas 1 e 10).

O modelo vai para o MLflow e para a imagem no formato skops, que so monta os
tipos de uma lista. Estes sao os nossos: as duas classes da disciplina e as
pecas internas das arvores. Declarar a lista e dizer "confio nisto, e em
mais nada".

A lista mora no CODIGO, e nao ao lado do modelo: quem consegue trocar o
arquivo do modelo tambem consegue trocar o que estiver na mesma pasta
(make ataque tipo=modelo, etapa 10).
"""
TIPOS_CONFIAVEIS = [
    "liga.features.CriarFeatures", "liga.codificacao.TargetEncodingTemporal", "numpy.dtype",
    "sklearn.tree._tree.Tree",
    "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor",
    "sklearn.ensemble._hist_gradient_boosting.binning._BinMapper",
    "sklearn._loss.link.Interval", "sklearn._loss.link.LogitLink", "sklearn._loss.loss.HalfBinomialLoss",
    "sklearn._loss._loss.CyHalfBinomialLoss",
]
