# 1️⃣ Do registry à imagem

> ⬅️ Anterior: [README principal](../../README.md) · Etapa 1 de 13

| | |
|---|---|
| **Onde** | o terminal e o navegador (esta etapa não tem notebook) |
| **Você constrói** | a imagem de produção do antifraude, que funciona sem o MLflow |
| **A prova** | `make conferir e=1` |
| **Tempo** | 60 minutos |

## 🎯 Por que esta etapa existe

Em `jornada_dados_ml`, o modelo chegou à produção assim: ao subir, a API pergunta ao MLflow
"quem é o `@champion`?" e carrega essa versão. Na aula funciona. Em produção, três perguntas ficam
sem resposta:

1. **Do que a produção depende?** Se o MLflow cair, a API cai junto?
2. **O que estava no ar ontem às 3h10?** "O que o alias apontava quando alguém chamou
   `/recarregar`" não é uma resposta que se audita.
3. **Onde ela roda?** Na mesma caixa de ferramentas de 1,6 GB do Jupyter, com o código montado
   da sua pasta. É o "na minha máquina funciona", agora com um modelo dentro.

A resposta do MLOps: o que vai para produção é um **artefato imutável**, uma imagem com o código, o
modelo e as bibliotecas exatas do treino. Trocar de modelo passa a ser trocar de imagem.

<!-- videos:inicio -->
## 🎬 Vídeos desta etapa

