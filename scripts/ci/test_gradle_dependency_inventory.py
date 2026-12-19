#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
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
        self.module_dir = (
            self.home
            / "caches"
            / "modules-2"
            / "files-2.1"
            / "com.example"
            / "sample"
            / "1.0"
            / "cache-key"
        )
        self.module_dir.mkdir(parents=True)

    def test_reads_pom_license_and_embedded_notice_hashes(self) -> None:
        pom = self.module_dir / "sample-1.0.pom"
        pom.write_text(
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

        inventory = collect_inventory(self.home)
        module = inventory["modules"][0]
        self.assertEqual(inventory["module_count"], 1)
        self.assertEqual(module["coordinate"], "com.example:sample:1.0")
        self.assertEqual(module["license_status"], "POM_LICENSE_DECLARED")
        self.assertEqual(module["licenses"][0]["name"], "Apache-2.0")
        self.assertEqual(
            {item["path"] for item in module["embedded_license_notice_files"]},
            {"META-INF/LICENSE.txt", "META-INF/NOTICE"},
        )
        license_bytes = b"Apache License text"
        self.assertEqual(
            next(
                item["sha256"]
                for item in module["embedded_license_notice_files"]
                if item["path"] == "META-INF/LICENSE.txt"
            ),
            hashlib.sha256(license_bytes).hexdigest(),
        )

    def test_reports_missing_pom_license_as_unresolved(self) -> None:
        (self.module_dir / "sample-1.0.pom").write_text(
            "<project><modelVersion>4.0.0</modelVersion></project>",
            encoding="utf-8",
        )
        inventory = collect_inventory(self.home)
        module = inventory["modules"][0]
        self.assertEqual(module["license_status"], "POM_HAS_NO_LICENSE_DECLARATION")
        self.assertTrue(module["unresolved_reasons"])

    def test_reports_missing_pom(self) -> None:
        (self.module_dir / "sample-1.0.module").write_text("{}", encoding="utf-8")
        inventory = collect_inventory(self.home)
        self.assertEqual(inventory["modules"][0]["license_status"], "POM_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
