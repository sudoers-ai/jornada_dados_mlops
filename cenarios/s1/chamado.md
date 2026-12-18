# Quem trocou o modelo em produção?

**De:** Paula, da Auditoria Interna

> Na revisão do mês, vi que a fila de revisão mudou de tamanho na madrugada, sem
> nenhuma promoção anunciada. A produção responde uma versão que não aparece em
> nenhuma promoção, e mesmo assim o MLflow diz que ela é o campeão. Quero saber o
> que entrou, por onde entrou e quem pôs. E quero que não se repita: hoje,
> quem mexe no MLflow e roda o deploy põe um modelo no ar sem deixar rastro.

**Está resolvido quando:** o `@champion` e a produção voltam à versão de antes da troca; nenhum alias e nenhum slot ficam com a versão que entrou por fora; `make auditoria` não aponta divergência e a trilha conta o que aconteceu; e o seu `producao/deploy.sh` recusa uma versão que a trilha não sustenta, sem deixar de pôr no ar as que ela sustenta.

## Como resolver

1. Veja o que está no ar e o que a trilha diz: `make producao` e `make auditoria`
2. Investigue a versão que entrou, no MLflow (http://localhost:5051, Models, antifraude): as tags contam por onde ela passou
3. Decida entre assumir e desfazer. Antes de mexer, deixe na trilha o que estava no ar
4. Feche a porta: o seu `producao/deploy.sh` (etapa 5) passa a consultar a trilha antes de subir qualquer coisa (antes do passo 1, que recria o slot livre)
5. Confira: `make conferir c=s1` (ela tenta repetir a troca por fora e faz um deploy de verdade: leva cerca de um minuto)
