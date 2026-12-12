#!/usr/bin/env bash
# ==========================================================================
# make rollback - a versao nova deu problema: volta para a anterior, ja.
#
#   1. o trafego volta para o outro slot, que continua ligado (instantaneo)
#   2. o registry acompanha: @champion volta para a versao desse slot e a
#      que saiu fica como @anterior
#   3. servico/modelo volta a ter o @champion (make exportar)
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
export QUEM="${QUEM:-$(git config user.name 2>/dev/null || whoami)}"
source scripts/producao.sh
a=$(ativo)
if [ -z "$a" ]; then
  echo "❌ a produção ainda não está no proxy: o rollback é da etapa 5 (make deploy)"
  exit 1
fi
volta=$(versao_do_slot "$(outro "$a")")
bash scripts/producao.sh voltar
docker compose exec -T -e QUEM -e MOTIVO jupyter python -W ignore -m liga.promover voltar "$volta"
make --no-print-directory exportar | grep -v "Próximo passo"
