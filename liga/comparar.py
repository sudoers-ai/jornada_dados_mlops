# -*- coding: utf-8 -*-
"""
make comparar a=1 b=4 - duas versoes do registry, lado a lado, no conjunto de
teste: as medidas, o threshold e quantas decisoes mudam de uma para a outra.
"""
import sys

import mlflow
import numpy as np
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from liga.banco import C, F, N, R
from liga.dados import dados_de_teste
from liga.experimento import MODELO, preparar
from liga.validacao import medir


def _f(x, casas=3):
    return ("%.*f" % (casas, x)).replace(".", ",")


def comparar(a, b):
    preparar()
    cliente = MlflowClient()
    Xt, yt = dados_de_teste()
    linhas = []
    for v in (a, b):
        try:
            mv = cliente.get_model_version(MODELO, str(v))
        except MlflowException:
            raise SystemExit("%s❌ a versão %s de '%s' não existe%s" % (R, v, MODELO, F))
        p = mlflow.sklearn.load_model("models:/%s/%s" % (MODELO, v)).predict_proba(Xt)[:, 1]
        t = float(mv.tags.get("threshold", "nan"))
        linhas.append({"v": v, "desc": mv.tags.get("descricao", ""), "p": p, "t": t, "m": medir(yt, p),
                       "aliases": " ".join("@" + x for x in mv.aliases)})
    print()
    print("%sVersão %s x versão %s%s %s(conjunto de teste, %d pedidos)%s" % (N, a, b, F, C, len(Xt), F))
    print()
    print("  %-8s %-30s %-12s %7s %7s %10s %10s" % ("versão", "descrição", "alias", "AP", "AUC", "threshold", "fila"))
    for x in linhas:
        print("  %-8s %-30s %-12s %7s %7s %10s %9s%%" % (x["v"], x["desc"][:30], x["aliases"], _f(x["m"]["ap"]),
              _f(x["m"]["auc"]), _f(x["t"]), _f(100 * (x["p"] >= x["t"]).mean(), 1)))
    pa, pb = linhas[0]["p"], linhas[1]["p"]
    decisoes = ((pa >= linhas[0]["t"]) != (pb >= linhas[1]["t"])).sum()
    print()
    print("  maior diferença de nota no mesmo pedido: %s" % ("%.0e" % np.max(np.abs(pa - pb))
                                                             if np.max(np.abs(pa - pb)) < 1e-3
                                                             else _f(np.max(np.abs(pa - pb)))))
    print("  pedidos com decisão diferente (revisar ou não): %d de %d" % (decisoes, len(Xt)))
    print()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("uso: make comparar a=1 b=4")
    comparar(sys.argv[1], sys.argv[2])
