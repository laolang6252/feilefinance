"""Verify package contents, executable modes, and the actual V1.0.2 reader."""
import hashlib
import io
import json
import pathlib
import subprocess
import tarfile
import tempfile

root = pathlib.Path(__file__).resolve().parent
version = json.loads((root / "app/server/runtime.json").read_bytes())["version"]
fpk = root / "dist" / f"feilefinance-{version}.fpk"
digest = hashlib.sha256(fpk.read_bytes()).hexdigest()
assert fpk.with_suffix(".fpk.sha256").read_text().split()[0] == digest
with tarfile.open(fpk) as outer:
    manifest = dict(line.split("=", 1) for line in outer.extractfile("manifest").read().decode().splitlines())
    payload = outer.extractfile("app.tgz").read()
    assert manifest["appname"] == "feilefinance" and manifest["version"] == version
    assert manifest["checksum"] == hashlib.md5(payload).hexdigest()
    for image in ("ICON.PNG", "ICON_256.PNG"):
        assert outer.extractfile(image).read().startswith(b"\x89PNG\r\n\x1a\n")
    for script in (root / "cmd").iterdir():
        assert outer.getmember(f"cmd/{script.name}").mode == 0o755
    with tarfile.open(fileobj=io.BytesIO(payload)) as inner:
        assert json.loads(inner.extractfile("server/runtime.json").read())["version"] == version

inspect = """
const fs = require('node:fs');
const [file, digest, version] = process.argv.slice(1);
const bytes = fs.readFileSync(file);
require('./app/server/updater').inspect(bytes, {size: bytes.length, digest, version});
"""
subprocess.run(["node", "-e", inspect, str(fpk), digest, version], cwd=root, check=True)
print("PASS FPK structure, executable modes, icons, SHA-256, and runtime reader")


# Emulate fnpack's padded keys and CRLF using the same payload.
with tempfile.TemporaryDirectory() as tmp:
    padded = pathlib.Path(tmp) / "padded.fpk"
    with tarfile.open(fpk) as source, tarfile.open(padded, "w:gz", format=tarfile.USTAR_FORMAT) as target:
        for member in source:
            content = source.extractfile(member) if member.isfile() else None
            if member.name == "manifest":
                data = ("\r\n".join(f" {key:<22}= {value} " for key, value in manifest.items()) + "\r\n").encode()
                member.size = len(data)
                content = io.BytesIO(data)
            target.addfile(member, content)
    sha = hashlib.sha256(padded.read_bytes()).hexdigest()
    subprocess.run(["node", "-e", inspect, str(padded), sha, version], cwd=root, check=True)
print("PASS padded manifest keys and CRLF")
