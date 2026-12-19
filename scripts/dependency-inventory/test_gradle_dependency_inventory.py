#!/usr/bin/env python3
from __future__ import annotations
import hashlib,sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gradle_dependency_inventory import collect_inventory

class InventoryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.home=Path(self.tmp.name);self.cache=self.home/"caches/modules-2/files-2.1"
  self.lock=Path(self.tmp.name)/"gradle.lockfile"
 def module(self,group,artifact,version="1.0"):
  p=self.cache/group/artifact/version/"key";p.mkdir(parents=True);return p
 def lockline(self,coord,cfg):
  self.lock.write_text(f"{coord}={cfg}\n",encoding="utf-8")
 def test_pom_and_embedded_license_hash(self):
  p=self.module("com.example","sample")
  (p/"sample-1.0.pom").write_text('<project><licenses><license><name>Apache-2.0</name></license></licenses></project>')
  with zipfile.ZipFile(p/"sample.jar","w") as z:z.writestr("META-INF/LICENSE","Apache License Version 2.0")
  self.lockline("com.example:sample:1.0","debugRuntimeClasspath")
  m=collect_inventory(self.home,self.lock)["modules"][0]
  self.assertEqual(m["license_status"],"POM_LICENSE_DECLARED")
  self.assertIn("product_runtime",m["scopes"])
  self.assertEqual(m["embedded_license_notice_files"][0]["sha256"],hashlib.sha256(b"Apache License Version 2.0").hexdigest())
 def test_manual_guava_license_and_test_scope(self):
  p=self.module("com.google.guava","listenablefuture")
  (p/"listenablefuture-1.0.pom").write_text("<project/>");(p/"listenablefuture.jar").write_bytes(b"synthetic")
  self.lockline("com.google.guava:listenablefuture:1.0","debugRuntimeClasspath,debugUnitTestRuntimeClasspath")
  m=collect_inventory(self.home,self.lock)["modules"][0]
  self.assertEqual(m["license_status"],"MANUALLY_CORROBORATED_LICENSE")
  self.assertEqual(m["licenses"][0]["name"],"Apache-2.0")
  self.assertEqual(set(m["scopes"]),{"product_runtime","test"})
 def test_embedded_license_without_pom_declaration(self):
  p=self.module("com.example","embedded")
  (p/"embedded.pom").write_text("<project/>")
  with zipfile.ZipFile(p/"embedded.jar","w") as z:z.writestr("META-INF/LICENSE","Apache License Version 2.0")
  self.lockline("com.example:embedded:1.0","releaseRuntimeClasspath")
  m=collect_inventory(self.home,self.lock)["modules"][0]
  self.assertEqual(m["license_status"],"EMBEDDED_LICENSE_IDENTIFIED")
  self.assertEqual(m["licenses"][0]["name"],"Apache-2.0")
 def test_unknown_locked_artifact_stays_open(self):
  p=self.module("com.example","unknown");(p/"unknown.jar").write_bytes(b"opaque")
  self.lockline("com.example:unknown:1.0","debugRuntimeClasspath")
  d=collect_inventory(self.home,self.lock);m=d["modules"][0]
  self.assertEqual(m["license_status"],"LICENSE_REVIEW_REQUIRED")
  self.assertEqual(d["project_modules_requiring_license_review"],1)
if __name__=="__main__":unittest.main()
