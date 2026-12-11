# -*- coding: utf-8 -*-
"""
A prova de cada etapa.

    make conferir e=1        (no terminal)
    make conferir            (todas as etapas prontas)

A conferencia olha o ESTADO, e nao o que voce digitou: o modelo exportado,
a imagem que o Docker guardou, a imagem rodando sem rede, o que o MLflow
sabe sobre ela e o container no ar.

O que so o Docker da sua maquina sabe (imagens e containers) chega aqui pelo
scripts/fatos.sh, que o `make conferir` roda antes, fora do container. Por
isso, confira sempre pelo terminal.
"""
import hashlib
import json
import os
import sys

from liga.banco import A, C, F, N, R, RAIZ, V
from liga.etapas import ETAPAS, pasta, pronta
from liga.experimento import MODELO

IMAGEM = "jornada_dados_mlops/antifraude"
BIBLIOTECAS_DO_MODELO = ("scikit-learn", "pandas", "numpy")


class _Relatorio:
    def __init__(self):
        self.linhas, self.pend = [], []

    def ok(self, texto):
        self.linhas.append("  %s✅%s %s" % (V, F, texto))

    def erro(self, texto, *detalhes):
        self.pend.append(texto)
        self.linhas.append("  %s❌%s %s" % (R, F, texto))
        for d in detalhes:
            if d:
                self.linhas.append("       %s" % d)

    def aviso(self, texto):
        self.linhas.append("  %s⚠️  %s%s" % (A, texto, F))


def _cliente():
    import mlflow
    from mlflow import MlflowClient
    uri = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")
    mlflow.set_tracking_uri(uri)
    return MlflowClient(tracking_uri=uri)


def _f(v, casas=3):
    return ("%.*f" % (casas, v)).replace(".", ",")


def _fato(nome):
    """O que o scripts/fatos.sh coletou do Docker. None se nao coletou."""
    caminho = os.path.join(RAIZ, ".fatos", nome + ".json")
    if not os.path.exists(caminho):
        return None
    with open(caminho, encoding="utf-8") as fh:
        return json.load(fh)


def _sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for bloco in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _pinos(caminho):
    pinos = {}
    with open(caminho, encoding="utf-8") as fh:
        for linha in fh:
            linha = linha.split("#")[0].strip()
            if "==" in linha:
                nome, versao = linha.split("==", 1)
                pinos[nome.strip().lower()] = versao.strip()
    return pinos


