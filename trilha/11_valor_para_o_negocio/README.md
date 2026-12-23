# 1️⃣1️⃣ Valor para o negócio

> ⬅️ Anterior: [10. Segurança da cadeia](../10_seguranca/README.md) · [README principal](../../README.md) · Etapa 11 de 13

| | |
|---|---|
| **Onde** | o terminal e o seu editor |
| **Você constrói** | as premissas do negócio, a conta do valor em R$ e o placar do MLOps |
| **A prova** | `make conferir e=11` |
| **Tempo** | 45 minutos |

## 🎯 Por que esta etapa existe

Dez etapas de engenharia depois, a diretoria pergunta: valeu a pena? Ela não quer saber de PSI nem
de blue/green. Quer duas respostas:

1. **A entrega**: com que velocidade e com que segurança um modelo novo chega ao cliente. São as
   métricas que as equipes de software usam (frequência de deploy, tempo até a produção, mudanças
   que falham, tempo de recuperação), aplicadas ao modelo.
2. **O dinheiro**: quanto cada modelo que esteve no ar evitou de fraude, menos o que custou revisar.

Quase tudo da primeira resposta a trilha já registrou. A segunda depende de números que não são do
time de dados: quanto custa uma revisão, quanto a loja perde numa fraude. Você vai escrevê-los como
**premissas**, cada uma com a fonte, e a conta que as usa.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal):

- *Valor do MLOps para o negócio: velocidade, qualidade e escala*

## ▶️ Passo a passo

### 11.1 O que a trilha já registrou

Nada a fazer aqui: só saber de onde o placar tira cada número.

| O número | De onde vem | Etapa |
|---|---|---|
| as trocas do `@champion`, e quando | a trilha de auditoria (`make auditoria`) | 9 |
| do treino à produção | a data da versão no MLflow e a troca na trilha | 3 e 9 |
| as versões que o portão barrou | as tags `portao` de cada versão no MLflow | 4 |
| os pedidos perdidos num deploy | o ensaio do deploy azul/verde | 5 |
| quanto o alerta demora | os incidentes simulados | 7 |
| do alarme do vigia ao modelo novo | o histórico do vigia e a trilha | 8 |

Nenhum desses números foi anotado à mão. Saíram do trabalho de cada etapa.

### 11.2 As premissas

Crie o arquivo **`negocio/premissas.yaml`**:

<!-- arquivo: negocio/premissas.yaml -->
```yaml
# As premissas do negócio: quanto custa revisar, quanto custa deixar passar.
# Os números são do financeiro e da operação, não do time de dados.
# Cada um diz de onde veio: quando alguém discordar do placar, é aqui que se discute.
custo_revisao:
  valor: 4.00
  fonte: "operação: um analista revisa um pedido em 5 minutos e custa R$ 48 por hora"
perda_fraude:
  valor: 1.0
  fonte: "financeiro: no chargeback, a loja devolve o valor inteiro do pedido"
custo_atrito:
  valor: 10.00
  fonte: "atendimento: 1 em cada 5 clientes honestos retidos liga, e cada ligação custa R$ 50"
```

* **`custo_revisao`**: o que custa um analista olhar um pedido.
* **`perda_fraude`**: a fração do valor do pedido que a loja perde quando a fraude passa (1,0 = o
  valor inteiro).
* **`custo_atrito`**: o que custa reter um cliente honesto. Ele espera, às vezes desiste, às vezes
  liga.

A **`fonte`** é obrigatória. Quando alguém discordar do placar, a discussão é sobre a premissa, com
quem a forneceu, e não sobre o código.

### 11.3 A conta

Crie o arquivo **`negocio/valor.py`**:

