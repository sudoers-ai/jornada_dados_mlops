#!/usr/bin/env bash
# ==========================================================================
# make experimento modo=sombra|canary|nenhum - o desafiante ao lado do campeao.
#
#   sombra   o proxy manda CADA pedido tambem para o desafiante (nginx mirror).
#            O cliente so ve a resposta do campeao; o desafiante anota as notas.
#   canary   p% dos CLIENTES (padrao 10) passam a ser atendidos pelo desafiante.
#            O sorteio e pelo cabecalho X-Cliente: o mesmo cliente cai sempre
#            no mesmo grupo (nginx split_clients).
#   nenhum   desliga o experimento: tudo volta para o campeao.
#
# O desafiante e a versao do @challenger, num terceiro container (mlops_desafiante).
# A configuracao vai para producao/nginx/experimento.*, e o nginx recarrega.
# ==========================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/producao.sh
V="\033[92m"; R="\033[91m"; C="\033[90m"; F="\033[0m"
modo="${1:-}"; p="${2:-10}"
NG=producao/nginx

if [ -z "$(ativo)" ]; then
  echo -e "${R}❌ a produção ainda não está no proxy: faça a etapa 5 (make deploy)${F}"; exit 1
fi

recarregar() {
  if ! docker exec mlops_proxy nginx -t >/dev/null 2>&1; then
    docker exec mlops_proxy nginx -t 2>&1 | tail -3
    rm -f $NG/experimento.*
    docker exec mlops_proxy nginx -s reload >/dev/null 2>&1 || true
    echo -e "${R}❌ o nginx recusou a configuração do experimento: tudo continua no campeão${F}"; exit 1
  fi
  docker exec mlops_proxy nginx -s reload >/dev/null 2>&1
}

case "$modo" in
  sombra|canary)
    case "$p" in ''|*[!0-9]*) echo "p tem que ser um número de 1 a 50"; exit 1;; esac
    [ "$p" -ge 1 ] && [ "$p" -le 50 ] || { echo "p tem que ser um número de 1 a 50"; exit 1; }
    versao=$(docker compose exec -T jupyter python -W ignore -c "
from liga.experimento import preparar, MODELO; preparar()
from mlflow import MlflowClient
print(MlflowClient().get_model_version_by_alias(MODELO, 'challenger').version)" 2>/dev/null) \
      || { echo -e "${R}❌ não há @challenger no registry: make treinar receita=treino/desafiante.yaml${F}"; exit 1; }
    echo -e "${C}o desafiante: versão ${versao} (@challenger)${F}"
    bash scripts/imagem_da_versao.sh challenger
    docker tag "jornada_dados_mlops/antifraude:v${versao}" jornada_dados_mlops/antifraude:desafiante
    docker compose --profile azulverde up -d --no-deps --force-recreate --quiet-pull desafiante >/dev/null 2>&1 || true
    esperar_saudavel desafiante || { echo -e "${R}❌ o mlops_desafiante não ficou saudável: make logs s=desafiante${F}"; exit 1; }
    rm -f $NG/experimento.*
    echo "upstream desafiante { server desafiante:8000; }" > $NG/experimento.http
    if [ "$modo" = "sombra" ]; then
      cat > $NG/experimento.server <<'NGINX'
# a sombra: a copia de cada pedido vai para o desafiante; a resposta dele e descartada
location = /espelho {
    internal;
    proxy_pass http://desafiante$request_uri;
    proxy_set_header X-Sombra 1;
}
NGINX
      echo "mirror /espelho; mirror_request_body on;" > $NG/experimento.location
      echo "sombra ${versao} 100" > $NG/experimento.modo
    else
      cat >> $NG/experimento.http <<NGINX
# o sorteio: ${p}% dos clientes para o desafiante, sempre os mesmos (o hash do X-Cliente)
split_clients "\${http_x_cliente}" \$sorteado {
    ${p}%   desafiante;
    *       antifraude;
}
# pedido sem X-Cliente nao entra no experimento
map \$http_x_cliente \$grupo_ab {
    ""      antifraude;
    default \$sorteado;
}
NGINX
      echo 'set $destino $grupo_ab;' > $NG/experimento.location
      echo "canary ${versao} ${p}" > $NG/experimento.modo
    fi
    recarregar
    if [ "$modo" = "sombra" ]; then
      echo -e "${V}✅ sombra ligada:${F} todo pedido vai também para a versão ${versao}, que responde para ninguém"
    else
      echo -e "${V}✅ canary ligado:${F} ${p}% dos clientes são atendidos pela versão ${versao}"
    fi
    echo "   Próximo passo: make trafego"
    ;;
  nenhum)
    rm -f $NG/experimento.*
    recarregar
    docker compose --profile azulverde rm -sf desafiante >/dev/null 2>&1 || true
    echo -e "${V}✅ experimento desligado:${F} todos os pedidos voltam para o campeão"
    ;;
  *)
    echo "uso: make experimento modo=sombra | modo=canary [p=10] | modo=nenhum"; exit 1 ;;
esac
