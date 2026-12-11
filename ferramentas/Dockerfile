# Caixa de ferramentas da disciplina: JupyterLab, pandas, scikit-learn, MLflow
# e FastAPI. UMA imagem so, usada por jupyter, mlflow e api. (A imagem de
# PRODUCAO e outra: servico/Dockerfile, que voce escreve na etapa 1.)
# O aluno nao instala nada na maquina.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=America/Sao_Paulo \
    HOME=/tmp \
    MPLCONFIGDIR=/tmp/matplotlib \
    GIT_PYTHON_REFRESH=quiet

RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-client curl \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

WORKDIR /app
EXPOSE 8888
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", \
     "--IdentityProvider.token=", "--ServerApp.password=", \
     "--ServerApp.root_dir=/app", "--LabApp.default_url=/lab/tree/trilha"]
