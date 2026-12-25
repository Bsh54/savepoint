# Test réel sur une machine boxd (24 décembre 2026)

Machine : `savepoint-shadrak-01`, 4 vCPU, 16 GiB, 98 Go de disque, Ubuntu 24.04.5, noyau `6.18.0-boxd5`, `/dev/kvm` présent, `/proc/modules` présent.

**Ce qui a marché**

- `boxd machine new savepoint-shadrak-01 --vcpu 4` : créée en 4 ms.
- DKMS et headers : `sudo apt-get update && sudo apt-get install -y dkms linux-headers-$(uname -r)`.
- `virtax-install` 0.1.20 en mode single-node sur `10.49.6.73` : control, worker, ingress, tous `alive` dans `vx node list`.
- Machine busybox : création, `vx machine exec` (hello-from-virtax), capture, hibernation, réveil, fork, promote du port. Tout passe.
- Le CLI Savepoint contre le cluster réel, via un tunnel SSH vers `10.49.6.73:7400` : `status`, `capture`, `hibernate`, `wake`, `fork` (2,4 s), `promote`.

**Deux pièges du noyau boxd, et leurs parades**

1. `/sys/fs/bpf` n'est pas monté dans le namespace de l'hôte. Le service `virtax-single-node` échoue avec `making /sys/fs/bpf/virtax-single-node: No such file or directory`. Parade :
   ```sh
   sudo nsenter -t 1 -m mount -t bpf bpf /sys/fs/bpf
   sudo systemctl restart virtax-single-node.service
   ```
   Le montage fait dans une session `boxd machine exec` est privé et ne touche pas le namespace de l'hôte. Il faut passer par `nsenter -t 1 -m`.

2. Le noyau boxd n'a pas le module `dummy` (`modprobe dummy` : not found). Le worker et l'ingress échouent avec `netlink: making virtax-net0: Operation not supported (os error 95)`. Parade : créer un veth à la place.
   Pour le worker (namespace hôte) :
   ```sh
   sudo ip link add virtax-net0 type veth peer name virtax-net0p
   sudo ip link set virtax-net0 up
   sudo ip link set virtax-net0p up
   sudo systemctl restart virtax-worker
   ```
   Pour l'ingress (namespace `vx-ingress`) :
   ```sh
   sudo ip link add vxing-v0 type veth peer name vxing-v1
   sudo ip link set vxing-v1 netns vx-ingress
   sudo ip netns exec vx-ingress ip link set vxing-v1 name virtax-net0
   sudo ip netns exec vx-ingress ip link set virtax-net0 up
   sudo ip link set vxing-v0 up
   sudo systemctl restart virtax-ingress
   ```

**Comment joindre l'API depuis le VPS**

La machine boxd est sur un réseau privé (`10.49.6.73`). Le VPS n'y arrive pas directement. Tunnel SSH :
```sh
ssh -N -L 7400:10.49.6.73:7400 savepoint-shadrak-01.boxd
```
Puis, côté VPS :
```sh
export VIRTAX_API=127.0.0.1
export VIRTAX_API_KEY=$(cat ~/virtax-cluster/.virtax-state/api-key)
```
`VIRTAX_API` s'écrit sans schéma ni port pour une IP (`127.0.0.1`), pas `http://127.0.0.1:7400`. Le CLI `vx` et le SDK Python attendent ce format.

**Un bug trouvé dans Savepoint**

`client.image.point(...)` est une coroutine dans le SDK Python. Le contrôleur ne l'attendait pas. Corrigé : `start = await self.client.image.point(point, disk=boot_copy.id)`.

**Ce qui reste à tester**

- Le move live : il faut deux workers, donc deux machines boxd (ou trois : control/ingress, worker-0, worker-1).
- La machine Minecraft sur virtax (testée en Docker sur le VPS, pas encore dans une machine virtax).
- Le proxy dans une machine du cluster, avec le port public pointé dessus.

## Le noyau boxd n'a ni dummy ni vhost_net (24 décembre 2026)

Le noyau `6.18.0-boxd5` a `CONFIG_VHOST_NET` et `CONFIG_VHOST` non réglés, et pas de module `dummy`. Sans `vhost_net`, le VMM ne peut pas démarrer `eth0` :

