# 2️⃣ Testes e integração contínua

> ⬅️ Anterior: [1. Do registry à imagem](../01_do_registry_a_imagem/README.md) · [README principal](../../README.md) · Etapa 2 de 13

| | |
|---|---|
| **Onde** | o terminal e o seu editor |
| **Você constrói** | os testes das features, do modelo e da API, e o CI que roda todos eles |
| **A prova** | `make conferir e=2` |
| **Tempo** | 75 minutos |

## 🎯 Por que esta etapa existe

A imagem da etapa 1 não muda depois de montada. Mas a **próxima** imagem sai do código como ele
estiver no dia. Se alguém trocar `/ 24` por `/ 12` no cálculo da hora, o código roda, a imagem
monta, a API responde 200 e o modelo continua dando notas. Nada avisa. Só a fila de revisão,
semanas depois.

Quem avisa são os **testes**. Quem garante que eles rodam sempre, do mesmo jeito, é a **integração
contínua** (CI): a cada mudança, uma máquina zerada refaz tudo do começo. Em Machine Learning há
mais o que testar do que o código: o contrato do pedido, as features, a qualidade e o
comportamento do modelo e a API.

<!-- videos:inicio -->
## 🎬 Vídeos desta etapa

- [Aula 02 -  Git New Game](https://www.youtube.com/watch?v=FGNX5V7Ug-8)
<!-- videos:fim -->

Do curso **MLOps na Prática** (em breve no canal): *Waterfall, SDLC e falhas de transição*,
*DevOps na prática: versionamento com Git, CI/CD e teste A/B*, *O ciclo infinito do DevOps e as
ferramentas de cada etapa* e *Princípios do MLOps: pipelines e testes automatizados para modelos*.

## ▶️ Passo a passo

### 2.1 Os testes que já existem

```bash
make testar
```

Seis testes passam. Abra dois arquivos:

* `testes/test_contrato.py`: o exemplo. Cada teste é uma função `test_...` com um nome que diz a
  regra, e um `assert` que só passa se a regra valer;
* `testes/conftest.py`: as peças que os testes pedem como argumento. Um teste que pede `modelo`
  recebe o modelo de `servico/modelo`; `meta`, o `modelo.json`; `cliente`, a API da imagem; e
  `teste`, os pedidos do conjunto de teste do Data Warehouse.

### 2.2 Um defeito que ninguém vê

Abra `liga/features.py` e, nas duas linhas da hora (`hora_sen` e `hora_cos`), troque `hora / 24`
por `hora / 12`. Salve e rode:

```bash
make testar
```

Os seis testes passam, com o defeito lá dentro. Desfaça a mudança:

```bash
git checkout liga/features.py
```

Agora deixe o computador fazer isso por você, com seis defeitos diferentes:

```bash
make mutantes
```

Cada **mutante** é um defeito plantado numa cópia do código (o seu não é tocado). Se algum teste
falha, o mutante foi **morto**. Se todos passam, ele **sobreviveu**: aquele defeito iria para
produção. Hoje, só um morre: o dos booleanos, que o `test_contrato.py` pega. Teste que nunca falha
não testa nada.

### 2.3 Os testes das features

Crie o arquivo **`testes/test_features.py`**:

<!-- arquivo: testes/test_features.py -->
```python
# -*- coding: utf-8 -*-
"""
Os testes das features (liga/features.py). Cada regra de negocio da etapa 3
de jornada_dados_ml vira uma afirmacao que o computador confere sozinho.
"""
import numpy as np
import pandas as pd

from liga.features import criar_features


def linha(**mudancas):
    """Um pedido minimo, com so as colunas que as features usam."""
    base = {"dt_venda": "2026-09-01 14:00", "valor_total": 100.0, "qtd_itens": 2,
            "valor_medio_pedido": 50.0, "forma_pagamento": "pix"}
    X = pd.DataFrame([{**base, **mudancas}])
    X["dt_venda"] = pd.to_datetime(X["dt_venda"])
    return X


def f(**mudancas):
    """As features de um pedido, como uma linha so."""
    return criar_features(linha(**mudancas)).iloc[0]


def test_a_hora_e_um_circulo():
    # 23h e 0h sao vizinhas; 23h e 12h, nao
    h23, h0, h12 = f(dt_venda="2026-09-01 23:00"), f(dt_venda="2026-09-01 00:00"), f(dt_venda="2026-09-01 12:00")

    def distancia(a, b):
        return np.hypot(a.hora_sen - b.hora_sen, a.hora_cos - b.hora_cos)

    assert distancia(h23, h0) < distancia(h23, h12)
    # 6h e um quarto do dia: o seno vale 1
    assert np.isclose(f(dt_venda="2026-09-01 06:00").hora_sen, 1.0)


def test_madrugada_vai_ate_4h59():
    assert f(dt_venda="2026-09-01 04:59").is_madrugada == 1
    assert f(dt_venda="2026-09-01 05:00").is_madrugada == 0


def test_fim_de_semana():
    assert f(dt_venda="2026-09-05 10:00").is_fim_semana == 1      # sabado
    assert f(dt_venda="2026-09-07 10:00").is_fim_semana == 0      # segunda


def test_razao_e_valor_por_item():
    r = f(valor_total=300.0, qtd_itens=3, valor_medio_pedido=100.0)
    assert r.razao_valor_vs_media == 3
    assert r.valor_por_item == 100


def test_primeira_compra_nao_tem_razao():
    # sem historico nao ha media: o certo e faltar, e nao inventar um numero
    assert np.isnan(f(valor_medio_pedido=np.nan).razao_valor_vs_media)


def test_madrugada_no_credito_precisa_das_duas_coisas():
    assert f(dt_venda="2026-09-01 03:00", forma_pagamento="cartao_credito").madrugada_no_credito == 1
    assert f(dt_venda="2026-09-01 03:00", forma_pagamento="pix").madrugada_no_credito == 0
    assert f(dt_venda="2026-09-01 15:00", forma_pagamento="cartao_credito").madrugada_no_credito == 0


def test_nao_altera_o_pedido_original():
    X = linha()
    antes = X.copy()
    criar_features(X)
    pd.testing.assert_frame_equal(X, antes)
```

Cada regra de negócio da etapa 3 de `jornada_dados_ml` virou uma afirmação. Repare no teste da
madrugada: ele olha os dois lados da fronteira (4h59 e 5h00), que é onde os erros moram.

```bash
make testar t=test_features.py
```

### 2.4 Os testes do modelo

Crie o arquivo **`testes/test_modelo.py`**:

<!-- arquivo: testes/test_modelo.py -->
```python
# -*- coding: utf-8 -*-
"""
Os testes do modelo exportado (servico/modelo). Dois tipos:

  qualidade      um piso, medido no conjunto de teste: abaixo dele, nao vai para producao
  comportamento  o que o modelo TEM que fazer, seja qual for o algoritmo
"""
import numpy as np
import pandas as pd

from liga.validacao import medir

# a prova final de jornada_dados_ml mediu AP 0,757 no teste: o piso deixa folga para o acaso
AP_MINIMO = 0.70


def test_qualidade_minima_no_teste(modelo, teste):
    X, y = teste
    m = medir(y, modelo.predict_proba(X)[:, 1])
    assert m["ap"] >= AP_MINIMO, "AP %.3f abaixo do piso %.2f" % (m["ap"], AP_MINIMO)


def test_a_fila_de_revisao_cabe_na_equipe(modelo, meta, teste):
    # a equipe revisa 10% dos pedidos; o threshold da versao tem que dar algo perto disso
    X, _ = teste
    fila = (modelo.predict_proba(X)[:, 1] >= meta["threshold"]).mean()
    assert 0.05 <= fila <= 0.20, "o threshold manda %.0f%% dos pedidos para revisão" % (100 * fila)


def test_a_nota_nao_depende_do_numero_do_pedido(modelo, teste):
    X, _ = teste
    amostra = X.head(50)
    outra = amostra.assign(id_pedido=amostra["id_pedido"] + 10**6, id_pessoa=amostra["id_pessoa"] + 10**6)
    np.testing.assert_allclose(modelo.predict_proba(amostra)[:, 1], modelo.predict_proba(outra)[:, 1])


def test_compra_suspeita_tem_nota_maior(modelo, teste):
    # os pedidos mais tranquilos do teste, refeitos com os sinais classicos de fraude
    X, _ = teste
    notas = modelo.predict_proba(X)[:, 1]
    calmos = X.iloc[np.argsort(notas)[:20]]
    suspeitos = calmos.assign(
        dt_venda=calmos["dt_venda"].dt.normalize() + pd.Timedelta(hours=3),
        forma_pagamento="cartao_credito", dispositivo_modelo=np.nan, dispositivo_sistema=np.nan,
        is_dispositivo_novo=1.0, qtd_outras_contas_no_dispositivo=4.0)
    assert modelo.predict_proba(suspeitos)[:, 1].mean() > modelo.predict_proba(calmos)[:, 1].mean()
```

O piso de AP é 0,70, abaixo do 0,757 do campeão, para o acaso de um retreino não reprovar um
modelo bom. Os testes de comportamento valem para qualquer algoritmo.

```bash
make testar t=test_modelo.py
```

### 2.5 Os testes da API

Crie o arquivo **`testes/test_api.py`**:

<!-- arquivo: testes/test_api.py -->
```python
# -*- coding: utf-8 -*-
"""
Os testes da API da imagem (servico/app.py). O TestClient chama as rotas
direto, sem subir servidor nem abrir porta: o teste leva menos de um segundo.
"""
import json

import numpy as np

EXEMPLO = {"id_pedido": 1, "dt_venda": "2026-09-01T14:20:00", "valor_total": 1200.0, "qtd_itens": 2}


def corpo(X):
    """Pedidos de um DataFrame no formato que a API recebe."""
    return {"pedidos": json.loads(X.to_json(orient="records", date_format="iso"))}


def test_health(cliente):
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_a_api_da_a_mesma_nota_que_o_modelo(cliente, modelo, teste):
    X, _ = teste
    amostra = X.head(200)
    r = cliente.post("/predict", json=corpo(amostra))
    assert r.status_code == 200
    da_api = np.array([x["probabilidade"] for x in r.json()["resultados"]])
    np.testing.assert_allclose(da_api, modelo.predict_proba(amostra)[:, 1], atol=1e-9)


def test_revisar_segue_o_threshold_da_versao(cliente, meta, teste):
    X, _ = teste
    r = cliente.post("/predict", json=corpo(X.head(300))).json()
    assert r["threshold"] == meta["threshold"]
    assert all(x["revisar"] == (x["probabilidade"] >= meta["threshold"]) for x in r["resultados"])


def test_valor_negativo_e_recusado(cliente):
    r = cliente.post("/predict", json={"pedidos": [{**EXEMPLO, "valor_total": -10}]})
    assert r.status_code == 422


def test_lista_vazia_e_recusada(cliente):
    assert cliente.post("/predict", json={"pedidos": []}).status_code == 422
```

O `TestClient` chama as rotas direto, sem subir servidor nem abrir porta. Rode a suíte inteira e
os mutantes de novo:

```bash
make testar
make mutantes
```

Agora são 22 testes, e os seis mutantes morrem.

### 2.6 O make ci

```bash
make ci
```

São cinco passos, sempre na mesma ordem. Qualquer um que falhe para tudo:

| Passo | O que pega |
|---|---|
| 1. `ruff check` | erro de código que nem precisa rodar para aparecer: nome que não existe, import que sobra |
| 2. `make exportar` | o `@champion` sumiu do registry, ou a versão não tem threshold |
| 3. `pytest` | contrato, features, modelo e API |
| 4. a imagem de teste | o Dockerfile não monta, ou falta uma biblioteca |
| 5. a imagem prevê sem rede | a imagem monta, mas não carrega o modelo |

A imagem do CI ganha a tag `:ci`, e não `:v1`: o CI prova que a imagem monta e prevê, sem mexer
na que está no ar. Pôr a imagem no ar é **entrega contínua** (CD), assunto da etapa 5.

### 2.7 O CI no GitHub

O GitHub Actions lê os arquivos da pasta `.github/workflows`. Crie o arquivo
**`.github/workflows/ci.yml`**:

<!-- arquivo: .github/workflows/ci.yml -->
```yaml
# O CI do antifraude: a cada push e a cada pull request, uma maquina zerada
# do GitHub faz o mesmo que voce faz na sua: sobe o ambiente e roda o make ci.
name: ci

on:
  push:
  pull_request:

jobs:
  ci:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - name: Baixa o repositório
        uses: actions/checkout@v4

      - name: Sobe o ambiente (o mesmo make subir da sua máquina)
        run: make subir

      - name: Testes, imagem e autoteste sem rede
        run: make ci

      - name: Se falhou, os logs dos containers
        if: failure()
        run: docker compose logs --tail 50
```

A máquina do GitHub começa vazia: sem banco, sem MLflow, sem imagem. Por isso o primeiro passo é
o mesmo `make subir` que você rodou no início. O CI faz o que você faz na sua máquina, do zero, a
cada push.

### 2.8 (opcional) O CI rodando de verdade

Precisa de uma conta no GitHub. Faça um **fork** de `sudoers-ai/jornada_dados_mlops` (o botão
*Fork* na página do repositório) e clone o fork numa pasta **separada**: a cópia em que você
estuda continua recebendo as atualizações da disciplina.

```bash
ORIGEM=$(pwd)
cd ~
git clone https://github.com/SEU_USUARIO/jornada_dados_mlops.git meu_mlops
cd meu_mlops
cp "$ORIGEM/servico/Dockerfile" servico/
cp "$ORIGEM"/testes/test_*.py testes/
mkdir -p .github/workflows && cp "$ORIGEM/.github/workflows/ci.yml" .github/workflows/
git add servico/Dockerfile testes .github
git commit -m "Etapa 2: testes e CI"
git push
```

(Troque `SEU_USUARIO` pelo seu usuário do GitHub. Rode o bloco de dentro da pasta da disciplina.)

No fork, abra a aba **Actions** e ligue os workflows (o botão verde). A primeira execução leva
alguns minutos, porque as imagens são montadas do zero. Depois troque `/ 24` por `/ 12` em
`liga/features.py` no fork, faça commit e push, e veja o ❌ aparecer.

### 2.9 A prova

```bash
make conferir e=2
```

## ✅ A prova

```text
  ✅ 22 testes passam no código de verdade
  ✅ defeito pego: a hora num dia de 12 horas (test_features.py::test_a_hora_e_um_circulo)
  ✅ defeito pego: um modelo que dá a mesma nota para todos (test_modelo.py::test_qualidade_minima_no_teste)
  ✅ o ruff não acha erros de código
  ✅ o workflow do GitHub Actions roda make subir e make ci a cada push e pull request
  ✅ o último make ci passou, depois da última mudança no código e nos testes

✅ Etapa 2 concluída!
```

(A saída acima está resumida nos itens principais. A conferência leva cerca de um minuto: ela roda
os seus testes contra os seis mutantes.)

## 🧪 Experimente errar

* Apague o teste `test_madrugada_vai_ate_4h59` e rode `make mutantes`. Que defeito sobrevive?
  Ponha o teste de volta.
* Mude `AP_MINIMO` para `0.80` e rode `make testar`. O campeão reprova. Piso alto demais é tão
  ruim quanto nenhum: a equipe aprende a ignorar o teste vermelho.
* Deixe um `import os` sobrando no `testes/test_api.py` e rode `make ci`. Em que passo ele para?

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `servico/modelo está vazia: rode antes make exportar` | `make exportar` |
| `ModuleNotFoundError` ao rodar `pytest` direto no terminal | Rode pelo `make testar`: o container sabe onde está o código |
| Um mutante `sobreviveu` | Falta um teste no arquivo indicado: compare com o roteiro |
| `o código ou os testes mudaram depois do último make ci` | `make ci` de novo |
| `o workflow tem que rodar make subir e depois make ci` | Confira a ordem dos passos no `ci.yml` |
| `o .github/workflows/ci.yml não é um YAML válido` | Indentação com espaços, nunca com tab |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=2` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei por que um teste que nunca falha não testa nada
* [ ] Sei a diferença entre teste de qualidade e teste de comportamento do modelo
* [ ] Sei por que o CI começa com `make subir`
* [ ] `make mutantes`: os seis morrem
* [ ] `make conferir e=2` deu ✅

---

# ➡️ Continue em [trilha/03_pipeline_reprodutivel/README.md](../03_pipeline_reprodutivel/README.md)
