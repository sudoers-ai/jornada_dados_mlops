# -*- coding: utf-8 -*-
"""
O pseudonimo: o id_pessoa nao sai do checkout.

    pseudonimo(valor, segredo) -> 16 letras hexadecimais

E um HMAC-SHA256. O mesmo cliente da sempre o mesmo pseudonimo: o canary
continua sorteando pelo cliente, e a analise continua agrupando os pedidos de
cada um. Sem o segredo, ninguem volta do pseudonimo ao cliente.

Um sha256 sem segredo nao serve: os ids sao poucos, e basta calcular o sha256
de todos eles para achar cada um.
"""
import hashlib
import hmac


def pseudonimo(valor, segredo):
    return hmac.new(segredo.encode(), str(valor).encode(), hashlib.sha256).hexdigest()[:16]
