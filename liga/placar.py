# -*- coding: utf-8 -*-
"""
O placar do MLOps (etapa 11): o que a trilha entregou, e quanto isso vale.

    make placar

1. A entrega, do que as etapas anteriores ja registraram: a trilha de
   auditoria (etapa 9), as tags do portao no MLflow (etapa 4), o ensaio do
   deploy (etapa 5), os incidentes simulados (etapa 7) e o vigia (etapa 8).
2. O valor, em R$: cada @champion que esteve no ar, avaliado nos pedidos de
   teste com a SUA conta (negocio/valor.py) e as SUAS premissas
   (negocio/premissas.yaml).
3. A decisao: o corte de hoje contra o corte que mais rende dentro da fila
   maxima que a equipe aguenta (treino/portao.yaml).

Sai no terminal, em negocio/placar.md e num run do MLflow (experimento placar).
"""
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone

import mlflow
import numpy as np
import yaml
from mlflow import MlflowClient

from liga.banco import A, C, F, N, R, RAIZ, V
from liga.experimento import MODELO, preparar

PREMISSAS = os.path.join(RAIZ, "negocio", "premissas.yaml")
VALOR = os.path.join(RAIZ, "negocio", "valor.py")
PLACAR = os.path.join(RAIZ, "negocio", "placar.md")
CHAVES = {"custo_revisao": (0, 1000), "perda_fraude": (0, 2), "custo_atrito": (0, 1000)}
SAIDA = ("revisados", "fraudes_barradas", "fraudes_que_passaram", "perda_evitada", "custo_revisao",
         "custo_atrito", "saldo")


class PlacarInvalido(Exception):
    pass


def reais(x):
    return ("%sR$ %s" % ("-" if round(x) < 0 else "", "{:,.0f}".format(abs(x)))).replace(",", ".")


def pct(x):
    return ("%.1f%%" % (100 * x)).replace(".", ",")


def duracao(s):
    if s is None:
        return "-"
    if s < 90:
        return "%.0f s" % s
    if s < 5400:
        return "%.0f min" % (s / 60)
    if s < 2 * 86400:
        return ("%.1f h" % (s / 3600)).replace(".", ",")
    return "%.0f dias" % (s / 86400)


def sha(caminho):
    return hashlib.sha256(open(caminho, "rb").read()).hexdigest()


