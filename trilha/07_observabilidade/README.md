# 7️⃣ Observabilidade: Prometheus e Grafana

> ⬅️ Anterior: [6. Shadow, canary e A/B](../06_shadow_canary_ab/README.md) · [README principal](../../README.md) · Etapa 7 de 13

| | |
|---|---|
| **Onde** | o terminal, o seu editor e o navegador |
| **Você constrói** | as regras de alerta do antifraude e os simulados que provam que elas disparam |
| **A prova** | `make conferir e=7` |
| **Tempo** | 60 minutos |

## 🎯 Por que esta etapa existe

Desde a etapa 5, o antifraude atende pelo proxy, com troca sem queda e rollback em segundos. Mas
ninguém olha para ele. Se a fila de revisão dobrar numa sexta à noite, a equipe só descobre na
segunda, com mil pedidos parados. Se um slot cair, só se descobre quando alguém tentar um deploy.

Observar um modelo em produção é responder a duas perguntas, o tempo todo:

1. **a API está bem?** Responde, e rápido?
2. **o modelo está bem?** As notas e a fila de revisão estão como no dia em que ele foi aprovado?

Nesta etapa, o **Prometheus** coleta os números de cada slot de 5 em 5 segundos, o **Grafana**
mostra esses números num painel, e as **regras de alerta** (que você escreve) avisam quando algo
sai do combinado. E um alerta que nunca foi testado não vale nada: você provoca os dois problemas
de propósito e cronometra o alerta.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal):

- *Monitorar aplicação, dados ou modelo: diferenças em MLOps*
- *Monitoramento de modelos: latência, recursos e alertas de drift*
- *Monitoramento de drift com SQL e dashboards: Prometheus, Grafana e Databricks*

## ▶️ Passo a passo

### 7.1 O que a imagem já conta

A imagem de produção tem um endereço que você ainda não usou, o `/metrics`. Pergunte ao proxy:

```bash
curl -s http://localhost:8200/metrics | grep "^antifraude_"
```

São três medidas, que o `servico/app.py` atualiza a cada pedido pontuado:

| Medida | Tipo | O que conta |
|---|---|---|
| `antifraude_predicoes_total` | contador | pedidos pontuados, por versão e por decisão (`revisar="sim"` ou `"nao"`) |
| `antifraude_probabilidade` | histograma | as notas que o modelo deu, em faixas |
| `antifraude_latencia_segundos` | histograma | o tempo para pontuar cada `POST /predict`, em faixas |

Um **contador** só cresce (ou volta a zero, se o container reiniciar). Um **histograma** conta
quantas observações caíram em cada faixa (`_bucket`), além da soma (`_sum`) e do total
(`_count`). Os números sozinhos dizem pouco: o que interessa é como eles mudam com o tempo.

### 7.2 O Prometheus e o Grafana

```bash
make observar
```

Sobem dois containers novos: o `mlops_prometheus` e o `mlops_grafana`. Abra o arquivo
`observabilidade/prometheus.yml`: de 5 em 5 segundos, o Prometheus pergunta o `/metrics` aos dois
slots, o azul e o verde, mesmo o que está sem tráfego, e guarda cada número com a hora.

Abra o Prometheus em <http://localhost:9190>, menu **Status → Target health**: os dois slots
aparecem como `UP`.

Abra o Grafana em <http://localhost:3100>. O painel **Antifraude em produção** já está lá. Por
enquanto, ele está quase vazio: falta tráfego.

### 7.3 O painel com tráfego

```bash
make trafego
```

São os 1481 pedidos do teste, pelo proxy, como na etapa 6, agora sem experimento ligado. Durante o
minuto em que ele roda, olhe o Grafana: os pedidos por segundo sobem, a fila de revisão fica perto
de 12% (abaixo da linha vermelha, que é o alerta de 15%), e a latência p95 aparece.

No Prometheus, menu **Query**, experimente a consulta da fila, em **PromQL**:

```text
sum(rate(antifraude_predicoes_total{revisar="sim"}[1m])) / sum(rate(antifraude_predicoes_total[1m]))
```

O `rate(...[1m])` transforma o contador, que só cresce, em pedidos por segundo no último minuto. A
divisão dá a fração que foi para a revisão. É a mesma consulta do painel **Fila de revisão**.

### 7.4 As regras de alerta

Crie o arquivo **`observabilidade/alertas.yml`**:

<!-- arquivo: observabilidade/alertas.yml -->
```yaml
# Os alertas do antifraude. O Prometheus avalia cada regra de 5 em 5 segundos;
# quando a expressao fica verdadeira pelo tempo do `for`, o alerta dispara.
groups:
  - name: antifraude
    rules:
      # a equipe revisa 10% dos pedidos; acima de 15%, a fila nao fecha no dia
      - alert: FilaDeRevisaoAlta
        expr: |
          sum(rate(antifraude_predicoes_total{revisar="sim"}[1m]))
            / sum(rate(antifraude_predicoes_total[1m])) > 0.15
        for: 30s
        labels:
          severidade: aviso
        annotations:
          resumo: "{{ $value | humanizePercentage }} dos pedidos estão indo para a revisão"

      # um slot que nao responde: se for o ativo, o checkout esta sem antifraude
      - alert: SlotForaDoAr
        expr: up{job="antifraude"} == 0
        for: 20s
        labels:
          severidade: critico
        annotations:
          resumo: "o slot {{ $labels.slot }} não responde ao Prometheus"

      # 95% dos pedidos tem que ser pontuados em ate meio segundo
      - alert: LatenciaAlta
        expr: |
          histogram_quantile(0.95,
            sum by (le) (rate(antifraude_latencia_segundos_bucket[1m]))) > 0.5
        for: 1m
        labels:
          severidade: aviso
        annotations:
          resumo: "p95 de {{ $value | humanizeDuration }} por pedido"
```

