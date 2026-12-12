# -*- coding: utf-8 -*-
"""
A receita do treino e as impressoes digitais de um treino (etapa 3).

    receita = ler("treino/params.yaml")    # a receita, conferida
    pipeline = montar(receita)             # o pipeline que ela descreve
    tags = impressoes(X, y)                # de onde o modelo veio

Um modelo e o resultado de quatro coisas: os dados, o codigo, a receita
(parametros e semente) e as bibliotecas. Se as quatro forem as mesmas, o
modelo da as mesmas notas. Por isso o treino guarda a impressao digital de
cada uma no run do MLflow.
"""
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd

from liga.banco import RAIZ

# o codigo que decide o modelo: mudou um destes, pode mudar a nota
CODIGO = ["liga/contrato.py", "liga/features.py", "liga/codificacao.py", "liga/pipeline.py",
          "liga/validacao.py", "liga/dados.py", "liga/receita.py", "treino/treinar.py"]
PARTICOES = ("treino", "teste")


class ReceitaInvalida(ValueError):
    pass


def _so_a_mensagem(tipo, valor, rastro, _padrao=sys.excepthook):
    """Receita com erro: o aluno ve a linha a corrigir, e nao 30 linhas de traceback."""
    if issubclass(tipo, ReceitaInvalida):
        print("\033[91m❌ treino/params.yaml: %s\033[0m" % valor, file=sys.stderr)
        return
    _padrao(tipo, valor, rastro)


sys.excepthook = _so_a_mensagem


def ler(caminho="treino/params.yaml"):
    """Le e confere a receita. Um erro diz qual linha corrigir."""
    import yaml
    from liga.pipeline import candidatos
    caminho = os.path.join(RAIZ, caminho)
    if not os.path.exists(caminho):
        raise ReceitaInvalida("o arquivo %s não existe: você o escreve na seção 3.2 do roteiro"
                              % os.path.relpath(caminho, RAIZ))
    with open(caminho, encoding="utf-8") as fh:
        try:
            r = yaml.safe_load(fh) or {}
        except yaml.YAMLError as e:
            raise ReceitaInvalida("o %s não é um YAML válido: %s" % (os.path.relpath(caminho, RAIZ),
                                                                    str(e).splitlines()[0]))
    familias = sorted(candidatos())
    if r.get("modelo") not in familias:
        raise ReceitaInvalida("modelo: %r não existe. Use um destes: %s" % (r.get("modelo"), ", ".join(familias)))
    if not isinstance(r.get("hiperparametros", {}), dict):
        raise ReceitaInvalida("hiperparametros: tem que ser uma lista de nome: valor")
    if "semente" not in r:
        raise ReceitaInvalida("falta a semente (semente: 0). Sem ela, cada treino sorteia de novo")
    if r["semente"] is not None and not isinstance(r["semente"], int):
        raise ReceitaInvalida("semente: tem que ser um número inteiro")
    dados = r.get("dados") or {}
    particoes = dados.get("particoes", ["treino"])
    if not particoes or any(p not in PARTICOES for p in particoes):
        raise ReceitaInvalida("dados.particoes: use [treino] ou [treino, teste]")
    fila = (r.get("threshold") or {}).get("fila")
    if not isinstance(fila, (int, float)) or not 0 < fila < 0.5:
        raise ReceitaInvalida("threshold.fila: a fração de pedidos que a equipe revisa, entre 0 e 0,5 (ex.: 0.10)")
    if (r.get("threshold") or {}).get("referencia", "validacao") not in ("validacao", "semana"):
        raise ReceitaInvalida("threshold.referencia: use validacao (o padrão) ou semana (etapa 8)")
    r.setdefault("hiperparametros", {})
    r["dados"] = {**dados, "particoes": list(particoes)}
    r.setdefault("alias", "candidato")
    montar(r)                       # um hiperparametro com nome errado aparece aqui, e nao no meio do treino
    return r