def ler_premissas(caminho=PREMISSAS):
    if not os.path.exists(caminho):
        raise PlacarInvalido("o arquivo negocio/premissas.yaml não existe: você o escreve na seção 11.2")
    try:
        with open(caminho, encoding="utf-8") as fh:
            p = yaml.safe_load(fh) or {}
    except yaml.YAMLError as e:
        raise PlacarInvalido("negocio/premissas.yaml não é um YAML válido: %s" % str(e).split("\n")[0])
    plano = {}
    for k, (minimo, maximo) in CHAVES.items():
        item = p.get(k)
        if not isinstance(item, dict) or "valor" not in item:
            raise PlacarInvalido("negocio/premissas.yaml: falta %s (com valor e fonte)" % k)
        v = item["valor"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not minimo < v <= maximo:
            raise PlacarInvalido("negocio/premissas.yaml: %s.valor tem que ser um número maior que %s e até %s"
                                 % (k, minimo, maximo))
        if not str(item.get("fonte") or "").strip():
            raise PlacarInvalido("negocio/premissas.yaml: %s não diz a fonte (de onde veio o número?)" % k)
        plano[k] = float(v)
    return plano


def conta():
    """A funcao valor do aluno."""
    if not os.path.exists(VALOR):
        raise PlacarInvalido("o arquivo negocio/valor.py não existe: você o escreve na seção 11.3")
    from negocio.valor import valor
    return valor


def _fato(nome):
    caminho = os.path.join(RAIZ, ".fatos", nome + ".json")
    if not os.path.exists(caminho):
        return None
    with open(caminho, encoding="utf-8") as fh:
        return json.load(fh)


def _ts(x):
    return x.timestamp() if hasattr(x, "timestamp") else float(x)


# ------------------------------------------------------------------ a entrega
def campeoes(t):
    """As trocas do @champion, na ordem: [(quando, versao, motivo)]."""
    c = t[t["alias"] == "champion"]
    return [(_ts(x["quando"]), str(x["para"]), x["motivo"]) for _, x in c.iterrows()]


def _rollback(motivo):
    return motivo.startswith("make rollback")


def entrega(cliente, t):
    trocas = campeoes(t)
    mudancas = [x for x in trocas if not x[2].startswith("ponto de partida")]
    # do treino a producao: so as versoes novas (make promover, inclusive pelo gatilho).
    # Um rollback volta a uma versao antiga: contar o tempo desde o treino dela mediria a idade, nao a entrega.
    promocoes = [x for x in mudancas if x[2].startswith("make promover")]
    versoes = {v.version: v for v in cliente.search_model_versions("name='%s'" % MODELO)}
    lead = []
    for quando, v, _ in promocoes:
        if v in versoes:
            lead.append(quando - versoes[v].creation_timestamp / 1000)
    avaliadas = [v for v in versoes.values() if v.tags.get("portao")]
    barradas = sorted((v for v in avaliadas if v.tags["portao"] == "barrado"), key=lambda v: int(v.version))
    voltas = [x for x in mudancas if _rollback(x[2])]
    recuperacao = []
    for i, (quando, _, motivo) in enumerate(trocas):
        if _rollback(motivo) and i > 0:
            recuperacao.append(quando - trocas[i - 1][0])
    reacao = []
    for passada in _fato("vigia") or []:
        if (passada.get("acao") or {}).get("promoveu"):
            depois = [q for q, _, m in promocoes if q >= passada["quando"]]
            if depois:
                reacao.append(depois[0] - passada["quando"])
    ensaio, ingenuo = _fato("ensaio"), _fato("ensaio_ingenuo")
    incidentes = {k: (_fato("incidente_" + k) or {}).get("segundos") for k in ("queda", "fila")}
    dias = (trocas[-1][0] - trocas[0][0]) / 86400 if len(trocas) > 1 else 0
    return {"trocas": len(mudancas), "promocoes": len(promocoes), "dias": dias, "lead_mediana": float(np.median(lead)) if lead else None,
            "reacao_ao_drift": float(np.median(reacao)) if reacao else None,
            "avaliadas": len(avaliadas), "barradas": [(v.version, v.tags.get("portao_motivos", "")) for v in barradas],
            "rollbacks": len(voltas), "recuperacao": float(np.median(recuperacao)) if recuperacao else None,
            "deploy": None if ensaio is None else (ensaio["falhas"], ensaio["pedidos"]),
            "deploy_ingenuo": None if ingenuo is None else (ingenuo["falhas"], ingenuo["pedidos"]),
            "incidentes": incidentes}


# ------------------------------------------------------------------ o valor
def _fila_maxima():
    try:
        with open(os.path.join(RAIZ, "treino", "portao.yaml"), encoding="utf-8") as fh:
            return float(yaml.safe_load(fh)["fila_maxima"])
    except Exception:                                    # noqa: BLE001
        return 0.15


def _checar(r):
    falta = [k for k in SAIDA if k not in (r or {})]
    if falta:
        raise PlacarInvalido("o valor() do negocio/valor.py não devolveu: %s" % ", ".join(falta))
    return r


def valor_dos_campeoes(cliente, t, premissas, valor):
    from liga.dados import dados_de_teste
    X, y = dados_de_teste()
    y = np.asarray(y)
    v = X["valor_total"].to_numpy(dtype=float)
    n = len(y)
    por_mil = 1000.0 / n
    linhas, vistas, pulados = [], {}, 0
    trocas = campeoes(t)
    for i, (quando, versao, motivo) in enumerate(trocas):
        if _rollback(motivo) and i < len(trocas) - 1:
            pulados += 1                 # volta a uma versao que ja esta na tabela
            continue
        if versao not in vistas:
            mv = cliente.get_model_version(MODELO, versao)
            modelo = mlflow.sklearn.load_model("models:/%s/%s" % (MODELO, versao))
            vistas[versao] = (float(mv.tags["threshold"]), modelo.predict_proba(X)[:, 1])
        corte, nota = vistas[versao]
        r = _checar(valor(y, nota, v, corte, premissas))
        linhas.append({"versao": versao, "desde": quando, "motivo": motivo, "rollback": _rollback(motivo), "corte": corte,
                       "fila": r["revisados"] / n, "barradas": r["fraudes_barradas"] / max(1, int(y.sum())),
                       "saldo_por_mil": r["saldo"] * por_mil})
    atual = linhas[-1]["versao"]
    corte_atual, nota = vistas[atual]
    tudo = _checar(valor(y, nota, v, -1.0, premissas))
    fila_maxima = _fila_maxima()
    melhor = None
    for corte in np.round(np.arange(0.01, 1.0, 0.01), 2):
        r = _checar(valor(y, nota, v, float(corte), premissas))
        if r["revisados"] / n <= fila_maxima and (melhor is None or r["saldo"] > melhor[1]["saldo"]):
            melhor = (float(corte), r)
    hoje = _checar(valor(y, nota, v, corte_atual, premissas))
    return {"pedidos_teste": n, "fraudes_teste": int(y.sum()), "linhas": linhas, "rollbacks_fora": pulados,
            "revisar_tudo_por_mil": tudo["saldo"] * por_mil, "fila_maxima": fila_maxima,
            "atual": {"versao": atual, "corte": corte_atual, "fila": hoje["revisados"] / n,
                      "saldo_por_mil": hoje["saldo"] * por_mil},
            "melhor": {"corte": melhor[0], "fila": melhor[1]["revisados"] / n,
                       "saldo_por_mil": melhor[1]["saldo"] * por_mil,
                       "revisoes_a_mais_por_mil": (melhor[1]["revisados"] - hoje["revisados"]) * por_mil}}


# ------------------------------------------------------------------ o placar
def _texto(e, d, premissas):
    q = []
    q.append("## A entrega")
    q.append("")
    q.append("| | |")
    q.append("|---|---|")
    voltas = " (%d promoções, %d rollbacks)" % (e["promocoes"], e["rollbacks"]) if e["rollbacks"] else ""
    q.append("| trocas do @champion | %d em %s%s |" % (e["trocas"], duracao(e["dias"] * 86400), voltas))
    q.append("| do treino à produção (mediana) | %s |" % duracao(e["lead_mediana"]))
    q.append("| do alarme do vigia ao modelo novo no ar | %s |" % duracao(e["reacao_ao_drift"]))
    q.append("| versões que o portão avaliou / barrou | %d / %d%s |" % (
        e["avaliadas"], len(e["barradas"]),
        " (%s)" % ", ".join("v" + b[0] for b in e["barradas"]) if e["barradas"] else ""))
    q.append("| rollbacks do @champion | %d%s |" % (
        e["rollbacks"], ", recuperação em %s (mediana)" % duracao(e["recuperacao"]) if e["recuperacao"] else ""))
    if e["deploy"]:
        q.append("| pedidos perdidos num deploy azul/verde | %d de %d%s |" % (
            e["deploy"][0], e["deploy"][1],
            " (o ingênuo perdeu %d de %d)" % e["deploy_ingenuo"] if e["deploy_ingenuo"] else ""))
    inc = e["incidentes"]
    q.append("| o alerta dispara em | queda: %s; fila: %s |" % (duracao(inc["queda"]), duracao(inc["fila"])))
    q.append("")
    q.append("## O valor (nos %d pedidos de teste, por mil pedidos)" % d["pedidos_teste"])
    q.append("")
    q.append("Premissas: revisão %s por pedido; a fraude que passa custa %s do valor; o cliente honesto "
             "revisado custa %s." % (reais(premissas["custo_revisao"]), pct(premissas["perda_fraude"]),
                                      reais(premissas["custo_atrito"])))
    q.append("")
    q.append("| @champion | desde | corte | fila | fraudes barradas | saldo por mil pedidos | mudou |")
    q.append("|---|---|---|---|---|---|---|")
    antes = None
    for x in d["linhas"]:
        delta = "" if antes is None else ("+" if x["saldo_por_mil"] >= antes else "") + reais(x["saldo_por_mil"] - antes)
        q.append("| v%s | %s | %s | %s | %s | %s | %s |" % (
            x["versao"], datetime.fromtimestamp(x["desde"], timezone.utc).strftime("%d/%m %H:%M")
            + (" (rollback)" if x.get("rollback") else ""),
            ("%.3f" % x["corte"]).replace(".", ","), pct(x["fila"]), pct(x["barradas"]),
            reais(x["saldo_por_mil"]), delta))
        antes = x["saldo_por_mil"]
    q.append("")
    if d.get("rollbacks_fora"):
        q.append("Os %d rollbacks no meio do caminho não têm linha: voltaram a uma versão que já está na tabela."
                 % d["rollbacks_fora"])
        q.append("")
    q.append("Sem modelo, o saldo é R$ 0 (toda fraude passa). Revisando tudo: %s por mil pedidos, com 100%% "
             "na fila." % reais(d["revisar_tudo_por_mil"]))
    q.append("")
    q.append("## A decisão")
    q.append("")
    a, m = d["atual"], d["melhor"]
    q.append("- hoje: corte %s, fila de %s, %s por mil pedidos" % (
        ("%.3f" % a["corte"]).replace(".", ","), pct(a["fila"]), reais(a["saldo_por_mil"])))
    q.append("- o corte que mais rende com a fila até %s: %s, fila de %s, %s por mil pedidos" % (
        pct(d["fila_maxima"]), ("%.2f" % m["corte"]).replace(".", ","), pct(m["fila"]), reais(m["saldo_por_mil"])))
    q.append("- a diferença: %s por mil pedidos, com %.0f revisões a mais por mil pedidos" % (
        reais(m["saldo_por_mil"] - a["saldo_por_mil"]), m["revisoes_a_mais_por_mil"]))
    return "\n".join(q) + "\n"


def _mostrar(texto):
    """O placar no terminal: as tabelas do markdown, alinhadas."""
    tabela = []

    def despejar():
        if not tabela:
            return
        larg = [max(len(r[i]) for r in tabela) for i in range(len(tabela[0]))]
        for r in tabela:
            print("  " + "   ".join(c.ljust(w) for c, w in zip(r, larg)).rstrip())
        tabela.clear()

    for linha in texto.split("\n"):
        if linha.startswith("|"):
            celulas = [c.strip() for c in linha.strip("|").split("|")]
            if linha.startswith("|---") or not any(celulas):
                continue
            tabela.append(celulas)
            continue
        despejar()
        if linha.startswith("## "):
            print()
            print("%s%s%s" % (N, linha[3:], F))
        elif linha:
            print("  " + linha)
    despejar()
    print()


def placar():
    preparar()
    from liga.auditoria import trilha
    premissas = ler_premissas()
    valor = conta()
    cliente = MlflowClient()
    t = trilha()
    if t[t["alias"] == "champion"].empty:
        raise PlacarInvalido("a trilha não tem nenhum @champion: rode make recomecar")
    e = entrega(cliente, t)
    d = valor_dos_campeoes(cliente, t, premissas, valor)
    texto = _texto(e, d, premissas)
    os.makedirs(os.path.dirname(PLACAR), exist_ok=True)
    with open(PLACAR, "w", encoding="utf-8") as fh:
        fh.write("# O placar do MLOps: antifraude\n\n")
        fh.write("Gerado por `make placar` em %s UTC. Não edite: rode de novo.\n\n"
                 % datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"))
        fh.write(texto)
    mlflow.set_experiment("placar")
    with mlflow.start_run(run_name="placar v%s" % d["atual"]["versao"]):
        mlflow.set_tags({"etapa": "11", "champion": d["atual"]["versao"]})
        mlflow.log_params(premissas)
        mlflow.log_metrics({"trocas": e["trocas"], "portao_barradas": len(e["barradas"]),
                            "saldo_por_mil": d["atual"]["saldo_por_mil"],
                            "saldo_por_mil_melhor_corte": d["melhor"]["saldo_por_mil"],
                            "fila": d["atual"]["fila"]})
        if e["lead_mediana"] is not None:
            mlflow.log_metric("lead_time_s", e["lead_mediana"])
        mlflow.log_artifact(PLACAR)
    fato = {"quando": time.time(), "champion": d["atual"]["versao"], "premissas_sha256": sha(PREMISSAS),
            "valor_sha256": sha(VALOR), "entrega": e, "valor": d}
    os.makedirs(os.path.join(RAIZ, ".fatos"), exist_ok=True)
    with open(os.path.join(RAIZ, ".fatos", "placar.json"), "w", encoding="utf-8") as fh:
        json.dump(fato, fh, ensure_ascii=False, default=str)
    print()
    print("%sO placar do MLOps%s %s(antifraude, @champion v%s)%s" % (N, F, C, d["atual"]["versao"], F))
    _mostrar(texto)
    if d["atual"]["saldo_por_mil"] <= 0:
        print("%s⚠️  com as suas premissas, o modelo custa mais do que evita. Confira os números e as fontes.%s"
              % (A, F))
    print("%s✅ placar em negocio/placar.md%s e no MLflow (experimento placar)" % (V, F))
    return 0


def _so_a_mensagem(tipo, valor, rastro, _padrao=sys.excepthook):
    if issubclass(tipo, PlacarInvalido):
        print("%s❌ %s%s" % (R, valor, F), file=sys.stderr)
        return
    _padrao(tipo, valor, rastro)


if __name__ == "__main__":
    sys.excepthook = _so_a_mensagem
    sys.exit(placar())
