# j1: o proxy passa a mandar os pedidos para o slot com uma versao antiga; o @champion nao muda
precisa_no_ar postgres mlflow jupyter
precisa_producao
camp=$(champion)
[ -n "$camp" ] || recusa "Não achei o @champion no MLflow: faça antes a etapa 4 (make promover)."
a=$(ativo); o=$(outro "$a")
[ "$(versao_do_slot "$a")" = "$camp" ] \
  || recusa "A produção já não está com o @champion (versão $camp): o slot $a tem a versão $(versao_do_slot "$a"). Ponha o campeão no ar antes: make deploy v=$camp"
velha=$(versao_do_slot "$o")
if [ -z "$velha" ] || [ "$velha" = "$camp" ]; then
  velha=$(docker images --format '{{.Tag}}' jornada_dados_mlops/antifraude | sed -n 's/^v\([0-9][0-9]*\)$/\1/p' | grep -vx "$camp" | sort -n | head -1)
  [ -n "$velha" ] || recusa "Este chamado precisa da imagem de uma versão antiga, além da $camp (a etapa 5 deixa a versão 1 no outro slot)."
  { subir_slot "$o" "$velha" >/dev/null && esperar_saudavel "$o"; } || recusa "Não consegui ligar a versão $velha no slot $o: make logs s=$o"
fi
apontar "$o" >/dev/null || recusa "Não consegui virar o tráfego para o slot $o: make logs s=proxy"
echo "$a" > "$ESTADO/j1.slot"; echo "$camp" > "$ESTADO/j1.champion"; echo "$velha" > "$ESTADO/j1.errada"
