# 1️⃣2️⃣ Onde o modelo erra, ao longo do tempo

> ⬅️ Anterior: [11. Valor para o negócio](../11_valor_para_o_negocio/README.md) · [README principal](../../README.md) · Etapa 12 de 13

| | |
|---|---|
| **Onde** | o terminal e o seu editor |
| **Você constrói** | as fatias onde olhar o erro, a conta do erro e o relatório que acha onde ele piora |
| **A prova** | `make conferir e=12` |
| **Tempo** | 40 minutos |

## 🎯 Por que esta etapa existe

A etapa 11 deu um número só: quanto o `@champion` rende. Um número só esconde onde o modelo
falha. Em produção, ele pode ir bem na média e mal **num grupo** (uma forma de pagamento, um
estado) ou **num período** (a semana em que o mundo começou a mudar). É aí que o prejuízo se
esconde, e é aí que você olha antes de a diretoria perguntar.

O dado para isso a trilha já tem: o conjunto de teste são pedidos passados com o **rótulo
verdadeiro** — as fraudes que a equipe confirmou dias depois. É o que, em produção, você mede
quando os desfechos chegam. Nesta etapa você quebra o erro do `@champion` **por grupo** e **ao
longo do tempo**, e acha a fatia onde ele mais erra.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal):

- *Monitorar por segmento: quando a média esconde o problema*

## ▶️ Passo a passo

### 12.1 O que é "errar"

O modelo decide `revisar` (achou fraude) ou não. Comparado ao rótulo verdadeiro, ele erra de dois
jeitos:

* **deixa passar uma fraude** (`y=1`, não revisou): o falso negativo, o que custa o chargeback;
* **manda revisar um honesto** (`y=0`, revisou): o falso positivo, o atrito com o cliente.

Os dois erros não doem igual, então olhamos **duas taxas, cada uma com um dono**:

* a **fraude que passa** — das fraudes da fatia, quantas o modelo deixou passar direto
  (`fraude que passou / fraudes`): é ela que aponta o **prejuízo** (o chargeback), e é por ela que o
  relatório escolhe a pior fatia;
* o **atrito** — os honestos que foram mandados para revisão: aparece **à parte**, porque é um custo
  de outra natureza (a fila de revisão, o cliente incomodado), não o prejuízo da fraude.

A pior fatia sai só de fatias com um mínimo de fraudes (as mesmas 10 do `s3`): **com poucas fraudes, a
taxa é sorte** — uma ou duas que passam já viram 100%.

É o mesmo jeito de olhar do chamado `s3` do Sênior: medir a fraude que passa grupo a grupo, e tratar
o atrito separado. É simples de propósito: o que importa aqui é **comparar fatias**, não cravar um
número.

### 12.2 As fatias

Crie o arquivo **`monitoramento/grupos.yaml`**:

<!-- arquivo: monitoramento/grupos.yaml -->
```yaml
# Onde olhar o erro do modelo: por grupo (quem) e por periodo (quando).
# make erro pontua o conjunto de teste com o @champion, junta o rotulo
# verdadeiro e quebra o erro por estas fatias, para achar onde ele piora.

grupos:                 # as colunas que definem "quem": cada valor vira um grupo
  - forma_pagamento
  - uf_compra
periodo: mes            # "quando": o erro e medido mes a mes (a data e dt_venda)
minimo: 30              # uma fatia com menos pedidos que isso nao entra (numero instavel)
piora: 1.5              # uma fatia cujo erro passa de 1,5x o erro geral e destacada
```

* **`grupos`**: as colunas que definem "quem". Cada valor da coluna (cada forma de pagamento, cada
  UF) vira uma fatia.
* **`periodo`**: como agrupar "quando" (`mes`, `semana` ou `dia`), a partir da data do pedido.
* **`minimo`**: uma fatia com poucos pedidos tem taxa instável (um ou dois erros mudam tudo). Abaixo
  deste número, ela não entra no destaque.
* **`piora`**: uma fatia cujo erro passa deste múltiplo do erro geral é destacada para investigar.

### 12.3 A conta do erro

Crie o arquivo **`monitoramento/erro.py`**:

<!-- arquivo: monitoramento/erro.py -->
```python
# -*- coding: utf-8 -*-
"""
O erro do modelo numa fatia de pedidos.

    erro(y, revisar) -> dict

    y        1 = fraude, 0 = honesto (o rotulo que chegou depois)
    revisar  a decisao do modelo: True = mandou revisar (achou fraude)

O modelo erra de dois jeitos:
  - deixa passar uma fraude  (y=1 e revisar=False): o falso negativo, o que custa caro;
  - manda revisar um honesto (y=0 e revisar=True): o falso positivo, o atrito.
A taxa de erro e a fracao dos pedidos da fatia em que o modelo errou.
"""


def erro(y, revisar):
    y = [1 if v else 0 for v in y]
    revisar = [bool(v) for v in revisar]
    n = len(y)
    fraudes = sum(y)
    passou = sum(1 for yi, ri in zip(y, revisar) if yi == 1 and not ri)   # falso negativo
    atrito = sum(1 for yi, ri in zip(y, revisar) if yi == 0 and ri)       # falso positivo
    erros = passou + atrito
    return {
        "n": n,
        "fraudes": fraudes,
        "fraude_que_passou": passou,
        "honesto_revisado": atrito,
        "erros": erros,
        "taxa": (erros / n) if n else 0.0,
    }
```

