#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gradle_dependency_inventory import collect_inventory


class GradleDependencyInventoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.files_root = self.home / "caches" / "modules-2" / "files-2.1"
        self.module_dir = self.module_path("com.example", "sample", "1.0")
        self.module_dir.mkdir(parents=True)

    def module_path(self, group: str, module: str, version: str, cache_key: str = "cache-key") -> Path:
        return self.files_root / group / module / version / cache_key

    def write_pom(self, directory: Path, filename: str, content: str) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        (directory / filename).write_text(content, encoding="utf-8")

    def test_reads_pom_license_and_embedded_notice_hashes(self) -> None:
        (self.module_dir / "sample-1.0.pom").write_text(
            """<project xmlns="http://maven.apache.org/POM/4.0.0">
              <licenses><license><name>Apache-2.0</name>
              <url>https://www.apache.org/licenses/LICENSE-2.0</url>
              <distribution>repo</distribution></license></licenses>
            </project>""",
            encoding="utf-8",
        )
        jar = self.module_dir / "sample-1.0.jar"
        with zipfile.ZipFile(jar, "w") as archive:
            archive.writestr("META-INF/LICENSE.txt", "Apache License text")
            archive.writestr("META-INF/NOTICE", "Third-party notice")
            archive.writestr("sample/Sample.class", b"\xca\xfe\xba\xbe")
            archive.writestr("org/bouncycastle/LICENSE.class", b"\xca\xfe\xba\xbe")
            archive.writestr("org/bouncycastle/asn1/x509/NoticeReference.class", b"\xca\xfe\xba\xbe")
            archive.writestr("META-INF/AL2.0", "Apache License text")
            archive.writestr("META-INF/LGPL2.1", "LGPL License text")

        inventory = collect_inventory(self.home)
        module = next(item for item in inventory["modules"] if item["coordinate"] == "com.example:sample:1.0")
        self.assertEqual(inventory["module_count"], 1)
        self.assertEqual(module["license_status"], "POM_LICENSE_DECLARED")
        self.assertEqual(module["licenses"][0]["name"], "Apache-2.0")
        self.assertEqual(
            {item["path"] for item in module["embedded_license_notice_files"]},
            {"META-INF/LICENSE.txt", "META-INF/NOTICE", "META-INF/AL2.0", "META-INF/LGPL2.1"},
        )
        self.assertEqual(
            next(item["sha256"] for item in module["embedded_license_notice_files"] if item["path"] == "META-INF/LICENSE.txt"),
            hashlib.sha256(b"Apache License text").hexdigest(),
        )

    def test_inherits_license_from_cached_parent_pom(self) -> None:
        parent = self.module_path("com.example", "sample-parent", "1.0")
        self.write_pom(
            parent,
            "sample-parent-1.0.pom",
            """<project xmlns="http://maven.apache.org/POM/4.0.0">
              <groupId>com.example</groupId><artifactId>sample-parent</artifactId>
              <version>1.0</version>
              <licenses><license><name>Apache License 2.0</name>
              <url>https://www.apache.org/licenses/LICENSE-2.0</url></license></licenses>
            </project>""",
        )
        self.write_pom(
            self.module_dir,
            "sample-1.0.pom",
            """<project xmlns="http://maven.apache.org/POM/4.0.0">
              <modelVersion>4.0.0</modelVersion>
              <parent><groupId>com.example</groupId><artifactId>sample-parent</artifactId>
              <version>1.0</version></parent>
              <artifactId>sample</artifactId><version>1.0</version>
            </project>""",
        )

        inventory = collect_inventory(self.home)
        child = next(item for item in inventory["modules"] if item["coordinate"] == "com.example:sample:1.0")
        self.assertEqual(child["license_status"], "POM_LICENSE_INHERITED")
        self.assertEqual(child["licenses"][0]["name"], "Apache License 2.0")
        source = child["pom_files"][0]["license_source"]
        self.assertEqual(source["type"], "inherited")
        self.assertEqual(source["coordinate"], "com.example:sample-parent:1.0")
        self.assertEqual(source["via"]["type"], "declared")
        self.assertEqual(len(source["via"]["pom_sha256"]), 64)

    def test_resolves_parent_chain_recursively(self) -> None:
        grandparent = self.module_path("com.example", "root-parent", "1.0")
        parent = self.module_path("com.example", "middle-parent", "1.0")
        self.write_pom(
            grandparent,
            "root-parent-1.0.pom",
            """<project><groupId>com.example</groupId><artifactId>root-parent</artifactId>
              <version>1.0</version><licenses><license><name>BSD-3-Clause</name>
              <url>https://opensource.org/licenses/BSD-3-Clause</url></license></licenses></project>""",
        )
        self.write_pom(
            parent,
            "middle-parent-1.0.pom",
            """<project><parent><groupId>com.example</groupId><artifactId>root-parent</artifactId>
              <version>1.0</version></parent><groupId>com.example</groupId>
              <artifactId>middle-parent</artifactId><version>1.0</version></project>""",
        )
        self.write_pom(
            self.module_dir,
            "sample-1.0.pom",
            """<project><parent><groupId>com.example</groupId><artifactId>middle-parent</artifactId>
              <version>1.0</version></parent><artifactId>sample</artifactId><version>1.0</version></project>""",
        )

        inventory = collect_inventory(self.home)
        child = next(item for item in inventory["modules"] if item["coordinate"] == "com.example:sample:1.0")
        self.assertEqual(child["license_status"], "POM_LICENSE_INHERITED")
        self.assertEqual(child["licenses"][0]["name"], "BSD-3-Clause")
        self.assertEqual(
            child["pom_files"][0]["license_source"]["coordinate"],
            "com.example:middle-parent:1.0",
        )
        self.assertEqual(
            child["pom_files"][0]["license_source"]["via"]["coordinate"],
            "com.example:root-parent:1.0",
        )

    def test_reports_missing_pom_license_as_unresolved(self) -> None:
        (self.module_dir / "sample-1.0.pom").write_text(
            "<project><modelVersion>4.0.0</modelVersion></project>",
            encoding="utf-8",
        )
        inventory = collect_inventory(self.home)
        module = next(item for item in inventory["modules"] if item["coordinate"] == "com.example:sample:1.0")
        self.assertEqual(module["license_status"], "POM_HAS_NO_LICENSE_DECLARATION")
        self.assertTrue(module["unresolved_reasons"])

    def test_reports_missing_parent_as_unresolved(self) -> None:
        self.write_pom(
            self.module_dir,
            "sample-1.0.pom",
            """<project><parent><groupId>com.example</groupId><artifactId>missing-parent</artifactId>
              <version>1.0</version></parent><artifactId>sample</artifactId><version>1.0</version></project>""",
        )
        inventory = collect_inventory(self.home)
        module = next(item for item in inventory["modules"] if item["coordinate"] == "com.example:sample:1.0")
        self.assertEqual(module["license_status"], "POM_HAS_NO_LICENSE_DECLARATION")
        self.assertIn("Parent POM not found", module["unresolved_reasons"][0])

    def test_reports_missing_pom(self) -> None:
        (self.module_dir / "sample-1.0.module").write_text("{}", encoding="utf-8")
        inventory = collect_inventory(self.home)
        module = next(item for item in inventory["modules"] if item["coordinate"] == "com.example:sample:1.0")
        self.assertEqual(module["license_status"], "POM_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