- [Aula 03 -  Rodando Docker](https://www.youtube.com/watch?v=JjW6LEd0ExM)
- [Aula 02 -  Git New Game](https://www.youtube.com/watch?v=FGNX5V7Ug-8)
<!-- videos:fim -->

Do curso **MLOps na Prática** (em breve no canal): *"Na minha máquina funciona": o problema que
originou o DevOps*, *Docker e containers: o fim do "funciona na minha máquina"* e *Do modelo ao
produto: quem produtiza o trabalho do cientista de dados*.

## ▶️ Passo a passo

### 1.1 O ponto de partida

O `make subir` deixou o MLflow exatamente como `jornada_dados_ml` terminou:

```bash
make status
```

Abra **http://localhost:5051** → **Models** → **antifraude**. São três versões:

| Versão | Modelo | Alias | Veio de |
|---|---|---|---|
| 1 | `random_forest` | `@champion` | etapa 9 de `jornada_dados_ml` |
| 2 | `logistica_l1` | `@challenger` | etapa 9 |
| 3 | `random_forest (retreino)` | `@candidato` | etapa 11 |

A API de antes está no ar e serve o `@champion`:

```bash
make prever
```

O pedido 2 recebe nota 0,799 e vai para revisão (o threshold da versão 1 é 0,178).

### 1.2 O problema: a produção depende do MLflow

Desligue o MLflow e reinicie a API, como aconteceria numa manutenção ou numa queda de máquina:

```bash
docker compose stop mlflow
docker compose restart api
make prever
```

O `make prever` não devolve nada. Veja o estado:

```bash
docker compose ps api
```

`health: starting`, e fica assim: a API está presa tentando falar com o MLflow e não aceita
pedido nenhum. **Um sistema de apoio derrubou a produção.** Religue o MLflow:

```bash
docker compose start mlflow
```

Em menos de um minuto, `make prever` volta a responder.

### 1.3 Tirar o modelo do registry

O registry é onde o modelo é **escolhido**. A produção precisa de uma cópia que não dependa dele:

```bash
make exportar
cat servico/modelo/modelo.json
```

| Campo | Para quê |
|---|---|
| `versao`, `alias`, `run_id` | de onde a cópia saiu: dá para voltar ao run no MLflow |
| `threshold` | o par do modelo: sem ele, a imagem não sabe decidir |
| `sha256` | a impressão digital do arquivo: a imagem se recusa a subir com um arquivo trocado |
| `tipos_confiaveis` | o modelo está no formato **skops**, que só monta os tipos desta lista |
| `bibliotecas_do_treino` | as versões com que o modelo foi treinado |

A pasta `servico/modelo/` não vai para o git (veja o `.gitignore`): o modelo vai para **dentro
da imagem**, não para o repositório.

### 1.4 Escrever o Dockerfile

Leia antes dois arquivos que já estão prontos:

* `servico/requirements.txt`: as bibliotecas da imagem, **todas** com versão fixa, as mesmas do treino;
* `.dockerignore`: o que pode entrar no build. A primeira linha exclui tudo, e cada `!` libera um
  arquivo. O `.env`, o `.git` e os dados nunca entram por acidente.

Agora crie o arquivo **`servico/Dockerfile`** no seu editor, com o conteúdo abaixo. Escreva os sete
passos um a um, lendo o comentário de cada um:

```dockerfile
# 1. A base: a liga-python da familia (python 3.11 slim, com fuso e usuario
#    padrao), a mesma base do treino, presa a VERSAO da familia (nao "a mais
#    nova": a imagem montada hoje e a de daqui a um ano sao iguais).
ARG FAMILIA=2027.1
FROM ghcr.io/sudoers-ai/liga-python:${FAMILIA}

# A liga-python ja roda como usuario sem privilegios (liga). Para instalar as
# bibliotecas e criar o usuario do servico, voltamos a root por enquanto.
USER root
ENV PIP_ROOT_USER_ACTION=ignore

# 2. As bibliotecas ANTES do codigo: mudam pouco, entao esta camada fica em
#    cache e o proximo build nao baixa tudo de novo.
#    --no-deps: so entra o que esta na lista, nada "de brinde".
#    pip check: e a lista esta completa (falta alguma dependencia? o build para).
COPY servico/requirements.txt /tmp/requirements.txt
RUN pip install --no-deps -r /tmp/requirements.txt && pip check

# 3. Um usuario sem privilegios, so para o servico. Se alguem conseguir
#    explorar a API, nao vira root.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin servico

# 4. O codigo: o MESMO contrato e o MESMO pipeline do treino, e a API.
WORKDIR /app
COPY liga/ liga/
COPY servico/__init__.py servico/app.py servico/autoteste.py servico/exemplo.json servico/

# 5. O modelo. E o que mais muda (a cada versao): por isso vem por ultimo.
COPY servico/modelo/ servico/modelo/

# 6. Quem e esta imagem. `docker image inspect` mostra estes rotulos.
ARG MODELO_VERSAO=desconhecida
ARG GIT_COMMIT=desconhecido
LABEL org.opencontainers.image.title="antifraude" \
      org.opencontainers.image.source="https://github.com/sudoers-ai/jornada_dados_mlops" \
      org.opencontainers.image.revision="${GIT_COMMIT}" \
      liga.modelo.nome="antifraude" \
      liga.modelo.versao="${MODELO_VERSAO}"

# 7. Como ela roda: sem root, na porta 8000, com um teste de saude que o Docker repete.
USER servico
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["uvicorn", "servico.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

Repare no passo 4: `COPY liga/ liga/` copia a pasta inteira, mas o `.dockerignore` só libera
cinco arquivos dela: as classes que estão **dentro** do modelo (`contrato.py`, `features.py` e
`codificacao.py`), a lista dos tipos que o modelo pode montar (`confianca.py`, etapa 10) e o
`__init__.py`. O `liga/banco.py`, que fala com o PostgreSQL, fica de fora.

Abra também `servico/app.py` e compare com `api/app.py`: o contrato de entrada é o mesmo
(`liga/contrato.py`), mas o modelo vem da pasta da imagem, e não do MLflow.

### 1.5 Montar a imagem

```bash
make imagem
```

Por baixo, é um `docker build` com dois argumentos, a versão do modelo e o commit do código:

```text
docker build -f servico/Dockerfile --build-arg FAMILIA=2027.1 --build-arg MODELO_VERSAO=1 --build-arg GIT_COMMIT=<commit> -t jornada_dados_mlops/antifraude:v1 .
```

O nome da imagem leva a versão do modelo (`:v1`), e não `:latest`. Veja o que foi montado:

```bash
docker image ls jornada_dados_mlops/antifraude
docker image inspect jornada_dados_mlops/antifraude:v1 --format '{{json .Config.Labels}}'
docker image history jornada_dados_mlops/antifraude:v1
```

Cerca de 500 MB, contra 1,6 GB da caixa de ferramentas. O `history` mostra as camadas na ordem do
Dockerfile. Rode `make imagem` de novo: tudo sai do cache (`CACHED`) e leva segundos. Mude uma
linha do `servico/app.py` e rode outra vez: só as camadas dos passos 4 a 7 são refeitas.

O `make imagem` faz mais uma coisa: anota no MLflow em que imagem a versão 1 está. Abra
**http://localhost:5051** → **Models** → **antifraude** → **Version 1** e veja as tags `imagem`,
`imagem_id` e `imagem_commit`. Da imagem se chega à versão (o rótulo `liga.modelo.versao`); da
versão se chega à imagem (as tags).

### 1.6 A prova de fogo: sem rede

```bash
make testar-imagem
```

Por baixo:

```text
docker run --rm --network none jornada_dados_mlops/antifraude:v1 python -m servico.autoteste
```

`--network none` tira a placa de rede do container: sem MLflow, sem banco, sem internet. Mesmo
assim ele carrega o modelo e dá **as mesmas notas** do `make prever` (0,025 e 0,799), com o usuário
10001, e não root.

### 1.7 No ar

```bash
make servir
make prever-servico
```

A documentação interativa está em **http://localhost:8200/docs**. Agora repita a queda da 1.2,
desta vez com a imagem:

```bash
docker compose stop mlflow
docker restart mlops_servico
make prever-servico
docker compose start mlflow
```

A imagem volta em segundos e responde: ela não tem a quem perguntar, e não precisa.

### 1.8 A prova

```bash
make conferir e=1
```

## ✅ A prova

```text
  ✅ servico/modelo tem a versão 1, a do @champion (random_forest)
  ✅ servico/requirements.txt fixa as versões do treino (scikit-learn 1.7.2, pandas 2.2.3, numpy 2.1.3)
  ✅ a imagem roda sem privilégios (USER servico)
  ✅ sem rede (--network none), a imagem prevê o mesmo que o registry (0,025, 0,799)
  ✅ o MLflow sabe em que imagem a versão 1 está (tags imagem e imagem_id)
  ✅ mlops_servico no ar com a imagem jornada_dados_mlops/antifraude:v1, saudável segundo o HEALTHCHECK
  ✅ /predict: 25 pedidos, a mesma probabilidade e a mesma decisão do registry (threshold 0,178)

✅ Etapa 1 concluída!
```

(A saída acima está resumida nos itens principais.)

## 🧪 Experimente errar

* Apague as linhas `USER servico` e `HEALTHCHECK` do Dockerfile, rode `make imagem` e
  `make conferir e=1`. Depois, ponha as linhas de volta.
* Rode `make exportar alias=challenger` e `make conferir e=1`. A prova reclama: a imagem tem que
  levar o `@champion`. Volte com `make exportar`.
* Comente a primeira linha do `.dockerignore` (`*`), rode `make imagem` e veja o que entrou na
  pasta `liga` da imagem:

  ```bash
  docker run --rm jornada_dados_mlops/antifraude:v1 ls liga
  ```

  O `liga/banco.py`, com o endereço e a senha do banco, foi junto para a imagem de produção.
  Descomente a linha e rode `make imagem` de novo: voltam a ser só cinco arquivos.

## 🆘 Se deu errado

| O que apareceu | O que fazer |
|---|---|
| `falta o arquivo servico/Dockerfile` | Crie o arquivo da seção 1.4 dentro da pasta `servico` |
| `servico/modelo está vazia` | `make exportar` |
| `UntrustedTypesFoundException` | O modelo tem um tipo fora de `tipos_confiaveis`: rode `make exportar` de novo |
| `No matching distribution found` no build | Sem internet no momento do build. O build baixa as bibliotecas; a imagem pronta não precisa |
| `o Docker ainda não considera o mlops_servico saudável` | Espere 20 segundos e confira de novo. Persiste? `make logs s=servico` |
| `a imagem não está no ar`, depois de um `make derruba` | É o esperado: o `make subir` não liga a imagem. Rode `make servir` |
| `port is already allocated` no `make servir` | A porta 8200 está ocupada: troque `PORTA_SERVICO` no `.env` |

🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=1` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

## ✅ Antes de seguir

* [ ] Sei explicar por que a API de antes caiu junto com o MLflow, e a imagem não
* [ ] Sei por que as bibliotecas vêm antes do código no Dockerfile
* [ ] Sei o que o `.dockerignore` e o `USER` protegem
* [ ] Sei ir da imagem à versão do modelo, e da versão à imagem
* [ ] `make conferir e=1` deu ✅

---

# ➡️ Continue em [trilha/02_testes_e_ci/README.md](../02_testes_e_ci/README.md)
