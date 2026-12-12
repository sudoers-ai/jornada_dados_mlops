# -*- coding: utf-8 -*-
"""
Copia do Model Registry para servico/modelo/ a versao que um alias aponta.

    make exportar                    (a versao do @champion)
    make exportar alias=challenger   (a do @challenger)

E a ponte entre o MLflow, onde o modelo e ESCOLHIDO, e a imagem, onde ele
RODA. Depois deste passo a imagem nao precisa mais do MLflow: tudo o que ela
precisa saber sobre o modelo fica em servico/modelo/modelo.json.

Roda no container `jupyter` (o `make exportar` cuida disso).
"""
import hashlib
import json
import os
import shutil
import sys
import time

import mlflow
import yaml
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from liga.banco import C, F, N, R, V
from liga.experimento import MODELO, TIPOS_CONFIAVEIS, preparar

# EXPORTAR_PARA troca o destino (scripts/imagem_da_versao.sh monta a imagem de outra versao sem mexer aqui)
PASTA = os.getenv("EXPORTAR_PARA") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelo")


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for bloco in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def requisitos(pasta):
    """As bibliotecas que o MLflow anotou ao guardar o modelo (requirements.txt do modelo)."""
    caminho = os.path.join(pasta, "requirements.txt")
    if not os.path.exists(caminho):
        return {}
    pinos = {}
    with open(caminho, encoding="utf-8") as fh:
        for linha in fh:
            if "==" in linha:
                nome, versao = linha.strip().split("==", 1)
                pinos[nome.lower()] = versao
    return pinos


def exportar(alias="champion"):
    preparar()
    cliente = MlflowClient()
    try:
        mv = cliente.get_model_version_by_alias(MODELO, alias)
    except MlflowException:
        print("%s❌ nenhuma versão de '%s' tem o alias @%s.%s Rode: make ponto-de-partida" % (R, MODELO, alias, F))
        return False
    if "threshold" not in mv.tags:
        print("%s❌ a versão %s não tem a tag 'threshold':%s sem ela, a imagem não sabe decidir." % (R, mv.version, F))
        return False

    # uma pasta limpa: nada de uma versao antiga misturado com a nova
    shutil.rmtree(PASTA, ignore_errors=True)
    mlflow.artifacts.download_artifacts(artifact_uri="models:/%s/%s" % (MODELO, mv.version), dst_path=PASTA)

    with open(os.path.join(PASTA, "MLmodel"), encoding="utf-8") as fh:
        sabor = yaml.safe_load(fh)["flavors"]["sklearn"]
    arquivo = sabor["pickled_model"]
    meta = {
        "modelo": MODELO,
        "versao": str(mv.version),
        "alias": alias,
        "descricao": mv.tags.get("descricao", ""),
        "threshold": float(mv.tags["threshold"]),
        "run_id": mv.run_id,
        "arquivo": arquivo,
        "formato": sabor.get("serialization_format", "skops"),
        "sha256": sha256(os.path.join(PASTA, arquivo)),
        "tipos_confiaveis": TIPOS_CONFIAVEIS,
        "bibliotecas_do_treino": requisitos(PASTA),
        "exportado_em": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(os.path.join(PASTA, "modelo.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    tamanho = sum(os.path.getsize(os.path.join(PASTA, f)) for f in os.listdir(PASTA)) / 1e6
    destino = os.path.relpath(PASTA, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    print("%s✅ versão %s (@%s, %s) exportada para %s/%s %s(%.1f MB)%s"
          % (V, mv.version, alias, meta["descricao"], destino, F, C, tamanho, F))
    print("   threshold %s · arquivo %s · sha256 %s…" % (("%.3f" % meta["threshold"]).replace(".", ","),
                                                        arquivo, meta["sha256"][:12]))
    print("   %sPróximo passo: make imagem%s" % (N, F))
    return True


if __name__ == "__main__":
    raise SystemExit(0 if exportar(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else "champion") else 1)
