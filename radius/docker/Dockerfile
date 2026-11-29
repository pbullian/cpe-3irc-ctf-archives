FROM alpine:3.22
RUN apk add --no-cache python3 freeradius freeradius-utils openssh-server-pam openssh-client-default sshpass linux-pam
COPY build/overlay/etc/atelier/ /etc/atelier/
COPY build/overlay/etc/ssh/sshd_lab /etc/ssh/sshd_lab
COPY build/overlay/etc/pam.d/sshd /etc/pam.d/sshd
COPY build/overlay/usr/local/bin/ /usr/local/bin/
# Linux routes the entire 127/8 block locally without interface changes.
RUN sed -i 's/192\.0\.2\./127.0.0./g' /etc/atelier/radiusd.conf /etc/ssh/sshd_lab /usr/local/bin/course /usr/local/bin/acct /usr/local/bin/radius-login /usr/local/bin/pc \
    && rm /usr/local/bin/setup \
    && chmod 755 /usr/local/bin/* \
    && adduser -D lea && adduser -D sam
WORKDIR /opt/atelier
COPY docker/entrypoint.sh docker/server.py docker/packets.py docker/index.html docker/ui.js lab.css ./
ENTRYPOINT ["/bin/sh", "entrypoint.sh"]
