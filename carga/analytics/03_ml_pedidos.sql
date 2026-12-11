-- ==========================================================================
-- ml.pedidos - a tabela que esta disciplina recebe.
--
-- GRAO: 1 linha por pedido. E a analytics.ds_pedido_fraude da disciplina
-- anterior (mesmas regras: tudo point-in-time, rotulo maduro, divisao
-- temporal), com tres diferencas pensadas para o trabalho de modelagem:
--
--   1. colunas CATEGORICAS que la nao existiam (UF, categoria, aparelho,
--      device_id, geohash): codificar e assunto desta disciplina;
--   2. as features derivadas saem (hora, fim de semana, razao do valor):
--      aqui e voce quem as cria, na etapa de feature engineering;
--   3. FALHAS DE COLETA, como em qualquer pipeline de verdade:
--        peso_kg             nulo em 6% dos pedidos, ao acaso (a balanca da
--                            expedicao ficou fora do ar);
--        dispositivo_modelo  nulo em 3% dos pedidos comuns e em 30% das
--        dispositivo_sistema compras com cartao clonado: quem frauda por
--                            script ou emulador nao informa o aparelho.
--                            Aqui o nulo nao e acaso: e informacao.
--      E uma SIMULACAO, plantada a partir do motivo da fraude confirmada
--      (as fraudes nunca descobertas ficam com a taxa comum, 3%).
--
-- As falhas sao sorteadas pelo md5 do id do pedido: sao sempre as mesmas,
-- em qualquer maquina.
-- ==========================================================================
DROP TABLE IF EXISTS ml.pedidos;

CREATE TABLE ml.pedidos AS
WITH itens AS (
    SELECT f.id_pedido, f.sk_dispositivo, f.geohash, pr.cat_desc,
           row_number() OVER (PARTITION BY f.id_pedido
                              ORDER BY f.valor_total DESC, f.id_produto) AS ordem
    FROM public.fato_pedidos f
    JOIN public.dim_produtos pr ON pr.sk_produto = f.sk_produto
),
principal AS (
    -- o item mais caro do pedido da a categoria; aparelho e lugar sao os mesmos em todos os itens
    SELECT id_pedido, sk_dispositivo, geohash, cat_desc FROM itens WHERE ordem = 1
),
categorias AS (
    SELECT f.id_pedido, count(DISTINCT pr.cat_desc) AS qtd_categorias
    FROM public.fato_pedidos f
    JOIN public.dim_produtos pr ON pr.sk_produto = f.sk_produto
    GROUP BY 1
),
local AS (
    SELECT DISTINCT f.id_pedido, l.uf
    FROM public.fato_pedidos f
    JOIN public.dim_localidade l ON l.sk_localidade = f.sk_localidade
),
clonado AS (
    -- so para simular a falha de coleta: o motivo NAO vira coluna da tabela
    SELECT id_pedido, bool_or(motivo_fraude = 'cartao_clonado') AS is_clonado
    FROM public.fato_pedidos
    GROUP BY 1
),
sorteio AS (
    -- dois numeros de 0 a 99 por pedido, sempre os mesmos
    SELECT d.id_pedido,
           abs(('x' || substr(md5(d.id_pedido::text || ':peso'), 1, 8))::bit(32)::int) % 100 < 6  AS sem_peso,
           abs(('x' || substr(md5(d.id_pedido::text || ':aparelho'), 1, 8))::bit(32)::int) % 100
               < CASE WHEN COALESCE(k.is_clonado, false) THEN 30 ELSE 3 END                       AS sem_aparelho
    FROM analytics.ds_pedido_fraude d
    JOIN clonado k ON k.id_pedido = d.id_pedido
)
SELECT d.id_pedido,
       d.id_pessoa,
       d.dt_venda,
       -- ------------------------------------------------ o pedido
       d.valor_total,
       d.qtd_itens,
       c.qtd_categorias::integer                          AS qtd_categorias,
       CASE WHEN s.sem_peso THEN NULL ELSE d.peso_kg END  AS peso_kg,
       d.forma_pagamento::text                            AS forma_pagamento,
       p.cat_desc::text                                   AS categoria_principal,
       -- ------------------------------------------- de onde e com o que
       lo.uf::text                                        AS uf_compra,
       left(p.geohash, 5)                                 AS geohash5,
       dv.device_id::text                                 AS device_id,
       CASE WHEN s.sem_aparelho THEN NULL ELSE dv.modelo::text END  AS dispositivo_modelo,
       CASE WHEN s.sem_aparelho THEN NULL ELSE dv.sistema::text END AS dispositivo_sistema,
       d.is_fora_da_area,
       d.is_uf_diferente_do_cadastro,
       d.is_dispositivo_novo,
       d.qtd_outras_contas_no_dispositivo,
       -- ---------------------------- o cliente, no inicio do dia da compra
       d.dias_de_cadastro,
       d.qtd_pedidos_total,
       d.qtd_pedidos_30d,
       d.valor_medio_pedido,
       d.dias_desde_ultimo_pedido,
       d.qtd_dispositivos,
       -- --------------------------------------------- o rotulo e a divisao
       d.is_fraude,
       d.particao
FROM analytics.ds_pedido_fraude d
JOIN principal p            ON p.id_pedido = d.id_pedido
JOIN categorias c           ON c.id_pedido = d.id_pedido
JOIN local lo               ON lo.id_pedido = d.id_pedido
JOIN sorteio s              ON s.id_pedido = d.id_pedido
JOIN public.dim_dispositivo dv ON dv.sk_dispositivo = p.sk_dispositivo;

ALTER TABLE ml.pedidos ADD PRIMARY KEY (id_pedido);
