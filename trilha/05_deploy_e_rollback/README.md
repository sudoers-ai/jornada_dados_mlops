# 5️⃣ Deploy e rollback

> ⬅️ Anterior: [4. O portão de promoção](../04_portao_de_promocao/README.md) · [README principal](../../README.md) · Etapa 5 de 13

| | |
|---|---|
| **Onde** | o terminal e o seu editor |
| **Você constrói** | duas versões da imagem no ar, atrás de um proxy, e a troca sem derrubar nada |
| **A prova** | `make conferir e=5` |
| **Tempo** | 60 minutos |

## 🎯 Por que esta etapa existe

O `make promover` da etapa 4 troca a versão recriando o container: para o velho, sobe o novo.
Entre um e outro, ninguém atende. Numa loja, cada pedido que chega nesse intervalo é um checkout
travado.

O jeito clássico de não parar é ter **dois lugares** para a imagem, o **azul** e o **verde**, e
um **proxy** na frente. A versão nova sobe no lugar livre, ao lado da que está no ar. Só quando
ela está pronta o proxy passa a mandar os pedidos para ela. A antiga continua ligada, sem tráfego:
se a nova der problema, voltar é virar o proxy de novo, em menos de um segundo.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal): *Plataformas de dados e MLOps: modelo
versionado, API em dois cliques e autoescala* e *Maturidade de MLOps, parte 2: nível 2, teste A/B,
canary e rollback*.

## ▶️ Passo a passo

### 5.1 Quanto custa a troca de hoje

```bash
make ensaio-ingenuo
```

O ensaio liga quatro "clientes" que mandam pedidos sem parar para o serviço (o código está em
`liga/carga.py`). Com eles rodando, troca a versão no ar pelo `@anterior` e volta para o
`@champion`, do jeito da etapa 4: recriando o container. No fim, conta os pedidos que falharam.

Algo como 40% dos pedidos falham. É o tempo de o container novo subir e carregar o modelo.

### 5.2 Azul, verde e o proxy

```text
                                 ┌──► azul    (a versão no ar)
  pedidos ──► proxy :8200 ───────┤
                                 └╌╌► verde   (a próxima, ou a anterior: ligada, sem tráfego)
```

* O **proxy** é um nginx (`mlops_proxy`). A configuração está em `producao/nginx/default.conf`, e o
  slot que recebe os pedidos, numa linha só, em `producao/nginx/ativo.inc`.
* Os **slots** são dois containers da mesma imagem de produção: `mlops_azul` e `mlops_verde`.
* Para trocar, o arquivo `ativo.inc` é reescrito e o nginx recarrega (`nginx -s reload`). O reload
  não corta nada: os processos novos do nginx já usam o slot novo, e os velhos terminam os pedidos
  que estavam atendendo.

As peças estão prontas em `scripts/producao.sh`:

| Função | O que faz |
|---|---|
| `ativo` | o slot que recebe os pedidos (azul ou verde) |
| `outro azul` | o outro slot (o livre) |
| `subir_slot verde 7` | põe a imagem da versão 7 no slot verde |
| `esperar_saudavel verde` | espera o HEALTHCHECK da imagem dizer `healthy` (até 60 s) |
| `versao_respondida verde` | a versão que o slot responde em `/modelo` |
| `apontar verde` | o proxy passa a mandar os pedidos para o verde |

Montar as peças na ordem certa é com você.

### 5.3 O deploy

Crie o arquivo **`producao/deploy.sh`**:

<!-- arquivo: producao/deploy.sh -->
```bash
#!/usr/bin/env bash
# ==========================================================================
# make deploy v=N - poe a versao N no ar sem derrubar nada (azul/verde).
#
#   1. sobe a versao nova no slot livre, AO LADO da que esta no ar
#   2. espera o slot novo ficar saudavel (o HEALTHCHECK da imagem)
#   3. confere que ele responde a versao certa
#   4. vira o trafego: o proxy passa a mandar os pedidos para o slot novo
#
# O slot antigo continua ligado: e o rollback instantaneo (make rollback).
# Se algo falha nos passos 1 a 3, o trafego nunca saiu do slot antigo.
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/producao.sh          # ativo, outro, subir_slot, esperar_saudavel, versao_respondida, apontar

versao="${1:?uso: make deploy v=N}"
atual=$(ativo)
novo=$(outro "$atual")
echo "no ar: ${atual:-nenhum slot}  →  a versão ${versao} vai para o ${novo}"

echo "1/4 subindo a versão ${versao} no ${novo}"
subir_slot "$novo" "$versao"

echo "2/4 esperando o ${novo} ficar saudável"
if ! esperar_saudavel "$novo"; then
  echo "❌ o ${novo} não ficou saudável: o tráfego continua no ${atual:-mesmo lugar}"
  exit 1
fi

echo "3/4 conferindo a versão que o ${novo} responde"
respondida=$(versao_respondida "$novo")
if [ "$respondida" != "$versao" ]; then
  echo "❌ o ${novo} responde a versão ${respondida:-nenhuma}, e não a ${versao}: o tráfego continua onde estava"
  exit 1
fi

echo "4/4 virando o tráfego para o ${novo}"
apontar "$novo"
echo "✅ versão ${versao} no ar, no ${novo}. ${atual:+O ${atual} continua ligado: make rollback volta para ele na hora.}"
```

