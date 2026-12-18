# O modelo foi piorando só para um grupo

**De:** Rafaela, da Controladoria

> As perdas com fraude subiram nas últimas semanas, e a Prevenção jura que tem fraude
> passando direto. Só que o painel mostra o modelo pegando quase a mesma fração de
> fraude de sempre, e a fila de revisão está normal. As 6 últimas semanas, já com as
> fraudes confirmadas, estão na `ml.semanas_rotuladas` (a semana 0 é o teste: o
> normal que o portão aprovou). Quero saber onde está o problema, e quero ser avisado
> na próxima vez, antes do prejuízo.

**Está resolvido quando:** o seu `treino/grupos.py` mostra, semana a semana, quanta fraude passou direto em cada grupo (e a conta bate), e o alerta dele dispara quando um grupo piora, dizendo qual, sem disparar à toa nas semanas normais nem por um grupo com poucas fraudes.

## O que entregar

O `treino/grupos.yaml`, com as suas regras (você decide quais), e o `treino/grupos.py`, com duas funções:

    def erro_por_grupo(semana, coluna):
        """Uma linha por grupo da coluna (o índice é o grupo), com fraudes,
        passaram (as fraudes com revisar falso) e erro (passaram / fraudes)."""

    def alertas(semana, referencia, regras):
        """Os grupos que pioraram: uma lista de textos, cada um com o nome do
        grupo. Vazia: nada a avisar. A referencia é a semana 0; as regras, o
        seu treino/grupos.yaml."""

`semana` e `referencia` são DataFrames com as colunas da `ml.semanas_rotuladas`.

## Como resolver

1. Abra as semanas no JupyterLab (http://localhost:8899): `from liga.banco import sql` e `sql("SELECT * FROM ml.semanas_rotuladas")`
2. Meça a fraude que passou direto, semana a semana: no total, e depois por grupo
3. Escreva o `treino/grupos.py` e o `treino/grupos.yaml`
4. Confira: `make conferir c=s3` (ela roda as suas funções nas 6 semanas e em semanas inventadas)
