# -*- coding: utf-8 -*-
"""A trilha: numero da etapa, nome, pasta do roteiro e se a etapa ja esta pronta."""

ETAPAS = [
    (1,  "Do registry à imagem",                  "01_do_registry_a_imagem",   True),
    (2,  "Testes e integração contínua",          "02_testes_e_ci",            False),
    (3,  "Pipeline reprodutível",                 "03_pipeline_reprodutivel",  False),
    (4,  "O portão de promoção",                  "04_portao_de_promocao",     False),
    (5,  "Deploy e rollback",                     "05_deploy_e_rollback",      False),
    (6,  "Shadow, canary e A/B",                  "06_shadow_canary_ab",       False),
    (7,  "Observabilidade: Prometheus e Grafana", "07_observabilidade",        False),
    (8,  "Drift e o gatilho de retreino",         "08_drift_e_retreino",       False),
    (9,  "Governança e LGPD",                     "09_governanca",             False),
    (10, "Segurança da cadeia",                   "10_seguranca",              False),
    (11, "LLMOps (bônus)",                        "11_llmops",                 False),
]


def pasta(n):
    return "trilha/%s" % ETAPAS[n - 1][2]


def pronta(n):
    return ETAPAS[n - 1][3]
