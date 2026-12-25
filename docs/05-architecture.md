# Architecture

**Vue d'ensemble**

```
joueur (client Minecraft)
   |
   v
port public TCP (ingress virtax)
   |
   v
savepoint proxy (asyncio, TCP)
   |  tient la connexion pendant le réveil
   |  compte les joueurs, hiberne quand c'est vide
   v
machine de jeu (Paper, dans une machine virtax, worker-1 ou worker-2)
   |
   +-- point (capture mémoire + disques)
   +-- fork (copie sur l'autre worker)
   +-- move (migration live)
   +-- hibernate / wake
```

**Les composants**

- **Machine de jeu** : image OCI avec Java 21 et Paper. Le monde vit dans `/data/world`. Un script `save.sh` lance `rcon-cli save-all flush` avant un capture.
- **Proxy** (`savepoint/proxy.py`) : écoute sur le port public. À chaque connexion, il demande la phase de la machine. Si elle est hibernée, il appelle `wake`, attend qu'elle tourne, puis ouvre une connexion vers l'adresse privée de la machine et relaie les octets dans les deux sens. Un seul wake pour toutes les connexions qui arrivent pendant le réveil. Quand le dernier joueur part et que le délai d'inactivité passe, il appelle `hibernate`.
- **Contrôleur** (`savepoint/controller.py`) : enveloppe le SDK Python virtax. `capture`, `fork`, `promote`, `move`, `hibernate`, `wake`, `world_hash`.
- **Tableau de bord** (`savepoint/dashboard.py`) : FastAPI, une page HTML, des boutons move, capture, fork, hibernate, wake, et les compteurs du proxy.
- **Bots** (`bots/bots.js`) : mineflayer, N bots qui rejoignent, bougent, parlent, et se reconnectent.
- **Cluster** : un control node, deux workers, un ingress, un pool partagé (bucket S3 ou NVMe-oF).

**Le move, étape par étape**

1. Le contrôleur appelle `client.machine.move(machine, to="worker-2", held_still_at_most=50ms, wait=True)`.
2. Virtax tient la machine immobile le temps de basculer, envoie les pages mémoire vers worker-2, et garde les disques dans le pool.
3. La machine garde son adresse sur le réseau et ses connexions ouvertes. Le worker qui la reçoit transporte les connexions (`Carry` dans `worker/bin/src/peers.rs`). Les flux sortants restent relayés par l'ancien worker pendant `left_behind` (3600 s par défaut).
4. Le proxy n'a rien à faire : sa connexion TCP vers l'adresse de la machine survit. Les joueurs voient un pic de ping.
5. On mesure : durée du hold, ping des bots, TPS, hash du monde avant et après.

**Le réveil, étape par étape**

1. Un joueur se connecte au proxy. La machine est hibernée.
2. Le proxy prend le verrou de wake, revérifie la phase, appelle `wake`.
3. Les autres connexions qui arrivent attendent le même verrou. Un seul wake part.
4. La machine revient sur le worker choisi par le placement, en 2,9 à 4,6 s sur notre pool R2.
5. Le proxy ouvre la connexion vers l'adresse privée et relaie. Le joueur voit le monde.

**Le fork et le promote**

1. `save.sh` dans la machine : `save-all flush`, pour que le disque du monde soit propre.
2. `client.machine.capture(machine, name=..., wait=True)` : point prêt.
3. `client.disk.copy(boot.disk)` : copie du disque de boot.
4. `client.machine.create(client.image.point(point, disk=copie), devices=..., on="worker-1", name=...)` : la copie démarre avec le monde déjà en mémoire.
5. On installe le mod ou on lance la commande risquée sur la copie. Un bot rejoint la copie pour vérifier.
6. Si ça passe, `client.port.point(port, to=Target(machine=copie, net="eth0", port=25565))` : le port public pointe sur la copie. Les bots se reconnectent. L'ancien monde reste comme point de retour.
7. Si ça casse, on supprime la copie. Le monde vivant n'a rien vu.

**Les modes de panne**

- **Move appelé off** : la machine reste sur son worker. On lit `why` dans la réponse et on réessaie.
- **Wake trop long** : le proxy rend la main après `wake_timeout` (30 s par défaut). Le joueur réessaie.
- **Proxy redémarré** : les connexions en cours tombent, les nouvelles sont reprises. Le proxy ne garde aucun état critique.
- **Plafond de points** : 64 couches par région. Corrigé dans main (fusion passé 32 couches). On garde deux ou trois points par monde.
- **Monde incohérent** : `save-all flush` avant capture, hash des fichiers de région avant et après move, bot qui rejoint la copie.

**Les chiffres à afficher**

- fork : temps entre `capture` et la machine copiée qui tourne.
- wake : temps entre la connexion du joueur et le monde chargé.
- move : temps de hold, pic de ping, TPS minimum, nombre de déconnexions.
- taille du monde et hash avant/après.
