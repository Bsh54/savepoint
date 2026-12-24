# Email pour les crédits boxd

À envoyer à hidde@boxd.sh depuis shadrakbsh@gmail.com.

**Objet :** virtax holiday hackathon: boxd credits and machines for Savepoint

**Corps :**

Hi Hidde,

I am entering the virtax holiday hackathon solo, with a project called Savepoint: game servers on virtax that can be moved, forked and put to sleep without kicking a player.

I need a small cluster with two workers to demonstrate live migration with players connected. Could I get hackathon credits for three machines (16 vCPU each), and a bare-metal or nested-KVM machine if that is possible?

My boxd org id is: org-76eaeb10-2979-5d14-bc68-cec7a2dc919f

Thanks,
Shadrak Bessanh
github.com/Bsh54

**Notes**

- Org-id : org-76eaeb10-2979-5d14-bc68-cec7a2dc919f (nom : Shadrak's default org).
- Demander 3 machines 16 vCPU : control, worker-0, worker-1. L'ingress peut vivre sur le control.
- Vérifier le noyau : `uname -r` doit être 6.18.0-boxd2 ou plus, et `/dev/kvm` doit exister.
- Le 24 décembre, laurci a dit que le noyau -boxd2 a `CONFIG_MAPPING_DIRTY_HELPERS`. Créer une machine neuve.
