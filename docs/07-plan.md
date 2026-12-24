# Le plan sur 8 jours

Départ le 25 décembre, deadline le 2 janvier à 23 h 59 CET (même heure qu'à Cotonou, UTC+1). Le dernier dépôt compte.

**Jour 1 (25 déc) : le cluster**

- Envoyer l'email à hidde@boxd.sh avec l'org-id boxd pour les crédits et deux ou trois machines.
- Installer `virtax-install`, écrire `cluster.toml` (control, deux workers, ingress, pool partagé).
- `virtax-install up`, `vx login`, `vx node list`.
- Créer un réseau, une machine busybox, un port public.
- Tester `vx machine move` sur la busybox entre les deux workers. Mesurer le hold.
- Critère de sortie : `vx machine move` passe d'un worker à l'autre sans erreur.

**Jour 2 (26 déc) : le serveur et le proxy**

- Construire ou utiliser l'image Paper. Démarrer le serveur dans une machine. Vérifier qu'un client ou un bot se connecte.
- Lancer le proxy devant. Tester connexion, réveil, hibernation.
- Critère de sortie : un bot rejoint, le serveur s'endort, le bot revient et le serveur se réveille.

**Jour 3 (27 déc) : le move avec des joueurs**

- Dix bots connectés. `savepoint move`. Mesurer ping, TPS, déconnexions, hash du monde.
- Corriger le proxy si la connexion casse.
- Critère de sortie : move avec 10 bots, 0 déconnexion, chiffres notés.

**Jour 4 (28 déc) : fork et promote**

- `save.sh` avant capture. Capture, fork sur l'autre worker, bot sur la copie.
- Installer un mod qui plante sur la copie. Vérifier que le monde vivant est intact.
- Refork, mod qui passe, promote du port, reconnexion des bots.
- Critère de sortie : fork, crash, refork, promote, tout en une commande.

**Jour 5 (29 déc) : tableau de bord et polish**

- Tableau de bord : phase, worker, joueurs, wakes, trafic, boutons.
- Graphe de ping des bots, TPS, hash du monde.
- Nettoyer les logs, les messages d'erreur, les timeouts.
- Critère de sortie : la démo se déroule sans toucher au terminal plus de deux fois.

**Jour 6 (30 déc) : README, dépôt, tests**

- README en anglais : ce que ça fait, comment lancer, ce qui est nouveau.
- Dépôt public, licence MIT, `.env.example`, captures d'écran.
- `pytest -q` vert. Vérifier que le dépôt ne contient pas de secrets.
- Critère de sortie : un inconnu peut cloner et lancer le proxy avec les tests.

**Jour 7 (31 déc) : la vidéo**

- Enregistrer la démo en 3 minutes. Voix off ou sous-titres en anglais.
- Vérifier la durée, le son, la lisibilité des chiffres.
- Déposer une première fois sur le formulaire.
- Critère de sortie : dépôt déposé, vidéo en ligne.

**Jour 8 (1er jan) : marge**

- Rejouer la démo deux fois. Corriger ce qui flanche.
- Mettre à jour le dépôt et redéposer si besoin.
- Critère de sortie : tout est stable, on peut dormir.

**Le 2 janvier** : dernier dépôt avant 23 h 59. Ne pas attendre la dernière heure.
