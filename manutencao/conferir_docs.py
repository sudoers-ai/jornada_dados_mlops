# -*- coding: utf-8 -*-
"""
Confere se a documentacao diz a verdade sobre o repositorio:

    make testar-docs

  1. todo link relativo e ancora interna citados nos .md existem;
  2. todo `make <alvo>` citado existe, e todo e=N e uma etapa;
  3. todo arquivo `pasta/arquivo` citado em codigo no texto existe
     (menos os que o aluno cria: servico/Dockerfile e servico/modelo/);
  4. o gabarito (alvo, arquivos e mencao em mensagem) nao voltou ao
     repositorio publico.
"""
import os
import re
import sys
from urllib.parse import unquote

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V, R, F = "\033[92m", "\033[91m", "\033[0m"
CRIADOS_PELO_ALUNO = {"servico/Dockerfile", "testes/test_features.py", "testes/test_modelo.py", "testes/test_api.py",
                      ".github/workflows/ci.yml", "treino/params.yaml", "treino/treinar.py",
                      "treino/portao.yaml", "treino/portao.py", "treino/ruim.yaml",
                      "producao/deploy.sh", "producao/nginx/ativo.inc",
                      "treino/desafiante.yaml", "treino/ab.py",
                      "producao/nginx/experimento.location", "producao/nginx/experimento.http",
                      "observabilidade/alertas.yml", "governanca/model_card.md",
                      "servico/requirements.lock", "negocio/placar.md",
                      "monitoramento/grupos.yaml", "monitoramento/erro.py", "monitoramento/erro.md",
                      "lote/lote.yaml", "lote/pontuar.py", "lote/resultado.md",
                      "treino/vigia.yaml", "treino/vigia.py", "treino/retreino.yaml",
                      "governanca/ficha.yaml", "governanca/privacidade.py",
                      "negocio/premissas.yaml", "negocio/valor.py",
                      # criados pelos chamados dos cenarios: nao ficam no repositorio.
                      # observabilidade/alertas_plantao.yml: cenarios/p1/abrir.sh o copia de
                      #   cenarios/p1/alertas_plantao.yml (o aluno conserta a regra FilaAltaNoSlot).
                      # treino/grupos.py e treino/grupos.yaml: o que o aluno entrega no chamado s3.
                      # governanca/liberar.py: o aluno escreve no chamado s1 (ver cenarios/s1/dica3.md).
                      "observabilidade/alertas_plantao.yml",
                      "treino/grupos.py", "treino/grupos.yaml",
                      "governanca/liberar.py"}
erros, n_links, n_make = [], 0, 0


def ler(c):
    with open(os.path.join(RAIZ, c), encoding="utf-8") as fh:
        return fh.read()


def arquivos(ext):
    for raiz, pastas, nomes in os.walk(RAIZ):
        pastas[:] = [p for p in pastas if p not in {".git", "saida", "entregas", ".ipynb_checkpoints", ".fatos"}]
        for n in sorted(nomes):
            if n.endswith(ext):
                yield os.path.relpath(os.path.join(raiz, n), RAIZ)


def ancora(titulo):
    t = re.sub(r"[`*]", "", titulo.strip().lower())
    return re.sub(r"[^\w\- ]", "", t).replace(" ", "-")


def ancoras(md):
    return {ancora(t) for t in re.findall(r"^#+ (.*)$", ler(md), re.M)}


_mk = ler("Makefile") + ("\n" + ler("liga.mk") if os.path.exists(os.path.join(RAIZ, "liga.mk")) else "")
alvos = set(re.findall(r"^([a-zA-Z0-9_-]+):", _mk, re.M))  # tambem os alvos do liga.mk incluido (make instalar etc.)
etapas = sorted(d for d in os.listdir(os.path.join(RAIZ, "trilha")) if re.match(r"\d\d_", d))
textos = [(m, ler(m)) for m in arquivos(".md")]

for arq, texto in textos:
    for alvo in re.findall(r"\]\(([^)\s]+)", re.sub(r"```.*?```", "", texto, flags=re.S)):
        if re.match(r"(https?|mailto):", alvo):
            continue
        n_links += 1
        caminho, _, anc = unquote(alvo).partition("#")
        destino = os.path.normpath(os.path.join(os.path.dirname(arq), caminho)) if caminho else arq
        if not os.path.exists(os.path.join(RAIZ, destino)):
            erros.append("%s: link quebrado -> %s" % (arq, alvo))
        elif anc and destino.endswith(".md") and anc not in ancoras(destino):
            erros.append("%s: ancora inexistente -> %s" % (arq, alvo))
    for alvo, resto in re.findall(r"\bmake ([a-z][a-z0-9_-]*)([^\n`|]*)", texto):
        if alvo in ("command", "git"):
            continue
        if "🚧 **Em construção.**" in texto and alvo not in ("conferir",):
            continue                # etapa planejada: cita o alvo que ainda vai existir
        n_make += 1
        if alvo not in alvos:
            erros.append("%s: `make %s` nao existe" % (arq, alvo))
        for e in re.findall(r"\be=(\d+)", resto):
            if not 1 <= int(e) <= len(etapas):
                erros.append("%s: etapa %s nao existe" % (arq, e))
    for c in re.findall(r"`((?:liga|api|servico|carga|scripts|docs|trilha|testes|manutencao|gabarito|treino|producao|observabilidade|governanca|negocio|\.github)/[\w./-]+\.\w+|servico/Dockerfile)`", texto):
        if c not in CRIADOS_PELO_ALUNO and not os.path.exists(os.path.join(RAIZ, c)):
            erros.append("%s: arquivo citado nao existe -> %s" % (arq, c))

# o gabarito e privado: nem o alvo, nem os arquivos, nem a mencao podem voltar
for raiz, pastas, nomes in os.walk(RAIZ):
    pastas[:] = [p for p in pastas if p not in {".git", "saida", "entregas", "chamados", "__pycache__",
                                                ".ipynb_checkpoints", ".fatos"}]
    for n in sorted(pastas + nomes):
        if "gabarito" in n.lower():
            erros.append("%s: arquivo de gabarito no publico" % os.path.relpath(os.path.join(raiz, n), RAIZ))
for alvo in sorted(a for a in alvos if a.startswith("gabarito")):
    erros.append("Makefile: o alvo `make %s` voltou ao publico" % alvo)
for arq in list(arquivos(".py")) + list(arquivos(".sh")):
    if not arq.startswith(("manutencao" + os.sep, "carga" + os.sep)) and "make gabarito" in ler(arq):
        erros.append("%s: mensagem oferece `make gabarito`" % arq)

print("links: %d   comandos make: %d   etapas: %d" % (n_links, n_make, len(etapas)))
for e in erros:
    print("%s❌%s %s" % (R, F, e))
if erros:
    sys.exit(1)
print("%s✅ Documentação consistente.%s" % (V, F))
