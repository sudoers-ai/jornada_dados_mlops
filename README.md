# 🚀 Liga Sudoers — MLOps

> 🗺️ **Na Jornada, este curso é «O acerto que foi sumindo».** Você coloca a decisão automática em produção e garante que ela continue certa com o tempo, sem susto.
> Veja onde ele fica no [Mapa da Jornada](https://sudoers-ai.github.io/#/mapa/jornada_dados_mlops) e [como a Jornada funciona](https://sudoers-ai.github.io/#/como).

> Parte da **Jornada de Dados**, e a continuação direta de
> [`jornada_dados_ml`](https://github.com/sudoers-ai/jornada_dados_ml). Lá, o antifraude foi do
> primeiro baseline ao Model Registry e a uma API. Aqui ele vira um **sistema em produção**:
> empacotado, testado, reproduzível, promovido por regra, observado e auditável.
>
> Este repositório é **autocontido**: não depende de nenhum outro no ar. Você só precisa de
> Docker, `make` e `git`. Fez `jornada_dados_ml`? O ponto de partida daqui é o mesmo estado em que
> você terminou. Não fez? O `make subir` o recria para você.

Você agora é a pessoa de MLOps da Liga Sudoers. O modelo de fraude funciona no notebook e responde
numa API. A pergunta mudou: **dá para confiar nele em produção, e provar isso?**

---

## 🎯 O que você vai aprender

| Conceito | A pergunta que ele responde |
|---|---|
| **Imagem imutável** (Docker) | "O que exatamente está no ar, e do que ele depende?" |
| **Testes e CI** | "Esta mudança quebrou alguma coisa?" |
| **Reprodutibilidade** | "Consigo refazer o modelo de março, com as mesmas notas?" |
| **Portão de promoção** | "Quem decide que o candidato vira campeão?" |
| **Deploy e rollback** | "Como trocar o modelo sem derrubar nada, e voltar em segundos?" |
| **Shadow, canary e A/B** | "O novo é melhor com pedidos de verdade?" |
| **Observabilidade** | "A API está bem? E o modelo?" |
| **Drift e retreino** | "Quando o mundo mudou o bastante para retreinar?" |
| **Governança e LGPD** | "Quem trocou o modelo, quando e por quê?" |
| **Segurança da cadeia** | "E se uma biblioteca, ou o próprio modelo, for um ataque?" |
| **Valor para o negócio** | "Quanto o MLOps rendeu, em reais, e o que decidir com isso?" |

---

## 🧭 Como a disciplina funciona

```
 jornada_dados_ml terminou aqui                         esta disciplina
 ──────────────────────────────                         ───────────────
 MLflow: Model Registry                                 imagem vN (1) ── testes e CI (2)
   antifraude v1 @champion   ── exportar ──────────►        │
   antifraude v2 @challenger                                 ▼
   antifraude v3 @candidato  ◄── retreino (3, 8) ◄── portão (4) ── deploy, canary (5, 6)
                                                             │
                              governança (9), segurança (10) ◄── métricas e drift (7, 8)
                                        │
                                        ▼
                              o placar: valeu a pena? (11)
```

1. **O ponto de partida é o fim de `jornada_dados_ml`**: os mesmos dados, o mesmo pipeline, as
   mesmas três versões no MLflow, com os mesmos números.
2. **Tudo roda em Docker.** Nada de Python, MLflow ou Jupyter instalados na sua máquina.
3. **Cada etapa tem um roteiro** na pasta `trilha/`, com os comandos na ordem.
4. **Toda etapa termina com uma prova** (`make conferir e=N`), que olha o estado real: a imagem que
   o Docker guardou, o container no ar, o que o MLflow sabe.
5. 🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=N` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

---

## ✅ Pré-requisitos

* [ ] **Docker** e **Docker Compose v2**
* [ ] **`make`** e **`git`**
* [ ] ~4 GB de RAM livres e ~6 GB de disco
* [ ] Um navegador

> **Você não precisa instalar Python, Jupyter, scikit-learn nem MLflow.** Tudo roda em containers.

### 🪟 Estou no Windows

Siga primeiro o guia **[Preparando o Windows](./docs/windows.md)** e depois continue do passo
[3. Confira o terreno](#3-confira-o-terreno). **Todos os comandos são digitados no terminal do
Ubuntu (WSL)**, nunca no PowerShell.

### 🐧 Estou no Linux ou no Mac

| Sistema | Como instalar o `make` |
|---|---|
| Ubuntu / Debian | `sudo apt update && sudo apt install make git` |
| Fedora | `sudo dnf install make git` |
| Mac | `xcode-select --install` |

---

## ▶️ Começando em 5 minutos

### 1. Baixe o repositório

Digite uma linha de cada vez:

```bash
mkdir -p ~/jornada
cd ~/jornada
git clone https://github.com/sudoers-ai/jornada_dados_mlops.git
cd jornada_dados_mlops
```

É a mesma pasta do botão **Instalar**, então a Jornada reconhece a cópia. Se ela já estiver aberta, recarregue a página.

### 2. Confira se você tem o `make`

```bash
make --version
```

### 3. Confira o terreno

```bash
make verificar
```

Todas as linhas com ✅. Porta ocupada? O próprio comando diz que linha do `.env` trocar.

### 4. Suba o ambiente

```bash
make instalar
make subir
```

O `make instalar` baixa as imagens prontas da família (só na primeira vez; depois ficam guardadas
no seu computador). Na primeira subida o `make subir` carrega os dados e recria o fim de
`jornada_dados_ml` no MLflow (cerca de 1 minuto). No fim:

```text
✅ Ponto de partida pronto: o modelo antifraude no MLflow
    versão 1   random_forest                @champion      threshold 0,178
    versão 2   logistica_l1                 @challenger    threshold 0,166
    versão 3   random_forest (retreino)     @candidato     threshold 0,188

  JupyterLab        http://localhost:8899
  MLflow            http://localhost:5051
  API de antes      http://localhost:8101/docs
```

### 5. Abra os endereços

| Serviço | Endereço | O que você deve ver |
|---|---|---|
| **MLflow** | http://localhost:5051 | em **Models**, o `antifraude` com três versões |
| **API de antes** | http://localhost:8101/docs | a API de `jornada_dados_ml`, servindo a versão 1 |
| **JupyterLab** | http://localhost:8899 | o repositório (as etapas com notebook o usam) |

### 6. Confira o seu placar

```bash
make progresso
```

---

## 🗺️ A trilha

Leia o roteiro de cada etapa e siga na ordem: cada etapa usa a anterior.

| # | Etapa (roteiro) | Você constrói | A prova | Conta para a disciplina |
|---|---|---|---|---|
| 1 | [Do registry à imagem](./trilha/01_do_registry_a_imagem/README.md) | a imagem de produção, que funciona sem o MLflow | `make conferir e=1` | ✅ conta |
| 2 | [Testes e integração contínua](./trilha/02_testes_e_ci/README.md) | os testes das features, do modelo e da API, e o CI | `make conferir e=2` | ✅ conta |
| 3 | [Pipeline reprodutível](./trilha/03_pipeline_reprodutivel/README.md) | o treino com um comando, que guarda de onde o modelo veio | `make conferir e=3` | ✅ conta |
| 4 | [O portão de promoção](./trilha/04_portao_de_promocao/README.md) | a regra que promove ou barra um candidato | `make conferir e=4` | ✅ conta |
| 5 | [Deploy e rollback](./trilha/05_deploy_e_rollback/README.md) | a troca de versão sem derrubar nada, e a volta | `make conferir e=5` | ✅ conta |
| 6 | [Shadow, canary e A/B](./trilha/06_shadow_canary_ab/README.md) | o desafiante em sombra e em canary, e a análise que decide | `make conferir e=6` | ✅ conta |
| 7 | [Observabilidade: Prometheus e Grafana](./trilha/07_observabilidade/README.md) | as métricas, o painel e os alertas, testados num simulado | `make conferir e=7` | ✅ conta |
| 8 | [Drift e o gatilho de retreino](./trilha/08_drift_e_retreino/README.md) | o vigia da semana e o gatilho que recalibra, passa no portão e promove | `make conferir e=8` | ✅ conta |
| 9 | [Governança e LGPD](./trilha/09_governanca/README.md) | a trilha de auditoria, o model card do registry e o pseudônimo nos logs | `make conferir e=9` | ✅ conta |
| 10 | [Segurança da cadeia](./trilha/10_seguranca/README.md) | as bibliotecas com hash, e três ataques: o pacote falso, o pickle e o modelo trocado | `make conferir e=10` | ⭐ extra |
| 11 | [Valor para o negócio](./trilha/11_valor_para_o_negocio/README.md) | as premissas e a conta em R$; o placar da entrega e do valor de cada campeão | `make conferir e=11` | ✅ conta |
| 12 | [Onde o modelo erra, ao longo do tempo](./trilha/12_erro_por_grupo/README.md) | o erro do campeão por grupo e por período, e onde ele piora | `make conferir e=12` | ✅ conta |
| 13 | [Previsão em lote](./trilha/13_previsao_em_lote/README.md) | o job que pontua um lote de pedidos com o campeão e grava o resultado | `make conferir e=13` | ✅ conta |
| 14 | [Desafios](./desafios/desafios.md) | o que você quiser | os seus entregáveis | ⭐ extra |

> **⭐ Extra = opcional.** As etapas marcadas como extra continuam na trilha e aprofundam o assunto,
> mas não são exigidas para concluir a trilha. Contam para a disciplina as etapas 1 a 9, a 11, a 12 e
> a 13; a **10 (Segurança da cadeia)** fica como extra.

---

## 🧭 Onde eu parei? Fiz certo?

```bash
make status          # os containers e o placar: onde eu parei?
make conferir e=1    # a etapa 1, item por item: fiz certo?
make conferir        # todas as etapas prontas
```

| O que você fez | `make derruba` | `make recomecar` | `make limpar` |
|---|---|---|---|
| Seus arquivos (`servico/Dockerfile`, notebooks) | ficam | ficam | ficam |
| Imagens que você montou | ficam | ficam | ficam |
| Versões e runs no MLflow | ficam | **apagados** (e o ponto de partida é recriado) | **apagados** |
| Data Warehouse | fica | fica | **apagado** (o `make subir` recarrega) |

### 🔄 Atualizar o repositório

```bash
git pull --ff-only
```

Já baixou em outra pasta e ainda não clicou em **Instalar**? No terminal, crie a pasta com `mkdir -p ~/jornada`, mova o curso com `mv ~/jornada_dados_mlops ~/jornada/` (se você baixou em outro lugar, troque `~/jornada_dados_mlops` por ele) e recarregue a página. Se já clicou, peça ajuda na Recepção da Liga antes de mover.

---

## 🚨 Chamados do dia a dia

Depois da trilha, vem o trabalho de verdade: alguém da empresa abre um chamado, e o
problema aparece **no seu ambiente**. São 9 chamados em três níveis: 🟢 Júnior
(`j1` a `j3`), 🟡 Pleno (`p1` a `p3`) e 🔴 Sênior (`s1` a `s3`). Por enquanto,
estão prontos os do Júnior, que pedem a trilha feita até a etapa 5 (a produção
azul/verde atrás do proxy), os do Pleno, que pedem a trilha até a etapa 8 (os
alertas, o portão e o vigia), e os do Sênior, que pedem a trilha até a etapa 9 (a
auditoria e o pseudônimo). No Pleno, a causa não aparece de cara: é preciso
investigar. No Sênior, além de investigar, é preciso decidir como o problema não volta.

| Comando | O que faz |
|---|---|
| `make cenarios` | lista os chamados: abertos, resolvidos e as dicas vistas |
| `make cenario c=j1` | abre o chamado `j1`: cria o problema e mostra o pedido |
| `make dica c=j1` | a próxima dica (são 3: onde olhar, o que está errado, como resolver) |
| `make conferir c=j1` | resolveu? sem estragar o resto? |
| `make cenario c=0` | desfaz os chamados abertos (os seus arquivos ficam) |

Os arquivos de cada chamado ficam em `chamados/`, fora do git. O `make conferir` percebe quem
resolve estragando o resto.

> Quem é da Liga Sudoers (Os escolhidos) abre os chamados pela **Jornada**, na tela
> **Meu trabalho**. Lá o chamado tem relógio, cada dica mostra o preço antes de abrir e
> cada chamado resolvido vale tokens de conhecimento da Liga.

Para quem mantém o repositório: [como os chamados são feitos](./cenarios/README.md).

---

## 🗂️ Estrutura do projeto

```text
trilha/        o roteiro passo a passo de cada etapa
servico/       a imagem de produção: a API, o autoteste e o Dockerfile que você escreve
api/           a API de jornada_dados_ml (o "antes")
liga/          o código: o contrato e o pipeline herdados, o ponto de partida e as provas
carga/         do gerador ao Data Warehouse e à tabela ml.pedidos (a mesma de jornada_dados_ml)
gerador/       o universo da Liga Sudoers (o mesmo gerador e a mesma semente dos outros repositórios)
scripts/       o que está por trás de cada make
docs/          material de apoio        desafios/  Júnior, Pleno e Sênior
```

---

## 📺 Recursos complementares

O curso **MLOps na Prática** é a base teórica desta disciplina (em breve no canal). Cada etapa
aponta o vídeo que casa com ela; abaixo ficam os cortes de apoio e as aulas para aprofundar.

<!-- videos:inicio apoio -->
## 🎬 Cortes de apoio

Cortes rápidos que ajudam no dia a dia.

**Práticas de MLOps em 1 minuto**

- [A importância do versionamento de dados](https://www.youtube.com/shorts/kWVAAT_fgEs)
- [Feature Store está mudando o jogo no Machine Learning](https://www.youtube.com/shorts/jC7NVm31doc)
- [Governança de Machine Learning importa!](https://www.youtube.com/shorts/tRqdzuiGugA)
- [Dados sintéticos são o futuro do teste de IA](https://www.youtube.com/shorts/dyS5cCTjBJE)
<!-- videos:fim apoio -->

<!-- videos:inicio aprofundar -->
## Para aprofundar

Aulas e artigos mais longos, para quem quer ir além da trilha.

**MLOps, do modelo ao serviço confiável**

- [Aula 03 - Ferramentas e metodologia para governança](https://www.youtube.com/watch?v=p-1COTAHoS4)
- [Capítulo 08 — A Era da Inteligência: Quando os Sistemas Começaram a Decidir](https://medium.com/@aquino.vale/cap%C3%ADtulo-08-a-era-da-intelig%C3%AAncia-quando-os-sistemas-come%C3%A7aram-a-decidir-2d597759678c) — artigo
- [Capítulo 09 — A Era dos Agentes: Quando a Inteligência Aprendeu a Agir](https://medium.com/@aquino.vale/cap%C3%ADtulo-09-a-era-dos-agentes-quando-a-intelig%C3%AAncia-aprendeu-a-agir-57b36771e457) — artigo
- [Capítulo 11 — A Célula Inteligente: Quando as Máquinas Aprenderam a Evoluir](https://medium.com/@aquino.vale/cap%C3%ADtulo-11-a-c%C3%A9lula-inteligente-quando-as-m%C3%A1quinas-aprenderam-a-evoluir-7c64a1560619) — artigo
<!-- videos:fim aprofundar -->

Deixe seu like e comentário nos vídeos do YouTube, isso ajuda e incentiva nosso trabalho.

---

## 📚 Material de apoio

* [⌨️ Comandos](./docs/comandos.md) — o que está por trás de cada `make`
* [📖 Glossário](./docs/glossario.md)
* [❓ FAQ](./docs/faq.md)
* [🪟 Preparando o Windows](./docs/windows.md)
* [🔗 A continuação de jornada_dados_ml](./integracao/README.md)

---

## 🤝 Contribuição

Contribuições são bem-vindas! Abra uma *issue* ou envie um *pull request*. Antes: `make testar-docs`.

## 📜 Licença

Este projeto está licenciado sob a **Licença SUDOERS**.

---

# ➡️ Comece em [trilha/01_do_registry_a_imagem/README.md](./trilha/01_do_registry_a_imagem/README.md)
