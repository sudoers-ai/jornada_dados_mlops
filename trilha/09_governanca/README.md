# 9️⃣ Governança e LGPD

> ⬅️ Anterior: [8. Drift e o gatilho de retreino](../08_drift_e_retreino/README.md) · [README principal](../../README.md) · Etapa 9 de 13

| | |
|---|---|
| **Onde** | o terminal, o seu editor e o MLflow |
| **Você constrói** | a ficha do modelo, o model card gerado do registry e o pseudônimo que tira o `id_pessoa` dos logs |
| **A prova** | `make conferir e=9` |
| **Tempo** | 60 minutos |

## 🎯 Por que esta etapa existe

Um dia alguém pergunta. Pode ser a auditoria interna, o jurídico, a ANPD ou um cliente que teve o
pedido segurado. As perguntas são sempre estas três:

1. **quem pôs este modelo no ar, quando e por quê?**
2. **o que este modelo faz, com que dados, e quem responde por ele?**
3. **que dado pessoal ficou guardado, onde e por quanto tempo?**

Se a resposta depende de alguém lembrar, ela não existe. Nesta etapa, as três ficam por escrito:
uma **trilha de auditoria** que o banco não deixa apagar, um **model card** que sai do registry
sem ser escrito à mão, e um **pseudônimo** no lugar do `id_pessoa` em tudo o que a produção grava.

> Este roteiro não é aconselhamento jurídico. A base legal e o prazo de retenção de um modelo de
> verdade são decididos com o encarregado de dados (DPO) da empresa; aqui, um exemplo.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal):

- *Governança em MLOps: auditoria, histórico de decisões, LGPD e explicabilidade*
- *Cientista de dados só tem ambiente de produção: o risco de trabalhar com dados reais*

## ▶️ Passo a passo

### 9.1 A trilha que já existia

```bash
make auditoria
```

Desde a etapa 3, cada troca de alias feita pelos comandos da jornada (`make treinar`,
`make promover`, `make rollback` e o gatilho do vigia) deixou uma linha na tabela
`governanca.trilha`: quando, quem, qual alias, de que versão para qual, e por quê.

```text
  quando (UTC)        quem           alias       de → para por quê
  2026-12-11 21:19:55 ana            @candidato  3 → 4     make treinar receita=treino/params.yaml
  2026-12-11 21:20:42 ana            @champion   1 → 6     make promover: o portão aprovou em ..., contra a versão 1
  2026-12-11 21:27:14 ana            @champion   6 → 8     make promover: ... (gatilho do vigia: a fila da semana foi de 41,4% ...)
```

O **quem** é o seu nome no git (`git config user.name`), que os comandos mandam junto. O **por
quê** sai do próprio comando: a receita do treino, a decisão do portão, o motivo do vigia.

No fim, a auditoria compara a trilha com os aliases de agora no MLflow. Por enquanto, tudo bate.

### 9.2 Uma troca por fora

Abra o MLflow em <http://localhost:5051>, menu **Models**, modelo `antifraude`. Clique numa versão
antiga (a 1, por exemplo), e em **Aliases**, acrescente `challenger`. O MLflow aceita: ele não
pergunta quem é você nem por quê.

```bash
make auditoria
```

```text
  ⚠️  @challenger no MLflow: 1; na trilha: 7. Mudou por fora (pela interface do MLflow?)
```

Há dois caminhos. Se a troca foi um engano, desfaça: volte o `challenger` para a versão de antes
pela mesma tela, e rode `make auditoria` de novo. Se a troca era para ficar, assuma por escrito:
`make assumir alias=challenger motivo="..."` põe na trilha quem assumiu e por quê.

Aqui, desfaça: a etapa 6 precisa do `@challenger` na versão treinada com o
`treino/desafiante.yaml`.

### 9.3 A trilha não se apaga

```bash
make psql
```

No `psql`, tente apagar a trilha:

```sql
DELETE FROM governanca.trilha;
```

```text
ERROR:  a trilha de auditoria só aceita INSERT (DELETE recusado)
```

Um gatilho (*trigger*) do PostgreSQL recusa `UPDATE`, `DELETE` e `TRUNCATE` na tabela. Uma trilha
que quem errou pode editar não prova nada. Saia com `\q`.

### 9.4 A ficha

O registry sabe os números, a receita, o portão e a imagem. Não sabe para que o modelo serve, quem
responde por ele e o que ele faz com dado pessoal: isso, só uma pessoa sabe. Crie o arquivo
**`governanca/ficha.yaml`**:

