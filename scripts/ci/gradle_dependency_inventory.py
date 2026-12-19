#!/usr/bin/env python3
"""Create a deterministic inventory of Gradle-cached modules and embedded notices."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


LICENSE_MARKERS = (
    "LICENSE",
    "NOTICE",
    "COPYING",
    "COPYRIGHT",
    "DEPENDENCIES",
    "THIRD-PARTY",
)
ARCHIVE_SUFFIXES = {".jar", ".aar", ".zip"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def child_text(parent: ET.Element, wanted: str) -> str | None:
    for child in list(parent):
        if local_name(child.tag) == wanted and child.text:
            return child.text.strip()
    return None


def parse_pom(path: Path) -> dict[str, Any]:
    root = ET.parse(path).getroot()
    licenses_node = next(
        (node for node in list(root) if local_name(node.tag) == "licenses"),
        None,
    )
    licenses: list[dict[str, str | None]] = []
    if licenses_node is not None:
        for node in list(licenses_node):
            if local_name(node.tag) != "license":
                continue
            licenses.append(
                {
                    "name": child_text(node, "name"),
                    "url": child_text(node, "url"),
                    "distribution": child_text(node, "distribution"),
                }
            )
    return {
        "file": path.name,
        "sha256": sha256_file(path),
        "licenses": licenses,
    }


def is_license_notice_path(name: str) -> bool:
    base = name.rsplit("/", 1)[-1].upper()
    return any(base.startswith(marker) for marker in LICENSE_MARKERS) or base in {
        "AL2.0",
        "LGPL2.1",
    }


def archive_license_entries(
    data: bytes, source: str, depth: int = 0
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (OSError, zipfile.BadZipFile):
        return entries

    with archive:
        for info in sorted(archive.infolist(), key=lambda item: item.filename):
            if info.is_dir():
                continue
            if is_license_notice_path(info.filename):
                content = archive.read(info)
                entries.append(
                    {
                        "source": source,
                        "path": info.filename,
                        "bytes": len(content),
                        "sha256": sha256_bytes(content),
                    }
                )
            elif depth == 0 and info.filename.lower().endswith(".jar"):
                nested = archive.read(info)
                entries.extend(
                    archive_license_entries(
                        nested, f"{source}!{info.filename}", depth=1
                    )
                )
    return entries


def module_inventory(version_dir: Path, files_root: Path) -> dict[str, Any]:
    relative = version_dir.relative_to(files_root)
    if len(relative.parts) < 3:
        raise ValueError(f"Unexpected Gradle cache path: {version_dir}")
    group, module, version = relative.parts[:3]
    files = sorted(path for path in version_dir.rglob("*") if path.is_file())
    pom_paths = [path for path in files if path.suffix.lower() == ".pom"]
    pom_records: list[dict[str, Any]] = []
    pom_errors: list[str] = []
    for path in pom_paths:
        try:
            pom_records.append(parse_pom(path))
        except (ET.ParseError, OSError) as exc:
            pom_errors.append(f"{path.name}: {type(exc).__name__}")

    licenses = sorted(
        {
            (item["name"] or "", item["url"] or "", item["distribution"] or "")
            for pom in pom_records
            for item in pom["licenses"]
        }
    )
    artifacts: list[dict[str, Any]] = []
    embedded: list[dict[str, Any]] = []
    for path in files:
        if path.suffix.lower() in {".pom", ".module"}:
            continue
        record: dict[str, Any] = {
            "file": path.name,
            "type": path.suffix.lower().lstrip(".") or "unknown",
            "sha256": sha256_file(path),
            "bytes": path.stat().st_size,
        }
        if path.suffix.lower() in ARCHIVE_SUFFIXES:
            notice_files = archive_license_entries(path.read_bytes(), path.name)
            record["embedded_license_notice_files"] = notice_files
            embedded.extend(notice_files)
        artifacts.append(record)

    if pom_errors:
        license_status = "POM_PARSE_ERROR"
    elif not pom_records:
        license_status = "POM_NOT_FOUND"
    elif not licenses:
        license_status = "POM_HAS_NO_LICENSE_DECLARATION"
    elif any(not pom["licenses"] for pom in pom_records):
        license_status = "PARTIAL_POM_LICENSE_DECLARATION"
    else:
        license_status = "POM_LICENSE_DECLARED"

    return {
        "coordinate": f"{group}:{module}:{version}",
        "license_status": license_status,
        "pom_files": pom_records,
        "licenses": [
            {"name": name or None, "url": url or None, "distribution": dist or None}
            for name, url, dist in licenses
        ],
        "artifacts": artifacts,
        "embedded_license_notice_files": embedded,
        "unresolved_reasons": pom_errors
        or (
            ["No POM metadata found in the Gradle cache."]
            if not pom_records
            else (
                ["POM metadata declares no license."]
                if not licenses
                else []
            )
        ),
    }


def collect_inventory(gradle_home: Path) -> dict[str, Any]:
    files_root = gradle_home / "caches" / "modules-2" / "files-2.1"
    if not files_root.is_dir():
        raise FileNotFoundError(f"Gradle module cache not found: {files_root}")

    versions = sorted(
        path
        for group_dir in files_root.iterdir()
        if group_dir.is_dir()
        for module_dir in group_dir.iterdir()
        if module_dir.is_dir()
        for path in module_dir.iterdir()
        if path.is_dir()
    )
    modules = [module_inventory(path, files_root) for path in versions]
    unresolved = sum(
        1 for module in modules if module["license_status"] != "POM_LICENSE_DECLARED"
    )
    return {
        "schema_version": 1,
        "cache_scope": (
            "Gradle modules-2 cache visible to this isolated CI job; includes "
            "resolved project and plugin modules cached by the build."
        ),
        "module_count": len(modules),
        "modules_with_unresolved_license_metadata": unresolved,
        "modules": modules,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gradle-home", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    inventory = collect_inventory(args.gradle_home)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(inventory, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        "GRADLE_DEPENDENCY_INVENTORY "
        f"modules={inventory['module_count']} "
        f"unresolved_license_metadata={inventory['modules_with_unresolved_license_metadata']}"
    )


if __name__ == "__main__":
    main()
