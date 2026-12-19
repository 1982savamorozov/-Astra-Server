#!/usr/bin/env python3
"""Create a deterministic inventory of Gradle-cached modules and embedded notices.

Maven POM parent licenses are resolved from the same Gradle cache and their
source POM hashes are retained. Missing parent metadata stays unresolved.
"""

from __future__ import annotations

import argparse
import copy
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
RESOLVED_LICENSE_STATUSES = {
    "POM_LICENSE_DECLARED",
    "POM_LICENSE_INHERITED",
    "POM_LICENSE_RESOLVED_MIXED",
}
MAX_PARENT_DEPTH = 16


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


def coordinate_for_version_dir(version_dir: Path, files_root: Path) -> str:
    relative = version_dir.relative_to(files_root)
    if len(relative.parts) < 3:
        raise ValueError(f"Unexpected Gradle cache path: {version_dir}")
    group, module, version = relative.parts[:3]
    return f"{group}:{module}:{version}"


def parse_pom(path: Path, coordinate: str) -> dict[str, Any]:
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
            license_record = {
                "name": child_text(node, "name"),
                "url": child_text(node, "url"),
                "distribution": child_text(node, "distribution"),
            }
            if license_record["name"] or license_record["url"]:
                licenses.append(license_record)

    parent_node = next(
        (node for node in list(root) if local_name(node.tag) == "parent"),
        None,
    )
    parent_coordinate = None
    if parent_node is not None:
        group = child_text(parent_node, "groupId")
        artifact = child_text(parent_node, "artifactId")
        version = child_text(parent_node, "version")
        if group and artifact and version:
            parent_coordinate = f"{group}:{artifact}:{version}"

    return {
        "coordinate": coordinate,
        "file": path.name,
        "sha256": sha256_file(path),
        "parent_coordinate": parent_coordinate,
        "licenses": licenses,
    }


def build_pom_index(
    versions: list[Path], files_root: Path
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, list[str]]]:
    index: dict[str, list[dict[str, Any]]] = {}
    errors: dict[str, list[str]] = {}
    for version_dir in versions:
        coordinate = coordinate_for_version_dir(version_dir, files_root)
        for path in sorted(version_dir.rglob("*.pom")):
            try:
                record = parse_pom(path, coordinate)
            except (ET.ParseError, OSError) as exc:
                errors.setdefault(coordinate, []).append(
                    f"{path.name}: {type(exc).__name__}"
                )
            else:
                index.setdefault(coordinate, []).append(record)

    for records in index.values():
        records.sort(key=lambda item: (item["sha256"], item["file"]))
    return index, errors


def _license_key(licenses: list[dict[str, str | None]]) -> tuple[tuple[str, str, str], ...]:
    return tuple(
        sorted(
            (
                item.get("name") or "",
                item.get("url") or "",
                item.get("distribution") or "",
            )
            for item in licenses
        )
    )


def resolve_pom_licenses(
    record: dict[str, Any],
    pom_index: dict[str, list[dict[str, Any]]],
    pom_errors: dict[str, list[str]],
    seen: frozenset[str] = frozenset(),
    depth: int = 0,
) -> tuple[list[dict[str, str | None]], dict[str, Any] | None, str | None]:
    coordinate = record["coordinate"]
    if record["licenses"]:
        return (
            record["licenses"],
            {
                "type": "declared",
                "coordinate": coordinate,
                "pom_file": record["file"],
                "pom_sha256": record["sha256"],
            },
            None,
        )

    parent = record.get("parent_coordinate")
    if not parent:
        return [], None, "POM metadata declares no license and has no parent POM."
    if parent in seen or parent == coordinate:
        return [], None, f"Maven POM parent cycle detected at {parent}."
    if depth >= MAX_PARENT_DEPTH:
        return [], None, f"Maven POM parent chain exceeds {MAX_PARENT_DEPTH} levels."

    candidates = pom_index.get(parent, [])
    if not candidates:
        detail = "; ".join(pom_errors.get(parent, []))
        suffix = f" ({detail})" if detail else ""
        return [], None, f"Parent POM not found or unreadable in Gradle cache: {parent}{suffix}"

    resolved: list[
        tuple[list[dict[str, str | None]], dict[str, Any] | None]
    ] = []
    candidate_errors: list[str] = []
    next_seen = seen | {coordinate}
    for candidate in candidates:
        licenses, source, error = resolve_pom_licenses(
            candidate, pom_index, pom_errors, next_seen, depth + 1
        )
        if error or not licenses or source is None:
            candidate_errors.append(error or f"Parent POM has no effective license: {parent}")
        else:
            resolved.append((licenses, source))

    if candidate_errors:
        return (
            [],
            None,
            f"Parent POM candidates for {parent} are incomplete or ambiguous: "
            + " | ".join(sorted(set(candidate_errors))),
        )

    license_sets = {_license_key(licenses) for licenses, _ in resolved}
    if len(license_sets) != 1:
        return [], None, f"Conflicting effective licenses in cached parent POMs: {parent}"

    inherited_licenses, parent_source = resolved[0]
    return (
        inherited_licenses,
        {
            "type": "inherited",
            "coordinate": parent,
            "pom_file": next(
                item["file"] for item in candidates
                if item["sha256"] == next(
                    source["pom_sha256"] for _, source in resolved
                    if source is not None and source["coordinate"] == parent
                )
            ) if parent_source.get("coordinate") == parent else parent_source.get("pom_file"),
            "via": parent_source,
        },
        None,
    )


