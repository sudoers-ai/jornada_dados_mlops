# -*- coding: utf-8 -*-
"""s1: confere a trilha e escolhe a versao que entra por fora (barrada pelo portao, sem alias, nunca campea)."""
from mlflow import MlflowClient

from cenarios.comum import ESTADO, recusa
from liga.auditoria import _atual, divergencias, trilha
from liga.experimento import MODELO, preparar

preparar()
cliente = MlflowClient()
fora = divergencias(cliente)
if fora:
    recusa("A trilha não explica %s: este chamado começa com a trilha em dia. Rode make auditoria e resolva antes"
           % ", ".join("@" + a for a, _, _ in fora))
camp, ant = _atual(cliente, "champion"), _atual(cliente, "anterior")
if ant is None:
    recusa("Falta o @anterior no registry: faça antes a etapa 4 (make promover).")
t = trilha()
campeoes = set(t.loc[t["alias"] == "champion", "para"].astype(str))
versoes = sorted(cliente.search_model_versions("name = '%s'" % MODELO), key=lambda m: -int(m.version))
livres = [m for m in versoes if m.version not in campeoes and "threshold" in m.tags
          and not cliente.get_model_version(MODELO, m.version).aliases]
barradas = [m for m in livres if m.tags.get("portao") == "barrado"]
if not livres:
    recusa("Não achei uma versão sem alias que nunca foi @champion: faça antes a etapa 4 (o make treinar da receita ruim).")
x = (barradas or livres)[0]
(ESTADO / "s1.env").write_text("X=%s\nCAMP=%s\nANT=%s\nTRILHA=%d\n" % (x.version, camp, ant, int(t["id"].max())),
                               encoding="utf-8")
