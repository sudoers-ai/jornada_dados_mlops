# liga-ia:2027.1 - torch (CPU) + sentence-transformers sobre a liga-jupyter,
# com o modelo de embeddings all-MiniLM-L6-v2 EMBUTIDO no build (revisao fixa),
# para o container nao buscar a rede em producao.
ARG FAMILIA=2027.1
FROM ghcr.io/sudoers-ai/liga-jupyter:${FAMILIA}

LABEL org.opencontainers.image.source=https://github.com/sudoers-ai/jornada_imagens

USER root

# o modelo fica dentro da imagem, nesta pasta
ENV HF_HOME=/opt/modelos \
    SENTENCE_TRANSFORMERS_HOME=/opt/modelos

COPY requirements.txt /tmp/requirements.txt
# torch em CPU (sem as bibliotecas da NVIDIA): imagem menor e sem GPU.
RUN pip install --no-cache-dir torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r /tmp/requirements.txt \
 && rm -f /tmp/requirements.txt

# baixa o modelo de embeddings UMA vez, na construcao, e fixa a revisao.
ARG MODELO=sentence-transformers/all-MiniLM-L6-v2
ARG MODELO_REV=fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9
RUN python -c "from huggingface_hub import snapshot_download; snapshot_download('${MODELO}', revision='${MODELO_REV}')" \
 && python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('${MODELO}', revision='${MODELO_REV}')" \
 && chmod -R a+rX /opt/modelos

USER liga
# em producao o container usa so o modelo embutido, sem rede
ENV HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1
