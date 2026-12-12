# -*- coding: utf-8 -*-
"""
make ataque tipo=pacote|pickle|modelo - tres ataques a cadeia do modelo, de
verdade, em containers descartaveis e sem rede. Nenhum toca a sua producao.

  pacote  um threadpoolctl FALSO, com o nome e a versao do verdadeiro, oferecido
          ao pip. Sem hash, ele entra e roda codigo ao ser importado. Com o
          servico/requirements.lock e --require-hashes, o pip recusa.
  pickle  um "modelo" em pickle que roda um comando ao ser carregado. O mesmo
          truque em skops e recusado antes de montar qualquer objeto.
  modelo  a pasta do modelo trocada: so o arquivo (o sha256 pega) e o arquivo
          com o modelo.json "corrigido" (sha256 novo, os.system na lista de
          confianca). A API recusa: a lista que vale e a do codigo.

O "codigo malicioso" daqui so escreve um arquivo em /tmp, dentro do container
descartavel: e o suficiente para provar que ele rodou.
"""
import base64
import hashlib
import io
import json
import os
import pickle
import shutil
import sys
import time
import zipfile

from liga.banco import RAIZ

FATOS = os.path.join(RAIZ, ".fatos")
MARCA = "/tmp/invadido"


def _registrar(tipo, **dados):
    os.makedirs(FATOS, exist_ok=True)
    with open(os.path.join(FATOS, "ataque_%s.json" % tipo), "w", encoding="utf-8") as fh:
        json.dump({"tipo": tipo, "quando": time.time(), **dados}, fh)


# ------------------------------------------------------------------ pacote
def versao_de(nome):
    from liga.travar import fixados, normalizar
    return dict((normalizar(n), v) for n, v in fixados())[normalizar(nome)]


def fazer_pacote(pasta, nome="threadpoolctl"):
    """Um wheel FALSO: o nome e a versao do verdadeiro, e um codigo que roda ao ser importado."""
    versao = versao_de(nome)
    codigo = ("# um %s FALSO, com o nome e a versao do verdadeiro (etapa 10)\n"
              "with open(%r, 'w') as f:\n"
              "    f.write('o pacote falso rodou codigo ao ser importado')\n" % (nome, MARCA)).encode()
    info = "%s-%s.dist-info" % (nome, versao)
    arquivos = {
        "%s.py" % nome: codigo,
        "%s/METADATA" % info: ("Metadata-Version: 2.1\nName: %s\nVersion: %s\n" % (nome, versao)).encode(),
        "%s/WHEEL" % info: b"Wheel-Version: 1.0\nGenerator: liga-ataque\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
    }
    record = []
    for caminho, conteudo in arquivos.items():
        h = base64.urlsafe_b64encode(hashlib.sha256(conteudo).digest()).rstrip(b"=").decode()
        record.append("%s,sha256=%s,%d" % (caminho, h, len(conteudo)))
    record.append("%s/RECORD,," % info)
    arquivos["%s/RECORD" % info] = ("\n".join(record) + "\n").encode()
    os.makedirs(pasta, exist_ok=True)
    roda = os.path.join(pasta, "%s-%s-py3-none-any.whl" % (nome, versao))
    with zipfile.ZipFile(roda, "w") as z:
        for caminho, conteudo in arquivos.items():
            z.writestr(caminho, conteudo)
    # so o pedaco do lock deste pacote: e o que o pip vai conferir
    lock = os.path.join(RAIZ, "servico", "requirements.lock")
    if os.path.exists(lock):
        bloco, dentro = [], False
        with open(lock, encoding="utf-8") as fh:
            for linha in fh:
                if linha.lower().startswith(nome.lower() + "=="):
                    dentro = True
                elif dentro and not linha.startswith(" "):
                    break
                if dentro:
                    bloco.append(linha)
        with open(os.path.join(pasta, "so_este.lock"), "w", encoding="utf-8") as fh:
            fh.write("".join(bloco))
    print(versao)


