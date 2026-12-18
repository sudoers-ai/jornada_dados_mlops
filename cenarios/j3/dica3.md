**Como resolver.** Use a base com o Python do treino e a lista inteira, fixada, como
na imagem de produção (`servico/Dockerfile`):

    cp servico/requirements.txt chamados/j3/requirements.txt

e, no `chamados/j3/Dockerfile`:

    ARG FAMILIA=2027.1
    FROM ghcr.io/sudoers-ai/liga-python:${FAMILIA}
    USER root
    COPY chamados/j3/requirements.txt /tmp/requirements.txt
    RUN pip install --no-deps -r /tmp/requirements.txt && pip check

A base `liga-python` é a mesma do treino: o Python fica preso à versão da família, e não
"o 3 mais novo". Como ela roda como usuário sem privilégios, voltamos a `root` para
instalar. O `--no-deps` instala só o que está na lista, e o `pip check` para o build se
faltar alguma dependência. Monte, rode e confira: `make conferir c=j3`.
