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
| `make testar` | `python -m pytest` no container de ferramentas | os testes de `testes/` (etapa 2); `t=test_api.py` roda um arquivo só |
| `make mutantes` | `python -m liga.mutantes` | planta 6 defeitos numa cópia do código e vê se os testes pegam (etapa 2) |
| `make ci` | `bash scripts/ci.sh` | ruff, exportar, testes, imagem `:ci` e autoteste sem rede: o mesmo que o GitHub Actions roda (etapa 2) |
| `make treinar` | `python -m treino.treinar` no container, com o commit de `git rev-parse` | treina com a receita de `treino/params.yaml` e registra uma versão `@candidato` (etapa 3); `receita=outro.yaml` usa outra receita |
| `make reproduzir v=4` | `python -m liga.reproduzir 4` | refaz a versão com a receita que o run dela guardou e compara as notas (etapa 3) |
| `make comparar a=1 b=4` | `python -m liga.comparar 1 4` | duas versões lado a lado no teste (etapa 3) |
| `make portao` | `python -m liga.portao` | mede o `@candidato` contra o `@champion` e aplica `treino/portao.yaml` (etapa 4) |
| `make promover` | `bash scripts/promover.sh` | o `@candidato` aprovado vira `@champion` (o antigo fica `@anterior`), exporta, monta a imagem e troca o serviço (etapa 4) |
| `make deploy v=7` | `bash producao/deploy.sh 7` | põe a versão no slot livre, espera saudável e vira o proxy (etapa 5) |
| `make rollback` | `bash scripts/rollback.sh` | o proxy volta para o outro slot, o `@champion` acompanha e o modelo é exportado (etapa 5) |
| `make ensaio` | `bash scripts/ensaio.sh azulverde` | carga sem parar enquanto o deploy e o rollback trocam a versão; conta as falhas (etapa 5) |
| `make ensaio-ingenuo` | `bash scripts/ensaio.sh ingenuo` | o mesmo, recriando o container como na etapa 4 (etapa 5) |
| `make producao` | `bash scripts/producao.sh religar` e `estado` | religa o proxy e os slots e mostra qual recebe os pedidos (etapa 5) |
| `make experimento modo=sombra` | `bash scripts/experimento.sh sombra` | o `@challenger` num terceiro container, recebendo cópia de cada pedido (etapa 6); `modo=canary p=10` divide os clientes; `modo=nenhum` desliga |
| `make trafego` | `bash scripts/trafego.sh` | os pedidos do teste pelo proxy, com `X-Cliente`, e o que o proxy e a sombra anotaram (etapa 6) |
| `make analise` | `python -m liga.analise` | a sombra pareada e o A/B com o seu `treino/ab.py` (etapa 6) |
| `make observar` | `bash scripts/observar.sh` | sobe o Prometheus e o Grafana e lê de novo as suas regras de `observabilidade/alertas.yml` (etapa 7) |
| `make incidente tipo=fila` | `bash scripts/incidente.sh fila` | só pedidos de fraude pelo proxy, até o seu alerta disparar; `tipo=queda` desliga o slot sem tráfego (etapa 7) |
| `make semana tipo=normal` | `python -m liga.semana normal` | os pedidos da última semana pelo proxy, gravados com a nota em `ml.producao`; `tipo=promocao` simula a promoção (etapa 8) |
| `make vigiar` | `bash scripts/vigiar.sh` | o vigia olha a semana com o seu `treino/vigia.py`; se mandar agir, `make treinar`, `make portao` e `make promover` (etapa 8) |
| `make auditoria` | `python -m liga.auditoria` | a trilha de quem trocou cada alias, quando e por quê, contra os aliases de agora (etapa 9) |
| `make assumir alias=challenger motivo="..."` | `python -m liga.auditoria assumir` | põe na trilha uma troca de alias feita por fora, com o porquê (etapa 9) |
| `make model-card` | `python -m liga.model_card` | o model card do `@champion`: o registry, a trilha e a sua `governanca/ficha.yaml` (etapa 9) |
| `make varrer` | `bash scripts/varrer.sh` | procura `id_pessoa` de verdade nos logs, nos fatos e na `ml.producao` (etapa 9) |
| `make esquecer` | `bash scripts/esquecer.sh` | troca o id pelo pseudônimo no que já foi gravado e aplica o prazo de retenção (etapa 9) |
| `make travar` | `python -m liga.travar` | o `servico/requirements.lock`: cada pacote com os sha256 que o PyPI publicou (etapa 10) |
| `make ataque tipo=pacote` | `bash scripts/ataque.sh pacote` | um pacote falso oferecido ao `pip`, sem e com hash; `tipo=pickle` e `tipo=modelo` são os outros dois ataques (etapa 10) |
| `make placar` | `python -m liga.placar` | o placar do MLOps: a entrega da trilha e o valor de cada `@champion` em R$, em `negocio/placar.md` (etapa 11) |
| `make conferir e=1` | `bash scripts/fatos.sh` e `python -m liga.conferir 1` | a prova da etapa |
| `make progresso` | `python -m liga.progresso` | o placar |
| `make gabarito e=1` | `bash scripts/gabarito.sh 1` | faz os passos da etapa por você |
| `make cenarios` | `bash scripts/cenario.sh listar` | os chamados do dia a dia: abertos, resolvidos e as dicas vistas |
| `make cenario c=j1` | `bash scripts/cenario.sh abrir j1` | abre o chamado `j1`: cria o problema e mostra o pedido (`c=0` desfaz os abertos) |
| `make dica c=j1` | `bash scripts/cenario.sh dica j1` | a próxima dica do chamado (são 3) |
| `make conferir c=j1` | `bash scripts/cenario.sh conferir j1` | resolveu o chamado? sem estragar o resto? |
| `make psql` | `psql` no container `mlops_postgres` | consultar o banco |
| `make logs s=servico` | `docker compose logs -f servico` | log de um serviço |
| `make recomecar` | `python -m liga.limpar` e `python -m liga.ponto_de_partida` | apaga as versões e os runs e volta ao ponto de partida |
| `make carregar args=--limpar` | `carga/carregar.sh --limpar` | recarrega o banco do zero |
| `make derruba` | `docker compose --profile producao down` | para tudo, **mantendo** dados, imagens e arquivos |
| `make limpar` | `bash scripts/limpar.sh` (`docker compose down -v`) | mostra o que vai apagar, pede `APAGAR` e **apaga** banco e MLflow |
| `make consertar` | `docker compose up -d --force-recreate` | recria containers, sem apagar dados |
| `make diagnostico` | `bash scripts/diagnostico.sh` | relatório para quem for te ajudar |
| `make testar-trilha` | `bash manutencao/testar_trilha.sh` | manutenção: refaz a trilha pelo gabarito (**apaga** o seu trabalho no MLflow) |
| `make testar-docs` | `python manutencao/conferir_docs.py` (no container de ferramentas) | manutenção: links e comandos |
