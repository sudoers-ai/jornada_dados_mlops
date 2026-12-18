**O que está errado.** A regra `FilaAltaNoSlot`, em `observabilidade/alertas_plantao.yml`.
Durante um `make trafego`, cole em http://localhost:9190/graph cada lado da divisão,
separado, e olhe os rótulos de cada série (`revisar`, `versao`, `slot`). O PromQL
divide série por série, e só casa as que têm exatamente os mesmos rótulos. Com qual
série do denominador a do numerador casou? E o que sobrou do outro lado?
