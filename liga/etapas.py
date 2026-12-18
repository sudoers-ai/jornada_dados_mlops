# -*- coding: utf-8 -*-
"""A trilha: numero da etapa, nome, pasta do roteiro e se a etapa ja esta pronta."""

ETAPAS = [
    (1,  "Do registry à imagem",                  "01_do_registry_a_imagem",   True),
    (2,  "Testes e integração contínua",          "02_testes_e_ci",            True),
    (3,  "Pipeline reprodutível",                 "03_pipeline_reprodutivel",  True),
    (4,  "O portão de promoção",                  "04_portao_de_promocao",     True),
    (5,  "Deploy e rollback",                     "05_deploy_e_rollback",      True),
    (6,  "Shadow, canary e A/B",                  "06_shadow_canary_ab",       True),
    (7,  "Observabilidade: Prometheus e Grafana", "07_observabilidade",        True),
    (8,  "Drift e o gatilho de retreino",         "08_drift_e_retreino",       True),
    (9,  "Governança e LGPD",                     "09_governanca",             True),
    (10, "Segurança da cadeia",                   "10_seguranca",              True),
    (11, "Valor para o negócio",                  "11_valor_para_o_negocio",   True),
    (12, "Onde o modelo erra, ao longo do tempo", "12_erro_por_grupo",         True),
    (13, "Previsão em lote",                      "13_previsao_em_lote",       True),
]


def pasta(n):
    return "trilha/%s" % ETAPAS[n - 1][2]


def pronta(n):
    return ETAPAS[n - 1][3]


# As etapas EXTRAS continuam na trilha, mas sao opcionais: aprofundam o assunto
# e nao contam para a disciplina (nao prendem a conclusao da trilha).
EXTRAS = (10,)


def conta(n):
    """A etapa conta para a disciplina (esta pronta e nao e extra)?"""
    return pronta(n) and n not in EXTRAS
