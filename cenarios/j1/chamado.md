# A produção não está com o campeão

**De:** Marta, da Prevenção a Fraude

> Desde o deploy de ontem à noite, a fila de revisão mudou: pedidos que iam para
> revisão passam direto, e outros que passavam agora param. O MLflow diz que o
> campeão é a versão de sempre, e ninguém treinou nada. O que está no ar?

**Está resolvido quando:** a produção (porta 8200) responde a versão do `@champion`, o registry continua como estava, e o outro slot continua ligado para o rollback.

## Como resolver

1. Veja o que a produção diz que é: http://localhost:8200/modelo
2. Compare com o `@champion` no MLflow: http://localhost:5051 (Models, antifraude)
3. Veja os dois slots: `make producao`
4. Ponha no ar a versão certa e confira: `make conferir c=j1`
