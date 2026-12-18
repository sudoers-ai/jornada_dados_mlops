**Como resolver.** Na ordem:

1. Pare o estrago: `make rollback` (o slot livre ainda tem o campeão de antes).
2. Uma regra nova no portão: a fila **mínima**, a mesma ideia do `fila_minima` do vigia
   (etapa 8). Ela entra no `treino/portao.yaml`, e o `decidir()` do `treino/portao.py`
   barra, com um motivo, o candidato que fica abaixo dela. Cuidado com o valor: um
   candidato bom, com a fila perto de 10%, passa (e os candidatos inventados da etapa 4
   têm fila de metade da máxima).
3. `make portao`: o `@candidato` continua sendo a versão do retreino, e agora ela é
   barrada; a decisão fica gravada nela.
4. `make conferir c=p2`.
