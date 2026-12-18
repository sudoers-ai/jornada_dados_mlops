# s2: pedidos novos aos dois slots; o log com o pseudonimo e sem o id_pessoa; a varredura limpa
precisa_no_ar postgres mlflow jupyter
. scripts/producao.sh
[ -f "$ESTADO/s2.env" ] || recusa "O chamado s2 perdeu o estado: desfaça e abra de novo (make cenario c=0 e make cenario c=s2)"
. "$ESTADO/s2.env"
a=$(ativo); o=$(outro "$a")
if ! ligado "$o"; then falhou "o slot $o (o do rollback) está desligado: sem ele, o próximo rollback não é instantâneo"; return 0; fi
py_linhas cenarios/s2/pedidos.py mandar http://proxy:80 ativo
py_linhas cenarios/s2/pedidos.py mandar "http://$o:8000" outro
sleep 1
# o fim de cada log (sem --since: o relogio do Docker pode nao ser o da maquina); o verificar fica com a ultima linha de cada pedido
docker logs --tail 2000 "mlops_$a" > "$ESTADO/s2.log_ativo" 2>&1
docker logs --tail 2000 "mlops_$o" > "$ESTADO/s2.log_outro" 2>&1
py_linhas cenarios/s2/verificar.py "$a" "$o" "$CAMP"
rm -f "$ESTADO"/s2.log_*      # a copia dos logs tambem e dado pessoal: nao fica
echo -e "  ${C}make varrer (os logs de agora, os fatos e a ml.producao)${F}"
saida=$(bash scripts/varrer.sh 2>&1); cod=$?
if [ $cod -eq 0 ]; then
  passou "make varrer: nenhum id_pessoa nos logs, nos fatos e na ml.producao, depois dos pedidos novos"
else
  lugares=$(echo "$saida" | sed 's/\x1b\[[0-9;]*m//g' | grep -E '^ +❌ ' | sed -E 's/^ +❌ +//; s/ {2,}.*//' | paste -sd, - | sed 's/,/, /g')
  falhou "make varrer ainda acha o id_pessoa em: ${lugares:-?} (o Docker não edita log: o que foi gravado só some com o container)"
fi