<!-- arquivo: negocio/valor.py -->
```python
# -*- coding: utf-8 -*-
"""
O valor de um corte, em R$: o que o modelo evita de fraude, menos o que custa
revisar.

    valor(y, nota, valor_total, corte, premissas) -> dict

    y            1 = fraude, 0 = honesto (um por pedido)
    nota         a probabilidade de fraude que o modelo deu
    valor_total  o valor de cada pedido, em R$
    corte        a partir desta nota (inclusive), o pedido vai para a revisao
    premissas    {"custo_revisao": ..., "perda_fraude": ..., "custo_atrito": ...}

A conta parte de "sem modelo" (toda fraude passa, ninguem e revisado):
a fraude barrada na revisao e perda evitada; cada revisao custa; cada cliente
honesto revisado custa o atrito.
"""
import numpy as np


def valor(y, nota, valor_total, corte, premissas):
    fraude = np.asarray(y) == 1
    revisar = np.asarray(nota) >= corte
    v = np.asarray(valor_total, dtype=float)

    barradas = revisar & fraude
    passaram = ~revisar & fraude
    honestos = revisar & ~fraude

    perda_evitada = v[barradas].sum() * premissas["perda_fraude"]
    custo_revisao = revisar.sum() * premissas["custo_revisao"]
    custo_atrito = honestos.sum() * premissas["custo_atrito"]
    return {
        "revisados": int(revisar.sum()),
        "fraudes_barradas": int(barradas.sum()),
        "fraudes_que_passaram": int(passaram.sum()),
        "perda_evitada": float(perda_evitada),
        "custo_revisao": float(custo_revisao),
        "custo_atrito": float(custo_atrito),
        "saldo": float(perda_evitada - custo_revisao - custo_atrito),
    }
```

O ponto de partida é **não ter modelo**: toda fraude passa e ninguém é revisado, e o saldo é zero.
Com o modelo, cada fraude que vai para a revisão é perda evitada, e cada revisão tem um custo. A
nota igual ao corte também vai para a revisão (`>=`), como no modelo de verdade.

### 11.4 O placar

```bash
make placar
```

```text
A entrega
  trocas do @champion                       3 em 10 min
  do treino à produção (mediana)            15 s
  do alarme do vigia ao modelo novo no ar   23 s
  versões que o portão avaliou / barrou     4 / 1 (v5)
  rollbacks do @champion                    0
  pedidos perdidos num deploy azul/verde    0 de 381 (o ingênuo perdeu 268 de 679)
  o alerta dispara em                       queda: 24 s; fila: 48 s

O valor (nos 1481 pedidos de teste, por mil pedidos)
  @champion   desde         corte   fila    fraudes barradas   saldo por mil pedidos   mudou
  v1          11/12 21:41   0,178   12,8%   85,5%              R$ 1.705.974
  v6          11/12 21:43   0,178   12,8%   85,5%              R$ 1.705.974            +R$ 0
  v8          11/12 21:49   0,509   4,1%    38,5%              R$ 674.021              -R$ 1.031.953
  v9          11/12 21:51   0,240   9,8%    77,8%              R$ 1.523.566            +R$ 849.545

A decisão
  - hoje: corte 0,240, fila de 9,8%, R$ 1.523.566 por mil pedidos
  - o corte que mais rende com a fila até 15,0%: 0,14, fila de 14,9%, R$ 1.836.772 por mil pedidos
  - a diferença: R$ 313.206 por mil pedidos, com 51 revisões a mais por mil pedidos
```

(As versões, os tempos e os valores dependem do seu caminho até aqui.) O placar também fica em
`negocio/placar.md`, para mandar para quem pediu, e num run do MLflow (experimento `placar`).

### 11.5 Lendo o placar

**A entrega.** Do treino à produção levou segundos porque a trilha automatizou tudo. Numa equipe de
verdade, com as aprovações de pessoas, são horas ou dias, mas o caminho é o mesmo e é medido. O
portão barrou a v5 antes de ela chegar a um cliente. O deploy azul/verde não perdeu nenhum pedido.

**O valor.** Cada linha é um `@champion` que esteve no ar, medido nos mesmos pedidos de teste. Os
números das suas versões podem ser outros; os valores, se você seguiu o roteiro, são os mesmos:

* **A primeira promoção (etapa 4): +R$ 0.** O `make treinar` refez o mesmo modelo, com a mesma
  nota. O ganho não aparece no saldo, e sim na entrega: agora qualquer pessoa refaz o modelo, e o
  portão confere antes de ele ir ao ar.
