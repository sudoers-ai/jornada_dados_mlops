# -*- coding: utf-8 -*-
"""
make promover - o @candidato aprovado pelo portao vira @champion.

So aceita a versao que o make portao aprovou contra o @champion de AGORA.
O campeao que sai fica com o alias @anterior: e para ele que se volta se
algo der errado (etapa 5). Depois dos aliases, o make promover exporta,
monta a imagem e troca o servico (scripts/promover.sh).
"""
import os
import sys
from datetime import datetime, timezone

from mlflow import MlflowClient

from liga.auditoria import mover
from liga.banco import C, F, N, R, V
from liga.experimento import MODELO, preparar
from liga.portao import _alias


def promover():
    preparar()
    cliente = MlflowClient()
    cand, camp = _alias(cliente, "candidato"), _alias(cliente, "champion")
    if cand is None:
        print("%s❌ não há @candidato:%s rode make treinar e make portao" % (R, F))
        return False
    if cand.version == camp.version:
        print("%s✅ a versão %s já é o @champion.%s" % (V, cand.version, F))
        return True
    decisao = cand.tags.get("portao")
    if decisao is None:
        print("%s❌ a versão %s não passou pelo portão.%s Rode antes: make portao" % (R, cand.version, F))
        return False
    if decisao != "aprovado":
        print("%s❌ o portão barrou a versão %s:%s %s" % (R, cand.version, F, cand.tags.get("portao_motivos", "")))
        return False
    if cand.tags.get("portao_contra") != camp.version:
        print("%s❌ o @champion mudou depois do portão%s (a versão %s foi comparada com a %s, e o campeão agora é a %s)."
              " Rode de novo: make portao" % (R, F, cand.version, cand.tags.get("portao_contra"), camp.version))
        return False
    quando = cand.tags.get("portao_em", "?").replace("T", " ").replace("+00:00", " UTC")
    porque = "make promover: o portão aprovou em %s, contra a versão %s" % (quando, camp.version)
    if os.getenv("MOTIVO"):
        porque += " (%s)" % os.getenv("MOTIVO")
    mover(cliente, "anterior", camp.version, "era o @champion; saiu na promoção da versão %s" % cand.version)
    mover(cliente, "champion", cand.version, porque)
    cliente.set_model_version_tag(MODELO, cand.version, "promovido_em",
                                  datetime.now(timezone.utc).isoformat(timespec="seconds"))
    print("%s✅ versão %s promovida a @champion%s %s(a versão %s fica como @anterior)%s"
          % (V, cand.version, F, C, camp.version, F))
    print("   %sAgora: exportar, montar a imagem e trocar o serviço%s" % (N, F))
    return True


def voltar(versao):
    """O rollback no registry: @champion volta para `versao`; a que saiu fica como @anterior."""
    preparar()
    cliente = MlflowClient()
    camp = _alias(cliente, "champion")
    if camp is not None and camp.version == str(versao):
        print("%s✅ a versão %s já é o @champion%s" % (V, versao, F))
        return True
    porque = "make rollback" + (": %s" % os.getenv("MOTIVO") if os.getenv("MOTIVO") else "")
    mover(cliente, "champion", str(versao), porque)
    if camp is not None:
        mover(cliente, "anterior", camp.version, "saiu no rollback para a versão %s" % versao)
        cliente.set_model_version_tag(MODELO, camp.version, "rollback_em",
                                      datetime.now(timezone.utc).isoformat(timespec="seconds"))
    cliente.set_model_version_tag(MODELO, str(versao), "voltou_em",
                                  datetime.now(timezone.utc).isoformat(timespec="seconds"))
    print("%s✅ registry: @champion de volta na versão %s%s %s(a %s fica como @anterior)%s"
          % (V, versao, F, C, camp.version if camp else "-", F))
    return True


if __name__ == "__main__":
    if sys.argv[1:2] == ["voltar"]:
        sys.exit(0 if voltar(sys.argv[2]) else 1)
    sys.exit(0 if promover() else 1)
