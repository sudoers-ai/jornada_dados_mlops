#!/usr/bin/env bash
# ==========================================================================
# (manutencao) Faz a trilha do zero, pelo gabarito, como um aluno travado
# faria, e confere. APAGA o trabalho no MLflow e as imagens do antifraude.
# Os arquivos que o aluno escreve vao para entregas/ antes.
#
#   make testar-trilha
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
V="\033[92m"; R="\033[91m"; F="\033[0m"

# o que o aluno escreve em cada etapa
DO_ALUNO=(servico/Dockerfile testes/test_features.py testes/test_modelo.py testes/test_api.py
          .github/workflows/ci.yml treino/params.yaml treino/treinar.py
          treino/portao.yaml treino/portao.py treino/ruim.yaml producao/deploy.sh
          treino/desafiante.yaml treino/ab.py observabilidade/alertas.yml
          treino/vigia.yaml treino/vigia.py treino/retreino.yaml
          governanca/ficha.yaml governanca/privacidade.py servico/requirements.lock
          negocio/premissas.yaml negocio/valor.py
          monitoramento/grupos.yaml monitoramento/erro.py lote/lote.yaml lote/pontuar.py)
copia="entregas/antes_do_teste_$(date +%F_%H%M%S)"
for f in "${DO_ALUNO[@]}"; do
  if [ -f "$f" ]; then
    mkdir -p "$copia/$(dirname "$f")"
    cp "$f" "$copia/$f"
    rm "$f"
  fi
done
[ -d "$copia" ] && echo "  os seus arquivos foram guardados em $copia"
rm -rf servico/modelo .fatos producao/nginx/ativo.inc producao/nginx/experimento.* .construcao governanca/model_card.md .varredura .ataque negocio/placar.md monitoramento/erro.md lote/resultado.md
docker compose --profile producao --profile azulverde rm -sf servico proxy azul verde desafiante >/dev/null 2>&1 || true
docker compose --profile observabilidade rm -sf prometheus grafana >/dev/null 2>&1 || true
for img in $(docker image ls jornada_dados_mlops/antifraude --format '{{.Repository}}:{{.Tag}}'); do
  docker image rm "$img" >/dev/null
done
make --no-print-directory recomecar

ETAPAS=$(docker compose exec -T jupyter python -c \
  "from liga.etapas import ETAPAS; print(' '.join(str(n) for n, _, _, ok in ETAPAS if ok))")
for e in $ETAPAS; do
  # nenhuma prova pode passar antes de a etapa ser feita
  if make --no-print-directory conferir e="$e" >/dev/null 2>&1; then
    echo -e "${R}❌ a prova da etapa $e passa antes de a etapa ser feita${F}"; exit 1
  fi
  make --no-print-directory gabarito e="$e"
done
make --no-print-directory conferir
echo -e "${V}✅ trilha refeita pelo gabarito e conferida (etapas: $ETAPAS)${F}"
