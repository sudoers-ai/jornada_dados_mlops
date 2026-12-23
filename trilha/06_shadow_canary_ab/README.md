# 6️⃣ Shadow, canary e A/B

> ⬅️ Anterior: [5. Deploy e rollback](../05_deploy_e_rollback/README.md) · [README principal](../../README.md) · Etapa 6 de 13

| | |
|---|---|
| **Onde** | o terminal e o seu editor |
| **Você constrói** | o desafiante ao lado do campeão, em sombra e em canary, e a análise que decide |
| **A prova** | `make conferir e=6` |
| **Tempo** | 75 minutos |

## 🎯 Por que esta etapa existe

Na tabela de `jornada_dados_ml`, a regressão logística teve AP 0,768 no conjunto de teste, contra
0,757 do campeão. Vale trocar? Um número de uma tabela não é o mesmo que pegar mais fraude no
checkout, e trocar o campeão é arriscado.

O caminho seguro tem três degraus:

1. **sombra** (*shadow*): o desafiante recebe uma cópia de cada pedido e dá a nota dele, mas a
   resposta vai para ninguém. Risco zero, e os dois modelos são comparados **nos mesmos pedidos**;
2. **canary**: uma fração pequena dos clientes passa a ser atendida pelo desafiante, de verdade;
3. **A/B**: a análise que diz se a diferença entre os dois grupos é real ou se cabe no acaso.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal): *Maturidade de MLOps, parte 2: nível 2, teste
A/B, canary e rollback*.

## ▶️ Passo a passo

### 6.1 O desafiante

Crie o arquivo **`treino/desafiante.yaml`**:

<!-- arquivo: treino/desafiante.yaml -->
```yaml
# O desafiante: a regressao logistica da etapa 9 de jornada_dados_ml, agora
# com receita. No conjunto de teste ela teve AP maior que a do campeao.
# Em producao, ela pega mais fraude? E o que a etapa 6 quer saber.

modelo: logistica_l1

hiperparametros:
  C: 0.3                       # a regularizacao escolhida na etapa 6 de jornada_dados_ml

semente: 0

dados:
  particoes: [treino]

threshold:
  fila: 0.10

alias: challenger              # entra como desafiante: o @candidato e o @champion nao mudam
```

```bash
make treinar receita=treino/desafiante.yaml
```

É o mesmo `make treinar` da etapa 3, com outra receita. A versão nova fica como `@challenger`: o
`@champion` e o `@candidato` não mudam.

### 6.2 A sombra

```bash
make experimento modo=sombra
```

O comando monta a imagem da versão do `@challenger` (sem mexer em `servico/modelo`, que é do
campeão), sobe um terceiro container, o `mlops_desafiante`, e muda o proxy. Abra o arquivo
`producao/nginx/experimento.location` que ele escreveu: é uma linha só, `mirror /espelho;`. Com
ela, o nginx manda uma cópia de cada pedido para o desafiante e descarta a resposta dele. O
desafiante anota cada nota que dá no próprio log.

Agora, o tráfego:

```bash
make trafego
```

Os 1481 pedidos do conjunto de teste passam pelo proxy, na ordem em que aconteceram, cada um com o
cabeçalho `X-Cliente` (o `id_pessoa`). Leva cerca de um minuto. Todos são respondidos pelo
campeão, e a sombra pontua todos.

### 6.3 O que a sombra viu

```bash
make analise
```

Agora entram os rótulos: as fraudes confirmadas, que chegaram depois. Os dois modelos deram nota
para os mesmos pedidos, e por isso a comparação é **pareada**: cada pedido é comparado com ele
mesmo. Repare que a AP do desafiante é mesmo maior, mas as fraudes pegas a cada 100 pedidos (o
modelo mandou revisar e era fraude) são as mesmas.

### 6.4 O canary

```bash
make experimento modo=canary
```

Abra `producao/nginx/experimento.http`. O `split_clients` sorteia pelo `X-Cliente`: 10% dos
clientes vão para o desafiante, e o mesmo cliente cai **sempre** no mesmo grupo. Se o sorteio fosse
por pedido, um cliente poderia ser aprovado por um modelo e barrado pelo outro na compra seguinte.
Pedidos sem `X-Cliente` (o seu `curl`, a prova) ficam com o campeão.

```bash
make trafego
```

Agora cerca de 9% dos pedidos são respondidos pelo desafiante.

### 6.5 A análise do A/B

No canary, cada modelo atendeu **outros** clientes. A diferença entre os grupos mistura o efeito do
modelo com o acaso de quem caiu em cada grupo. Para separar os dois, um intervalo de confiança.
Crie o arquivo **`treino/ab.py`**:

