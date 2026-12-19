#!/bin/sh
set -eu
mkdir -p /run/sshd /run/astra
ssh-keygen -q -t ed25519 -N '' -f /run/astra/host
chmod 0600 /run/astra/host
chmod 0644 /run/astra/host.pub
/usr/sbin/sshd -t -f /etc/astra/sshd_config
exec /usr/sbin/sshd -D -e -f /etc/astra/sshd_config
