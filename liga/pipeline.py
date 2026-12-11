# -*- coding: utf-8 -*-
"""
O pipeline da disciplina, montado em uma funcao so.

Nas etapas 2 a 4 voce escreve cada bloco por extenso no notebook. A partir da
5, `montar` junta os mesmos blocos, para o notebook mostrar so o que muda:

    pedido -> CriarFeatures -> [ numericas:   mediana + indicador -> escala ]
                               [ categoricas: 'desconhecido'      -> OHE    ] -> (reducao) -> modelo
                               [ device_id:   target encoding     -> escala ]

A reducao (PCA, secao 5.5) e opcional e fica desligada no resto da trilha.
"""
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from liga.codificacao import TargetEncodingTemporal
from liga.contrato import BOOLEANAS, CATEGORICAS, NUMERICAS
from liga.features import FEATURES_CRIADAS, CriarFeatures

PADRAO = object()


def montar(modelo, escala=PADRAO, codificador=PADRAO, reducao=None):
    """
    escala       o escalador das numericas (padrao: StandardScaler); None = sem escala
    codificador  como entra o device_id (padrao: TargetEncodingTemporal); None = nao entra
    reducao      um redutor de dimensionalidade entre o preparo e o modelo, como
                 PCA(n_components=0.95) (padrao: None = nenhum)
    """
    escala = StandardScaler() if escala is PADRAO else escala
    codificador = TargetEncodingTemporal() if codificador is PADRAO else codificador
    passos = [SimpleImputer(strategy="median", add_indicator=True)] + ([escala] if escala is not None else [])
    blocos = [
        ("num", make_pipeline(*passos), NUMERICAS + BOOLEANAS + FEATURES_CRIADAS),
        ("cat", make_pipeline(SimpleImputer(strategy="constant", fill_value="desconhecido"),
                              OneHotEncoder(handle_unknown="ignore", sparse_output=False)), CATEGORICAS),
    ]
    if codificador is not None:
        blocos.append(("te", make_pipeline(codificador, StandardScaler()) if escala is not None else codificador,
                       ["device_id"]))
    passos = [("features", CriarFeatures()), ("preparo", ColumnTransformer(blocos))]
    if reducao is not None:
        passos.append(("reducao", reducao))
    return Pipeline(passos + [("modelo", modelo)])


def candidatos():
    """As tres familias da etapa 7, com a regularizacao escolhida na etapa 6."""
    from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    return {
        "logistica_l1": montar(LogisticRegression(penalty="l1", C=0.3, solver="liblinear", max_iter=5000,
                                                  random_state=0)),
        "random_forest": montar(RandomForestClassifier(n_estimators=300, min_samples_leaf=3, random_state=0,
                                                       n_jobs=-1), escala=None),
        "boosting": montar(HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=100,
                                                          random_state=0), escala=None),
    }