<!-- arquivo: governanca/ficha.yaml -->
```yaml
# A ficha do antifraude: a parte do model card que o registry nao sabe.
# Os numeros, a receita, o portao e a trilha o make model-card busca sozinho.

finalidade: >
  Separar, entre os pedidos do e-commerce da Liga, os que a equipe
  antifraude revisa antes de liberar a entrega.

dono: equipe de dados da Liga            # quem responde pelo modelo
contato: dados@liga.example

decisao: >
  O modelo não recusa pedido: ele manda para a revisão. Quem aprova ou
  recusa é uma pessoa da equipe antifraude, e o cliente pode pedir que a
  decisão seja revista (LGPD, art. 20).

base_legal: legítimo interesse, na prevenção à fraude (LGPD, art. 7º, IX)

# o que acontece com cada dado pessoal que o pedido traz
dados_pessoais:
  id_pessoa: não entra no modelo; nos logs e na ml.producao, só o pseudônimo
  device_id: entra no modelo (target encoding); fica na ml.producao pelo prazo de retenção
  geohash5: vem no pedido e não entra no modelo; fica na ml.producao pelo prazo de retenção

retencao_dias: 90                        # depois disso, o make esquecer apaga a semana da ml.producao

limitacoes:
  - Treinado com pedidos de março a julho de 2026. Promoções mudam as notas (etapa 8).
  - A fila de revisão é calibrada para 10% dos pedidos; numa semana atípica, ela muda.
  - Não sabe nada de fraude que nunca apareceu no treino.

uso_proibido:
  - Recusar pedido sem revisão humana
  - Avaliar crédito, ou qualquer outra decisão sobre a pessoa
```

Três ideias da LGPD estão aí:

* **finalidade**: o dado é tratado para uma coisa dita (separar pedidos para revisão), e não para
  outra (o `uso_proibido`);
* **necessidade**: cada dado pessoal tem um uso. O `id_pessoa` não entra no modelo, e por isso
  não precisa ficar guardado como ele é;
* **revisão de decisão automatizada** (art. 20): aqui, o modelo não decide sozinho. Ele manda para
  uma pessoa.

### 9.5 O model card

```bash
make model-card
```

Abra o arquivo `governanca/model_card.md`. Ele junta a ficha com o que o registry e a trilha
sabem: o threshold e de onde ele saiu, a AP e a fila medidas pelo portão, o período e a
impressão digital dos dados, o commit, a imagem, e o histórico de aliases da versão. O mesmo
arquivo foi para os artefatos do run da versão, no MLflow.

Ninguém escreve número à mão. Na próxima promoção, `make model-card` gera o card da versão nova.

### 9.6 Onde está o id_pessoa?

```bash
make varrer
```

A varredura procura o `id_pessoa` de verdade nos logs dos containers da produção, nos fatos
(`.fatos/`) e na tabela `ml.producao`:

```text
  ❌ log do container mlops_proxy             186 linhas com cliente,   186 com o id_pessoa
  ❌ .fatos/proxy_canary.jsonl               1481 linhas com cliente,  1481 com o id_pessoa
  ❌ .fatos/trafego_canary.json              1481 linhas com cliente,  1481 com o id_pessoa
  ❌ tabela ml.producao                       186 linhas com cliente,   186 com o id_pessoa
```

Desde a etapa 6, o checkout manda o `id_pessoa` no cabeçalho `X-Cliente`, para o canary sortear
pelo cliente. E o proxy anota o cabeçalho em cada linha do log. Ninguém pediu para guardar o id;
ele ficou guardado mesmo assim.

### 9.7 O pseudônimo

Crie o arquivo **`governanca/privacidade.py`**:

<!-- arquivo: governanca/privacidade.py -->
```python
# -*- coding: utf-8 -*-
"""
O pseudonimo: o id_pessoa nao sai do checkout.

    pseudonimo(valor, segredo) -> 16 letras hexadecimais

E um HMAC-SHA256. O mesmo cliente da sempre o mesmo pseudonimo: o canary
continua sorteando pelo cliente, e a analise continua agrupando os pedidos de
cada um. Sem o segredo, ninguem volta do pseudonimo ao cliente.

Um sha256 sem segredo nao serve: os ids sao poucos, e basta calcular o sha256
de todos eles para achar cada um.
"""
import hashlib
import hmac


def pseudonimo(valor, segredo):
    return hmac.new(segredo.encode(), str(valor).encode(), hashlib.sha256).hexdigest()[:16]
```

