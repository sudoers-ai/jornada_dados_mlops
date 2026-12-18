**O que está errado.** O `predict` de `servico/app.py` escreve no log o `id_pessoa` do
corpo do pedido. O pseudônimo já chega pronto no cabeçalho `X-Cliente`: o checkout o
calcula com o segredo, que não está na imagem (e nem deve estar). E o que já foi
gravado continua lá: o log do slot com a imagem do colega guarda o id até o container
ser recriado. O slot sem tráfego também conta: ele é o próximo rollback.
