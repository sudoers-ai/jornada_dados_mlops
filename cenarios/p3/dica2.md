**O que está errado.** A promoção mexeu numa coluna que o seu vigia ignora:
`dias_desde_ultimo_pedido`, na lista `ignorar` do `treino/vigia.yaml`. Ela muda com o
calendário, sim, mas pouco: na semana normal, o PSI dela fica perto de 0,7; na semana da
"Volta, cliente!", passa de 1,9. Ignorar a coluna inteira deixou o vigia cego para ela.
E tirá-la da lista não basta: com o `psi_maximo` de 0,25, ela avisaria toda semana normal.
