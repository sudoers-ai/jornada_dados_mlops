#!/usr/bin/env bash
# ==========================================================================
# (manutencao) Faz a trilha do zero, pelo gabarito, como um aluno travado
# faria, e confere. APAGA o trabalho no MLflow e as imagens do antifraude.
# O seu servico/Dockerfile, se existir, vai para entregas/ antes.
#
#   make testar-trilha
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
V="\033[92m"; R="\033[91m"; F="\033[0m"

if [ -f servico/Dockerfile ]; then
  mkdir -p entregas
  cp servico/Dockerfile "entregas/Dockerfile_$(date +%F_%H%M%S)"
  rm servico/Dockerfile
fi
rm -rf servico/modelo .fatos
docker compose --profile producao rm -sf servico >/dev/null 2>&1 || true
for img in $(docker image ls jornada_dados_mlops/antifraude --format '{{.Repository}}:{{.Tag}}'); do
  docker image rm "$img" >/dev/null
done
make --no-print-directory recomecar

# nenhuma prova pode passar antes de a etapa ser feita
if make --no-print-directory conferir e=1 >/dev/null 2>&1; then
  echo -e "${R}❌ a prova da etapa 1 passa antes de a etapa ser feita${F}"; exit 1
fi
make --no-print-directory gabarito e=1
make --no-print-directory conferir
echo -e "${V}✅ trilha refeita pelo gabarito e conferida${F}"