# ------------------------------------------------------------------ etapa 1
def _etapa_1(rel, cliente):
    from mlflow.exceptions import MlflowException

    # 1.3 o modelo exportado
    meta_path = os.path.join(RAIZ, "servico", "modelo", "modelo.json")
    if not os.path.exists(meta_path):
        rel.erro("servico/modelo está vazia: o modelo ainda não foi exportado do registry",
                 "rode: make exportar (seção 1.3 do roteiro)")
        return
    with open(meta_path, encoding="utf-8") as fh:
        meta = json.load(fh)
    versao = meta["versao"]
    try:
        campeao = cliente.get_model_version_by_alias(MODELO, "champion").version
    except MlflowException:
        rel.erro("nenhuma versão tem o alias @champion no MLflow", "rode: make ponto-de-partida")
        return
    if versao != str(campeao):
        rel.erro("servico/modelo tem a versão %s, mas o @champion agora é a versão %s" % (versao, campeao),
                 "exporte de novo e refaça a imagem: make exportar, make imagem, make servir")
    else:
        rel.ok("servico/modelo tem a versão %s, a do @champion (%s)" % (versao, meta.get("descricao", "")))
    arquivo = os.path.join(RAIZ, "servico", "modelo", meta["arquivo"])
    if not os.path.exists(arquivo) or _sha256(arquivo) != meta["sha256"]:
        rel.erro("o arquivo do modelo em servico/modelo não é o que foi exportado (sha256 diferente)",
                 "rode: make exportar")
    else:
        rel.ok("o arquivo do modelo confere com o sha256 anotado no exportar (%s…)" % meta["sha256"][:12])
    req = os.path.join(RAIZ, "servico", "requirements.txt")
    treino, servico = meta.get("bibliotecas_do_treino", {}), _pinos(req) if os.path.exists(req) else {}
    diferentes = ["%s %s no treino, %s na imagem" % (b, treino[b], servico.get(b, "sem versão fixa"))
                  for b in BIBLIOTECAS_DO_MODELO if b in treino and servico.get(b) != treino[b]]
    if diferentes:
        rel.erro("as bibliotecas da imagem não são as do treino", *diferentes)
    else:
        rel.ok("servico/requirements.txt fixa as versões do treino (%s)"
               % ", ".join("%s %s" % (b, treino.get(b, "?")) for b in BIBLIOTECAS_DO_MODELO))

    # 1.4 o Dockerfile e 1.5 a imagem
    if not os.path.exists(os.path.join(RAIZ, "servico", "Dockerfile")):
        rel.erro("falta o arquivo servico/Dockerfile", "você o escreve na seção 1.4 do roteiro")
        return
    tag = "%s:v%s" % (IMAGEM, versao)
    img = _fato("imagem")
    if img is None:
        rel.erro("a imagem %s não existe" % tag, "rode: make imagem (seção 1.5)")
        return
    cfg = img.get("Config") or {}
    rotulos = cfg.get("Labels") or {}
    if rotulos.get("liga.modelo.versao") != versao:
        rel.erro("o rótulo liga.modelo.versao da imagem é %r, e devia ser %r"
                 % (rotulos.get("liga.modelo.versao"), versao),
                 "o Dockerfile precisa do ARG MODELO_VERSAO e do LABEL (passo 6 da seção 1.4)")
    else:
        rel.ok("a imagem %s diz que modelo carrega (rótulo liga.modelo.versao=%s)" % (tag, versao))
    commit = rotulos.get("org.opencontainers.image.revision")
    if not commit or commit == "desconhecido":
        rel.erro("a imagem não diz de que commit veio o código (rótulo org.opencontainers.image.revision)",
                 "o Dockerfile precisa do ARG GIT_COMMIT e do LABEL (passo 6 da seção 1.4)")
    elif commit == "sem-commit":
        rel.aviso("o repositório não tem commit: a imagem não sabe de que versão do código veio")
    else:
        rel.ok("a imagem diz de que commit veio o código (%s)" % commit)
    usuario = (cfg.get("User") or "").split(":")[0]
    if usuario in ("", "root", "0"):
        rel.erro("a imagem roda como root", "falta a linha USER no Dockerfile (passo 3 e 7 da seção 1.4)")
    else:
        rel.ok("a imagem roda sem privilégios (USER %s)" % cfg.get("User"))
    if not cfg.get("Healthcheck"):
        rel.erro("a imagem não tem HEALTHCHECK: o Docker não sabe dizer se ela está saudável",
                 "passo 7 da seção 1.4")
    else:
        rel.ok("a imagem tem HEALTHCHECK")

    # 1.6 sem rede
    _sem_rede(rel, cliente, meta, img)

    # linhagem: do registry para a imagem
    mv = cliente.get_model_version(MODELO, versao)
    if mv.tags.get("imagem_id") != img.get("Id"):
        rel.erro("o MLflow não sabe em que imagem a versão %s está (tag imagem_id)" % versao,
                 "o make imagem anota isso (servico/marcar.py): rode make imagem de novo")
    else:
        rel.ok("o MLflow sabe em que imagem a versão %s está (tags imagem e imagem_id)" % versao)

    # 1.7 no ar
    _no_ar(rel, meta, img, tag)


def _sem_rede(rel, cliente, meta, img):
    import mlflow
    import pandas as pd
    from liga.contrato import COLUNAS, arrumar
    s = _fato("sem_rede")
    if s is None or s.get("codigo") != 0:
        rel.erro("a imagem não conseguiu prever sem rede (docker run --network none ... servico.autoteste)",
                 (s or {}).get("erro", "")[:200], "rode: make testar-imagem, e leia o erro")
        return
    r = s["resultado"]
    mb = img.get("Size", 0) / 1e6
    ferramentas = _fato("ferramentas")
    comparacao = (", contra %.0f MB da caixa de ferramentas" % (ferramentas["Size"] / 1e6)) if ferramentas else ""
    if r.get("ferramentas_presentes"):
        rel.erro("a imagem carrega ferramentas de que não precisa: %s" % ", ".join(r["ferramentas_presentes"]),
                 "a base é python:3.11-slim e o pip instala só servico/requirements.txt (passos 1 e 2)")
    else:
        rel.ok("só o necessário para prever: %.0f MB%s" % (mb, comparacao))
    with open(os.path.join(RAIZ, "servico", "exemplo.json"), encoding="utf-8") as fh:
        exemplo = pd.DataFrame(json.load(fh)["pedidos"])
    local = mlflow.sklearn.load_model("models:/%s/%s" % (MODELO, meta["versao"])).predict_proba(
        arrumar(exemplo.reindex(columns=COLUNAS)))[:, 1]
    da_imagem = r["probabilidades"]
    if len(da_imagem) != len(local) or max(abs(a - b) for a, b in zip(da_imagem, local)) > 1e-9:
        rel.erro("sem rede, a imagem dá outra probabilidade que o modelo do registry",
                 "imagem: %s · registry: %s" % (", ".join(_f(p) for p in da_imagem), ", ".join(_f(p) for p in local)),
                 "as bibliotecas da imagem são as do treino? (servico/requirements.txt)")
    else:
        rel.ok("sem rede (--network none), a imagem prevê o mesmo que o registry (%s)"
               % ", ".join(_f(p) for p in da_imagem))


