# -*- coding: utf-8 -*-
"""j2: a producao pontua o lote do parceiro como na hora de Brasilia, e os testes do aluno pegam o defeito."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from cenarios.comum import ESTADO, champion, erro, ler, ok, pontuar, versao_no_ar

lote = ler("j2.lote.json")["pedidos"]
ref = ler("j2.referencia.json")
esperado = np.array(ref["probabilidades"])

r = pontuar(lote)
if r.status_code != 200:
    erro("a produção ainda responde %d ao lote de chamados/j2.json%s"
         % (r.status_code, " (erro interno: veja make logs)" if r.status_code == 500 else ": " + r.text[:120]))
else:
    p = np.array([x["probabilidade"] for x in r.json()["resultados"]])
    dif = np.flatnonzero(np.abs(p - esperado) > 1e-6) if len(p) == len(esperado) else np.arange(len(esperado))
    if len(dif) == 0:
        ok("a produção pontua os %d pedidos do parceiro, cada um com a nota da hora de Brasília" % len(p))
    else:
        i = dif[0]
        erro("%d de %d pedidos do parceiro com nota diferente da hora de Brasília (o primeiro chegou como %s, que em Brasília é %s)"
             % (len(dif), len(esperado), lote[i]["dt_venda"], ref["pedidos"][i]["dt_venda"][:19]))

r = pontuar(ref["pedidos"])
if r.status_code == 200 and np.allclose([x["probabilidade"] for x in r.json()["resultados"]], esperado, rtol=0, atol=1e-6):
    ok("os pedidos sem fuso continuam com a nota de antes")
else:
    erro("os pedidos sem fuso mudaram de nota (ou deram erro): a correção não pode mexer neles")

camp, noar = champion(), versao_no_ar()
if noar == camp:
    ok("a produção continua na versão %s, a do @champion" % noar)
else:
    erro("a produção responde a versão %s, e o @champion é a %s" % (noar, camp))

SEM_CACHE = shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache")


def copia(destino, liga, app):
    shutil.copytree(liga, destino / "liga", ignore=SEM_CACHE)
    shutil.copytree("servico", destino / "servico", ignore=SEM_CACHE)
    shutil.copy(app, destino / "servico" / "app.py")
    shutil.copytree("testes", destino / "testes", ignore=SEM_CACHE)
    shutil.copy("pyproject.toml", destino)


def testar(pasta):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "testes"], cwd=pasta,
                       env={**os.environ, "PYTHONPATH": str(pasta)}, capture_output=True, text=True, timeout=900)
    return r.returncode, r.stdout + r.stderr


with tempfile.TemporaryDirectory(prefix="j2_") as tmp:
    agora, antes = Path(tmp) / "agora", Path(tmp) / "antes"
    copia(agora, Path("liga"), Path("servico/app.py"))
    codigo, saida = testar(agora)
    if codigo != 0:
        linhas = saida.strip().splitlines()
        erro("os seus testes falham no código de agora (make testar): %s" % (linhas[-1] if linhas else "?"))
    else:
        copia(antes, ESTADO / "j2.antes" / "liga", ESTADO / "j2.antes" / "app.py")
        codigo, saida = testar(antes)
        if codigo == 0:
            erro("os seus testes passam também com o código de antes: falta um teste que mande pedidos com a data em fusos diferentes (testes/test_api.py)")
        else:
            m = re.search(r"FAILED (testes/\S+)", saida)
            ok("os seus testes pegam o defeito: no código de antes, %s falha" % (m.group(1) if m else "um deles"))
