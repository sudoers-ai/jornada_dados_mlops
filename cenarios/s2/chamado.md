# Achamos o código do cliente no log

**De:** Gabriela, encarregada de dados (DPO)

> Na varredura de rotina, o log da produção apareceu com o código do cliente, o
> `id_pessoa`, em texto puro. Depois do pseudônimo, isso não devia mais acontecer.
> A Marta, da Prevenção, diz que só pediu para "saber de quem é cada nota", e que o
> time dele precisa disso para ligar a revisão ao cliente. Não quero o id em lugar
> nenhum, e também não quero tirar a ferramenta da Prevenção.

**Está resolvido quando:** `make varrer` não acha o `id_pessoa` em lugar nenhum, inclusive depois de pedidos novos nos dois slots (o do ar e o do rollback); cada nota continua no log, com o cliente pelo pseudônimo; e a produção continua no `@champion`, com as mesmas notas.

## Como resolver

1. Ache onde está: `make varrer`, e depois o log do slot que ela apontar: `make logs s=azul` ou `s=verde` (Ctrl+C sai)
2. Ache a linha de código que escreve aquilo, e o que mudou no serviço
3. Decida como a Prevenção continua sabendo de quem é a nota, sem o id
4. Corrija, monte a imagem e ponha no ar: `make imagem` e `make deploy v=N`
5. Confira: `make conferir c=s2` (ela manda pedidos novos aos dois slots e varre de novo)
