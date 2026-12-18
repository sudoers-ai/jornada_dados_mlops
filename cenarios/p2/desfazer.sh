# p2: se o retreino ainda e o @champion, volta (make rollback); o @anterior volta para onde estava; o retreino fica barrado
if [ -f "$ESTADO/p2.json" ]; then
  . scripts/producao.sh
  ruim=$(sed -n 's/.*"ruim": *"\([0-9]*\)".*/\1/p' "$ESTADO/p2.json")
  antes=$(sed -n 's/.*"champion": *"\([0-9]*\)".*/\1/p' "$ESTADO/p2.json")
  if [ -n "$ruim" ] && [ "$(champion)" = "$ruim" ]; then
    a=$(ativo)
    if [ "$(versao_do_slot "$a")" = "$ruim" ] && [ "$(versao_do_slot "$(outro "$a")")" = "$antes" ]; then
      MOTIVO="o chamado p2 foi desfeito" bash scripts/rollback.sh >/dev/null 2>&1 \
        && echo "  A produção voltou para a versão $antes (make rollback)."
    else
      echo "  O @champion ainda é a versão $ruim, a do retreino: volte com make deploy v=$antes"
    fi
  fi
  py cenarios/p2/desfazer.py
fi
rm -f "$ESTADO/p2.json" "$ESTADO/p2.mensal.yaml" "$ESTADO/p2.log"