def _no_ar(rel, meta, img, tag):
    import mlflow
    import numpy as np
    import requests
    from liga.dados import dados
    c = _fato("servico")
    if c is None:
        rel.erro("a imagem não está no ar", "rode: make servir (seção 1.7)")
        return
    estado = c.get("State") or {}
    if c.get("Image") != img.get("Id") or not estado.get("Running"):
        rel.erro("o container mlops_servico não está rodando a imagem %s" % tag, "rode: make servir")
        return
    saude = (estado.get("Health") or {}).get("Status")
    if saude != "healthy":
        rel.erro("o Docker ainda não considera o mlops_servico saudável (%s)" % saude,
                 "espere alguns segundos e confira de novo; se continuar: make logs s=servico")
        return
    rel.ok("mlops_servico no ar com a imagem %s, saudável segundo o HEALTHCHECK" % tag)
    if c.get("Mounts"):
        rel.erro("o mlops_servico tem volumes montados: em produção, o que roda tem que estar dentro da imagem")

    url = os.getenv("SERVICO_URL", "http://servico:8000")
    try:
        info = requests.get(url + "/modelo", timeout=10).json()
    except Exception as e:          # noqa: BLE001
        rel.erro("a imagem não respondeu em %s/modelo" % url, str(e).splitlines()[0][:120])
        return
    if str(info.get("versao")) != meta["versao"] or info.get("sha256") != meta["sha256"]:
        rel.erro("/modelo diz versão %s; a exportada é a %s" % (info.get("versao"), meta["versao"]))
        return
    X, _ = dados()
    amostra = X.tail(25)
    pedidos = json.loads(amostra.to_json(orient="records", date_format="iso"))
    try:
        resposta = requests.post(url + "/predict", json={"pedidos": pedidos}, timeout=60)
        resposta.raise_for_status()
        corpo = resposta.json()
    except Exception as e:          # noqa: BLE001
        rel.erro("POST /predict na imagem falhou: %s" % str(e).splitlines()[0][:140])
        return
    da_api = np.array([x["probabilidade"] for x in corpo["resultados"]])
    local = mlflow.sklearn.load_model("models:/%s/%s" % (MODELO, meta["versao"])).predict_proba(amostra)[:, 1]
    t = meta["threshold"]
    if len(da_api) != len(local) or np.abs(da_api - local).max() > 1e-6:
        rel.erro("a probabilidade da imagem é diferente da do modelo do registry")
    elif [x["revisar"] for x in corpo["resultados"]] != [bool(p >= t) for p in da_api]:
        rel.erro("a decisão 'revisar' da imagem não segue o threshold da versão (%s)" % _f(t))
    else:
        rel.ok("/predict: 25 pedidos, a mesma probabilidade e a mesma decisão do registry (threshold %s)" % _f(t))
    ruim = requests.post(url + "/predict", json={"pedidos": [{"valor_total": "caro"}]}, timeout=10)
    if ruim.status_code != 422:
        rel.erro("um pedido inválido deveria ser recusado com 422, e voltou %d" % ruim.status_code)
    else:
        rel.ok("pedido inválido é recusado com 422: o contrato de entrada foi junto para a imagem")


# ------------------------------------------------------------------ geral
CONFERENCIAS = {1: _etapa_1}


def conferir(etapa=None):
    """Confere uma etapa (ou todas) e mostra o relatorio."""
    return conferiu(etapa, silencioso=False)


def conferiu(etapa=None, silencioso=True):
    """Confere e devolve True se estiver tudo certo (sem imprimir, por padrao)."""
    if etapa in (None, "", "todas"):
        return all([conferiu(n, silencioso) for n, _, _, ok in ETAPAS if ok])
    try:
        etapa = int(etapa)
        assert 1 <= etapa <= len(ETAPAS)
    except (ValueError, AssertionError):
        print("%s❌ Não conheço a etapa '%s'.%s Use um número de 1 a %d." % (R, etapa, F, len(ETAPAS)))
        return False
    nome = ETAPAS[etapa - 1][1]
    if not pronta(etapa):
        if not silencioso:
            print("\n%s🚧 A etapa %d (%s) ainda está em construção.%s\n" % (A, etapa, nome, F))
        return False
    rel = _Relatorio()
    try:
        CONFERENCIAS[etapa](rel, _cliente())
    except Exception as e:          # noqa: BLE001
        rel.erro("a conferência parou: %s" % (str(e).splitlines() or [repr(e)])[0][:140],
                 "os containers estão no ar? make status")
    if not silencioso:
        print()
        print("%sConferindo a etapa %d%s  %s(%s)%s" % (N, etapa, F, C, nome, F))
        print()
        print("\n".join(rel.linhas))
        print()
        if rel.pend:
            print("%s❌ %d pendência(s) na etapa %d.%s Corrija e confira de novo." % (R, len(rel.pend), etapa, F))
            print("   %sRoteiro: %s/README.md · Travou? `make gabarito e=%d` faz os passos por você.%s"
                  % (C, pasta(etapa), etapa, F))
        else:
            print("%s✅ Etapa %d concluída!%s" % (V, etapa, F))
        print()
    return not rel.pend


def main():
    return 0 if conferiu(sys.argv[1] if len(sys.argv) > 1 else "todas", silencioso=False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
