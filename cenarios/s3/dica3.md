**Como resolver.** No `treino/grupos.yaml`, as colunas a olhar (`categoria_principal`
pelo menos), um mínimo de fraudes por grupo na semana (por exemplo, 10) e a piora
máxima, em pontos acima do normal do grupo (por exemplo, 0.25).

No `erro_por_grupo`, fique só com as fraudes, agrupe pela coluna e conte quantas têm
`revisar` falso; o `erro` é a divisão. No `alertas`, para cada coluna das regras,
calcule o erro por grupo na semana e na referência, e avise (com o nome do grupo no
texto) os grupos com o mínimo de fraudes cujo erro passou do normal deles por mais que a
piora máxima. Um grupo que não existe na referência não tem normal: deixe-o de fora.
Depois: `make conferir c=s3`.
