# -*- coding: utf-8 -*-
"""
O id_pessoa fora dos logs (etapa 9).

    cliente(id_pessoa)  o que o checkout manda no X-Cliente e o que fica gravado:
                        o pseudonimo do SEU governanca/privacidade.py, quando ele
                        existe; antes da etapa 9, o proprio id
    segredo()           o segredo do pseudonimo, em .segredos/pseudonimo (fora do git)

    make varrer         procura id_pessoa de verdade nos logs, nos fatos e na ml.producao
    make esquecer       troca, no que ja foi gravado, o id pelo pseudonimo, e aplica
                        o prazo de retencao da governanca/ficha.yaml
"""
import json
import os
import re
import secrets
import sys
import time

from liga.banco import C, F, N, R, RAIZ, V

SEGREDO = os.path.join(RAIZ, ".segredos", "pseudonimo")
FATOS = os.path.join(RAIZ, ".fatos")
VARREDURA = os.path.join(RAIZ, ".varredura")          # os logs dos containers, copiados pelo scripts/varrer.sh
PSEUDONIMO = re.compile(r"^[0-9a-f]{16}$")


def segredo():
    if not os.path.exists(SEGREDO):
        os.makedirs(os.path.dirname(SEGREDO), exist_ok=True)
        with open(SEGREDO, "w", encoding="utf-8") as fh:
            fh.write(secrets.token_hex(32))
        os.chmod(SEGREDO, 0o600)
    with open(SEGREDO, encoding="utf-8") as fh:
        return fh.read().strip()


def _funcao():
    if not os.path.exists(os.path.join(RAIZ, "governanca", "privacidade.py")):
        return None
    from governanca.privacidade import pseudonimo
    return pseudonimo


def cliente(id_pessoa):
    f = _funcao()
    if f is None or id_pessoa is None or (isinstance(id_pessoa, str) and PSEUDONIMO.match(id_pessoa)):
        return str(id_pessoa)
    return str(f(str(int(float(id_pessoa))), segredo()))


def _ids():
    from liga.banco import sql
    return set(sql("SELECT DISTINCT id_pessoa FROM ml.pedidos")["id_pessoa"].astype(int).astype(str))


def _cru(valor, ids):
    """O valor e um id_pessoa de verdade (e nao um pseudonimo)?"""
    if valor is None:
        return False
    v = str(valor).strip()
    if v.endswith(".0"):
        v = v[:-2]
    return v in ids


# -------------------------------------------------------------- os lugares
def _linhas_json(caminho):
    with open(caminho, encoding="utf-8", errors="replace") as fh:
        for linha in fh:
            linha = linha.strip()
            if linha.startswith("{"):
                try:
                    yield json.loads(linha)
                except ValueError:
                    continue


def _lugares():
    """(nome, caminho, tipo): onde um id_pessoa pode ter ficado."""
    if os.path.isdir(VARREDURA):
        for f in sorted(os.listdir(VARREDURA)):
            yield "log do container mlops_%s" % f[:-4], os.path.join(VARREDURA, f), "jsonl"
    if os.path.isdir(FATOS):
        for f in sorted(os.listdir(FATOS)):
            if f.startswith("trafego_") and f.endswith(".json"):
                yield ".fatos/" + f, os.path.join(FATOS, f), "trafego"
            elif f.endswith(".jsonl"):
                yield ".fatos/" + f, os.path.join(FATOS, f), "jsonl"


def _contar(caminho, tipo, ids):
    total = crus = 0
    if tipo == "trafego":
        with open(caminho, encoding="utf-8") as fh:
            regs = json.load(fh).get("registros", [])
        for r in regs:
            if "cliente" in r:
                total += 1
                crus += _cru(r["cliente"], ids)
    else:
        for d in _linhas_json(caminho):
            if d.get("cliente"):
                total += 1
                crus += _cru(d["cliente"], ids)
    return total, crus


def _producao(ids):
    from liga.banco import sql
    try:
        df = sql("SELECT id_pessoa FROM ml.producao")
    except Exception:                                    # noqa: BLE001
        return 0, 0
    return len(df), int(sum(_cru(v, ids) for v in df["id_pessoa"]))


