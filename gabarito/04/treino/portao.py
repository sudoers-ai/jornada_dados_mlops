# -*- coding: utf-8 -*-
"""
O portao: as regras de treino/portao.yaml aplicadas as medidas do candidato.

    decidir(medidas, regras) -> lista de motivos para barrar (vazia = aprovado)

As medidas chegam prontas do make portao (liga/portao.py):

    ap               AP do candidato no teste
    ap_campeao       AP do @champion de agora, nos mesmos pedidos
    fila             fracao dos pedidos do teste acima do threshold do candidato
    latencia_p95_ms  95% das previsoes de um pedido levam ate isto
    tamanho_mb       o tamanho do arquivo do modelo
    tem_receita      o run guardou a receita (veio do make treinar)
"""


def decidir(m, regras):
    motivos = []
    if m["ap"] < regras["ap_minimo"]:
        motivos.append("AP %.3f abaixo do mínimo %.2f" % (m["ap"], regras["ap_minimo"]))
    if m["ap_campeao"] - m["ap"] > regras["perda_maxima_de_ap"]:
        motivos.append("perde %.3f de AP para o campeão (o máximo é %.2f)"
                       % (m["ap_campeao"] - m["ap"], regras["perda_maxima_de_ap"]))
    if m["fila"] > regras["fila_maxima"]:
        motivos.append("manda %.0f%% dos pedidos para revisão (o máximo é %.0f%%)"
                       % (100 * m["fila"], 100 * regras["fila_maxima"]))
    if m["latencia_p95_ms"] > regras["latencia_p95_ms"]:
        motivos.append("p95 de %.0f ms por pedido (o máximo é %d ms)" % (m["latencia_p95_ms"], regras["latencia_p95_ms"]))
    if m["tamanho_mb"] > regras["tamanho_maximo_mb"]:
        motivos.append("o modelo tem %.0f MB (o máximo é %d MB)" % (m["tamanho_mb"], regras["tamanho_maximo_mb"]))
    if regras["exige_receita"] and not m["tem_receita"]:
        motivos.append("não guardou a receita: ninguém consegue refazer esta versão")
    return motivos