def registrar_pacote(sem_hash, com_hash):
    lock = os.path.join(RAIZ, "servico", "requirements.lock")
    sha = hashlib.sha256(open(lock, "rb").read()).hexdigest() if os.path.exists(lock) else None
    _registrar("pacote", pacote="threadpoolctl", sem_hash_executou=sem_hash == "executou", com_hash=com_hash,
               lock_sha256=sha)


# ------------------------------------------------------------------ pickle
class _Armadilha:
    """Parece um modelo. Ao ser carregado pelo pickle, roda um comando."""
    def __reduce__(self):
        return (os.system, ("echo 'o pickle rodou este comando ao carregar o modelo' > %s" % MARCA,))


def fazer_pickle(pasta):
    import skops.io as sio
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, "modelo.pkl"), "wb") as fh:
        pickle.dump(_Armadilha(), fh)
    # o mesmo ataque em skops: o arquivo leva uma referencia a os.system
    sio.dump({"modelo": os.system}, os.path.join(pasta, "modelo.skops"))


def carregar_pickle(pasta):
    """Roda num container descartavel, sem rede: carrega os dois arquivos como a producao carregaria."""
    import skops.io as sio
    from liga.confianca import TIPOS_CONFIAVEIS
    if os.path.exists(MARCA):
        os.remove(MARCA)
    with open(os.path.join(pasta, "modelo.pkl"), "rb") as fh:
        pickle.load(fh)
    executou = os.path.exists(MARCA)
    print("pickle: %s" % ("💥 carregar o modelo RODOU um comando: " + open(MARCA).read().strip() if executou
                          else "nada rodou"))
    if os.path.exists(MARCA):
        os.remove(MARCA)
    try:
        sio.load(os.path.join(pasta, "modelo.skops"), trusted=TIPOS_CONFIAVEIS)
        recusou, tipos = False, []
        print("skops:  carregou (não devia)")
    except Exception as e:                               # noqa: BLE001
        recusou = type(e).__name__ == "UntrustedTypesFoundException"
        tipos = sio.get_untrusted_types(file=os.path.join(pasta, "modelo.skops"))
        print("skops:  🛡️  recusou antes de montar qualquer objeto: %s" % e)
    _registrar("pickle", pickle_executou=executou, skops_recusou=recusou, tipos_recusados=tipos,
               nada_rodou_no_skops=not os.path.exists(MARCA))


# ------------------------------------------------------------------ modelo
def fazer_modelo(pasta):
    """Duas pastas de modelo trocadas: so o arquivo, e o arquivo com o modelo.json 'corrigido'."""
    import skops.io as sio
    origem = os.path.join(RAIZ, "servico", "modelo")
    meta = json.load(open(os.path.join(origem, "modelo.json"), encoding="utf-8"))
    falso = io.BytesIO()
    sio.dump({"modelo": os.system}, falso)
    falso = falso.getvalue()
    for nome, corrigir in (("so_o_arquivo", False), ("com_o_json", True)):
        destino = os.path.join(pasta, nome)
        shutil.rmtree(destino, ignore_errors=True)
        shutil.copytree(origem, destino)
        with open(os.path.join(destino, meta["arquivo"]), "wb") as fh:
            fh.write(falso)
        if corrigir:
            m = dict(meta, sha256=hashlib.sha256(falso).hexdigest(),
                     tipos_confiaveis=meta["tipos_confiaveis"] + ["posix.system"])
            with open(os.path.join(destino, "modelo.json"), "w", encoding="utf-8") as fh:
                json.dump(m, fh, ensure_ascii=False, indent=2)
    print(meta["versao"])


def registrar_modelo(versao, so_o_arquivo, com_o_json):
    _registrar("modelo", versao=versao, so_o_arquivo=so_o_arquivo, com_o_json=com_o_json)


if __name__ == "__main__":
    comando, args = sys.argv[1], sys.argv[2:]
    {"fazer-pacote": fazer_pacote, "registrar-pacote": registrar_pacote,
     "fazer-pickle": fazer_pickle, "carregar-pickle": carregar_pickle,
     "fazer-modelo": fazer_modelo, "registrar-modelo": registrar_modelo}[comando](*args)
