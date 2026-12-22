# p3: a semana da promocao "Volta, cliente!" (clientes sumidos ha meses) chega a ml.producao; a coluna que mudou esta no ignorar
precisa_no_ar postgres mlflow jupyter
precisa_producao
camp=$(champion); noar=$(no_ar)
{ [ -n "$camp" ] && [ "$noar" = "$camp" ]; } \
  || recusa "A produção não está com o @champion (versão ${camp:-?}; no ar: ${noar:-nada}). Ponha o campeão no ar antes: make deploy v=$camp"
for f in treino/vigia.yaml treino/vigia.py; do
  [ -f "$f" ] || recusa "Falta o $f: este chamado é do vigia da etapa 8. 🧭 Travou? Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode \`make conferir e=8\` para ver o que falta e peça ajuda na Recepção da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta."
done
py_linhas cenarios/p3/preparar.py
[ -z "$FALHAS" ] || exit 1
