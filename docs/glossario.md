# 📖 Glossário

> ⬅️ [README principal](../README.md)

| Termo | O que é |
|---|---|
| **Alias** | Apelido de uma versão no Model Registry (`@champion`, `@challenger`, `@candidato`). Pode ser movido de uma versão para outra. |
| **Artefato imutável** | O que vai para produção e nunca muda depois de montado: aqui, a imagem `antifraude:vN`. Mudou algo? É outra imagem. |
| **Camada** | Cada instrução do Dockerfile gera uma camada. O Docker reaproveita (cache) as camadas que não mudaram: por isso o que muda pouco vem primeiro. |
| **Contexto de build** | A pasta que o `docker build` envia para montar a imagem. O `.dockerignore` decide o que entra. |
| **Contrato de entrada** | O que a API aceita: campos, tipos e limites (`liga/contrato.py`). Pedido fora do contrato volta com 422. |
| **Dockerfile** | A receita da imagem, instrução por instrução. |
| **HEALTHCHECK** | O comando que o Docker repete para saber se o container está saudável (`healthy`), e não só ligado. |
| **Imagem** | O pacote com o sistema, as bibliotecas, o código e (aqui) o modelo. Um container é uma imagem rodando. |
| **Linhagem** | O caminho de ida e volta entre o que está no ar e de onde veio: imagem → versão do modelo → run → dados e código. |
| **Model Registry** | A parte do MLflow que guarda as versões de um modelo e os aliases. É onde o modelo é escolhido. |
| **Rótulo (LABEL)** | Uma anotação dentro da imagem (`liga.modelo.versao=1`). `docker image inspect` mostra. |
| **sha256** | A impressão digital de um arquivo. Um byte diferente, outra impressão. |
| **skops** | O formato em que o MLflow guarda o modelo. Diferente do pickle, só monta os tipos declarados confiáveis. |
| **Tag da imagem** | O nome depois dos dois pontos (`:v1`). Aqui ela leva a versão do modelo; `:latest` não diz nada. |
| **USER** | Com que usuário o container roda. Sem a instrução, é root. |
