# ==========================================================================
# A imagem de PRODUCAO do antifraude (etapa 1; as bibliotecas com hash, etapa 10).
#
#   make imagem    monta a partir do que o `make exportar` deixou em servico/modelo
#
# Dentro dela: o Python, as bibliotecas EXATAS do treino, o codigo do
# pipeline (liga) e o modelo. Nada de Jupyter, MLflow ou banco.
# ==========================================================================

# 1. A base: a liga-python da familia (python 3.11 slim, com fuso e usuario
#    padrao), a mesma base do treino, presa a VERSAO da familia (nao "a mais
#    nova": a imagem montada hoje e a de daqui a um ano sao iguais).
ARG FAMILIA=2027.1
FROM ghcr.io/sudoers-ai/liga-python:${FAMILIA}

# A liga-python ja roda como usuario sem privilegios (liga). Para instalar as
# bibliotecas e criar o usuario do servico, voltamos a root por enquanto.
USER root
ENV PIP_ROOT_USER_ACTION=ignore

# 2. As bibliotecas ANTES do codigo: mudam pouco, entao esta camada fica em
#    cache e o proximo build nao baixa tudo de novo.
#    --require-hashes (etapa 10): cada arquivo baixado so entra se o sha256 dele
#    estiver no requirements.lock (make travar). Um pacote trocado no caminho,
#    mesmo com o nome e a versao certos, para o build.
#    --no-deps: so entra o que esta na lista, nada "de brinde".
#    pip check: e a lista esta completa (falta alguma dependencia? o build para).
COPY servico/requirements.lock /tmp/requirements.lock
RUN pip install --require-hashes --no-deps -r /tmp/requirements.lock && pip check

# 3. Um usuario sem privilegios, so para o servico. Se alguem conseguir
#    explorar a API, nao vira root.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin servico

# 4. O codigo: o MESMO contrato e o MESMO pipeline do treino, e a API.
WORKDIR /app
COPY liga/ liga/
COPY servico/__init__.py servico/app.py servico/autoteste.py servico/exemplo.json servico/

# 5. O modelo. E o que mais muda (a cada versao): por isso vem por ultimo.
COPY servico/modelo/ servico/modelo/

# 6. Quem e esta imagem. `docker image inspect` mostra estes rotulos.
ARG MODELO_VERSAO=desconhecida
ARG GIT_COMMIT=desconhecido
LABEL org.opencontainers.image.title="antifraude" \
      org.opencontainers.image.source="https://github.com/sudoers-ai/jornada_dados_mlops" \
      org.opencontainers.image.revision="${GIT_COMMIT}" \
      liga.modelo.nome="antifraude" \
      liga.modelo.versao="${MODELO_VERSAO}"

# 7. Como ela roda: sem root, na porta 8000, com um teste de saude que o Docker repete.
USER servico
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["uvicorn", "servico.app:app", "--host", "0.0.0.0", "--port", "8000"]
