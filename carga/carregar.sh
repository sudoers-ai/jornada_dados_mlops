#!/usr/bin/env bash
# ==========================================================================
# Carrega o Data Warehouse e a tabela de treino que voce vai usar.
#
#   bash carga/carregar.sh            carrega (se ainda nao estiver carregado)
#   bash carga/carregar.sh --limpar   apaga TUDO e carrega de novo
#
# Voce nao precisa ler este arquivo: e o mesmo processo das disciplinas
# anteriores (transacional -> ETL -> star schema -> tabela de treino), feito
# de uma vez, sem pausa. Roda dentro do container `jupyter` (o `make
# carregar` cuida disso).
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
V="\033[92m"; C="\033[90m"; F="\033[0m"

export PGHOST="${PGHOST:-postgres}" PGUSER=sudoers PGPASSWORD=password
export PGOPTIONS="--client-min-messages=warning"
OLTP="psql -v ON_ERROR_STOP=1 -q -d liga_sudoers"
DW="psql -v ON_ERROR_STOP=1 -q -d liga_sudoers_dw"

ja=$($DW -tAc "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'ml' AND table_name = 'pedidos'")
if [ "${1:-}" != "--limpar" ] && [ "$ja" != "0" ] \
   && [ "$($DW -tAc 'SELECT count(*) > 0 FROM ml.pedidos')" = "t" ]; then
  echo -e "${V}✅ Os dados já estão carregados.${F} Nada foi alterado."
  echo "   Para apagar tudo e carregar de novo: make carregar args=--limpar"
  exit 0
fi

echo "Carregando o Data Warehouse da Liga Sudoers (leva cerca de 1 minuto)..."
$OLTP -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
$DW   -c "DROP SCHEMA IF EXISTS ml CASCADE; DROP SCHEMA IF EXISTS analytics CASCADE;
          DROP SCHEMA IF EXISTS stg CASCADE; DROP SCHEMA IF EXISTS oltp CASCADE;
          DROP SCHEMA public CASCADE; CREATE SCHEMA public;"

echo -e "  1/5 transacional: modelo e cadastro"
$OLTP -f carga/ddl/01_oltp_schema.sql
$OLTP -f carga/ddl/02_oltp_dados_base.sql > /dev/null
$OLTP -f carga/ddl/03_oltp_evolucao.sql

echo -e "  2/5 transacional: 180 dias de pedidos"
python carga/carregar_historico.py

echo -e "  3/5 dimensional: o star schema"
$DW -f carga/ddl/04_dw_schema.sql
$DW -f carga/ddl/05_dw_evolucao.sql

echo -e "  4/5 ETL: do transacional para o dimensional"
for f in carga/etl/*.sql; do
  echo -e "     ${C}$(basename "$f")${F}"
  $DW -f "$f" > /dev/null
done
$DW -c "DROP SCHEMA IF EXISTS oltp CASCADE;"

echo -e "  5/5 camada analítica: a tabela de treino"
$DW -c "CREATE SCHEMA analytics; CREATE SCHEMA ml;"
for f in carga/analytics/*.sql; do
  echo -e "     ${C}$(basename "$f")${F}"
  $DW -f "$f" > /dev/null
done

echo
$DW -c "SELECT particao, count(*) AS pedidos, sum(is_fraude::int) AS fraudes,
               round(100 * avg(is_fraude::int), 1) AS pct_fraude,
               min(dt_venda)::date AS de, max(dt_venda)::date AS ate
        FROM ml.pedidos GROUP BY 1 ORDER BY min(dt_venda);"
echo -e "${V}✅ Dados carregados.${F}"
