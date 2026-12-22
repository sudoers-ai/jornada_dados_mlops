# p2: o retreino mensal pede uma fila de 2% (o mesmo modelo, outro corte); o portao aprova, e ele vai para o ar
precisa_no_ar postgres mlflow jupyter
precisa_producao
camp=$(champion); noar=$(no_ar)
{ [ -n "$camp" ] && [ "$noar" = "$camp" ]; } \
  || recusa "A produção não está com o @champion (versão ${camp:-?}; no ar: ${noar:-nada}). Ponha o campeão no ar antes: make deploy v=$camp"
for f in treino/treinar.py treino/portao.yaml treino/portao.py producao/deploy.sh; do
  [ -f "$f" ] || recusa "Falta o $f: este chamado pede a trilha até a etapa 5. 🧭 Travou? Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode \`make conferir e=5\` para ver o que falta e peça ajuda na Recepção da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta."
done
py_linhas cenarios/p2/preparar.py antes
[ -z "$FALHAS" ] || exit 1
echo -e "  ${C}o retreino mensal: treina, passa no portão e vai para o ar (uns 2 minutos) ...${F}"
export QUEM="Caio, de Dados" MOTIVO="retreino mensal"
commit=$(git rev-parse --short HEAD 2>/dev/null || echo sem-commit)
if ! docker compose exec -T -e QUEM -e MOTIVO -e GIT_COMMIT="$commit" jupyter \
     python -W ignore -m treino.treinar .cenarios/p2.mensal.yaml >"$ESTADO/p2.log" 2>&1; then
  recusa "O retreino não rodou com o seu treino/treinar.py: $(tail -1 "$ESTADO/p2.log")"
fi
docker compose exec -T -e QUEM -e MOTIVO jupyter python -W ignore -m liga.auditoria treino .cenarios/p2.mensal.yaml >/dev/null 2>&1
py_linhas cenarios/p2/preparar.py treinou
[ -z "$FALHAS" ] || exit 1
if ! docker compose exec -T -e QUEM -e MOTIVO jupyter python -W ignore -m liga.portao >"$ESTADO/p2.log" 2>&1; then
  py cenarios/p2/desfazer.py >/dev/null 2>&1; rm -f "$ESTADO/p2.json"
  recusa "O seu portão já barra o retreino mensal (a saída está em $ESTADO/p2.log): este chamado parte do portão da etapa 4"
fi
bash scripts/promover.sh >"$ESTADO/p2.log" 2>&1 \
  || recusa "O retreino passou no portão, mas não foi para o ar: veja $ESTADO/p2.log"
ruim=$(sed -n 's/.*"ruim": *"\([0-9]*\)".*/\1/p' "$ESTADO/p2.json")
[ "$(no_ar)" = "$ruim" ] || recusa "O retreino (versão $ruim) não ficou no ar: veja $ESTADO/p2.log"
