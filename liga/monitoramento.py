# -*- coding: utf-8 -*-
"""
PSI (Population Stability Index): o quanto a distribuicao de uma coluna mudou.

    PSI = soma, sobre as faixas, de (novo% - antigo%) * ln(novo% / antigo%)

A regra de bolso do mercado: ate 0,10 estavel; de 0,10 a 0,25 atencao; acima
disso, mudou. Com poucos pedidos o PSI sobe sozinho, por puro acaso:
aproximadamente (faixas - 1) * (1/n_antigo + 1/n_novo).
"""
import numpy as np
import pandas as pd


def psi(antigo, novo, faixas=5):
    antigo, novo = pd.Series(antigo), pd.Series(novo)
    if antigo.dtype.kind in "fiub" and antigo.nunique() > faixas:
        cortes = np.unique(antigo.quantile(np.linspace(0, 1, faixas + 1)).to_numpy())[1:-1]
        categ = lambda s: pd.Series(np.where(s.isna(), -1, np.searchsorted(cortes, s.fillna(0), side="left")))  # noqa: E731
    else:
        categ = lambda s: s.astype(object).where(s.notna(), "nulo").astype(str)     # noqa: E731
    a, n = categ(antigo).value_counts(), categ(novo).value_counts()
    chaves = a.index.union(n.index)
    # meia observacao em cada faixa: evita dividir por zero
    pa = (a.reindex(chaves, fill_value=0) + 0.5) / (len(antigo) + 0.5 * len(chaves))
    pn = (n.reindex(chaves, fill_value=0) + 0.5) / (len(novo) + 0.5 * len(chaves))
    return float(((pn - pa) * np.log(pn / pa)).sum())


def relatorio_psi(antigo, novo, colunas):
    t = pd.DataFrame({"psi": {c: psi(antigo[c], novo[c]) for c in colunas}})
    t["leitura"] = pd.cut(t.psi, [-1, .10, .25, 99], labels=["estável", "atenção", "mudou"])
    return t.sort_values("psi", ascending=False).round(3)
