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
from liga.etapas import ETAPAS, EXTRAS, pasta, pronta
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
                 "a base é a liga-python da família e o pip instala só servico/requirements.txt (passos 1 e 2)")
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


def _producao():
    """(nome do container, url, comando para por no ar) da producao de agora."""
    p = _fato("producao") or {}
    if p.get("ativo"):
        return "mlops_%s" % p["ativo"], "http://proxy:80", "make deploy"
    return "mlops_servico", os.getenv("SERVICO_URL", "http://servico:8000"), "make servir"


def _no_ar(rel, meta, img, tag):
    import mlflow
    import numpy as np
    import requests
    from liga.dados import dados
    nome, url, comando = _producao()
    c = _fato("servico")
    if c is None:
        rel.erro("a imagem não está no ar", "rode: %s (seção 1.7)" % comando)
        return
    estado = c.get("State") or {}
    if c.get("Image") != img.get("Id") or not estado.get("Running"):
        rel.erro("o container %s não está rodando a imagem %s" % (nome, tag), "rode: %s" % comando)
        return
    saude = (estado.get("Health") or {}).get("Status")
    if saude != "healthy":
        rel.erro("o Docker ainda não considera o %s saudável (%s)" % (nome, saude),
                 "espere alguns segundos e confira de novo; se continuar: make logs s=%s" % nome.split("_")[1])
        return
    rel.ok("%s no ar com a imagem %s, saudável segundo o HEALTHCHECK" % (nome, tag))
    if c.get("Mounts"):
        rel.erro("o %s tem volumes montados: em produção, o que roda tem que estar dentro da imagem" % nome)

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


# ------------------------------------------------------------------ etapa 2
TESTES_DO_ALUNO = ("test_features.py", "test_modelo.py", "test_api.py")
_SILENCIOSO = False


def _assinatura():
    """O que, se mudar, muda o resultado dos mutantes: o codigo, os testes e o modelo exportado."""
    import glob
    h = hashlib.sha256()
    padroes = ("liga/*.py", "servico/*.py", "testes/*.py", "servico/modelo/modelo.json", "pyproject.toml")
    for caminho in sorted(c for p in padroes for c in glob.glob(os.path.join(RAIZ, p))):
        h.update(caminho.encode())
        with open(caminho, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()


def _mutantes():
    """O resultado dos mutantes. No placar (silencioso), reaproveita o ultimo, se nada mudou."""
    from liga import mutantes
    cache = os.path.join(RAIZ, ".fatos", "mutantes.json")
    assinatura = _assinatura()
    if _SILENCIOSO and os.path.exists(cache):
        with open(cache, encoding="utf-8") as fh:
            guardado = json.load(fh)
        if guardado.get("assinatura") == assinatura:
            return guardado["resultado"]
    r = mutantes.avaliar()
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, "w", encoding="utf-8") as fh:
        json.dump({"assinatura": assinatura, "resultado": r}, fh)
    return r


def _ultima_mudanca():
    import glob
    padroes = ("liga/*.py", "servico/*.py", "servico/Dockerfile", "servico/requirements.txt", "testes/*.py",
               "pyproject.toml")
    datas = [os.path.getmtime(c) for p in padroes for c in glob.glob(os.path.join(RAIZ, p))]
    return max(datas) if datas else 0


def _workflow(rel):
    import yaml
    caminho = os.path.join(RAIZ, ".github", "workflows", "ci.yml")
    if not os.path.exists(caminho):
        rel.erro("falta o arquivo .github/workflows/ci.yml", "você o escreve na seção 2.7 do roteiro")
        return
    try:
        with open(caminho, encoding="utf-8") as fh:
            wf = yaml.safe_load(fh) or {}
    except yaml.YAMLError as e:
        rel.erro("o .github/workflows/ci.yml não é um YAML válido", str(e).splitlines()[0][:140],
                 "confira a indentação: espaços, nunca tab")
        return
    gatilhos = wf.get("on", wf.get(True)) or {}       # no YAML, `on` sozinho vira True
    gatilhos = [gatilhos] if isinstance(gatilhos, str) else list(gatilhos)
    faltam = [g for g in ("push", "pull_request") if g not in gatilhos]
    if faltam:
        rel.erro("o workflow não roda em %s" % " nem em ".join(faltam), "a seção `on:` precisa de push e pull_request")
    passos = [p for job in (wf.get("jobs") or {}).values() if isinstance(job, dict)
              for p in (job.get("steps") or []) if isinstance(p, dict)]
    comandos = [str(p.get("run", "")) for p in passos]
    usa_checkout = any(str(p.get("uses", "")).startswith("actions/checkout") for p in passos)
    i_subir = next((i for i, c in enumerate(comandos) if "make subir" in c), None)
    i_ci = next((i for i, c in enumerate(comandos) if "make ci" in c), None)
    if not usa_checkout:
        rel.erro("o workflow não baixa o repositório (falta o passo actions/checkout)")
    if i_subir is None or i_ci is None or i_subir > i_ci:
        rel.erro("o workflow tem que rodar make subir e depois make ci",
                 "a máquina do GitHub começa vazia: sem o make subir, não há banco nem MLflow")
    if not faltam and usa_checkout and i_subir is not None and i_ci is not None and i_subir < i_ci:
        rel.ok("o workflow do GitHub Actions roda make subir e make ci a cada push e pull request")


def _etapa_2(rel, cliente):
    import subprocess
    faltam = [a for a in TESTES_DO_ALUNO if not os.path.exists(os.path.join(RAIZ, "testes", a))]
    if faltam:
        rel.erro("falta%s em testes/: %s" % ("m" if len(faltam) > 1 else "", ", ".join(faltam)),
                 "você os escreve nas seções 2.3 a 2.5 do roteiro")
        return
    if not os.path.exists(os.path.join(RAIZ, "servico", "modelo", "modelo.json")):
        rel.erro("servico/modelo está vazia: os testes do modelo não têm o que testar", "rode: make exportar")
        return
    r = _mutantes()
    codigo, n, saida = r["base"]
    if codigo != 0:
        rel.erro("os testes falham no código de verdade, sem nenhum defeito plantado",
                 *[linha for linha in saida.strip().splitlines()[-4:]], "rode: make testar")
        return
    rel.ok("%d testes passam no código de verdade" % n)
    for m in r["mutantes"]:
        if m["estado"] == "morto":
            rel.ok("defeito pego: %s (%s)" % (m["nome"], m["quem"]))
        elif m["estado"] == "sobreviveu":
            rel.erro("defeito que passou pelos testes: %s" % m["nome"],
                     "falta um teste em testes/%s que perceba isso (rode: make mutantes)" % m["pega"])
        else:
            rel.erro("o defeito '%s' quebrou os testes de um jeito inesperado" % m["nome"], m["quem"])
    ruff = subprocess.run(["ruff", "check", "--quiet"], cwd=RAIZ, capture_output=True, text=True)
    if ruff.returncode != 0:
        rel.erro("o ruff achou erros de código", *ruff.stdout.strip().splitlines()[:3], "rode: make ci")
    else:
        rel.ok("o ruff não acha erros de código")
    _workflow(rel)
    ci = _fato("ci")
    if ci is None:
        rel.erro("o make ci ainda não rodou", "rode: make ci (seção 2.6)")
    elif not ci.get("passou"):
        rel.erro("o último make ci parou no passo %s" % ci.get("passo"), "rode: make ci, e leia a mensagem")
    elif ci.get("quando", 0) + 1 < _ultima_mudanca():
        rel.erro("o código ou os testes mudaram depois do último make ci", "rode: make ci de novo")
    else:
        rel.ok("o último make ci passou, depois da última mudança no código e nos testes")


# ------------------------------------------------------------------ etapa 3
IMPRESSOES = ("git_commit", "codigo_sha256", "receita_sha256", "dados_sha256", "bibliotecas")


def _versoes_do_treino(cliente):
    """As versoes registradas pelo make treinar (run com a tag etapa=3), da mais nova para a mais velha."""
    vs = []
    for mv in cliente.search_model_versions("name = '%s'" % MODELO):
        try:
            if cliente.get_run(mv.run_id).data.tags.get("etapa") == "3":
                vs.append(mv)
        except Exception:                                # noqa: BLE001  (run apagado)
            pass
    return sorted(vs, key=lambda m: -int(m.version))


def _reproduz(versao, run_id):
    """Refaz a versao e compara as notas. No placar, reaproveita o ultimo resultado se nada mudou."""
    import mlflow
    import numpy as np
    from liga import receita as rc
    from liga import reproduzir as rp
    cache = os.path.join(RAIZ, ".fatos", "reproduzir.json")
    chave = [str(versao), run_id, rc.sha_do_codigo()]
    if _SILENCIOSO and os.path.exists(cache):
        with open(cache, encoding="utf-8") as fh:
            guardado = json.load(fh)
        if guardado.get("chave") == chave:
            return guardado["resultado"]
    receita = mlflow.artifacts.load_dict("runs:/%s/receita.yaml" % run_id)
    modelo, X, y = rp.refazer(receita)
    agora = rc.impressoes(X, y, receita)
    from liga.dados import dados_de_teste
    Xt, _ = dados_de_teste()
    registrada = mlflow.sklearn.load_model("models:/%s/%s" % (MODELO, versao)).predict_proba(Xt)[:, 1]
    r = {"diferenca": float(np.max(np.abs(registrada - modelo.predict_proba(Xt)[:, 1]))), "n": len(Xt),
         "semente": receita.get("semente"), "agora": {k: agora[k] for k in ("codigo_sha256", "dados_sha256")}}
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, "w", encoding="utf-8") as fh:
        json.dump({"chave": chave, "resultado": r}, fh)
    return r


