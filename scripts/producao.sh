#!/usr/bin/env bash
# ==========================================================================
# A producao azul/verde (etapa 5): as pecas que o producao/deploy.sh usa.
#
#   source scripts/producao.sh       (dentro de um script: as funcoes)
#   bash scripts/producao.sh estado  mostra os slots e qual esta no ar
#   bash scripts/producao.sh voltar  vira o trafego para o outro slot (so o trafego)
#   bash scripts/producao.sh religar liga de novo a producao (depois de um make derruba)
#
# Os slots sao dois containers, mlops_azul e mlops_verde, cada um com uma
# imagem do antifraude (as tags :azul e :verde). O proxy (mlops_proxy) manda
# os pedidos para o slot escrito em producao/nginx/ativo.inc.
# ==========================================================================
_RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
_ATIVO="$_RAIZ/producao/nginx/ativo.inc"
_DC="docker compose --project-directory $_RAIZ --profile azulverde"

# As funcoes funcionam dentro de um script com `set -euo pipefail`: nenhuma
# falha calada; quando algo da errado, elas dizem o que e devolvem 1.

ativo() {                     # o slot que recebe o trafego: azul, verde ou nada
  [ -f "$_ATIVO" ] || return 0
  sed -nE 's/^ *server (azul|verde):8000;.*/\1/p' "$_ATIVO" | head -1
}

outro() {                     # o outro slot (o livre)
  if [ "${1:-}" = "azul" ]; then echo verde; else echo azul; fi
}

ligado() {                    # o container do slot esta rodando?
  [ "$(docker inspect -f '{{.State.Running}}' "mlops_$1" 2>/dev/null)" = "true" ]
}

versao_do_slot() {            # a versao do modelo na imagem do slot (rotulo da etapa 1)
  ligado "$1" || return 0
  docker inspect -f '{{index .Config.Labels "liga.modelo.versao"}}' "mlops_$1" 2>/dev/null || true
}

subir_slot() {                # subir_slot verde 7: a imagem :v7 vira :verde e o container e recriado
  local slot="$1" versao="$2" imagem="jornada_dados_mlops/antifraude:v$2"
  if ! docker image inspect "$imagem" >/dev/null 2>&1; then
    echo "❌ a imagem $imagem não existe: rode make exportar e make imagem (ou make promover)" >&2
    return 1
  fi
  docker tag "$imagem" "jornada_dados_mlops/antifraude:$slot"
  local saida
  saida=$($_DC up -d --no-deps --force-recreate --quiet-pull "$slot" 2>&1) || true
  ligado "$slot" || { echo "$saida" | tail -5 >&2; echo "❌ o container mlops_$slot não subiu: make logs s=$slot" >&2; return 1; }
}

esperar_saudavel() {          # espera o HEALTHCHECK da imagem dizer healthy (ate 60 s)
  local slot="$1" i estado
  for i in $(seq 1 60); do
    estado=$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{end}}' "mlops_$slot" 2>/dev/null)
    [ "$estado" = "healthy" ] && return 0
    [ "$estado" = "unhealthy" ] && return 1
    sleep 1
  done
  return 1
}

versao_respondida() {         # a versao que o slot responde em /modelo (perguntando ao proprio slot)
  docker exec "mlops_$1" python -c "import json, urllib.request as u; \
print(json.load(u.urlopen('http://127.0.0.1:8000/modelo', timeout=5))['versao'])" 2>/dev/null || true
}

apontar() {                   # o proxy passa a mandar os pedidos para o slot
  local slot="$1" antes
  antes=$(cat "$_ATIVO" 2>/dev/null || true)
  echo "server $slot:8000;" > "$_ATIVO"
  if [ "$(docker inspect -f '{{.State.Running}}' mlops_proxy 2>/dev/null)" != "true" ]; then
    # a primeira vez: o proxy assume a porta do mlops_servico da etapa 1
    docker rm -f mlops_servico >/dev/null 2>&1 || true
    echo "     (a primeira vez: o proxy assume a porta ${PORTA_SERVICO:-8200} no lugar do mlops_servico)"
    $_DC up -d --no-deps --quiet-pull proxy >/dev/null 2>&1 || true
    for _ in $(seq 1 20); do
      docker exec mlops_proxy curl -fsS http://127.0.0.1/proxy/saude >/dev/null 2>&1 && return 0
      sleep 0.5
    done
    echo "❌ o proxy não subiu: make logs s=proxy" >&2
    return 1
  fi
  if ! docker exec mlops_proxy nginx -t >/dev/null 2>&1; then
    echo "$antes" > "$_ATIVO"
    echo "❌ o nginx recusou a configuração nova: o tráfego não mudou" >&2
    return 1
  fi
  docker exec mlops_proxy nginx -s reload >/dev/null 2>&1 || {
    echo "$antes" > "$_ATIVO"
    echo "❌ o nginx não recarregou: o tráfego não mudou (make logs s=proxy)" >&2
    return 1
  }
}

_estado() {
  local a slot v marca
  a=$(ativo)
  if [ -z "$a" ]; then
    echo "  a produção ainda não está no proxy (a etapa 5 começa com: make deploy)"
    return
  fi
  for slot in azul verde; do
    v=$(versao_do_slot "$slot")
    marca="  "; [ "$slot" = "$a" ] && marca="▶ "
    if ligado "$slot"; then
      echo "  ${marca}${slot}   versão ${v:-?}$([ "$slot" = "$a" ] && echo '   ← recebe os pedidos')"
    else
      echo "  ${marca}${slot}   desligado"
    fi
  done
}

_voltar() {
  local a o
  a=$(ativo); o=$(outro "$a")
  if [ -z "$a" ] || ! ligado "$o"; then
    echo "❌ não há para onde voltar: o slot $o não está ligado" >&2
    return 1
  fi
  if ! esperar_saudavel "$o"; then
    echo "❌ o slot $o não está saudável: o tráfego continua no $a" >&2
    return 1
  fi
  apontar "$o" && echo "✅ tráfego de volta no $o (versão $(versao_do_slot "$o"))"
}

_religar() {
  local a slot parada=""
  a=$(ativo)
  [ -z "$a" ] && { echo "  a produção não está no proxy: nada a religar"; return 0; }
  # só avisa que religou quando o slot ativo ou o proxy estavam parados
  ligado "$a" && [ "$(docker inspect -f '{{.State.Running}}' mlops_proxy 2>/dev/null)" = "true" ] || parada=1
  for slot in azul verde; do
    docker image inspect "jornada_dados_mlops/antifraude:$slot" >/dev/null 2>&1 && \
      $_DC up -d --no-deps "$slot" >/dev/null 2>&1
  done
  esperar_saudavel "$a" || { echo "❌ o slot $a não ficou saudável" >&2; return 1; }
  $_DC up -d --no-deps proxy >/dev/null 2>&1
  [ -z "$parada" ] || echo "✅ produção religada: o proxy manda para o $a (versão $(versao_do_slot "$a"))"
}

if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  case "${1:-estado}" in
    estado)  _estado ;;
    voltar)  _voltar ;;
    religar) _religar ;;
    *) echo "uso: bash scripts/producao.sh [estado|voltar|religar]"; exit 1 ;;
  esac
fi