<!-- arquivo: treino/ab.py -->
```python
# -*- coding: utf-8 -*-
"""
A analise do A/B: o desafiante pega mais fraude que o campeao, ou foi sorte?

    diferenca_com_ic(df) -> (diferenca, ic_baixo, ic_alto)

`df` tem uma linha por pedido do experimento:

    grupo     "campeao" ou "desafiante" (quem respondeu)
    cliente   quem fez o pedido (o proxy sorteia o grupo pelo cliente)
    revisar   o modelo mandou o pedido para a revisao?
    fraude    era fraude? (o rotulo que chegou depois)

A medida e fraudes pegas a cada 100 pedidos. O intervalo de 95% vem do
bootstrap: sorteia CLIENTES com reposicao, dentro de cada grupo, 2000 vezes,
e guarda a diferenca de cada sorteio. Clientes, e nao pedidos, porque foi o
cliente que o proxy sorteou: os pedidos de um mesmo cliente andam juntos.
"""
import numpy as np


def pegas_por_100(pegas, pedidos):
    return 100 * pegas.sum() / pedidos.sum()


def diferenca_com_ic(df, n=2000, semente=0):
    rng = np.random.default_rng(semente)
    pegas = df["revisar"].astype(bool) & df["fraude"].astype(bool)
    por_cliente = df.assign(pegas=pegas, pedidos=1).groupby(["grupo", "cliente"])[["pegas", "pedidos"]].sum()
    camp, desaf = por_cliente.loc["campeao"], por_cliente.loc["desafiante"]

    def medida(grupo, sorteio):
        return pegas_por_100(grupo["pegas"].to_numpy()[sorteio], grupo["pedidos"].to_numpy()[sorteio])

    observada = medida(desaf, np.arange(len(desaf))) - medida(camp, np.arange(len(camp)))
    diferencas = [medida(desaf, rng.integers(0, len(desaf), len(desaf)))
                  - medida(camp, rng.integers(0, len(camp), len(camp))) for _ in range(n)]
    baixo, alto = np.percentile(diferencas, [2.5, 97.5])
    return float(observada), float(baixo), float(alto)
```

O **bootstrap** refaz o experimento 2000 vezes com os dados que você tem: sorteia clientes com
reposição e recalcula a diferença. Se 95% dessas diferenças ficam acima de zero, o desafiante é
melhor. Se o intervalo pega o zero, não dá para dizer.

### 6.6 O veredito

```bash
make analise
```

O canary mostra o desafiante pegando cerca de 3 fraudes a mais a cada 100 pedidos, mas o intervalo
vai de um número negativo a um positivo: **inconclusivo**. A sombra, que viu os dois modelos nos
mesmos pedidos, já tinha dito que a diferença é zero. Os clientes do grupo do desafiante tiveram,
por acaso, mais fraude.

Com 10% de uma semana, o acaso fala mais alto que o modelo. O canary serve para ver o desafiante
atendendo de verdade com risco pequeno; para comparar os modelos, a sombra é mais forte.

### 6.7 Desligar o experimento

```bash
make experimento modo=nenhum
```

Tudo volta para o campeão, e o `mlops_desafiante` sai do ar. O campeão fica: não se troca um modelo
por uma diferença que cabe no acaso.

### 6.8 A prova

```bash
make conferir e=6
```

## ✅ A prova

```text
  ✅ o @challenger é a versão 7, do make treinar com treino/desafiante.yaml (logistica_l1)
  ✅ o treino/ab.py acerta os 3 experimentos inventados (igual, melhor e clientes agrupados)
  ✅ sombra: a versão 7 pontuou 1481 de 1481 pedidos, e nenhum cliente viu a resposta dela
  ✅ canary: 8,9% dos clientes (combinado: 10%) foram para o desafiante, e nenhum trocou de grupo
  ✅ análise: a sombra diz inconclusivo (0,00 por 100); o canary, inconclusivo (IC -1,69 a 8,43)

✅ Etapa 6 concluída!
```

(O número da versão depende de quantas vezes você rodou o `make treinar`.)

## 🧪 Experimente errar

* Com o canary ligado, pergunte ao proxy por alguns clientes, duas vezes:

  ```bash
  for c in 1 2 3 4 5 6 7 8 9 10 11 12; do curl -s -H "X-Cliente: $c" http://localhost:8200/modelo | grep -o '"versao":"[0-9]*"'; done
  ```

  Os mesmos clientes caem sempre na mesma versão.
* No `treino/ab.py`, sorteie **pedidos** em vez de clientes e rode `make conferir e=6`. Com poucos
  clientes de muitos pedidos, o intervalo fica estreito demais: ele finge uma certeza que o
  experimento não tem.
* `make experimento modo=canary p=50`, `make trafego` e `make analise`: com metade dos clientes, o
  intervalo fica mais estreito? (Depois, `make experimento modo=nenhum`.)

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `não há @challenger no registry` | `make treinar receita=treino/desafiante.yaml` |
| `a produção ainda não está no proxy` | Faça a etapa 5 (`make deploy`) |
| `o mlops_desafiante não ficou saudável` | `make logs s=desafiante` |
| `o nginx recusou a configuração do experimento` | Nada mudou para os clientes. `make logs s=proxy` |
| `o @challenger não é a versão treinada com o treino/desafiante.yaml de agora` | A receita mudou depois do treino: `make treinar receita=treino/desafiante.yaml` |
| `o treino/ab.py errou ... experimentos inventados` | A linha diz qual experimento falhou: compare com o roteiro |
| `o tráfego ou o treino/ab.py mudaram depois da última análise` | `make analise` |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=6` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei a diferença entre sombra e canary, e o risco de cada uma
* [ ] Sei por que o canary sorteia clientes, e não pedidos
* [ ] Sei ler um intervalo de confiança que pega o zero
* [ ] `make conferir e=6` deu ✅

---

# ➡️ Continue em [trilha/07_observabilidade/README.md](../07_observabilidade/README.md)
