# ==========================================================================
# A imagem do LOTE NOTURNO: toda noite, pontua de uma vez os pedidos do dia.
# Uma copia simplificada da imagem de producao (servico/Dockerfile).
#
#   docker build -f chamados/j3/Dockerfile -t jornada_dados_mlops/lote:j3 .
#   docker run --rm --network none jornada_dados_mlops/lote:j3
#
# O que entra no build: chamados/j3/Dockerfile.dockerignore (vale so para
# este Dockerfile, no lugar do .dockerignore da raiz).
# ==========================================================================
FROM python:3-slim

COPY chamados/j3/requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt

WORKDIR /app
COPY liga/ liga/
COPY servico/__init__.py servico/app.py servico/exemplo.json servico/
COPY servico/modelo/ servico/modelo/
COPY chamados/j3/lote.py lote.py

CMD ["python", "lote.py"]
