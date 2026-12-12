#!/usr/bin/env bash
# ==========================================================================
# make varrer - procura id_pessoa de verdade nos logs dos containers da
# producao, nos fatos (.fatos/) e na tabela ml.producao (liga/privacidade.py).
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
rm -rf .varredura && mkdir -p .varredura .fatos
for c in proxy azul verde desafiante; do
  docker logs "mlops_$c" > ".varredura/$c.log" 2>&1 || rm -f ".varredura/$c.log"
done
docker compose exec -T jupyter python -W ignore -m liga.privacidade varrer
codigo=$?
rm -rf .varredura          # a copia dos logs tambem e dado pessoal: nao fica
exit $codigo
