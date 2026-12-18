# s3: apaga a tabela das semanas; os seus arquivos (treino/grupos.*) ficam
docker compose exec -T jupyter python -W ignore cenarios/s3/semanas.py apagar >/dev/null 2>&1
rm -f "$ESTADO/s3.json"
