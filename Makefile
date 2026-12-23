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
NO_JUPYTER := $(DC) exec -T -e QUEM -e MOTIVO jupyter
PY    := $(NO_JUPYTER) python -W ignore::RuntimeWarning

# quem esta no teclado: vai para a trilha de auditoria (etapa 9)
export QUEM ?= $(shell git config user.name 2>/dev/null || whoami)
export MOTIVO := $(or $(motivo),$(MOTIVO))

# os containers rodam com o seu usuario (os arquivos que eles gravam ficam seus)
export UID := $(shell id -u)
export GID := $(shell id -g)

# ---- familia de imagens e momento dos dados (peca comum: liga.mk) ----
# O core dos dados e o MOMENTO v1-padrao-2026-09, reproduzido pelo gerador
# canonico (md5 c3dfeabc, identico ao momento) e carregado por
# carga/carregar.sh; a extensao (dispositivos, enderecos, transportes,
# pagamentos, status, auditoria) roda sobre ele. Por isso restaurar-momento
# recarrega essa carga gerativa e conferir-momento confere as contagens-ancora.
LIGA_SERVICO_BANCO := postgres
LIGA_SERVICO_DADOS := liga-dados
LIGA_VOLUME_BANCO  := pgdata
LIGA_DB_USER       := sudoers
LIGA_DB_NAME       := liga_sudoers_dw
# o momento instalado = a pasta que o volume do liga-dados entrega
LIGA_CMD_MOMENTO   := $(DC) exec -T jupyter sh -c 'ls -1 /momento 2>/dev/null | head -1'
# confere as contagens-ancora do momento no transacional (erro => reprova)
LIGA_CMD_CONFERIR  := $(DC) exec -T jupyter psql -v ON_ERROR_STOP=1 -tAqX -U sudoers -d liga_sudoers -c "SELECT 1/(CASE WHEN (SELECT count(*) FROM pessoas)=500 AND (SELECT count(*) FROM produtos)=200 AND (SELECT count(*) FROM pedidos)=5000 AND (SELECT count(*) FROM itens_pedidos)=14976 THEN 1 ELSE 0 END)"
include liga.mk

$(shell [ -f .env ] || cp .env.example .env 2>/dev/null)
# as portas escolhidas no .env valem tambem para o verificar e para as mensagens
-include .env
export PORTA_POSTGRES PORTA_JUPYTER PORTA_MLFLOW PORTA_API PORTA_SERVICO PORTA_PROMETHEUS PORTA_GRAFANA

# a versao do modelo que esta em servico/modelo (make exportar); make servir v=2 escolhe outra
EXPORTADA := $(shell sed -n 's/.*"versao": *"\([0-9][0-9]*\)".*/\1/p' servico/modelo/modelo.json 2>/dev/null | head -1)
v ?= $(EXPORTADA)
# o docker-compose.yml le a versao daqui (image: jornada_dados_mlops/antifraude:${VERSAO})
export VERSAO = v$(v)

.PHONY: ajuda verificar subir carregar ponto-de-partida status derruba limpar logs consertar diagnostico \
        enderecos psql conferir progresso recomecar prever exportar imagem testar-imagem servir \
        prever-servico testar mutantes ci treinar reproduzir comparar portao promover deploy rollback ensaio \
        ensaio-ingenuo producao experimento trafego analise observar incidente semana vigiar auditoria assumir model-card varrer esquecer travar ataque placar erro lote testar-trilha testar-docs \
        cenario dica cenarios testar-cenarios \
        testar-sem-solucao testar-com-solucao restaurar-momento conferir-momento atualizar

ajuda:  ## mostra esta ajuda
	@echo ""
	@echo "  Liga Sudoers - MLOps"
	@echo "  ---------------------------------------------------------------"
	@grep -hE '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[1m%-16s\033[0m %s\n", $$1, $$2}'
	@echo ""

# ---------------------------------------------------------------- ambiente
verificar:   ## confere Docker, git, portas e memoria ANTES de subir
	@bash scripts/verificar.sh

subir:       ## sobe tudo, carrega os dados e recria o fim de jornada_dados_ml na primeira vez
	$(DC) up -d
	@echo "aguardando os containers ficarem prontos..."
	@bash scripts/esperar.sh
	@$(NO_JUPYTER) bash carga/carregar.sh
	@$(PY) -m liga.ponto_de_partida
	@test ! -f producao/nginx/ativo.inc || bash scripts/producao.sh religar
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
	@echo "  Produção          http://localhost:$${PORTA_SERVICO:-8200}/docs   (etapa 1: make servir; etapa 5: make deploy)"
	@echo "  Prometheus        http://localhost:$${PORTA_PROMETHEUS:-9190}   (etapa 7: make observar)"
	@echo "  Grafana           http://localhost:$${PORTA_GRAFANA:-3100}   (etapa 7: make observar)"
	@echo ""

