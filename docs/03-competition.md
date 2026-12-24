# La compétition

Relevé GitHub le 24 décembre 2026 : 40 dépôts liés à virtax, dont environ 35 entrées du hackathon.

**Les familles déjà prises**

- **Postgres branchable (8)** : vxpg (Gifar), pgfork, offshoot, warmbranch, branchdb, pgvx, Timidan, itsolaph. vxpg est le plus complet : service invité, service hôte, points épinglés, proxy wake-on-connect, rollbacks réversibles.
- **Chaos et time travel (8)** : ramify, aftershock, blackout, multiverse, rhod, rewind, later, whodunit. rhod a trouvé un vrai bug Dragonfly (#9022). multiverse garde les connexions TCP d'un cluster pendant le fork.
- **Haute dispo quand un worker meurt (4)** : understudy, lazarus, aegis-vx, as-you-were. Understudy a un patch pour la limite des 64 couches.
- **Sandboxes IA (5)** : branchbox (SDK Python + sandboxes forkables), forkpool, xorath, vesper, nikolas-sapa (undo pour agents, très fort).
- **Fork de stack (3)** : stackfork, stack-point, multiverse.
- **Docker et Kubernetes (2)** : vxdock, warmfork.
- **SDK Python (3)** : branchbox, revan997, tejas0111.
- **Metering et scale-to-zero (2)** : tally, holdfast.
- **Sécurité (2)** : shade, vxsandbox.
- **Autres** : Nodus (moteur distribué), vx-branch (capability broker), forkyard (previews), arcboot (Hyper-V), agadape (état aléatoire des forks), raj921 (test CI).

**Les plus solides.** vxpg, branchbox, nikolas-sapa, multiverse, rhod, understudy.

**Ce que personne ne fait.** Les serveurs de jeu. Aucun des 40 dépôts ne parle de jeu, de Minecraft, de monde, de joueurs. Le README de virtax cite pourtant les serveurs de jeu comme charge cible, à côté des jobs CI et des sandboxes IA.

**Notre différence.** On ne fait pas un énième fork. On fait la démo la plus spectaculaire de leur primitive la plus dure : la migration live entre workers, avec des joueurs connectés, plus l'hibernation, le réveil et le fork du monde. Et on mesure tout.

**Le marché au-delà du hackathon.** Morph Infinibranch, Freestyle, PandaStack, forkd, Mitos, TClone (papier MLSys sur le branching pour computer-use agents), brawsr. Ils font du fork sur un seul hôte. Virtax a le cluster, le move, l'ingress et le stockage détaché. Savepoint montre ce que ça permet.
