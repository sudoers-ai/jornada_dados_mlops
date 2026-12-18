**O que está errado.** Olhe a `categoria_principal`. Num dos grupos, a fraude que passa
direto sobe semana a semana desde a 4, e os outros ficam como na semana 0. O modelo não
mudou: os fraudadores desse grupo aprenderam a parecer cliente bom. Por isso o alerta
compara cada grupo com o normal dele mesmo (a referência), e não com a média. E um
grupo com poucas fraudes na semana varia muito por acaso: sem um mínimo, ele dispara à
toa.
