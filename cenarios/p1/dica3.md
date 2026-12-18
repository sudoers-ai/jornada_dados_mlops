**Como resolver.** A divisão casa `revisar="sim"` com `revisar="sim"`: a conta dá 100%
sempre que algum pedido vai para a revisão. Os dois lados têm que somar as decisões
(sim e não) antes de dividir, como no seu alerta da etapa 7. Mas sem perder o rótulo
`slot`, que é a razão de a regra existir: some **por slot**, nos dois lados.

Não mexa no limite (15%) nem no `for`: com a conta certa, um dia normal fica perto
de 10%. Depois:

    make observar                  (recarrega as regras; um erro de sintaxe aparece aqui)
    make trafego                   (nada toca)
    make incidente tipo=fila       (em /alerts, o FilaAltaNoSlot toca com slot="...")
    make conferir c=p1
