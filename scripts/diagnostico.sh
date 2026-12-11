#!/usr/bin/env bash
# ==========================================================================
# Junta, num relatorio so, tudo que o instrutor precisa para te ajudar.
# Copie a saida inteira e mande para ele.
# ==========================================================================
set -uo pipefail
linha() { echo; echo "==================== $1 ===================="; }

linha "sistema"
uname -a
docker --version 2>&1
docker compose version 2>&1
make --version 2>&1 | head -1
echo "memoria do Docker: $(( $(docker info --format '{{.MemTotal}}' 2>/dev/null || echo 0) / 1024 / 1024 )) MB"
echo "pasta: $(pwd)"

linha "arquivo .env"
[ -f .env ] && cat .env || echo "(sem .env - usando os padroes)"

linha "containers"
docker ps -a --filter "name=mlops_" --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'

linha "imagens de producao (etapa 1)"
docker image ls jornada_dados_mlops/antifraude 2>&1
ls -la servico/ servico/modelo/ 2>&1 | head -30

linha "tabelas do DW e a tabela de treino (schema ml)"
docker exec mlops_postgres psql -U sudoers -d liga_sudoers_dw -c '\dt public.*' -c '\dt ml.*' 2>&1 | head -40

linha "onde o aluno esta na trilha (make status)"
bash scripts/status.sh 2>&1 | sed 's/\x1b\[[0-9;]*m//g'

linha "progresso"
docker compose exec -T jupyter python -W ignore::RuntimeWarning -m liga.progresso 2>&1 | tail -30

for c in mlops_postgres mlops_mlflow mlops_jupyter mlops_api mlops_servico; do
  linha "ultimas linhas do log: $c"
  docker logs --tail 15 "$c" 2>&1
done
