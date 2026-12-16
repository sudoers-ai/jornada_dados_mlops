# j3: tudo fixado; a imagem monta; o mesmo Python e as mesmas versoes do treino; as notas da producao
precisa_no_ar jupyter
f=chamados/j3; img=jornada_dados_mlops/lote:j3
{ [ -f "$f/Dockerfile" ] && [ -f "$f/requirements.txt" ]; } || recusa "Faltam os arquivos do lote em $f: abra o chamado de novo (make cenario c=j3)"
soltas=$(grep -vE '^[[:space:]]*(#|$)' "$f/requirements.txt" | grep -v '==' | sed 's/[[:space:]].*//' | tr '\n' ' ' || true)
if [ -z "$soltas" ]; then passou "todas as bibliotecas de $f/requirements.txt têm a versão fixada (==)"
else falhou "sem versão fixa em $f/requirements.txt: $soltas"; fi
echo -e "  ${C}docker build -f $f/Dockerfile -t $img .   (na primeira vez, baixa as bibliotecas)${F}"
if ! saida=$(docker build -f "$f/Dockerfile" -t "$img" . 2>&1); then
  linhas=$(echo "$saida" | grep -E "Unknown compiler|No matching distribution|ResolutionImpossible|which is not installed|has requirement|error: |╰─>" \
    | sed -E 's/^(#[0-9]+ )?[0-9]+\.[0-9]+ +//' | awk '!visto[$0]++' | tail -6)
  [ -n "$linhas" ] || linhas=$(echo "$saida" | grep -v '^[[:space:]]*$' | tail -6)
  echo "$linhas" | sed 's/^/     /'
  falhou "a imagem do lote não monta (o fim do erro está acima)"
  return 0
fi
passou "a imagem do lote monta"
pyimg=$(docker run --rm --network none --entrypoint python "$img" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null | tr -d '\r')
docker run --rm --network none --entrypoint pip "$img" freeze 2>/dev/null | tr -d '\r' > "$ESTADO/j3.freeze"
docker run --rm --network none --entrypoint pip "$img" check > "$ESTADO/j3.check" 2>&1; echo "codigo=$?" >> "$ESTADO/j3.check"
docker run --rm --network none --entrypoint python "$img" lote.py > "$ESTADO/j3.saida" 2>&1 || true
py_linhas cenarios/j3/verificar.py "${pyimg:-?}"
