#!/bin/sh
set -eu
mkdir -p /run/sshd
for account in lea sam; do
  echo "$account:$(cat /proc/sys/kernel/random/uuid)" | chpasswd
done
rm -f /run/atelier_hostkey /run/atelier_hostkey.pub /run/nas /run/radpid /tmp/registre /etc/atelier/clients.conf /etc/atelier/users
touch /etc/atelier/users /etc/atelier/clients.conf /run/nas
chmod 600 /etc/atelier/users /etc/atelier/clients.conf /run/nas
ssh-keygen -q -t ed25519 -N '' -f /run/atelier_hostkey
printf 'Campus\n' > /tmp/banniere
chmod 666 /tmp/banniere
/usr/sbin/sshd.pam -f /etc/ssh/sshd_lab
exec python3 server.py
