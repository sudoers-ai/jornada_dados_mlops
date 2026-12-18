# -*- coding: utf-8 -*-
"""
p2: a versao do retreino fica barrada (nenhum make promover a poe no ar), e o @anterior
volta para onde estava (o rollback o deixa no retreino). O @candidato fica no retreino:
e a versao do ultimo make treinar, como a prova da etapa 3 pede.
"""
from datetime import datetime, timezone

from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from cenarios.comum import ler
from liga.auditoria import mover
from liga.experimento import MODELO, preparar

preparar()
cliente = MlflowClient()
estado = ler("p2.json")
ruim = estado.get("ruim")
if ruim:
    for nome in ("anterior",):                  # o rollback deixa o retreino como @anterior
        try:
            agora = cliente.get_model_version_by_alias(MODELO, nome).version
        except MlflowException:
            agora = None
        if agora == ruim and estado.get(nome):
            mover(cliente, nome, estado[nome], "o chamado p2 foi desfeito")
            print("  O @%s voltou para a versão %s." % (nome, estado[nome]))
    try:
        mv = cliente.get_model_version(MODELO, ruim)
    except MlflowException:
        mv = None
    if mv is not None and mv.tags.get("portao") != "barrado":
        for k, v in {"portao": "barrado", "portao_motivos": "o chamado p2 foi desfeito: o retreino mensal não vai para produção",
                     "portao_em": datetime.now(timezone.utc).isoformat(timespec="seconds")}.items():
            cliente.set_model_version_tag(MODELO, ruim, k, v)
        print("  A versão %s (o retreino mensal) ficou barrada no registry." % ruim)