Cada regra tem uma expressão e um `for`. Quando a expressão fica verdadeira, o alerta fica
**pendente**; se ela continua verdadeira pelo tempo do `for`, ele **dispara**. O `for` evita que um
pico de dois segundos acorde alguém de madrugada.

O `up` é uma medida que o próprio Prometheus cria: 1 se conseguiu ler o `/metrics` do alvo, 0 se
não. A primeira regra olha para o **modelo**; a segunda, para a **API**; a terceira, para os dois.

```bash
make observar
```

Rodar de novo faz o Prometheus ler as regras outra vez. A saída lista as três. No Prometheus, menu
**Alerts**, elas aparecem como **Inactive**: nada de errado, por enquanto.

### 7.5 O simulado da fila

```bash
make incidente tipo=fila
```

O comando manda pelo proxy, sem parar, só os pedidos de fraude do conjunto de teste, e cronometra
quanto tempo o seu alerta leva para disparar. Enquanto ele roda, olhe o painel: a fila de revisão
sobe e passa a linha vermelha. No Prometheus, o alerta passa de **Inactive** a **Pending** e, 30
segundos depois, a **Firing**.

Leva menos de um minuto. O minuto do `rate(...[1m])` somado aos 30 segundos do `for` é o que separa
o começo do problema do aviso.

### 7.6 O simulado da queda

```bash
make incidente tipo=queda
```

O comando desliga o slot **sem tráfego** (os clientes não sentem nada), espera o alerta e liga o
slot de novo. No painel, o **Slots no ar** fica vermelho para um deles.

É o caso que ninguém nota sem alerta: o slot reserva cai na terça, e só se descobre na sexta,
quando o `make deploy` não consegue subir a versão nova nele.

### 7.7 A prova

```bash
make conferir e=7
```

## ✅ A prova

```text
  ✅ o Prometheus carregou as suas regras: FilaDeRevisaoAlta, SlotForaDoAr, LatenciaAlta
  ✅ o Prometheus lê o /metrics dos slots (azul ✓, verde ✓) e já contou 3990 pedidos pontuados
  ✅ o Grafana está no ar, com o painel 'Antifraude em produção' (porta 3100)
  ✅ simulado da fila de revisão: FilaDeRevisaoAlta disparou em 46 s
  ✅ simulado do slot fora do ar: SlotForaDoAr disparou em 28 s

✅ Etapa 7 concluída!
```

(Os pedidos contados e os segundos mudam de uma vez para outra.)

## 🧪 Experimente errar

* Troque o `> 0.15` da fila por `> 0.95`, rode `make observar` e `make incidente tipo=fila`: depois
  de 3 minutos só de fraude, nenhum alerta. Um limite errado é um alerta que nunca toca, e só o
  simulado mostra isso. (Volte o `> 0.15`, rode `make observar` e `make incidente tipo=fila` de
  novo: a prova olha o último simulado.)
* Coloque um TAB no começo de uma linha do `observabilidade/alertas.yml` e rode `make observar`: o
  Prometheus recusa o arquivo, diz a linha, e continua com as regras de antes.
* No Prometheus, menu **Query**, consulte `antifraude_predicoes_total` e depois
  `rate(antifraude_predicoes_total[1m])`. O primeiro só cresce; o segundo sobe com o tráfego e
  volta a zero quando ele acaba.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `o Prometheus não está no ar` | `make observar` |
| `o Prometheus recusou as regras` | A linha seguinte diz onde está o erro no `observabilidade/alertas.yml` |
| `falta regra de alerta para: ...` | Compare o `observabilidade/alertas.yml` com o roteiro e rode `make observar` |
| `o Prometheus não consegue ler o /metrics do slot ativo` | A imagem é de antes desta versão do repositório: `make imagem` e `make deploy` |
| `o alerta ... não disparou` | Confira a expressão e o `for` da regra, `make observar` e o `make incidente` de novo |
| `o observabilidade/alertas.yml mudou depois do simulado` | `make observar` e os dois `make incidente` de novo |
| `porta 9190` ou `3100` ocupada | Troque `PORTA_PROMETHEUS` ou `PORTA_GRAFANA` no `.env` |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=7` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei a diferença entre contador e histograma
* [ ] Sei por que o alerta tem `for`
* [ ] Sei por que vale vigiar também o slot sem tráfego
* [ ] `make conferir e=7` deu ✅

---

# ➡️ Continue em [trilha/08_drift_e_retreino/README.md](../08_drift_e_retreino/README.md)
