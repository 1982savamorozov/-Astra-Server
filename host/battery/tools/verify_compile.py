#!/usr/bin/env python3
"""AS-002-BAT-02: isolated Android API 36 compile check; no APK or installation."""
import hashlib
import pathlib
import re
import subprocess
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
GOOGLE = "https://dl.google.com/android/repository/"
MAX_ARCHIVE = 200 * 1024 * 1024

def child(node, name):
    return next((x for x in node if x.tag.rsplit("}", 1)[-1] == name), None)

def required(node, name):
    result = child(node, name)
    if result is None:
        raise ValueError("Missing metadata field: " + name)
    return result

def fetch(url):
    response = urllib.request.urlopen(url, timeout=60)
    final = urllib.parse.urlsplit(response.geturl())
    if final.scheme != "https" or final.hostname != "dl.google.com":
        response.close()
        raise ValueError("Unexpected download destination")
    return response

def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def select_archive(xml):
    root = ET.fromstring(xml)
    packages = [x for x in root.iter()
                if x.tag.rsplit("}", 1)[-1] == "remotePackage"
                and x.get("path") == "platforms;android-36"]
    stable = []
    for package in packages:
        channel = child(package, "channelRef")
        if channel is None or channel.get("ref") == "channel-0":
            stable.append(package)
    if len(stable) != 1:
        raise ValueError("Expected exactly one stable API 36 package")
    archives = required(stable[0], "archives")
    choices = [x for x in archives if x.tag.rsplit("}", 1)[-1] == "archive"
               and child(x, "host-os") is None]
    if len(choices) != 1:
        raise ValueError("Expected one platform-independent archive")
    complete = required(choices[0], "complete")
    name = required(complete, "url").text or ""
    if not re.fullmatch(r"platform-36_r[0-9]+\.zip", name):
        raise ValueError("Unexpected archive filename")
    size = int(required(complete, "size").text)
    checksum = required(complete, "checksum")
    value = (checksum.text or "").strip().lower()
    algorithm = {40: "sha1", 64: "sha256"}.get(len(value))
    declared = checksum.get("type", "").lower().replace("-", "")
    if (algorithm is None or (declared and declared != algorithm)
            or not re.fullmatch(r"[a-f0-9]+", value)):
        raise ValueError("Unsupported checksum")
    if not 0 < size <= MAX_ARCHIVE:
        raise ValueError("Invalid archive size")
    return name, size, algorithm, value

def main():
    with fetch(GOOGLE + "repository2-3.xml") as response:
        metadata = response.read(20 * 1024 * 1024 + 1)
    if len(metadata) > 20 * 1024 * 1024:
        raise ValueError("Metadata too large")
    name, size, algorithm, expected = select_archive(metadata)
    print("SDK_PACKAGE=" + name, flush=True)
    with tempfile.TemporaryDirectory(prefix="astra-battery-compile-") as tmp:
        tmp = pathlib.Path(tmp)
        archive = tmp / "platform.zip"
        digest = hashlib.new(algorithm)
        count = 0
        with fetch(GOOGLE + name) as response, archive.open("wb") as stream:
            for chunk in iter(lambda: response.read(1024 * 1024), b""):
                count += len(chunk)
                if count > size:
                    raise ValueError("Archive exceeds declared size")
                digest.update(chunk)
                stream.write(chunk)
        if count != size or digest.hexdigest() != expected:
            raise ValueError("SDK archive size/checksum mismatch")
        print("SDK_ARCHIVE_VERIFIED", algorithm, expected, count, flush=True)
        print("SDK_ARCHIVE_SHA256=" + sha256_file(archive), flush=True)
        jar = tmp / "android.jar"
        with zipfile.ZipFile(archive) as z:
            members = [x for x in z.infolist()
                       if re.fullmatch(r"[^/]+/android\.jar", x.filename)]
            if len(members) != 1 or not 0 < members[0].file_size <= MAX_ARCHIVE:
                raise ValueError("Unexpected android.jar entry")
            with z.open(members[0]) as src, jar.open("wb") as dst:
                for chunk in iter(lambda: src.read(1024 * 1024), b""):
                    dst.write(chunk)
        print("SDK_JAR_SHA256=" + sha256_file(jar), flush=True)
        source = ROOT / "src/main/java/com/atomgroup/astraserver/battery"
        out = tmp / "classes"
        out.mkdir()
        subprocess.run(["javac", "--release", "8", "-proc:none",
                        "-classpath", str(jar), "-d", str(out),
                        str(source / "BatterySample.java"),
                        str(source / "AndroidBatteryReader.java"),
                        str(ROOT / "tests/BatterySampleTest.java")], check=True)
        print("ANDROID_ADAPTER_COMPILE_PASS", flush=True)
        subprocess.run(["java", "-cp", str(out),
                        "com.atomgroup.astraserver.battery.BatterySampleTest"], check=True)
        print("AS_002_BAT_02_COMPILE_PASS", flush=True)

if __name__ == "__main__":
    main()
