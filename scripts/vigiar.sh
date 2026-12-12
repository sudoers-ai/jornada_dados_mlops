#!/usr/bin/env bash
# ==========================================================================
# make vigiar - o vigia (liga/vigia.py) e, se ele mandar, o gatilho:
#   make treinar receita=<acao>  ->  make portao  ->  make promover
# Nenhum passo pula o anterior: um retreino barrado pelo portao nao vai ao ar.
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
export QUEM="${QUEM:-$(git config user.name 2>/dev/null || whoami)}"
V="\033[92m"; R="\033[91m"; N="\033[1m"; F="\033[0m"
bash scripts/esperar.sh >/dev/null
commit=$(git rev-parse --short HEAD 2>/dev/null || echo sem-commit)
docker compose exec -T -e QUEM -e MOTIVO -e GIT_COMMIT="$commit" jupyter python -W ignore -m liga.vigia
codigo=$?
[ $codigo -eq 3 ] || exit $codigo

# o porque de cada troca de alias do gatilho, na trilha de auditoria (etapa 9)
export MOTIVO="gatilho do vigia: $(docker compose exec -T jupyter python -c "import json; print('; '.join(json.load(open('.fatos/vigia.json'))[-1]['motivos']))")"
acao=$(sed -n 's/^acao: *\([^ #]*\).*/\1/p' treino/vigia.yaml | head -1)
if grep -qE "^ *referencia: *semana" "$acao" && ! grep -q "corte_da_semana" treino/treinar.py; then
  echo -e "${R}❌ a receita ${acao} tira o corte da semana, mas o seu treino/treinar.py ainda não sabe fazer isso${F}"
  echo "   faça a seção 8.5 do roteiro e rode make vigiar de novo"
  docker compose exec -T -e QUEM -e MOTIVO jupyter python -m liga.vigia registrar 0 - 0; exit 1
fi
echo; echo -e "${N}== o gatilho 1/3: make treinar receita=${acao}${F}"
if ! make --no-print-directory treinar receita="$acao"; then
  docker compose exec -T -e QUEM -e MOTIVO jupyter python -m liga.vigia registrar 0 - 0; exit 1
fi
versao=$(docker compose exec -T -e QUEM -e MOTIVO jupyter python -W ignore -c "
from liga.experimento import preparar, MODELO; preparar()
from mlflow import MlflowClient; print(MlflowClient().get_model_version_by_alias(MODELO, 'candidato').version)")
echo; echo -e "${N}== o gatilho 2/3: make portao${F}"
if ! make --no-print-directory portao; then
  echo -e "${R}o portão barrou o retreino: o campeão continua no ar.${F}"
  docker compose exec -T -e QUEM -e MOTIVO jupyter python -m liga.vigia registrar "$versao" barrado 0; exit 1
fi
echo; echo -e "${N}== o gatilho 3/3: make promover${F}"
if make --no-print-directory promover; then
  docker compose exec -T -e QUEM -e MOTIVO jupyter python -m liga.vigia registrar "$versao" aprovado 1
  tipo=$(docker compose exec -T -e QUEM -e MOTIVO jupyter python -c "import json; print(json.load(open('.fatos/vigia.json'))[-1]['relatorio']['semana'])")
  echo; echo -e "${V}✅ o gatilho terminou: a versão ${versao} está no ar.${F}"
  echo "   Confira com a mesma semana: make semana tipo=${tipo} e make vigiar"
else
  docker compose exec -T -e QUEM -e MOTIVO jupyter python -m liga.vigia registrar "$versao" aprovado 0; exit 1
fi
