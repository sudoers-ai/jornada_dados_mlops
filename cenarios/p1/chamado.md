# Chove alerta, e ninguém olha mais

**De:** Mariana, do Plantão

> Na semana passada a gente escreveu um alerta para a fila de revisão de cada slot,
> o `FilaAltaNoSlot`. Desde então ele toca o dia inteiro, em dia calmo, sem
> promoção nenhuma, e o painel do Grafana diz que está tudo normal. Já silenciamos
> duas vezes, e o pessoal parou de olhar. No dia em que a fila subir de verdade,
> ninguém vai ver.

**Está resolvido quando:** num dia normal nenhum alerta toca; no simulado da fila (só fraude), o `FilaAltaNoSlot` toca em até um minuto e diz qual slot; e os seus alertas da etapa 7 continuam funcionando.

## Como resolver

1. Veja os alertas no Prometheus: http://localhost:9190/alerts
2. Faça um dia normal passar pelo proxy, `make trafego`, e olhe os alertas enquanto ele roda (e o painel em http://localhost:3100)
3. Ache a regra, e teste a expressão em http://localhost:9190/graph durante o `make trafego`
4. Corrija, recarregue (`make observar`) e veja o simulado: `make incidente tipo=fila`
5. Confira: `make conferir c=p1` (leva uns 3 minutos: ela faz um dia normal e o simulado da fila)
