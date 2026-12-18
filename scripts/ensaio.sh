#!/usr/bin/env bash
# ==========================================================================
# make ensaio - troca a versao no ar com pedidos chegando sem parar, e conta
# quantos falharam.
#
#   bash scripts/ensaio.sh azulverde   o seu producao/deploy.sh com a versao do @anterior,
#                                      e depois o rollback (de volta ao @champion)
#   bash scripts/ensaio.sh ingenuo     a troca da etapa 4: recriar o mlops_servico
#
# A carga roda num container na rede do projeto (liga/carga.py).
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
# imagem de ferramentas da familia (liga.versao); o padrao vale fora do make
source ./liga.versao 2>/dev/null || true; FAMILIA="${FAMILIA:-2027.1}"
FERRAMENTAS="ghcr.io/sudoers-ai/liga-jupyter:${FAMILIA}"
source scripts/producao.sh
R="\033[91m"; C="\033[90m"; F="\033[0m"
modo="${1:-azulverde}"
mkdir -p .fatos

versoes=$(docker compose exec -T jupyter python -W ignore -c "
from liga.experimento import preparar, MODELO; preparar()
from mlflow import MlflowClient; c = MlflowClient()
print(c.get_model_version_by_alias(MODELO, 'champion').version, c.get_model_version_by_alias(MODELO, 'anterior').version)
" 2>/dev/null) || { echo -e "${R}❌ falta o @champion ou o @anterior no registry: faça a etapa 4 (make promover)${F}"; exit 1; }
read -r campeao anterior <<< "$versoes"

if [ "$modo" = "azulverde" ]; then
  [ -f producao/deploy.sh ] || { echo -e "${R}❌ falta o producao/deploy.sh (seção 5.3 do roteiro)${F}"; exit 1; }
  [ -n "$(ativo)" ] || { echo -e "${R}❌ a produção ainda não está no proxy: rode make deploy (seção 5.4)${F}"; exit 1; }
  url="http://proxy:80"
else
  if [ -n "$(ativo)" ]; then
    echo "  a produção já está no proxy: o ensaio ingênuo é do mlops_servico, de antes da etapa 5."
    exit 0
  fi
  ligado servico || { echo -e "${R}❌ o mlops_servico não está no ar: make servir${F}"; exit 1; }
  url="http://servico:8000"
fi
for v in "$campeao" "$anterior"; do
  docker image inspect "jornada_dados_mlops/antifraude:v$v" >/dev/null 2>&1 || {
    echo -e "${R}❌ falta a imagem da versão $v: make exportar alias=... e make imagem${F}"; exit 1; }
done

rm -f .fatos/carga.parar .fatos/carga.json
docker rm -f mlops_carga >/dev/null 2>&1
docker run -d --name mlops_carga --network jornada_dados_mlops_net --user "$(id -u):$(id -g)" \
  -v "$PWD":/app -w /app -e PYTHONPATH=/app "$FERRAMENTAS" \
  python -W ignore -m liga.carga correr "$url" >/dev/null
echo -e "${C}carga: 4 clientes mandando pedidos para ${url} ...${F}"
sleep 4

if [ "$modo" = "azulverde" ]; then
  echo; echo "== make deploy v=$anterior (o @anterior)"
  bash producao/deploy.sh "$anterior"; troca1=$?
  sleep 3
  echo; echo "== rollback: de volta ao @champion (versão $campeao)"
  bash scripts/producao.sh voltar; troca2=$?
  passos=("deploy_v$anterior=$troca1" "rollback_v$campeao=$troca2")
else
  echo; echo "== make servir v=$anterior (recria o container)"
  make --no-print-directory servir v="$anterior" >/dev/null 2>&1; troca1=$?
  sleep 3
  echo "== make servir v=$campeao (recria de novo)"
  make --no-print-directory servir v="$campeao" >/dev/null 2>&1; troca2=$?
  passos=("servir_v$anterior=$troca1" "servir_v$campeao=$troca2")
fi
sleep 4
touch .fatos/carga.parar
docker wait mlops_carga >/dev/null 2>&1
docker rm mlops_carga >/dev/null 2>&1
rm -f .fatos/carga.parar
docker compose exec -T jupyter python -W ignore -m liga.carga resumo "$modo" "${passos[@]}"
