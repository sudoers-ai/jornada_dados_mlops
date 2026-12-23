# 8️⃣ Drift e o gatilho de retreino

> ⬅️ Anterior: [7. Observabilidade: Prometheus e Grafana](../07_observabilidade/README.md) · [README principal](../../README.md) · Etapa 8 de 13

| | |
|---|---|
| **Onde** | o terminal e o seu editor |
| **Você constrói** | o vigia que olha a semana que chegou e o gatilho que treina, passa no portão e promove |
| **A prova** | `make conferir e=8` |
| **Tempo** | 60 minutos |

## 🎯 Por que esta etapa existe

Na etapa 11 de `jornada_dados_ml`, você viu duas semanas. Na normal, várias colunas deram alarme de
PSI, e quase todas por causa do calendário: `qtd_pedidos_total` só cresce. Na promoção simulada, o
valor dos pedidos dobrou, o cartão de crédito dominou, e a fila de revisão explodiu, sem a fraude
ter mudado.

Quem olha isso toda semana? Nesta etapa, um **vigia**:

1. olha a semana que chegou: a fila de revisão, o PSI de cada coluna e o das notas;
2. decide, com regras que **você** escreve, se é para agir;
3. se for, dispara o **gatilho**: `make treinar`, `make portao` e `make promover`, nessa ordem.
   Nenhum passo pula o anterior: um retreino barrado pelo portão não vai ao ar.

E o que se treina, se a semana nova não tem rótulos? Ninguém sabe ainda quais pedidos eram fraude:
o modelo não tem o que aprender com ela. O que a semana diz é **onde ficam as notas**. O retreino
desta etapa é uma **recalibração**: o mesmo modelo, com o threshold tirado das notas da semana,
para a fila voltar ao tamanho da equipe. O retreino com dados novos espera os rótulos chegarem.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal):

- *Data drift x concept drift: quando e quem retreina o modelo*
- *AutoML e o futuro do MLOps: pipelines que se retreinam sozinhos*

## ▶️ Passo a passo

### 8.1 A semana chega

```bash
make semana tipo=normal
```

Os 186 pedidos da última semana (a partição `sem_rotulo`) passam pelo proxy, como no checkout. Cada
pedido e a nota que recebeu ficam na tabela `ml.producao`, que é de onde o vigia lê. A fila de
revisão da semana fica perto de 14%: acima dos 10% planejados, como na etapa 11 de
`jornada_dados_ml`, mas dentro do que a equipe aguenta.

### 8.2 As regras do vigia

Crie o arquivo **`treino/vigia.yaml`**:

<!-- arquivo: treino/vigia.yaml -->
```yaml
# O vigia: o que olhar na semana que chegou, e quando agir.
# make vigiar compara a semana (a tabela ml.producao) com o treino e chama
# o seu treino/vigia.py.

# colunas que mudam com o calendario: so crescem, ou mudam junto com as que
# crescem. O alarme delas e esperado e nao quer dizer que o mundo mudou.
ignorar:
  - qtd_pedidos_total
  - qtd_dispositivos
  - dias_de_cadastro
  - valor_medio_pedido
  - dias_desde_ultimo_pedido
  - is_dispositivo_novo

psi_maximo: 0.25             # acima disso, a coluna mudou (a regra de bolso do mercado)
fila_minima: 0.05            # abaixo, a equipe fica parada
fila_maxima: 0.15            # acima, a fila nao fecha no dia
acao: treino/retreino.yaml   # a receita que o gatilho treina
```

As seis colunas de `ignorar` são as do calendário: o alarme delas é verdadeiro, mas não quer dizer
que os clientes mudaram. A `acao` é a receita que o gatilho treina; você a escreve na seção 8.5.

### 8.3 O vigia

Crie o arquivo **`treino/vigia.py`**:

<!-- arquivo: treino/vigia.py -->
```python
# -*- coding: utf-8 -*-
"""
O vigia: a semana que chegou pede acao?

    decidir(relatorio, regras) -> motivos para agir (lista vazia = nada a fazer)
    avisos(relatorio, regras)  -> as colunas que mudaram de verdade

O relatorio chega pronto do make vigiar (liga/vigia.py):

    fila       a fracao dos pedidos da semana que o modelo mandou revisar
    psi        {coluna: PSI da semana contra o treino}
    psi_nota   o PSI das notas da semana contra as notas do teste
    pedidos    quantos pedidos a semana teve

Quem decide a acao e a fila: e o que a equipe sente. As colunas explicam o
porque, e viram aviso.
"""


def pct(x):
    return ("%.1f%%" % (100 * x)).replace(".", ",")


def decidir(r, regras):
    motivos = []
    if r["fila"] > regras["fila_maxima"]:
        motivos.append("a fila da semana foi de %s (o máximo é %s)" % (pct(r["fila"]), pct(regras["fila_maxima"])))
    if r["fila"] < regras["fila_minima"]:
        motivos.append("a fila da semana foi de %s (o mínimo é %s)" % (pct(r["fila"]), pct(regras["fila_minima"])))
    return motivos


def avisos(r, regras):
    mudaram = [(c, v) for c, v in r["psi"].items() if c not in regras["ignorar"] and v > regras["psi_maximo"]]
    mudaram.sort(key=lambda cv: -cv[1])
    return ["%s mudou (PSI %s)" % (c, ("%.2f" % v).replace(".", ",")) for c, v in mudaram]
```

