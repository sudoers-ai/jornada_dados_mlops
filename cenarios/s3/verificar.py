# -*- coding: utf-8 -*-
"""s3: o erro por grupo de cada semana bate, e o alerta dispara na piora de verdade (e so nela)."""
import importlib
import os
import sys

import numpy as np
import pandas as pd
import yaml

from cenarios.comum import erro, ler, ok, recusa
from liga.banco import RAIZ, sql

e = ler("s3.json")
coluna, grupo, outro, limiar = e["coluna"], e["grupo"], e["outro"], e["limiar"]
try:
    tabela = sql("SELECT * FROM ml.semanas_rotuladas")
except Exception:                                        # noqa: BLE001
    recusa("A tabela ml.semanas_rotuladas sumiu: desfaça e abra de novo (make cenario c=0 e make cenario c=s3)")
tabela["revisar"] = tabela["revisar"].astype(bool)
semanas = {s: w.reset_index(drop=True) for s, w in tabela.groupby("semana")}
referencia = semanas[0]

for f in ("grupos.py", "grupos.yaml"):
    if not os.path.exists(os.path.join(RAIZ, "treino", f)):
        erro("falta o arquivo treino/%s (o chamado diz o que ele tem)" % f)
        sys.exit(0)
with open(os.path.join(RAIZ, "treino", "grupos.yaml"), encoding="utf-8") as fh:
    regras = yaml.safe_load(fh) or {}
try:
    modulo = importlib.import_module("treino.grupos")
except Exception as x:                                   # noqa: BLE001
    erro("o treino/grupos.py não importa: %s: %s" % (type(x).__name__, x))
    sys.exit(0)


def verdade(w):
    f = w[w["fraude"] == 1]
    t = pd.DataFrame({"fraudes": f.groupby(coluna).size(), "passaram": f[~f["revisar"]].groupby(coluna).size()})
    return t.fillna(0).astype(int)


def pct(x):
    return ("%.0f%%" % (100 * x)) if x == x else "-"


# 1. o erro por grupo, semana a semana, contra a conta da conferencia
errados = []
for s in range(1, 7):
    certo = verdade(semanas[s])
    try:
        t = modulo.erro_por_grupo(semanas[s].copy(), coluna)
        t = t.set_index(coluna) if coluna in getattr(t, "columns", []) else t
        t.index = t.index.astype(str)
        dif = [g for g in certo.index if g not in t.index
               or int(t.loc[g, "fraudes"]) != certo.loc[g, "fraudes"] or int(t.loc[g, "passaram"]) != certo.loc[g, "passaram"]
               or abs(float(t.loc[g, "erro"]) - certo.loc[g, "passaram"] / certo.loc[g, "fraudes"]) > 1e-6]
    except Exception as x:                               # noqa: BLE001
        erro("o erro_por_grupo quebrou na semana %d: %s: %s" % (s, type(x).__name__, x))
        sys.exit(0)
    if dif:
        g = dif[0]
        errados.append("semana %d, %s: a conta dá %d fraudes e %d passaram direto" % (s, g, certo.loc[g, "fraudes"],
                                                                                  certo.loc[g, "passaram"]))
    print("semana %d: no grupo %s, %d fraudes e %s passaram direto (no normal, %s)"
          % (s, grupo, certo.loc[grupo, "fraudes"], pct(certo.loc[grupo, "passaram"] / certo.loc[grupo, "fraudes"]),
             pct(verdade(referencia).eval("passaram / fraudes").get(grupo, float("nan")))))
if errados:
    erro("o erro_por_grupo erra a conta: %s" % "; ".join(errados[:2]))
else:
    ok("o erro_por_grupo dá, semana a semana, as fraudes e as que passaram direto em cada %s" % coluna)


# 2. o alerta: as semanas de verdade e as inventadas
def inventada(semente, piora=None, pequeno=False):
    rng = np.random.default_rng(semente)
    w = referencia.iloc[rng.choice(len(referencia), 5000, replace=True)].reset_index(drop=True)
    if piora is not None:
        alvo = np.flatnonzero((w[coluna] == piora).to_numpy() & (w["fraude"] == 1).to_numpy())
        notas = w.loc[(w[coluna] == piora) & (w["fraude"] == 0), "probabilidade"].to_numpy()
        w.loc[alvo, "probabilidade"] = rng.choice(notas, len(alvo))
        w.loc[alvo, "revisar"] = w.loc[alvo, "probabilidade"] >= limiar
    if pequeno:                       # o grupo mais raro tem so 3 fraudes na semana, e as 3 passam direto
        alvo = np.flatnonzero((w[coluna] == raro).to_numpy() & (w["fraude"] == 1).to_numpy())
        w = w.drop(index=alvo[3:]).reset_index(drop=True)
        alvo = (w[coluna] == raro).to_numpy() & (w["fraude"] == 1).to_numpy()
        w.loc[alvo, "probabilidade"], w.loc[alvo, "revisar"] = 0.01, False
    return w


fraudes_ref = verdade(referencia)["fraudes"]
raro = fraudes_ref[(fraudes_ref > 0) & ~fraudes_ref.index.isin([grupo, outro])].sort_values().index[0]
n_raro = int(((inventada(13, pequeno=True)[coluna] == raro) & (inventada(13, pequeno=True)["fraude"] == 1)).sum())


casos = [("semana %d (normal)" % s, semanas[s], []) for s in (1, 2, 3)]
casos += [("semana 6", semanas[6], [grupo])]
casos += [("uma semana inventada, normal", inventada(11), []),
          ("uma semana inventada em que piora %s" % outro, inventada(12, piora=outro), [outro]),
          ("uma semana inventada em que as %d fraudes de %s passaram todas" % (n_raro, raro), inventada(13, pequeno=True), [])]
falhas, disparos = [], {}
for nome, w, devem in casos:
    try:
        avisos = [str(a) for a in (modulo.alertas(w.copy(), referencia.copy(), dict(regras)) or [])]
    except Exception as x:                               # noqa: BLE001
        erro("o alertas quebrou com %s: %s: %s" % (nome, type(x).__name__, x))
        sys.exit(0)
    texto = " | ".join(avisos)
    disparos[nome] = texto
    if not devem and avisos:
        falhas.append("%s: disparou à toa (%s)" % (nome, texto[:100]))
    for g in devem:
        if g not in texto:
            falhas.append("%s: não disparou para %s%s" % (nome, g, " (disse: %s)" % texto[:80] if texto else ""))
    if devem and grupo not in devem and grupo in texto:
        falhas.append("%s: acusou %s, que está normal nela" % (nome, grupo))
if falhas:
    erro("o alertas errou %d de %d semanas: %s" % (len(falhas), len(casos), "; ".join(falhas[:2])))
else:
    ok("o alertas dispara na semana 6 (%s) e na inventada (%s), e fica quieto nas normais e no grupo pequeno"
       % (disparos["semana 6"][:60], outro))
