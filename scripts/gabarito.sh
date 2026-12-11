#!/usr/bin/env bash
# ==========================================================================
# make gabarito e=N - faz por voce os passos de uma etapa e confere.
#
# Nao apaga o que voce escreveu: se o arquivo da etapa ja existe, ele fica.
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
V="\033[92m"; A="\033[93m"; R="\033[91m"; C="\033[90m"; N="\033[1m"; F="\033[0m"
e="${1:-}"

case "$e" in
  1)
    if [ -f servico/Dockerfile ]; then
      echo -e "${A}⚠️  servico/Dockerfile já existe: o seu fica.${F} ${C}(para usar o do gabarito: rm servico/Dockerfile e rode de novo)${F}"
    else
      cp gabarito/01/Dockerfile servico/Dockerfile
      echo -e "${V}✅ servico/Dockerfile copiado de gabarito/01/Dockerfile${F}"
    fi
    make --no-print-directory exportar
    make --no-print-directory imagem
    make --no-print-directory testar-imagem
    make --no-print-directory servir
    make --no-print-directory conferir e=1
    ;;
  [2-9]|1[01])
    echo -e "${A}🚧 A etapa $e ainda está em construção.${F} Por enquanto, a trilha vai até a etapa 1."
    exit 1
    ;;
  *)
    echo "uso: make gabarito e=<número da etapa, de 1 a 11>"
    exit 1
    ;;
esac
