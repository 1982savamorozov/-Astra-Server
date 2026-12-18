#!/bin/sh
set -eu
if [ "$#" -ne 1 ] || [ "${SSH_ORIGINAL_COMMAND-}" != astra-status-v1 ]; then
    printf '%s\n' denied >> /home/astra/receipt
    exit 126
fi
case "$1" in
    good|stdout|stderr|invalid|exit|timeout) ;;
    *) exit 126 ;;
esac
printf '%s\n' "$1" >> /home/astra/receipt
case "$1" in
    good) exec /usr/bin/python3 -I /opt/astra/status_snapshot.py debian ;;
    stdout) head -c 2048 /dev/zero | tr '\000' x ;;
    stderr) printf 'unexpected\n' >&2; printf '{}\n' ;;
    invalid) printf 'not-json\n' ;;
    exit) exit 42 ;;
    timeout) exec /bin/sleep 20 ;;
esac