O segredo fica no arquivo `.segredos/pseudonimo`, que nasce sozinho na primeira vez e fica fora do
git. A partir de agora, o checkout (`make trafego`, `make semana`) manda o pseudônimo no
`X-Cliente`, e a `ml.producao` grava o pseudônimo no lugar do `id_pessoa`. O mesmo cliente dá
sempre o mesmo pseudônimo: o canary continua sorteando pelo cliente, e a análise do A/B continua
agrupando os pedidos de cada um.

### 9.8 Esquecer o passado

O que já foi gravado continua com o id:

```bash
make esquecer
make varrer
```

O `make esquecer` troca o id pelo pseudônimo em `.fatos/` e na `ml.producao`, apaga da
`ml.producao` o que passou do prazo de retenção da ficha, e recria o container do proxy. O Docker
não edita log: o log antigo só vai embora com o container (o proxy fica cerca de um segundo fora do
ar). Agora a varredura sai limpa.

Mande uma semana nova e varra de novo:

```bash
make semana tipo=normal
make varrer
```

Continua limpa: o pseudônimo agora nasce no checkout.

### 9.9 A prova

```bash
make conferir e=9
```

## ✅ A prova

```text
  ✅ a trilha explica os aliases de agora: o @champion é a 9 desde 11/12 21:28, por ana (make promover: ...)
  ✅ a trilha só aceita INSERT: o banco recusou o DELETE (15 trocas anotadas)
  ✅ governanca/ficha.yaml: dono, base legal, 3 dados pessoais, retenção de 90 dias
  ✅ model card da versão 9 (@champion), gerado do registry, em governanca/model_card.md e no run
  ✅ o pseudônimo é estável, depende do segredo e não é um sha256 sem segredo
  ✅ varredura limpa: 6110 linhas com cliente em 5 lugares, e nenhuma com o id_pessoa

✅ Etapa 9 concluída!
```

(As versões, as datas e as contagens dependem do seu caminho até aqui.)

## 🧪 Experimente errar

* Troque o corpo do `pseudonimo` por `return hashlib.sha256(str(valor).encode()).hexdigest()[:16]`
  e rode `make conferir e=9`. Sem segredo, qualquer um calcula o sha256 dos poucos milhares de
  `id_pessoa` e acha cada cliente: é um disfarce, e não um pseudônimo.
* Mude o `retencao_dias` da ficha e rode `make conferir e=9`: o model card ficou velho. Rode
  `make model-card`.
* O `geohash5` não entra no modelo, e mesmo assim fica na `ml.producao`. Pela ideia de
  necessidade, ele deveria ficar? Escreva a sua resposta na ficha.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `a trilha não explica @...` | Alguém mexeu num alias por fora: desfaça pela interface do MLflow, ou `make assumir alias=... motivo="..."` |
| `a última troca do @champion não diz quem foi` | Rode os comandos pelo `make`, que manda o seu `git config user.name` |
| `o arquivo governanca/ficha.yaml não existe` ou `falta ...` | Seção 9.4: compare a ficha com o roteiro |
| `falta o model card` ou `o model card é de outra versão` | `make model-card` |
| `a ficha ou o @champion mudaram depois do model card` | `make model-card` |
| `o governanca/privacidade.py não faz um pseudônimo seguro` | A linha seguinte diz o que falhou: compare com o roteiro |
| `a varredura achou o id_pessoa em: ...` | `make esquecer` e `make varrer` |
| `chegou tráfego depois da última varredura` | `make varrer` |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=9` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei responder quem pôs o `@champion` no ar, quando e por quê, sem perguntar a ninguém
* [ ] Sei o que do model card vem do registry, e o que vem de uma pessoa
* [ ] Sei por que um sha256 sem segredo não protege o `id_pessoa`
* [ ] `make conferir e=9` deu ✅

<!-- videos:inicio -->
## 🎬 Vídeos desta etapa

- [Aula 02 - Governança de Dados](https://www.youtube.com/watch?v=SaSXiymcBUE)
- [Governança de Machine Learning importa!](https://www.youtube.com/shorts/tRqdzuiGugA) — corte rápido
<!-- videos:fim -->

---

# ➡️ Continue em [trilha/10_seguranca/README.md](../10_seguranca/README.md)
