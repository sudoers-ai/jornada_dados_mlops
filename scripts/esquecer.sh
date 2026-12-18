#!/usr/bin/env bash
# ==========================================================================
# make esquecer - o que ja foi gravado com o id_pessoa passa a ter o pseudonimo
#   1. .fatos/ e a ml.producao: o id trocado pelo pseudonimo (liga/privacidade.py)
#   2. o log do proxy: o Docker nao edita log; o container e recriado, e o log
#      antigo vai junto (o proxy fica cerca de um segundo fora do ar)
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
V="\033[92m"; R="\033[91m"; C="\033[90m"; F="\033[0m"
docker compose exec -T jupyter python -W ignore -m liga.privacidade esquecer || exit 1
if docker inspect mlops_proxy >/dev/null 2>&1; then
  echo -e "${C}  recriando o mlops_proxy (o log dele tinha o X-Cliente de verdade) ...${F}"
  docker compose --profile azulverde up -d --no-deps --force-recreate proxy >/dev/null 2>&1 \
    || { echo -e "${R}❌ o proxy não voltou: make producao${F}"; exit 1; }
  for _ in $(seq 1 30); do
    docker exec mlops_proxy curl -fsS http://localhost/proxy/saude >/dev/null 2>&1 && break
    sleep 1
  done
fi
echo -e "${V}✅ esquecido.${F} Confira: make varrer"
