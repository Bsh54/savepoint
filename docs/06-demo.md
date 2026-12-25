# La démo en 3 minutes

Format : enregistrement d'écran, 1920x1080, voix off ou sous-titres en anglais. Pas de slides. Le tableau de bord et le terminal à l'écran.

**Shot list**

| Temps | Écran | Action | Ce qu'on dit (sous-titres) |
| --- | --- | --- | --- |
| 0:00 | Titre | « Savepoint. Game servers on virtax that never kick you. » | Un serveur Minecraft qu'on déplace, endort et clone sans éjecter un joueur. |
| 0:10 | Tableau de bord | 10 bots connectés, 20 TPS, worker-1 | Dix joueurs en ligne. Le serveur tourne sur worker-1. |
| 0:25 | Terminal | `savepoint move --worker worker-2` | On déplace le serveur vivant. |
| 0:35 | Graphe de ping | Pic de 145 ms, aucun bot déconnecté, TPS 20 | 145 ms de gel. Zéro déconnexion. |
| 0:50 | Tableau de bord | Les bots partent, phase hibernated, RAM libérée | Le serveur vide s'endort. |
| 1:05 | Terminal | Un bot rejoint | Le proxy tient la connexion et réveille la machine. |
| 1:15 | Tableau de bord | Phase running sur worker-2, bot dans le monde | Réveil sur l'autre worker en 2,9 à 4,6 s. |
| 1:30 | Terminal | `savepoint capture --name before-mod` | On capture le monde vivant. |
| 1:40 | Terminal | `savepoint fork --name mod-test --worker worker-1` | On clone le monde sur l'autre worker. |
| 1:50 | Écran du fork | Le mod plante la copie | La copie meurt. Le monde vivant n'a rien vu. |
| 2:05 | Terminal | Refork, le mod passe, `savepoint promote` | On promeut la copie. |
| 2:20 | Tableau de bord | Les bots se reconnectent au nouveau monde | Le nouveau monde prend le port. |
| 2:35 | Écran chiffres | fork 26,5 s, wake 2,9 à 4,6 s, move 145 ms, 0 déconnexion | Les chiffres. |
| 2:50 | Fin | « github.com/.../savepoint » | Le code est public. |

**Commandes à répéter avant l'enregistrement**

```sh
savepoint status
savepoint move --worker worker-2
savepoint hibernate
savepoint wake
savepoint capture --name before-mod
savepoint fork --name mod-test --worker worker-1
savepoint promote --port prt_... --machine mch_...
```

**Règles de tournage**

- Une seule prise par séquence, puis on coupe au montage. Pas de montage compliqué.
- Le tableau de bord rafraîchit toutes les 2 s. Attendre un cycle avant de couper.
- Mettre les chiffres en gros à l'écran à la fin.
- Vidéo de 3 minutes maximum, pas 3 minutes 10.
- Pas de musique forte, la voix off doit être claire.
- Vérifier que le monde des bots est le même avant et après le move (hash).

**Ce qu'il ne faut pas montrer**

- Des slides de marché ou de business.
- Des explications de code interminables.
- Un écran noir ou un chargement de plus de 3 secondes.
