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
  2)
    if [ ! -f servico/Dockerfile ]; then
      echo -e "${A}⚠️  a etapa 1 não foi feita: copiando também o servico/Dockerfile do gabarito${F}"
      cp gabarito/01/Dockerfile servico/Dockerfile
    fi
    for f in test_features.py test_modelo.py test_api.py; do
      if [ -f "testes/$f" ]; then
        echo -e "${A}⚠️  testes/$f já existe: o seu fica.${F}"
      else
        cp "gabarito/02/testes/$f" "testes/$f"
        echo -e "${V}✅ testes/$f copiado do gabarito${F}"
      fi
    done
    if [ -f .github/workflows/ci.yml ]; then
      echo -e "${A}⚠️  .github/workflows/ci.yml já existe: o seu fica.${F}"
    else
      mkdir -p .github/workflows
      cp gabarito/02/.github/workflows/ci.yml .github/workflows/ci.yml
      echo -e "${V}✅ .github/workflows/ci.yml copiado do gabarito${F}"
    fi
    make --no-print-directory ci
    make --no-print-directory conferir e=2
    ;;
  3)
    for f in params.yaml treinar.py; do
      if [ -f "treino/$f" ]; then
        echo -e "${A}⚠️  treino/$f já existe: o seu fica.${F}"
      else
        cp "gabarito/03/treino/$f" "treino/$f"
        echo -e "${V}✅ treino/$f copiado do gabarito${F}"
      fi
    done
    make --no-print-directory treinar
    make --no-print-directory conferir e=3
    ;;
  4)
    for f in portao.yaml portao.py; do
      if [ -f "treino/$f" ]; then
        echo -e "${A}⚠️  treino/$f já existe: o seu fica.${F}"
      else
        cp "gabarito/04/treino/$f" "treino/$f"
        echo -e "${V}✅ treino/$f copiado do gabarito${F}"
      fi
    done
    if [ ! -f treino/ruim.yaml ]; then
      sed 's/  min_samples_leaf: 3$/  min_samples_leaf: 200/' gabarito/03/treino/params.yaml > treino/ruim.yaml
      echo -e "${V}✅ treino/ruim.yaml: a receita com min_samples_leaf: 200${F}"
    fi
    make --no-print-directory treinar receita=treino/ruim.yaml
    make --no-print-directory portao || echo -e "${V}   (barrado, como devia)${F}"
    make --no-print-directory treinar
    make --no-print-directory portao
    make --no-print-directory promover
    make --no-print-directory conferir e=4
    ;;
  5)
    if [ -f producao/deploy.sh ]; then
      echo -e "${A}⚠️  producao/deploy.sh já existe: o seu fica.${F}"
    else
      cp gabarito/05/producao/deploy.sh producao/deploy.sh
      chmod +x producao/deploy.sh
      echo -e "${V}✅ producao/deploy.sh copiado do gabarito${F}"
    fi
    make --no-print-directory ensaio-ingenuo || true
    versao=$(sed -n 's/.*"versao": *"\([0-9][0-9]*\)".*/\1/p' servico/modelo/modelo.json | head -1)
    make --no-print-directory deploy v="$versao"
    make --no-print-directory ensaio
    make --no-print-directory conferir e=5
    ;;
  6)
    for f in desafiante.yaml ab.py; do
      if [ -f "treino/$f" ]; then
        echo -e "${A}⚠️  treino/$f já existe: o seu fica.${F}"
      else
        cp "gabarito/06/treino/$f" "treino/$f"
        echo -e "${V}✅ treino/$f copiado do gabarito${F}"
      fi
    done
    make --no-print-directory treinar receita=treino/desafiante.yaml
    make --no-print-directory experimento modo=sombra
    make --no-print-directory trafego
    make --no-print-directory experimento modo=canary
    make --no-print-directory trafego
    make --no-print-directory analise
    make --no-print-directory experimento modo=nenhum
    make --no-print-directory conferir e=6
    ;;
  7)
    if [ -f observabilidade/alertas.yml ]; then
      echo -e "${A}⚠️  observabilidade/alertas.yml já existe: o seu fica.${F}"
    else
      cp gabarito/07/observabilidade/alertas.yml observabilidade/alertas.yml
      echo -e "${V}✅ observabilidade/alertas.yml copiado do gabarito${F}"
    fi
    make --no-print-directory observar
    make --no-print-directory incidente tipo=fila
    make --no-print-directory incidente tipo=queda
    make --no-print-directory conferir e=7
    ;;
  8)
    for f in vigia.yaml vigia.py retreino.yaml; do
      if [ -f "treino/$f" ]; then
        echo -e "${A}⚠️  treino/$f já existe: o seu fica.${F}"
      else
        cp "gabarito/08/treino/$f" "treino/$f"
        echo -e "${V}✅ treino/$f copiado do gabarito${F}"
      fi
    done
    if ! grep -q "corte_da_semana" treino/treinar.py; then
      if cmp -s treino/treinar.py gabarito/03/treino/treinar.py; then
        cp gabarito/08/treino/treinar.py treino/treinar.py
        echo -e "${V}✅ treino/treinar.py: o seu era o do gabarito da etapa 3; agora é o da etapa 8${F}"
      else
        echo -e "${R}❌ o seu treino/treinar.py ainda não tira o corte da semana: faça a seção 8.5${F}"
        echo "   (compare com gabarito/08/treino/treinar.py)"
        exit 1
      fi
    fi
    make --no-print-directory semana tipo=normal
    make --no-print-directory vigiar
    make --no-print-directory semana tipo=promocao
    make --no-print-directory vigiar
    make --no-print-directory semana tipo=promocao
    make --no-print-directory vigiar
    make --no-print-directory semana tipo=normal
    make --no-print-directory vigiar
    make --no-print-directory semana tipo=normal
    make --no-print-directory vigiar
    make --no-print-directory conferir e=8
    ;;
  9)
    for f in ficha.yaml privacidade.py; do
      if [ -f "governanca/$f" ]; then
        echo -e "${A}⚠️  governanca/$f já existe: o seu fica.${F}"
      else
        cp "gabarito/09/governanca/$f" "governanca/$f"
        echo -e "${V}✅ governanca/$f copiado do gabarito${F}"
      fi
    done
    make --no-print-directory auditoria || true
    make --no-print-directory model-card
    make --no-print-directory esquecer
    make --no-print-directory varrer
    make --no-print-directory conferir e=9
    ;;
  10)
    if [ -f servico/requirements.lock ]; then
      echo -e "${A}⚠️  servico/requirements.lock já existe: o seu fica.${F}"
    else
      make --no-print-directory travar
    fi
    if ! grep -q -- "--require-hashes" servico/Dockerfile; then
      if cmp -s servico/Dockerfile gabarito/01/Dockerfile; then
        cp gabarito/10/Dockerfile servico/Dockerfile
        echo -e "${V}✅ servico/Dockerfile: o seu era o do gabarito da etapa 1; agora é o da etapa 10${F}"
      else
        echo -e "${R}❌ o seu servico/Dockerfile ainda não instala com --require-hashes: faça a seção 10.3${F}"
        echo "   (compare com gabarito/10/Dockerfile)"
        exit 1
      fi
    fi
    make --no-print-directory imagem
    make --no-print-directory ci
    v=$(sed -n 's/.*"versao": *"\([0-9]*\)".*/\1/p' servico/modelo/modelo.json | head -1)
    make --no-print-directory deploy v="$v"
    make --no-print-directory ataque tipo=pacote
    make --no-print-directory ataque tipo=pickle
    make --no-print-directory ataque tipo=modelo
    make --no-print-directory conferir e=10
    ;;
  11)
    for f in premissas.yaml valor.py; do
      if [ -f "negocio/$f" ]; then
        echo -e "${A}⚠️  negocio/$f já existe: o seu fica.${F}"
      else
        cp "gabarito/11/negocio/$f" "negocio/$f"
        echo -e "${V}✅ negocio/$f copiado do gabarito${F}"
      fi
    done
    make --no-print-directory placar
    make --no-print-directory conferir e=11
    ;;
  12)
    mkdir -p monitoramento
    for f in grupos.yaml erro.py; do
      if [ -f "monitoramento/$f" ]; then
        echo -e "${A}⚠️  monitoramento/$f já existe: o seu fica.${F}"
      else
        cp "gabarito/12/monitoramento/$f" "monitoramento/$f"
        echo -e "${V}✅ monitoramento/$f copiado do gabarito${F}"
      fi
    done
    make --no-print-directory erro
    make --no-print-directory conferir e=12
    ;;
  13)
    mkdir -p lote
    for f in lote.yaml pontuar.py; do
      if [ -f "lote/$f" ]; then
        echo -e "${A}⚠️  lote/$f já existe: o seu fica.${F}"
      else
        cp "gabarito/13/lote/$f" "lote/$f"
        echo -e "${V}✅ lote/$f copiado do gabarito${F}"
      fi
    done
    make --no-print-directory lote
    make --no-print-directory conferir e=13
    ;;
  *)
    echo "uso: make gabarito e=<número da etapa, de 1 a 13>"
    exit 1
    ;;
esac