def _etapa_3(rel, cliente):
    import math
    from liga import receita as rc
    try:
        receita = rc.ler()
        rel.ok("treino/params.yaml é uma receita válida (%s, semente %s, dados: %s)"
               % (receita["modelo"], receita["semente"], "+".join(receita["dados"]["particoes"])))
    except rc.ReceitaInvalida as e:
        rel.erro("a receita não está pronta: %s" % e, "seção 3.2 do roteiro")
        receita = None
    if not os.path.exists(os.path.join(RAIZ, "treino", "treinar.py")):
        rel.erro("falta o arquivo treino/treinar.py", "você o escreve na seção 3.3 do roteiro")
        return
    versoes = _versoes_do_treino(cliente)
    if not versoes:
        rel.erro("nenhuma versão foi registrada pelo make treinar", "rode: make treinar")
        return
    mv = versoes[0]
    run = cliente.get_run(mv.run_id)
    tags, params, metricas = run.data.tags, run.data.params, run.data.metrics
    faltam = [t for t in IMPRESSOES if not tags.get(t)]
    if faltam:
        rel.erro("o run da versão %s não guarda %s" % (mv.version, ", ".join(faltam)),
                 "o treinar.py tem que gravar rc.impressoes(X, y, receita) como tags (seção 3.3)")
        return
    rel.ok("o run da versão %s guarda de onde ela veio: commit %s, dados %s…, código %s…"
           % (mv.version, tags["git_commit"], tags["dados_sha256"][:8], tags["codigo_sha256"][:8]))
    if tags["git_commit"] in ("desconhecido", "sem-commit"):
        rel.aviso("o commit ficou como '%s': rode o treino pelo make treinar, que informa o commit"
                  % tags["git_commit"])
    try:
        import mlflow
        receita_run = mlflow.artifacts.load_dict("runs:/%s/receita.yaml" % mv.run_id)
    except Exception:                                    # noqa: BLE001
        rel.erro("o run da versão %s não tem a receita (receita.yaml)" % mv.version,
                 "falta o mlflow.log_dict(receita, \"receita.yaml\") no treinar.py")
        return
    if not {"modelo", "semente"} <= set(params):
        rel.erro("o run da versão %s não tem os parâmetros da receita" % mv.version,
                 "falta o mlflow.log_params(rc.achatar(receita)) no treinar.py")
    else:
        rel.ok("a receita está no run: em params (%d) e inteira, em receita.yaml" % len(params))
    t = mv.tags.get("threshold")
    if "cv_ap" not in metricas or t is None or not math.isclose(float(t), metricas.get("threshold", -1)):
        rel.erro("a versão %s não tem as medidas e o threshold que o treino calculou" % mv.version,
                 "o treinar.py grava cv_ap e threshold em métricas, e o threshold como tag da versão")
    else:
        rel.ok("medidas no run (AP %s na validação) e o threshold %s na versão"
               % (_f(metricas["cv_ap"]), _f(float(t))))
    alias = receita_run.get("alias", "candidato")
    try:
        apontada = cliente.get_model_version_by_alias(MODELO, alias).version
    except Exception:                                    # noqa: BLE001
        apontada = None
    if apontada != mv.version:
        rel.erro("@%s não aponta para a versão %s, a do último make treinar" % (alias, mv.version),
                 "o treinar.py termina com set_registered_model_alias(MODELO, receita['alias'], versao)")
    else:
        rel.ok("@%s aponta para a versão %s" % (alias, mv.version))
    r = _reproduz(mv.version, mv.run_id)
    if r["diferenca"] <= 1e-12:
        rel.ok("refeita do zero com a receita do run, a versão %s dá as mesmas notas (%d pedidos do teste)"
               % (mv.version, r["n"]))
    else:
        motivo = ("a receita não tem semente" if r["semente"] is None else
                  "mudou desde o treino: " + ", ".join(n for k, n in (("dados_sha256", "os dados"),
                                                                      ("codigo_sha256", "o código"))
                                                       if r["agora"][k] != tags[k]) or "?")
        rel.erro("refeita com a mesma receita, a versão %s dá notas diferentes (até %s)"
                 % (mv.version, _f(r["diferenca"])), motivo, "veja: make reproduzir v=%s" % mv.version)
    def _referencia(r):
        return (r.get("threshold") or {}).get("referencia", "validacao")
    # so avisa se o run parece ter vindo do params.yaml (a etapa 8 treina com outra receita, de mesmo alias)
    if (receita is not None and receita_run.get("alias") == receita["alias"]
            and _referencia(receita_run) == _referencia(receita)
            and rc.sha_da_receita(receita) != tags["receita_sha256"]):
        rel.aviso("o treino/params.yaml mudou depois da versão %s: o próximo make treinar registra outra versão"
                  % mv.version)


# ------------------------------------------------------------------ etapa 4
def _casos_do_portao(r):
    """Candidatos inventados, cada um com um defeito so, a partir das SUAS regras."""
    ap = min(0.99, r["ap_minimo"] + (1 - r["ap_minimo"]) / 2)
    bom = {"ap": ap, "ap_campeao": ap, "fila": r["fila_maxima"] / 2, "latencia_p95_ms": r["latencia_p95_ms"] / 2,
           "tamanho_mb": r["tamanho_maximo_mb"] / 2, "tem_receita": True}
    return [
        ("um candidato bom", bom, False),
        ("um empate com o campeão", {**bom, "ap_campeao": ap + r["perda_maxima_de_ap"] / 2}, False),
        ("AP abaixo do mínimo", {**bom, "ap": r["ap_minimo"] - 0.01, "ap_campeao": r["ap_minimo"] - 0.01}, True),
        ("perde AP para o campeão", {**bom, "ap": ap - r["perda_maxima_de_ap"] - 0.01}, True),
        ("fila acima do máximo", {**bom, "fila": r["fila_maxima"] + 0.01}, True),
        ("lento demais", {**bom, "latencia_p95_ms": r["latencia_p95_ms"] * 1.5}, True),
        ("grande demais", {**bom, "tamanho_mb": r["tamanho_maximo_mb"] * 1.5}, True),
        ("sem receita", {**bom, "tem_receita": False}, True),
    ]


def _etapa_4(rel, cliente):
    import requests
    from liga import portao
    try:
        regras = portao.ler_regras()
    except portao.PortaoInvalido as e:
        rel.erro(str(e))
        return
    if not regras["exige_receita"]:
        rel.erro("exige_receita: false deixa entrar uma versão que ninguém consegue refazer", "use: exige_receita: true")
    else:
        rel.ok("treino/portao.yaml: AP ≥ %s, perda ≤ %s, fila ≤ %.0f%%, p95 ≤ %s ms, ≤ %s MB, com receita"
               % (_f(regras["ap_minimo"], 2), _f(regras["perda_maxima_de_ap"], 2), 100 * regras["fila_maxima"],
                  regras["latencia_p95_ms"], regras["tamanho_maximo_mb"]))
    try:
        decidir = portao._decidir()
    except Exception as e:                               # noqa: BLE001
        rel.erro("o treino/portao.py não carrega: %s" % e, "seção 4.3 do roteiro")
        return
    errados = []
    for nome, medidas, barra in _casos_do_portao(regras):
        try:
            motivos = list(decidir(dict(medidas), dict(regras)) or [])
        except Exception as e:                           # noqa: BLE001
            errados.append("%s: o decidir quebrou (%s: %s)" % (nome, type(e).__name__, e))
            continue
        if barra and not motivos:
            errados.append("%s: passou, e devia ser barrado" % nome)
        elif not barra and motivos:
            errados.append("%s: barrado (%s), e devia passar" % (nome, motivos[0]))
    if errados:
        rel.erro("o decidir errou %d de %d candidatos inventados" % (len(errados), len(_casos_do_portao(regras))),
                 *errados[:4])
    else:
        rel.ok("o decidir acerta os %d candidatos inventados (1 defeito em cada)" % len(_casos_do_portao(regras)))
    versoes = cliente.search_model_versions("name = '%s'" % MODELO)
    barradas = sorted((m for m in versoes if m.tags.get("portao") == "barrado"), key=lambda m: -int(m.version))
    if not barradas:
        rel.erro("o portão ainda não barrou nenhum candidato", "seção 4.5: treine o candidato ruim e rode make portao")
    else:
        rel.ok("o portão barrou a versão %s: %s" % (barradas[0].version,
                                                   barradas[0].tags.get("portao_motivos", "").split(";")[0]))
    try:
        camp = cliente.get_model_version_by_alias(MODELO, "champion")
    except Exception:                                    # noqa: BLE001
        rel.erro("não há @champion no registry")
        return
    promovidas = [m for m in versoes if m.tags.get("promovido_em")]
    if camp.tags.get("portao") != "aprovado" and camp.tags.get("voltou_em") and promovidas:
        rel.ok("a versão %s passou pelo portão e foi promovida; o @champion (versão %s) voltou por rollback"
               % (max(promovidas, key=lambda m: m.tags["promovido_em"]).version, camp.version))
    elif camp.tags.get("portao") != "aprovado":
        if camp.tags.get("origem", "").startswith("jornada_dados_ml"):
            rel.erro("nenhum candidato foi promovido ainda: o @champion é a versão %s, a de jornada_dados_ml"
                     % camp.version, "seção 4.6: make treinar, make portao e make promover")
        else:
            rel.erro("o @champion (versão %s) não passou pelo portão" % camp.version,
                     "alguém moveu o alias à mão? Volte com: make treinar, make portao e make promover")
        return
    else:
        try:
            anterior = cliente.get_model_version_by_alias(MODELO, "anterior").version
        except Exception:                                # noqa: BLE001
            anterior = None
        if anterior is None:
            rel.erro("falta o alias @anterior", "o make promover guarda nele o campeão que sai")
        else:
            rel.ok("a versão %s passou pelo portão e é o @champion; a %s ficou como @anterior"
                   % (camp.version, anterior))
    _, url, comando = _producao()
    try:
        no_ar = str(requests.get(url + "/modelo", timeout=10).json().get("versao"))
    except Exception:                                    # noqa: BLE001
        no_ar = None
    if no_ar != camp.version:
        rel.erro("o serviço está com a versão %s, e o @champion é a %s" % (no_ar, camp.version),
                 "o make promover termina pondo a versão nova no ar (%s)" % comando)
    else:
        rel.ok("o serviço (porta %s) está com o @champion, a versão %s" % (os.getenv("PORTA_SERVICO", "8200"), no_ar))


