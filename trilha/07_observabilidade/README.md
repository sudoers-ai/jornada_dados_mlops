# 7️⃣ Observabilidade: Prometheus e Grafana

> ⬅️ Anterior: [6. Shadow, canary e A/B](../06_shadow_canary_ab/README.md) · [README principal](../../README.md) · Etapa 7 de 11

> 🚧 **Em construção.** Esta etapa ainda não tem roteiro nem prova. Abaixo, o que ela vai ter.

| | |
|---|---|
| **Você constrói** | as métricas da API e do modelo, um painel e um alerta |
| **A prova** | `make conferir e=7` (em construção) |

## 🎯 O que vai ter

A imagem publica `/metrics` (latência, pedidos, notas, fila de revisão). O Prometheus coleta, o Grafana mostra e o alerta dispara quando a fila passa do combinado.

## 📺 Antes de começar (opcional)

Do curso **MLOps na Prática** (em breve no canal):

- *Monitorar aplicação, dados ou modelo: diferenças em MLOps*
- *Monitoramento de modelos: latência, recursos e alertas de drift*
- *Monitoramento de drift com SQL e dashboards: Prometheus, Grafana e Databricks*

---

# ➡️ Continue em [trilha/08_drift_e_retreino/README.md](../08_drift_e_retreino/README.md)
