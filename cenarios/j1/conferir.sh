# j1: o registry nao mudou; a producao responde o @champion; o outro slot continua ligado
precisa_no_ar jupyter
. scripts/producao.sh
camp0=$(cat "$ESTADO/j1.champion"); camp=$(champion); noar=$(no_ar)
if [ "$camp" = "$camp0" ]; then passou "o @champion continua na versão $camp: o registry estava certo"
else falhou "o @champion mudou da versão $camp0 para a ${camp:-nenhuma}: o registry estava certo, quem estava errada era a produção"; fi
if [ "$noar" = "$camp0" ]; then passou "a produção (porta 8200) responde a versão $noar, a do @champion"
else falhou "a produção (porta 8200) responde a versão ${noar:-nenhuma}, e o @champion é a $camp0"; fi
a=$(ativo); o=$(outro "$a")
if ligado "$o"; then passou "o slot $o continua ligado (versão $(versao_do_slot "$o")): o rollback continua instantâneo"
else falhou "o slot $o está desligado: sem ele, o próximo rollback não é instantâneo"; fi
