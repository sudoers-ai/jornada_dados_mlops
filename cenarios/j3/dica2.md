**O que está errado.** São duas coisas:

1. A base trocou de Python. O `numpy==2.1.3` não tem pacote pronto para o Python
   novo, então o pip tenta compilar, e a imagem slim não tem compilador.
2. As outras bibliotecas estão sem versão. Mesmo que a imagem monte, cada build pega
   versões diferentes, e o modelo foi treinado com versões exatas. É por isso que o
   `servico/requirements.txt` fixa todas, inclusive as dependências das dependências.
