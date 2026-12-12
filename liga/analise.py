# -*- coding: utf-8 -*-
"""
make analise - o que o experimento mostrou, agora com os rotulos (as fraudes
confirmadas que chegaram depois).

  a sombra   as duas versoes nos MESMOS pedidos: uma comparacao pareada, em
             100% do trafego, sem risco (o cliente so viu o campeao)
  o canary   cada versao nos SEUS clientes: o A/B. A diferenca e o intervalo
             de 95% vem do SEU treino/ab.py

A medida das duas: fraudes pegas a cada 100 pedidos (o modelo mandou revisar
e era fraude), cada versao com o proprio threshold.
"""
import json
import os
import time

import numpy as np
import pandas as pd

from liga.banco import A, C, F, N, R, RAIZ, V

FATOS = os.path.join(RAIZ, ".fatos")



def _sha_ab():
    """O treino/ab.py desta analise: desfazer uma mudanca (o mesmo conteudo) nao pede outra analise."""
    import hashlib
    caminho = os.path.join(RAIZ, "treino", "ab.py")
    return hashlib.sha256(open(caminho, "rb").read()).hexdigest() if os.path.exists(caminho) else None

def _ler(nome):
    caminho = os.path.join(FATOS, nome)
    if not os.path.exists(caminho):
        return None
    with open(caminho, encoding="utf-8") as fh:
        return json.load(fh)


def _rotulos():
    from liga.dados import dados_de_teste
    X, y = dados_de_teste()
    return pd.Series(y, index=X["id_pedido"].to_numpy())


def _f(x, casas=1):
    return ("%.*f" % (casas, x)).replace(".", ",")


def _veredito(baixo, alto):
    if baixo > 0:
        return "o desafiante pega mais fraude"
    if alto < 0:
        return "o desafiante pega menos fraude"
    return "inconclusivo: a diferença cabe no acaso"


def sombra(rotulos):
    t = _ler("trafego_sombra.json")
    caminho = os.path.join(FATOS, "sombra.jsonl")
    if t is None or not os.path.exists(caminho):
        return None
    from sklearn.metrics import average_precision_score
    camp = pd.DataFrame([r for r in t["registros"] if r["status"] == 200]).set_index("id_pedido")
    linhas = [json.loads(x) for x in open(caminho, encoding="utf-8") if x.strip()]
    desaf = pd.DataFrame(linhas).drop_duplicates("id_pedido", keep="last").set_index("id_pedido")
    df = camp.join(desaf[["probabilidade", "revisar"]], rsuffix="_d", how="inner")
    df["fraude"] = rotulos.reindex(df.index).to_numpy()
    df = df.dropna(subset=["fraude"])
    y = df["fraude"].astype(int).to_numpy()
    pc, pd_ = df["pegas_c"], df["pegas_d"] = (df["revisar"].astype(bool) & (y == 1)), (df["revisar_d"].astype(bool) & (y == 1))
    rng = np.random.default_rng(0)
    a, b = pc.to_numpy(), pd_.to_numpy()
    difs = []
    for _ in range(2000):
        i = rng.integers(0, len(df), len(df))
        difs.append(100 * (b[i].mean() - a[i].mean()))
    baixo, alto = np.percentile(difs, [2.5, 97.5])
    r = {"pedidos": len(df), "fraudes": int(y.sum()), "versao_campeao": str(df["versao"].iloc[0]),
         "versao_desafiante": str(t["desafiante"]),
         "ap": [float(average_precision_score(y, df["probabilidade"])), float(average_precision_score(y, df["probabilidade_d"]))],
         "fila": [float(df["revisar"].mean()), float(df["revisar_d"].mean())],
         "pegas_100": [100 * float(a.mean()), 100 * float(b.mean())],
         "diferenca": 100 * float(b.mean() - a.mean()), "ic": [float(baixo), float(alto)]}
    r["veredito"] = _veredito(baixo, alto)
    return r


