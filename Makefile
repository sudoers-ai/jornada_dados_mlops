# ==========================================================================
# Liga Sudoers - MLOps - atalhos
#
#   make ajuda      lista tudo
#
# Todo `make` corresponde a comandos `docker` (veja docs/comandos.md).
# ==========================================================================
.DEFAULT_GOAL := ajuda
SHELL := /bin/bash
DC    := docker compose
NO_JUPYTER := $(DC) exec -T jupyter
PY    := $(NO_JUPYTER) python -W ignore::RuntimeWarning

# os containers rodam com o seu usuario (os arquivos que eles gravam ficam seus)
export UID := $(shell id -u)
export GID := $(shell id -g)

$(shell [ -f .env ] || cp .env.example .env 2>/dev/null)
# as portas escolhidas no .env valem tambem para o verificar e para as mensagens
-include .env
export PORTA_POSTGRES PORTA_JUPYTER PORTA_MLFLOW PORTA_API PORTA_SERVICO

# a versao do modelo que esta em servico/modelo (make exportar); make servir v=2 escolhe outra
EXPORTADA := $(shell sed -n 's/.*"versao": *"\([0-9][0-9]*\)".*/\1/p' servico/modelo/modelo.json 2>/dev/null | head -1)
v ?= $(EXPORTADA)
# o docker-compose.yml le a versao daqui (image: jornada_dados_mlops/antifraude:${VERSAO})
export VERSAO = v$(v)

.PHONY: ajuda verificar subir carregar ponto-de-partida status derruba limpar logs consertar diagnostico \
        enderecos psql conferir progresso gabarito recomecar prever exportar imagem testar-imagem servir \
        prever-servico testar-trilha testar-docs

ajuda:  ## mostra esta ajuda
	@echo ""
	@echo "  Liga Sudoers - MLOps"
	@echo "  ---------------------------------------------------------------"
	@grep -E '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[1m%-16s\033[0m %s\n", $$1, $$2}'
	@echo ""

# ---------------------------------------------------------------- ambiente
verificar:   ## confere Docker, git, portas e memoria ANTES de subir
	@bash scripts/verificar.sh

subir:       ## sobe tudo, carrega os dados e recria o fim de jornada_dados_ml na primeira vez
	$(DC) build mlflow
	$(DC) up -d
	@echo "aguardando os containers ficarem prontos..."
	@bash scripts/esperar.sh
	@$(NO_JUPYTER) bash carga/carregar.sh
	@$(PY) -m liga.ponto_de_partida
	@$(MAKE) --no-print-directory enderecos
	@echo "  Continue em trilha/01_do_registry_a_imagem/README.md"
	@echo ""

carregar:    ## carrega os dados (args=--limpar apaga os dados e carrega de novo)
	@bash scripts/esperar.sh
	@$(NO_JUPYTER) bash carga/carregar.sh $(args)

ponto-de-partida: ## recria no MLflow as versoes 1, 2 e 3 de jornada_dados_ml (se ainda nao existirem)
	@bash scripts/esperar.sh
	@$(PY) -m liga.ponto_de_partida

status:      ## onde eu parei? os containers e o seu placar
	@bash scripts/status.sh

enderecos:   ## mostra os enderecos para abrir no navegador
	@echo ""
	@echo "  JupyterLab        http://localhost:$${PORTA_JUPYTER:-8899}"
	@echo "  MLflow            http://localhost:$${PORTA_MLFLOW:-5051}"
	@echo "  API de antes      http://localhost:$${PORTA_API:-8101}/docs"
	@echo "  Imagem (etapa 1)  http://localhost:$${PORTA_SERVICO:-8200}/docs   (depois de make servir)"
	@echo ""

derruba:     ## para os containers (MANTEM os dados, as imagens e o seu trabalho)
	$(DC) --profile producao down

limpar:      ## para tudo e APAGA o banco e o MLflow (os seus arquivos e imagens continuam)
	@SIM=$(SIM) bash scripts/limpar.sh

logs:        ## segue os logs de um servico (make logs s=servico)
	$(DC) --profile producao logs -f $(s)

consertar:   ## recria os containers (NAO apaga os dados)
	$(DC) up -d --force-recreate
	@bash scripts/esperar.sh

diagnostico: ## junta tudo que o instrutor precisa para te ajudar
	@bash scripts/diagnostico.sh

psql:        ## abre o psql no Data Warehouse (saia com \q)
	@docker exec -it mlops_postgres psql -U sudoers -d liga_sudoers_dw

prever:      ## manda um pedido de exemplo para a API de antes (a de jornada_dados_ml)
	@curl -s -X POST http://localhost:$${PORTA_API:-8101}/predict \
	  -H 'Content-Type: application/json' -d @api/pedido_exemplo.json; echo

# ------------------------------------------------- etapa 1: a imagem de producao
exportar:    ## copia do registry para servico/modelo a versao do @champion (alias=challenger escolhe outro)
	@bash scripts/esperar.sh
	@$(PY) -m servico.exportar $(alias)

imagem:      ## monta a imagem de producao com o modelo de servico/modelo (servico/Dockerfile)
	@bash scripts/imagem.sh

testar-imagem: ## roda a imagem SEM REDE e pontua os pedidos de exemplo (v=2 escolhe a versao)
	@test -f servico/modelo/modelo.json || (echo "  rode antes: make exportar e make imagem" && exit 1)
	docker run --rm --network none jornada_dados_mlops/antifraude:v$(v) python -m servico.autoteste

servir:      ## coloca a imagem no ar, em http://localhost:8200 (v=2 escolhe a versao)
	@test -f servico/modelo/modelo.json || (echo "  rode antes: make exportar e make imagem" && exit 1)
	$(DC) --profile producao up -d servico
	@bash scripts/esperar.sh mlops_servico
	@echo "  no ar: jornada_dados_mlops/antifraude:v$(v)  ·  http://localhost:$${PORTA_SERVICO:-8200}/docs"

prever-servico: ## manda o pedido de exemplo para a imagem de producao
	@curl -s -X POST http://localhost:$${PORTA_SERVICO:-8200}/predict \
	  -H 'Content-Type: application/json' -d @api/pedido_exemplo.json; echo

# ---------------------------------------------------------------- provas
conferir:    ## confere uma etapa (make conferir e=1) ou todas (make conferir)
	@bash scripts/esperar.sh
	@bash scripts/fatos.sh $(e)
	@$(PY) -m liga.conferir $(e)

progresso:   ## o seu placar na trilha
	@bash scripts/esperar.sh
	@bash scripts/fatos.sh
	@$(PY) -m liga.progresso

gabarito:    ## faz por voce os passos de uma etapa (make gabarito e=1)
	@test -n "$(e)" || (echo "uso: make gabarito e=<numero da etapa>" && exit 1)
	@bash scripts/gabarito.sh $(e)

recomecar:   ## APAGA o modelo no MLflow e recria o ponto de partida (seus arquivos e imagens ficam)
	@$(PY) -m liga.limpar
	@$(PY) -m liga.ponto_de_partida

# -------------------------------------------------------------- manutencao
testar-trilha: ## (manutencao) faz a trilha inteira pelo gabarito e confere (APAGA o seu trabalho no MLflow)
	@bash tests/testar_trilha.sh

testar-docs: ## (manutencao) confere links, comandos e alvos citados na documentacao
	@docker run --rm -v "$$PWD":/app -w /app jornada_dados_mlops/ferramentas python tests/conferir_docs.py
