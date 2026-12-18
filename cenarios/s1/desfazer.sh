# s1: os aliases e a producao voltam para antes da troca por fora (o seu deploy.sh e a trilha ficam)
. scripts/producao.sh
if [ -f "$ESTADO/s1.env" ]; then
  . "$ESTADO/s1.env"
  docker compose exec -T -e QUEM jupyter python -W ignore cenarios/s1/desfazer.py 2>/dev/null | tr -d '\r'
  a=$(ativo)
  if [ "$(versao_do_slot "$a")" = "$X" ] && [ "$(versao_do_slot "$SLOT")" = "$CAMP" ]; then
    apontar "$SLOT" >/dev/null && echo "  O tráfego voltou para o slot $SLOT (versão $CAMP)."
  fi
  for s in azul verde; do
    [ "$s" != "$(ativo)" ] && [ "$(versao_do_slot "$s")" = "$X" ] || continue
    v=$OUTRO_ANTES; [ -n "$v" ] && [ "$v" != "$X" ] || v=$ANT
    if docker image inspect "jornada_dados_mlops/antifraude:v$v" >/dev/null 2>&1 \
       && subir_slot "$s" "$v" >/dev/null && esperar_saudavel "$s"; then
      echo "  O slot $s voltou para a versão $v."
    fi
  done
fi
rm -f "$ESTADO/s1.env"