Repare em quem decide. Uma coluna que mudou é um sinal, e não um motivo: o `valor_total` pode dobrar
numa promoção sem que a fila mude, e aí retreinar não muda nada. A fila é o que a equipe sente, e é
ela que manda agir. As colunas que mudaram viram **aviso**, para quem for investigar.

### 8.4 A semana normal pelo vigia

```bash
make vigiar
```

O vigia mostra a fila da semana (14%, dentro das regras), o PSI das notas e as colunas com PSI
acima de 0,25: as quatro que aparecem são do calendário, e ficam marcadas como ignoradas. Nenhum
aviso, nada a fazer.

Abra o MLflow em <http://localhost:5051>: há um experimento novo, o **vigia**. Cada vez que o vigia
roda, fica um run com o que ele viu (a fila, o PSI de cada coluna) e o que decidiu (a tag
`decisao`). É o diário de bordo do modelo.

### 8.5 A receita da ação

Crie o arquivo **`treino/retreino.yaml`**:

<!-- arquivo: treino/retreino.yaml -->
```yaml
# O retreino do gatilho (etapa 8): a receita do campeao, com o threshold
# tirado das notas da SEMANA que chegou, e nao da validacao.
#
# A semana nova nao tem rotulos (ninguem sabe ainda quais eram fraude): o
# modelo nao tem o que aprender com ela. O que se ajusta e o corte, para a
# fila voltar ao tamanho da equipe.

modelo: random_forest

hiperparametros:
  n_estimators: 300
  min_samples_leaf: 3

semente: 0

dados:
  particoes: [treino]

threshold:
  fila: 0.10
  referencia: semana           # o corte sai das notas da semana em ml.producao

alias: candidato               # e o portao da etapa 4 que decide
```

É a receita do campeão, com uma linha nova: `referencia: semana`. O seu `treino/treinar.py` ainda
não sabe o que fazer com ela. Abra-o e, no passo 3, logo depois do `fit`, acrescente as duas linhas
do `if`:

```python
    # 3. o modelo final, com todos os dados da receita
    modelo = pipe.fit(X, y)
    if receita["threshold"].get("referencia") == "semana":     # etapa 8: o corte sai da semana que chegou
        threshold = rc.corte_da_semana(modelo, receita["threshold"]["fila"])
```

O `rc.corte_da_semana` pontua os pedidos da `ml.producao` com o modelo novo e devolve o corte que
deixa 10% deles para a revisão. E as impressões digitais do run (etapa 3) passam a guardar também
de que semana o corte saiu (a tag `semana_sha256`).

### 8.6 A promoção

```bash
make semana tipo=promocao
```

A mesma semana, com a promoção da etapa 11 de `jornada_dados_ml`: o valor dobrado e metade dos
pedidos no cartão de crédito. A fila passa de 40%. Se o Grafana da etapa 7 estiver aberto, a nota
média e a fila de revisão sobem juntas.

```bash
make vigiar
```

Agora o vigia avisa que o `valor_total` e a `forma_pagamento` mudaram, e manda agir pela fila. O
gatilho roda sozinho, nesta ordem:

1. `make treinar receita=treino/retreino.yaml`: o mesmo modelo, com o corte tirado da semana. A
   versão nova nasce como `@candidato`;
2. `make portao`: a AP é a mesma do campeão (é o mesmo modelo), e a fila no teste cai, porque o
   corte subiu. Aprovado;
3. `make promover`: a versão nova vira `@champion` e vai para o slot livre, sem derrubar nada
   (etapa 5).

Leva menos de um minuto.

### 8.7 A mesma semana, com a versão nova

A `ml.producao` guarda as notas da versão antiga. Mande a semana de novo, agora para a versão nova:

```bash
make semana tipo=promocao
make vigiar
```

A fila volta para perto de 10%: nada a fazer. Repare que o PSI das notas não mudou: o modelo é o
mesmo, e as notas da promoção continuam mais altas. O que mudou foi o corte.

