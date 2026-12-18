# s2: o "log da Prevencao", de um colega, grava o id_pessoa de cada nota no log da producao
precisa_no_ar postgres mlflow jupyter
precisa_producao
. scripts/producao.sh
[ -f governanca/privacidade.py ] || recusa "Este chamado é da etapa 9: falta o governanca/privacidade.py (o pseudônimo)."
git diff --quiet -- servico/app.py 2>/dev/null \
  || recusa "O servico/app.py está diferente do original (git diff servico/app.py): este chamado parte dele. Guarde o seu e volte com: git checkout servico/app.py"
camp=$(champion); a=$(ativo); o=$(outro "$a")
[ "$(versao_do_slot "$a")" = "$camp" ] \
  || recusa "A produção não está com o @champion (versão $camp; o slot $a tem a $(versao_do_slot "$a")). Ponha o campeão no ar antes: make deploy v=$camp"
exportada=$(sed -n 's/.*"versao": *"\([0-9][0-9]*\)".*/\1/p' servico/modelo/modelo.json 2>/dev/null | head -1)
[ "$exportada" = "$camp" ] || recusa "O servico/modelo tem a versão ${exportada:-nenhuma}, e o @champion é a $camp: rode make exportar"
img=jornada_dados_mlops/antifraude:v$camp
limpa=$(docker image inspect -f '{{.Id}}' "$img" 2>/dev/null) || recusa "Falta a imagem $img: rode make imagem"
py_linhas cenarios/s2/pedidos.py referencia
py_linhas cenarios/s2/pedidos.py codigo
echo -e "  ${C}(o colega monta a imagem e faz o deploy)${F}"
if ! docker build -q -f servico/Dockerfile --build-arg MODELO_VERSAO="$camp" \
     --build-arg GIT_COMMIT="$(git rev-parse --short HEAD 2>/dev/null || echo sem-commit)" -t "$img" . >/dev/null 2>&1; then
  py cenarios/s2/pedidos.py descodigo >/dev/null
  recusa "A imagem com a mudança do colega não montou: make imagem funciona?"
fi
printf 'CAMP=%s\nSLOT=%s\nOUTRO=%s\nOUTRO_ANTES=%s\nLIMPA=%s\nVAZADA=%s\n' "$camp" "$a" "$o" "$(versao_do_slot "$o")" \
  "$limpa" "$(docker image inspect -f '{{.Id}}' "$img")" > "$ESTADO/s2.env"
{ subir_slot "$o" "$camp" >/dev/null && esperar_saudavel "$o" && apontar "$o" >/dev/null; } \
  || { ( . cenarios/s2/desfazer.sh ); recusa "A versão do colega não subiu no slot $o: make logs s=$o"; }
py_linhas cenarios/s2/pedidos.py trafego