# ------------------------------------------------------------------ etapa 5
def _etapa_5(rel, cliente):
    import requests
    deploy = os.path.join(RAIZ, "producao", "deploy.sh")
    if not os.path.exists(deploy):
        rel.erro("falta o arquivo producao/deploy.sh", "você o escreve na seção 5.3 do roteiro")
        return
    p = _fato("producao") or {}
    if not p.get("ativo") or not p.get("proxy"):
        rel.erro("a produção ainda não está atrás do proxy" if not p.get("ativo") else "o proxy (mlops_proxy) está parado",
                 "rode: make deploy (seção 5.4)" if not p.get("ativo") else "rode: make producao")
        return
    try:
        camp = cliente.get_model_version_by_alias(MODELO, "champion").version
    except Exception:                                    # noqa: BLE001
        rel.erro("não há @champion no registry")
        return
    ativo, outro = p["ativo"], "verde" if p["ativo"] == "azul" else "azul"
    c = _fato("servico") or {}
    saude = ((c.get("State") or {}).get("Health") or {}).get("Status")
    if p.get(ativo) != camp or saude != "healthy":
        rel.erro("o slot %s recebe os pedidos com a versão %s (%s), e o @champion é a %s"
                 % (ativo, p.get(ativo) or "?", saude or "parado", camp), "rode: make deploy")
    else:
        rel.ok("o proxy manda os pedidos para o slot %s, com o @champion (versão %s), saudável" % (ativo, camp))
    try:
        no_ar = str(requests.get("http://proxy:80/modelo", timeout=10).json().get("versao"))
    except Exception as e:                               # noqa: BLE001
        no_ar = "erro: %s" % str(e).splitlines()[0][:80]
    if no_ar != camp:
        rel.erro("pela porta %s, /modelo responde %s" % (os.getenv("PORTA_SERVICO", "8200"), no_ar))
    else:
        rel.ok("pela porta %s (o proxy), /modelo responde a versão %s" % (os.getenv("PORTA_SERVICO", "8200"), no_ar))
    if p.get(outro):
        rel.ok("o slot %s continua ligado com a versão %s: o rollback é instantâneo" % (outro, p[outro]))
    else:
        rel.aviso("o slot %s está desligado: um rollback agora teria que subir um container" % outro)
    e = _fato("ensaio")
    if e is None:
        rel.erro("o ensaio ainda não rodou", "rode: make ensaio (seção 5.5)")
        return
    if e.get("deploy_sha256") != hashlib.sha256(open(deploy, "rb").read()).hexdigest():
        rel.erro("o producao/deploy.sh mudou depois do último ensaio", "rode: make ensaio de novo")
        return
    trocas_ruins = [k for k, v in e.get("trocas", {}).items() if v != 0]
    if trocas_ruins:
        rel.erro("no último ensaio, falhou: %s" % ", ".join(trocas_ruins), "rode: make ensaio, e leia a mensagem")
    elif e.get("pedidos", 0) < 100 or len(e.get("versoes", [])) < 3:
        rel.erro("o último ensaio não trocou a versão no ar (versões que responderam: %s)"
                 % " → ".join(map(str, e.get("versoes", []))), "rode: make ensaio")
    elif e.get("falhas"):
        rel.erro("no último ensaio, %d de %d pedidos falharam durante a troca" % (e["falhas"], e["pedidos"]),
                 "tipos: %s" % e.get("tipos_de_falha"), "o deploy.sh só vira o tráfego depois do slot novo saudável?")
    else:
        ing = _fato("ensaio_ingenuo")
        rel.ok("ensaio: %d pedidos, %s, e nenhum falhou%s"
               % (e["pedidos"], " → ".join(map(str, e["versoes"])),
                  " (a troca da etapa 4 perdeu %d)" % ing["falhas"] if ing and ing.get("falhas") else ""))


# ------------------------------------------------------------------ etapa 6
def _ab_inventado(caso):
    """Experimentos inventados para testar o treino/ab.py."""
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(7)
    linhas = []
    if caso == "agrupado":                       # poucos clientes, muitos pedidos cada: tudo anda junto
        for g in ("campeao", "desafiante"):
            for c in range(30):
                fraudador = rng.random() < 0.2
                for _ in range(40):
                    linhas.append((g, "%s%d" % (g, c), bool(fraudador and rng.random() < 0.8), int(fraudador)))
        return pd.DataFrame(linhas, columns=["grupo", "cliente", "revisar", "fraude"])
    for c in range(3000):
        fraude = int(rng.random() < 0.07)
        pega_c = bool(fraude and rng.random() < 0.5)
        linhas.append(("campeao", "c%d" % c, pega_c, fraude))
        if caso == "igual":                      # o mesmo experimento dos dois lados
            linhas.append(("desafiante", "d%d" % c, pega_c, fraude))
        else:                                    # o desafiante pega quase todas
            linhas.append(("desafiante", "d%d" % c, bool(fraude and rng.random() < 0.95), fraude))
    return pd.DataFrame(linhas, columns=["grupo", "cliente", "revisar", "fraude"])


def _largura_por_pedido(df):
    import numpy as np
    rng = np.random.default_rng(0)
    p = (df["revisar"] & df["fraude"].astype(bool)).astype(int).to_numpy()
    c, d = p[df["grupo"].to_numpy() == "campeao"], p[df["grupo"].to_numpy() == "desafiante"]
    difs = [100 * (d[rng.integers(0, len(d), len(d))].mean() - c[rng.integers(0, len(c), len(c))].mean())
            for _ in range(1000)]
    baixo, alto = np.percentile(difs, [2.5, 97.5])
    return alto - baixo