A função recebe uma fatia (os `y` e as decisões `revisar` dos pedidos dela) e devolve as contagens
e a taxa. É pura: não fala com o banco nem com o MLflow. Por isso a prova consegue conferi-la em
casos conhecidos, como o `valor()` da etapa 11.

### 12.4 O relatório

```bash
make erro
```

O `make erro` pontua o conjunto de teste com o `@champion`, aplica a sua conta a cada fatia e
escreve `monitoramento/erro.md`:

```text
Onde o modelo erra  (@champion v9, 1481 pedidos de teste)
  fraude que passa direto (o prejuízo): 22,2% das 117 fraudes
  pior fatia: uf_compra=SP em 2026-07 — 33,3% das 18 fraudes passaram (contra 22,2% no geral)
  gravado em monitoramento/erro.md. Confira: make conferir e=12
```

(Os números dependem do seu `@champion` e do caminho até aqui.) O relatório tem a tabela do erro
mês a mês e a lista das fatias que passaram do limite.

### 12.5 Lendo o relatório

Uma fatia onde passa muito mais fraude que no geral é um pedido de investigação, não uma sentença:
pode ser que aquele grupo tenha mesmo mais fraude, ou que o modelo não o enxergue bem. O que a etapa
entrega é **onde olhar primeiro**. Ver a fraude que passa subir período a período num grupo é o sinal
de que o mundo daquele grupo mudou — a deixa para o vigia da etapa 8 e, se for o caso, para um
retreino.

### 12.6 A prova

```bash
make conferir e=12
```

## ✅ A prova

```text
  ✅ monitoramento/grupos.yaml: grupos forma_pagamento, uf_compra, por mes, mínimo 30 pedidos e 10 fraudes, destaque acima de 1,5x o geral
  ✅ o erro() acerta a conta em 3 casos conhecidos (fraude que passa e honesto revisado), com listas e com pd.Series
  ✅ o @champion v9 no teste: 0,222 das 117 fraudes passaram direto (o prejuízo) em 1481 pedidos; 54 honestos revisados (o atrito, à parte)
  ✅ a pior fatia (onde investigar): uf_compra=SP em 2026-07, 0,333 das 18 fraudes passaram direto

✅ Etapa 12 concluída!
```

## 🧪 Experimente errar

* No `monitoramento/erro.py`, conte só o falso negativo (tire o `honesto_revisado` da soma de
  `erros`) e rode `make conferir e=12`: a conta dos casos conhecidos falha. O atrito também é erro.
* No `monitoramento/grupos.yaml`, baixe o `minimo` para `1` e rode `make erro`: fatias minúsculas,
  com um erro só, aparecem no topo com taxas enormes. É ruído, não problema. Volte para `30`.
* Troque `periodo: mes` por `periodo: dia` e rode `make erro`: com menos pedidos por célula, quase
  tudo vira ruído. A granularidade do tempo também precisa de pedidos para cada fatia.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `o arquivo monitoramento/grupos.yaml não existe` ou `falta ...` | Seções 12.2 e 12.3 |
| `grupos.yaml: a coluna ... não existe` | Use colunas de `liga/contrato.py` (ex.: `forma_pagamento`, `uf_compra`) |
| `o erro() do monitoramento/erro.py errou a conta` | A linha diz o caso e o número: compare com a seção 12.3 |
| `o make erro ainda não rodou` | `make erro` |
| `o monitoramento/grupos.yaml mudou depois do make erro` | `make erro` |
| `o relatório é da vN; o @champion agora é a vM` | `make erro` |
| `a trilha não tem nenhum @champion` | `make recomecar` |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=12` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei por que uma média boa pode esconder um grupo ruim
* [ ] Sei por que uma fatia pequena não é confiável
* [ ] Sei que o erro subir ao longo do tempo é a deixa do retreino
* [ ] `make conferir e=12` deu ✅

---

# ➡️ Continue em [trilha/13_previsao_em_lote/README.md](../13_previsao_em_lote/README.md)

<!-- videos:inicio -->
## 🎬 Vídeos desta etapa

- [Como os Vieses Afetam Modelos Previsivos](https://www.youtube.com/shorts/KQkx6nQ5IAk) — corte rápido
<!-- videos:fim -->
