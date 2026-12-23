# 4️⃣ O portão de promoção

> ⬅️ Anterior: [3. Pipeline reprodutível](../03_pipeline_reprodutivel/README.md) · [README principal](../../README.md) · Etapa 4 de 13

| | |
|---|---|
| **Onde** | o terminal, o seu editor e o MLflow (<http://localhost:5051>) |
| **Você constrói** | a regra automática que decide se um `@candidato` pode virar `@champion` |
| **A prova** | `make conferir e=4` |
| **Tempo** | 60 minutos |

## 🎯 Por que esta etapa existe

O `make treinar` da etapa 3 deixou uma versão como `@candidato`. Quem decide se ela vai para o ar?
Hoje, quem abrir o MLflow e mover o alias. Sem olhar nada, numa sexta à noite.

O **portão** é essa decisão escrita como código: as regras ficam num arquivo, as medidas são
tiradas sempre do mesmo jeito, nos mesmos pedidos para o candidato e para o campeão, e a decisão
fica gravada na versão. O `make promover` só aceita quem passou.

E acurácia não é a única regra. Um modelo melhor na validação pode ser lento demais para responder
no checkout, ou grande demais para caber na imagem.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal): *Maior acurácia nem sempre vence: escolhendo o
modelo para produção* e *Maturidade de MLOps, parte 1: nível 0 e nível 1*.

## ▶️ Passo a passo

### 4.1 O que o portão mede

O `make portao` (o código está em `liga/portao.py`) mede o `@candidato` e o `@champion` nos 1481
pedidos do conjunto de teste:

| Medida | Como |
|---|---|
| AP | a precisão média das notas, a medida principal da disciplina |
| fila | a fração dos pedidos acima do threshold da versão: o trabalho da equipe de revisão |
| latência p95 | o tempo de prever **um** pedido, 50 vezes: 95% levam até este valor |
| tamanho | o arquivo do modelo, que vai dentro da imagem |
| receita | o run guardou a receita (veio do `make treinar`)? |

Quem decide o que é bom o bastante são as suas regras.

### 4.2 As regras

Crie o arquivo **`treino/portao.yaml`**:

<!-- arquivo: treino/portao.yaml -->
```yaml
# O portao: o que um @candidato precisa para virar @champion.
# make portao mede o candidato e o campeao nos mesmos pedidos (o conjunto de teste).

ap_minimo: 0.70            # o mesmo piso do testes/test_modelo.py
perda_maxima_de_ap: 0.01   # pode perder no maximo 0,01 de AP para o campeao de agora
fila_maxima: 0.15          # no maximo 15% dos pedidos na fila de revisao
latencia_p95_ms: 200       # 95% das previsoes de um pedido em ate 200 ms
tamanho_maximo_mb: 50      # o arquivo do modelo, que vai dentro da imagem
exige_receita: true        # so entra versao que se refaz (make treinar, etapa 3)
```

### 4.3 A decisão

Crie o arquivo **`treino/portao.py`**:

<!-- arquivo: treino/portao.py -->
```python
# -*- coding: utf-8 -*-
"""
O portao: as regras de treino/portao.yaml aplicadas as medidas do candidato.

    decidir(medidas, regras) -> lista de motivos para barrar (vazia = aprovado)

As medidas chegam prontas do make portao (liga/portao.py):

    ap               AP do candidato no teste
    ap_campeao       AP do @champion de agora, nos mesmos pedidos
    fila             fracao dos pedidos do teste acima do threshold do candidato
    latencia_p95_ms  95% das previsoes de um pedido levam ate isto
    tamanho_mb       o tamanho do arquivo do modelo
    tem_receita      o run guardou a receita (veio do make treinar)
"""


def decidir(m, regras):
    motivos = []
    if m["ap"] < regras["ap_minimo"]:
        motivos.append("AP %.3f abaixo do mínimo %.2f" % (m["ap"], regras["ap_minimo"]))
    if m["ap_campeao"] - m["ap"] > regras["perda_maxima_de_ap"]:
        motivos.append("perde %.3f de AP para o campeão (o máximo é %.2f)"
                       % (m["ap_campeao"] - m["ap"], regras["perda_maxima_de_ap"]))
    if m["fila"] > regras["fila_maxima"]:
        motivos.append("manda %.0f%% dos pedidos para revisão (o máximo é %.0f%%)"
                       % (100 * m["fila"], 100 * regras["fila_maxima"]))
    if m["latencia_p95_ms"] > regras["latencia_p95_ms"]:
        motivos.append("p95 de %.0f ms por pedido (o máximo é %d ms)" % (m["latencia_p95_ms"], regras["latencia_p95_ms"]))
    if m["tamanho_mb"] > regras["tamanho_maximo_mb"]:
        motivos.append("o modelo tem %.0f MB (o máximo é %d MB)" % (m["tamanho_mb"], regras["tamanho_maximo_mb"]))
    if regras["exige_receita"] and not m["tem_receita"]:
        motivos.append("não guardou a receita: ninguém consegue refazer esta versão")
    return motivos
```

