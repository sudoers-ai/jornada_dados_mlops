# 🚨 Os chamados do dia a dia: como são feitos

> ⬅️ [README principal](../README.md)

Para quem mantém o repositório. O aluno usa só os comandos do README.

## Um chamado é uma pasta

| Arquivo | O que é |
|---|---|
| `chamado.md` | o pedido: `# Título`, `**De:** quem pediu`, o que é "resolvido" e o passo a passo |
| `dica1.md` a `dica3.md` | onde olhar, o que está errado, como resolver |
| `abrir.sh` | cria o problema (uma recusa explica o pré-requisito que falta) |
| `desfazer.sh` | desfaz o que o `abrir.sh` fez; os arquivos do aluno ficam |
| `conferir.sh` | `passou` e `falhou` para cada critério; a primeira falha vira a última linha |

O motor é `scripts/cenario.sh` (bash), o mesmo desenho do `jornada_dados`. O que precisa do
MLflow, da produção ou do Python do treino roda em scripts Python no container do Jupyter
(`cenarios/comum.py`), que falam com o motor por linhas: `+ texto` passou, `- texto` falhou,
`! texto` recusa. O estado fica em `.cenarios/` e os arquivos do aluno, em `chamados/`: os dois
fora do git.

## As regras

* **Nenhum atalho resolve.** O `make gabarito` não fecha chamado.
* **Só vale com o chamado aberto:** a conferência compara com o que o `abrir` guardou.
* **A conferência refaz a conta:** o `j1` pergunta a versão à produção e ao registry, o `j2`
  pontua o lote de novo e roda os testes do aluno duas vezes, o `j3` monta a imagem.
* **A última linha diz o que falta**, em português: é ela que a Jornada mostra.
* **O repositório não sabe de moedas.** O relógio, o preço das dicas e as moedas são da Jornada.
* **Sem solução aqui:** o repositório é público. As soluções ficam num lugar privado.

## Os três do Júnior

| | O defeito | O que o `abrir` faz |
|---|---|---|
| `j1` | a versão errada no ar | vira o proxy para o slot com uma versão antiga; o `@champion` não muda |
| `j2` | data com fuso derruba a API (já está no código: `arrumar()` de `liga/contrato.py`) | entrega o lote do parceiro em `chamados/j2.json`, guarda a nota de referência e uma cópia de `liga/` |
| `j3` | base `python:3-slim` e bibliotecas sem versão | entrega a imagem do lote em `chamados/j3/` |

A conferência reprova também quem resolve estragando: promover a versão errada (`j1`), mudar a
nota dos pedidos sem fuso ou resolver sem teste (`j2`), montar com versões diferentes das do treino
(`j3`). O `j2` parte do código original: se `liga/contrato.py` já trata o fuso, o `abrir` recusa.

## Testar

```bash
make testar-cenarios            # abre, reprova, pede as 3 dicas e desfaz cada chamado
make testar-cenarios s=PASTA    # e roda PASTA/<c>.sh (a solução) e confere que passa
```

Antes, a trilha até a etapa 5 (`make gabarito e=1` a `e=5`). O teste guarda e devolve o estado do
aluno (`.cenarios/` e `chamados/`). A solução do `j2` muda o código e a produção: o
`PASTA/j2.limpar.sh` devolve os dois.