```
ERROR virtax_vmm::vm::virtio: the host cannot start a device error="failure in opening vhost file: No such file or directory (os error 2)" device=eth0
```

et la machine reste bloquée en `stopped → running` avec `the machine's vsock driver is not running`. Sans `dummy`, le worker ne peut pas créer `virtax-net0` (erreur `Operation not supported`).

Compilation des modules depuis la source Linux 6.18 contre les headers boxd :

```sh
cd /tmp
curl -sSL -o linux-6.18.tar.xz https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.tar.xz
tar xf linux-6.18.tar.xz
make -C /lib/modules/6.18.0-boxd5/build M=$PWD/linux-6.18/drivers/vhost CONFIG_VHOST=m CONFIG_VHOST_IOTLB=m CONFIG_VHOST_NET=m modules
mkdir -p /tmp/dummy-mod
cp linux-6.18/drivers/net/dummy.c /tmp/dummy-mod/
echo 'obj-m := dummy.o' > /tmp/dummy-mod/Makefile
make -C /lib/modules/6.18.0-boxd5/build M=/tmp/dummy-mod modules
sudo cp linux-6.18/drivers/vhost/vhost.ko linux-6.18/drivers/vhost/vhost_iotlb.ko linux-6.18/drivers/vhost/vhost_net.ko /tmp/dummy-mod/dummy.ko /lib/modules/6.18.0-boxd5/extra/
sudo depmod -a
printf "dummy\nvhost_net\n" | sudo tee /etc/modules-load.d/virtax.conf
sudo modprobe dummy vhost_net
```

Ensuite, la politique `FORWARD` de l'hôte est en `DROP` (Docker). Les invités n'ont pas de sortie Internet tant qu'on n'ajoute pas :

```sh
sudo iptables -I FORWARD -s 10.64.0.0/16 -j ACCEPT
sudo iptables -I FORWARD -d 10.64.0.0/16 -j ACCEPT
```

Un service `virtax-forward.service` (oneshot) rend ces deux règles persistantes.

**Le proxy dans un invité ne joint pas l'API de l'hôte.** Depuis une machine du réseau `10.64.0.0/16`, `10.49.6.73:7400` tombe dans un NAT en épingle et ne répond pas. Pour le test single-node, le proxy tourne donc sur l'hôte boxd (venv `~/savepoint-venv`, `VIRTAX_API=10.49.6.73`). Pour le cluster à deux workers, le proxy peut tourner sur la machine control/ingress, ou il faut corriger le NAT en épingle.

**Publier un port de l'hôte.** `boxd machine proxy add --vm savepoint-shadrak-01 --port 25565 --raw` donne `savepoint-shadrak-01.boxd.sh:58708` en TCP public.

## Cluster à deux workers (25 décembre 2026)

Trois machines boxd 4 vCPU / 16 GiB : `savepoint-shadrak-01` (control + ingress), `savepoint-shadrak-02` (worker-0), `savepoint-shadrak-03` (worker-1). Noyau `6.18.0-boxd6` sur 02 et 03 : `vhost_net` et `dummy` y sont déjà présents, rien à compiler. Le noyau `6.18.0-boxd5` de 01 garde les modules compilés.

**Le pool partagé**

Bucket Cloudflare R2 `savepoint-pool`, pool S3 de 256 GiB. Un pool de 50 GiB ne suffit pas : chaque worker réclame une part de 64 GiB, et le move reste bloqué sur `the pool volume data of 50 GiB is shared by 2 workers, and each needs a piece of 64 GiB of its own`. Les clés S3 sont dans `~/.secrets/r2-savepoint.json`.

**L'ingress sur la même machine que le control**

`virtax-install` refuse un ingress et un worker sur la même machine dans un cluster de plusieurs hôtes. L'ingress est donc sur 01 avec le control, mais sur une adresse à part : `10.49.6.74/32` ajoutée à `eth0`, `at = "10.49.6.74"` et `addresses = ["10.49.6.73"]`. Les workers sont sur 02 et 03.

**Les mesures**

