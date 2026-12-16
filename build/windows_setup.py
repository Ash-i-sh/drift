"""Build the per-user Setup EXE from the Windows release ZIP, without rebuilding Drift."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
SETUP = "Drift-Setup-x64.exe"


def build(compiler, test_root=None):
    package = DIST / "Drift-Windows-x64.zip"
    channel = json.loads((ROOT / "app/channel.json").read_text("utf-8-sig"))
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    checksums = DIST / "SHA256SUMS.txt"
    if checksums.exists():
        rows = checksums.read_text("utf-8-sig").splitlines()
        if f"{digest}  {package.name}" not in rows:
            raise ValueError("Windows ZIP does not match the release checksums")
    with ZipFile(package) as z:
        roots = set()
        for name in z.namelist():
            parts = name.rstrip("/").split("/")
            if (parts[0] != "Drift" or set(parts) & {"", ".", "..", "DriftData"}
                    or ":" in name or "\\" in name or len(name) > 120):
                raise ValueError(f"Invalid package entry {name}")
            if len(parts) > 1:
                roots.add(parts[1])
        if roots != {"runtime", "Drift.exe", "GPL-3.0-only.txt", "LGPL-3.0-only.txt", "NOTICE.txt"}:
            raise ValueError("Update the installer file list before changing the ZIP layout")
        if json.loads(z.read("Drift/runtime/channel.json")) != channel:
            raise ValueError("ZIP channel differs from app/channel.json")
        for exe in ("Drift/Drift.exe", "Drift/runtime/pythonw.exe"):
            if z.read(exe)[:2] != b"MZ":
                raise ValueError(f"Missing executable {exe}")
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    out = DIST / "setup-test" if test_root else DIST
    out.mkdir(exist_ok=True)
    engine = out / "InstallerFiles.exe"
    output = out / SETUP
    subprocess.run([csc, "/nologo", "/optimize+", "/platform:x64", "/out:" + str(engine),
                    "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll",
                    ROOT / "build/InstallerFiles.cs"], check=True)
    defines = dict(VERSION=channel["version"], PACKAGE=package, SHA=digest, ENGINE=engine, OUTPUT=output)
    if test_root:
        defines["TESTROOT"] = test_root.resolve()
    subprocess.run([compiler, "/V2", *(f"/D{k}={v}" for k, v in defines.items()),
                    ROOT / "build/windows_setup.nsi"], check=True)
    print(output.name, output.stat().st_size, hashlib.sha256(output.read_bytes()).hexdigest())
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--makensis", default=shutil.which("makensis") or "makensis.exe")
    args = parser.parse_args()
    build(args.makensis)
