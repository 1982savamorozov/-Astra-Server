#!/usr/bin/env bash
set -euo pipefail
lab="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
cat > "$work/docker" <<'MOCK'
#!/usr/bin/env bash
[[ "$*" == "container ls --all --format {{.Names}}" ]] || exit 97
case "$ASTRA_TEST_MODE" in
    absent) printf '%s\n' astra-fixture-other ;;
    present) printf '%s\n' astra-fixture astra-fixture-other ;;
    unavailable) exit 125 ;;
    *) exit 98 ;;
esac
MOCK
chmod 0700 "$work/docker"
export PATH="$work:$PATH"
ASTRA_TEST_MODE=absent bash "$lab/verify-container-removed.sh" astra-fixture
for mode in present unavailable; do
    if ASTRA_TEST_MODE="$mode" bash "$lab/verify-container-removed.sh" astra-fixture; then
        echo "CLEANUP_FALSE_PASS mode=$mode" >&2
        exit 1
    fi
done
echo FIXTURE_CLEANUP_TEST_PASS checks=3