def _etapa_6(rel, cliente):
    from liga import receita as rc
    try:
        receita = rc.ler("treino/desafiante.yaml")
    except rc.ReceitaInvalida as e:
        rel.erro("treino/desafiante.yaml: %s" % str(e).replace("treino/params.yaml", "a receita"), "seção 6.1 do roteiro")
        return
    if receita["alias"] != "challenger":
        rel.erro("a receita do desafiante tem que terminar com alias: challenger",
                 "com alias: %s, o make treinar moveria o @%s" % (receita["alias"], receita["alias"]))
        return
    try:
        mv = cliente.get_model_version_by_alias(MODELO, "challenger")
        tags = cliente.get_run(mv.run_id).data.tags
    except Exception:                                    # noqa: BLE001
        mv, tags = None, {}
    if mv is None or tags.get("receita_sha256") != rc.sha_da_receita(receita):
        rel.erro("o @challenger não é a versão treinada com o treino/desafiante.yaml de agora",
                 "rode: make treinar receita=treino/desafiante.yaml")
    else:
        rel.ok("o @challenger é a versão %s, do make treinar com treino/desafiante.yaml (%s)"
               % (mv.version, receita["modelo"]))
    if not os.path.exists(os.path.join(RAIZ, "treino", "ab.py")):
        rel.erro("falta o arquivo treino/ab.py", "você o escreve na seção 6.5 do roteiro")
        return
    try:
        from treino.ab import diferenca_com_ic
        o, b, a = diferenca_com_ic(_ab_inventado("igual"))
        o2, b2, a2 = diferenca_com_ic(_ab_inventado("melhor"))
        agrupado = _ab_inventado("agrupado")
        o3, b3, a3 = diferenca_com_ic(agrupado)
    except Exception as e:                               # noqa: BLE001
        rel.erro("o treino/ab.py quebrou com um experimento inventado: %s: %s" % (type(e).__name__, e))
        return
    erros = []
    if not (b <= o <= a and b <= 0 <= a and abs(o) < 1e-9):
        erros.append("dois grupos iguais: deu %.2f (%.2f a %.2f); o certo é 0, com o 0 dentro do intervalo" % (o, b, a))
    if not b2 > 0:
        erros.append("o desafiante pega quase o dobro: o intervalo (%.2f a %.2f) devia ficar todo acima de 0" % (b2, a2))
    if (a3 - b3) < 2.5 * _largura_por_pedido(agrupado):
        erros.append("30 clientes com 40 pedidos cada: o intervalo (largura %.1f) está estreito demais. "
                     "O bootstrap sorteia pedidos, e não clientes?" % (a3 - b3))
    if erros:
        rel.erro("o treino/ab.py errou %d de 3 experimentos inventados" % len(erros), *erros)
    else:
        rel.ok("o treino/ab.py acerta os 3 experimentos inventados (igual, melhor e clientes agrupados)")

    s = _fato("trafego_sombra")
    sombra = os.path.join(RAIZ, ".fatos", "sombra.jsonl")
    if s is None or not os.path.exists(sombra):
        rel.erro("a sombra ainda não rodou", "seção 6.2: make experimento modo=sombra e make trafego")
    else:
        ok = [r for r in s["registros"] if r["status"] == 200]
        viram = sum(1 for r in ok if str(r.get("versao")) == str(s["desafiante"]))
        with open(sombra, encoding="utf-8") as fh:
            pontuados = len({json.loads(x)["id_pedido"] for x in fh if x.strip()})
        if viram:
            rel.erro("na sombra, %d clientes receberam a resposta do desafiante" % viram)
        elif pontuados < 0.99 * len(ok) or len(ok) < 1400:
            rel.erro("a sombra pontuou %d de %d pedidos" % (pontuados, len(ok)), "rode de novo: make trafego")
        else:
            rel.ok("sombra: a versão %s pontuou %d de %d pedidos, e nenhum cliente viu a resposta dela"
                   % (s["desafiante"], pontuados, len(ok)))
    c = _fato("trafego_canary")
    if c is None:
        rel.erro("o canary ainda não rodou", "seção 6.4: make experimento modo=canary e make trafego")
    else:
        ok = [r for r in c["registros"] if r["status"] == 200]
        grupos = {}
        for r in ok:
            grupos.setdefault(r["cliente"], set()).add(str(r["versao"]) == str(c["desafiante"]))
        dois = sum(len(g) > 1 for g in grupos.values())
        fracao = sum(True in g for g in grupos.values()) / max(len(grupos), 1)
        p = (c.get("p") or 10) / 100
        if dois:
            rel.erro("no canary, %d clientes foram atendidos pelos dois modelos" % dois,
                     "o sorteio tem que ser pelo cliente (X-Cliente), sempre o mesmo grupo")
        elif not p / 2 <= fracao <= 2 * p:
            rel.erro("no canary, %.0f%% dos clientes foram para o desafiante (o combinado era %.0f%%)"
                     % (100 * fracao, 100 * p))
        else:
            rel.ok("canary: %s%% dos clientes (combinado: %.0f%%) foram para o desafiante, e nenhum trocou de grupo"
                   % (_f(100 * fracao, 1), 100 * p))
    an = _fato("analise")
    if an is None or not an.get("canary") or not an.get("sombra"):
        rel.erro("falta a análise da sombra e do canary", "rode: make analise (seção 6.6)")
    elif (an["quando"] + 1 < max((c or {}).get("quando", 0), (s or {}).get("quando", 0))
          or an.get("ab_sha256") != hashlib.sha256(open(os.path.join(RAIZ, "treino", "ab.py"), "rb").read()).hexdigest()):
        rel.erro("o tráfego ou o treino/ab.py mudaram depois da última análise", "rode: make analise")
    else:
        sa, ca = an["sombra"], an["canary"]
        rel.ok("análise: a sombra diz %s (%s por 100); o canary, %s (IC %s a %s)"
               % (sa["veredito"].split(":")[0], _f(sa["diferenca"], 2), ca["veredito"].split(":")[0],
                  _f(ca["ic"][0], 2), _f(ca["ic"][1], 2)))
    if os.path.exists(os.path.join(RAIZ, "producao", "nginx", "experimento.modo")):
        rel.aviso("o experimento continua ligado: no fim, make experimento modo=nenhum")


# ------------------------------------------------------------------ etapa 7
def _prometheus(caminho, **params):
    import requests
    r = requests.get("http://prometheus:9090" + caminho, params=params, timeout=10)
    r.raise_for_status()
    return r.json()["data"]


def _etapa_7(rel, cliente):
    import requests
    alertas = os.path.join(RAIZ, "observabilidade", "alertas.yml")
    if not os.path.exists(alertas):
        rel.erro("falta o arquivo observabilidade/alertas.yml", "você o escreve na seção 7.4 do roteiro")
        return
    try:
        grupos = _prometheus("/api/v1/rules")["groups"]
    except Exception:                                    # noqa: BLE001
        rel.erro("o Prometheus não está no ar", "rode: make observar")
        return
    regras = [r for g in grupos for r in g["rules"] if r.get("type") == "alerting"]
    if not regras:
        rel.erro("o Prometheus não carregou nenhuma regra de alerta",
                 "rode: make observar (ele lê o observabilidade/alertas.yml de novo e mostra o erro, se houver)")
        return
    import re
    nomes = {t: None for t in ("fila", "queda", "latencia")}
    for r in regras:
        q = r["query"]
        if "antifraude_predicoes_total" in q and "revisar" in q:
            nomes["fila"] = r["name"]
        elif "antifraude_latencia_segundos" in q:
            nomes["latencia"] = r["name"]
        elif re.search(r"\bup\b", q):
            nomes["queda"] = r["name"]
    faltam = [{"fila": "a fila de revisão", "queda": "um slot fora do ar", "latencia": "a latência"}[t]
              for t, n in nomes.items() if n is None]
    if faltam:
        rel.erro("falta regra de alerta para: %s" % ", ".join(faltam), "compare o observabilidade/alertas.yml com o roteiro")
    else:
        rel.ok("o Prometheus carregou as suas regras: %s" % ", ".join(nomes.values()))
    alvos = _prometheus("/api/v1/targets")["activeTargets"]
    p = _fato("producao") or {}
    ativo = [a for a in alvos if a["labels"].get("slot") == p.get("ativo")]
    if not ativo or ativo[0]["health"] != "up":
        rel.erro("o Prometheus não consegue ler o /metrics do slot ativo (%s)" % p.get("ativo"),
                 (ativo[0].get("lastError") if ativo else "") or "a imagem é de antes da etapa 7? make imagem e make deploy")
    else:
        try:
            total = float(_prometheus("/api/v1/query", query="sum(antifraude_predicoes_total)")["result"][0]["value"][1])
        except (IndexError, KeyError, ValueError):
            total = 0
        rel.ok("o Prometheus lê o /metrics dos slots (%s) e já contou %d pedidos pontuados"
               % (", ".join("%s %s" % (a["labels"]["slot"], "✓" if a["health"] == "up" else "fora") for a in alvos),
                  total))
    try:
        painel = requests.get("http://grafana:3000/api/dashboards/uid/antifraude", timeout=10)
        ok_painel = painel.status_code == 200
    except Exception:                                    # noqa: BLE001
        ok_painel = False
    if not ok_painel:
        rel.erro("o Grafana não está no ar, ou sem o painel do antifraude", "rode: make observar")
    else:
        rel.ok("o Grafana está no ar, com o painel 'Antifraude em produção' (porta %s)" % os.getenv("PORTA_GRAFANA", "3100"))
    for tipo, nome in (("fila", "da fila de revisão"), ("queda", "do slot fora do ar")):
        f = _fato("incidente_%s" % tipo)
        if f is None:
            rel.erro("o simulado %s ainda não rodou" % nome, "rode: make incidente tipo=%s" % tipo)
        elif f.get("regras_sha256") != hashlib.sha256(open(alertas, "rb").read()).hexdigest():
            rel.erro("o observabilidade/alertas.yml mudou depois do simulado %s" % nome,
                     "rode: make observar e make incidente tipo=%s" % tipo)
        elif not f.get("disparou"):
            rel.erro("no simulado %s, o alerta %s não disparou" % (nome, f.get("alerta") or "(nenhum)"),
                     "confira a expressão e o for da regra; rode: make incidente tipo=%s" % tipo)
        else:
            rel.ok("simulado %s: %s disparou em %s s" % (nome, f["alerta"], _f(f["segundos"], 0)))


