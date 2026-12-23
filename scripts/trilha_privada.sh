#!/usr/bin/env bash
# (prova privada) Copia para o clone os arquivos de <SOLUCOES>/trilha, roda o
# comando dado e apaga o que copiou.
# Uso: bash scripts/trilha_privada.sh <SOLUCOES> <comando...>
set -euo pipefail
cd "$(dirname "$0")/.."
origem="$1/trilha"; shift
[ -d "$origem" ] || { echo "Falta a pasta trilha/ nas solucoes: $origem"; exit 1; }
origem="$(cd "$origem" && pwd)"
lista="$(mktemp)"
(cd "$origem" && find . -type f ! -path '*/__pycache__/*') > "$lista"
while IFS= read -r f; do
  [ ! -e "$f" ] || { echo "Ja existe no curso, nao vou sobrescrever: $f"; rm -f "$lista"; exit 1; }
done < "$lista"
limpar() {
  while IFS= read -r f; do rm -f "$f"; rmdir -p "$(dirname "$f")" 2>/dev/null || true; done < "$lista"
  rm -f "$lista"
}
trap limpar EXIT
while IFS= read -r f; do mkdir -p "$(dirname "$f")"; cp "$origem/$f" "$f"; done < "$lista"
"$@"
