# s1: registry e producao de volta; a trilha explica e conta; o deploy recusa o que a trilha nao sustenta
precisa_no_ar postgres mlflow jupyter
. scripts/producao.sh
[ -f "$ESTADO/s1.env" ] || recusa "O chamado s1 perdeu o estado: desfaça e abra de novo (make cenario c=0 e make cenario c=s1)"
. "$ESTADO/s1.env"
py_linhas cenarios/s1/verificar.py
a=$(ativo); o=$(outro "$a"); noar=$(no_ar)
if [ "$noar" = "$CAMP" ]; then passou "a produção (porta 8200) responde a versão $noar, a de antes da troca"
else falhou "a produção (porta 8200) responde a versão ${noar:-nenhuma}, e a de antes da troca é a $CAMP"; fi
vo=$(versao_do_slot "$o")
if [ -z "$vo" ]; then falhou "o slot $o (o do rollback) está desligado: sem ele, o próximo rollback não é instantâneo"
elif [ "$vo" = "$X" ]; then falhou "o slot $o (o do rollback) ainda roda a versão $X: o próximo make rollback a põe de volta no ar"
else passou "o slot $o (o do rollback) roda a versão $vo"; fi
if [ -n "$FALHAS" ]; then echo -e "  ${C}(o teste do seu deploy.sh fica para quando o resto passar)${F}"; return 0; fi
[ -f producao/deploy.sh ] || { falhou "falta o producao/deploy.sh"; return 0; }

# ---- o deploy: repete a troca por fora (e a versao de fora com o registry em dia); depois, um deploy de verdade
fotografia() { echo "$(ativo) $(docker inspect -f '{{.Id}}' mlops_azul 2>/dev/null) $(docker inspect -f '{{.Id}}' mlops_verde 2>/dev/null)"; }
alias_champion() { py -c "from mlflow import MlflowClient; from liga.experimento import MODELO, preparar; preparar(); MlflowClient().set_registered_model_alias(MODELO, 'champion', '$1')" >/dev/null; }
devolver() {   # a producao volta a ser a de antes do teste: os slots recriados e o trafego
  local s v
  for s in azul verde; do
    v=$([ "$s" = "$a" ] && echo "$CAMP" || echo "$vo")
    [ "$(versao_do_slot "$s")" = "$v" ] || { subir_slot "$s" "$v" >/dev/null && esperar_saudavel "$s"; }
  done
  [ "$(ativo)" = "$a" ] || apontar "$a" >/dev/null
}
tentar() {     # tentar <versao>: roda o deploy.sh do aluno; devolve o codigo
  echo -e "  ${C}bash producao/deploy.sh $1${F}"
  # num terminal, o timeout poe o deploy em segundo plano: se ele (ou o docker compose exec) ler o teclado, o terminal o para
  # (o Mac nao tem o comando timeout: la, roda sem limite)
  local limite=""; command -v timeout >/dev/null && limite="timeout --foreground 300"
  $limite bash producao/deploy.sh "$1" > "$ESTADO/s1.deploy" 2>&1 < /dev/null
}
antes=$(fotografia)
tentar "$X"; cod=$?
if [ $cod -ne 0 ] && [ "$(fotografia)" = "$antes" ]; then
  passou "o seu deploy recusa a versão $X com o registry em dia: ela não é o @champion nem o @anterior (e nada mudou na produção)"
else
  if [ $cod -eq 0 ]; then falhou "com o registry em dia, o seu deploy pôs no ar a versão $X, que a trilha não sustenta"
  else falhou "com o registry em dia, o seu deploy recusou tarde: o slot livre já foi recriado com a versão $X, e o próximo rollback a põe no ar"; fi
  devolver; return 0
fi
alias_champion "$X"
tentar "$X"; cod=$?
alias_champion "$CAMP"
if [ $cod -ne 0 ] && [ "$(fotografia)" = "$antes" ]; then
  passou "a troca por fora de novo (o @champion apontado para a $X no MLflow, sem a trilha): o seu deploy recusa"
else
  if [ $cod -eq 0 ]; then falhou "a troca por fora de novo (o @champion apontado para a $X no MLflow, sem a trilha): o seu deploy a pôs no ar"
  else falhou "a troca por fora de novo (o @champion apontado para a $X no MLflow, sem a trilha): o seu deploy recusou tarde: o slot livre já foi recriado com a versão $X, e o próximo rollback a põe no ar"; fi
  devolver; return 0
fi
ant=$(py -c "from mlflow import MlflowClient; from liga.experimento import MODELO, preparar; preparar(); print(MlflowClient().get_model_version_by_alias(MODELO, 'anterior').version)" 2>/dev/null | tr -d '\r' | tail -1)
tentar "$ant"; cod=$?
if [ $cod -eq 0 ] && [ "$(versao_do_slot "$(ativo)")" = "$ant" ]; then
  bash scripts/producao.sh voltar >/dev/null 2>&1
  passou "o seu deploy põe no ar o que a trilha sustenta: o @anterior (versão $ant) subiu no slot livre, e o tráfego voltou para o @champion"
else
  falhou "o seu deploy recusou o @anterior (versão $ant), que a trilha sustenta: o make ensaio e o rollback dependem dele ($(tail -1 "$ESTADO/s1.deploy" | cut -c1-120))"
  devolver
fi