### 8.8 A promoção acabou

Na semana seguinte, os pedidos voltam ao normal. Mas o corte continua o da promoção:

```bash
make semana tipo=normal
make vigiar
```

A fila cai para menos de 5%, e o vigia manda agir de novo, agora pela fila **mínima**: a equipe
ficaria parada, e fraude passaria sem revisão. O gatilho treina de novo com a mesma receita, e o
corte sai da semana normal. Um corte tirado de uma semana atípica só vale para ela.

### 8.9 A semana normal, com a versão nova

```bash
make semana tipo=normal
make vigiar
```

Fila perto de 10%, nada a fazer. O ciclo fechou: a promoção chegou, o vigia percebeu, o gatilho
ajustou, a promoção acabou, o vigia percebeu de novo. Ninguém mexeu em nada à mão, e cada passo
passou pelo portão e ficou no MLflow.

### 8.10 A prova

```bash
make conferir e=8
```

## ✅ A prova

```text
  ✅ treino/vigia.yaml: fila entre 5% e 15%, PSI máximo 0,25, 6 colunas do calendário ignoradas
  ✅ o treino/vigia.py acerta as 5 semanas inventadas (age pela fila; a coluna que mudou vira aviso)
  ✅ semana normal: fila de 14,0%, nada a fazer
  ✅ semana da promoção: fila de 41,4%; o gatilho treinou a versão 8, o portão aprovou e ela foi promovida
  ✅ a mesma semana com a versão 8: fila de 10,2%, nada a fazer
  ✅ a promoção acabou: fila de 4,8% na semana normal; o gatilho voltou o corte na versão 9
  ✅ a semana normal com a versão 9: fila de 10,2%, nada a fazer
  ✅ as versões 8 e 9 guardam de que semana saiu o corte (tag semana_sha256 no run)
  ✅ o MLflow guarda 5 vigias (experimento vigia): o que cada um viu e decidiu

✅ Etapa 8 concluída!
```

(O número da versão depende de quantas vezes você rodou o `make treinar`.)

## 🧪 Experimente errar

* Por que a seção 8.8 importa: com a versão da promoção no ar, o teste da fila da etapa 2 falha. No
  conjunto de teste, que são semanas normais, a fila dela fica em 4%, abaixo dos 5% que o
  `testes/test_modelo.py` exige. O teste está certo: aquele corte não serve para uma semana normal.
  (Se quiser ver, rode `make ci` entre as seções 8.7 e 8.8, e de novo depois da 8.9.)
* No `treino/vigia.py`, faça o `decidir` mandar agir também quando qualquer coluna passa do
  `psi_maximo`, e rode `make conferir e=8`. Com as colunas do calendário, o vigia retreinaria toda
  semana, sem nada ter mudado.
* No MLflow, experimento **vigia**, selecione os runs e clique em **Compare**: a métrica
  `psi_valor_total` da semana normal e a da promoção, lado a lado. É o histórico que mostra quando o
  mundo começou a mudar.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `a tabela ml.producao está vazia` | `make semana tipo=normal` |
| `a produção ainda não está no proxy` | Faça a etapa 5 (`make deploy`) |
| `o arquivo treino/vigia.yaml não existe` ou `treino/vigia.py não existe` | Seções 8.2 e 8.3 |
| `treino/vigia.yaml: falta ...` | Compare o arquivo com o roteiro |
| `a receita da ação (treino/retreino.yaml) não existe` | Seção 8.5 |
| `o seu treino/treinar.py ainda não sabe fazer isso` | As duas linhas do `if` da seção 8.5 |
| `o portão barrou o retreino` | O campeão continua no ar. A tabela do `make portao` diz qual regra barrou |
| `o treino/vigia.py errou ... semanas inventadas` | A linha diz qual semana falhou: compare com o roteiro |
| `o vigia ainda não rodou com as regras de agora` | Você mudou o `treino/vigia.yaml` ou o `treino/vigia.py`: refaça as seções 8.4 e 8.6 a 8.9 |
| `falta: ...` | A linha seguinte diz qual seção refazer, na ordem: promoção, a mesma semana, a semana normal duas vezes |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=8` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei por que uma coluna que mudou é um aviso, e não um motivo para retreinar
* [ ] Sei por que, sem rótulos, o que dá para ajustar é o corte
* [ ] Sei por que o gatilho passa pelo portão, e não direto para a produção
* [ ] Sei por que o corte da promoção tem que sair quando ela acaba
* [ ] `make conferir e=8` deu ✅

---

# ➡️ Continue em [trilha/09_governanca/README.md](../09_governanca/README.md)
