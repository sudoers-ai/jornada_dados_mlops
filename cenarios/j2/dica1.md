**Onde olhar.** O traceback no log da produção mostra a linha que quebra. Todo pedido
passa pelo contrato (`liga/contrato.py`): a função `arrumar()` transforma o JSON no
DataFrame do modelo, e é a mesma no treino e na produção. Para reproduzir com pouco,
mande dois pedidos: um com `-03:00` e outro sem fuso.