- Move live avec un bot connecté : `move_ms` 9426,9, `held_still_ms` 123,0, `outcome` arrived, zéro déconnexion du bot.
- Move à vide : `held_still_ms` 176,0 et 217,0 selon les essais, `move_ms` 7,9 à 9,0 s.
- Fork sur l'autre worker : `fork_ms` 26495,6, RCON répond sur la copie.
- Réveil par le proxy : 4621,6 ms après une hibernation.
- Le proxy tourne sur l'hôte worker-0 (`savepoint-shadrak-02`), qui joint l'API `10.49.6.73:7400` et la machine `10.64.0.2:25565`. Port public : `boxd machine proxy add --vm savepoint-shadrak-02 --port 25565 --raw` donne `savepoint-shadrak-02.boxd.sh:51879`.

**Ce que ça valide**

Le move, le fork sur l'autre worker, le réveil et le proxy fonctionnent sur un vrai cluster à deux workers. Le bot reste connecté pendant le move.

## Tests poussés (25 décembre 2026)

**Cinq bots pendant le move**

Cinq bots mineflayer connectés par le port public, puis `savepoint move --worker worker-1` : `move_ms` 21508,2, `held_still_ms` 145,0, `outcome` arrived, zéro `socketClosed`, ping 23 à 29 ms, positions stables. Le résumé du script : `SUMMARY disconnects=5 socketClosed=0` (les cinq `disconnects` sont les `quitting` de fin de test).

**Move appelé**

`move(worker="worker-0", held_still_at_most=timedelta(milliseconds=1))` : `outcome` called-off, `why` = « it may be held still 1 ms, less than the least a switch takes on this worker (161 ms: 10 ms for the last at the least and 151 ms for the rest of a switch here) ». La machine reste sur worker-1. Le contrôleur rapporte bien le `CalledOff`.

**Bascule vers le fork**

Le proxy pointe sur le fork (`POST /api/target?host=10.64.0.3&port=25565`), un bot rejoint, `rcon-cli list` sur le fork répond `There are 1 of a max of 20 players online: bot0`. Le fork est sur worker-0, la machine principale sur worker-1.

**Deux bugs trouvés en poussant les tests**

- `connection-throttle: 4000` dans le `bukkit.yml` de la nouvelle machine : quatre bots sur cinq étaient éjectés au premier connect. Passé à 0.
- Le proxy ne tentait la connexion au backend qu'une fois. Après un démarrage à froid, le serveur Minecraft met une trentaine de secondes à ouvrir le port, et les joueurs étaient fermés. Le proxy réessaie maintenant la connexion au backend pendant `connect_timeout` (30 s par défaut). Un test unitaire couvre le cas.
- Le proxy pouvait hiberner la machine pendant un move. `VirtaxBackend.phase()` renvoie `moving` quand `placed.moving` est posé, et le proxy attend la fin du move avant de connecter ou d'hiberner. Un test unitaire couvre le cas.

**Tests unitaires**

18 tests passent, dont le réveil partagé, l'hibernation après inactivité, la bascule de cible, le démarrage d'une machine arrêtée, l'attente du port du jeu et le non-hibernation pendant un move.

## Le proxy dans une machine virtax (25 décembre 2026)

Le proxy et le dashboard ne tournent plus sur l'hôte boxd : ils tournent dans une machine virtax de 1 CPU et 512 MiB, sur le même réseau privé que le serveur Minecraft.

- Image : `ghcr.io/bsh54/savepoint-proxy:latest`, construite depuis le `Dockerfile` du dépôt.
- Disque : `dsk_05c935aa9ee71e7d6362`. Machine : `mch_f318ec91ada3b8f28b8a` (proxy, worker-0, `10.64.0.4`).
- Commande : `sh -c "VIRTAX_API=virtax.shadrakbessanh.me VIRTAX_API_KEY=... SAVEPOINT_MACHINE=mch_588335e0f5004911951a SAVEPOINT_BACKEND_HOST=10.64.0.2 SAVEPOINT_BACKEND_PORT=25565 SAVEPOINT_LISTEN_PORT=25565 SAVEPOINT_IDLE_SECONDS=20 SAVEPOINT_DASHBOARD_PORT=8080 savepoint dashboard"`. Les arguments de l'image (`savepoint dashboard`) sont ajoutés comme `$0` et `$1` du `sh -c`, sans effet.

