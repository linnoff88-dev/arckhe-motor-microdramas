#!/usr/bin/env bash
# Roda uma fase AGENTE do /explicavideo (ficha ou visual) pela sessão, igual ao arckheccbot:
# renderiza o prompt do explicavideos com {{input}} {{ref}} {{pasta}} {{saida}} e chama `claude -p` (assinatura)
# dentro de ~/projetos/explicavideos. As fases de script (avatar, entrega) rodam direto: bot/avatar.sh, bot/entrega.sh.
#   scripts/explicavideo-fase.sh ficha  <pasta> <arquivo-com-o-pedido> "<ref>"
#   scripts/explicavideo-fase.sh visual <pasta> <arquivo-com-o-pedido> "<ref>"
set -euo pipefail
FASE=$1; PASTA=$(realpath "$2"); PEDIDO_ARQ=$3; REF=$4
EV=$HOME/projetos/explicavideos
SAIDA="$PASTA/$FASE.recibo"
python3 - "$EV/prompts/bot-$FASE.md" "$PEDIDO_ARQ" "$REF" "$PASTA" "$SAIDA" > "$PASTA/$FASE.prompt.md" <<'PY'
import sys
t = open(sys.argv[1]).read()
for k, v in (('input', open(sys.argv[2]).read().strip()), ('ref', sys.argv[3]), ('pasta', sys.argv[4]), ('saida', sys.argv[5])):
    t = t.replace('{{' + k + '}}', v)
print(t)
PY
cd "$EV"
claude -p --model opus --permission-mode bypassPermissions < "$PASTA/$FASE.prompt.md" | tee "$PASTA/$FASE.log" | tail -5
