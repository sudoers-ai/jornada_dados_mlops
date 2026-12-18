#!/usr/bin/env bash
# ==========================================================================
# (prova publica) Cada etapa que conta reprova sem nada feito.
#
# Roda depois de "make subir", num checkout limpo (sem o trabalho do aluno).
# Nao aplica gabarito nem imprime numero: so o nome da etapa e reprovou/ok.
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
V="\033[92m"; R="\033[91m"; F="\033[0m"

etapas=$(docker compose exec -T jupyter python -c \
  "from liga.etapas import ETAPAS; print(' '.join(str(n) for n, _, _, ok in ETAPAS if ok))" 2>/dev/null | tr -d '\r')
[ -n "$etapas" ] || { echo -e "${R}nao consegui ler as etapas (o ambiente esta no ar?)${F}"; exit 1; }

for e in $etapas; do
  if make --no-print-directory conferir e="$e" >/dev/null 2>&1; then
    echo -e "  ${R}X a prova da etapa $e passa sem a etapa feita${F}"; exit 1
  fi
  echo -e "  ${V}ok${F} etapa $e reprova sem nada feito"
done
echo -e "${V}OK${F} todas as etapas que contam reprovam sem solucao."