**L'API vue depuis un invité**

Un invité ne joint pas l'API sur l'adresse privée du control (`10.49.6.73:7400`) : son trafic sort par le NAT du worker et n'atteint que l'internet (1.1.1.1:443 répond, 10.49.6.73 et 10.47.29.166 non). L'API est donc exposée sur `virtax.shadrakbessanh.me:7400` : enregistrement A en DNS seul vers le VPS `77.216.140.181`, et `socat` sur le VPS qui renvoie vers le tunnel SSH `127.0.0.1:7400` puis le control. Le proxy utilise `VIRTAX_API=virtax.shadrakbessanh.me`.

**L'entrée publique**

Le proxy écoute sur `10.64.0.4:25565` et `10.64.0.4:8080`. Les ports d'ingress virtax `prt_da8af185719f47e4fc58` (`10.49.6.73:32076`) et `prt_4ada7115d8e48e24481d` (`10.49.6.73:31334`) sont alloués, mais l'ingress n'ouvre pas leur écouteur dans ce cluster à deux workers : il journalise `hosts=0 gateways=0 zones=0 machines=3` et ne lie pas les ports. L'entrée publique passe donc par le proxy boxd de l'hôte worker-0 : `savepoint-shadrak-02.boxd.sh:51879` pour le jeu et `savepoint-shadrak-02.boxd.sh:56218` pour le dashboard, avec un `socat` local sur 02 qui renvoie vers `10.64.0.4`.

**Le test avec le proxy dans virtax**

Cinq bots par `savepoint-shadrak-02.boxd.sh:51879`, puis `savepoint move --worker worker-0` : `move_ms` 9252,4, `held_still_ms` 101,0, `outcome` arrived, zéro `socketClosed`, ping 24 à 53 ms, positions stables. La machine de jeu est passée de worker-1 à worker-0 ; le proxy est resté sur worker-0 ; les bots sont restés connectés. Le dashboard public a suivi la phase et le worker.

## Répondeur de statut et bascule sans reconnexion (25 décembre 2026)

**Le ping du serveur ne réveille pas la machine**

Le proxy lit la première trame Minecraft. Une requête de statut (handshake next_state 1) reçoit une réponse locale : `§bSavepoint§r | §7Sleeping. Join to wake.`, 0 joueur, protocole 772, et le ping est renvoyé tel quel. La machine reste `hibernated` et le compteur `wakes` reste à 0. Une connexion de login (next_state 2) réveille la machine : 3222,3 ms, puis le bot spawn.

**La bascule vers le fork sans reconnexion**

Deux bots sur la machine de jeu, puis `savepoint cutover --fork mch_ca1e9d677f3a1c167ae3 --public-host savepoint-shadrak-02.boxd.sh --public-port 51879 --dashboard http://savepoint-shadrak-02.boxd.sh:56218 --hibernate-old` : la cible du proxy passe sur `10.64.0.3`, l'ancien serveur exécute `transfer savepoint-shadrak-02.boxd.sh 51879 @a` (« Transferring 2 players »), les deux bots reçoivent le paquet `transfer`, se reconnectent à la même adresse publique et spawnent sur le fork. Résumé : `SUMMARY transferred=2 spawned=5 socketClosed=0`. L'ancienne machine est hibernée.

Le fork a dû recevoir `accepts-transfers=true` dans `/data/server.properties` et `connection-throttle: 0` dans `/data/bukkit.yml` (il avait hérité de 4000, ce qui éjectait le deuxième bot).

**Une course corrigée dans le proxy**

La boucle d'inactivité pouvait hiberner la machine au moment où une nouvelle connexion arrivait : le compteur `active` n'était incrémenté qu'au démarrage de la coroutine. Le callback d'acceptation l'incrémente maintenant tout de suite, et `_connect_backend` revérifie la phase tant que le port du jeu n'est pas ouvert. 31 tests unitaires passent, et la CI les lance à chaque push.