def montar(receita):
    """O pipeline da familia escolhida, com os hiperparametros e a semente da receita."""
    from liga.pipeline import candidatos
    pipe = candidatos()[receita["modelo"]]
    aceitos = pipe.named_steps["modelo"].get_params()
    errados = [k for k in receita.get("hiperparametros", {}) if k not in aceitos]
    if errados:
        raise ReceitaInvalida("hiperparametros: %s não existe em %s" % (
            ", ".join(errados), type(pipe.named_steps["modelo"]).__name__))
    pipe.set_params(**{"modelo__" + k: v for k, v in receita["hiperparametros"].items()},
                    modelo__random_state=receita["semente"])
    return pipe


def dados(receita):
    """X e y das particoes da receita, em ordem de data."""
    from liga.dados import dados as treino, dados_de_teste
    partes = [{"treino": treino, "teste": dados_de_teste}[p]() for p in receita["dados"]["particoes"]]
    X = pd.concat([x for x, _ in partes], ignore_index=True)
    y = np.concatenate([y for _, y in partes])
    return X, y


def _sha(*partes):
    h = hashlib.sha256()
    for p in partes:
        h.update(p if isinstance(p, bytes) else str(p).encode())
    return h.hexdigest()


def sha_da_receita(receita):
    return _sha(json.dumps(receita, sort_keys=True, ensure_ascii=False))


def sha_do_codigo():
    partes = []
    for rel in CODIGO:
        caminho = os.path.join(RAIZ, rel)
        if os.path.exists(caminho):
            with open(caminho, "rb") as fh:
                partes += [rel, fh.read().replace(b"\r\n", b"\n")]
    return _sha(*partes)


def sha_dos_dados(X, y):
    linhas = pd.util.hash_pandas_object(X, index=False).to_numpy()
    return _sha(",".join(X.columns), linhas.tobytes(), np.asarray(y, dtype=np.int64).tobytes())


def impressoes(X, y, receita):
    """As tags que dizem de onde o modelo veio. Vao para o run do MLflow."""
    import numpy
    import pandas
    import sklearn
    datas = pd.to_datetime(X["dt_venda"])
    return {
        "git_commit": os.getenv("GIT_COMMIT", "desconhecido"),
        "codigo_sha256": sha_do_codigo(),
        "receita_sha256": sha_da_receita(receita),
        "dados_sha256": sha_dos_dados(X, y),
        "dados_linhas": str(len(X)),
        "dados_periodo": "%s a %s" % (datas.min().date(), datas.max().date()),
        "bibliotecas": "scikit-learn==%s pandas==%s numpy==%s" % (sklearn.__version__, pandas.__version__,
                                                                   numpy.__version__),
        **_impressao_da_semana(receita),
    }


def _impressao_da_semana(receita):
    """Com o corte tirado da semana (etapa 8), a semana tambem entra nas impressoes digitais."""
    if (receita.get("threshold") or {}).get("referencia") != "semana":
        return {}
    from liga.semana import semana
    Xs, bruto = semana()
    if Xs is None:
        return {}
    return {"semana": str(bruto["semana"].iloc[0]), "semana_sha256": sha_dos_dados(Xs, np.zeros(len(Xs))),
            "semana_linhas": str(len(Xs))}


def corte_da_semana(modelo, fila):
    """Etapa 8: o threshold que deixa a fila do tamanho certo na SEMANA QUE CHEGOU (a tabela ml.producao)."""
    from liga.semana import semana
    Xs, _ = semana()
    if Xs is None:
        raise ReceitaInvalida("threshold.referencia: semana, mas a tabela ml.producao está vazia: rode make semana")
    return float(np.quantile(modelo.predict_proba(Xs)[:, 1], 1 - fila))


def achatar(receita, prefixo=""):
    """{'hiperparametros': {'n_estimators': 300}} -> {'hiperparametros.n_estimators': 300} (para log_params)."""
    plano = {}
    for k, v in receita.items():
        if isinstance(v, dict):
            plano.update(achatar(v, prefixo + k + "."))
        else:
            plano[prefixo + k] = v if not isinstance(v, list) else ",".join(map(str, v))
    return plano
