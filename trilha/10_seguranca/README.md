# 🔟 Segurança da cadeia

> ⬅️ Anterior: [9. Governança e LGPD](../09_governanca/README.md) · [README principal](../../README.md) · Etapa 10 de 13

> ⭐ **Extra (opcional):** pode seguir para a [11. Valor para o negócio](../11_valor_para_o_negocio/README.md).

| | |
|---|---|
| **Onde** | o terminal e o seu editor |
| **Você constrói** | o lock das bibliotecas com hash e a imagem que só instala o que confere |
| **A prova** | `make conferir e=10` |
| **Tempo** | 45 minutos |

## 🎯 Por que esta etapa existe

A imagem de produção carrega o seu código, o modelo e 30 bibliotecas que você não escreveu. Cada
uma veio de algum lugar, e o modelo é um arquivo que alguém pode trocar. Essa corrente, do PyPI ao
container, é a **cadeia de suprimentos** do modelo, e cada elo é uma porta de entrada.

Nesta etapa, três ataques de verdade, cada um num container descartável e sem rede:

1. **o pacote falso**: um `threadpoolctl` com o nome e a versão do verdadeiro, e código a mais;
2. **o pickle**: um "modelo" que roda um comando no instante em que é carregado;
3. **a pasta do modelo trocada**: o arquivo do modelo e o `modelo.json` que o descreve, trocados
   juntos.

O primeiro passa hoje. Você fecha a porta, e confere que os outros dois já estavam fechados.

> O "código malicioso" dos ataques só escreve um arquivo em `/tmp`, dentro de um container que é
> apagado logo depois: é o suficiente para provar que ele rodou.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal):

- *Segurança em MLOps: bibliotecas falsas e ataques a modelos*

## ▶️ Passo a passo

### 10.1 O pacote falso

```bash
make ataque tipo=pacote
```

O comando monta um `threadpoolctl` falso, da mesma versão que está no `servico/requirements.txt`,
e o oferece ao `pip`, como faria um espelho do PyPI comprometido. O `pip` confere o nome e a versão:
os dois batem. Ele instala, e importar o pacote roda o código do atacante:

```text
1. sem hash (pip install --no-deps -r requirements.txt, como até a etapa 9)
   💥 o pip instalou o falso, e importar o pacote rodou o código dele

2. com hash (pip install --require-hashes -r requirements.lock)
   ⚠️  não há servico/requirements.lock: nada confere o arquivo. Rode make travar (seção 10.2)
```

O `requirements.txt` diz **qual versão**. Falta dizer **qual arquivo**.

### 10.2 O lock

```bash
make travar
```

Abra o arquivo `servico/requirements.lock`. Cada pacote do `requirements.txt` aparece com os
**sha256** de todos os arquivos que o PyPI publicou para aquela versão: um por sistema e
processador. O `pip` baixa o arquivo certo para a sua máquina e só o instala se o sha256 dele
estiver na lista. Por isso são 406 hashes para 30 pacotes, e o mesmo lock serve no Linux, no Mac e
no Windows.

### 10.3 O Dockerfile

No seu `servico/Dockerfile`, troque o passo 2 para instalar do lock:

```dockerfile
COPY servico/requirements.lock /tmp/requirements.lock
RUN pip install --require-hashes --no-deps -r /tmp/requirements.lock && pip check
```

O `--require-hashes` faz o `pip` recusar qualquer arquivo cujo sha256 não esteja no lock, e
qualquer pacote sem hash.

### 10.4 A imagem nova, no ar

```bash
make imagem
make ci
make producao
```

O `make ci` roda de novo porque o Dockerfile mudou (etapa 2). O `make producao` mostra a versão que
está no ar. Ponha a imagem nova no ar, sem derrubar nada (etapa 5), com essa versão:

```bash
make deploy v=9
```

(Troque o 9 pela versão que o `make producao` mostrou.)

### 10.5 O pacote falso, de novo

```bash
make ataque tipo=pacote
```

```text
2. com hash (pip install --require-hashes -r requirements.lock)
   🛡️  o pip recusou: o sha256 do arquivo não está no lock
      Expected sha256 01080674ad7ac6182429c918a79de92da789bb448acc02fc0b620b1abd6b6137
      Got        e069195acb5be128d799e7d6eca4e04d9a950b7282e7a857c4199a1cef1b280d
```

