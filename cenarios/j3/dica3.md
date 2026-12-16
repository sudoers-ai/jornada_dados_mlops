**Como resolver.** Use a base com o Python do treino e a lista inteira, fixada, como
na imagem de produção:

    cp servico/requirements.txt chamados/j3/requirements.txt

e, no `chamados/j3/Dockerfile`:

    FROM python:3.11-slim
    COPY chamados/j3/requirements.txt /tmp/requirements.txt
    RUN pip install --no-deps -r /tmp/requirements.txt && pip check

O `--no-deps` instala só o que está na lista, e o `pip check` para o build se faltar
alguma dependência. Monte, rode e confira: `make conferir c=j3`.
