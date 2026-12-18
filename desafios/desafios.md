# 🏆 Desafios

> ⬅️ [README principal](../README.md)

Para depois da trilha, ou para quem terminar uma etapa antes. Cada um tem três níveis.

## Etapa 1 — a imagem de produção

**Júnior.** Monte a imagem da versão 2 (`@challenger`) sem apagar a da versão 1, e ponha as duas
no ar ao mesmo tempo, a v2 na porta 8201 (`docker run -d -p 127.0.0.1:8201:8000 ...`). Mande o
mesmo pedido para as duas e compare as notas.

**Pleno.** Deixe a imagem menor sem perder nada. Ideias: um build em dois estágios
(*multi-stage*), ou tirar do modelo exportado os arquivos que a imagem não usa. Meça antes e
depois com `docker image ls`, e prove com `make conferir e=1` que nada quebrou.

**Sênior.** Fixe a imagem base pelo *digest* (`FROM ghcr.io/sudoers-ai/liga-python:2027.1@sha256:...`), rode o
container com o sistema de arquivos só de leitura (`read_only: true` no `docker-compose.yml`) e
explique, num parágrafo, o que cada uma dessas duas mudanças impede.

**Trazer o seu modelo.** Fez `jornada_dados_ml` com mudanças suas? Exporte de lá a sua versão
campeã e registre-a no MLflow daqui como versão 4, com a tag `threshold`. Depois, refaça a etapa 1
com ela.
