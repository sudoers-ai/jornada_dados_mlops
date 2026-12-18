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
  pontua o lote de novo e roda os testes do aluno duas vezes, o `j3` monta a imagem, o `p1` faz
  um dia normal e o simulado da fila no Prometheus, o `p2` mede as versões de novo e passa pelo
  portão do aluno, o `p3` passa três semanas pela produção e pelo vigia do aluno.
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

## Os três do Pleno

No Pleno, a causa fica escondida: o aluno vê o sintoma e investiga até achar.

| | O defeito | O que o `abrir` faz |
|---|---|---|
| `p1` | o alerta do plantão divide sem somar (`revisar="sim"` casa com ele mesmo): 100% com qualquer pedido | põe `observabilidade/alertas_plantao.yml` (o `prometheus.yml` lê `alertas*.yml`) e recarrega o Prometheus |
| `p2` | o portão não tem fila mínima, e a AP não vê o corte | o retreino mensal (a receita do `@champion` com `threshold.fila: 0.02`) treina, passa no portão do aluno e vai para o ar |
| `p3` | o vigia ignora uma coluna do calendário que a promoção mudou de verdade (`dias_desde_ultimo_pedido`) | a semana "Volta, cliente!" passa pela produção e fica na `ml.producao`; a semana que estava lá fica guardada |

A conferência reprova também quem resolve estragando: apagar a regra, esticar o `for` ou perder
o rótulo `slot` (`p1`), só voltar a produção, barrar um candidato bom ou não gravar a decisão na
versão do retreino (`p2`), avisar toda semana normal, subir o `psi_maximo` de todos ou mandar
retreinar pela coluna (`p3`). Os três conferem também o que a etapa já tinha: os alertas da etapa 7,
os candidatos inventados da etapa 4 e as semanas inventadas da etapa 8. O `abrir` do `p2` recusa
se o portão do aluno já barra o retreino; o do `p3`, se a semana normal não fecha nas regras do
vigia (o ciclo da etapa 8 pela metade).

Mexer no vigia muda as regras dele: a prova da etapa 8 pede o ciclo de novo com as regras novas.

## Os três do Sênior

No Sênior, o aluno investiga e também decide como o problema não volta. Os três pedem a trilha
até a etapa 9 (a auditoria e o pseudônimo).

| | O defeito | O que o `abrir` faz |
|---|---|---|
| `s1` | uma troca por fora: o `@champion` vai, direto no MLflow, para uma versão que o portão barrou | aponta o alias sem passar pela trilha e põe essa versão no slot livre, com o tráfego |
| `s2` | o "log da Prevenção", de um colega, grava o `id_pessoa` do corpo do pedido | muda o `servico/app.py`, monta a imagem do `@champion` com ele, a põe no slot livre e passa pedidos |
| `s3` | a fraude de um grupo passa a ter cara de pedido bom, e a média esconde | grava a `ml.semanas_rotuladas`: o teste (semana 0) e 6 semanas pontuadas pela produção, com os rótulos |

A conferência refaz a conta e reprova também quem resolve estragando. No `s1`, ela confere o
registry, a produção, o slot do rollback e a trilha (que precisa contar o incidente), e depois
repete a troca por fora e chama o `producao/deploy.sh` do aluno: ele tem que recusar a versão de
fora e continuar pondo no ar o `@anterior`. Assumir a troca com `make assumir` não fecha o
chamado. No `s2`, manda pedidos novos aos dois slots, lê os logs e roda o `make varrer`: o id
não pode aparecer, e a nota de cada pedido continua no log com o pseudônimo (jogar fora a
mudança do colega não fecha). No `s3`, roda o `treino/grupos.py` do aluno nas 6 semanas e em
semanas inventadas (outro grupo piora; um grupo pequeno erra tudo): o alerta tem que acusar o
grupo certo e ficar quieto no resto. O `s2` recusa abrir se o `servico/app.py` já não é o
original.

## Testar

```bash
make testar-cenarios            # abre, reprova, pede as 3 dicas e desfaz cada chamado
make testar-cenarios s=PASTA    # e roda PASTA/<c>.sh (a solução) e confere que passa
```

Antes, a trilha até a etapa 9 (`make gabarito e=1` a `e=9`). O teste guarda e devolve o estado do
aluno (`.cenarios/` e `chamados/`) e desfaz cada chamado antes de abrir o próximo. As soluções do
`j2`, do `p2`, do `p3`, do `s1`, do `s2` e do `s3` mudam arquivos do aluno (o código, o portão,
o vigia, o `deploy.sh`, o `app.py`, o `treino/grupos.py`): o `PASTA/<c>.limpar.sh` os devolve.
O `p1` leva uns 3 minutos para conferir, e o `p2` uns 2 para abrir.
