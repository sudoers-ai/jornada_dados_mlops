#!/usr/bin/env bash
# ==========================================================================
# Junta o que so o Docker da SUA maquina sabe (imagens, containers) num
# arquivo que o `make conferir` le de dentro do container.
#
#   bash scripts/fatos.sh [etapa]      grava .fatos/*.json
#
# O conferir roda dentro do container `jupyter`, que nao enxerga o Docker
# (de proposito: dar o Docker a um container e dar a ele a sua maquina).
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
# imagem de ferramentas da familia (liga.versao); o padrao vale fora do make
source ./liga.versao 2>/dev/null || true; FAMILIA="${FAMILIA:-2027.1}"
FERRAMENTAS="ghcr.io/sudoers-ai/liga-jupyter:${FAMILIA}"
mkdir -p .fatos
etapa="${1:-}"

# etapa 1: a imagem da versao exportada, o autoteste sem rede e o container no ar
if [ -z "$etapa" ] || [ "$etapa" = "1" ]; then
  rm -f .fatos/imagem.json .fatos/sem_rede.json .fatos/servico.json .fatos/ferramentas.json
  versao=$(sed -n 's/.*"versao": *"\([0-9][0-9]*\)".*/\1/p' servico/modelo/modelo.json 2>/dev/null | head -1)
  docker image inspect "$FERRAMENTAS" --format '{{json .}}' > .fatos/ferramentas.json 2>/dev/null \
    || rm -f .fatos/ferramentas.json
  if [ -n "$versao" ]; then
    tag="jornada_dados_mlops/antifraude:v${versao}"
    if docker image inspect "$tag" --format '{{json .}}' > .fatos/imagem.json 2>/dev/null; then
      saida=$(docker run --rm --network none "$tag" python -m servico.autoteste --json 2>.fatos/sem_rede.erro)
      codigo=$?
      erro=$(tail -3 .fatos/sem_rede.erro 2>/dev/null | tr '\n' ' ' | sed 's/["\\]/ /g')
      rm -f .fatos/sem_rede.erro
      if [ $codigo -eq 0 ] && [ -n "$saida" ]; then
        echo "{\"codigo\": 0, \"resultado\": ${saida}}" > .fatos/sem_rede.json
      else
        echo "{\"codigo\": ${codigo}, \"erro\": \"${erro}\"}" > .fatos/sem_rede.json
      fi
    else
      rm -f .fatos/imagem.json
    fi
  fi
fi

# a producao: o mlops_servico da etapa 1 ou, depois da etapa 5, o slot ativo atras do proxy
source scripts/producao.sh
a=$(ativo)
proxy=false
[ "$(docker inspect -f '{{.State.Running}}' mlops_proxy 2>/dev/null)" = "true" ] && proxy=true
echo "{\"ativo\": \"${a}\", \"proxy\": ${proxy}, \"azul\": \"$(versao_do_slot azul)\", \"verde\": \"$(versao_do_slot verde)\"}" \
  > .fatos/producao.json
if [ -n "$a" ]; then
  docker inspect "mlops_$a" --format '{{json .}}' > .fatos/servico.json 2>/dev/null || rm -f .fatos/servico.json
else
  docker inspect mlops_servico --format '{{json .}}' > .fatos/servico.json 2>/dev/null || rm -f .fatos/servico.json
fi

# etapa 10: o que esta instalado na imagem que esta no ar, e quando ela foi montada
rm -f .fatos/pip_freeze.txt .fatos/imagem_no_ar.json .fatos/historia_no_ar.txt
c=mlops_servico
[ -n "$a" ] && c="mlops_$a"
if [ "$(docker inspect -f '{{.State.Running}}' "$c" 2>/dev/null)" = "true" ]; then
  docker exec "$c" pip freeze > .fatos/pip_freeze.txt 2>/dev/null || rm -f .fatos/pip_freeze.txt
  # as instrucoes com que a imagem foi montada (o docker image history)
  docker image history --no-trunc --format '{{.CreatedBy}}' "$(docker inspect -f '{{.Image}}' "$c")" \
    > .fatos/historia_no_ar.txt 2>/dev/null || rm -f .fatos/historia_no_ar.txt
fi
exit 0
