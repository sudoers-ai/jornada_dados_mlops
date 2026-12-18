# s3: as ultimas semanas com as fraudes confirmadas: a fraude que passa direto sobe num grupo so
precisa_no_ar postgres mlflow jupyter
precisa_producao
camp=$(champion); noar=$(no_ar)
{ [ -n "$noar" ] && [ "$noar" = "$camp" ]; } \
  || recusa "A produção não está com o @champion (versão ${camp:-?}; no ar: ${noar:-nada}). Ponha o campeão no ar antes: make deploy v=$camp"
echo -e "  ${C}(as 6 últimas semanas passam pela produção: leva uns segundos)${F}"
py_linhas cenarios/s3/semanas.py criar
[ -z "$FALHAS" ] && [ -f "$ESTADO/s3.json" ] || recusa "Não consegui gravar as semanas: $FALHAS"
