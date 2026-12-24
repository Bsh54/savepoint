# Ce qu'on a vérifié dans le code et la doc

Relevé le 24 décembre 2026 sur le dépôt github.com/boxd-sh/virtax (clone de 46 Mo, 2904 fichiers, Rust) et la doc docs.virtax.dev.

**Le move garde les connexions**

- `worker/bin/src/peers.rs` : requête `Carry`, « The connections of a machine moving here, carried with nothing pointed ». Fonctions `connections_to_wire` et `connections_of`.
- `installer/cluster.example.toml` : `left_behind = 3600`, les flux sortants d'une machine déplacée restent relayés par l'ancien worker pendant une heure.
- Doc `build/move` : « it keeps its addresses and open connections ».
- CLI : `vx machine move <machine> --to <worker> --held-still-at-most 50ms --wait`.
- SDK Python : `client.machine.move(machine, to=..., held_still_at_most=timedelta(...), wait=True)`.

**Le réveil à la connexion existe pour les hosts, pas pour les ports**

- `ingress/bin/src/proxy/wake.rs` : l'ingress tient les connexions pendant le réveil. Test `connections_are_held_while_the_machine_wakes_and_carried_on_once_it_runs`.
- `cli/src/names.rs` : `--wakes` sur `vx host create`.
- `control/api/proto/virtax/control/port.proto` : pas de champ `wakes`.
- Donc pour un port TCP de jeu, le proxy de Savepoint est justifié.

**Hibernate et wake**

- CLI : `vx machine hibernate --wait`, `vx machine wake --wait`.
- SDK Python : `client.machine.hibernate(machine, wait=True)`, `client.machine.wake(machine, wait=True)`.
- Doc : « it carries on where it left off, on whichever worker placement picks ».

**Capture, fork, promote**

- `vx machine capture <machine> --name ...`, `vx point wait`.
- SDK Python : `client.machine.capture(machine, name=..., wait=True)`.
- Fork : `client.disk.copy(boot.disk)`, `client.image.point(point, disk=copie)`, `client.machine.create(start, devices=..., on=worker, wait=True)`.
- Promote : `client.port.point(port, to=virtax.Target(machine=..., net="eth0", port=25565))`.
- Ports : TCP et UDP (`cluster/proto/virtax/cluster/ingress.proto`).

**Les hooks invités**

- `before-capture`, `after-start-from-point`, `after-wake` dans `worker/bin/src/services/guest.rs` et `cluster::Hook`.
- Utile pour lancer `save-all flush` avant un capture.

**Le plafond de 64 couches**

- `worker/bin/src/work.rs` : `MOST_LAYERS = 64`, `mergeable()` avec `own_points_hold = under.len() < MOST_LAYERS / 2`.
- C'est le correctif de l'issue #1935 (la 63e capture qui échouait). Présent dans main, et dans la 0.1.20 publiée le 24 décembre.

**Le pool partagé**

- Un pool fichier (`file` + `size`) est réservé à un cluster d'un seul worker. `virtax-install` refuse un pool fichier avec deux workers.
- Pour deux workers : pool bucket S3 (`store = "s3"`, endpoint, bucket, prefix, region, size) ou pool NVMe-oF (`nguid` sur une cible NVMe/TCP).
- Le bucket est plus lent : 2,7 ms au premier octet en S3 Express One Zone, 22,9 ms en bucket général.

**Le SDK Python**

- `pip install virtax`, version 0.1.20, Python 3.10 et plus, Apache-2.0.
- `virtax.Client` (sync) et `virtax.AsyncClient` (async).
- `client.machine`, `client.point`, `client.disk`, `client.port`, `client.host`, `client.network`, `client.inside`, `client.services`, `client.secret`.
- `AsyncClient.aclose()` pour fermer.

**Les variables d'environnement**

- `VIRTAX_API`, `VIRTAX_API_KEY` lues par le SDK.
- `vx` et `virtax-install` acceptent aussi une clé et une API.
