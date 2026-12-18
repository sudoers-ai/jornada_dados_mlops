#!/usr/bin/env bash
# ==========================================================================
# make incidente tipo=fila|queda - provoca o problema e cronometra o alerta.
#   fila    so pedidos de fraude por alguns minutos (liga/incidente.py)
#   queda   desliga o slot SEM trafego, espera o alerta e liga de novo
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
# imagem de ferramentas da familia (liga.versao); o padrao vale fora do make
source ./liga.versao 2>/dev/null || true; FAMILIA="${FAMILIA:-2027.1}"
FERRAMENTAS="ghcr.io/sudoers-ai/liga-jupyter:${FAMILIA}"
source scripts/producao.sh
R="\033[91m"; C="\033[90m"; F="\033[0m"
tipo="${1:-}"
case "$tipo" in fila|queda) ;; *) echo "uso: make incidente tipo=fila | tipo=queda"; exit 1 ;; esac
[ "$(docker inspect -f '{{.State.Running}}' mlops_prometheus 2>/dev/null)" = "true" ] \
  || { echo -e "${R}❌ o Prometheus não está no ar: make observar${F}"; exit 1; }
a=$(ativo)
[ -n "$a" ] || { echo -e "${R}❌ a produção ainda não está no proxy: faça a etapa 5${F}"; exit 1; }
mkdir -p .fatos

rodar() {
  docker run --rm --network jornada_dados_mlops_net --user "$(id -u):$(id -g)" \
    -v "$PWD":/app -w /app -e PYTHONPATH=/app "$FERRAMENTAS" \
    python -W ignore -m liga.incidente "$@"
}
rodar esperar "$tipo" || exit 1

if [ "$tipo" = "fila" ]; then
  echo -e "${C}incidente: só pedidos de fraude, sem parar, pelo proxy ...${F}"
  rodar "$tipo"; codigo=$?
else
  o=$(outro "$a")
  ligado "$o" || { echo -e "${R}❌ o slot $o (o sem tráfego) não está ligado: make producao${F}"; exit 1; }
  echo -e "${C}incidente: desligando o slot $o (o sem tráfego; os clientes não sentem) ...${F}"
  docker stop "mlops_$o" >/dev/null
  rodar "$tipo"; codigo=$?
  echo -e "${C}religando o slot $o ...${F}"
  docker start "mlops_$o" >/dev/null
  esperar_saudavel "$o" || echo -e "${R}❌ o slot $o não voltou saudável: make producao${F}"
fi
exit $codigo
