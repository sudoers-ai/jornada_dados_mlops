# Depois da promoção, nada mais bate

**De:** Marta, da Prevenção a Fraude

> Na semana passada o Marketing rodou a promoção "Volta, cliente!", um cupom para
> trazer de volta quem tinha sumido. A fila de revisão ficou normal, e o vigia disse
> "nada a fazer". Só que os estornos desta semana não batem com nada que a gente já
> viu: o perfil dos pedidos mudou, e ninguém foi avisado. A semana da promoção está na
> `ml.producao`. O vigia olhou para ela e não viu nada?

**Está resolvido quando:** na semana da promoção o vigia avisa o que mudou no perfil, sem mandar retreinar (a fila está normal); na semana normal ele continua calado; e ele continua avisando o que mudou na promoção da etapa 8.

## Como resolver

1. Veja o que o vigia vê na semana da promoção: `make vigiar` (ele lê a `ml.producao`)
2. Compare com a semana normal: `make semana tipo=normal` e `make vigiar` (a semana da promoção volta para a `ml.producao` com `make cenario c=p3`)
3. Corrija o vigia: `treino/vigia.yaml` e `treino/vigia.py`
4. Confira: `make conferir c=p3` (ela passa as três semanas, a normal, a da etapa 8 e a "Volta, cliente!", pela produção e pelo seu vigia)
5. Mexer no vigia muda as regras dele: para a etapa 8 voltar a passar, refaça o ciclo dela (seções 8.4 a 8.9) e rode `make conferir e=8`.
