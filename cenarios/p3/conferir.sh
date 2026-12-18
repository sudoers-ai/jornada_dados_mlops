# p3: o vigia avisa a campanha sem mandar agir, cala na semana normal e continua avisando a promocao da etapa 8
precisa_no_ar postgres mlflow jupyter
precisa_producao
echo -e "  ${C}(passa as três semanas pela produção e pelo seu vigia; nada é gravado na ml.producao)${F}"
py_linhas cenarios/p3/verificar.py
