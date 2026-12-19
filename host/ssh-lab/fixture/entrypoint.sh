#!/bin/sh
set -eu
install -m 0600 /fixture/host /run/astra/host
install -m 0644 /fixture/authorized_keys /run/astra/authorized_keys
/usr/sbin/sshd -t -f /etc/astra-sshd.conf
exec /usr/sbin/sshd -D -e -f /etc/astra-sshd.conf
