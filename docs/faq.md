# ❓ FAQ

> ⬅️ [README principal](../README.md)

**Preciso ter feito `jornada_dados_ml`?**
Ajuda, mas não é obrigatório. O `make subir` recria no MLflow o estado em que aquela disciplina
termina, com os mesmos dados e as mesmas sementes. Veja [a continuação](../integracao/README.md).

**Posso deixar `jornada_dados_ml` instalado?**
Pode. As portas e os nomes dos containers são diferentes. Só não deixe as duas no ar ao mesmo
tempo: elas disputam memória. `make derruba` na outra antes.

**O `make subir` parou em "esperando mlops_mlflow".**
Na primeira vez o MLflow cria as tabelas dele: pode levar um minuto. Passou de 5 minutos?
`docker logs mlops_mlflow | tail -30` e `make diagnostico`.

**O `make imagem` falhou baixando pacotes.**
O build baixa as bibliotecas da internet. Confira a conexão e rode de novo: as camadas que já
deram certo ficam no cache.

**Mudei o `servico/app.py` e a imagem no ar não mudou.**
É o comportamento certo: a imagem é imutável. `make imagem` e `make servir` de novo.

**Onde estão as minhas imagens? Como apago?**
`docker image ls jornada_dados_mlops/antifraude`. Para apagar uma: `docker image rm
jornada_dados_mlops/antifraude:v1`. O `make limpar` não apaga imagens.

**Travei.**
🧭 **Travou?** Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode `make conferir e=N` para ver o que falta e peça ajuda na **Recepção** da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta.

Ainda travado? `make diagnostico` e mande a saída para
quem estiver te ajudando.
