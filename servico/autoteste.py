# -*- coding: utf-8 -*-
"""
O autoteste da imagem: carrega o modelo e pontua os pedidos de exemplo sem
rede, sem banco e sem MLflow.

    make testar-imagem
    docker run --rm --network none jornada_dados_mlops/antifraude:v1 python -m servico.autoteste

Se ele passa com `--network none`, a imagem tem TUDO de que precisa para
prever. E a prova de que a producao nao depende do MLflow estar no ar.
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

from liga.contrato import Entrada, quadro
from servico.app import META, pontuar

# o que fica na caixa de ferramentas e NAO deveria estar na imagem de producao
FERRAMENTAS = ("mlflow", "jupyterlab", "psycopg2", "sqlalchemy", "matplotlib")


def rodar():
    exemplo = json.loads((Path(__file__).resolve().parent / "exemplo.json").read_text(encoding="utf-8"))
    entrada = Entrada(**exemplo)
    notas = pontuar(quadro(entrada))
    return {
        "versao": META["versao"],
        "threshold": META["threshold"],
        "probabilidades": [float(x) for x in notas],
        "revisar": [bool(x >= META["threshold"]) for x in notas],
        "usuario": os.getuid(),
        "ferramentas_presentes": [m for m in FERRAMENTAS if importlib.util.find_spec(m) is not None],
    }


def main():
    r = rodar()
    if "--json" in sys.argv:
        print(json.dumps(r))
        return
    print("✅ versão %s carregada de dentro da imagem (usuário %s)" % (r["versao"], r["usuario"]))
    for i, (p, d) in enumerate(zip(r["probabilidades"], r["revisar"]), 1):
        print("   pedido %d: probabilidade %.3f → %s" % (i, p, "REVISAR" if d else "aprovar"))
    if r["ferramentas_presentes"]:
        print("⚠️  a imagem carrega ferramentas que não precisa: %s" % ", ".join(r["ferramentas_presentes"]))


if __name__ == "__main__":
    main()