derruba:     ## para os containers (MANTEM os dados, as imagens e o seu trabalho)
	$(DC) --profile producao --profile azulverde --profile observabilidade down

limpar:      ## para tudo e APAGA o banco e o MLflow (os seus arquivos e imagens continuam)
	@SIM=$(SIM) bash scripts/limpar.sh

logs:        ## segue os logs de um servico (make logs s=servico)
	$(DC) --profile producao --profile azulverde --profile observabilidade logs -f $(s)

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
	@test ! -f producao/nginx/ativo.inc || (echo "  desde a etapa 5 a produção está no proxy: make deploy v=N (ou make producao)" && exit 1)
	$(DC) --profile producao up -d servico
	@bash scripts/esperar.sh mlops_servico
	@echo "  no ar: jornada_dados_mlops/antifraude:v$(v)  ·  http://localhost:$${PORTA_SERVICO:-8200}/docs"

prever-servico: ## manda o pedido de exemplo para a imagem de producao
	@curl -s -X POST http://localhost:$${PORTA_SERVICO:-8200}/predict \
	  -H 'Content-Type: application/json' -d @api/pedido_exemplo.json; echo

# ---------------------------------------------- etapa 2: testes e integracao continua
testar:      ## roda os testes de testes/ (pytest), no container (t=test_api.py roda um arquivo so)
	@bash scripts/esperar.sh
	@$(NO_JUPYTER) python -m pytest $(if $(t),testes/$(t))

mutantes:    ## planta defeitos numa copia do codigo e ve se os seus testes pegam
	@bash scripts/esperar.sh
	@$(PY) -m liga.mutantes

ci:          ## o que o CI roda: erros de codigo, exportar, testes, imagem e autoteste sem rede
	@bash scripts/ci.sh

# ---------------------------------------------- etapa 3: o pipeline reprodutivel
treinar:     ## treina com a receita de treino/params.yaml e registra uma versao nova (receita=outro.yaml)
	@bash scripts/esperar.sh
	@$(DC) exec -T -e GIT_COMMIT=$$(git rev-parse --short HEAD 2>/dev/null || echo sem-commit) jupyter \
	  python -W ignore::RuntimeWarning -m treino.treinar $(receita)
	@$(PY) -m liga.auditoria treino $(receita)

reproduzir:  ## refaz a versao v=N com a receita que o run dela guardou e compara as notas
	@bash scripts/esperar.sh
	@$(DC) exec -T -e GIT_COMMIT=$$(git rev-parse --short HEAD 2>/dev/null || echo sem-commit) jupyter \
	  python -W ignore::RuntimeWarning -m liga.reproduzir $(v)

comparar:    ## duas versoes lado a lado no teste: medidas, threshold e decisoes que mudam (a=1 b=4)
	@test -n "$(a)" -a -n "$(b)" || (echo "  uso: make comparar a=1 b=4" && exit 1)
	@$(PY) -m liga.comparar $(a) $(b)

# ---------------------------------------------- etapa 4: o portao de promocao
portao:      ## mede o @candidato contra o @champion e aplica as regras de treino/portao.yaml
	@bash scripts/esperar.sh
	@$(PY) -m liga.portao

promover:    ## o @candidato aprovado pelo portao vira @champion e vai para o ar
	@bash scripts/promover.sh

# ---------------------------------------------- etapa 5: deploy e rollback
deploy:      ## poe a versao v=N no ar sem derrubar nada: azul/verde atras do proxy (producao/deploy.sh)
	@test -f producao/deploy.sh || (echo "  falta o producao/deploy.sh: seção 5.3 do roteiro" && exit 1)
	@bash producao/deploy.sh $(v)

rollback:    ## volta o trafego para o outro slot na hora, e o @champion para a versao dele
	@bash scripts/rollback.sh

ensaio:      ## pedidos sem parar enquanto o seu deploy troca a versao e o rollback volta: quantos falham?
	@bash scripts/ensaio.sh azulverde

ensaio-ingenuo: ## o mesmo ensaio com a troca da etapa 4 (recriar o container)
	@bash scripts/ensaio.sh ingenuo

producao:    ## mostra os slots azul e verde; religa a producao depois de um make derruba
	@bash scripts/producao.sh religar
	@bash scripts/producao.sh estado

