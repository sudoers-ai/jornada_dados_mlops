# -*- coding: utf-8 -*-
"""
A trilha de auditoria dos aliases (etapa 9): quem, quando e por que cada alias mudou.

Toda troca de alias feita pelos comandos da jornada passa por aqui: o make
treinar (anotar_treino), o make promover e o make rollback (mover), o gatilho
do vigia e o make recomecar. Cada troca vira uma linha na tabela
governanca.trilha, que so aceita INSERT: o PostgreSQL recusa UPDATE, DELETE e
TRUNCATE nela.

    make auditoria                              a trilha, e o que nela nao bate com o MLflow
    make assumir alias=challenger motivo="..."  poe na trilha uma troca feita por fora
"""
import os
import sys

from mlflow import MlflowClient

from liga.banco import A, C, F, N, R, V, executar, sql
from liga.experimento import MODELO, preparar

ALIASES = ("champion", "anterior", "candidato", "challenger")

CRIAR = """
CREATE SCHEMA IF NOT EXISTS governanca;
CREATE TABLE IF NOT EXISTS governanca.trilha (
    id      serial PRIMARY KEY,
    quando  timestamptz NOT NULL DEFAULT now(),
    quem    text NOT NULL,
    alias   text NOT NULL,
    de      text,
    para    text NOT NULL,
    motivo  text NOT NULL,
    commit  text
);
CREATE OR REPLACE FUNCTION governanca.so_insert() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'a trilha de auditoria só aceita INSERT (% recusado)', TG_OP;
END $$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS so_insert ON governanca.trilha;
CREATE TRIGGER so_insert BEFORE UPDATE OR DELETE ON governanca.trilha
    FOR EACH ROW EXECUTE FUNCTION governanca.so_insert();
DROP TRIGGER IF EXISTS so_insert_truncate ON governanca.trilha;
CREATE TRIGGER so_insert_truncate BEFORE TRUNCATE ON governanca.trilha
    FOR EACH STATEMENT EXECUTE FUNCTION governanca.so_insert();
"""


def _garantir():
    executar(CRIAR, mostrar=False)


def quem():
    return os.getenv("QUEM") or "desconhecido"


def _anotar(alias, de, para, motivo):
    from sqlalchemy import text
    from liga.banco import motor
    with motor().begin() as con:
        con.execute(text("INSERT INTO governanca.trilha (quem, alias, de, para, motivo, commit) "
                         "VALUES (:q, :a, :d, :p, :m, :c)"),
                    {"q": quem(), "a": alias, "d": de, "p": str(para), "m": motivo,
                     "c": os.getenv("GIT_COMMIT") or None})


def _atual(cliente, alias):
    try:
        return cliente.get_model_version_by_alias(MODELO, alias).version
    except Exception:                                    # noqa: BLE001
        return None


def _rotulo(alias):
    return alias if "@" in alias else "@" + alias


def mover(cliente, alias, versao, motivo):
    """Muda o alias no MLflow e anota na trilha. E o unico jeito de mudar alias nos comandos da jornada."""
    _garantir()
    de = _atual(cliente, alias)
    cliente.set_registered_model_alias(MODELO, alias, str(versao))
    if de != str(versao):
        _anotar(alias, de, versao, motivo)


def trilha():
    _garantir()
    return sql("SELECT id, quando, quem, alias, de, para, motivo FROM governanca.trilha ORDER BY id")


def _ultimo(t, alias):
    linhas = t[t["alias"] == alias]
    return None if linhas.empty else linhas.iloc[-1]


def anotar_treino(receita="treino/params.yaml"):
    """Depois do make treinar: o treino (o seu treinar.py) moveu o alias da receita; a trilha anota."""
    from liga import receita as rc
    preparar()
    alias = rc.ler(receita)["alias"]
    agora = _atual(MlflowClient(), alias)
    ultimo = _ultimo(trilha(), alias)
    antes = None if ultimo is None else ultimo["para"]
    if agora is not None and agora != antes:
        motivo = "make treinar receita=%s" % receita
        if os.getenv("MOTIVO"):
            motivo += " (%s)" % os.getenv("MOTIVO")
        _anotar(alias, antes, agora, motivo)