TEXT_NOTICE_SUFFIXES = {
    "",
    ".TXT",
    ".MD",
    ".HTML",
    ".HTM",
    ".RST",
    ".ADOC",
    ".XML",
    ".RTF",
    ".PROPERTIES",
    ".JSON",
    ".YAML",
    ".YML",
    ".LESSER",
    ".MIT",
    ".BSD",
    ".GPL",
    ".LGPL",
    ".APACHE",
    ".MPL",
    ".EPL",
    ".CDDL",
}


def is_license_notice_path(name: str) -> bool:
    base = name.rsplit("/", 1)[-1].upper()
    if base in {"AL2.0", "LGPL2.1"}:
        return True
    if Path(base).suffix not in TEXT_NOTICE_SUFFIXES:
        return False
    return any(base.startswith(marker) for marker in LICENSE_MARKERS)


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


def module_inventory(
    version_dir: Path,
    files_root: Path,
    pom_index: dict[str, list[dict[str, Any]]],
    pom_errors_index: dict[str, list[str]],
) -> dict[str, Any]:
    coordinate = coordinate_for_version_dir(version_dir, files_root)
    files = sorted(path for path in version_dir.rglob("*") if path.is_file())
    pom_records = copy.deepcopy(pom_index.get(coordinate, []))
    pom_errors = list(pom_errors_index.get(coordinate, []))

    for record in pom_records:
        effective, source, error = resolve_pom_licenses(
            record, pom_index, pom_errors_index
        )
        record["effective_licenses"] = effective
        record["license_source"] = source
        if error:
            record["license_resolution_error"] = error

    effective_licenses = sorted(
        {
            (
                item.get("name") or "",
                item.get("url") or "",
                item.get("distribution") or "",
            )
            for pom in pom_records
            for item in pom["effective_licenses"]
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

    resolved_records = [
        bool(record["effective_licenses"]) for record in pom_records
    ]
    if pom_errors:
        license_status = "POM_PARSE_ERROR"
    elif not pom_records:
        license_status = "POM_NOT_FOUND"
    elif all(resolved_records):
        source_types = {
            record["license_source"]["type"]
            for record in pom_records
            if record["license_source"] is not None
        }
        if source_types == {"declared"}:
            license_status = "POM_LICENSE_DECLARED"
        elif source_types == {"inherited"}:
            license_status = "POM_LICENSE_INHERITED"
        else:
            license_status = "POM_LICENSE_RESOLVED_MIXED"
    elif any(resolved_records):
        license_status = "PARTIAL_POM_LICENSE_RESOLUTION"
    else:
        license_status = "POM_HAS_NO_LICENSE_DECLARATION"

    unresolved_reasons = list(pom_errors)
    unresolved_reasons.extend(
        record["license_resolution_error"]
        for record in pom_records
        if not record["effective_licenses"] and record.get("license_resolution_error")
    )
    if not pom_records and not pom_errors:
        unresolved_reasons.append("No POM metadata found in the Gradle cache.")

    return {
        "coordinate": coordinate,
        "license_status": license_status,
        "pom_files": pom_records,
        "licenses": [
            {"name": name or None, "url": url or None, "distribution": dist or None}
            for name, url, dist in effective_licenses
        ],
        "artifacts": artifacts,
        "embedded_license_notice_files": embedded,
        "unresolved_reasons": sorted(set(unresolved_reasons)),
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
    pom_index, pom_errors = build_pom_index(versions, files_root)
    modules = [
        module_inventory(path, files_root, pom_index, pom_errors)
        for path in versions
    ]
    unresolved = sum(
        1 for module in modules
        if module["license_status"] not in RESOLVED_LICENSE_STATUSES
    )
    return {
        "schema_version": 2,
        "cache_scope": (
            "Gradle modules-2 cache visible to this isolated CI job; includes "
            "resolved project and plugin modules cached by the build. POM parent "
            "licenses are inherited only from parent POMs present in this cache."
        ),
        "license_resolution_policy": (
            "Direct POM licenses take precedence; otherwise Maven parent POM "
            "licenses are followed recursively with hashes and provenance. "
            "Missing, conflicting, cyclic or unreadable parents remain unresolved."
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
