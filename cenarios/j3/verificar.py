# -*- coding: utf-8 -*-
"""j3: a imagem do lote tem o Python e as versoes do treino, e da as notas da producao."""
import json
import re
import sys
from importlib import metadata

import numpy as np

from cenarios.comum import ESTADO, erro, ok


def nome(n):
    return re.sub(r"[-_.]+", "-", n).lower()


py_imagem, py_treino = sys.argv[1], "%d.%d" % sys.version_info[:2]
if py_imagem == py_treino:
    ok("a imagem usa o Python %s, o mesmo do treino" % py_imagem)
else:
    erro("a imagem usa o Python %s, e o treino usa o %s: a base (FROM) tem que ter o Python do treino" % (py_imagem, py_treino))

treino = {nome(d.metadata["Name"]): d.version for d in metadata.distributions()}
imagem = {}
for linha in (ESTADO / "j3.freeze").read_text(encoding="utf-8").splitlines():
    if "==" in linha:
        n, v = linha.split("==", 1)
        imagem[nome(n)] = v.strip()
diferentes = ["%s %s (no treino: %s)" % (n, v, treino.get(n, "não tem")) for n, v in sorted(imagem.items()) if treino.get(n) != v]
if not imagem:
    erro("não consegui ler as bibliotecas da imagem (pip freeze)")
elif diferentes:
    erro("%d biblioteca(s) da imagem em versão diferente da do treino: %s" % (len(diferentes), ", ".join(diferentes[:4])))
else:
    ok("as %d bibliotecas da imagem estão nas versões do treino" % len(imagem))

check = (ESTADO / "j3.check").read_text(encoding="utf-8")
if "codigo=0" in check:
    ok("pip check: nenhuma dependência faltando ou em conflito")
else:
    erro("pip check acusa: %s" % check.strip().splitlines()[0][:160])

saida = (ESTADO / "j3.saida").read_text(encoding="utf-8").strip().splitlines()
try:
    lote = json.loads(saida[-1])
except (IndexError, ValueError):
    erro("o lote não rodou na imagem: %s" % (saida[-1][:160] if saida else "sem saída"))
else:
    from liga.contrato import Entrada, quadro
    from servico.app import META, pontuar
    exemplo = json.loads(open("servico/exemplo.json", encoding="utf-8").read())
    esperado = pontuar(quadro(Entrada(**exemplo)))
    if lote.get("versao") == META["versao"] and np.allclose(lote.get("probabilidades", []), esperado, rtol=0, atol=1e-9):
        ok("o lote dá as mesmas notas da produção (%d pedidos, versão %s)" % (len(esperado), META["versao"]))
    else:
        erro("o lote dá notas diferentes das da produção (versão %s na imagem, %s exportada)" % (lote.get("versao"), META["versao"]))
