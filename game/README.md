# The game machine

The Minecraft server runs in an OCI machine on virtax. The easiest image is `itzg/minecraft-server:java21`, which downloads Paper on first boot and reads the environment variables.

**Run it directly**

```sh
vx machine create "$DISK" --name mc --cpus 2 --memory 4G --net "eth0=${NET}" \
  --env EULA=TRUE --env TYPE=PAPER --env VERSION=1.21.8 --env MEMORY=3G \
  --env ONLINE_MODE=FALSE --env ENABLE_RCON=true --env RCON_PASSWORD=savepoint \
  --wait
```

**Or build the pinned image**

```sh
docker build -t registry.example.com/savepoint/mc:1.21.8 game/
docker push registry.example.com/savepoint/mc:1.21.8
```

**Before a capture**

```sh
vx machine exec "$M" -- rcon-cli save-all flush
```

The controller's `world_hash` hashes `/data/world` before and after a move to prove the world did not change.

**Version**

Pin the server and the bots to the same Minecraft version. Mineflayer 4.39.1 supports up to 1.21.11 and 26.1. We use 1.21.8.
