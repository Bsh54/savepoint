# Savepoint

**Game servers on virtax that never kick you.**

A Minecraft server you can move to another machine while ten players are online, put to sleep when it is empty, wake on the next join, and fork to test a mod without touching the live world.

Built for the [virtax holiday hackathon](https://virtax.dev/hackathon/), 21 December 2026 to 2 January 2027. Code: https://github.com/Bsh54/savepoint

## What it does

- **Move without a kick.** `vx machine move` live-migrates the running server to another worker. The machine keeps its addresses and open connections, so players stay connected and see a short ping spike, not a disconnect.
- **Sleep when empty, wake on join.** The TCP proxy in front of the server holds a player's connection while the hibernated machine wakes, then pipes the bytes. When the last player leaves, the proxy hibernates the machine after an idle delay.
- **Fork the world.** Capture a point of the running server, start a copy on another worker, test a mod or a risky command on the copy. If it breaks, the live world never saw it. If it works, promote the copy by pointing the public port at it.
- **Measure it.** The dashboard shows the machine phase, worker, connected players, wakes, hibernations and traffic. The demo records the numbers: fork time, wake time, move hold time, disconnects.

## How it uses virtax

| Virtax primitive | What Savepoint does with it |
| --- | --- |
| Machine | The Minecraft server runs in an OCI machine. |
| Point | A capture of the running server: world, players, chunks, all in memory. |
| Disk | The point's disks are copied to start a fork. |
| Network | The server and its forks live on a private network. |
| Port | A public TCP port points at the proxy, and `vx port route` promotes a fork. |
| Move | `vx machine move` moves the live server between workers. |
| Hibernate / wake | `vx machine hibernate` and `vx machine wake` put the server to sleep and bring it back on any worker. |

The wake-on-connection exists in virtax today for HTTP hosts (`vx host create --wakes`). A public TCP port has no such flag, so Savepoint adds the missing piece: a small asyncio TCP proxy that holds the player's connection while the machine wakes.

## Repository layout

```
savepoint/            Python package: config, backend, proxy, controller, dashboard, CLI
tests/                Unit tests for the proxy (wake, coalescing, idle hibernate, target switch)
docs/                 Research dossier, architecture, demo script, 8-day plan, risks, checklist
infra/                cluster.toml for two workers, boxd credits email, setup steps
game/                 Minecraft server image files and the save script
bots/                 mineflayer bots that play during the demo
scripts/              bootstrap, demo and record helpers
```

## Quick start

```sh
uv venv .venv
. .venv/bin/activate
uv pip install -e ".[dev]"
pytest -q
```

Copy `.env.example` to `.env` and fill in the cluster API, the key and the machine id. Then:

```sh
savepoint status        # show the game machine
savepoint proxy         # run the TCP hold-and-wake proxy
savepoint dashboard     # run the proxy and the dashboard together
savepoint move --worker worker-1
savepoint capture --name before-mod
savepoint fork --name mod-test --worker worker-0
savepoint promote --port prt_... --machine mch_...
savepoint hibernate
savepoint wake
```

## The demo

1. Ten bots join a Minecraft server. The dashboard shows 20 TPS, worker-1.
2. `savepoint move --worker worker-2`. The ping graph shows a spike of about 145 ms. No bot disconnects.
3. The bots leave. The proxy hibernates the server. RAM is freed.
4. A bot joins. The proxy, a small virtax machine, holds its connection, wakes the machine on worker-2, and the bot is in the world.
5. Capture a point, fork a copy on worker-1, install a mod on the copy, crash it. The live world is untouched.
6. Fork again, the mod passes, promote the copy. The bots reconnect to the new world.

## Status

- Proxy: implemented and tested (wake coalescing, idle hibernate, target switch, start a stopped machine).
- Controller: implemented against the virtax Python SDK 0.1.20 (`move`, `hibernate`, `wake`, `capture`, `fork`, `promote`), with `Arrived`, `CalledOff` and `Overtaken` handled and `exec` through the SDK.
- Dashboard: implemented (FastAPI plus a single HTML page).
- Verified on a two-worker cluster: Minecraft 1.21.8 in a virtax machine, live move with five bots connected (21.5 s, 145 ms held still, zero disconnects, ping 23 to 29 ms), called-off move handled, target switch to the fork, fork on the other worker (26.5 s), wake through the proxy (2.9 to 4.6 s), hibernate after idle. 18 unit tests pass.
- The proxy and dashboard run in a virtax machine (1 CPU, 512 MiB, image `ghcr.io/bsh54/savepoint-proxy:latest`) on the same private network as the game machine. With the proxy in a virtax machine, five bots through it and a move from worker-1 to worker-0: 9.3 s, 101 ms held still, zero disconnects, ping 24 to 53 ms.
- The public entry is the boxd proxy on the worker host in front of the proxy machine. The virtax ingress port `prt_da8af185719f47e4fc58` (10.49.6.73:32076) is allocated, but the ingress TCP listener did not open in the two-worker layout.
- The single-node test, with a local file pool, woke in 549 ms and forked in 2.4 s. The two-worker cluster uses an R2 bucket pool, which is slower.

## What is new

Savepoint was written during the virtax holiday hackathon, 21 December 2026 to 2 January 2027. The proxy, controller, dashboard, CLI, tests, game image, bots and docs are new work from that period. It adapts patterns from other virtax hackathon entries, credited in `NOTICE` and `docs/12-reuse.md`; the code is ours.

## Built on the shoulders of

Savepoint adapts patterns proven by other virtax hackathon entries: forkyard (fork retry, rollback, outcome-unknown lookup), branchbox (fork, rollback, TTL reaper), vxpg (wake-on-connect proxy, guest hooks), holdfast (TCP connections that survive hibernation), understudy (the 64-layer merge patch), tally (idle detection, metrics), warmfork (warm templates) and multiverse (TCP-preserving fork). See `NOTICE` and `docs/12-reuse.md`.

## License

MIT.
