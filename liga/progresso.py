# -*- coding: utf-8 -*-
"""O seu placar na trilha:  make progresso"""
import os

from liga.banco import A, C, F, N, RAIZ, V
from liga.conferir import conferiu
from liga.etapas import ETAPAS


def _comecou(n):
    """A etapa ja tem alguma coisa feita (mesmo que com pendencias)?"""
    if n == 1:
        return os.path.exists(os.path.join(RAIZ, "servico", "modelo", "modelo.json"))
    return False


def progresso():
    feitas = 0
    prontas = [n for n, _, _, ok in ETAPAS if ok]
    print()
    print("%sO seu placar%s" % (N, F))
    print()
    for n, nome, _, ok in ETAPAS:
        if not ok:
            estado = "%s🚧 em construção%s" % (C, F)
        elif conferiu(n):
            feitas += 1
            estado = "%s✅ concluída%s" % (V, F)
        elif _comecou(n):
            estado = "%s⚠️  com pendências: make conferir e=%d%s" % (A, n, F)
        else:
            estado = "%s⏳ a fazer%s" % (C, F)
        print("  Etapa %2d  %-38s %s" % (n, nome, estado))
    total = len(prontas)
    print()
    print("  %s  %d de %d etapas prontas concluídas" % ("█" * feitas + "░" * (total - feitas), feitas, total))
    print()


if __name__ == "__main__":
    progresso()
