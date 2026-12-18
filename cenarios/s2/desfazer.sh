# s2: tira a mudanca do colega (se ainda for a dele), devolve a imagem limpa e recria os slots com a vazada
. scripts/producao.sh
if [ -f "$ESTADO/s2.env" ]; then
  . "$ESTADO/s2.env"
  py cenarios/s2/pedidos.py descodigo 2>/dev/null | tr -d '\r'
  img=jornada_dados_mlops/antifraude:v$CAMP
  if [ "$(docker image inspect -f '{{.Id}}' "$img" 2>/dev/null)" = "$VAZADA" ] && docker image inspect "$LIMPA" >/dev/null 2>&1; then
    docker tag "$LIMPA" "$img"
  fi
  vazado() { [ "$(docker inspect -f '{{.Image}}' "mlops_$1" 2>/dev/null)" = "$VAZADA" ]; }
  if vazado "$(ativo)" && ligado "$SLOT" && ! vazado "$SLOT" && [ "$(versao_do_slot "$SLOT")" = "$CAMP" ]; then
    apontar "$SLOT" >/dev/null && echo "  O tráfego voltou para o slot $SLOT."
  fi
  for s in azul verde; do
    vazado "$s" || continue
    v=$CAMP; [ "$s" = "$(ativo)" ] || [ -z "$OUTRO_ANTES" ] || v=$OUTRO_ANTES
    subir_slot "$s" "$v" >/dev/null && esperar_saudavel "$s" && echo "  O slot $s voltou para a imagem v$v (o log com o id foi junto)."
  done
fi
rm -f "$ESTADO/s2.env" "$ESTADO"/s2.*.json "$ESTADO"/s2.log_*
