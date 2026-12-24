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
