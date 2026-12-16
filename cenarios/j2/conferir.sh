# j2: a producao pontua o lote com a hora de Brasilia; os testes do aluno pegam o defeito
precisa_no_ar postgres mlflow jupyter
echo -e "  ${C}(roda os seus testes duas vezes: no código de agora e no de quando o chamado abriu)${F}"
py_linhas cenarios/j2/verificar.py
