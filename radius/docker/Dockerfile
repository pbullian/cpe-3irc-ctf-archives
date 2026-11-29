FROM alpine:3.22 AS base
RUN apk add --no-cache nano iproute2
CMD ["sleep", "infinity"]

FROM base AS pc
RUN apk add --no-cache openssh-client-default

FROM base AS aaa
RUN apk add --no-cache freeradius tcpdump python3
COPY --chmod=755 docker/observer-radius /usr/local/bin/observer-radius
COPY docker/aaa/ /etc/atelier/
RUN chmod 600 /etc/atelier/clients.conf /etc/atelier/users && mkdir -p /var/log/radius

COPY docker/capture-web/ /opt/capture/
CMD ["python3", "/opt/capture/server.py"]

FROM base AS r1
RUN apk add --no-cache freeradius-utils openssh-server-pam linux-pam \
    && adduser -D lea && adduser -D sam
COPY docker/r1/radius.conf docker/r1/shared.secret /etc/r1/
COPY docker/r1/sshd_lab /etc/ssh/sshd_lab
COPY docker/r1/sshd.pam /etc/pam.d/sshd
COPY docker/r1/bin/ /usr/local/bin/
RUN chmod 600 /etc/r1/shared.secret && chmod 755 /usr/local/bin/*
CMD ["/usr/local/bin/start-router"]

FROM alpine:3.22 AS capture
RUN apk add --no-cache socat
USER nobody
CMD ["socat", "TCP4-LISTEN:8080,reuseaddr,fork", "TCP4:aaa:8080"]
