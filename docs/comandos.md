# ⌨️ Comandos

> ⬅️ [README principal](../README.md)

Todo `make` é um atalho para comandos `docker`. Nada roda direto na sua máquina.

| `make` | O que está por trás | Para quê |
|---|---|---|
| `make ajuda` | — | lista tudo |
| `make verificar` | `bash scripts/verificar.sh` | Docker, git, portas e memória, antes de subir |
| `make subir` | `docker compose build mlflow`, `docker compose up -d`, `carga/carregar.sh` e `python -m liga.ponto_de_partida` | sobe tudo; na primeira vez, carrega os dados e recria o fim de `jornada_dados_ml` |
| `make ponto-de-partida` | `python -m liga.ponto_de_partida` (no container `jupyter`) | recria as versões 1, 2 e 3 no MLflow, se não existirem |
| `make status` | `bash scripts/status.sh` | containers e placar |
| `make enderecos` | — | os endereços do navegador |
| `make prever` | `curl -X POST .../predict` na porta 8101 | manda `api/pedido_exemplo.json` para a API de antes |
| `make exportar` | `python -m servico.exportar` | copia o `@champion` do registry para `servico/modelo/` (etapa 1) |
| `make imagem` | `bash scripts/imagem.sh`: `docker build -f servico/Dockerfile ...` e `python -m servico.marcar` | monta a imagem de produção e a anota no MLflow (etapa 1) |
| `make testar-imagem` | `docker run --rm --network none ... python -m servico.autoteste` | a imagem prevê sem rede? (etapa 1) |
| `make servir` | `docker compose --profile producao up -d servico` | põe a imagem no ar na porta 8200 (etapa 1) |
| `make prever-servico` | `curl -X POST .../predict` na porta 8200 | manda o pedido de exemplo para a imagem |
| `make conferir e=1` | `bash scripts/fatos.sh` e `python -m liga.conferir 1` | a prova da etapa |
| `make progresso` | `python -m liga.progresso` | o placar |
| `make gabarito e=1` | `bash scripts/gabarito.sh 1` | faz os passos da etapa por você |
| `make psql` | `psql` no container `mlops_postgres` | consultar o banco |
| `make logs s=servico` | `docker compose logs -f servico` | log de um serviço |
| `make recomecar` | `python -m liga.limpar` e `python -m liga.ponto_de_partida` | apaga as versões e os runs e volta ao ponto de partida |
| `make carregar args=--limpar` | `carga/carregar.sh --limpar` | recarrega o banco do zero |
| `make derruba` | `docker compose --profile producao down` | para tudo, **mantendo** dados, imagens e arquivos |
| `make limpar` | `bash scripts/limpar.sh` (`docker compose down -v`) | mostra o que vai apagar, pede `APAGAR` e **apaga** banco e MLflow |
| `make consertar` | `docker compose up -d --force-recreate` | recria containers, sem apagar dados |
| `make diagnostico` | `bash scripts/diagnostico.sh` | relatório para quem for te ajudar |
| `make testar-trilha` | `bash tests/testar_trilha.sh` | manutenção: refaz a trilha pelo gabarito (**apaga** o seu trabalho no MLflow) |
| `make testar-docs` | `python tests/conferir_docs.py` (no container de ferramentas) | manutenção: links e comandos |