* **A recalibração da promoção (etapa 8): −R$ 1,03 milhão por mil pedidos.** O corte saiu da semana
  da promoção. Medido numa semana normal, ele deixa passar fraude demais.
* **A volta (etapa 8): +R$ 850 mil por mil pedidos.** O vigia notou que a promoção tinha acabado e
  recalibrou de volta. Sem o vigia, o corte da promoção continuaria no ar. **Esse é o valor do
  vigia.**

Um rollback não ganha linha: ele volta a uma versão que já está na tabela.

### 11.6 A decisão

O corte de hoje manda 10% dos pedidos para a revisão, porque foi isso que a equipe pediu na etapa
3. O portão aceita até 15%. Dentro desse limite, o corte que mais rende vale R$ 313 mil a mais por
mil pedidos, com 51 revisões a mais.

Essa decisão **não é do time de dados**: é de quem cuida da equipe de revisão. O que o MLOps
entrega é a conta pronta, com as premissas à mostra, e o caminho para executar a decisão em
minutos, com portão e trilha.

### 11.7 A prova

```bash
make conferir e=11
```

## ✅ A prova

```text
  ✅ negocio/premissas.yaml: revisão R$ 4, fraude que passa 100,0% do valor, atrito R$ 10; cada uma com a fonte
  ✅ o valor() acerta a conta em 3 casos conhecidos (com listas e com arrays)
  ✅ a entrega: 3 trocas do @champion; o portão avaliou 4 versões e barrou 1
  ✅ o valor: a v9 rende R$ 1.523.566 por mil pedidos; o melhor corte com a fila até 15,0% renderia R$ 1.836.772

✅ Etapa 11 concluída!
```

## 🧪 Experimente errar

* No `negocio/valor.py`, troque o `>=` por `>` e rode `make conferir e=11`: a nota igual ao corte
  não é revisada, e a conta erra. Volte o `>=`.
* Mude o `custo_atrito` para `200.00` e rode `make placar`. Os valores mudam; o melhor corte, não:
  continua no limite da fila. A fraude média do teste é de R$ 24,7 mil, e deixar de revisar quase
  nunca compensa, mesmo com o atrito vinte vezes maior. Uma decisão que não muda quando a premissa
  muda é uma decisão forte; quem a limita é o tamanho da equipe (a `fila_maxima` do portão). Volte
  para `10.00` e rode `make placar`.
* **Leve a decisão adiante.** No `treino/params.yaml`, mude a `fila` para `0.14` e rode
  `make treinar` e `make portao`: barrado, com 16% no teste. A fila da receita é medida na
  validação, e a do portão, no teste. Com `fila: 0.12`, rode `make treinar`, `make portao`,
  `make promover` e `make placar`: o placar ganha uma linha, e a trilha diz quem mudou, quando e por
  quê. O `@champion` mudou: rode `make model-card` (etapa 9).

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `o arquivo negocio/premissas.yaml não existe` ou `falta ...` | Seção 11.2: compare com o roteiro |
| `... não diz a fonte` | Toda premissa tem `valor` e `fonte` |
| `o valor() do negocio/valor.py errou a conta` | A linha diz o caso e o número: compare com a seção 11.3 |
| `as premissas ou o valor.py mudaram depois do placar` | `make placar` |
| `o placar é da vN; o @champion agora é a vM` | `make placar` |
| `a trilha não tem nenhum @champion` | `make recomecar` (o ponto de partida põe o @champion) |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=11` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei dizer, com números, o que a trilha entrega: velocidade, segurança e recuperação
* [ ] Sei de onde vem cada premissa, e quem responde por ela
* [ ] Sei por que o corte é uma decisão de negócio, e não do time de dados
* [ ] `make conferir e=11` deu ✅

---

# ➡️ Continue em [trilha/12_erro_por_grupo/README.md](../12_erro_por_grupo/README.md)

<!-- videos:inicio -->
## 🎬 Vídeos desta etapa

- [A Importância do Contexto nos Negócios e Modelos Simples](https://www.youtube.com/shorts/SzYp7v8MonU) — corte rápido
<!-- videos:fim -->