Cada regra vira um `if` que, quando a regra é quebrada, acrescenta um motivo. Nenhum motivo:
aprovado. A decisão não sabe de onde vieram as medidas, e por isso é fácil de testar: a prova
inventa oito candidatos, cada um com um defeito só, e confere se o seu `decidir` acerta todos.

### 4.4 O candidato da etapa 3

```bash
make portao
```

O candidato da etapa 3 é o `@champion` refeito: a mesma AP, a mesma fila, o mesmo tamanho. Ele
passa. A diferença está na última linha: ele tem receita, e o campeão não.

No MLflow, abra **Models**, o modelo `antifraude` e a versão do candidato: a decisão está nas tags
`portao`, `portao_motivos`, `portao_contra` e `portao_medidas`.

### 4.5 Um candidato ruim

Alguém achou que folhas maiores evitariam o overfitting e exagerou. Faça uma cópia da receita:

```bash
cp treino/params.yaml treino/ruim.yaml
```

Abra **`treino/ruim.yaml`** e troque `min_samples_leaf: 3` por `min_samples_leaf: 200`. Depois:

```bash
make treinar receita=treino/ruim.yaml
make portao
```

Barrado, com três motivos. O comando termina com erro de propósito: num pipeline automático (a
etapa 8 monta um), é o erro que para o caminho até a produção. Tente mesmo assim:

```bash
make promover
```

### 4.6 O candidato bom vai para o ar

```bash
make treinar
make portao
make promover
```

O `make promover` move o `@champion` para o candidato, guarda o campeão que sai como `@anterior`
e põe a versão nova no ar: exporta, monta a imagem e troca o container do serviço. Confira:

```bash
curl -s http://localhost:8200/modelo
```

Repare no fim do `make promover`: enquanto o container troca, o serviço fica alguns segundos fora
do ar. Com pedidos chegando, isso são erros no checkout. A etapa 5 resolve.

### 4.7 A prova

```bash
make conferir e=4
```

## ✅ A prova

```text
  ✅ treino/portao.yaml: AP ≥ 0,70, perda ≤ 0,01, fila ≤ 15%, p95 ≤ 200 ms, ≤ 50 MB, com receita
  ✅ o decidir acerta os 8 candidatos inventados (1 defeito em cada)
  ✅ o portão barrou a versão 5: AP 0.381 abaixo do mínimo 0.70
  ✅ a versão 6 passou pelo portão e é o @champion; a 1 ficou como @anterior
  ✅ o serviço (porta 8200) está com o @champion, a versão 6

✅ Etapa 4 concluída!
```

(Os números das versões dependem de quantas vezes você rodou o `make treinar`.)

## 🧪 Experimente errar

* Mais árvores dão um modelo melhor? Faça `cp treino/params.yaml treino/grande.yaml`, troque
  `n_estimators: 300` por `n_estimators: 1500` e rode `make treinar receita=treino/grande.yaml` e
  `make portao`. Na validação ele ganha; no portão, não cabe. Depois, `make treinar` devolve o
  `@candidato` para a receita boa.
* Apague o `if` do tamanho no `treino/portao.py` e rode `make conferir e=4`. Que candidato
  inventado passa sem dever? Ponha o `if` de volta.
* Rode `make treinar` e, sem o portão, `make promover`.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `o arquivo treino/portao.yaml não existe` | Seção 4.2 |
| `ModuleNotFoundError: No module named 'treino.portao'` | Falta o arquivo `treino/portao.py` (seção 4.3) |
| `o decidir errou ... candidatos inventados` | A linha diz qual regra falhou: confira o `if` dela |
| O candidato bom é barrado pela latência | A sua máquina é mais lenta: o limite é seu. Suba `latencia_p95_ms` e rode `make portao` |
| `o @candidato já é o @champion` | Não há o que decidir: `make treinar` registra um candidato novo |
| `o @champion mudou depois do portão` | `make portao` de novo, contra o campeão de agora |
| `o @champion (versão N) não passou pelo portão` | O alias foi movido à mão: `make treinar`, `make portao` e `make promover` |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=4` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei por que a maior AP nem sempre vai para produção
* [ ] Sei onde a decisão do portão fica gravada
* [ ] Sei o que o `@anterior` guarda
* [ ] `make conferir e=4` deu ✅

---

# ➡️ Continue em [trilha/05_deploy_e_rollback/README.md](../05_deploy_e_rollback/README.md)
