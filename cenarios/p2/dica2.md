**O que está errado.** O modelo é o mesmo: a AP é idêntica, e a AP mede só a ordem
das notas, nunca o corte. O que mudou foi o threshold: a receita do retreino pediu uma
fila de 2% (`threshold.fila`), e o portão só tem fila **máxima**. Ninguém pergunta se
a fila ficou pequena demais. O `testes/test_modelo.py` da etapa 2 e o vigia da etapa 8
perguntam; o portão, não.

E tem uma armadilha: o `make promover` só lê a decisão gravada na versão. Enquanto a
versão do retreino disser `portao=aprovado`, qualquer `make promover` a põe no ar de novo.