# ------------------------------------------------------------------ etapa 8
def _casos_do_vigia(regras):
    """Semanas inventadas: o que o SEU decidir e o SEU avisos tem que responder."""
    from liga.contrato import BOOLEANAS, CATEGORICAS, NUMERICAS
    meio = (regras["fila_minima"] + regras["fila_maxima"]) / 2
    calmo = {c: 0.01 for c in NUMERICAS + BOOLEANAS + CATEGORICAS}
    ignorada = (regras["ignorar"] or ["qtd_pedidos_total"])[0]
    livre = next(c for c in NUMERICAS if c not in regras["ignorar"])
    base = {"semana": "inventada", "pedidos": 186, "versao": "1", "psi_nota": 0.01}
    return [
        ("uma semana calma", {**base, "fila": meio, "psi": calmo}, False, []),
        ("a fila acima do máximo", {**base, "fila": regras["fila_maxima"] + 0.05, "psi": calmo}, True, []),
        ("a fila abaixo do mínimo", {**base, "fila": regras["fila_minima"] / 2, "psi": calmo},
         regras["fila_minima"] > 0, []),
        ("só uma coluna do calendário mudou", {**base, "fila": meio, "psi": {**calmo, ignorada: 3.0}}, False, []),
        ("%s mudou, mas a fila está normal" % livre, {**base, "fila": meio, "psi": {**calmo, livre: 3.0}}, False,
         [livre]),
    ]


def _etapa_8(rel, cliente):
    import importlib
    from liga import vigia
    try:
        regras = vigia.ler_regras()
    except vigia.VigiaInvalido as e:
        rel.erro(str(e))
        return
    rel.ok("treino/vigia.yaml: fila entre %s%% e %s%%, PSI máximo %s, %d colunas do calendário ignoradas"
           % (_f(100 * regras["fila_minima"], 0), _f(100 * regras["fila_maxima"], 0), _f(regras["psi_maximo"], 2),
              len(regras["ignorar"])))
    if not os.path.exists(os.path.join(RAIZ, "treino", "vigia.py")):
        rel.erro("falta o arquivo treino/vigia.py", "você o escreve na seção 8.3 do roteiro")
        return
    try:
        modulo = importlib.reload(importlib.import_module("treino.vigia"))
        errados = []
        for nome, r, agir, devem_avisar in _casos_do_vigia(regras):
            motivos = list(modulo.decidir(dict(r), dict(regras)) or [])
            avisos = " ".join(modulo.avisos(dict(r), dict(regras)) or [])
            if bool(motivos) != agir:
                errados.append("%s: o decidir %s" % (nome, "mandou agir" if motivos else "não mandou agir"))
            for c in devem_avisar:
                if c not in avisos:
                    errados.append("%s: o avisos não falou de %s" % (nome, c))
            if not devem_avisar and avisos:
                errados.append("%s: o avisos devia ficar quieto (%s)" % (nome, avisos))
    except Exception as e:                               # noqa: BLE001
        rel.erro("o treino/vigia.py quebrou com uma semana inventada: %s: %s" % (type(e).__name__, e))
        return
    if errados:
        rel.erro("o treino/vigia.py errou %d de 5 semanas inventadas" % len(errados), *errados)
    else:
        rel.ok("o treino/vigia.py acerta as 5 semanas inventadas (age pela fila; a coluna que mudou vira aviso)")
    with open(os.path.join(RAIZ, "treino", "treinar.py"), encoding="utf-8") as fh:
        if "corte_da_semana" not in fh.read():
            rel.erro("o treino/treinar.py ainda não tira o corte da semana", "faça a seção 8.5 do roteiro")
    historico = os.path.join(RAIZ, ".fatos", "vigia.json")
    linhas = json.load(open(historico, encoding="utf-8")) if os.path.exists(historico) else []
    # so contam os vigias depois do ultimo que rodou com outras regras: um vigia
    # de outras regras pode ter mudado o @champion no meio do caminho
    atual = vigia.sha_das_regras()
    outro = max((i for i, x in enumerate(linhas) if x.get("regras_sha256") != atual), default=-1)
    linhas = linhas[outro + 1:]
    if not linhas:
        rel.erro("o vigia ainda não rodou com as regras de agora",
                 "rode: make semana tipo=normal e make vigiar (seção 8.4)")
        return
    def _depois(i, semana, agiu):
        """A primeira entrada depois da i, da semana dada, que agiu (e promoveu) ou nao."""
        for k in range(i + 1, len(linhas)):
            x = linhas[k]
            if x["relatorio"]["semana"] != semana:
                continue
            if agiu and x["motivos"] and (x.get("acao") or {}).get("promoveu"):
                return k
            if not agiu and not x["motivos"]:
                return k
        return None

    normal = [x for x in linhas if x["relatorio"]["semana"] == "normal" and not x["motivos"]]
    if not normal:
        rel.erro("falta o vigia de uma semana normal que não dispara nada",
                 "rode: make semana tipo=normal e make vigiar (seção 8.4)")
    else:
        rel.ok("semana normal: fila de %s%%, nada a fazer" % _f(100 * normal[0]["relatorio"]["fila"], 1))
    g = _depois(-1, "promocao", True)
    if g is None:
        barrado = [x for x in linhas if (x.get("acao") or {}).get("portao") == "barrado"]
        rel.erro("falta a semana da promoção disparar o gatilho até o fim (treinar, portão e promover)",
                 "o portão barrou o retreino: veja a saída do make vigiar" if barrado
                 else "rode: make semana tipo=promocao e make vigiar (seção 8.6)")
        return
    versao = str(linhas[g]["acao"]["treinou"])
    rel.ok("semana da promoção: fila de %s%%; o gatilho treinou a versão %s, o portão aprovou e ela foi promovida"
           % (_f(100 * linhas[g]["relatorio"]["fila"], 1), versao))
    versoes = [versao]
    passos = [("promocao", False, "a mesma semana com a versão %s", "rode: make semana tipo=promocao e make vigiar (seção 8.7)"),
              ("normal", True, "a promoção acabou", "rode: make semana tipo=normal e make vigiar (seção 8.8)"),
              ("normal", False, "a semana normal com a versão %s", "rode: make semana tipo=normal e make vigiar (seção 8.9)")]
    for semana, agiu, nome, dica in passos:
        k = _depois(g, semana, agiu)
        if k is None:
            rel.erro("falta: %s" % (nome % versoes[-1] if "%s" in nome else nome), dica)
            return
        x = linhas[k]
        if agiu:
            versoes.append(str(x["acao"]["treinou"]))
            rel.ok("%s: fila de %s%% na semana normal; o gatilho voltou o corte na versão %s"
                   % (nome, _f(100 * x["relatorio"]["fila"], 1), versoes[-1]))
        elif versoes[-1] not in x["relatorio"]["versao"].split(","):
            rel.erro("%s: a semana foi respondida pela versão %s" % (nome % versoes[-1], x["relatorio"]["versao"]),
                     dica)
            return
        else:
            rel.ok("%s: fila de %s%%, nada a fazer" % (nome % versoes[-1], _f(100 * x["relatorio"]["fila"], 1)))
        g = k
    sem_corte = []
    for v in versoes:
        try:
            run = cliente.get_run(cliente.get_model_version(MODELO, v).run_id)
        except Exception:                                # noqa: BLE001
            rel.erro("a versão %s sumiu do Model Registry" % v)
            return
        if run.data.params.get("threshold.referencia") != "semana" or not run.data.tags.get("semana_sha256"):
            sem_corte.append(v)
    if sem_corte:
        rel.erro("a versão %s não tirou o corte da semana" % ", ".join(sem_corte),
                 "o treino/retreino.yaml tem threshold.referencia: semana?")
    else:
        rel.ok("as versões %s guardam de que semana saiu o corte (tag semana_sha256 no run)" % " e ".join(versoes))
    exp = cliente.get_experiment_by_name("vigia")
    n = len(cliente.search_runs([exp.experiment_id], max_results=500)) if exp else 0
    if n == 0:
        rel.erro("o MLflow não tem nenhum run do vigia", "rode: make vigiar")
    else:
        rel.ok("o MLflow guarda %d vigias (experimento vigia): o que cada um viu e decidiu" % n)


