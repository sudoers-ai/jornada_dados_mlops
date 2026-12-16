**Como resolver.** Em `liga/contrato.py`:

    def _hora_de_brasilia(x):
        """Data com fuso vira a hora de Brasilia, sem fuso (a do treino). Sem fuso, fica como esta."""
        t = pd.Timestamp(x)
        return t.tz_convert("America/Sao_Paulo").tz_localize(None) if t.tzinfo is not None else t

e, dentro de `arrumar()`:

        df["dt_venda"] = pd.to_datetime(df["dt_venda"].map(_hora_de_brasilia))

Em `testes/test_api.py` (com `import pytest` no topo; `EXEMPLO` é um pedido válido):

    def test_pedido_com_fuso_tem_a_nota_da_hora_de_brasilia(cliente):
        sem_fuso = {**EXEMPLO, "dt_venda": "2026-09-01T23:30:00"}
        com_fuso = {**EXEMPLO, "dt_venda": "2026-09-01T23:30:00-03:00"}
        em_utc = {**EXEMPLO, "dt_venda": "2026-09-02T02:30:00Z"}
        r = cliente.post("/predict", json={"pedidos": [sem_fuso, com_fuso, em_utc]})
        assert r.status_code == 200
        p = [x["probabilidade"] for x in r.json()["resultados"]]
        assert p[1] == pytest.approx(p[0]) and p[2] == pytest.approx(p[0])

Depois: `make testar`, `make imagem`, `make deploy v=N` (N é a versão do `@champion`) e
`make conferir c=j2`.
