#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, io, json, re, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

PROJECT_SCOPES={"product_runtime","product_compile","test"}
REVIEW={"POM_PARSE_ERROR","PARTIAL_POM_LICENSE_DECLARATION","EMBEDDED_LICENSE_REVIEW_REQUIRED","LICENSE_REVIEW_REQUIRED"}
MANUAL={
 "com.google.guava:listenablefuture:1.0":{"spdx":"Apache-2.0","source":"https://github.com/google/guava/blob/master/LICENSE","basis":"Google Guava upstream project license; artifact POM omits license metadata."},
 "org.hamcrest:hamcrest-core:1.3":{"spdx":"BSD-3-Clause","source":"https://github.com/hamcrest/JavaHamcrest/blob/master/LICENSE","basis":"JavaHamcrest upstream project license; artifact POM omits license metadata."},
}
def sha(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def file_sha(p:Path)->str:return sha(p.read_bytes())
def lname(tag:str)->str:return tag.rsplit("}",1)[-1]
def child(parent:ET.Element,name:str):
 for n in list(parent):
  if lname(n.tag)==name and n.text:return n.text.strip()
 return None
def parse_lockfile(path:Path|None)->dict[str,list[str]]:
 out={}
 if path is None:return out
 if not path.is_file():raise FileNotFoundError(path)
 for raw in path.read_text(encoding="utf-8").splitlines():
  line=raw.strip()
  if not line or line.startswith("#") or "=" not in line:continue
  coord,cfg=line.split("=",1)
  if coord!="empty":out[coord]=sorted(x.strip() for x in cfg.split(",") if x.strip())
 return out
def scopes_for(configs:list[str])->list[str]:
 if not configs:return ["unlocked_cache_or_plugin"]
 scopes=[]
 if any("RuntimeClasspath" in c and "Test" not in c and "AndroidTest" not in c for c in configs):scopes.append("product_runtime")
 if any("Test" in c or c.lower().startswith("test") for c in configs):scopes.append("test")
 if any("CompileClasspath" in c and "Test" not in c and "AndroidTest" not in c for c in configs):scopes.append("product_compile")
 known=("RuntimeClasspath","CompileClasspath","Test")
 if not scopes or any(not any(k in c for k in known) for c in configs):scopes.append("build_tooling_or_other")
 return sorted(set(scopes))
def detect_spdx(data:bytes)->str|None:
 t=data[:250000].decode("utf-8",errors="ignore")
 m=re.search(r"SPDX-License-Identifier\s*:\s*([A-Za-z0-9.+-]+)",t,re.I)
 if m:return m.group(1)
 x=t.lower()
 if "apache license" in x and "version 2.0" in x:return "Apache-2.0"
 if "permission is hereby granted, free of charge" in x:return "MIT"
 if "permission to use, copy, modify, and/or distribute" in x:return "ISC"
 if "neither the name of" in x and "nor the names of its contributors" in x:return "BSD-3-Clause"
 if "redistribution and use in source and binary forms" in x:return "BSD-2-Clause"
 if "mozilla public license" in x and "2.0" in x:return "MPL-2.0"
 if "eclipse public license" in x and "2.0" in x:return "EPL-2.0"
 if "eclipse public license" in x and "1.0" in x:return "EPL-1.0"
 if "gnu lesser general public license" in x and "2.1" in x:return "LGPL-2.1-only"
 if "gnu lesser general public license" in x and "3" in x:return "LGPL-3.0-only"
 if "gnu general public license" in x and "version 3" in x:return "GPL-3.0-only"
 if "gnu general public license" in x and "version 2" in x:return "GPL-2.0-only"
 return None
def license_path(name:str)->bool:
 b=name.rsplit("/",1)[-1].upper()
 return any(b.startswith(x) for x in ("LICENSE","NOTICE","COPYING","COPYRIGHT","DEPENDENCIES","THIRD-PARTY")) or b in {"AL2.0","LGPL2.1"}
def archive_entries(data:bytes,source:str,depth:int=0)->list[dict[str,Any]]:
 out=[]
 try:z=zipfile.ZipFile(io.BytesIO(data))
 except (OSError,zipfile.BadZipFile):return out
 with z:
  for i in sorted(z.infolist(),key=lambda x:x.filename):
   if i.is_dir():continue
   if license_path(i.filename):
    b=z.read(i);out.append({"source":source,"path":i.filename,"bytes":len(b),"sha256":sha(b),"detected_spdx":detect_spdx(b)})
   elif depth==0 and i.filename.lower().endswith(".jar"):
    out.extend(archive_entries(z.read(i),source+"!"+i.filename,1))
 return out
def inventory_module(vdir:Path,root:Path,locks:dict[str,list[str]])->dict[str,Any]:
 rel=vdir.relative_to(root)
 if len(rel.parts)<3:raise ValueError(f"Unexpected cache path: {vdir}")
 group,module,version=rel.parts[:3];coord=f"{group}:{module}:{version}"
 cfgs=locks.get(coord,[]);scopes=scopes_for(cfgs)
 files=sorted(p for p in vdir.rglob("*") if p.is_file())
 poms=[];errors=[]
 for p in (x for x in files if x.suffix.lower()==".pom"):
  try:
   node=ET.parse(p).getroot()
   ln=next((x for x in list(node) if lname(x.tag)=="licenses"),None)
   licenses=[]
   if ln is not None:
    for x in list(ln):
     if lname(x.tag)=="license":licenses.append({"name":child(x,"name"),"url":child(x,"url"),"distribution":child(x,"distribution")})
   poms.append({"file":p.name,"sha256":file_sha(p),"licenses":licenses})
  except (ET.ParseError,OSError) as e:errors.append(f"{p.name}: {type(e).__name__}")
 lic=sorted({(x["name"] or "",x["url"] or "",x["distribution"] or "") for pom in poms for x in pom["licenses"]})
 artifacts=[];embedded=[]
 for p in files:
  if p.suffix.lower() in {".pom",".module"}:continue
  rec={"file":p.name,"type":p.suffix.lower().lstrip(".") or "unknown","sha256":file_sha(p),"bytes":p.stat().st_size}
  if p.suffix.lower() in {".jar",".aar",".zip"}:
   rec["embedded_license_notice_files"]=archive_entries(p.read_bytes(),p.name);embedded.extend(rec["embedded_license_notice_files"])
  artifacts.append(rec)
 manual=MANUAL.get(coord)
 detected=sorted({x["detected_spdx"] for x in embedded if x["detected_spdx"]})
 if errors:status="POM_PARSE_ERROR"
 elif lic:status="POM_LICENSE_DECLARED" if all(x["licenses"] for x in poms) else "PARTIAL_POM_LICENSE_DECLARATION"
 elif manual:status="MANUALLY_CORROBORATED_LICENSE"
 elif not artifacts:status="METADATA_ONLY_NO_DISTRIBUTED_ARTIFACT"
 elif detected:status="EMBEDDED_LICENSE_IDENTIFIED"
 elif embedded:status="EMBEDDED_LICENSE_REVIEW_REQUIRED"
 else:status="LICENSE_REVIEW_REQUIRED"
 licenses=[{"name":n or None,"url":u or None,"distribution":d or None} for n,u,d in lic]
 if manual:licenses.append({"name":manual["spdx"],"url":manual["source"],"distribution":"manual-upstream-corroboration"})
 elif not licenses:licenses.extend({"name":x,"url":None,"distribution":"embedded-license-file"} for x in detected)
 reasons=list(errors)
 if not lic and not manual and not detected and artifacts and not errors:reasons.append("No POM license declaration or identifiable embedded license text.")
 if embedded and not detected and not lic and not manual and not errors:reasons.append("Embedded LICENSE/NOTICE exists but identifier was not recognized.")
 return {"coordinate":coord,"configurations":cfgs,"scopes":scopes,"license_status":status,"pom_files":poms,"licenses":licenses,"manual_license_evidence":manual,"artifacts":artifacts,"embedded_license_notice_files":embedded,"unresolved_reasons":reasons}
def collect_inventory(home:Path,lockfile:Path|None=None)->dict[str,Any]:
 root=home/"caches/modules-2/files-2.1"
 if not root.is_dir():raise FileNotFoundError(root)
 locks=parse_lockfile(lockfile)
 versions=sorted(p for g in root.iterdir() if g.is_dir() for m in g.iterdir() if m.is_dir() for p in m.iterdir() if p.is_dir())
 modules=[inventory_module(p,root,locks) for p in versions]
 project=[m for m in modules if PROJECT_SCOPES.intersection(m["scopes"])]
 tooling=[m for m in modules if "build_tooling_or_other" in m["scopes"] or "unlocked_cache_or_plugin" in m["scopes"]]
 needs=lambda m:m["license_status"] in REVIEW
 return {"schema_version":2,"cache_scope":"Isolated Gradle modules-2 cache; includes project and build/plugin artifacts.",
  "lockfile":{"path":str(lockfile),"sha256":file_sha(lockfile)} if lockfile else None,
  "module_count":len(modules),"project_dependency_module_count":len(project),
  "project_modules_requiring_license_review":sum(needs(m) for m in project),
  "tooling_module_count":len(tooling),"tooling_modules_requiring_license_review":sum(needs(m) for m in tooling),
  "manual_license_overrides_applied":sorted(m["coordinate"] for m in modules if m["license_status"]=="MANUALLY_CORROBORATED_LICENSE"),
  "modules":modules}
def main():
 p=argparse.ArgumentParser();p.add_argument("--gradle-home",type=Path,required=True);p.add_argument("--lockfile",type=Path);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 result=collect_inventory(a.gradle_home,a.lockfile);a.output.parent.mkdir(parents=True,exist_ok=True)
 a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
 print(f"GRADLE_DEPENDENCY_INVENTORY modules={result['module_count']} project={result['project_dependency_module_count']} project_license_review={result['project_modules_requiring_license_review']} tooling_license_review={result['tooling_modules_requiring_license_review']}")
if __name__=="__main__":main()