# ------------------------------------------------------------------ etapa 9
def _etapa_9(rel, cliente):
    import importlib
    from liga import auditoria, model_card
    # 1. a trilha
    try:
        t = auditoria.trilha()
    except Exception as e:                               # noqa: BLE001
        rel.erro("a trilha de auditoria não abriu: %s" % e)
        return
    fora = auditoria.divergencias(cliente)
    if fora:
        rel.erro("a trilha não explica %s" % ", ".join("%s (MLflow: %s, trilha: %s)"
                                                       % (auditoria._rotulo(a), m or "-", x or "-")
                                                       for a, m, x in fora),
                 "rode: make auditoria (e desfaça a troca, ou make assumir alias=... motivo=\"...\")")
    else:
        camp = auditoria._ultimo(t, "champion")
        if camp is None or camp["quem"] == "desconhecido":
            rel.erro("a última troca do @champion não diz quem foi",
                     "os comandos da jornada mandam o seu nome (git config user.name): rode pelo make")
        else:
            rel.ok("a trilha explica os aliases de agora: o @champion é a %s desde %s, por %s (%s)"
                   % (camp["para"], camp["quando"].strftime("%d/%m %H:%M"), camp["quem"], camp["motivo"]))
    from sqlalchemy import text
    from liga.banco import motor
    with motor().connect() as con:
        tx = con.begin()
        try:
            con.execute(text("DELETE FROM governanca.trilha"))
            aceitou = True
        except Exception:                                # noqa: BLE001
            aceitou = False
        finally:
            tx.rollback()
    if aceitou:
        rel.erro("a trilha aceitou um DELETE (desfeito)", "o make auditoria recria a proteção")
    else:
        rel.ok("a trilha só aceita INSERT: o banco recusou o DELETE (%d trocas anotadas)" % len(t))
    # 2. a ficha e o model card
    try:
        ficha = model_card.ler_ficha()
    except model_card.FichaInvalida as e:
        rel.erro(str(e))
        return
    rel.ok("governanca/ficha.yaml: dono, base legal, %d dados pessoais, retenção de %d dias"
           % (len(ficha["dados_pessoais"]), ficha["retencao_dias"]))
    try:
        mv = cliente.get_model_version_by_alias(MODELO, "champion")
    except Exception:                                    # noqa: BLE001
        mv = None
    card = model_card.DESTINO
    if mv is None or not os.path.exists(card):
        rel.erro("falta o model card do @champion", "rode: make model-card (seção 9.5)")
    else:
        with open(card, encoding="utf-8") as fh:
            primeira = fh.readline()
        camp = auditoria._ultimo(t, "champion")
        mudou = max(os.path.getmtime(os.path.join(RAIZ, "governanca", "ficha.yaml")),
                    camp["quando"].timestamp() if camp is not None else 0)
        if "versão %s" % mv.version not in primeira:
            rel.erro("o model card é de outra versão (%s); o @champion é a %s" % (primeira.strip(), mv.version),
                     "rode: make model-card")
        elif os.path.getmtime(card) < mudou:
            rel.erro("a ficha ou o @champion mudaram depois do model card", "rode: make model-card")
        elif not mv.tags.get("model_card_em"):
            rel.erro("o model card não foi para o MLflow", "rode: make model-card")
        else:
            rel.ok("model card da versão %s (@champion), gerado do registry, em governanca/model_card.md e no run"
                   % mv.version)
    # 3. o pseudonimo e a varredura
    if not os.path.exists(os.path.join(RAIZ, "governanca", "privacidade.py")):
        rel.erro("falta o arquivo governanca/privacidade.py", "você o escreve na seção 9.7 do roteiro")
        return
    try:
        modulo = importlib.reload(importlib.import_module("governanca.privacidade"))
        a, a2 = modulo.pseudonimo("12345", "segredo-1"), modulo.pseudonimo("12345", "segredo-1")
        b, c = modulo.pseudonimo("12345", "segredo-2"), modulo.pseudonimo("12346", "segredo-1")
    except Exception as e:                               # noqa: BLE001
        rel.erro("o governanca/privacidade.py quebrou: %s: %s" % (type(e).__name__, e))
        return
    erros = []
    if a != a2:
        erros.append("o mesmo cliente deu dois pseudônimos: o canary e a análise se perdem")
    if a == b:
        erros.append("o pseudônimo não muda com o segredo: quem sabe a fórmula volta ao cliente")
    if a == c:
        erros.append("dois clientes deram o mesmo pseudônimo")
    if a == hashlib.sha256(b"12345").hexdigest()[:16]:
        erros.append("é um sha256 sem segredo: calculando o de todos os ids, acha-se cada cliente")
    if not (isinstance(a, str) and len(a) == 16 and all(ch in "0123456789abcdef" for ch in a)):
        erros.append("o pseudônimo tem que ter 16 letras hexadecimais (deu %r)" % (a,))
    if erros:
        rel.erro("o governanca/privacidade.py não faz um pseudônimo seguro", *erros)
    else:
        rel.ok("o pseudônimo é estável, depende do segredo e não é um sha256 sem segredo")
    v = _fato("varredura")
    if v is None:
        rel.erro("a varredura ainda não rodou", "rode: make varrer (seção 9.6)")
        return
    ultimos = [os.path.getmtime(os.path.join(RAIZ, ".fatos", f)) for f in os.listdir(os.path.join(RAIZ, ".fatos"))
               if f.startswith(("trafego_", "proxy_")) or f.endswith(".jsonl")]
    try:
        from liga.banco import valor
        recebido = valor("SELECT extract(epoch FROM max(recebido_em)) FROM ml.producao")
    except Exception:                                    # noqa: BLE001
        recebido = None
    novo = max(ultimos + [float(recebido or 0)])
    if not v.get("com_pseudonimo"):
        rel.erro("a última varredura foi antes do pseudônimo", "rode: make esquecer e make varrer (seção 9.8)")
    elif not v["limpo"]:
        sujos = ", ".join(x["lugar"] for x in v["lugares"] if x["com_id"])
        rel.erro("a varredura achou o id_pessoa em: %s" % sujos, "rode: make esquecer e make varrer (seção 9.8)")
    elif v["quando"] < novo:
        rel.erro("chegou tráfego depois da última varredura", "rode: make varrer")
    else:
        n = sum(x["linhas"] for x in v["lugares"])
        rel.ok("varredura limpa: %d linhas com cliente em %d lugares, e nenhuma com o id_pessoa"
               % (n, len(v["lugares"])))
        if not any(x["lugar"] == "tabela ml.producao" for x in v["lugares"]):
            rel.aviso("a ml.producao não entrou na varredura: ela está vazia?")


# ------------------------------------------------------------------ etapa 10
def _etapa_10(rel, cliente):
    import re
    from liga import travar
    lock = travar.LOCK
    if not os.path.exists(lock):
        rel.erro("falta o servico/requirements.lock", "rode: make travar (seção 10.2)")
        return
    pacotes, origem = travar.ler_lock()
    pinos = [(travar.normalizar(n), v) for n, v in travar.fixados()]
    faltam = [n for n, v in pinos if n not in pacotes or pacotes[n][0] != v or not pacotes[n][1]]
    if origem != travar.sha_do_requirements() or faltam:
        rel.erro("o servico/requirements.lock não é o do requirements.txt de agora"
                 + (" (faltam: %s)" % ", ".join(faltam[:5]) if faltam else ""), "rode: make travar")
    else:
        rel.ok("servico/requirements.lock: %d pacotes, cada um com os sha256 do PyPI (%d no total)"
               % (len(pacotes), sum(len(h) for _, h in pacotes.values())))
    with open(os.path.join(RAIZ, "servico", "Dockerfile"), encoding="utf-8") as fh:
        docker = fh.read().replace("\\\n", " ")
    instalacoes = [l for l in docker.splitlines() if re.match(r"\s*RUN\b.*\bpip\b.*\binstall\b", l)]
    com_hash = [l for l in instalacoes if "--require-hashes" in l and "requirements.lock" in l]
    sem_hash = [l for l in instalacoes if "requirements.txt" in l]
    if not com_hash or sem_hash:
        rel.erro("o servico/Dockerfile ainda instala sem conferir os hashes",
                 "o pip install tem que ler o requirements.lock, com --require-hashes (seção 10.3)")
        return
    rel.ok("o servico/Dockerfile instala do lock, com --require-hashes")
    historia = os.path.join(RAIZ, ".fatos", "historia_no_ar.txt")
    congelado = os.path.join(RAIZ, ".fatos", "pip_freeze.txt")
    if not os.path.exists(historia) or not os.path.exists(congelado):
        rel.erro("não achei a imagem que está no ar", "a produção está de pé? make producao")
        return
    with open(historia, encoding="utf-8") as fh:
        montada_com_lock = any("--require-hashes" in l and "requirements.lock" in l for l in fh)
    if not montada_com_lock:
        rel.erro("a imagem no ar foi montada sem o --require-hashes (é de antes do Dockerfile novo)",
                 "rode: make imagem e make deploy v=N, com o N do @champion (seção 10.4)")
    else:
        instalados = {}
        with open(congelado, encoding="utf-8") as fh:
            for linha in fh:
                if "==" in linha:
                    n, v = linha.strip().split("==", 1)
                    instalados[travar.normalizar(n)] = v
        fora = sorted("%s==%s" % (n, v) for n, v in instalados.items()
                      if n not in pacotes or pacotes[n][0] != v)
        if fora:
            rel.erro("a imagem no ar tem pacotes que o lock não conhece: %s" % ", ".join(fora[:5]))
        else:
            rel.ok("a imagem no ar foi montada com o lock: os %d pacotes dela estão no lock, com hash"
                   % len(instalados))
    a = _fato("ataque_pacote")
    sha = hashlib.sha256(open(lock, "rb").read()).hexdigest()
    if a is None:
        rel.erro("o ataque do pacote falso ainda não rodou", "rode: make ataque tipo=pacote")
    elif a.get("com_hash") != "barrado" or a.get("lock_sha256") != sha:
        rel.erro("o ataque do pacote falso não foi barrado pelo lock de agora",
                 "rode: make ataque tipo=pacote (depois do make travar)")
    else:
        rel.ok("pacote falso: sem hash, ele %s; com o lock, o pip recusou"
               % ("rodou código ao ser importado" if a.get("sem_hash_executou") else "entrou"))
    p = _fato("ataque_pickle")
    if p is None:
        rel.erro("o ataque do pickle ainda não rodou", "rode: make ataque tipo=pickle")
    elif not (p.get("pickle_executou") and p.get("skops_recusou") and p.get("nada_rodou_no_skops")):
        rel.erro("o ataque do pickle não deu o esperado", "rode: make ataque tipo=pickle e leia a saída")
    else:
        rel.ok("pickle: carregar o modelo rodou um comando; o skops recusou o mesmo ataque (%s)"
               % ", ".join(p.get("tipos_recusados", [])))
    m = _fato("ataque_modelo")
    if m is None:
        rel.erro("o ataque da pasta do modelo ainda não rodou", "rode: make ataque tipo=modelo")
    elif not (m.get("so_o_arquivo") == "recusou" and m.get("com_o_json") == "recusou"):
        rel.erro("com a pasta do modelo trocada, a API subiu", "rode: make ataque tipo=modelo e leia a saída")
    else:
        rel.ok("pasta do modelo trocada: a API recusou o arquivo (sha256) e o modelo.json \"corrigido\" (lista do código)")


