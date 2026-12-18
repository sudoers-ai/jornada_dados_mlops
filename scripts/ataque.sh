#!/usr/bin/env bash
# ==========================================================================
# make ataque tipo=pacote|pickle|modelo - tres ataques a cadeia do modelo, em
# containers descartaveis e SEM REDE (--network none). Nada toca a producao.
# O que cada um faz esta em liga/ataque.py.
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
# imagens da familia (liga.versao); o padrao vale fora do make
source ./liga.versao 2>/dev/null || true; FAMILIA="${FAMILIA:-2027.1}"
FERRAMENTAS="ghcr.io/sudoers-ai/liga-jupyter:${FAMILIA}"
PYTHON_BASE="ghcr.io/sudoers-ai/liga-python:${FAMILIA}"
V="\033[92m"; R="\033[91m"; A="\033[93m"; C="\033[90m"; N="\033[1m"; F="\033[0m"
tipo="${1:-}"
PY="docker compose exec -T jupyter python -W ignore -m liga.ataque"
DESCARTAVEL="docker run --rm --network none"
rm -rf .ataque && mkdir -p .ataque .fatos
trap 'rm -rf .ataque' EXIT

case "$tipo" in
pacote)
  versao=$($PY fazer-pacote .ataque/pacote | tail -1)
  echo -e "${N}Um threadpoolctl ${versao} FALSO${F} ${C}(o nome e a versão do verdadeiro), oferecido ao pip${F}"
  echo
  echo -e "1. ${N}sem hash${F} ${C}(pip install --no-deps -r requirements.txt, como até a etapa 9)${F}"
  saida=$($DESCARTAVEL -v "$PWD/.ataque/pacote":/falso:ro -e PIP_ROOT_USER_ACTION=ignore \
    -e PIP_DISABLE_PIP_VERSION_CHECK=1 "$PYTHON_BASE" sh -c \
    "pip install -q --no-index --find-links /falso --no-deps threadpoolctl==$versao && python -c 'import threadpoolctl' && cat /tmp/invadido" 2>&1)
  if echo "$saida" | grep -q "pacote falso rodou"; then
    sem=executou
    echo -e "   ${R}💥 o pip instalou o falso, e importar o pacote rodou o código dele${F}"
  else
    sem=nao_rodou
    echo "   o falso não rodou:"; echo "$saida" | tail -3 | sed 's/^/   /'
  fi
  echo
  echo -e "2. ${N}com hash${F} ${C}(pip install --require-hashes -r requirements.lock)${F}"
  if [ ! -s .ataque/pacote/so_este.lock ]; then
    com=sem_lock
    echo -e "   ${A}⚠️  não há servico/requirements.lock: nada confere o arquivo. Rode make travar (seção 10.2)${F}"
  else
    saida=$($DESCARTAVEL -v "$PWD/.ataque/pacote":/falso:ro -e PIP_ROOT_USER_ACTION=ignore \
      -e PIP_DISABLE_PIP_VERSION_CHECK=1 "$PYTHON_BASE" \
      pip install --no-index --find-links /falso --require-hashes --no-deps -r /falso/so_este.lock 2>&1)
    if echo "$saida" | grep -q "DO NOT MATCH THE HASHES"; then
      com=barrado
      echo -e "   ${V}🛡️  o pip recusou: o sha256 do arquivo não está no lock${F}"
      echo "$saida" | grep -E "Expected sha256|Got " | head -2 | sed 's/^ */      /'
    else
      com=entrou
      echo -e "   ${R}❌ o pip não recusou:${F}"; echo "$saida" | tail -3 | sed 's/^/   /'
    fi
  fi
  $PY registrar-pacote "$sem" "$com"
  ;;
pickle)
  $PY fazer-pickle .ataque/pickle
  echo -e "${N}Um \"modelo\" que roda um comando ao ser carregado${F} ${C}(num container descartável, sem rede)${F}"
  echo
  docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD":/app -w /app -e PYTHONPATH=/app \
    "$FERRAMENTAS" python -W ignore -m liga.ataque carregar-pickle .ataque/pickle
  ;;
modelo)
  [ -f servico/modelo/modelo.json ] || { echo -e "${R}❌ servico/modelo está vazia: make exportar${F}"; exit 1; }
  versao=$($PY fazer-modelo .ataque/modelo | tail -1)
  imagem="jornada_dados_mlops/antifraude:v${versao}"
  docker image inspect "$imagem" >/dev/null 2>&1 || { echo -e "${R}❌ falta a imagem ${imagem}: make imagem${F}"; exit 1; }
  echo -e "${N}A pasta do modelo trocada, na imagem ${imagem}${F} ${C}(um container descartável, sem rede)${F}"
  resultado=()
  for caso in so_o_arquivo com_o_json; do
    [ "$caso" = so_o_arquivo ] && echo -e "\n1. ${N}só o arquivo do modelo trocado${F}" \
      || echo -e "\n2. ${N}o arquivo trocado e o modelo.json \"corrigido\"${F} ${C}(sha256 novo e os.system na lista de confiança)${F}"
    saida=$($DESCARTAVEL -v "$PWD/.ataque/modelo/$caso":/app/servico/modelo:ro "$imagem" \
      python -c "import servico.app" 2>&1)
    motivo=$(echo "$saida" | grep -o "RuntimeError: .*" | tail -1 | sed 's/^RuntimeError: //')
    if [ -n "$motivo" ]; then
      resultado+=(recusou)
      echo -e "   ${V}🛡️  a API não subiu:${F} $motivo"
    else
      resultado+=(subiu)
      echo -e "   ${R}❌ a API subiu com o modelo trocado${F}"; echo "$saida" | tail -3 | sed 's/^/   /'
    fi
  done
  $PY registrar-modelo "$versao" "${resultado[0]}" "${resultado[1]}"
  ;;
*)
  echo "uso: make ataque tipo=pacote | tipo=pickle | tipo=modelo"; exit 1 ;;
esac