def varrer():
    ids = _ids()
    achados = []
    print()
    print("%sA varredura%s %s(procura id_pessoa de verdade; um pseudônimo não conta)%s" % (N, F, C, F))
    print()
    for nome, caminho, tipo in list(_lugares()) + [("tabela ml.producao", None, "tabela")]:
        total, crus = _producao(ids) if tipo == "tabela" else _contar(caminho, tipo, ids)
        if total == 0:
            continue
        achados.append({"lugar": nome, "linhas": total, "com_id": crus})
        marca = "%s❌%s" % (R, F) if crus else "%s✅%s" % (V, F)
        print("  %s %-38s %5d linhas com cliente, %5d com o id_pessoa" % (marca, nome, total, crus))
    sujos = [a for a in achados if a["com_id"]]
    with open(os.path.join(FATOS, "varredura.json"), "w", encoding="utf-8") as fh:
        json.dump({"quando": time.time(), "lugares": achados, "limpo": not sujos,
                   "com_pseudonimo": _funcao() is not None}, fh)
    print()
    if sujos:
        print("%s❌ o id_pessoa está em %d lugar(es).%s" % (R, len(sujos), F))
        if _funcao() is None:
            print("   O checkout ainda manda o id: escreva o governanca/privacidade.py (seção 9.7)")
        else:
            print("   O que já foi gravado continua com o id: make esquecer (seção 9.8)")
        return False
    print("%s✅ nenhum id_pessoa nos logs, nos fatos e na ml.producao%s" % (V, F))
    return True


# -------------------------------------------------------------- esquecer
def _reescrever(caminho, transformar):
    """Reescreve o arquivo no lugar, sem mudar a data dele (as provas das etapas olham as datas)."""
    st = os.stat(caminho)
    transformar(caminho)
    os.utime(caminho, (st.st_atime, st.st_mtime))


def _ficha():
    import yaml
    caminho = os.path.join(RAIZ, "governanca", "ficha.yaml")
    if not os.path.exists(caminho):
        return {}
    with open(caminho, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def esquecer():
    if _funcao() is None:
        print("%s❌ falta o governanca/privacidade.py:%s sem o pseudônimo, não há o que pôr no lugar do id"
              " (seção 9.7)" % (R, F))
        return False
    ids = _ids()
    trocados = 0

    def fatos_trafego(caminho):
        nonlocal trocados
        with open(caminho, encoding="utf-8") as fh:
            t = json.load(fh)
        for r in t.get("registros", []):
            if _cru(r.get("cliente"), ids):
                r["cliente"] = cliente(r["cliente"])
                trocados += 1
        with open(caminho, "w", encoding="utf-8") as fh:
            json.dump(t, fh)

    def fatos_jsonl(caminho):
        nonlocal trocados
        saida = []
        with open(caminho, encoding="utf-8", errors="replace") as fh:
            for linha in fh:
                try:
                    d = json.loads(linha)
                except ValueError:
                    saida.append(linha.rstrip("\n"))
                    continue
                if isinstance(d, dict) and _cru(d.get("cliente"), ids):
                    d["cliente"] = cliente(d["cliente"])
                    trocados += 1
                saida.append(json.dumps(d, ensure_ascii=False))
        with open(caminho, "w", encoding="utf-8") as fh:
            fh.write("\n".join(saida) + ("\n" if saida else ""))

    for nome, caminho, tipo in _lugares():
        if caminho.startswith(VARREDURA):
            continue
        _reescrever(caminho, fatos_trafego if tipo == "trafego" else fatos_jsonl)
    print("  %d ids trocados pelo pseudônimo em .fatos/" % trocados)

    from liga.banco import motor, sql
    try:
        df = sql("SELECT * FROM ml.producao")
    except Exception:                                    # noqa: BLE001
        df = None
    if df is not None and not df.empty:
        n = int(sum(_cru(v, ids) for v in df["id_pessoa"]))
        df["id_pessoa"] = [cliente(v) if _cru(v, ids) else v for v in df["id_pessoa"]]
        dias = _ficha().get("retencao_dias")
        velhos = 0
        if isinstance(dias, int):
            import pandas as pd
            limite = pd.Timestamp.now() - pd.Timedelta(days=dias)
            velhos = int((pd.to_datetime(df["recebido_em"]) < limite).sum())
            df = df[pd.to_datetime(df["recebido_em"]) >= limite]
        df.to_sql("producao", motor(), schema="ml", if_exists="replace", index=False)
        print("  ml.producao: %d ids trocados pelo pseudônimo; %d pedidos além do prazo de retenção apagados"
              % (n, velhos))
    return True


if __name__ == "__main__":
    comando = sys.argv[1] if len(sys.argv) > 1 else "varrer"
    if comando == "esquecer":
        sys.exit(0 if esquecer() else 1)
    sys.exit(0 if varrer() else 1)
