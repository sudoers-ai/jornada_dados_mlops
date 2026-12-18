# A API cai com os pedidos do parceiro novo

**De:** Diego, da Integração

> O Marketplace Sul começou a mandar pedidos hoje, e a nossa API devolve erro 500
> para o lote inteiro. Eles mandam a data da compra com fuso: às vezes `-03:00`,
> às vezes `Z` (a hora de Londres). O lote de hoje está em `chamados/j2.json`.

**Está resolvido quando:** a produção (porta 8200) pontua o lote de `chamados/j2.json`, cada pedido com a mesma nota que teria na hora de Brasília (a do treino), e um teste em `testes/` pega o defeito.

## Como resolver

1. Reproduza o erro: `curl -s -X POST localhost:8200/predict -H "Content-Type: application/json" -d @chamados/j2.json`
2. Veja o erro no log da produção: `make logs s=azul` ou `s=verde` (o `make producao` diz qual está no ar; Ctrl+C sai)
3. Escreva em `testes/test_api.py` um teste que reproduz o erro (`make testar t=test_api.py`) e corrija o código
4. Monte a imagem e ponha no ar: `make imagem` e `make deploy v=N`
5. Confira: `make conferir c=j2`
