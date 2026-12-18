#!/usr/bin/env python3
"""Apply a pinned, fail-closed Astra Server source overlay."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from overlay_additions import prepare

def main():
    root = Path(sys.argv[1]).resolve()
    spec = json.loads(Path(__file__).with_name("patches.json").read_text())
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if head != spec["upstream"]:
        raise SystemExit("UPSTREAM_MISMATCH")
    changed = {}
    for name, cfg in spec["files"].items():
        path = root / name
        raw = path.read_bytes()
        digest = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if digest != cfg["blob"]:
            raise SystemExit(f"SOURCE_MISMATCH: {name}")
        content = raw.decode("utf-8")
        for op in cfg["operations"]:
            if content.count(op["old"]) != 1:
                raise SystemExit(f"ANCHOR_MISMATCH: {name}")
            content = content.replace(op["old"], op["new"], 1)
        changed[path] = content.encode("utf-8")
    additions = prepare(root, Path(__file__).resolve().parent, spec.get("additions", {}))
    if set(changed) & set(additions):
        raise SystemExit("ADDITION_COLLISION")
    changed.update(additions)
    for path, data in changed.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print("PATCHED", path.relative_to(root))
if __name__ == "__main__":
    main()
