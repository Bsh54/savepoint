# Cible NVMe-oF sur une machine boxd (option rapide)

Le pool bucket est simple mais plus lent. Pour se rapprocher des chiffres publiés par virtax (capture 0,118 s, move 31 ms), on peut exporter un namespace NVMe-oF TCP depuis une des machines et le donner aux deux workers.

**Sur la machine qui porte la cible**

```sh
sudo apt-get install -y nvme-cli
# Un fichier de 200 GiB comme backing store
sudo mkdir -p /srv/nvmet
sudo truncate -s 200G /srv/nvmet/pool.img
sudo losetup -f --show /srv/nvmet/pool.img   # noter /dev/loopN
```

Configurer nvmet (exemple, à adapter au noyau) :

```sh
sudo modprobe nvmet nvmet-tcp
sudo mkdir -p /sys/kernel/config/nvmet/subsystems/nqn.2026-12.savepoint:nvme
echo 1 | sudo tee /sys/kernel/config/nvmet/subsystems/nqn.2026-12.savepoint:nvme/attr_allow_any_host
sudo mkdir -p /sys/kernel/config/nvmet/subsystems/nqn.2026-12.savepoint:nvme/namespaces/1
echo /dev/loopN | sudo tee /sys/kernel/config/nvmet/subsystems/nqn.2026-12.savepoint:nvme/namespaces/1/device_path
echo 1 | sudo tee /sys/kernel/config/nvmet/subsystems/nqn.2026-12.savepoint:nvme/namespaces/1/enable
sudo mkdir -p /sys/kernel/config/nvmet/ports/1
echo "<NVME_TARGET_IP>" | sudo tee /sys/kernel/config/nvmet/ports/1/addr_traddr
echo tcp | sudo tee /sys/kernel/config/nvmet/ports/1/addr_trtype
echo 4420 | sudo tee /sys/kernel/config/nvmet/ports/1/addr_trsvcid
echo ipv4 | sudo tee /sys/kernel/config/nvmet/ports/1/addr_adrfam
sudo ln -s /sys/kernel/config/nvmet/subsystems/nqn.2026-12.savepoint:nvme /sys/kernel/config/nvmet/ports/1/subsystems/nqn.2026-12.savepoint:nvme
```

Récupérer le NGUID du namespace :

```sh
sudo nvme id-ns /dev/nvme0n1 -o json | jq -r '.nguid'
```

Mettre ce NGUID dans `cluster.toml` sous `[cluster.worker.storage.pools.data]`, et ajouter pour chaque worker :

```toml
[worker.storage.target]
host_nqn = "nqn.2014-08.savepoint:worker-0"
host_id = "<uuidgen>"
```

**Vérifier**

```sh
sudo nvme list-subsys
```

Le pool doit apparaître dans `vx cluster pool`. Si le temps manque, rester sur le bucket.
