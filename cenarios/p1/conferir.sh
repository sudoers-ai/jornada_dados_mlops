# p1: um dia normal sem alerta; no simulado da fila, o FilaAltaNoSlot toca com o slot; os alertas da etapa 7 continuam
precisa_no_ar jupyter
. scripts/producao.sh
[ "$(docker inspect -f '{{.State.Running}}' mlops_prometheus 2>/dev/null)" = true ] \
  || recusa "O Prometheus está desligado. Rode: make observar"
a=$(ativo); o=$(outro "$a")
[ -n "$a" ] || recusa "A produção não está no proxy: make producao"
ligado "$o" || recusa "O slot $o (o sem tráfego) está desligado, e o alerta de slot fora do ar tocaria por isso. Religue: make producao"
echo -e "  ${C}(leva uns 3 minutos: um dia normal pelo proxy e depois o simulado da fila)${F}"
py_linhas cenarios/p1/verificar.py "$a"
