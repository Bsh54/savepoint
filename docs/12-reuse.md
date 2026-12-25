# Ce qu'on réutilise des autres participants

Les dépôts concurrents ont été lus le 24 décembre 2026. Savepoint reprend des
idées et des interfaces, pas des fichiers.

**forkyard** (0x65dead)

- `src/orchestrator.ts` : capture retry sur conflit, copie de tous les disques
  du point, recherche de la machine par label quand le `create` est
  `OutcomeUnknown`, rollback en ordre inverse, identifiant de machine régénéré.
- Repris dans `savepoint/controller.py` (`fork`, `capture`).

**branchbox** (stellarlumens29)

- `src/branchbox/core.py` : fork, rollback, reaper TTL. Le fork copie le disque
  de boot et recrée les périphériques réseau.
- Repris dans `savepoint/controller.py` (`fork`).

**vxpg** (gifarz)

- `src/proxy.ts` : proxy TCP qui tient la connexion pendant le réveil, un seul
  wake pour les connexions concurrentes, hibernation après inactivité.
- Repris dans `savepoint/proxy.py` (`_ensure_awake`, `_idle_loop`).

**holdfast** (GGGODLIN)

- `src/keeper.rs` : garder les connexions TCP pendant l'hibernation. Savepoint
  n'utilise pas le worker add-on ; le proxy tient la connexion côté joueur.
- Repris comme idée dans `docs/05-architecture.md`.

**understudy** (VladimirRadev)

- `patches/virtax-0.1.18-merge-past-own-points.patch` : fusion des points
  au-delà de 32 couches. Le correctif est dans virtax 0.1.20.
- Copié dans `patches/`.

**tally** (Ankith-m1006)

- Détection d'inactivité et métriques. Repris dans `ProxyStats` et
  `savepoint/proxy.py`.

**warmfork** (bejenaru1)

- Points chauds épinglés pour des forks rapides. Piste pour la suite : épingler
  le point du monde Minecraft.

**multiverse** (rhedwan)

- Fork qui préserve les connexions TCP. Repris comme idée pour le fork du
  serveur de jeu.
