# -*- coding: utf-8 -*-
"""
O codigo da disciplina.

Herdado de jornada_dados_ml, sem mudanca de comportamento:

    liga.contrato      as colunas, os tipos e a funcao `arrumar` (entra na imagem de producao)
    liga.features      as oito features da etapa 3 de la          (entra na imagem)
    liga.codificacao   o target encoding temporal                 (entra na imagem)
    liga.pipeline      o pipeline e os tres candidatos
    liga.dados         as particoes de ml.pedidos (treino, teste, sem_rotulo)
    liga.validacao     a validacao cruzada temporal
    liga.experimento   runs e versoes no MLflow
    liga.monitoramento o PSI

Novo nesta disciplina:

    liga.ponto_de_partida  recria o fim de jornada_dados_ml (make subir)
    liga.conferir          a prova de cada etapa (make conferir e=N)
    liga.progresso         o placar (make progresso)

Este arquivo, de proposito, nao importa nada: `import liga.features` tem que
funcionar dentro da imagem de producao, onde nao ha banco nem MLflow.
Por isso, nos notebooks, importe do modulo: `from liga.dados import dados`.
"""
