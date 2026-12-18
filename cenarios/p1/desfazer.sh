# p1: tira do Prometheus o arquivo do plantao; se voce mexeu nele, a sua versao fica em chamados/p1/
f=observabilidade/alertas_plantao.yml
if [ -f "$f" ]; then
  if ! cmp -s cenarios/p1/alertas_plantao.yml "$f"; then
    mkdir -p chamados/p1; cp "$f" chamados/p1/alertas_plantao.yml
    echo "  A sua versão de $f ficou em chamados/p1/alertas_plantao.yml."
  fi
  rm -f "$f"
  [ "$(docker inspect -f '{{.State.Running}}' mlops_prometheus 2>/dev/null)" = true ] && bash scripts/observar.sh >/dev/null 2>&1
fi
true
