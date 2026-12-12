#!/usr/bin/env bash
# ==========================================================================
# make ci - a integracao continua do antifraude (etapa 2).
#
# Os mesmos cinco passos, na mesma ordem, na sua maquina e no GitHub
# Actions (.github/workflows/ci.yml). Qualquer passo que falha para tudo:
# nada segue com um defeito conhecido.
#
# A imagem do CI tem a tag :ci e nao e anotada no registry: o CI prova que a
# imagem monta e preve; quem coloca uma imagem no ar e o deploy (etapa 5).
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
V="\033[92m"; R="\033[91m"; C="\033[90m"; N="\033[1m"; F="\033[0m"
mkdir -p .fatos
inicio=$(date +%s)

registrar() {   # o resultado vai para .fatos/ci.json, que o make conferir le
  commit=$(git rev-parse --short HEAD 2>/dev/null || echo sem-commit)
  echo "{\"passou\": $1, \"passo\": $2, \"commit\": \"${commit}\", \"quando\": $(date +%s)}" > .fatos/ci.json
}
passo() { echo; echo -e "${N}[$1/5] $2${F}"; }
falhou() {
  registrar false "$1"
  echo; echo -e "${R}❌ O CI parou no passo $1.${F} Leia a mensagem acima, corrija e rode ${N}make ci${F} de novo."
  exit 1
}

bash scripts/esperar.sh || falhou 0

passo 1 "erros de código (ruff)"
docker compose exec -T jupyter ruff check || falhou 1

passo 2 "o modelo do @champion (make exportar)"
make --no-print-directory exportar || falhou 2

passo 3 "os testes (pytest)"
docker compose exec -T jupyter python -m pytest || falhou 3

passo 4 "a imagem monta (a de teste, com a tag :ci)"
bash scripts/imagem.sh ci || falhou 4

passo 5 "a imagem prevê sem rede"
docker run --rm --network none jornada_dados_mlops/antifraude:ci python -m servico.autoteste || falhou 5

registrar true 5
echo
echo -e "${V}✅ CI passou${F} ${C}($(( $(date +%s) - inicio ))s)${F}"
