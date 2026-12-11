# -*- coding: utf-8 -*-
"""
O contrato do pedido: que colunas o modelo recebe, de que tipo, e como um
pedido em JSON vira a linha que o pipeline espera.

Este arquivo NAO fala com o banco nem com o MLflow. Por isso ele entra na
imagem de producao (servico/Dockerfile): o treino, a API de antes (api/) e
a imagem usam exatamente o mesmo codigo para arrumar o pedido.

Em jornada_dados_ml, estas definicoes ficavam em liga/dados.py e api/app.py.
Elas so mudaram de arquivo: o conteudo e o mesmo.
"""
from datetime import datetime
from typing import List, Optional

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field

ROTULO = "is_fraude"

# as colunas de ml.pedidos, por tipo
IDENTIFICACAO = ["id_pedido", "id_pessoa", "dt_venda"]
NUMERICAS = ["valor_total", "qtd_itens", "qtd_categorias", "peso_kg",
             "qtd_outras_contas_no_dispositivo", "dias_de_cadastro", "qtd_pedidos_total",
             "qtd_pedidos_30d", "valor_medio_pedido", "dias_desde_ultimo_pedido", "qtd_dispositivos"]
BOOLEANAS = ["is_fora_da_area", "is_uf_diferente_do_cadastro", "is_dispositivo_novo"]
CATEGORICAS = ["forma_pagamento", "categoria_principal", "uf_compra",
               "dispositivo_modelo", "dispositivo_sistema"]
ALTA_CARDINALIDADE = ["device_id", "geohash5"]
COLUNAS = IDENTIFICACAO + NUMERICAS + BOOLEANAS + CATEGORICAS + ALTA_CARDINALIDADE


def arrumar(df):
    """
    Deixa os tipos como o scikit-learn espera. A MESMA funcao no treino e na
    hora de prever: e o que garante que o modelo recebe em producao
    exatamente o formato em que foi treinado.

      numeros   -> float (o banco devolve Decimal; o JSON devolve int ou None)
      booleanos -> 0.0 / 1.0
      textos    -> texto, com NaN no lugar de None (e o que os imputers procuram)
      dt_venda  -> data e hora
    """
    df = df.copy()
    for c in NUMERICAS + BOOLEANAS:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype(float)
    for c in CATEGORICAS + ALTA_CARDINALIDADE:
        if c in df.columns:
            df[c] = df[c].astype(object).where(df[c].notna(), np.nan)
    if "dt_venda" in df.columns:
        df["dt_venda"] = pd.to_datetime(df["dt_venda"])
    return df


# --------------------------------------------------- o contrato da API (JSON)
class Pedido(BaseModel):
    """
    Um pedido, com o que se sabe NO MOMENTO DA COMPRA (as colunas de ml.pedidos).
    Campos que podem faltar aceitam `null`: o pipeline sabe imputar.
    """
    id_pedido: Optional[int] = Field(None, description="devolvido na resposta, para você casar pedido e nota")
    id_pessoa: Optional[int] = None
    dt_venda: datetime = Field(..., description="data e hora da compra (ISO 8601)")
    valor_total: float = Field(..., ge=0)
    qtd_itens: int = Field(..., ge=1)
    qtd_categorias: Optional[int] = None
    peso_kg: Optional[float] = Field(None, description="nulo quando a balança não informou")
    forma_pagamento: Optional[str] = None
    categoria_principal: Optional[str] = None
    uf_compra: Optional[str] = None
    geohash5: Optional[str] = None
    device_id: Optional[str] = None
    dispositivo_modelo: Optional[str] = Field(None, description="nulo quando o aparelho não se identificou")
    dispositivo_sistema: Optional[str] = None
    is_fora_da_area: Optional[bool] = None
    is_uf_diferente_do_cadastro: Optional[bool] = None
    is_dispositivo_novo: Optional[bool] = None
    qtd_outras_contas_no_dispositivo: Optional[int] = None
    dias_de_cadastro: Optional[int] = None
    qtd_pedidos_total: Optional[int] = None
    qtd_pedidos_30d: Optional[int] = None
    valor_medio_pedido: Optional[float] = Field(None, description="nulo na primeira compra")
    dias_desde_ultimo_pedido: Optional[float] = Field(None, description="nulo na primeira compra")
    qtd_dispositivos: Optional[int] = None


class Entrada(BaseModel):
    pedidos: List[Pedido] = Field(..., min_length=1, max_length=1000)


class Nota(BaseModel):
    id_pedido: Optional[int]
    probabilidade: float
    revisar: bool


class Saida(BaseModel):
    modelo: str
    alias: str
    versao: str
    threshold: float
    resultados: List[Nota]


def quadro(entrada):
    """Os pedidos de uma `Entrada` como o DataFrame que o pipeline espera."""
    df = pd.DataFrame([p.model_dump() for p in entrada.pedidos])
    return arrumar(df.reindex(columns=COLUNAS))
