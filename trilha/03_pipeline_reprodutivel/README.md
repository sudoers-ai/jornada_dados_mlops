# 3️⃣ Pipeline reprodutível

> ⬅️ Anterior: [2. Testes e integração contínua](../02_testes_e_ci/README.md) · [README principal](../../README.md) · Etapa 3 de 13

| | |
|---|---|
| **Onde** | o terminal, o seu editor e o MLflow (<http://localhost:5051>) |
| **Você constrói** | o treino com um comando: a receita num arquivo e um run que guarda de onde o modelo veio |
| **A prova** | `make conferir e=3` |
| **Tempo** | 60 minutos |

## 🎯 Por que esta etapa existe

O `@champion` está no ar desde a etapa 1. Agora imagine que o arquivo do modelo se perdeu, ou que
um auditor pergunta como ele foi treinado. Com que parâmetros? Com que semente? Com quais pedidos?
Com que versão do código?

Hoje ninguém sabe ao certo. O modelo saiu de um notebook, e o notebook mudou depois.

Um modelo é o resultado de quatro coisas: **os dados, o código, a receita** (parâmetros e semente)
**e as bibliotecas**. Se as quatro forem as mesmas, o modelo dá as mesmas notas. Nesta etapa o
treino vira um comando, `make treinar`, e cada versão passa a guardar a impressão digital das
quatro.

<!-- videos:inicio -->
## 🎬 Vídeos desta etapa

- [Aula 09 - O que é um pipeline de Machine Learning](https://www.youtube.com/watch?v=7H4eg46n2qo)
- [Aula 19 - Pipeline de Machine Learning para Classificação (Titanic)](https://www.youtube.com/watch?v=UDI1iL6KMgQ)
- [Import e Export - MLFlow](https://www.youtube.com/watch?v=RlaFzdT26eE)
- [Aula 11 - Introdução ao pipeline de Machine Learning](https://www.youtube.com/watch?v=h1tiPPxNIj4)
- [A importância do versionamento de dados](https://www.youtube.com/shorts/kWVAAT_fgEs) — corte rápido
<!-- videos:fim -->

Do curso **MLOps na Prática** (em breve no canal): *O que o MLOps gerencia: código, dados,
hiperparâmetros e retreino*, *Reprodutibilidade de modelos: Git, dados de produção, DVC e registry*
e *Ferramentas de MLOps: Kubeflow, MLflow, SageMaker, Azure ML e Vertex AI*.

## ▶️ Passo a passo

### 3.1 Dá para refazer o @champion?

```bash
make reproduzir v=1
```

A resposta é não: a versão 1 não guardou a receita. Abra o MLflow em <http://localhost:5051>,
entre no experimento **antifraude** e abra o run da versão 1 (o mais antigo, chamado
`random_forest`). Tem as medidas (*Metrics*), mas a aba de parâmetros (*Parameters*) está vazia.

### 3.2 A receita

Crie o arquivo **`treino/params.yaml`**:

<!-- arquivo: treino/params.yaml -->
```yaml
# A receita do treino: tudo o que muda o modelo, num arquivo so.
# make treinar le este arquivo. Mudou uma linha? E outro modelo.

modelo: random_forest          # random_forest, logistica_l1 ou boosting (liga/pipeline.py)

hiperparametros:               # os nomes sao os do scikit-learn
  n_estimators: 300
  min_samples_leaf: 3

semente: 0                     # o sorteio das arvores: a mesma semente, o mesmo sorteio

dados:
  particoes: [treino]          # [treino, teste] e o retreino da etapa 11 de jornada_dados_ml

threshold:
  fila: 0.10                   # a equipe revisa 10% dos pedidos

alias: candidato               # a versao nova entra como candidata: quem promove e o portao (etapa 4)
```

Tudo o que muda o modelo fica aqui, num arquivo que se lê em dez segundos. Os nomes dos
hiperparâmetros são os do scikit-learn; a semente é o `random_state`.

### 3.3 O treino

Crie o arquivo **`treino/treinar.py`**:

<!-- arquivo: treino/treinar.py -->
```python
# -*- coding: utf-8 -*-
"""
make treinar: le a receita, treina, mede e registra uma versao nova no MLflow.

Tudo o que decide o modelo fica guardado no run: a receita (params), as
medidas (metrics) e as impressoes digitais dos dados, do codigo e do commit
(tags). Com elas, qualquer pessoa refaz o mesmo modelo: make reproduzir v=N.
"""
import sys

import mlflow
import numpy as np
from mlflow import MlflowClient

from liga import receita as rc
from liga.dados import dados_de_teste
from liga.experimento import MODELO, preparar, salvar_modelo
from liga.validacao import medir, validar


def treinar(caminho="treino/params.yaml"):
    # 1. a receita e os dados que ela pede
    receita = rc.ler(caminho)
    X, y = rc.dados(receita)
    print("receita: %s, semente %s, %d pedidos (%s)"
          % (receita["modelo"], receita["semente"], len(X), "+".join(receita["dados"]["particoes"])))

    # 2. a validacao cruzada temporal mede e escolhe o threshold (a fila da equipe)
    pipe = rc.montar(receita)
    cv = validar(pipe, X, y, mostrar=False)
    threshold = float(np.nanquantile(cv.oof, 1 - receita["threshold"]["fila"]))

    # 3. o modelo final, com todos os dados da receita
    modelo = pipe.fit(X, y)
    metricas = {**cv.metricas(), "threshold": threshold}
    if "teste" not in receita["dados"]["particoes"]:      # o teste so vale se o modelo nao o viu
        Xt, yt = dados_de_teste()
        metricas.update({"teste_" + k: v for k, v in medir(yt, modelo.predict_proba(Xt)[:, 1]).items()})

    # 4. o run: a receita, as medidas, as impressoes digitais e o modelo
    preparar()
    with mlflow.start_run(run_name="treinar"):
        mlflow.set_tags({"etapa": "3", **rc.impressoes(X, y, receita)})
        mlflow.log_params(rc.achatar(receita))
        mlflow.log_dict(receita, "receita.yaml")
        mlflow.log_metrics(metricas)
        info = salvar_modelo(modelo, X)

    # 5. a versao no Model Registry, com o threshold, e o alias da receita
    descricao = "%s (make treinar)" % receita["modelo"]
    v = mlflow.register_model(info.model_uri, MODELO, tags={"threshold": repr(threshold), "descricao": descricao})
    cliente = MlflowClient()
    cliente.update_model_version(MODELO, v.version, description=descricao)
    cliente.set_registered_model_alias(MODELO, receita["alias"], v.version)

    print("✅ versão %s registrada como @%s (AP %.3f na validação, threshold %.3f)"
          % (v.version, receita["alias"], cv.ap, threshold))
    return v.version


if __name__ == "__main__":
    treinar(*sys.argv[1:2])         # make treinar receita=treino/outra.yaml treina outra receita
```

As funções de `liga/receita.py` fazem o trabalho miúdo: `rc.ler` confere a receita, `rc.montar`
monta o pipeline que ela descreve e `rc.impressoes` calcula as impressões digitais:

| Tag do run | O que guarda |
|---|---|
| `git_commit` | o commit do repositório |
| `codigo_sha256` | o código que decide o modelo: as features, o pipeline, a validação e o próprio `treinar.py` |
| `receita_sha256` | a receita inteira |
| `dados_sha256` | os pedidos e os rótulos, linha por linha |
| `bibliotecas` | as versões do scikit-learn, do pandas e do numpy |

Por que o commit não basta? Porque o seu `treino/params.yaml` e o seu `treinar.py` não estão em
nenhum commit: o commit diz de onde o repositório veio, e o `codigo_sha256`, o que estava no disco
na hora do treino. E o mesmo código com outros pedidos dá outro modelo: por isso os dados têm a
própria impressão.

### 3.4 make treinar

```bash
make treinar
```

O treino leva uns 10 segundos e termina com a versão nova (a 4, se for o seu primeiro treino) como
`@candidato`. No MLflow, abra o run `treinar`: os parâmetros estão em *Parameters*, as impressões
digitais em *Tags* e a receita inteira em *Artifacts*, no arquivo `receita.yaml`.

A versão nova entra como **candidata**, e não como campeã: quem decide se ela vai para o ar é o
portão da etapa 4.

### 3.5 Refazer do zero

```bash
make reproduzir v=4
```

(Troque o `4` pelo número que o seu `make treinar` mostrou.) O comando lê a receita **do run**, e
não do seu `params.yaml`, treina de novo, compara as impressões digitais de hoje com as do treino e
compara as notas do modelo refeito com as do modelo registrado, nos 1481 pedidos do teste.

A diferença que aparece (algo como `1e-16`) é o arredondamento da soma de 300 árvores calculadas
em paralelo: dezesseis casas depois da vírgula.

### 3.6 A receita descreve o @champion

```bash
make comparar a=1 b=4
```

A versão 1 (o `@champion`, sem receita) e a sua versão 4 dão as mesmas notas para os mesmos
pedidos, com o mesmo threshold. A receita que você escreveu é a receita do `@champion`: agora ela
está escrita, e qualquer pessoa da equipe o refaz com um comando.

### 3.7 A prova

```bash
make conferir e=3
```

A conferência olha a última versão do `make treinar` e a refaz do zero, como o `make reproduzir`.

## ✅ A prova

```text
  ✅ treino/params.yaml é uma receita válida (random_forest, semente 0, dados: treino)
  ✅ o run da versão 4 guarda de onde ela veio: commit ef16f5e, dados 67e9da8f…, código 82f7fe3c…
  ✅ a receita está no run: em params (7) e inteira, em receita.yaml
  ✅ medidas no run (AP 0,617 na validação) e o threshold 0,178 na versão
  ✅ @candidato aponta para a versão 4
  ✅ refeita do zero com a receita do run, a versão 4 dá as mesmas notas (1481 pedidos do teste)

✅ Etapa 3 concluída!
```

(O commit e as impressões digitais do seu terminal podem ser outros.)

## 🧪 Experimente errar

* Troque `semente: 0` por `semente: null`, rode `make treinar` e depois `make reproduzir` com a
  versão nova. Sem semente, cada treino sorteia árvores diferentes, e a versão não se refaz.
* Com a semente de volta, mude `min_samples_leaf` para `1`, rode `make treinar` e compare com o
  `@champion` (`make comparar a=1 b=` e a versão nova). Quantas decisões mudam?
* Escreva `modelo: xgboost` e rode `make treinar`. A receita é conferida antes do treino começar.

Depois dos experimentos, volte a receita ao que está no roteiro e rode `make treinar`: a prova olha
a última versão.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `❌ treino/params.yaml: ...` | A mensagem diz a linha: corrija e rode `make treinar` de novo |
| `ModuleNotFoundError: No module named 'treino'` | Falta o arquivo `treino/__init__.py`: `git checkout treino/__init__.py` |
| `a versão N não guardou a receita` | Ela não veio do `make treinar`. Use o número que o `make treinar` mostrou |
| `Não reproduziu` e `a receita não tem semente` | Ponha `semente: 0` e rode `make treinar` de novo |
| `Não reproduziu` e `mudou desde o treino: o código` | Você mexeu em `liga/` ou no `treinar.py` depois do treino: `make treinar` de novo |
| `@candidato não aponta para a versão N` | O `treinar.py` termina com `set_registered_model_alias` |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=3` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei as quatro coisas que decidem um modelo
* [ ] Sei por que o commit sozinho não basta
* [ ] `make reproduzir` refez a minha versão com as mesmas notas
* [ ] `make conferir e=3` deu ✅

---

# ➡️ Continue em [trilha/04_portao_de_promocao/README.md](../04_portao_de_promocao/README.md)
