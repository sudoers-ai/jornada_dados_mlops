# A imagem do lote não monta na máquina nova

**De:** Mariana, da Plataforma

> Fiz uma imagem para o lote noturno, que pontua os pedidos do dia de uma vez:
> `chamados/j3/`. Na minha máquina ela montou e roda há meses. Hoje trocaram a
> máquina do lote, e o `docker build` quebra. Eu não mudei nada!

**Está resolvido quando:** a imagem do lote monta com todas as bibliotecas de versão fixada, o mesmo Python e as mesmas versões do treino, e o lote dá as mesmas notas da produção.

## Como resolver

1. Tente montar: `docker build -f chamados/j3/Dockerfile -t jornada_dados_mlops/lote:j3 .`
2. Leia o erro e compare o `chamados/j3/Dockerfile` e o `chamados/j3/requirements.txt` com os da imagem de produção (`servico/`)
3. Corrija, monte de novo e rode: `docker run --rm --network none jornada_dados_mlops/lote:j3`
4. Confira: `make conferir c=j3`
