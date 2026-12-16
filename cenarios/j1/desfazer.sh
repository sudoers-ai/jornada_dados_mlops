# j1: se a producao ainda esta com a versao errada, o trafego volta para o slot de antes
. scripts/producao.sh
s=$(cat "$ESTADO/j1.slot" 2>/dev/null || true); errada=$(cat "$ESTADO/j1.errada" 2>/dev/null || true)
if [ -n "$s" ] && ligado "$s" && [ "$(versao_do_slot "$(ativo)")" = "$errada" ]; then
  apontar "$s" >/dev/null && echo "  O tráfego voltou para o slot $s."
fi
rm -f "$ESTADO/j1.slot" "$ESTADO/j1.champion" "$ESTADO/j1.errada"
