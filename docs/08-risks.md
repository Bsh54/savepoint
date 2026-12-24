# Les risques et les parades

**1. Le cluster multi-worker demande un pool partagé.**
Un pool fichier ne marche qu'avec un seul worker. Il faut un pool bucket S3 ou NVMe-oF. Parade : commencer par un bucket S3 (R2 ou autre) pour valider, puis passer en NVMe-oF si le temps le permet. Le bucket est plus lent mais suffisant pour la démo.

**2. Les machines boxd et le noyau.**
Le noyau boxd doit avoir `CONFIG_MAPPING_DIRTY_HELPERS` et 6.17 ou plus. Le 24 décembre, laurci a déployé `-boxd2` avec le correctif. Parade : créer une machine neuve, vérifier `uname -r`, `ls /dev/kvm`, `ls /proc/modules`, puis lancer le script DKMS du Discord.

**3. Minecraft dans une microVM.**
Java 21 et Paper demandent 2 Go de RAM. Le boot à froid prend 10 à 30 s. Parade : capturer un point une fois le serveur prêt, et démarrer les forks depuis ce point. Pour le serveur de base, un boot à froid est acceptable.

**4. Le proxy TCP.**
C'est la pièce la plus délicate. Parade : le proxy est déjà écrit et testé (wake coalescé, hibernation, changement de cible). Tester avec un serveur echo avant Minecraft. Prévoir un timeout de 30 s et des logs clairs.

**5. La connexion du proxy pendant le move.**
La doc dit que la machine garde ses connexions ouvertes. Le code le confirme (`Carry`). Parade : tester tôt sur une busybox, puis avec un bot. Si ça casse, le proxy peut se reconnecter, mais le joueur verrait une coupure.

**6. Les sessions dupliquées dans la copie.**
La copie contient les joueurs connectés à l'original. Parade : bots dédiés à la copie, ou laisser le serveur expulser l'ancienne session. Le dire dans le README.

**7. Le plafond de 64 points.**
Corrigé dans main (fusion passé 32 couches), mais la version 0.1.20 est la première à le contenir. Parade : garder deux ou trois points par monde, supprimer les anciens, vérifier la version.

**8. Le temps.**
8 jours, dont les fêtes. Parade : le plan jour par jour, un critère de sortie par jour, et la vidéo prête le 31 décembre. Le dépôt peut être fait tôt et redéposé.

**9. La démo qui flanche.**
Parade : répéter trois fois, garder les bots et le monde dans un état connu, un script `demo.sh` qui enchaîne les commandes, et une capture d'écran de secours pour les chiffres.

**10. Le formulaire et la vidéo.**
Vidéo de 3 minutes maximum, dépôt public, README à jour. Parade : checklist dans `09-checklist.md`, dépôt test le 31 décembre.
