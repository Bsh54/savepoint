# Le pitch

**Une phrase.** Le premier serveur Minecraft qu'on peut déménager sur une autre machine pendant que dix joueurs sont en ligne, sans une seule déconnexion, et dont on peut cloner le monde pour tester un mod sans toucher au monde réel.

**Le problème.** Un serveur de jeu vit dans sa mémoire : le monde, les chunks chargés, les joueurs, les entités, les timers. Ça crée quatre galères. La maintenance coupe les joueurs. Tester un mod demande de copier le monde et de redémarrer un second serveur, en priant pour que la copie soit cohérente. Un serveur vide coûte de la RAM pour rien. Changer de machine veut dire coupure.

**La solution.** Savepoint transforme le serveur en machine virtax et utilise les primitives :

- **Point** : photo du serveur en vie, mémoire et disques au même instant.
- **Fork** : copie du monde déjà chargé en mémoire, sur un autre worker, en 26,5 s sur notre pool R2 (0,27 s avec un pool local).
- **Move** : `vx machine move` déplace le serveur vivant, qui garde ses adresses et ses connexions ouvertes.
- **Hibernate / wake** : le serveur vide dort, le prochain joueur le réveille sur n'importe quel worker en 2,9 à 4,6 s sur notre pool R2.
- **Proxy TCP** : tient la connexion du joueur pendant le réveil, puis relaie. C'est la pièce qui manque à virtax pour un port TCP, puisque `--wakes` n'existe que pour les hosts HTTP.

**Pourquoi ça gagne.** Ça utilise ce que Morph, Freestyle et PandaStack n'ont pas : la migration live entre workers, le stockage détaché, l'ingress, l'hibernation et le fork ensemble. C'est visuel, fun, et c'est un vrai marché : hébergement de jeux, tests de mods, maintenance sans coupure. Le README de virtax cite les serveurs de jeu comme charge cible. Leur propre démo de novembre était un Minecraft serverless. Aucun des 40 dépôts du hackathon ne fait ça.

**Le moment wow.** `savepoint move --worker worker-2` pendant que dix bots jouent. Le graphe de ping montre un pic d'environ 145 ms. Zéro bot déconnecté. Les TPS tiennent.

**Ce qui est nouveau.** On ne réinvente pas le fork. On construit la dernière moitié du chemin : le proxy qui tient les connexions pendant le réveil, le contrôleur qui orchestre move, fork et promote, et les mesures qui prouvent que le monde n'a pas bougé.