O nome e a versão eram os certos; o conteúdo, não. Agora o build para.

### 10.6 O pickle

```bash
make ataque tipo=pickle
```

O jeito mais comum de salvar um modelo em Python é o `pickle` (o `joblib.dump` também é pickle por
baixo). Um arquivo pickle não guarda só dados: guarda **instruções** de como remontar o objeto, e
uma delas pode ser "rode este comando". Carregar um pickle de quem você não confia é rodar o código
dessa pessoa:

```text
pickle: 💥 carregar o modelo RODOU um comando: o pickle rodou este comando ao carregar o modelo
skops:  🛡️  recusou antes de montar qualquer objeto: Untrusted types found in the file: ['posix.system'].
```

O **skops**, o formato em que o MLflow e a imagem guardam o modelo desde `jornada_dados_ml`, só
monta os tipos de uma lista. O `posix.system` (o `os.system`) não está nela, e o arquivo é recusado antes
de qualquer objeto existir.

### 10.7 A pasta do modelo trocada

```bash
make ataque tipo=modelo
```

O atacante agora troca a pasta `servico/modelo` de uma imagem. Primeiro, só o arquivo do modelo:
a API não sobe, porque o sha256 não confere com o do `modelo.json`. Depois, um atacante mais
cuidadoso troca os dois: o arquivo e um `modelo.json` com o sha256 novo e o `posix.system` na
lista de tipos confiáveis.

```text
2. o arquivo trocado e o modelo.json "corrigido" (sha256 novo e os.system na lista de confiança)
   🛡️  a API não subiu: o modelo.json pede confiança em tipos que o código não conhece: posix.system
```

O sha256 protege de um arquivo corrompido, mas não de quem pode escrever na pasta: ele mora ao
lado do que protege. A lista de tipos que vale é a do **código** (`liga/confianca.py`), que vem com
a imagem. O `modelo.json` pode pedir; quem decide é o código.

### 10.8 A prova

```bash
make conferir e=10
```

## ✅ A prova

```text
  ✅ servico/requirements.lock: 30 pacotes, cada um com os sha256 do PyPI (406 no total)
  ✅ o servico/Dockerfile instala do lock, com --require-hashes
  ✅ a imagem no ar foi montada com o lock: os 30 pacotes dela estão no lock, com hash
  ✅ pacote falso: sem hash, ele rodou código ao ser importado; com o lock, o pip recusou
  ✅ pickle: carregar o modelo rodou um comando; o skops recusou o mesmo ataque (posix.system)
  ✅ pasta do modelo trocada: a API recusou o arquivo (sha256) e o modelo.json "corrigido" (lista do código)

✅ Etapa 10 concluída!
```

## 🧪 Experimente errar

* No `servico/requirements.lock`, troque um caractere de todos os hashes do `numpy` e rode
  `make imagem`: o build para no `pip install`. Rode `make travar` para refazer o lock.
* Mude a versão de um pacote no `servico/requirements.txt` e rode `make conferir e=10`: o lock não
  é mais o do requirements. (Volte a versão.)
* No Jupyter, rode `import skops.io as sio; sio.get_untrusted_types(file="servico/modelo/model.skops")`:
  a lista de tipos que o modelo de verdade pede. Todos estão no `liga/confianca.py`, que tem também
  os do `boosting`.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `falta o servico/requirements.lock` | `make travar` |
| `o PyPI não respondeu` | O `make travar` precisa de internet: tente de novo |
| `o servico/requirements.lock não é o do requirements.txt de agora` | `make travar` |
| `o servico/Dockerfile ainda instala sem conferir os hashes` | Seção 10.3 |
| `THESE PACKAGES DO NOT MATCH THE HASHES` no `make imagem` | O lock foi editado à mão, ou é de outro requirements: `make travar` |
| `a imagem no ar foi montada sem o --require-hashes` | `make imagem` e `make deploy v=N` (seção 10.4) |
| `o código ou os testes mudaram depois do último make ci` (etapa 2) | `make ci` |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=10` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei a diferença entre fixar a versão e fixar o hash
* [ ] Sei por que carregar um pickle de fora é rodar código de fora
* [ ] Sei por que a lista de confiança não pode morar ao lado do modelo
* [ ] `make conferir e=10` deu ✅

---

# ➡️ Continue em [trilha/11_valor_para_o_negocio/README.md](../11_valor_para_o_negocio/README.md)
