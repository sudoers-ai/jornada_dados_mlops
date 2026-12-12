# -*- coding: utf-8 -*-
"""
Os mutantes: pequenos defeitos plantados de proposito, um de cada vez, numa
COPIA do codigo. Para cada um, os seus testes rodam de novo.

  morto        algum teste falhou: os testes pegaram o defeito
  sobreviveu   todos passaram: aquele defeito iria para producao sem ninguem ver

    make mutantes

Teste que nunca falha nao testa nada. E assim que se mede se uma suite de
testes vale alguma coisa (mutation testing). O seu codigo nao e alterado.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from liga.banco import C, F, N, R, RAIZ, V

MUTANTES = [
    {"nome": "a hora num dia de 12 horas", "arquivo": "liga/features.py",
     "de": "hora / 24)", "para": "hora / 12)", "pega": "test_features.py"},
    {"nome": "a madrugada indo até as 5h59", "arquivo": "liga/features.py",
     "de": "(hora < 5)", "para": "(hora <= 5)", "pega": "test_features.py"},
    {"nome": "os booleanos sem virar número", "arquivo": "liga/contrato.py",
     "de": "for c in NUMERICAS + BOOLEANAS:", "para": "for c in NUMERICAS:", "pega": "test_contrato.py"},
    {"nome": "o valor negativo aceito", "arquivo": "liga/contrato.py",
     "de": "valor_total: float = Field(..., ge=0)", "para": "valor_total: float = Field(...)",
     "pega": "test_api.py"},
    {"nome": "a decisão ignorando o threshold", "arquivo": "servico/app.py",
     "de": "revisar=bool(pr >= t)", "para": "revisar=bool(pr >= 0.5)", "pega": "test_api.py"},
    {"nome": "um modelo que dá a mesma nota para todos", "arquivo": "servico/modelo/model.skops",
     "de": None, "para": None, "pega": "test_modelo.py"},
]


def _copiar(destino):
    """Uma copia do que os testes usam: o codigo, o modelo exportado e os testes."""
    for pasta in ("liga", "servico", "testes"):
        shutil.copytree(os.path.join(RAIZ, pasta), os.path.join(destino, pasta),
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy(os.path.join(RAIZ, "pyproject.toml"), destino)


def _modelo_constante(destino):
    """Troca o modelo da copia por um que da a todo pedido a taxa media de fraude."""
    import hashlib
    import numpy as np
    import pandas as pd
    from skops.io import dump
    from sklearn.dummy import DummyClassifier
    pasta = os.path.join(destino, "servico", "modelo")
    with open(os.path.join(pasta, "modelo.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    burro = DummyClassifier(strategy="prior").fit(pd.DataFrame({"x": np.zeros(100)}), [1] * 7 + [0] * 93)
    arquivo = os.path.join(pasta, meta["arquivo"])
    dump(burro, arquivo)
    with open(arquivo, "rb") as fh:
        meta["sha256"] = hashlib.sha256(fh.read()).hexdigest()
    with open(os.path.join(pasta, "modelo.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh)


def _plantar(destino, m):
    if m["de"] is None:
        _modelo_constante(destino)
        return
    caminho = os.path.join(destino, m["arquivo"])
    with open(caminho, encoding="utf-8") as fh:
        texto = fh.read()
    if m["de"] not in texto:
        raise RuntimeError("não achei o trecho %r em %s: o arquivo foi alterado?" % (m["de"], m["arquivo"]))
    with open(caminho, "w", encoding="utf-8") as fh:
        fh.write(texto.replace(m["de"], m["para"]))


def rodar_testes(pasta, parar_no_primeiro=True):
    """Roda a suite em `pasta`. Devolve (codigo do pytest, saida)."""
    args = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "testes"]
    if parar_no_primeiro:
        args.append("-x")
    r = subprocess.run(args, cwd=pasta, env={**os.environ, "PYTHONPATH": pasta},
                       capture_output=True, text=True, timeout=900)
    return r.returncode, r.stdout + r.stderr


def _quem_pegou(saida):
    m = re.search(r"FAILED (testes/[\w./]+::\w+)", saida)
    return m.group(1).replace("testes/", "") if m else "um dos testes"


def _resumo(saida):
    m = re.search(r"(\d+) passed", saida)
    return int(m.group(1)) if m else 0


def avaliar():
    """
    Roda a suite no codigo de verdade e contra cada mutante.
    Devolve {"base": (codigo, n_testes, saida), "mutantes": [{nome, pega, estado, quem}]}.
    """
    resultado = {"mutantes": []}
    with tempfile.TemporaryDirectory(prefix="mutante_") as tmp:
        base = os.path.join(tmp, "base")
        _copiar(base)
        codigo, saida = rodar_testes(base, parar_no_primeiro=False)
        resultado["base"] = (codigo, _resumo(saida), saida)
        if codigo != 0:
            return resultado
        for i, m in enumerate(MUTANTES, 1):
            pasta = os.path.join(tmp, "m%d" % i)
            _copiar(pasta)
            _plantar(pasta, m)
            codigo, saida = rodar_testes(pasta)
            if codigo == 1:
                estado, quem = "morto", _quem_pegou(saida)
            elif codigo == 0:
                estado, quem = "sobreviveu", None
            else:
                estado, quem = "erro", saida.strip().splitlines()[-1][:160] if saida.strip() else "?"
            resultado["mutantes"].append({**m, "estado": estado, "quem": quem})
    return resultado


def mostrar(resultado):
    codigo, n, saida = resultado["base"]
    print()
    if codigo != 0:
        print("%s❌ Os testes já falham no código de verdade%s (sem nenhum defeito plantado):" % (R, F))
        print("\n".join("   " + linha for linha in saida.strip().splitlines()[-15:]))
        print("   %sCorrija os testes antes: make testar%s" % (C, F))
        return False
    print("%sOs seus testes contra %d defeitos plantados%s %s(%d testes, cada defeito numa cópia do código)%s"
          % (N, len(MUTANTES), F, C, n, F))
    print()
    for m in resultado["mutantes"]:
        if m["estado"] == "morto":
            print("  %s✅ morto%s       %-42s %spego por %s%s" % (V, F, m["nome"], C, m["quem"], F))
        elif m["estado"] == "sobreviveu":
            print("  %s❌ sobreviveu%s  %-42s %sninguém percebeu: falta um teste em %s%s"
                  % (R, F, m["nome"], C, m["pega"], F))
        else:
            print("  %s❌ erro%s        %-42s %s%s%s" % (R, F, m["nome"], C, m["quem"], F))
    vivos = sum(m["estado"] != "morto" for m in resultado["mutantes"])
    print()
    if vivos:
        print("%s%d de %d defeitos passariam pelos seus testes.%s" % (R, vivos, len(MUTANTES), F))
    else:
        print("%s✅ Os seus testes pegaram os %d defeitos.%s" % (V, len(MUTANTES), F))
    print()
    return not vivos


if __name__ == "__main__":
    raise SystemExit(0 if mostrar(avaliar()) else 1)
