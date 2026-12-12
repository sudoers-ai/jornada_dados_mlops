#!/usr/bin/env bash
# ==========================================================================
# make observar - sobe o Prometheus e o Grafana e (re)le as suas regras de
# alerta (observabilidade/alertas.yml). Rode de novo depois de editar as regras.
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
V="\033[92m"; R="\033[91m"; A="\033[93m"; C="\033[90m"; N="\033[1m"; F="\033[0m"
docker compose --profile observabilidade up -d --quiet-pull prometheus grafana >/dev/null 2>&1 \
  || { docker compose --profile observabilidade up -d prometheus grafana; exit 1; }
for _ in $(seq 1 60); do
  docker exec mlops_prometheus wget -qO- http://localhost:9090/-/ready >/dev/null 2>&1 && break
  sleep 1
done
# o Prometheus le as regras de novo; se o arquivo tem erro, a resposta diz qual
erro=$(docker exec mlops_prometheus wget -qO- --post-data='' http://localhost:9090/-/reload 2>&1)
if [ $? -ne 0 ]; then
  echo -e "${R}❌ o Prometheus recusou as regras:${F}"
  motivo=$(docker logs --since 30s mlops_prometheus 2>&1 | grep "loading groups failed" | tail -1 \
    | sed -E 's/.*err="([^"]*)".*/\1/; s#/etc/prometheus/liga/#observabilidade/#')
  echo "   ${motivo:-$erro}"
  echo "   corrija observabilidade/alertas.yml e rode make observar de novo"
  exit 1
fi
regras=$(docker exec mlops_prometheus wget -qO- http://localhost:9090/api/v1/rules 2>/dev/null \
  | grep -o '"name":"[^"]*","query"' | sed 's/"name":"\([^"]*\)".*/\1/' | tr '\n' ' ')
echo -e "${V}✅ Prometheus e Grafana no ar${F}"
echo -e "   Prometheus  http://localhost:${PORTA_PROMETHEUS:-9190}   ${C}(Graph: consultas PromQL; Alerts: as regras)${F}"
echo -e "   Grafana     http://localhost:${PORTA_GRAFANA:-3100}   ${C}(o painel 'Antifraude em produção')${F}"
if [ -n "$regras" ]; then
  echo -e "   regras de alerta carregadas: ${N}${regras}${F}"
else
  echo -e "   ${A}nenhuma regra de alerta carregada:${F} você as escreve em observabilidade/alertas.yml (seção 7.4)"
fi
