#!/usr/bin/env bash
# ==========================================================================
# make deploy v=N - poe a versao N no ar sem derrubar nada (azul/verde).
#
#   1. sobe a versao nova no slot livre, AO LADO da que esta no ar
#   2. espera o slot novo ficar saudavel (o HEALTHCHECK da imagem)
#   3. confere que ele responde a versao certa
#   4. vira o trafego: o proxy passa a mandar os pedidos para o slot novo
#
# O slot antigo continua ligado: e o rollback instantaneo (make rollback).
# Se algo falha nos passos 1 a 3, o trafego nunca saiu do slot antigo.
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/producao.sh          # ativo, outro, subir_slot, esperar_saudavel, versao_respondida, apontar

versao="${1:?uso: make deploy v=N}"
atual=$(ativo)
novo=$(outro "$atual")
echo "no ar: ${atual:-nenhum slot}  →  a versão ${versao} vai para o ${novo}"

echo "1/4 subindo a versão ${versao} no ${novo}"
subir_slot "$novo" "$versao"

echo "2/4 esperando o ${novo} ficar saudável"
if ! esperar_saudavel "$novo"; then
  echo "❌ o ${novo} não ficou saudável: o tráfego continua no ${atual:-mesmo lugar}"
  exit 1
fi

echo "3/4 conferindo a versão que o ${novo} responde"
respondida=$(versao_respondida "$novo")
if [ "$respondida" != "$versao" ]; then
  echo "❌ o ${novo} responde a versão ${respondida:-nenhuma}, e não a ${versao}: o tráfego continua onde estava"
  exit 1
fi

echo "4/4 virando o tráfego para o ${novo}"
apontar "$novo"
echo "✅ versão ${versao} no ar, no ${novo}. ${atual:+O ${atual} continua ligado: make rollback volta para ele na hora.}"
