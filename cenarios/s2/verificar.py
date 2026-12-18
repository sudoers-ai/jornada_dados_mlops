# -*- coding: utf-8 -*-
"""s2: os logs dos dois slots depois dos pedidos novos: o cliente pelo pseudonimo, e nenhum id_pessoa."""
import json
import sys

import numpy as np

from cenarios.comum import ESTADO, erro, ler, ok

ativo, outro, camp = sys.argv[1], sys.argv[2], sys.argv[3]
ref = {r["id_pedido"]: r for r in ler("s2.referencia.json")}


def linhas(nome):
    """A ultima linha de cada pedido de referencia (por evento): o fim do log traz tambem as de antes."""
    ultima = {}
    caminho = ESTADO / ("s2.log_%s" % nome)
    for linha in (caminho.read_text(encoding="utf-8", errors="replace").splitlines() if caminho.exists() else []):
        linha = linha.strip()
        i = linha.find("{")
        if i < 0:
            continue
        try:
            d = json.loads(linha[i:])
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("id_pedido") in ref:
            ultima[(str(d.get("evento")), d["id_pedido"])] = d
    return list(ultima.values())


def tem(valor, cru):
    """O valor (ou algo dentro dele) e o id_pessoa de verdade?"""
    if isinstance(valor, dict):
        return any(tem(v, cru) for v in valor.values())
    if isinstance(valor, list):
        return any(tem(v, cru) for v in valor)
    v = str(valor).strip()
    return v[:-2] == cru if v.endswith(".0") else v == cru


def com_id(d):
    cru = str(ref[d["id_pedido"]]["id_pessoa"])
    return any(tem(v, cru) for k, v in d.items() if k != "id_pedido")


# o slot que recebe os pedidos: o log da Prevencao continua, com o pseudonimo
ls = list(linhas("ativo"))
vazadas = [d for d in ls if com_id(d)]
certas = {d["id_pedido"] for d in ls if d.get("cliente") == ref[d["id_pedido"]]["cliente"]}
if vazadas:
    erro("o log do slot %s (o que recebe os pedidos) ainda grava o id_pessoa: %s" % (ativo, json.dumps(vazadas[0])[:150]))
elif not ls:
    erro("o log do slot %s não tem mais a nota de cada pedido: a Prevenção perdeu a ferramenta dela" % ativo)
elif len(certas) < len(ref):
    errada = next((d for d in ls if d["id_pedido"] not in certas), {})
    erro("no log do slot %s, %d de %d notas não trazem o cliente pelo pseudônimo, o do X-Cliente (ex.: %s)"
         % (ativo, len(ref) - len(certas), len(ref), json.dumps(errada)[:150]))
else:
    ok("o slot %s grava a nota de cada um dos %d pedidos novos com o cliente pelo pseudônimo, e nenhum id_pessoa"
       % (ativo, len(ref)))

# o slot do rollback: se um dia receber os pedidos, tambem nao pode gravar o id
vazadas = [d for d in linhas("outro") if com_id(d)]
if vazadas:
    erro("o slot %s (o do rollback) grava o id_pessoa no log: o próximo make rollback traz o vazamento de volta (%s)"
         % (outro, json.dumps(vazadas[0])[:120]))
else:
    ok("o slot %s (o do rollback) também não grava o id_pessoa" % outro)

# a producao continua no @champion, com as mesmas notas
r = ler("s2.ativo.json")
if any(x.get("status") != 200 for x in r):
    erro("a produção (porta 8200) não pontuou os pedidos novos (status %s)" % r[0].get("status"))
else:
    versoes = {x["versao"] for x in r}
    p = np.array([x["resultados"][0]["probabilidade"] for x in r])
    esperado = np.array([x["probabilidade"] for x in ref.values()])
    if versoes != {camp}:
        erro("a produção respondeu a versão %s, e o @champion é a %s" % (", ".join(sorted(versoes)), camp))
    elif len(p) != len(esperado) or not np.allclose(p, esperado, rtol=0, atol=1e-6):
        erro("a produção mudou as notas dos pedidos: a correção não pode mexer no modelo")
    else:
        ok("a produção continua na versão %s, com as mesmas notas de antes" % camp)
