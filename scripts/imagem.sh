#!/usr/bin/env bash
# ==========================================================================
# make imagem - monta a imagem de producao com o modelo de servico/modelo.
#
# Por baixo, e um `docker build` com dois argumentos (a versao do modelo e o
# commit do codigo), seguido da anotacao da imagem no Model Registry.
#
#   scripts/imagem.sh ci   monta a imagem de TESTE do make ci, com a tag :ci,
#                          sem anotar o registry: o CI nao mexe no que esta
#                          em producao (quem troca a imagem no ar e o deploy).
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
# versao da familia (liga.versao): vai para o docker build como --build-arg
source ./liga.versao 2>/dev/null || true; FAMILIA="${FAMILIA:-2027.1}"
V="\033[92m"; R="\033[91m"; C="\033[90m"; N="\033[1m"; F="\033[0m"

if [ ! -f servico/Dockerfile ]; then
  echo -e "  ${R}❌${F} falta o arquivo ${N}servico/Dockerfile${F}: você o escreve na seção 1.4 do roteiro."
  echo "     🧭 Travou? Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode \`make conferir e=1\` para ver o que falta e peça ajuda na Recepção da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta."
  exit 1
fi
if [ ! -f servico/modelo/modelo.json ]; then
  echo -e "  ${R}❌${F} servico/modelo está vazia. Rode antes: ${N}make exportar${F}"
  exit 1
fi
versao=$(sed -n 's/.*"versao": *"\([0-9][0-9]*\)".*/\1/p' servico/modelo/modelo.json | head -1)
commit=$(git rev-parse --short HEAD 2>/dev/null || echo sem-commit)
tag="jornada_dados_mlops/antifraude:v${versao}"
[ "${1:-}" = "ci" ] && tag="jornada_dados_mlops/antifraude:ci"

echo -e "${C}docker build -f servico/Dockerfile --build-arg FAMILIA=${FAMILIA} --build-arg MODELO_VERSAO=${versao} --build-arg GIT_COMMIT=${commit} -t ${tag} .${F}"
docker build -f servico/Dockerfile \
  --build-arg FAMILIA="$FAMILIA" \
  --build-arg MODELO_VERSAO="$versao" --build-arg GIT_COMMIT="$commit" \
  -t "$tag" .

id=$(docker image inspect -f '{{.Id}}' "$tag")
mb=$(( $(docker image inspect -f '{{.Size}}' "$tag") / 1000 / 1000 ))
echo
echo -e "${V}✅ imagem ${tag} montada${F} ${C}(${mb} MB, ${id:7:12})${F}"
[ "${1:-}" = "ci" ] && exit 0
docker compose exec -T jupyter python -W ignore -m servico.marcar "$versao" "$tag" "$id" "$commit"
echo -e "   ${N}Próximo passo: make testar-imagem${F}"
