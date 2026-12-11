# 🔗 A continuação de jornada_dados_ml

> ⬅️ [README principal](../README.md)

Este repositório começa onde [`jornada_dados_ml`](https://github.com/sudoers-ai/jornada_dados_ml)
termina. Lá, o antifraude saiu do primeiro baseline e chegou a três versões no Model Registry e a
uma API. Aqui, o mesmo modelo vira um sistema de produção.

## O que vem de lá

| De `jornada_dados_ml` | Aqui |
|---|---|
| `carga/`, `gerador/` | iguais: o mesmo Data Warehouse e a mesma tabela `ml.pedidos` |
| `liga/features.py`, `liga/codificacao.py`, `liga/pipeline.py`, `liga/validacao.py` | iguais |
| `liga/dados.py` e o contrato de `api/app.py` | o contrato foi para `liga/contrato.py`, para poder entrar na imagem de produção |
| `api/app.py` | a "API de antes", servindo o `@champion` pelo MLflow |
| as versões 1, 2 e 3 do `antifraude` | recriadas pelo `make subir` (`liga/ponto_de_partida.py`) |

## Por que recriar, e não ler o seu MLflow de lá

Cada disciplina é autocontida: um repositório não depende de outro no ar. Como os dados, o
pipeline e as sementes são fixos, o ponto de partida dá os **mesmos números** que você viu lá:
a versão 1 tem threshold 0,178 e AP de 0,757 no teste da prova final.

Se você mudou o pipeline em `jornada_dados_ml` (num desafio, por exemplo), o seu modelo de lá é
diferente do daqui. Trazer o seu é um dos [desafios](../desafios/desafios.md).

## As portas das duas

| Serviço | `jornada_dados_ml` | aqui |
|---|---|---|
| PostgreSQL | 5460 | 5470 |
| JupyterLab | 8898 | 8899 |
| MLflow | 5050 | 5051 |
| API | 8100 | 8101 |
| Imagem de produção | — | 8200 |

As duas podem estar instaladas; deixe uma no ar por vez (`make derruba` na outra).
