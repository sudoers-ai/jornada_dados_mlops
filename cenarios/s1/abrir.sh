# s1: alguem aponta o @champion, direto no MLflow, para uma versao barrada pelo portao e a poe no ar
precisa_no_ar postgres mlflow jupyter
precisa_producao
. scripts/producao.sh
[ -f producao/deploy.sh ] || recusa "Falta o producao/deploy.sh: faça antes a etapa 5."
camp=$(champion); a=$(ativo); o=$(outro "$a")
[ "$(versao_do_slot "$a")" = "$camp" ] \
  || recusa "A produção não está com o @champion (versão $camp; o slot $a tem a $(versao_do_slot "$a")). Ponha o campeão no ar antes: make deploy v=$camp"
rm -f "$ESTADO/s1.env"
py_linhas cenarios/s1/preparar.py
{ [ -z "$FALHAS" ] && [ -f "$ESTADO/s1.env" ]; } || recusa "Não consegui preparar o chamado: $FALHAS"
. "$ESTADO/s1.env"
echo "SLOT=$a" >> "$ESTADO/s1.env"; echo "OUTRO=$o" >> "$ESTADO/s1.env"; echo "OUTRO_ANTES=$(versao_do_slot "$o")" >> "$ESTADO/s1.env"
if ! docker image inspect "jornada_dados_mlops/antifraude:v$X" >/dev/null 2>&1; then
  echo -e "  ${C}(montando a imagem da versão $X, como quem fez a troca fez)${F}"
  py -c "from mlflow import MlflowClient; from liga.experimento import MODELO, preparar; preparar(); MlflowClient().set_registered_model_alias(MODELO, 'chamado_s1', '$X')" >/dev/null
  bash scripts/imagem_da_versao.sh chamado_s1 >/dev/null 2>&1; ok=$?
  py -c "from mlflow import MlflowClient; from liga.experimento import MODELO, preparar; preparar(); MlflowClient().delete_registered_model_alias(MODELO, 'chamado_s1')" >/dev/null
  [ $ok -eq 0 ] || { rm -f "$ESTADO/s1.env"; recusa "Não consegui montar a imagem da versão $X: make exportar e make imagem funcionam?"; }
fi
{ subir_slot "$o" "$X" >/dev/null && esperar_saudavel "$o"; } \
  || { rm -f "$ESTADO/s1.env"; recusa "Não consegui ligar a versão $X no slot $o: make logs s=$o"; }
# a troca por fora: o alias muda no MLflow, sem passar pela trilha
py -c "from mlflow import MlflowClient; from liga.experimento import MODELO, preparar; preparar(); MlflowClient().set_registered_model_alias(MODELO, 'champion', '$X')" >/dev/null
if ! apontar "$o" >/dev/null; then
  py -c "from mlflow import MlflowClient; from liga.experimento import MODELO, preparar; preparar(); MlflowClient().set_registered_model_alias(MODELO, 'champion', '$camp')" >/dev/null
  rm -f "$ESTADO/s1.env"; recusa "Não consegui virar o tráfego para o slot $o: make logs s=proxy"
fi
