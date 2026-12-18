#!/usr/bin/env bash
# ==========================================================================
# (prova, sem Docker) Pasta de solucoes que nao existe nao pode passar.
#
# make testar-com-solucao SOLUCOES=/nao/existe tem de parar com erro e dizer
# o motivo, e o scripts/testar_cenarios.sh tambem (antes, o cd falhava mudo,
# a pasta virava vazia e saia "chamados testados" sem aplicar nada).
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
falhas=0
nao() { echo "  X $*"; falhas=$((falhas + 1)); }
ok()  { echo "  ok $*"; }
FALSA="/nao/existe/$$"

# 1) o alvo do Makefile (-o subir: nao sobe nada, so confere a pasta)
saida=$(make --no-print-directory -o subir testar-com-solucao SOLUCOES="$FALSA" 2>&1); rc=$?
if [ $rc -ne 0 ] && printf '%s' "$saida" | grep -q "A pasta das solucoes nao existe"; then
  ok "make recusa SOLUCOES que nao existe"
else nao "make testar-com-solucao com pasta inexistente deveria sair com erro (rc=$rc)"; fi

# 2) o script, isolado (cenario.sh de mentira; sem cenarios/ nada abre)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/scripts"
cp scripts/testar_cenarios.sh "$tmp/scripts/"
printf '#!/usr/bin/env bash\nexit 0\n' > "$tmp/scripts/cenario.sh"
saida=$(bash "$tmp/scripts/testar_cenarios.sh" "$FALSA" 2>&1); rc=$?
if [ $rc -ne 0 ] && printf '%s' "$saida" | grep -q "A pasta das solucoes nao existe" \
   && ! printf '%s' "$saida" | grep -q "chamados testados"; then
  ok "testar_cenarios.sh recusa pasta que nao existe"
else nao "testar_cenarios.sh com pasta inexistente deveria sair com erro (rc=$rc)"; fi
mkdir -p "$tmp/solucoes"
if bash "$tmp/scripts/testar_cenarios.sh" "$tmp/solucoes" >/dev/null 2>&1; then
  ok "testar_cenarios.sh aceita pasta que existe"
else nao "testar_cenarios.sh deveria aceitar uma pasta que existe"; fi

[ "$falhas" -eq 0 ] || exit 1
echo "OK pasta de solucoes inexistente e recusada."