# ------------------------------------------------------------------ etapa 11
def _casos_do_valor():
    """Casos com a resposta conhecida: (argumentos, o que valor() tem que devolver)."""
    y = [1, 1, 0, 0, 1, 0]
    nota = [0.9, 0.2, 0.8, 0.1, 0.5, 0.5]
    v = [100.0, 200.0, 50.0, 80.0, 300.0, 40.0]
    p1 = {"custo_revisao": 2.0, "perda_fraude": 1.0, "custo_atrito": 3.0}
    p2 = {"custo_revisao": 1.0, "perda_fraude": 0.5, "custo_atrito": 0.0}
    return [
        # a nota igual ao corte vai para a revisao (pedidos 5 e 6)
        ((y, nota, v, 0.5, p1), {"revisados": 4, "fraudes_barradas": 2, "fraudes_que_passaram": 1,
                                 "perda_evitada": 400.0, "custo_revisao": 8.0, "custo_atrito": 6.0, "saldo": 386.0}),
        ((y, nota, v, 0.85, p2), {"revisados": 1, "fraudes_barradas": 1, "fraudes_que_passaram": 2,
                                  "perda_evitada": 50.0, "custo_revisao": 1.0, "custo_atrito": 0.0, "saldo": 49.0}),
        # ninguem revisado: saldo zero, e o ponto de partida "sem modelo"
        ((y, nota, v, 2.0, p1), {"revisados": 0, "fraudes_barradas": 0, "fraudes_que_passaram": 3,
                                 "perda_evitada": 0.0, "custo_revisao": 0.0, "custo_atrito": 0.0, "saldo": 0.0}),
    ]


def _etapa_11(rel, cliente):
    from liga import placar as pl
    try:
        premissas = pl.ler_premissas()
    except pl.PlacarInvalido as e:
        rel.erro(str(e))
        return
    rel.ok("negocio/premissas.yaml: revisão %s, fraude que passa %s do valor, atrito %s; cada uma com a fonte"
           % (pl.reais(premissas["custo_revisao"]), pl.pct(premissas["perda_fraude"]),
              pl.reais(premissas["custo_atrito"])))
    try:
        valor = pl.conta()
    except pl.PlacarInvalido as e:
        rel.erro(str(e))
        return
    except Exception as e:                               # noqa: BLE001
        rel.erro("o negocio/valor.py não carregou: %s" % (str(e).splitlines() or [repr(e)])[0][:120])
        return
    import numpy as np
    erros = []
    for i, (args, esperado) in enumerate(_casos_do_valor(), 1):
        for forma in (list, np.asarray):
            try:
                r = valor(*[forma(a) if isinstance(a, list) else a for a in args])
            except Exception as e:                       # noqa: BLE001
                erros.append("caso %d: %s" % (i, (str(e).splitlines() or [repr(e)])[0][:80]))
                break
            errado = [k for k, x in esperado.items() if not isinstance(r, dict) or k not in r
                      or abs(float(r[k]) - x) > 0.01]
            if errado:
                erros.append("caso %d: %s" % (i, ", ".join("%s deu %s (o certo é %s)"
                                                            % (k, r.get(k) if isinstance(r, dict) else "?", esperado[k])
                                                            for k in errado[:3])))
                break
    if erros:
        rel.erro("o valor() do negocio/valor.py errou a conta: " + "; ".join(erros[:2]),
                 "compare com a seção 11.3" + (" (a nota igual ao corte também vai para a revisão)"
                                               if any("revisados" in x for x in erros) else ""))
        return
    rel.ok("o valor() acerta a conta em 3 casos conhecidos (com listas e com arrays)")
    f = _fato("placar")
    if f is None:
        rel.erro("o placar ainda não foi gerado", "rode: make placar")
        return
    try:
        camp = cliente.get_model_version_by_alias(MODELO, "champion").version
    except Exception:                                    # noqa: BLE001
        camp = None
    if f.get("premissas_sha256") != pl.sha(pl.PREMISSAS) or f.get("valor_sha256") != pl.sha(pl.VALOR):
        rel.erro("as premissas ou o valor.py mudaram depois do placar", "rode: make placar")
        return
    if f.get("champion") != camp:
        rel.erro("o placar é da v%s; o @champion agora é a v%s" % (f.get("champion"), camp), "rode: make placar")
        return
    if not os.path.exists(pl.PLACAR):
        rel.erro("falta o negocio/placar.md", "rode: make placar")
        return
    d, e = f["valor"], f["entrega"]
    rel.ok("a entrega: %d trocas do @champion; o portão avaliou %d versões e barrou %d"
           % (e["trocas"], e["avaliadas"], len(e["barradas"])))
    a, m = d["atual"], d["melhor"]
    rel.ok("o valor: a v%s rende %s por mil pedidos; o melhor corte com a fila até %s renderia %s"
           % (a["versao"], pl.reais(a["saldo_por_mil"]), pl.pct(d["fila_maxima"]), pl.reais(m["saldo_por_mil"])))
    if a["saldo_por_mil"] <= 0:
        rel.aviso("com as suas premissas, o modelo custa mais do que evita: confira os números e as fontes")


# ------------------------------------------------------------------ etapa 12
def _casos_do_erro():
    """Casos com a resposta conhecida: ((y, revisar), o que erro() tem que devolver)."""
    return [
        # 6 pedidos, 2 fraudes: uma passou (falso negativo), um honesto revisado (falso positivo)
        (([1, 1, 0, 0, 0, 0], [True, False, True, False, False, False]),
         {"n": 6, "fraudes": 2, "fraude_que_passou": 1, "honesto_revisado": 1, "erros": 2}),
        # tudo certo: nenhum erro
        (([1, 0, 0], [True, False, False]),
         {"n": 3, "fraudes": 1, "fraude_que_passou": 0, "honesto_revisado": 0, "erros": 0}),
        # revisa todo mundo: nenhuma fraude passa, mas os tres honestos viram atrito
        (([1, 0, 0, 0], [True, True, True, True]),
         {"n": 4, "fraudes": 1, "fraude_que_passou": 0, "honesto_revisado": 3, "erros": 3}),
    ]


