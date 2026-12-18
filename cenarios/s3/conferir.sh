# s3: o erro por grupo de cada semana e o alerta, nas semanas de verdade e em semanas inventadas
precisa_no_ar postgres mlflow jupyter
[ -f "$ESTADO/s3.json" ] || recusa "O chamado s3 perdeu o estado: desfaça e abra de novo (make cenario c=0 e make cenario c=s3)"
py_linhas cenarios/s3/verificar.py
