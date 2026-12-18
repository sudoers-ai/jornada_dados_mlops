#!/usr/bin/env bash
# ==========================================================================
# Monta a imagem de producao de uma versao qualquer do registry, SEM mexer
# em servico/modelo (onde fica o @champion).
#
#   bash scripts/imagem_da_versao.sh challenger
#
# Copia o codigo e o Dockerfile para .construcao/, exporta o modelo para la
# e monta a imagem a partir dessa copia: o mesmo Dockerfile, outro modelo.
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
source ./liga.versao 2>/dev/null || true; FAMILIA="${FAMILIA:-2027.1}"
alias="${1:-challenger}"
[ -f servico/Dockerfile ] || { echo "❌ falta o servico/Dockerfile (etapa 1)"; exit 1; }
rm -rf .construcao
mkdir -p .construcao/servico
cp -r liga .construcao/
cp servico/*.py servico/exemplo.json servico/requirements.txt servico/Dockerfile .construcao/servico/
if [ -f servico/requirements.lock ]; then cp servico/requirements.lock .construcao/servico/; fi
cp .dockerignore .construcao/
docker compose exec -T -e EXPORTAR_PARA=/app/.construcao/servico/modelo jupyter \
  python -W ignore -m servico.exportar "$alias" | grep -v "Próximo passo"
versao=$(sed -n 's/.*"versao": *"\([0-9][0-9]*\)".*/\1/p' .construcao/servico/modelo/modelo.json | head -1)
commit=$(git rev-parse --short HEAD 2>/dev/null || echo sem-commit)
tag="jornada_dados_mlops/antifraude:v${versao}"
docker build -q -f .construcao/servico/Dockerfile \
  --build-arg FAMILIA="$FAMILIA" \
  --build-arg MODELO_VERSAO="$versao" --build-arg GIT_COMMIT="$commit" -t "$tag" .construcao >/dev/null
rm -rf .construcao
id=$(docker image inspect -f '{{.Id}}' "$tag")
echo -e "\033[92m✅ imagem ${tag} montada\033[0m \033[90m(${id:7:12}; servico/modelo não mudou)\033[0m"
docker compose exec -T jupyter python -W ignore -m servico.marcar "$versao" "$tag" "$id" "$commit"
