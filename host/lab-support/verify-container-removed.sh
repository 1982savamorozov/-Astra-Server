#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 && "$1" =~ ^[a-zA-Z0-9][a-zA-Z0-9_.-]*$ ]] || exit 2
name="$1"
if ! names="$(timeout 10s docker container ls --all --format '{{.Names}}')"; then
    echo CONTAINER_LIST_UNAVAILABLE >&2
    exit 1
fi
while IFS= read -r actual; do
    if [[ "$actual" == "$name" ]]; then
        echo CONTAINER_STILL_PRESENT >&2
        exit 1
    fi
done <<< "$names"
