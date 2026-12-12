# -*- coding: utf-8 -*-
"""
O ponto de partida desta disciplina: o fim de jornada_dados_ml.

    make ponto-de-partida      (o `make subir` ja chama)

Se o Model Registry ainda nao tem o modelo `antifraude`, este script refaz o
que as etapas 9 e 11 de la deixaram, com os mesmos dados, o mesmo pipeline e
as mesmas sementes. Por isso os numeros sao os mesmos que voce viu la:

    antifraude ── versao 1  random_forest              ◄── @champion    (threshold 0,178)
               ├─ versao 2  logistica_l1               ◄── @challenger  (threshold 0,166)
               └─ versao 3  random_forest (retreino)   ◄── @candidato

Se o modelo ja existe, nao mexe em nada.
"""
import os
import sys

import numpy as np
import pandas as pd
from mlflow import MlflowClient

from liga.auditoria import mover
from mlflow.exceptions import MlflowException

from liga.banco import C, F, N, V
from liga.dados import dados, dados_de_teste
from liga.experimento import MODELO, preparar, registrar_versao
from liga.pipeline import candidatos
from liga.validacao import medir, validar

PAPEIS = {"champion": "random_forest", "challenger": "logistica_l1"}
DESCRICAO = ("O antifraude da Liga Sudoers, como jornada_dados_ml o deixou: o campeão e o desafiante "
             "da etapa 9 e o retreino da etapa 11.")


def existe(cliente):
    try:
        cliente.get_registered_model(MODELO)
        return True
    except MlflowException:
        return False


def resumo(cliente):
    """As versoes e os aliases, como o aluno ve no MLflow."""
    aliases = {}
    for alias in ("champion", "challenger", "candidato"):
        try:
            aliases[cliente.get_model_version_by_alias(MODELO, alias).version] = alias
        except MlflowException:
            pass
    linhas = []
    for mv in sorted(cliente.search_model_versions("name = '%s'" % MODELO), key=lambda m: int(m.version)):
        t = mv.tags.get("threshold")
        linhas.append("    versão %-3s %-28s %-14s %s" % (
            mv.version, mv.tags.get("descricao", ""), ("@" + aliases[mv.version]) if mv.version in aliases else "",
            ("threshold " + ("%.3f" % float(t)).replace(".", ",")) if t else ""))
    return "\n".join(linhas)


def criar():
    preparar()
    cliente = MlflowClient()
    if existe(cliente):
        print("%s✅ O ponto de partida já está no MLflow.%s Nada foi alterado." % (V, F))
        print(resumo(cliente))
        return
    print("Recriando o fim de jornada_dados_ml no MLflow (leva cerca de 1 minuto)...")
    X, y = dados()
    Xt, yt = dados_de_teste()
    for alias, nome in PAPEIS.items():
        pipe = candidatos()[nome]
        cv = validar(pipe, X, y, mostrar=False)
        threshold = float(np.nanquantile(cv.oof, 0.90))
        modelo = pipe.fit(X, y)
        prova = {"teste_" + k: v for k, v in medir(yt, modelo.predict_proba(Xt)[:, 1]).items()}
        v = registrar_versao(nome, 9, modelo, X, threshold, descricao=nome, metricas={**cv.metricas(), **prova})
        mover(cliente, alias, v, "ponto de partida: o fim de jornada_dados_ml (make recomecar)")
        cliente.set_model_version_tag(MODELO, v, "origem", "jornada_dados_ml, etapa 9")
    # etapa 11 de la: o teste vira passado e entra no treino do retreino
    X2, y2 = pd.concat([X, Xt], ignore_index=True), np.r_[y, yt]
    pipe = candidatos()["random_forest"]
    cv2 = validar(pipe, X2, y2, mostrar=False)
    novo = pipe.fit(X2, y2)
    v = registrar_versao("retreino", 11, novo, X2, float(np.nanquantile(cv2.oof, 0.90)),
                         descricao="random_forest (retreino)", metricas=cv2.metricas())
    mover(cliente, "candidato", v, "ponto de partida: o retreino da etapa 11 de jornada_dados_ml")
    cliente.set_model_version_tag(MODELO, v, "origem", "jornada_dados_ml, etapa 11")
    cliente.update_registered_model(MODELO, description=DESCRICAO)
    _recarregar_api()
    print()
    print("%s✅ Ponto de partida pronto:%s o modelo %s%s%s no MLflow" % (V, F, N, MODELO, F))
    print(resumo(cliente))


def _recarregar_api():
    """A API de antes le o registry ao subir; com o modelo novo, ela precisa ler de novo."""
    try:
        import requests
        requests.post(os.getenv("API_URL", "http://api:8000") + "/recarregar", timeout=60)
    except Exception:               # noqa: BLE001  (a API pode estar subindo: ela le sozinha depois)
        print("%s   (a API ainda não leu o modelo: make consertar resolve)%s" % (C, F))


if __name__ == "__main__":
    criar()
    sys.exit(0)
