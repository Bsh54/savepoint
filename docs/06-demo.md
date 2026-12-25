# La démo en 3 minutes

Format : enregistrement d'écran, 1920x1080, voix off ou sous-titres en anglais. Pas de slides. Le client Minecraft officiel, le tableau de bord et le terminal à l'écran.

**Shot list**

| Temps | Écran | Action | Ce qu'on dit (sous-titres) |
| --- | --- | --- | --- |
| 0:00 | Titre | « Savepoint. Game servers on virtax that never kick you. » | Un serveur Minecraft qu'on déplace, endort et clone sans éjecter un joueur. |
| 0:10 | Client officiel + tableau de bord | 3 clients officiels et 17 bots, 20 joueurs, worker-1 | Vingt joueurs en ligne sur un vrai serveur Paper. |
| 0:25 | Terminal ou tableau de bord | `savepoint move --worker worker-0` | On déplace le serveur vivant. |
| 0:35 | Tableau de bord | Dernier move : arrived, 20,1 s, 20 joueurs, 0 déconnexion | 20 secondes de transfert. Zéro déconnexion. |
| 0:50 | Tableau de bord | Les joueurs partent, phase hibernated, ping « Sleeping. Join to wake. » | Le serveur vide s'endort. Le ping ne le réveille pas. |
| 1:05 | Client officiel | Un joueur rejoint | Le proxy tient la connexion et réveille la machine. |
| 1:15 | Tableau de bord | Phase running, joueur dans le monde | Réveil en 3,9 à 5,2 s. |
| 1:30 | Terminal | `savepoint capture --name before-mod` | On capture le monde vivant. |
| 1:40 | Terminal | `savepoint fork --name mod-test --worker worker-0` | On clone le monde sur l'autre worker en 12,3 s. |
| 1:50 | Tableau de bord | La copie tourne sur worker-0 | La copie est un serveur complet. Le monde vivant n'a rien vu. |
| 2:05 | Terminal | `savepoint cutover --fork mch_... --public-host mc.shadrakbessanh.me --public-port 25565 --dashboard http://127.0.0.1:8080` | Le proxy bascule sur la copie et transfère les joueurs. |
| 2:20 | Client officiel + tableau de bord | Les joueurs se reconnectent à la même adresse et arrivent sur la copie | Le nouveau monde prend le port. L'ancien s'endort. |
| 2:35 | Écran chiffres | wake 3,9 à 5,2 s, move 20,1 s à 20 joueurs, fork 12,3 s, 0 déconnexion | Les chiffres. |
| 2:50 | Fin | « github.com/Bsh54/savepoint » et « play.shadrakbessanh.me » | Le code est public. |

**Commandes à répéter avant l'enregistrement**

```sh
savepoint status
savepoint move --worker worker-0
savepoint hibernate
savepoint wake
savepoint capture --name before-mod
savepoint fork --name mod-test --worker worker-0
savepoint cutover --fork mch_... --public-host mc.shadrakbessanh.me --public-port 25565 --dashboard http://127.0.0.1:8080
```

**Règles de tournage**

- Une seule prise par séquence, puis on coupe au montage. Pas de montage compliqué.
- Le tableau de bord rafraîchit toutes les 2 s. Attendre un cycle avant de couper.
- Mettre les chiffres en gros à l'écran à la fin.
- Vidéo de 3 minutes maximum, pas 3 minutes 10.
- Pas de musique forte, la voix off doit être claire.
- Vérifier que le monde des joueurs est le même avant et après le move (hash).
- Le client officiel est installé sur le VPS sous Xvfb (DISPLAY :99, :101, :102, :103) ; les bots remplissent jusqu'à 20 joueurs.
- Le move peut être appelé par virtax si le serveur écrit trop vite (17 MB/s) ; dans ce cas le dashboard affiche `called-off` avec la raison, on réessaie après quelques secondes.

**Ce qu'il ne faut pas montrer**

- Des slides de marché ou de business.
- Des explications de code interminables.
- Un écran noir ou un chargement de plus de 3 secondes.
