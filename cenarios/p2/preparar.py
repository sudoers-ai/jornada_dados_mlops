# -*- coding: utf-8 -*-
"""
p2: o retreino mensal (a receita do @champion, com a fila de 2%).

    python cenarios/p2/preparar.py antes     guarda o estado e escreve a receita em .cenarios/p2.mensal.yaml
    python cenarios/p2/preparar.py treinou   anota a versao que o retreino registrou
"""
import sys

import mlflow
import yaml
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from cenarios.comum import ESTADO, erro, gravar, ler, recusa
from liga.experimento import MODELO, preparar

preparar()
cliente = MlflowClient()


def alias(nome):
    try:
        return cliente.get_model_version_by_alias(MODELO, nome).version
    except MlflowException:
        return None


if sys.argv[1:2] == ["antes"]:
    camp = cliente.get_model_version_by_alias(MODELO, "champion")
    try:
        receita = mlflow.artifacts.load_dict("runs:/%s/receita.yaml" % camp.run_id)
    except Exception:                                    # noqa: BLE001
        recusa("O @champion (versão %s) não guardou a receita: este chamado pede a trilha até a etapa 5. Travou? make gabarito e=5"
               % camp.version)
    # o retreino do mes: a receita do campeao, com o corte tirado da validacao e uma fila de 2%
    receita["threshold"] = {"fila": 0.02}
    receita["alias"] = "candidato"
    receita["dados"] = {"particoes": ["treino"]}
    ESTADO.mkdir(exist_ok=True)
    (ESTADO / "p2.mensal.yaml").write_text(
        "# o retreino mensal: a receita do campeao, com a fila menor (menos trabalho para a revisao)\n"
        + yaml.safe_dump(receita, sort_keys=False, allow_unicode=True), encoding="utf-8")
    gravar("p2.json", {"champion": camp.version, "candidato": alias("candidato"), "anterior": alias("anterior")})

else:
    estado = ler("p2.json")
    ruim = alias("candidato")
    if ruim is None or ruim in (estado["champion"], estado["candidato"]):
        erro("o retreino não registrou uma versão nova como @candidato")
        sys.exit(0)
    estado["ruim"] = ruim
    gravar("p2.json", estado)