def canary(rotulos):
    t = _ler("trafego_canary.json")
    if t is None:
        return None
    from treino.ab import diferenca_com_ic
    df = pd.DataFrame([r for r in t["registros"] if r["status"] == 200])
    df["grupo"] = np.where(df["versao"].astype(str) == str(t["desafiante"]), "desafiante", "campeao")
    df["fraude"] = rotulos.reindex(df["id_pedido"]).to_numpy()
    df = df.dropna(subset=["fraude"])
    grupos_por_cliente = df.groupby("cliente")["grupo"].nunique()
    obs, baixo, alto = diferenca_com_ic(df[["grupo", "cliente", "revisar", "fraude"]].copy())
    medida = {}
    for g, parte in df.groupby("grupo"):
        medida[g] = {"pedidos": len(parte), "clientes": int(parte["cliente"].nunique()),
                     "fraudes": int(parte["fraude"].sum()), "fila": float(parte["revisar"].mean()),
                     "pegas_100": 100 * float((parte["revisar"].astype(bool) & (parte["fraude"] == 1)).mean())}
    log = os.path.join(FATOS, "proxy_canary.jsonl")
    destinos = []
    if os.path.exists(log):
        for x in open(log, encoding="utf-8"):
            try:
                d = json.loads(x)
            except ValueError:
                continue
            if d.get("uri") == "/predict" and d.get("cliente"):
                destinos.append(d.get("destino"))
    r = {"versao_desafiante": str(t["desafiante"]), "grupos": medida,
         "clientes_nos_dois_grupos": int((grupos_por_cliente > 1).sum()),
         "fracao_clientes_desafiante": float(df.groupby("cliente")["grupo"].first().eq("desafiante").mean()),
         "proxy": {"pedidos": len(destinos), "desafiante": sum(d == "desafiante" for d in destinos)},
         "diferenca": float(obs), "ic": [float(baixo), float(alto)]}
    r["veredito"] = _veredito(baixo, alto)
    return r


def analisar():
    rotulos = _rotulos()
    resultado = {"quando": time.time(), "sombra": sombra(rotulos), "canary": canary(rotulos), "ab_sha256": _sha_ab()}
    with open(os.path.join(FATOS, "analise.json"), "w", encoding="utf-8") as fh:
        json.dump(resultado, fh)
    s, c = resultado["sombra"], resultado["canary"]
    print()
    if s is None and c is None:
        print("%s❌ ainda não há tráfego para analisar:%s make experimento modo=sombra e make trafego" % (R, F))
        return False
    if s:
        print("%sA sombra%s %s(os dois modelos nos mesmos %d pedidos, %d fraudes)%s"
              % (N, F, C, s["pedidos"], s["fraudes"], F))
        print("  %-28s %12s %12s" % ("", "campeão v%s" % s["versao_campeao"], "desafiante v%s" % s["versao_desafiante"]))
        print("  %-28s %12s %12s" % ("AP", _f(s["ap"][0], 3), _f(s["ap"][1], 3)))
        print("  %-28s %11s%% %11s%%" % ("fila de revisão", _f(100 * s["fila"][0]), _f(100 * s["fila"][1])))
        print("  %-28s %12s %12s" % ("fraudes pegas a cada 100", _f(s["pegas_100"][0], 2), _f(s["pegas_100"][1], 2)))
        print("  diferença: %s por 100 pedidos (IC 95%%: %s a %s)  →  %s%s%s"
              % (_f(s["diferenca"], 2), _f(s["ic"][0], 2), _f(s["ic"][1], 2), N, s["veredito"], F))
        print()
    if c:
        g = c["grupos"]
        print("%sO canary%s %s(cada versão nos seus clientes)%s" % (N, F, C, F))
        for nome in ("campeao", "desafiante"):
            if nome in g:
                x = g[nome]
                print("  %-11s %5d pedidos de %4d clientes, %3d fraudes, fila %5s%%, %s pegas a cada 100"
                      % (nome, x["pedidos"], x["clientes"], x["fraudes"], _f(100 * x["fila"]), _f(x["pegas_100"], 2)))
        print("  o proxy mandou %d de %d pedidos para o desafiante; clientes nos dois grupos: %d"
              % (c["proxy"]["desafiante"], c["proxy"]["pedidos"], c["clientes_nos_dois_grupos"]))
        cor = V if c["ic"][0] > 0 else (R if c["ic"][1] < 0 else A)
        print("  diferença (o seu treino/ab.py): %s por 100 pedidos (IC 95%%: %s a %s)  →  %s%s%s"
              % (_f(c["diferenca"], 2), _f(c["ic"][0], 2), _f(c["ic"][1], 2), cor, c["veredito"], F))
        print()
    return True


if __name__ == "__main__":
    raise SystemExit(0 if analisar() else 1)
