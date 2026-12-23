#!/usr/bin/env bash
# ==========================================================================
# Os chamados do dia a dia: um problema de verdade, criado no seu ambiente.
#
#   make cenario c=j1     abre o chamado j1 (cria o problema e mostra o pedido)
#   make dica c=j1        a proxima dica (sao 3: onde olhar, o que esta errado,
#                         como resolver)
#   make conferir c=j1    resolveu? sem estragar o resto?
#   make cenarios         os chamados: abertos, resolvidos e as dicas vistas
#   make cenario c=0      desfaz os chamados abertos (os seus arquivos ficam)
#
# Cada chamado e uma pasta em cenarios/<c>/ (veja cenarios/README.md). O
# estado fica em .cenarios/, fora do git. O repositorio nao sabe de moedas:
# o relogio e as moedas sao da Jornada.
# ==========================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
V="\033[92m"; A="\033[93m"; R="\033[91m"; C="\033[90m"; N="\033[1m"; F="\033[0m"

ESTADO=.cenarios
ORDEM="j1 j2 j3 p1 p2 p3 s1 s2 s3"
mkdir -p "$ESTADO"

# negrito de verdade (bytes), para o sed do md(); \140 e a crase
NB=$(printf '\033[1m'); NF=$(printf '\033[0m'); CRASE=$(printf '\140')

existentes() { local c; for c in $ORDEM; do [ -f "cenarios/$c/chamado.md" ] && echo "$c"; done; return 0; }
existe()     { [ -n "$1" ] && [ -f "cenarios/$1/chamado.md" ]; }
titulo()     { sed -n 's/^# //p' "cenarios/$1/chamado.md" | head -1; }
agora()      { date +%Y-%m-%dT%H:%M:%S; }
md() {   # markdown simples, legivel no terminal
  sed -E -e '/^[[:space:]]*<!--.*-->[[:space:]]*$/d' -e "s/^#+ (.*)/${NB}\1${NF}/" -e "s/\*\*([^*]+)\*\*/${NB}\1${NF}/g" \
         -e 's/^>/│/' -e 's/^/  /' "$1" | tr -d "$CRASE"
}
desconhecido() {
  echo -e "${R}❌ Chamado desconhecido: ${1:-(vazio)}.${F} Os que existem: $(existentes | tr '\n' ' ')"
  exit 1
}

# ---- o que os scripts de cada chamado (abrir.sh, desfazer.sh, conferir.sh) usam
FALHAS=""
passou() { echo -e "  ${V}✅${F} $*"; }
falhou() { echo -e "  ${R}❌${F} $*"; [ -n "$FALHAS" ] || FALHAS="$*"; }
recusa() { echo; echo -e "${R}❌ $*${F}"; exit 1; }          # falta um pre-requisito
saude() { docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "mlops_$1" 2>/dev/null; }
precisa_no_ar() {   # servicos do docker-compose.yml: postgres, mlflow, jupyter...
  local s fora=""
  for s in "$@"; do [ "$(saude "$s")" = healthy ] || fora="$fora $s"; done
  [ -z "$fora" ] || recusa "Fora do ar:$fora. Rode: make subir   (e veja: make status)"
}
precisa_producao() {   # a producao azul/verde da etapa 5, atras do proxy
  . scripts/producao.sh
  [ -n "$(ativo)" ] || recusa "Este chamado é da produção azul/verde: faça antes a etapa 5 (make deploy). 🧭 Travou? Não há gabarito para baixar: os tokens de conhecimento vêm do que você mesmo resolve. Leia o «Se deu errado» da etapa, rode \`make conferir e=5\` para ver o que falta e peça ajuda na Recepção da Liga (o grupo em que você entra pelo link que o Cogno te envia no privado ao entrar na Liga): cole essa saída e marque o Oráculo. Os colegas ajudam, e o Cogno responde com uma dica enigmática, nunca com a resposta pronta."
  [ "$(docker inspect -f '{{.State.Running}}' mlops_proxy 2>/dev/null)" = true ] \
    || recusa "O proxy da produção está desligado. Rode: make producao"
}
# Python no container do Jupyter (o mesmo dos notebooks), na raiz do repositorio
py() { docker compose exec -T jupyter python -W ignore "$@"; }
py_linhas() {   # roda um script Python dos chamados: "+ texto" passou, "- texto" falhou, "! texto" recusa
  local saida cod linha
  saida=$(py "$@" 2>&1); cod=$?
  while IFS= read -r linha; do
    linha=${linha%$'\r'}
    case "$linha" in
      "+ "*) passou "${linha:2}" ;;
      "- "*) falhou "${linha:2}" ;;
      "! "*) recusa "${linha:2}" ;;
      "") ;;
      *) echo -e "     ${C}${linha}${F}" ;;
    esac
  done <<< "$saida"
  if [ "$cod" -ne 0 ] && [ -z "$FALHAS" ]; then falhou "o script $1 deu erro: $(echo "$saida" | tail -1)"; fi
}
champion() {   # a versao do @champion no registry
  py -c "from mlflow import MlflowClient; from liga.experimento import MODELO; print(MlflowClient().get_model_version_by_alias(MODELO, 'champion').version)" 2>/dev/null | tr -d '\r' | tail -1
}
no_ar() {      # a versao que a producao responde, pelo proxy (a porta 8200 da sua maquina)
  py -c "import requests; print(requests.get('http://proxy:80/modelo', timeout=10).json()['versao'])" 2>/dev/null | tr -d '\r' | tail -1
}
entregar() {   # entregar <origem> <destino>: copia; se o aluno tinha outra versao, ela fica guardada
  local antes
  mkdir -p "$(dirname "$2")"
  if [ -f "$2" ] && ! cmp -s "$1" "$2"; then
    case "${2##*/}" in *.*) antes="${2%.*}.anterior.${2##*.}" ;; *) antes="$2.anterior" ;; esac
    cp "$2" "$antes"
    echo -e "  ${C}A versão que você tinha de $2 ficou em $antes${F}"
  fi
  cp "$1" "$2"
}

