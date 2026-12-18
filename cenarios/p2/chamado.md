# O modelo novo é pior, e o portão deixou passar

**De:** Marta, da equipe de revisão de fraudes

> Ontem à noite rodou o retreino mensal, o portão aprovou e a versão nova foi para o
> ar. Hoje a fila de revisão quase não chegou: a equipe ficou parada a manhã inteira,
> e o Risco já achou fraude que passou direto. O portão não existe justamente para
> isso? Como ele deixou passar?

**Está resolvido quando:** a produção volta ao campeão de antes, e o portão barra a versão do retreino (com a decisão gravada nela, no registry), sem barrar um candidato bom.

## Como resolver

1. Veja o que está no ar e quem mudou: `make producao`, `make auditoria` e o MLflow em http://localhost:5051 (Models, antifraude)
2. Pare o estrago antes de investigar: a versão de antes continua ligada no outro slot
3. Descubra por que o portão aprovou: compare as duas versões (`make comparar a=<antes> b=<nova>`) e leia as regras (`treino/portao.yaml` e `treino/portao.py`)
4. Corrija o portão e passe a versão do retreino por ele de novo: `make portao`
5. Confira: `make conferir c=p2`
