**O que está errado.** O pandas não monta uma coluna de datas com fusos misturados
(um pedido com fuso e outro sem, ou dois fusos diferentes): ele levanta um erro, e o
erro vira 500. Tem também um defeito pior, calado: um lote só com `Z` passa, mas com
a hora de Londres. O modelo aprendeu com a hora de Brasília: as 2h da manhã viram
5h, e a madrugada some. A data com fuso tem que virar a hora de Brasília, sem fuso,
antes das features.
