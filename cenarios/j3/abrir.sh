# j3: a imagem do lote noturno, com a base e as bibliotecas sem versao fixa
precisa_no_ar jupyter
[ -f servico/modelo/modelo.json ] || recusa "O lote usa o modelo exportado: faça antes a etapa 1 (make exportar)."
for f in Dockerfile Dockerfile.dockerignore requirements.txt lote.py; do
  entregar "cenarios/j3/modelo/$f" "chamados/j3/$f"
done
