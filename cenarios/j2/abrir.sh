# j2: o lote do parceiro, com a data em fusos variados, derruba a producao (o defeito ja esta no codigo)
precisa_no_ar postgres mlflow jupyter
precisa_producao
camp=$(champion); noar=$(no_ar)
{ [ -n "$noar" ] && [ "$noar" = "$camp" ]; } \
  || recusa "A produção não está com o @champion (versão ${camp:-?}; no ar: ${noar:-nada}). Ponha o campeão no ar antes: make deploy v=$camp"
py_linhas cenarios/j2/preparar.py
[ -z "$FALHAS" ] || exit 1
entregar "$ESTADO/j2.lote.json" chamados/j2.json
# o codigo de agora: a conferencia roda os testes do aluno nele, e eles tem que falhar
rm -rf "$ESTADO/j2.antes"; mkdir -p "$ESTADO/j2.antes"
cp -R liga "$ESTADO/j2.antes/liga"; cp servico/app.py "$ESTADO/j2.antes/app.py"
rm -rf "$ESTADO/j2.antes/liga/__pycache__"
