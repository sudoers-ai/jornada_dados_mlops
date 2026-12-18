# -*- coding: utf-8 -*-
"""O seu placar na trilha:  make progresso"""
import os

from liga.banco import A, C, F, N, RAIZ, V
from liga.conferir import conferiu
from liga.etapas import ETAPAS, EXTRAS


def _comecou(n):
    """A etapa ja tem alguma coisa feita (mesmo que com pendencias)?"""
    if n == 1:
        return os.path.exists(os.path.join(RAIZ, "servico", "modelo", "modelo.json"))
    if n == 2:
        return any(os.path.exists(os.path.join(RAIZ, "testes", a))
                   for a in ("test_features.py", "test_modelo.py", "test_api.py"))
    if n == 3:
        return os.path.exists(os.path.join(RAIZ, "treino", "params.yaml"))
    if n == 4:
        return os.path.exists(os.path.join(RAIZ, "treino", "portao.yaml"))
    if n == 5:
        return os.path.exists(os.path.join(RAIZ, "producao", "deploy.sh"))
    if n == 6:
        return os.path.exists(os.path.join(RAIZ, "treino", "desafiante.yaml"))
    if n == 7:
        return os.path.exists(os.path.join(RAIZ, "observabilidade", "alertas.yml"))
    if n == 8:
        return os.path.exists(os.path.join(RAIZ, "treino", "vigia.yaml"))
    if n == 9:
        return os.path.exists(os.path.join(RAIZ, "governanca", "ficha.yaml"))
    if n == 10:
        return os.path.exists(os.path.join(RAIZ, "servico", "requirements.lock"))
    if n == 11:
        return os.path.exists(os.path.join(RAIZ, "negocio", "premissas.yaml"))
    if n == 12:
        return os.path.exists(os.path.join(RAIZ, "monitoramento", "grupos.yaml"))
    if n == 13:
        return os.path.exists(os.path.join(RAIZ, "lote", "lote.yaml"))
    return False


def completa():
    """A trilha esta completa? Exige so as etapas que CONTAM; as extras (como a 10) sao opcionais."""
    return all(conferiu(n) for n, _, _, ok in ETAPAS if ok and n not in EXTRAS)


def progresso():
    contam = [n for n, _, _, ok in ETAPAS if ok and n not in EXTRAS]
    feitas_contam = set()
    print()
    print("%sO seu placar%s" % (N, F))
    print()
    for n, nome, _, ok in ETAPAS:
        extra = n in EXTRAS
        if not ok:
            estado = "%s🚧 em construção%s" % (C, F)
        elif conferiu(n):
            if not extra:
                feitas_contam.add(n)
            estado = "%s✅ concluída%s" % (V, F)
        elif _comecou(n):
            estado = "%s⚠️  com pendências: make conferir e=%d%s" % (A, n, F)
        else:
            estado = "%s⏳ a fazer%s" % (C, F)
        marca = "  %s(extra, opcional)%s" % (C, F) if extra else ""
        print("  Etapa %2d  %-38s %s%s" % (n, nome, estado, marca))
    feitas = len(feitas_contam)
    total = len(contam)
    print()
    print("  %s  %d de %d etapas que contam concluídas" % ("█" * feitas + "░" * (total - feitas), feitas, total))
    # a trilha completa sai do proprio laco (as etapas que contam, todas concluidas),
    # sem reconferir tudo de novo com completa().
    if set(contam) == feitas_contam:
        print("  %s🏁 Trilha completa.%s A etapa 10 é extra (opcional). Siga para os desafios: desafios/desafios.md"
              % (V, F))
    print()


if __name__ == "__main__":
    progresso()
