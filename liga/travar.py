# -*- coding: utf-8 -*-
"""
make travar - o servico/requirements.lock: cada pacote do servico/requirements.txt
com os sha256 de todos os arquivos que o PyPI publicou para aquela versao.

O requirements.txt diz QUAL versao. O lock diz tambem QUAL ARQUIVO: com
`pip install --require-hashes`, o pip so instala o que baixou se o sha256
do arquivo estiver na lista. Um pacote trocado no caminho (um espelho
falso, um proxy comprometido, um nome parecido) nao entra.

Sao todos os arquivos da versao (um por sistema e processador): o mesmo lock
serve no Linux, no Mac e no Windows.
"""
import hashlib
import json
import os
import re
import sys
import urllib.request

from liga.banco import C, F, R, RAIZ, V

REQ = os.path.join(RAIZ, "servico", "requirements.txt")
LOCK = os.path.join(RAIZ, "servico", "requirements.lock")


def fixados(caminho=REQ):
    """[(nome, versao)] das linhas nome==versao do requirements.txt."""
    pares = []
    with open(caminho, encoding="utf-8") as fh:
        for linha in fh:
            linha = linha.split("#")[0].strip()
            if not linha:
                continue
            m = re.match(r"^([A-Za-z0-9_.\-]+)==([A-Za-z0-9_.+\-]+)$", linha)
            if not m:
                raise SystemExit("%s❌ servico/requirements.txt: '%s' não está fixado com ==%s" % (R, linha, F))
            pares.append((m.group(1), m.group(2)))
    return pares


def sha_do_requirements():
    with open(REQ, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()


def hashes(nome, versao):
    url = "https://pypi.org/pypi/%s/%s/json" % (nome, versao)
    with urllib.request.urlopen(url, timeout=30) as r:
        dados = json.load(r)
    return sorted({u["digests"]["sha256"] for u in dados["urls"]})


def ler_lock(caminho=LOCK):
    """{nome normalizado: (versao, [hashes])} e o sha256 do requirements.txt anotado no cabecalho."""
    pacotes, origem, atual = {}, None, None
    with open(caminho, encoding="utf-8") as fh:
        for linha in fh:
            m = re.match(r"^# requirements.txt sha256: ([0-9a-f]{64})", linha)
            if m:
                origem = m.group(1)
            m = re.match(r"^([A-Za-z0-9_.\-]+)==(\S+)", linha)
            if m:
                atual = normalizar(m.group(1))
                pacotes[atual] = (m.group(2), [])
            for h in re.findall(r"--hash=sha256:([0-9a-f]{64})", linha):
                if atual:
                    pacotes[atual][1].append(h)
    return pacotes, origem


def normalizar(nome):
    return re.sub(r"[-_.]+", "-", nome).lower()


def travar():
    pares = fixados()
    linhas = [
        "# servico/requirements.lock - gerado por `make travar` a partir do servico/requirements.txt.",
        "# NAO EDITE: mude o requirements.txt e rode make travar de novo.",
        "# requirements.txt sha256: %s" % sha_do_requirements(),
        "#",
        "# Para cada pacote, os sha256 de todos os arquivos que o PyPI publicou para a versao.",
        "# O pip baixa o arquivo certo para a sua maquina e so o instala se o sha256 dele",
        "# estiver na lista (pip install --require-hashes).",
    ]
    total = 0
    for nome, versao in pares:
        try:
            hs = hashes(nome, versao)
        except Exception as e:                           # noqa: BLE001
            raise SystemExit("%s❌ o PyPI não respondeu para %s==%s: %s%s" % (R, nome, versao, e, F))
        total += len(hs)
        linhas.append("%s==%s \\" % (nome, versao))
        linhas += ["    --hash=sha256:%s%s" % (h, " \\" if i < len(hs) - 1 else "") for i, h in enumerate(hs)]
    with open(LOCK, "w", encoding="utf-8") as fh:
        fh.write("\n".join(linhas) + "\n")
    print("%s✅ servico/requirements.lock:%s %d pacotes, %d sha256 %s(todos os arquivos de cada versão no PyPI)%s"
          % (V, F, len(pares), total, C, F))
    print("   Próximo passo: o Dockerfile instalar do lock, com --require-hashes (seção 10.3)")


if __name__ == "__main__":
    sys.exit(travar())