def divergencias(cliente=None):
    """Os aliases de agora que a trilha nao explica: (alias, no MLflow, na trilha)."""
    preparar()
    cliente = cliente or MlflowClient()
    t = trilha()
    fora = []
    for alias in ALIASES:
        agora, ultimo = _atual(cliente, alias), _ultimo(t, alias)
        na_trilha = None if ultimo is None else ultimo["para"]
        if agora != na_trilha:
            fora.append((alias, agora, na_trilha))
    return fora


def assumir(alias, motivo):
    """Alguem mexeu por fora: quem assume poe na trilha o estado de agora, com o motivo."""
    preparar()
    cliente = MlflowClient()
    if not motivo:
        print("%s❌ diga o porquê:%s make assumir alias=%s motivo=\"...\"" % (R, F, alias))
        return False
    t = trilha()
    ultimo = _ultimo(t, alias)
    agora = _atual(cliente, alias)
    antes = None if ultimo is None else ultimo["para"]
    if agora == antes:
        print("%s✅ a trilha já explica o %s (versão %s): nada a assumir%s" % (V, _rotulo(alias), agora, F))
        return True
    if agora is None:
        print("%s❌ o %s não existe mais no MLflow.%s Recrie-o pela interface ou pelos comandos da jornada"
              % (R, _rotulo(alias), F))
        return False
    _anotar(alias, antes, agora, "assumido: %s" % motivo)
    print("%s✅ anotado:%s %s %s → %s, por %s: %s" % (V, F, _rotulo(alias), antes or "-", agora, quem(), motivo))
    return True


def mostrar():
    preparar()
    cliente = MlflowClient()
    t = trilha()
    print()
    print("%sA trilha dos aliases%s %s(governanca.trilha: %d trocas)%s" % (N, F, C, len(t), F))
    print()
    larg = max([11] + [len(_rotulo(a)) for a in t["alias"]])
    print("  %-19s %-14s %-*s %-9s %s" % ("quando (UTC)", "quem", larg, "alias", "de → para", "por quê"))
    for _, x in t.iterrows():
        print("  %-19s %-14s %-*s %-9s %s" % (x["quando"].strftime("%Y-%m-%d %H:%M:%S"), str(x["quem"])[:14],
                                              larg, _rotulo(x["alias"]), "%s → %s" % (x["de"] or "-", x["para"]),
                                              x["motivo"]))
    print()
    print("%sOs aliases de agora, contra a trilha%s" % (N, F))
    fora = dict((a, (m, tr)) for a, m, tr in divergencias(cliente))
    for alias in ALIASES:
        agora = _atual(cliente, alias)
        if alias in fora:
            m, tr = fora[alias]
            print("  %s⚠️  %-15s no MLflow: %s; na trilha: %s. Mudou por fora (pela interface do MLflow?)%s"
                  % (A, _rotulo(alias), m or "(não existe)", tr or "(nada)", F))
        elif agora is not None:
            print("  %s✅%s %-15s versão %s" % (V, F, _rotulo(alias), agora))
    if fora:
        print()
        print("   Desfaça a troca, ou assuma-a com o porquê: make assumir alias=%s motivo=\"...\"" % next(iter(fora)))
    return not fora


if __name__ == "__main__":
    comando = sys.argv[1] if len(sys.argv) > 1 else "mostrar"
    if comando == "treino":
        anotar_treino(*sys.argv[2:3])
    elif comando == "assumir":
        sys.exit(0 if assumir(sys.argv[2], " ".join(sys.argv[3:]).strip()) else 1)
    else:
        sys.exit(0 if mostrar() else 1)
