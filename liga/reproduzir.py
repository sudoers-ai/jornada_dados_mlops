# -*- coding: utf-8 -*-
"""
make reproduzir v=N - refaz a versao N a partir do que o run dela guardou,
e compara as notas com as do modelo registrado.

    receita    vem do run (receita.yaml), e nao do seu treino/params.yaml
    dados      os de hoje, das particoes da receita
    codigo     o de hoje

Se as impressoes digitais de hoje sao as do treino e as notas batem, a
versao e reproduzivel. Nada e registrado: o modelo refeito so e comparado.
"""
import sys

import mlflow
import numpy as np
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from liga import receita as rc
from liga.banco import A, C, F, N, R, V
from liga.dados import dados_de_teste
from liga.experimento import MODELO, preparar

TOLERANCIA = 1e-12
COMPARADAS = [("dados_sha256", "os dados"), ("codigo_sha256", "o código"), ("bibliotecas", "as bibliotecas"),
              ("git_commit", "o commit")]


def _curto(chave, valor):
    return valor[:12] + "…" if chave.endswith("sha256") else valor


def receita_da_versao(cliente, versao):
    """(versao do registry, run, receita) ou um erro que o aluno entende."""
    try:
        mv = cliente.get_model_version(MODELO, str(versao))
    except MlflowException:
        raise SystemExit("%s❌ a versão %s de '%s' não existe%s" % (R, versao, MODELO, F))
    run = cliente.get_run(mv.run_id)
    try:
        receita = mlflow.artifacts.load_dict("runs:/%s/receita.yaml" % mv.run_id)
    except Exception:                                    # noqa: BLE001
        receita = None
    return mv, run, receita


def refazer(receita):
    """Treina de novo com a receita (sem validacao cruzada: so o modelo final). Devolve (modelo, X, y)."""
    X, y = rc.dados(receita)
    return rc.montar(receita).fit(X, y), X, y


def reproduzir(versao):
    preparar()
    cliente = MlflowClient()
    mv, run, receita = receita_da_versao(cliente, versao)
    print()
    print("%sRefazendo a versão %s%s %s(%s)%s" % (N, versao, F, C, mv.tags.get("descricao", ""), F))
    if receita is None:
        print("%s❌ a versão %s não guardou a receita.%s O run dela não tem receita.yaml: ninguém sabe ao certo "
              "com que parâmetros, semente e dados ela foi treinada." % (R, versao, F))
        print("   %sSó as versões do make treinar (etapa 3) guardam a receita.%s" % (C, F))
        return False
    print("%s   receita do run: %s, semente %s, %s%s" % (C, receita["modelo"], receita["semente"],
                                                          "+".join(receita["dados"]["particoes"]), F))
    modelo, X, y = refazer(receita)
    agora = rc.impressoes(X, y, receita)
    print()
    mudou = []
    for chave, nome in COMPARADAS:
        antes = run.data.tags.get(chave, "?")
        if antes == agora[chave]:
            print("  %s✅%s %-15s o mesmo do treino %s(%s)%s" % (V, F, nome, C, _curto(chave, agora[chave]), F))
        else:
            mudou.append(nome)
            print("  %s⚠️  %-15s mudou%s %s(no treino %s, hoje %s)%s"
                  % (A, nome, F, C, _curto(chave, antes), _curto(chave, agora[chave]), F))
    Xt, _ = dados_de_teste()
    registrada = mlflow.sklearn.load_model("models:/%s/%s" % (MODELO, versao)).predict_proba(Xt)[:, 1]
    refeita = modelo.predict_proba(Xt)[:, 1]
    diferenca = float(np.max(np.abs(registrada - refeita)))
    print()
    if diferenca <= TOLERANCIA:
        print("%s✅ Reproduzido:%s as mesmas notas para os %d pedidos do teste %s(maior diferença %.0e)%s"
              % (V, F, len(Xt), C, diferenca, F))
        return True
    print("%s❌ Não reproduziu:%s as notas mudaram %s(maior diferença %.3f)%s" % (R, F, C, diferenca, F))
    if receita["semente"] is None:
        print("   a receita não tem semente: cada treino sorteia árvores diferentes.")
    elif mudou:
        print("   mudou desde o treino: %s." % ", ".join(mudou))
    return False


if __name__ == "__main__":
    if len(sys.argv) < 2 or not sys.argv[1].isdigit():
        raise SystemExit("uso: make reproduzir v=4")
    sys.exit(0 if reproduzir(sys.argv[1]) else 1)
