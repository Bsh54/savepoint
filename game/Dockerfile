FROM itzg/minecraft-server:java21

COPY server.properties /server.properties
COPY eula.txt /eula.txt
COPY save.sh /save.sh
COPY bukkit.yml /data/bukkit.yml
RUN chmod +x /save.sh

ENV EULA=TRUE
ENV TYPE=PAPER
ENV VERSION=1.21.8
ENV MEMORY=3G
ENV ONLINE_MODE=FALSE
ENV OVERRIDE_SERVER_PROPERTIES=true
ENV ENABLE_RCON=true
ENV RCON_PASSWORD=savepoint
