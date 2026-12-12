#!/usr/bin/env bash
# ==========================================================================
# make promover - o @candidato aprovado vira @champion e vai para o ar.
#
#   1. o registry (liga/promover.py): @champion -> candidato, @anterior -> o campeao que sai
#   2. make exportar, make imagem, make servir: a imagem nova no lugar da velha
#
# Ate a etapa 5, o passo 2 recria o container: por alguns segundos o servico
# fica fora do ar. Depois da etapa 5, quem troca e o producao/deploy.sh (azul/verde).
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
export QUEM="${QUEM:-$(git config user.name 2>/dev/null || whoami)}"
bash scripts/esperar.sh
docker compose exec -T -e QUEM -e MOTIVO jupyter python -W ignore -m liga.promover
make --no-print-directory exportar | grep -v "Próximo passo"
make --no-print-directory imagem
if [ -f producao/nginx/ativo.inc ] && [ -f producao/deploy.sh ]; then
  versao=$(sed -n 's/.*"versao": *"\([0-9][0-9]*\)".*/\1/p' servico/modelo/modelo.json | head -1)
  bash producao/deploy.sh "$versao"
else
  make --no-print-directory servir
fi
