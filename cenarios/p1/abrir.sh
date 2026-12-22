# p1: o alerta do plantao (observabilidade/alertas_plantao.yml) divide sem somar: da 100% com qualquer pedido
precisa_no_ar postgres mlflow jupyter
precisa_producao
[ -f observabilidade/alertas.yml ] \
  || recusa "Este chamado é dos alertas da etapa 7: faça-a antes (observabilidade/alertas.yml). 🧭 Travou? Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode \`make conferir e=7\` para ver o que falta e peça ajuda na Recepção da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta."
[ "$(docker inspect -f '{{.State.Running}}' mlops_prometheus 2>/dev/null)" = true ] \
  || recusa "O Prometheus está desligado. Rode: make observar"
o=$(outro "$(ativo)")
ligado "$o" || recusa "O slot $o (o sem tráfego) está desligado, e o alerta de slot fora do ar tocaria por isso. Religue: make producao"
f=observabilidade/alertas_plantao.yml
if [ -f "$f" ] && ! cmp -s cenarios/p1/alertas_plantao.yml "$f"; then
  mkdir -p chamados/p1; cp "$f" chamados/p1/alertas_plantao.yml
  echo -e "  ${C}A versão que você tinha de $f ficou em chamados/p1/alertas_plantao.yml${F}"
fi
cp cenarios/p1/alertas_plantao.yml "$f"
if ! bash scripts/observar.sh >/dev/null 2>&1; then
  rm -f "$f"; bash scripts/observar.sh >/dev/null 2>&1
  recusa "O Prometheus recusou as regras de observabilidade/: rode make observar e leia o erro"
fi
