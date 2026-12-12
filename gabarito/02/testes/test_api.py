# -*- coding: utf-8 -*-
"""
Os testes da API da imagem (servico/app.py). O TestClient chama as rotas
direto, sem subir servidor nem abrir porta: o teste leva menos de um segundo.
"""
import json

import numpy as np

EXEMPLO = {"id_pedido": 1, "dt_venda": "2026-09-01T14:20:00", "valor_total": 1200.0, "qtd_itens": 2}


def corpo(X):
    """Pedidos de um DataFrame no formato que a API recebe."""
    return {"pedidos": json.loads(X.to_json(orient="records", date_format="iso"))}


def test_health(cliente):
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_a_api_da_a_mesma_nota_que_o_modelo(cliente, modelo, teste):
    X, _ = teste
    amostra = X.head(200)
    r = cliente.post("/predict", json=corpo(amostra))
    assert r.status_code == 200
    da_api = np.array([x["probabilidade"] for x in r.json()["resultados"]])
    np.testing.assert_allclose(da_api, modelo.predict_proba(amostra)[:, 1], atol=1e-9)


def test_revisar_segue_o_threshold_da_versao(cliente, meta, teste):
    X, _ = teste
    r = cliente.post("/predict", json=corpo(X.head(300))).json()
    assert r["threshold"] == meta["threshold"]
    assert all(x["revisar"] == (x["probabilidade"] >= meta["threshold"]) for x in r["resultados"])


def test_valor_negativo_e_recusado(cliente):
    r = cliente.post("/predict", json={"pedidos": [{**EXEMPLO, "valor_total": -10}]})
    assert r.status_code == 422


def test_lista_vazia_e_recusada(cliente):
    assert cliente.post("/predict", json={"pedidos": []}).status_code == 422