# -------------------------------------------------------------- comandos
abrir() {
  local c="$1" x feitos=""
  if [ "$c" = 0 ]; then
    for x in $(existentes); do
      [ -f "$ESTADO/$x.aberto" ] || continue
      ( CHAMADO=$x; . "cenarios/$x/desfazer.sh" )
      rm -f "$ESTADO/$x.aberto"; feitos="$feitos $x"
    done
    if [ -z "$feitos" ]; then echo "  Nenhum chamado aberto. Para ver todos: make cenarios"; return 0; fi
    echo -e "${V}✅ Desfeito(s):$feitos.${F} Os seus arquivos em chamados/ continuam lá."
    return 0
  fi
  existe "$c" || desconhecido "$c"
  ( CHAMADO=$c; . "cenarios/$c/abrir.sh" ) || exit 1
  agora > "$ESTADO/$c.aberto"
  rm -f "$ESTADO/$c.resolvido"
  echo
  md "cenarios/$c/chamado.md"
  echo
  pastas=$(ls -d chamados/"$c" chamados/"$c"_* chamados/"$c".* 2>/dev/null | grep -v '\.anterior' || true)
  if [ -n "$pastas" ]; then
    echo -e "  ${N}📂 Onde fica:${F} ${C}(os caminhos do chamado são a partir de $(pwd))${F}"
    for x in $pastas; do echo "     $(pwd)/$x"; done
    echo
  fi
  echo -e "  ${N}✅ Conferir:${F} make conferir c=$c      ${N}💡 Travou?${F} make dica c=$c"
  echo
  echo -e "${V}✅ Chamado $c aberto.${F}"
}

dica() {
  local c="$1" n i
  existe "$c" || desconhecido "$c"
  if [ ! -f "$ESTADO/$c.aberto" ] && [ ! -f "$ESTADO/$c.resolvido" ]; then
    echo -e "${R}❌ Abra o chamado primeiro:${F} make cenario c=$c"; exit 1
  fi
  n=$(cat "$ESTADO/$c.dicas" 2>/dev/null || echo 0)
  if [ "$n" -ge 3 ]; then
    echo "  Você já viu as 3 dicas. Aqui estão de novo:"; echo
    for i in 1 2 3; do md "cenarios/$c/dica$i.md"; echo; done
    return 0
  fi
  n=$((n + 1))
  echo; md "cenarios/$c/dica$n.md"; echo
  echo "$n" > "$ESTADO/$c.dicas"
  if [ "$n" -lt 3 ]; then echo -e "  ${C}(dica $n de 3; a próxima: make dica c=$c)${F}"; else echo -e "  ${C}(dica 3 de 3)${F}"; fi
}

listar() {
  local nivel l nome deste c s d
  echo; echo -e "  ${N}Chamados do dia a dia${F}  ${C}(abra um com: make cenario c=j1)${F}"
  for nivel in "j:🟢 Júnior" "p:🟡 Pleno" "s:🔴 Sênior"; do
    l=${nivel%%:*}; nome=${nivel#*:}; echo
    deste=$(existentes | grep "^$l" || true)
    if [ -z "$deste" ]; then echo -e "  $nome  ${C}(ainda não chegaram)${F}"; continue; fi
    echo "  $nome"
    for c in $deste; do
      if [ -f "$ESTADO/$c.resolvido" ]; then s="${V}✅ resolvido${F}"
      elif [ -f "$ESTADO/$c.aberto" ]; then s="${A}⏳ aberto${F}"
      else s="${C}—${F}"; fi
      d=$(cat "$ESTADO/$c.dicas" 2>/dev/null || echo 0)
      [ "$d" -gt 0 ] && s="$s ${C}· $d dica(s)${F}"
      echo -e "    $c  $(titulo "$c")  $s"
    done
  done
  echo
}

conferir() {
  local c="$1"
  existe "$c" || desconhecido "$c"
  if [ ! -f "$ESTADO/$c.aberto" ]; then
    echo -e "${R}❌ O chamado $c não está aberto. Abra com: make cenario c=$c${F}"; exit 1
  fi
  echo; echo -e "  ${N}$c${F} — $(titulo "$c")"
  CHAMADO=$c
  . "cenarios/$c/conferir.sh"
  echo
  if [ -n "$FALHAS" ]; then echo -e "${R}❌ Ainda não: $FALHAS${F}"; exit 1; fi
  agora > "$ESTADO/$c.resolvido"
  echo -e "${V}✅ Chamado $c resolvido.${F}"
}

case "${1:-}" in
  abrir|conferir)
    docker info >/dev/null 2>&1 || { echo -e "${R}❌ O Docker não está respondendo. Ele está aberto? (make verificar)${F}"; exit 1; }
    "$1" "$(echo "${2:-}" | tr 'A-Z' 'a-z')" ;;
  dica)   dica "$(echo "${2:-}" | tr 'A-Z' 'a-z')" ;;
  listar) listar ;;
  *) echo "uso: bash scripts/cenario.sh abrir|dica|conferir <c>   |   bash scripts/cenario.sh listar"; exit 2 ;;
esac
