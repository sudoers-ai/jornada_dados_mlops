#!/usr/bin/env bash
# ==========================================================================
# make trafego - a semana do teste pelo proxy, com o experimento que estiver
# ligado (make experimento). Junta tambem o que o proxy e a sombra anotaram.
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
# imagem de ferramentas da familia (liga.versao); o padrao vale fora do make
source ./liga.versao 2>/dev/null || true; FAMILIA="${FAMILIA:-2027.1}"
FERRAMENTAS="ghcr.io/sudoers-ai/liga-jupyter:${FAMILIA}"
source scripts/producao.sh
R="\033[91m"; C="\033[90m"; F="\033[0m"
[ -n "$(ativo)" ] || { echo -e "${R}❌ a produção ainda não está no proxy: faça a etapa 5${F}"; exit 1; }
read -r modo desafiante p 2>/dev/null < producao/nginx/experimento.modo || { modo=nenhum; desafiante=-; p=0; }
mkdir -p .fatos
inicio=$(date -u +%Y-%m-%dT%H:%M:%SZ)
sleep 1
echo -e "${C}tráfego: os pedidos do teste, pelo proxy, com o experimento '${modo}' ...${F}"
docker run --rm --name mlops_trafego --network jornada_dados_mlops_net --user "$(id -u):$(id -g)" \
  -v "$PWD":/app -w /app -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
  "$FERRAMENTAS" python -W ignore -m liga.trafego correr http://proxy:80 "$modo" "$desafiante" "$p" \
  || { echo -e "${R}❌ o tráfego não rodou${F}"; exit 1; }
sleep 2
docker logs --since "$inicio" mlops_proxy 2>&1 | grep '^{"cliente"' > ".fatos/proxy_${modo}.jsonl" || true
if [ "$modo" = "sombra" ]; then
  docker logs --since "$inicio" mlops_desafiante 2>&1 | grep '"evento": "predicao"' > .fatos/sombra.jsonl || true
fi
docker compose exec -T jupyter python -W ignore -m liga.trafego resumo "$modo"
