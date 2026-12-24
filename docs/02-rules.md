# Les règles du hackathon

Source : https://virtax.dev/hackathon/ (page lue le 24 décembre 2026).

**Dates.** Du 21 décembre 2026 au 2 janvier 2027, 23 h 59 CET. Les gagnants sont annoncés le 8 janvier. Il reste environ 9 jours au 24 décembre.

**Prix.** 15 000 $ en cash : 10 000 $, 3 000 $, 2 000 $. Un prix par équipe, payé par virement sous 30 jours après réponse. Les gagnants ont 14 jours pour répondre.

**Équipe.** Seul ou jusqu'à 4 personnes, 18 ans et plus, une seule équipe par personne. Les employés et contractants de boxd peuvent participer mais pas gagner.

**Sujet.** Construire n'importe quoi qui tourne sur virtax : application, ajout, intégration, outil. Les idées de la page viennent de la roadmap, mais tout compte. Le code écrit avant le hackathon est accepté si le README dit ce qui a été fait pendant.

**Livrable.** Un dépôt public avec un README (ce que ça fait, comment le lancer, ce qui est nouveau) et une vidéo de 3 minutes maximum qui montre que ça tourne. Dépôt via https://virtax.dev/hackathon/submit/. On peut redéposer jusqu'à la deadline, le dernier compte.

**Jugement.** L'équipe virtax juge la technologie : ce que l'entrée fait avec virtax, la difficulté du problème, la qualité de la construction. Pas la présentation, pas l'idée business. Ils peuvent demander à voir tourner l'entrée.

**Licence.** Pas de licence nécessaire pendant le hackathon. Un cluster tourne sans clé. Après, gratuit pour particuliers, homelabs, recherche, associations, écoles, gouvernements, et entreprises de moins de 25 personnes et 10 M$ de revenus.

**Droits.** Tu gardes tous les droits sur ce que tu construis, sous la licence que tu veux. En participant, tu les autorises à montrer le nom, la description, les captures et la vidéo dans des posts sur le hackathon.

**Inscription.** Sur le site, avec un contact dont le compte GitHub a mis une étoile au dépôt. Chaque membre doit rejoindre le Discord boxd et le salon #virtax-hackathon. Les bugs et installs vont dans #virtax-bugs.

**Conduite.** Le code de conduite du dépôt virtax s'applique. Droit néerlandais, tribunaux d'Amsterdam.


**Les machines**

La page dit : « Do I need my own server? Yes. virtax needs a Linux server, x86-64 or arm64, with KVM and a kernel of 6.17 or later. One server is enough. » Donc l'hackathon ne fournit pas de machine, et il faut la sienne.

Mais les organisateurs sponsorisent des crédits boxd pour les participants. Hidde, le 23 décembre sur le Discord : « Email your org-id for larger machines to hidde@boxd.sh and receive some credits for the hackathon. (larger machines are nicer and faster to work on with virtax, and we'll happily sponsor our hackathon participants through boxd!) ». Il propose des machines 8 ou 16 vCPU. Laurentiu, le 24 décembre : « If anyone else wants boxd credits let me know ». Hidde le 24 au matin : « To all who emailed me for bigger machines and credits, I'm on it!! »

Melchior a ajouté un bonus optionnel : lier une carte donne 25 EUR, et une recharge jusqu'à 50 EUR est doublée. Ce n'est pas obligatoire si les crédits sont accordés.

Pour Savepoint il faut deux workers pour le move. On demande donc trois machines 16 vCPU : control et ingress sur la première, worker-0, worker-1. Le texte de l'email est dans `infra/boxd-credits-email.md`.

Si les crédits tardent : un serveur dédié ou un VPS avec KVM imbriqué (le VPS Hostinger actuel n'a pas /dev/kvm). Compter 20 à 50 EUR pour la durée du hackathon. La licence virtax est gratuite pendant le hackathon.

**Ce qu'il faut retenir pour nous.** Dépôt public + README + vidéo de 3 minutes. Le jugement est technique. Le dernier dépôt compte. Annonce des gagnants le 8 janvier.