A ordem é tudo. O tráfego só muda no passo 4, depois de duas confirmações: o Docker diz que o slot
novo está saudável, e ele mesmo diz que versão carregou. Se qualquer uma falhar, o script para, e
os pedidos continuam indo para onde iam.

### 5.4 O primeiro deploy

```bash
make deploy
```

Sem `v=`, vai a versão que está em `servico/modelo` (o `@champion`). Nesta primeira vez o proxy
ainda não existe: o deploy sobe a versão no azul, e o proxy assume a porta 8200 no lugar do
`mlops_servico` da etapa 1. É a última vez que o serviço sai do ar numa troca.

```bash
make producao
curl -s http://localhost:8200/modelo
```

### 5.5 O ensaio

```bash
make ensaio
```

O mesmo ensaio do 5.1, agora pelo proxy: o seu `deploy.sh` põe o `@anterior` no slot livre e
vira o tráfego para ele; depois o rollback volta para o `@champion`. As versões que responderam
mudam duas vezes, e nenhum pedido falha.

### 5.6 O rollback

A versão nova deu problema? Volte:

```bash
make rollback
```

São três passos, todos em `scripts/rollback.sh`: o proxy vira para o outro slot (que continua
ligado, por isso é na hora), o registry acompanha (o `@champion` volta para a versão desse slot e
a que saiu fica como `@anterior`) e o `servico/modelo` é exportado de novo. Rode `make producao`
para ver os slots, e `make rollback` mais uma vez para voltar ao campeão de antes.

### 5.7 E o make promover?

A partir de agora, o `make promover` da etapa 4 termina chamando o seu `producao/deploy.sh`, e
não recriando o container. O portão decide; o deploy azul/verde põe no ar.

### 5.8 A prova

```bash
make conferir e=5
```

## ✅ A prova

```text
  ✅ o proxy manda os pedidos para o slot azul, com o @champion (versão 6), saudável
  ✅ pela porta 8200 (o proxy), /modelo responde a versão 6
  ✅ o slot verde continua ligado com a versão 1: o rollback é instantâneo
  ✅ ensaio: 392 pedidos, 6 → 1 → 6, e nenhum falhou (a troca da etapa 4 perdeu 306)

✅ Etapa 5 concluída!
```

(Os números das versões e dos pedidos variam.)

## 🧪 Experimente errar

* O deploy apressado: no `producao/deploy.sh`, apague os passos 2 e 3 (das linhas `echo "2/4` até
  antes de `echo "4/4`) e rode `make ensaio`. O proxy manda pedidos para um slot que ainda está
  carregando o modelo. Ponha os passos de volta e rode `make ensaio` de novo: a prova olha o último.
* `make deploy v=99`: a versão não existe. O que acontece com o tráfego?
* Pare o slot que recebe os pedidos (`docker stop mlops_azul`, ou `mlops_verde`; o `make producao`
  diz qual) e rode `curl -s http://localhost:8200/modelo`. Depois, `make rollback`: o outro slot
  assume na hora, com o campeão de antes. Para voltar ao seu, `make producao` (religa o slot
  parado) e `make rollback` de novo.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `desde a etapa 5 a produção está no proxy` | O `make servir` é da etapa 1: agora é `make deploy v=N` |
| `a imagem ...:vN não existe` | `make exportar` e `make imagem` da versão, ou `make promover` |
| `o verde não ficou saudável` (ou azul) | `make logs s=verde`: a imagem nova não carrega |
| `o proxy não subiu` | `make logs s=proxy`. A porta 8200 está livre? (`make verificar`) |
| Depois de um `make derruba`, a porta 8200 não responde | `make subir` religa a produção; ou `make producao` |
| `o producao/deploy.sh mudou depois do último ensaio` | `make ensaio` de novo |
| `no último ensaio, N pedidos falharam` | O `deploy.sh` vira o tráfego antes do slot novo estar saudável? |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=5` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei por que recriar o container derruba pedidos
* [ ] Sei a ordem do deploy azul/verde e por que o tráfego muda por último
* [ ] Sei por que o rollback azul/verde é instantâneo
* [ ] `make conferir e=5` deu ✅

---

# ➡️ Continue em [trilha/06_shadow_canary_ab/README.md](../06_shadow_canary_ab/README.md)