# ---------------------------------------------- etapa 6: shadow, canary e A/B
experimento: ## liga o desafiante (@challenger) ao lado do campeao: modo=sombra, modo=canary (p=10) ou modo=nenhum
	@test -n "$(modo)" || (echo "  uso: make experimento modo=sombra | modo=canary p=10 | modo=nenhum" && exit 1)
	@bash scripts/experimento.sh $(modo) $(p)

trafego:     ## passa a semana do conjunto de teste pelo proxy, cliente por cliente, e anota quem respondeu
	@bash scripts/trafego.sh

analise:     ## o que o experimento mostrou, com os rotulos: a sombra pareada e o A/B do seu treino/ab.py
	@$(PY) -m liga.analise

# ---------------------------------------------- etapa 7: observabilidade
observar:    ## sobe o Prometheus e o Grafana e (re)le as suas regras de alerta (observabilidade/alertas.yml)
	@bash scripts/observar.sh

incidente:   ## o simulado: tipo=fila (so fraude) ou tipo=queda (o slot sem trafego cai). O alerta dispara?
	@test -n "$(tipo)" || (echo "  uso: make incidente tipo=fila | tipo=queda" && exit 1)
	@bash scripts/incidente.sh $(tipo)

# --------------------------------------------- etapa 8: drift e retreino
semana:      ## a semana nova chega pelo proxy: tipo=normal ou tipo=promocao (grava em ml.producao)
	@test -n "$(tipo)" || (echo "  uso: make semana tipo=normal | tipo=promocao" && exit 1)
	@$(DC) exec -T jupyter python -W ignore -m liga.semana $(tipo)

vigiar:      ## o vigia olha a semana; se o seu treino/vigia.py mandar, treina, passa no portao e promove
	@bash scripts/vigiar.sh

# ------------------------------------------------ etapa 9: governanca e LGPD
auditoria:   ## a trilha de quem trocou cada alias, quando e por que; e o que nela nao bate com o MLflow
	@$(PY) -m liga.auditoria

assumir:     ## poe na trilha uma troca de alias feita por fora: alias=challenger motivo="..."
	@test -n "$(alias)" || (echo '  uso: make assumir alias=challenger motivo="por que"' && exit 1)
	@$(PY) -m liga.auditoria assumir $(alias) "$(motivo)"

model-card:  ## o model card do @champion: o registry + a sua governanca/ficha.yaml
	@$(PY) -m liga.model_card

varrer:      ## procura id_pessoa de verdade nos logs, nos fatos e na ml.producao
	@bash scripts/varrer.sh

esquecer:    ## troca o id_pessoa pelo pseudonimo no que ja foi gravado e aplica o prazo de retencao
	@bash scripts/esquecer.sh

# ---------------------------------------------- etapa 10: seguranca da cadeia
travar:      ## servico/requirements.lock: cada pacote do requirements.txt com os sha256 do PyPI
	@$(PY) -m liga.travar

ataque:      ## um ataque a cadeia, sem rede e descartavel: tipo=pacote, tipo=pickle ou tipo=modelo
	@test -n "$(tipo)" || (echo "  uso: make ataque tipo=pacote | tipo=pickle | tipo=modelo" && exit 1)
	@bash scripts/ataque.sh $(tipo)

# ---------------------------------------------- etapa 11: valor para o negocio
placar:      ## o placar do MLOps: a entrega da trilha e o valor de cada @champion, em R$ (negocio/placar.md)
	@$(PY) -m liga.placar

# ---------------------------------------------- etapa 12: erro por grupo ao longo do tempo
erro:        ## onde o @champion erra no teste, por grupo e por periodo (monitoramento/grupos.yaml e erro.py)
	@bash scripts/esperar.sh
	@$(PY) -m liga.segmentos

# ---------------------------------------------- etapa 13: previsao em lote
lote:        ## pontua em lote os pedidos da fonte com o @champion e grava em ml.lote (lote/lote.yaml e pontuar.py)
	@bash scripts/esperar.sh
	@$(PY) -m liga.lote

# ---------------------------------------------------------------- provas
conferir:    ## confere uma etapa (make conferir e=1), todas (make conferir) ou um chamado (make conferir c=j1)
	@if [ -n "$(c)" ]; then bash scripts/cenario.sh conferir "$(c)"; else \
	  bash scripts/esperar.sh && bash scripts/fatos.sh $(e) && $(PY) -m liga.conferir $(e); fi

progresso:   ## o seu placar na trilha
	@bash scripts/esperar.sh
	@bash scripts/fatos.sh
	@$(PY) -m liga.progresso

