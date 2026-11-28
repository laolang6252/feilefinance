"""Build a protocol-1 FPK with unpadded manifest keys for the V1.0.2 reader."""
import argparse
import gzip
import hashlib
import io
import json
import re
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME = (
    "server/business.js", "server/runtime.json", "server/server.js",
    "server/supervisor.js", "server/updater.js", "ui/config",
    "ui/images/icon_64.png", "ui/images/icon_256.png", "www/app.js",
    "www/icon.png", "www/index.html", "www/style.css",
)
SCRIPTS = (
    "config_callback", "config_init", "install_callback", "install_init",
    "main", "uninstall_callback", "uninstall_init", "upgrade_callback",
    "upgrade_init",
)


def add(archive, name, data, mode=0o644):
    entry = tarfile.TarInfo(name)
    entry.mode = mode
    entry.size = len(data)
    archive.addfile(entry, io.BytesIO(data))


def build(out_dir):
    manifest = (ROOT / "manifest").read_text(encoding="utf-8")
    keys = {}
    for line in manifest.splitlines():
        if line.strip():
            key, value = (part.strip() for part in line.split("=", 1))
            if key in keys:
                raise ValueError(f"Duplicate manifest key {key}")
            keys[key] = value
    version = keys["version"]
    marker = json.loads((ROOT / "app/server/runtime.json").read_bytes())
    if (keys["appname"] != "feilefinance"
            or not re.fullmatch(r"[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}", version)
            or marker != {"protocol": 1, "version": version}):
        raise ValueError("Package and runtime metadata disagree")

    payload = io.BytesIO()
    with gzip.GzipFile(fileobj=payload, mode="wb", mtime=0) as compressed, \
            tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as inner:
        for name in RUNTIME:
            add(inner, name, (ROOT / "app" / name).read_bytes())
    app = payload.getvalue()
    keys["checksum"] = hashlib.md5(app).hexdigest()
    packed_manifest = ("\n".join(f"{key}={value}" for key, value in keys.items()) + "\n").encode()
    out_dir.mkdir(parents=True, exist_ok=True)
    fpk = out_dir / f"feilefinance-{version}.fpk"
    with fpk.open("wb") as stream, gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as compressed, \
            tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as outer:
        add(outer, "app.tgz", app)
        for name in ("cmd", "config"):
            entry = tarfile.TarInfo(name)
            entry.type = tarfile.DIRTYPE
            entry.mode = 0o755
            outer.addfile(entry)
        for name in SCRIPTS:
            script = (ROOT / "cmd" / name).read_bytes().replace(b"\r\n", b"\n")
            add(outer, f"cmd/{name}", script, 0o755)
        for name in ("config/privilege", "config/resource", "ICON.PNG", "ICON_256.PNG"):
            add(outer, name, (ROOT / name).read_bytes())
        add(outer, "manifest", packed_manifest)
    digest = hashlib.sha256(fpk.read_bytes()).hexdigest()
    fpk.with_suffix(".fpk.sha256").write_text(f"{digest}  {fpk.name}\n", encoding="ascii")
    print(fpk)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist")
    build(parser.parse_args().out_dir)
