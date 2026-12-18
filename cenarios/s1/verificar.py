# -*- coding: utf-8 -*-
"""s1: o registry voltou, nenhum alias ficou na versao de fora, a trilha explica tudo e conta o incidente."""
from mlflow import MlflowClient

from cenarios.comum import ESTADO, erro, ok
from liga.auditoria import _atual, _rotulo, divergencias, trilha
from liga.experimento import MODELO, preparar

e = dict(linha.split("=", 1) for linha in (ESTADO / "s1.env").read_text(encoding="utf-8").split())
x, camp0 = e["X"], e["CAMP"]
preparar()
cliente = MlflowClient()

camp = _atual(cliente, "champion")
if camp == camp0:
    ok("o @champion voltou para a versão %s, a de antes da troca por fora" % camp)
else:
    erro("o @champion é a versão %s; antes da troca por fora era a %s" % (camp or "nenhuma", camp0))

presos = cliente.get_model_version(MODELO, x).aliases
if presos:
    erro("a versão %s, que entrou por fora, ainda tem %s: um make rollback ou um deploy a poriam de volta no ar"
         % (x, ", ".join(_rotulo(a) for a in presos)))
else:
    ok("nenhum alias aponta para a versão %s, a que entrou por fora" % x)

fora = divergencias(cliente)
if fora:
    erro("make auditoria aponta divergência: %s" % ", ".join(
        "%s (MLflow: %s, trilha: %s)" % (_rotulo(a), m or "-", tr or "-") for a, m, tr in fora))
else:
    ok("make auditoria: a trilha explica todos os aliases de agora")

t = trilha()
novas = t[t["id"] > int(e["TRILHA"])]
com_x = novas[(novas["de"].astype(str) == x) | (novas["para"].astype(str) == x)]
if com_x.empty:
    erro("a trilha não conta que a versão %s esteve no ar: nenhuma troca anotada desde a abertura do chamado fala dela"
         " (assuma antes de desfazer, ou desfaça pelos comandos da jornada)" % x)
else:
    u = com_x.iloc[-1]
    ok("a trilha conta o incidente: %d troca(s) com a versão %s, a última por %s (%s)"
       % (len(com_x), x, u["quem"], str(u["motivo"])[:70]))
