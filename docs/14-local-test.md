# Test local du jeu, des bots et du proxy (24 décembre 2026)

Sur le VPS, sans virtax, pour valider la partie jeu avant le cluster.

**Minecraft**

- Image `itzg/minecraft-server:java21`, Paper 1.21.8, 1536 Mo de heap, `ONLINE_MODE=FALSE`, RCON activé.
- Premier boot : 168 s (téléchargement de Paper, remap). Deuxième boot : 82 s.
- `rcon-cli list` et `rcon-cli save-all flush` marchent. Le hash du monde (`find /data/world ... | sha256sum`) marche : `db6b1a99...`.
- Le monde fait 512 Ko au départ.

**Bots**

- `mineflayer` 4.39.1, 3 bots, version 1.21.8.
- Piège : `bukkit.yml` a `connection-throttle: 4000` par défaut. Trois bots qui se connectent à 400 ms d'intervalle depuis la même IP sont éjectés (`socketClosed`). Mettre `connection-throttle: 0` dans `/data/bukkit.yml`. Le fichier `game/bukkit.yml` le fait pour l'image.
- Après le correctif : 3 bots sur 3 spawnent.

**Proxy**

- `scripts/fake_proxy.py` : proxy sur 127.0.0.1:25566 vers le serveur Minecraft, avec un backend factice qui dort puis se réveille en 200 ms.
- 3 bots à travers le proxy : 3 spawnent, 1 seul wake, 201,8 ms de réveil, 2 Mo descendus.
- Après 10 s sans joueur : hibernation automatique.
- Un bot revient : deuxième wake (200,5 ms), le bot spawn. Tout tient.

**Ce que ça prouve**

Le protocole Minecraft passe le proxy sans problème, le wake coalescé et l'hibernation à l'inactivité marchent avec de vrais clients. Il ne manque que le backend virtax réel, testé séparément sur la machine boxd.

## Minecraft dans une machine virtax (24 décembre 2026)

- Machine `mch_28b23b2f80dfb13031e3`, image `itzg/minecraft-server:java21`, 2 vCPU, 2 GiB, 1024 Mo de heap, Paper 1.21.8, RCON.
- Le premier démarrage télécharge Paper et remappe le serveur ; ensuite `rcon-cli list` répond.
- Capture : `pnt_70a60d8868f0ea663279`. Hibernation et réveil OK.
- `bukkit.yml` : passer `connection-throttle` à 0 dans `/data/bukkit.yml` pour que 3 bots depuis la même IP spawnent.
- Proxy sur l'hôte boxd, port public `savepoint-shadrak-01.boxd.sh:58708` (boxd proxy raw) → 25565.
- 3 bots mineflayer à travers le port public : les 3 spawnent. Après 20 s sans joueur, la machine s'endort. Une deuxième vague de 3 bots la réveille ; le réveil et le spawn prennent moins d'une seconde.