recomecar:   ## APAGA o modelo no MLflow e recria o ponto de partida (seus arquivos e imagens ficam)
	@$(PY) -m liga.limpar
	@$(PY) -m liga.ponto_de_partida

# ---------------------------------------------------------------- chamados
cenario:     ## abre um chamado do dia a dia (make cenario c=j1); c=0 desfaz os abertos
	@test -n "$(c)" || (echo "uso: make cenario c=j1   (c=0 desfaz os abertos; a lista: make cenarios)" && exit 1)
	@bash scripts/cenario.sh abrir "$(c)"

dica:        ## a proxima dica de um chamado (make dica c=j1)
	@test -n "$(c)" || (echo "uso: make dica c=j1" && exit 1)
	@bash scripts/cenario.sh dica "$(c)"

cenarios:    ## os chamados do dia a dia: abertos, resolvidos e as dicas vistas
	@bash scripts/cenario.sh listar

# -------------------------------------------------------------- manutencao
testar-cenarios: ## (manutencao) abre, reprova e desfaz cada chamado; s=PASTA testa tambem as solucoes
	@bash scripts/testar_cenarios.sh $(s)

testar-trilha: ## (manutencao, repo privado) SOLUCOES=pasta: faz a trilha inteira e confere (APAGA o seu trabalho no MLflow)
	@test -n "$(SOLUCOES)" || (echo "uso: make testar-trilha SOLUCOES=caminho/da/pasta" && exit 1)
	@bash scripts/trilha_privada.sh "$(SOLUCOES)" bash manutencao/testar_trilha.sh

testar-docs: ## (prova) coerencia dos .md e sentinela da familia de imagens
	@docker run --rm -v "$$PWD":/app -w /app ghcr.io/sudoers-ai/liga-jupyter:$(FAMILIA) python manutencao/conferir_docs.py
	@python3 checar_familia.py .
	@$(MAKE) --no-print-directory conferir-videos
	@bash manutencao/provar_solucao_inexistente.sh

# ------------------------------------------------- provas publicas (sem solucao)
testar-sem-solucao: subir ## (prova) etapas reprovam sem nada feito + sentinela da familia
	@bash manutencao/provar_sem_solucao.sh
	@$(MAKE) --no-print-directory testar-docs

testar-com-solucao: subir ## (prova, repo privado) aplica SOLUCOES=pasta nos chamados: aprovam, e sem elas reprovam
	@test -n "$(SOLUCOES)" || (echo "uso: make testar-com-solucao SOLUCOES=caminho/da/pasta" && exit 1)
	@test -d "$(SOLUCOES)" || { echo "  A pasta das solucoes nao existe: $(SOLUCOES)"; exit 1; }
	@bash scripts/trilha_privada.sh "$(SOLUCOES)" bash manutencao/testar_trilha.sh
	@bash scripts/testar_cenarios.sh "$(SOLUCOES)"

# ---- restaurar-momento do MLOps: carga GERATIVA (= momento por md5) ----
# Sobrescreve o alvo generico do liga.mk: aqui o banco nao vem de uma imagem
# de dados, e sim do gerador canonico (identico ao momento por md5).
restaurar-momento:
	@if [ "$(SIM)" != "1" ]; then \
	  echo "  Isto APAGA o banco e recarrega o momento $(MOMENTO)."; \
	  printf "  Para confirmar, digite SIM: "; read r; \
	  [ "$$r" = "SIM" ] || { echo "  Cancelado."; exit 1; }; \
	fi
	@$(DC) up -d
	@bash scripts/esperar.sh
	@$(NO_JUPYTER) bash carga/carregar.sh --limpar
	@echo "  Momento $(MOMENTO) recarregado (carga do gerador canonico)."

# ---- atualizar do MLOps: recusa com chamado aberto (.cenarios/<c>.aberto) ----
# Sobrescreve o alvo do liga.mk, que procura o estado em .cenarios.json; aqui o
# estado dos chamados fica em .cenarios/ (um arquivo <c>.aberto por chamado).
atualizar:
	@if ls .cenarios/*.aberto >/dev/null 2>&1; then \
	  echo "  Feche ou desfaca os chamados abertos antes de atualizar."; exit 1; \
	fi
	@printf 'FAMILIA=%s\nMOMENTO=%s\n' '$(FAMILIA_DECL)' '$(MOMENTO_DECL)' > .liga.lock
	@echo "  Versao fixada: familia $(FAMILIA_DECL), momento $(MOMENTO_DECL)."
	@FAMILIA='$(FAMILIA_DECL)' MOMENTO='$(MOMENTO_DECL)' $(DC) pull
	@$(MAKE) --no-print-directory restaurar-momento SIM=1
