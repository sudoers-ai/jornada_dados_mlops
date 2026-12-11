# -*- coding: utf-8 -*-
"""
A tabela de treino: ml.pedidos, 1 linha por pedido.

    X, y = dados()                        # o TREINO
    X_teste, y_teste = dados_de_teste()   # o TESTE

Herdado de jornada_dados_ml, sem mudanca. La, o teste so era aberto na
etapa 9, uma unica vez. Aqui ele ja foi aberto: o ponto de partida desta
disciplina e o fim daquela.

Por que o teste fica separado ate o fim? Porque toda decisao que voce toma
olhando um numero (qual imputacao, qual modelo, qual threshold) "ensina" um
pouco desse numero ao seu pipeline. Um conjunto que nunca foi olhado e a
unica medida honesta do que vai acontecer em producao.
"""
from liga.banco import sql

# o contrato (colunas, tipos e a funcao arrumar) mora em liga/contrato.py,
# que tambem entra na imagem de producao
from liga.contrato import (ALTA_CARDINALIDADE, BOOLEANAS, CATEGORICAS, COLUNAS,  # noqa: F401
                           IDENTIFICACAO, NUMERICAS, ROTULO, arrumar)


def _particao(nome):
    df = sql("SELECT * FROM ml.pedidos WHERE particao = :p ORDER BY dt_venda, id_pedido", p=nome)
    if df.empty:
        raise RuntimeError("ml.pedidos está vazia. Rode no terminal: make carregar")
    y = df[ROTULO].astype(int).to_numpy()
    return arrumar(df[COLUNAS]).reset_index(drop=True), y


def dados():
    """X e y de TREINO, em ordem de data."""
    return _particao("treino")


def dados_de_teste():
    """X e y de TESTE (o mesmo da prova final de jornada_dados_ml)."""
    return _particao("teste")


def pedidos_novos():
    """Os pedidos da ultima semana (particao `sem_rotulo`): chegaram, e ninguem sabe se sao fraude."""
    df = sql("SELECT * FROM ml.pedidos WHERE particao = 'sem_rotulo' ORDER BY dt_venda, id_pedido")
    return arrumar(df[COLUNAS]).reset_index(drop=True)


def rotulos_que_chegaram(ids):
    """Etapa 11: dias depois, a equipe confirmou (ou nao) as fraudes. Vem direto do DW."""
    df = sql("SELECT id_pedido, bool_or(is_fraude)::int AS y FROM fato_pedidos GROUP BY 1").set_index("id_pedido")
    return df.loc[list(ids), "y"].to_numpy()
