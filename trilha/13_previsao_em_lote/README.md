# 1️⃣3️⃣ Previsão em lote

> ⬅️ Anterior: [12. Onde o modelo erra, ao longo do tempo](../12_erro_por_grupo/README.md) · [README principal](../../README.md) · Etapa 13 de 13

| | |
|---|---|
| **Onde** | o terminal e o seu editor |
| **Você constrói** | a conta de um lote e o job que pontua os pedidos novos com o @champion e grava |
| **A prova** | `make conferir e=13` |
| **Tempo** | 35 minutos |

## 🎯 Por que esta etapa existe

A API da etapa 1 responde **um pedido de cada vez**, na hora do checkout. Mas nem toda pontuação é
ao vivo. Muita decisão é em **lote**: de madrugada, um job pega os pedidos do dia, pontua todos com
o modelo em produção e grava o resultado numa tabela que o resto da empresa lê (a fila de revisão,
um painel, um e-mail para a operação). Sem servidor no ar, sem latência: um lote, uma passada.

É o mesmo `@champion`, o mesmo contrato de entrada, a mesma conta de nota e corte da etapa 1 — só
que aplicada de uma vez a muitos pedidos, e **gravada**. Nesta etapa você escreve a conta do lote e
o job que a roda sobre os pedidos da semana que ainda não têm rótulo.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal):

- *Batch x online: quando pontuar de uma vez e quando responder na hora*

## ▶️ Passo a passo

### 13.1 O lote e o destino

O lote são os pedidos da partição `sem_rotulo`: a semana que chegou e ainda não tem desfecho (os
mesmos da etapa 8). O resultado vai para uma tabela nova, `ml.lote`, uma linha por pedido: o
`id_pedido`, a `probabilidade` de fraude e a decisão `revisar`.

### 13.2 A configuração do job

Crie o arquivo **`lote/lote.yaml`**:

<!-- arquivo: lote/lote.yaml -->
```yaml
# A previsao em lote: pontuar de uma vez um lote de pedidos com o @champion
# e guardar o resultado para o resto da empresa usar.

alias: champion        # o lote e pontuado pelo modelo que esta em producao
fonte: sem_rotulo      # o lote: os pedidos da semana que ainda nao tem rotulo
destino: ml.lote       # onde o resultado e gravado (uma linha por pedido)
```

* **`alias`**: o modelo que pontua o lote. Em produção é o `@champion`, o que está no ar.
* **`fonte`**: a partição de `ml.pedidos` que vira o lote (`sem_rotulo`, `teste` ou `treino`).
* **`destino`**: a tabela onde o resultado é gravado, no formato `esquema.nome`.

### 13.3 A conta do lote

Crie o arquivo **`lote/pontuar.py`**:

<!-- arquivo: lote/pontuar.py -->
```python
# -*- coding: utf-8 -*-
"""
Pontuar um lote de pedidos com um modelo ja treinado.

    pontuar(X, modelo, threshold) -> DataFrame

    X          os pedidos, ja no formato do contrato (liga/contrato.arrumar)
    modelo     o modelo carregado (tem .predict_proba)
    threshold  a partir desta nota (inclusive) o pedido vai para a revisao

Devolve uma linha por pedido, na mesma ordem de X:
    id_pedido, probabilidade (a chance de fraude), revisar (nota >= threshold).
"""
import pandas as pd


def pontuar(X, modelo, threshold):
    proba = modelo.predict_proba(X)[:, 1]
    return pd.DataFrame({
        "id_pedido": X["id_pedido"].to_numpy(),
        "probabilidade": proba,
        "revisar": proba >= threshold,
    })
```

A função recebe os pedidos já arrumados, o modelo e o corte, e devolve uma linha por pedido, **na
mesma ordem**. A nota igual ao corte vai para a revisão (`>=`), como na API da etapa 1 e na conta
da etapa 11. É pura: por isso a prova a confere num modelo de mentira, com notas conhecidas, sem
precisar do MLflow.

### 13.4 Rodar o lote

```bash
make lote
```

O `make lote` carrega o `@champion`, pontua os pedidos da `fonte` com a sua conta e grava em
`ml.lote`:

```text
Previsão em lote  (@champion v1)
  186 pedidos da partição sem_rotulo, pontuados e gravados em ml.lote
  26 mandados para revisão (corte 0,178)
  gravado. Confira: make conferir e=13
```

Confira no banco, se quiser (saia com `\q`):

```bash
make psql
```
```sql
SELECT revisar, count(*) FROM ml.lote GROUP BY revisar;
```

(Os números dependem do seu `@champion`.) Um resumo também fica em `lote/resultado.md`.

### 13.5 Por que gravar

A API online responde e esquece: a resposta é de quem perguntou. O lote **grava**, e o resultado
vira dado da empresa. Por isso ele carrega a `versao` do modelo que pontuou: daqui a um mês,
quando alguém olhar a tabela, saberá qual `@champion` tomou cada decisão. É a mesma linhagem das
etapas 1 e 9, agora no resultado, e não só no modelo.

### 13.6 A prova

```bash
make conferir e=13
```

## ✅ A prova

```text
  ✅ lote/lote.yaml: pontua com @champion a partição sem_rotulo e grava em ml.lote
  ✅ o pontuar() acerta num modelo de teste: a nota, a decisão (nota >= corte) e a ordem dos pedidos
  ✅ ml.lote: 186 pedidos pontuados pelo @champion v1, a mesma nota que o registry dá
  ✅ a decisão revisar segue o corte da v1: 26 dos 186 pedidos para revisão (threshold 0,178)

✅ Etapa 13 concluída!
```

## 🧪 Experimente errar

* No `lote/pontuar.py`, troque o `>=` por `>` e rode `make conferir e=13`: a nota igual ao corte
  deixa de ir para a revisão, e a conta dos casos conhecidos falha. Volte o `>=`.
* No `lote/lote.yaml`, troque `fonte: sem_rotulo` por `fonte: teste` e rode `make lote`: o mesmo
  job pontua outro lote, bem maior. O destino é o mesmo, e a tabela é substituída.
* Rode `make lote` de novo depois de um `make promover` (etapa 4 ou 8): a `versao` gravada muda
  sozinha, porque o job lê o `@champion` de agora. O lote acompanha a produção.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `o arquivo lote/lote.yaml não existe` ou `falta ...` | Seções 13.2 e 13.3 |
| `lote.yaml: fonte tem que ser uma de ...` | `sem_rotulo`, `teste` ou `treino` |
| `o pontuar() não devolveu ... como o esperado` | Devolva `id_pedido`, `probabilidade` e `revisar`, na ordem de X (seção 13.3) |
| `o make lote ainda não rodou` | `make lote` |
| `a probabilidade gravada é diferente da que o @champion dá` | `make lote` de novo (o `@champion` mudou) |
| `a partição ... está vazia` | `make carregar` |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=13` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei a diferença entre pontuar ao vivo (a API) e em lote (este job)
* [ ] Sei por que o resultado gravado carrega a versão do modelo
* [ ] Sei que o lote segue o `@champion`, sem eu mexer no job
* [ ] `make conferir e=13` deu ✅

---

# 🏁 Fim da trilha. Os próximos passos estão em [desafios/desafios.md](../../desafios/desafios.md)
