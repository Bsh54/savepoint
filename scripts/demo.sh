#!/usr/bin/env bash
# The demo sequence. Run it after the cluster, the game machine and the proxy are up.
set -euo pipefail

: "${SAVEPOINT_PORT:?set SAVEPOINT_PORT to the public port id}"
: "${SAVEPOINT_FORK:?set SAVEPOINT_FORK to the forked machine id}"
: "${SAVEPOINT_WORKER_A:=worker-0}"
: "${SAVEPOINT_WORKER_B:=worker-1}"

say() { printf "\n=== %s ===\n" "$*"; }

say "1. status"
savepoint status

say "2. move the live server"
savepoint move --worker "$SAVEPOINT_WORKER_B"

say "3. hibernate when empty"
savepoint hibernate

say "4. wake on join"
savepoint wake

say "5. capture the world"
savepoint capture --name before-mod

say "6. fork the world"
savepoint fork --name mod-test --worker "$SAVEPOINT_WORKER_A"

say "7. promote the fork"
savepoint promote --port "$SAVEPOINT_PORT" --machine "$SAVEPOINT_FORK"

say "done"