def _etapa_12(rel, cliente):
    from liga import segmentos
    falta = [f for f in ("monitoramento/grupos.yaml", "monitoramento/erro.py")
             if not os.path.exists(os.path.join(RAIZ, f))]
    if falta:
        rel.erro("falta%s: %s" % ("m" if len(falta) > 1 else "", ", ".join(falta)),
                 "você os escreve nas seções 12.2 e 12.3 do roteiro")
        return
    try:
        regras = segmentos.ler_regras()
    except segmentos.ErroDeConfig as e:
        rel.erro(str(e))
        return
    rel.ok("monitoramento/grupos.yaml: grupos %s, por %s, mínimo %d pedidos e %d fraudes, destaque acima de %sx o geral"
           % (", ".join(regras["grupos"]), regras["periodo"], regras["minimo"], segmentos.FRAUDES_MINIMAS,
              ("%.1f" % regras["piora"]).replace(".", ",")))
    try:
        erro = segmentos.conta()
    except segmentos.ErroDeConfig as e:
        rel.erro(str(e))
        return
    except Exception as e:                               # noqa: BLE001
        rel.erro("o monitoramento/erro.py não carregou: %s" % (str(e).splitlines() or [repr(e)])[0][:120])
        return
    import pandas as pd
    problemas = []
    for (y, revisar), esperado in _casos_do_erro():
        for molde, yy, rr in (("listas", y, revisar), ("pd.Series", pd.Series(y), pd.Series(revisar))):
            try:
                r = erro(yy, rr)
            except Exception as e:                       # noqa: BLE001
                problemas.append("com %s, %s" % (molde, (str(e).splitlines() or [repr(e)])[0][:80]))
                break
            ruins = [k for k, x in esperado.items() if not isinstance(r, dict) or k not in r or r.get(k) != x]
            if ruins:
                problemas.append("com %s, %s" % (molde, ", ".join("%s deu %s (o certo é %s)"
                                 % (k, r.get(k) if isinstance(r, dict) else "?", esperado[k]) for k in ruins[:3])))
                break
        if problemas:
            break
    if problemas:
        rel.erro("o erro() do monitoramento/erro.py errou a conta: " + "; ".join(problemas[:2]),
                 "compare com a seção 12.3")
        return
    rel.ok("o erro() acerta a conta em 3 casos conhecidos (fraude que passa e honesto revisado), com listas e com pd.Series")
    f = _fato("segmentos")
    if f is None:
        rel.erro("o make erro ainda não rodou", "rode: make erro (seção 12.4)")
        return
    try:
        camp = cliente.get_model_version_by_alias(MODELO, "champion").version
    except Exception:                                    # noqa: BLE001
        camp = None
    if f.get("grupos_sha256") != segmentos.sha(segmentos.GRUPOS):
        rel.erro("o monitoramento/grupos.yaml mudou depois do make erro", "rode: make erro")
        return
    if str(f.get("champion")) != str(camp):
        rel.erro("o relatório é da v%s; o @champion agora é a v%s" % (f.get("champion"), camp), "rode: make erro")
        return
    if not os.path.exists(segmentos.RELATORIO):
        rel.erro("falta o monitoramento/erro.md", "rode: make erro")
        return
    g = f["geral"]
    passou = g["fraude_que_passou"] / g["fraudes"] if g["fraudes"] else 0.0
    rel.ok("o @champion v%s no teste: %s das %d fraudes passaram direto (o prejuízo) em %d pedidos; %d honestos revisados (o atrito, à parte)"
           % (f["champion"], _f(passou), g["fraudes"], g["n"], g["honesto_revisado"]))
    piores = f.get("piores") or []
    if piores:
        x = piores[0]
        rel.ok("a pior fatia (onde investigar): %s=%s em %s, %s das %d fraudes passaram direto"
               % (x["grupo"], x["valor"], x["periodo"], _f(x["passa"]), x["fraudes"]))
    else:
        rel.ok("nenhuma fatia passou de %sx a fraude que passa no geral: o modelo deixa passar parecido em todo lugar"
               % ("%.1f" % regras["piora"]).replace(".", ","))


# ------------------------------------------------------------------ etapa 13
class _ModeloFalso:
    """Um modelo de mentira, com notas conhecidas, para provar o pontuar() sem o MLflow."""
    def __init__(self, probas):
        self._p = probas

    def predict_proba(self, X):
        import numpy as np
        p = np.asarray(self._p, dtype=float)
        return np.column_stack([1 - p, p])


def _etapa_13(rel, cliente):
    import mlflow
    import numpy as np
    import pandas as pd
    from liga import lote as lt
    falta = [f for f in ("lote/lote.yaml", "lote/pontuar.py") if not os.path.exists(os.path.join(RAIZ, f))]
    if falta:
        rel.erro("falta%s: %s" % ("m" if len(falta) > 1 else "", ", ".join(falta)),
                 "você os escreve nas seções 13.2 e 13.3 do roteiro")
        return
    try:
        cfg = lt.ler_config()
    except lt.ErroDeConfig as e:
        rel.erro(str(e))
        return
    rel.ok("lote/lote.yaml: pontua com @%s a partição %s e grava em %s"
           % (cfg["alias"], cfg["fonte"], cfg["destino"]))
    try:
        pontuar = lt.pontuador()
    except lt.ErroDeConfig as e:
        rel.erro(str(e))
        return
    except Exception as e:                               # noqa: BLE001
        rel.erro("o lote/pontuar.py não carregou: %s" % (str(e).splitlines() or [repr(e)])[0][:120])
        return
    X = pd.DataFrame({"id_pedido": [10, 20, 30], "valor_total": [1.0, 2.0, 3.0]})
    try:
        r = pontuar(X, _ModeloFalso([0.9, 0.3, 0.5]), 0.5)
    except Exception as e:                               # noqa: BLE001
        rel.erro("o pontuar() de lote/pontuar.py quebrou: %s" % (str(e).splitlines() or [repr(e)])[0][:100],
                 "compare com a seção 13.3")
        return
    colunas_ok = hasattr(r, "columns") and {"id_pedido", "probabilidade", "revisar"}.issubset(set(r.columns))
    if not colunas_ok or list(r["id_pedido"]) != [10, 20, 30] \
            or [round(float(p), 3) for p in r["probabilidade"]] != [0.9, 0.3, 0.5] \
            or [bool(v) for v in r["revisar"]] != [True, False, True]:
        rel.erro("o pontuar() não devolveu id_pedido, probabilidade e revisar como o esperado",
                 "a nota igual ao corte vai para a revisão (>=); a ordem é a mesma de X (seção 13.3)")
        return
    rel.ok("o pontuar() acerta num modelo de teste: a nota, a decisão (nota >= corte) e a ordem dos pedidos")
    f = _fato("lote")
    if f is None:
        rel.erro("o make lote ainda não rodou", "rode: make lote (seção 13.4)")
        return
    try:
        camp = cliente.get_model_version_by_alias(MODELO, cfg["alias"]).version
    except Exception:                                    # noqa: BLE001
        camp = None
    if str(f.get("champion")) != str(camp):
        rel.erro("o lote é da v%s; o @%s agora é a v%s" % (f.get("champion"), cfg["alias"], camp), "rode: make lote")
        return
    from liga.banco import sql
    esquema, _, tabela = cfg["destino"].partition(".")
    try:
        gravado = sql("SELECT * FROM %s.%s" % (esquema, tabela))
    except Exception as e:                               # noqa: BLE001
        rel.erro("não consegui ler a tabela %s" % cfg["destino"], str(e).splitlines()[0][:120], "rode: make lote")
        return
    X = lt.lote_de(cfg["fonte"])
    if len(gravado) != len(X):
        rel.erro("a tabela %s tem %d linhas; o lote tem %d pedidos" % (cfg["destino"], len(gravado), len(X)),
                 "rode: make lote")
        return
    if set(gravado["versao"].astype(str)) != {str(camp)}:
        rel.erro("a tabela %s não foi toda pontuada pela v%s" % (cfg["destino"], camp), "rode: make lote")
        return
    threshold = float(cliente.get_model_version(MODELO, camp).tags["threshold"])
    modelo = mlflow.sklearn.load_model("models:/%s/%s" % (MODELO, camp))
    proba = modelo.predict_proba(X)[:, 1]
    g = gravado.set_index("id_pedido")
    ids = X["id_pedido"].to_numpy()
    da_tabela = g.loc[ids, "probabilidade"].to_numpy(dtype=float)
    if len(da_tabela) != len(proba) or np.abs(da_tabela - proba).max() > 1e-6:
        rel.erro("a probabilidade gravada é diferente da que o @champion v%s dá" % camp, "rode: make lote")
        return
    rev = [bool(v) for v in g.loc[ids, "revisar"].to_numpy()]
    if rev != [bool(p >= threshold) for p in proba]:
        rel.erro("a decisão revisar gravada não segue o corte da v%s (%s)" % (camp, _f(threshold)))
        return
    n, rev_n = len(X), int(sum(rev))
    rel.ok("%s: %d pedidos pontuados pelo @%s v%s, a mesma nota que o registry dá"
           % (cfg["destino"], n, cfg["alias"], camp))
    rel.ok("a decisão revisar segue o corte da v%s: %d dos %d pedidos para revisão (threshold %s)"
           % (camp, rev_n, n, _f(threshold)))


# ------------------------------------------------------------------ geral
CONFERENCIAS = {1: _etapa_1, 2: _etapa_2, 3: _etapa_3, 4: _etapa_4, 5: _etapa_5, 6: _etapa_6, 7: _etapa_7,
                8: _etapa_8, 9: _etapa_9, 10: _etapa_10, 11: _etapa_11, 12: _etapa_12, 13: _etapa_13}


def conferir(etapa=None):
    """Confere uma etapa (ou todas) e mostra o relatorio."""
    return conferiu(etapa, silencioso=False)


def conferiu(etapa=None, silencioso=True):
    """Confere e devolve True se estiver tudo certo (sem imprimir, por padrao)."""
    if etapa in (None, "", "todas"):
        return all([conferiu(n, silencioso) for n, _, _, ok in ETAPAS if ok and n not in EXTRAS])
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
    global _SILENCIOSO
    _SILENCIOSO = silencioso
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
            print("   %sRoteiro: %s/README.md%s" % (C, pasta(etapa), F))
            print("🧭 Travou? Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=%d` para ver o que falta e peça ajuda na Recepção da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta." % etapa)
        else:
            print("%s✅ Etapa %d concluída!%s" % (V, etapa, F))
        print()
    return not rel.pend


def main():
    return 0 if conferiu(sys.argv[1] if len(sys.argv) > 1 else "todas", silencioso=False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
