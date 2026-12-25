# Savepoint

**Game servers on virtax that never kick you.**

A Minecraft server you can move to another machine while ten players are online, put to sleep when it is empty, wake on the next join, and fork to test a mod without touching the live world.

Built for the [virtax holiday hackathon](https://virtax.dev/hackathon/), 21 December 2026 to 2 January 2027. Code: https://github.com/Bsh54/savepoint

## What it does

- **Move without a kick.** `vx machine move` live-migrates the running server to another worker. The machine keeps its addresses and open connections, so players stay connected and see a short ping spike, not a disconnect.
- **Sleep when empty, wake on join.** The TCP proxy in front of the server holds a player's connection while the hibernated machine wakes, then pipes the bytes. When the last player leaves, the proxy hibernates the machine after an idle delay.
- **Always in the server list.** While the machine is hibernated, the proxy answers Minecraft server-list pings itself with a "Sleeping. Join to wake." MOTD, so the server never looks offline and a ping never wakes it. A real join wakes the machine and is held until the world is ready.
- **Cut over without a reconnect.** `savepoint cutover` switches the proxy to a fork and runs the Minecraft `/transfer` command on the old server. Clients reconnect to the same public address and land on the fork; the old machine can then hibernate.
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

The proxy speaks just enough of the Minecraft protocol to tell a server-list ping from a login. A status handshake gets a local answer and never wakes the machine. A login or transfer handshake wakes the machine, is forwarded to the backend, and the rest of the stream is piped. The backend connection retries until the game port is open.

```mermaid
flowchart LR
    Player[Player] -->|TCP| Boxd[boxd public port]
    Boxd --> Proxy[Savepoint proxy<br/>virtax machine]
    Proxy -->|status: local MOTD| Player
    Proxy -->|login: hold, wake| Game[Minecraft machine<br/>virtax, worker-0/1]
    Proxy -->|/api/target, /api/status| Dash[Dashboard]
    Proxy -->|SDK| API[virtax control API]
    API --> Game
    Game -->|move, hibernate, wake| API
    Fork[Fork<br/>virtax machine] -.->|cutover target| Proxy
    API --> Fork
```

## Repository layout

```
savepoint/            Python package: config, backend, proxy, minecraft protocol, controller, dashboard, CLI
tests/                Unit tests: proxy, Minecraft handshake/status, controller, fork, cutover
docs/                 Research dossier, architecture, demo script, 8-day plan, risks, checklist
infra/                cluster.toml for two workers, boxd credits email, setup steps
game/                 Minecraft server image files and the save script
bots/                 mineflayer bots that play during the demo
scripts/              bootstrap, demo, record helpers and e2e_move.sh
Dockerfile            proxy and dashboard image
.github/workflows/    CI: pytest on every push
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
savepoint cutover --fork mch_... --public-host mc.shadrakbessanh.me --public-port 25565 --dashboard http://127.0.0.1:8080
savepoint hibernate
savepoint wake
```

## The demo

1. A real Minecraft Java 1.21.8 client joins `mc.shadrakbessanh.me:25565`. The server list says "Savepoint - Sleeping. Join to wake." The join wakes the machine in about 4 s; the client lands in the world.
2. More official clients and bots join. The dashboard shows the machine phase, the worker, connected players, wakes, traffic, the last move and the proxy events.
3. `savepoint move --worker worker-0` (or the dashboard Move button). The machine moves to the other worker while the players stay connected. Measured: 16.5 s with 3 official clients, 20.1 s with 20 players, zero disconnects.
4. The players leave. After 20 s idle the proxy hibernates the machine. The status ping still answers "Sleeping. Join to wake." and does not wake the machine.
5. `savepoint capture` then `savepoint fork`: a copy of the world appears on the other worker in about 12 to 26 s. The live world is untouched.
6. `savepoint cutover` switches the proxy to the fork and runs `/transfer @a` on the old server. The clients reconnect to the same address and land on the new world; the old machine hibernates.

## Status

- Proxy: implemented and tested (wake coalescing, idle hibernate, target switch, start a stopped machine, Minecraft status responder, login handshake forwarding).
- Controller: implemented against the virtax Python SDK 0.1.20 (`move`, `hibernate`, `wake`, `resume`, `capture`, `fork`, `promote`, `cutover`), with `Arrived`, `CalledOff` and `Overtaken` handled, transitions waited out, and `exec` through the SDK.
- Dashboard: implemented (FastAPI plus a single HTML page), live at https://play.shadrakbessanh.me/.
- Public server: `mc.shadrakbessanh.me:25565`, Minecraft Java 1.21.8. The VPS forwards TCP 25565 to the boxd port in front of the proxy machine; nginx serves the dashboard over HTTPS.
- Verified with the official Minecraft Java 1.21.8 client (offline mode, Xvfb and llvmpipe): 3 official clients at once, RCON 3 players, move 16.5 s, zero disconnects.
- Verified with 20 players (3 official clients and 17 mineflayer bots): RCON 20 players, move 20.1 s, zero disconnects. With the cap at 20, the 21st player was kicked with `multiplayer.disconnect.server_full`; the cap is now 50.
- Verified fork with 20 players: 12.3 s; earlier fork runs 21.5 s and 26.5 s. Single-node fork 2.4 s.
- Verified wake through the proxy: 3.9 to 5.2 s; a status ping while hibernated does not wake the machine; hibernate after 20 s idle.
- Load at 20 players: game machine load 0.41 on 2 CPUs, 496 MiB available of 2 GiB; proxy load 0.00, 385 MiB available of 471 MiB.
- Load at 50 bots: game machine load 0.33 on 2 CPUs, 452 MiB available of 2 GiB; the VPS bot host (4 CPUs) was saturated and some bots hit keepalive timeouts.
- 35 unit tests pass, CI runs them on every push.
- The public entry is the boxd proxy on the worker host in front of the proxy machine. The virtax ingress port `prt_da8af185719f47e4fc58` (10.49.6.73:32076) is allocated, but the ingress TCP listener did not open in the two-worker layout.
- The single-node test, with a local file pool, woke in 549 ms and forked in 2.4 s. The two-worker cluster uses an R2 bucket pool, which is slower.

## Limits

- The server's `max-players` is 50. 50 bots spawned and the server accepted 50; the VPS running the bots (4 CPUs) saturated and some bots hit keepalive timeouts. The game machine stayed at load 0.33 on 2 CPUs with 452 MiB free of 2 GiB, so the server had headroom; the bot host was the bottleneck.
- Move time grows with the number of players: 9.4 s with 1 bot, 16.5 s with 3 official clients, 20.1 s with 20 players.
- The game machine has headroom at 20 players (load 0.41 on 2 CPUs, 496 MiB free of 2 GiB) and at 50 bots (load 0.33, 452 MiB free); the proxy is not the bottleneck.
- A move that virtax calls off (the machine is writing too fast) is reported as `called-off` with the reason; retry once the world settles.

## Under the hood

- **The proxy peeks at the first frame.** It reads the Minecraft handshake. Next state 1 is a server-list ping: the proxy answers with a status JSON and a ping echo, and never wakes the machine. Next state 2 or 3 is a login or transfer: the proxy wakes the machine, opens the backend connection with retries, forwards the handshake and pipes the rest. A non-Minecraft client falls back to raw TCP.
- **The move reads the progress stream.** `savepoint move` calls `client.machine.move(..., wait=True)` and reads `client.machine.moving()` in parallel to capture `held_still`. `Arrived`, `CalledOff` and `Overtaken` are reported as they come. A called-off move leaves the machine where it was.
- **The move waits out transitions.** Before moving, the controller waits for a stable phase, wakes a hibernated machine, resumes a paused one, or starts a stopped one. Hibernate and wake are idempotent, so a second click on the dashboard does not fail.
- **The fork is transactional.** It captures a point (retrying a conflict), copies every disk of the point, recreates the network devices, creates the machine on the chosen worker, regenerates the machine ID, and rolls back the copies, the point and the machine on failure. If the create outcome is unknown, it finds the machine by label.
- **The cutover is a target switch plus `/transfer`.** The proxy target moves to the fork's private address, then the old server runs `transfer <public-host> <public-port> @a`. Clients reconnect to the same public address, hit the proxy, and land on the fork. The target fork needs `accepts-transfers=true` in `server.properties`.
- **The API from a guest.** A guest cannot reach the control API on its private address: its egress NAT only reaches the internet. The proxy uses a public DNS name that points at the VPS, where `socat` forwards to the SSH tunnel to the control. The ingress TCP listener quirk is documented in `docs/13-boxd-test.md`.

## What is new

Savepoint was written during the virtax holiday hackathon, 21 December 2026 to 2 January 2027. The proxy, Minecraft protocol layer, controller, dashboard, CLI, tests, game image, bots, CI and docs are new work from that period. It adapts patterns from other virtax hackathon entries, credited in `NOTICE` and `docs/12-reuse.md`; the code is ours.

## Related work

The idea of a Minecraft server that sleeps, wakes on join and forks from a memory snapshot exists off virtax. Savepoint takes the same idea onto virtax's primitives and adds the live move between workers.

- **Propel** (`propelmc/engine`): a snapshot-native Minecraft runtime on Firecracker. Restores in 60 to 90 ms, hibernates to 0 MB of RAM, and does zero-kick rollbacks with `minecraft:transfer`. Savepoint borrows the transfer-based cutover idea; virtax provides the live move, the shared pool and the fork.
- **Freestyle Minecraft** (`JacobZwang/freestyle-minecraft`): a Velocity plugin that forks a running Minecraft server on the Freestyle VM API, pauses it when idle and wakes it on join. Same idea on another microVM platform.
- **Cubepals** (`v0id-user/cubepals`): an open-source Minecraft hosting platform with sleep-when-empty, wake-on-join and edge routing.
- **MCServerNap** (`marshmallowsunshinekitten1234/MCServerNap`): a Rust proxy that keeps the public port online, answers server-list pings while the server sleeps, and starts the backend on login. Savepoint's status responder follows the same pattern, but holds the login connection instead of asking the player to reconnect.
- **minecraft-ondemand** (`doctorray117/minecraft-ondemand`) and **MineCloud** (`VeriorPies/MineCloud`): the classic AWS on-demand Minecraft servers, started by a DNS query or a Discord command and stopped when idle.
- **Minecraft Server on Orange Cloud** (`sshkeda/minecraft-server-on-orange-cloud`): Paper on Cloudflare with Spectrum, a Worker and a Durable Object that wakes a container, with the world saved to R2.
- **Gameplane** (`GameplanePanel/Gameplane`), **Shulker** (`jeremylvln/Shulker`), **thanos** (`Pyrallux/thanos`) and **mc-sleeper** (`JasonJarvan/mc-sleeper`): game-server control panels, Kubernetes operators and scale-to-zero proxies.

## Built on the shoulders of

Savepoint adapts patterns proven by other virtax hackathon entries: forkyard (fork retry, rollback, outcome-unknown lookup), branchbox (fork, rollback, TTL reaper), vxpg (wake-on-connect proxy, guest hooks), holdfast (TCP connections that survive hibernation), understudy (the 64-layer merge patch), tally (idle detection, metrics), warmfork (warm templates) and multiverse (TCP-preserving fork). See `NOTICE` and `docs/12-reuse.md`.

## License

MIT.
