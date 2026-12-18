**Como resolver.** No `predict` de `servico/app.py`, receba o cabeçalho com o
`Header` do FastAPI (um parâmetro `x_cliente` lê o `X-Cliente`) e grave esse valor no
`"cliente"`, no lugar do `p.id_pessoa`. A linha da Prevenção fica; o id sai.

Depois: `make imagem` e `make deploy v=N` (N é o `@champion`). O slot que ficou sem
tráfego ainda tem a imagem do colega e o log com o id: recrie-o com a imagem nova
(mais um `make deploy v=N`). Por fim, `make varrer` e `make conferir c=s2`.
