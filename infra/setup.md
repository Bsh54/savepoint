# Monter le cluster Savepoint

**1. Les machines**

- Trois machines boxd 16 vCPU (ou deux workers + un control qui porte aussi l'ingress).
- Sur chaque machine : `uname -r` (6.18.0-boxd2 ou plus), `ls /dev/kvm`, `ls /proc/modules`.
- Installer DKMS et les headers du noyau :

```sh
rel=$(uname -r)
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y dkms "linux-headers-$rel"
dkms status
```

- Si `linux-headers-$rel` manque, `apt-get update` puis réessayer. Le dépôt boxd sert les headers.

**2. virtax-install**

Sur le VPS ou le laptop, dans `~/virtax-cluster` :

```sh
curl -fsSL https://storage.googleapis.com/virtax-releases/install-virtax-install.sh | sh
./virtax-install init --example cluster
```

Remplir `cluster.toml` à partir de `infra/cluster.toml`.

**3. Le cluster**

```sh
./virtax-install up cluster.toml --dry-run
./virtax-install up cluster.toml
```

Le state (clés, api-key, CA) est dans `.virtax-state/`. Le garder privé.

**4. vx**

```sh
curl -fsSL https://storage.googleapis.com/virtax-releases/install-vx.sh | sh
export VIRTAX_API=http://<CTL_IP>:7400
export VIRTAX_API_KEY=$(cat .virtax-state/api-key)
vx node list
```

**5. Réseau, disque, machine de jeu**

```sh
NET=$(vx network create --name savepoint --json | jq -r .id)
DISK=$(vx disk from-image itzg/minecraft-server:java21 --name mc-boot --json | jq -r .id)
vx disk wait "$DISK"
M=$(vx machine create "$DISK" --name mc --cpus 2 --memory 4G --net "eth0=${NET}"   --env EULA=TRUE --env TYPE=PAPER --env VERSION=1.21.8 --env MEMORY=3G   --env ONLINE_MODE=FALSE --wait --json | jq -r .id)
```

Noter l'adresse privée de la machine : `vx machine get "$M"` montre `eth0 net ... 10.64.0.x`.

**6. Le proxy**

Le proxy doit tourner dans une petite machine du cluster, sur le même réseau que la machine de jeu, parce que l'ingress ne route que vers des machines du cluster.

```sh
P=$(vx disk from-image python:3.12-slim --name proxy-boot --json | jq -r .id)
vx disk wait "$P"
PX=$(vx machine create "$P" --name proxy --cpus 1 --memory 512M --net "eth0=${NET}"   --wait --json -- sh -c "pip install savepoint && savepoint proxy" | jq -r .id)
```

En pratique, on construit une image `savepoint-proxy` avec le paquet installé et on démarre la machine depuis cette image. Le port public pointe sur la machine proxy :

```sh
RANGE=$(vx range list --json | jq -r '.ranges[] | select(.use == "ports") | .name' | head -1)
PORT=$(vx port allocate "$RANGE" tcp --to "${PX}:eth0:25565" --json | jq -r .id)
```

**7. Vérifier**

```sh
vx port get "$PORT"        # l'adresse publique et le port
vx machine get "$M"        # la phase et le worker
```

Un client Minecraft se connecte à l'adresse publique du port. Le proxy réveille la machine si elle dort.

**8. Le tableau de bord**

Lancer `savepoint dashboard` dans la machine proxy (ou sur le VPS avec un accès à l'API pour la partie contrôle). Pour la démo, on peut l'exposer avec un `vx host` ou un second port.

**9. Test de move**

```sh
vx machine move "$M" --to worker-1 --wait
vx machine get "$M"
```

Si le move passe, le cluster est prêt pour Savepoint.
