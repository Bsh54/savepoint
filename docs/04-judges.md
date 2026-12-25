# Les juges et leur doctrine

Les juges sont l'équipe virtax, les gens qui ont écrit le code.

- **Hidde Kehrer** (hiddekehrer) : cofondateur, écrit sur les sandboxes, la souveraineté, les agents. C'est lui qui a lancé le hackathon sur le Discord et qui distribue les crédits boxd.
- **Michiel Voortman** : cofondateur, écrit le manifeste « Billions of Machines » et les guides (boxd 101, une machine par tâche, environnements RL, swarms d'agents).
- **Laurentiu Ciobanu** (laurci) : cofondateur, le deep dive technique. Il a écrit « Every clone wakes up confused », « A secret the machine never has », « My kernel snitches », « fork(), but for somebody else's process ».

**Ce qu'ils valorisent, d'après leur blog (50 posts) et leur README**

- La vitesse mesurée sur notre cluster R2 : fork 26,5 s, réveil 2,9 à 4,6 s, move tenu immobile 145 ms avec cinq bots, zéro déconnexion. Les chiffres publiés par virtax (capture 0,118 s, fork 0,27 s, réveil 0,09 s, move 31 ms médian) correspondent à un pool local plus rapide.
- Les quatre primitives : machine, disque, réseau, point.
- Le « built to be built on » : ce qui rend la plateforme utilisable par d'autres.
- Les charges réelles : jobs CI, sandboxes IA, serveurs de jeu.
- L'honnêteté sur les limites : ils écrivent ce qui ne marche pas encore.
- Les agents : machines persistantes, desktop computer-use, RL, swarms, secrets, runners CI chauds.

**Le vocabulaire à reprendre.** point, fork, worker, ingress, port, hibernate, wake, live move, held still, primitives, zero compromise, built to be built on.

**Ce qu'ils disent du jugement.** « We build infrastructure, so we look at what you built on virtax and how it works under the hood. The prizes go to the engineering. A polished pitch or presentation are nice to have, but won't dramatically change the result. »

**Ce que ça implique pour la vidéo.** Montrer le truc tourner, les chiffres à l'écran, le code derrière. Pas de slides. Trois minutes. Un enregistrement d'écran suffit.
