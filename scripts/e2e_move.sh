#!/usr/bin/env bash
set -euo pipefail

# Move the game machine while bots play through the proxy, then check that no
# bot lost its connection.
#
#   MC_HOST=savepoint-shadrak-02.boxd.sh MC_PORT=51879 \
#   VIRTAX_API=127.0.0.1 VIRTAX_API_KEY=... \
#   SAVEPOINT_MACHINE=mch_... ./scripts/e2e_move.sh worker-0

WORKER="${1:-worker-0}"
BOTS="${BOT_COUNT:-5}"
BOT_SECONDS="${BOT_SECONDS:-45}"
WAIT_SECONDS="${WAIT_SECONDS:-12}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$(mktemp)"
trap 'rm -f "$OUT"' EXIT

(
  cd "$ROOT/bots"
  MC_HOST="${MC_HOST:?set MC_HOST}" MC_PORT="${MC_PORT:?set MC_PORT}" \
    BOT_COUNT="$BOTS" BOT_SECONDS="$BOT_SECONDS" node move_test.js >"$OUT" 2>&1
) &
BOT_PID=$!

sleep "$WAIT_SECONDS"
(
  cd "$ROOT"
  .venv/bin/savepoint move --worker "$WORKER"
)

wait "$BOT_PID"
cat "$OUT"
grep -q "socketClosed=0" "$OUT"
echo "PASS: no bot disconnected during the move"
