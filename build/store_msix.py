"""Build an unsigned Store MSIX using the runtime from a matching Windows ZIP."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bundle import code, VERSION

ROOT = Path(__file__).resolve().parent.parent
NS = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
UAP3 = UAP + "/3"
RESCAP = "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"


def configure_manifest(output, name, publisher, publisher_display, display):
    for prefix, uri in (("", NS), ("uap", UAP), ("uap3", UAP3), ("rescap", RESCAP)):
        ET.register_namespace(prefix, uri)
    tree = ET.parse(ROOT / "build/AppxManifest.xml")
    root = tree.getroot()
    version = VERSION.split(".")
    if len(version) != 3 or not all(p.isdigit() and int(p) <= 65535 for p in version):
        raise ValueError("Use a three-part release version")
    root.find(f"{{{NS}}}Identity").attrib.update(
        Name=name, Publisher=publisher, Version=VERSION + ".0"
    )
    root.find(f".//{{{NS}}}PublisherDisplayName").text = publisher_display
    root.find(f".//{{{NS}}}DisplayName").text = display
    root.find(f".//{{{UAP}}}VisualElements").set("DisplayName", display)
    tree.write(output, encoding="utf-8", xml_declaration=True)


def extract_runtime(archive, destination):
    with zipfile.ZipFile(archive) as bundle:
        channel = json.loads(bundle.read("Drift/runtime/channel.json"))
        if channel["version"] != VERSION:
            raise ValueError(f"Windows ZIP must match source version {VERSION}")
        for entry in bundle.infolist():
            path = PurePosixPath(entry.filename)
            if (path.is_absolute() or not path.parts or path.parts[0] != "Drift" or
                    any(p == ".." or ":" in p or "\\" in p for p in path.parts)):
                raise ValueError(f"Unexpected path in Windows ZIP: {entry.filename}")
            relative = path.parts[1:]
            if not relative:
                continue
            target = destination.joinpath(*relative)
            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(entry) as source, target.open("wb") as dest:
                    shutil.copyfileobj(source, dest, 1024 * 1024)
    for name in ("Drift.exe", "runtime/pythonw.exe"):
        if not (destination / name).is_file():
            raise ValueError(f"Missing launcher file: {name}")


def main():
    os.chdir(ROOT)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("runtime_zip", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--makeappx", default="MakeAppx.exe")
    cli.add_argument("--preview", action="store_true")
    cli.add_argument("--identity-name")
    cli.add_argument("--publisher")
    cli.add_argument("--publisher-display-name")
    cli.add_argument("--display-name")
    options = cli.parse_args()
    identity = (options.identity_name, options.publisher, options.publisher_display_name, options.display_name)
    if options.preview:
        if any(identity):
            cli.error("--preview uses a separate test identity")
        identity = ("Drift.DesktopCompanion.Preview", "CN=Drift Preview", "Drift Preview", "Drift Preview")
    elif not all(identity):
        cli.error("Supply all four values from Partner Center, or use --preview")
    output = options.output.resolve()
    if output.suffix.lower() != ".msix" or output.exists():
        cli.error("Choose a new .msix output path")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="drift-msix-") as tmp:
        staging = Path(tmp) / "package"
        staging.mkdir()
        extract_runtime(options.runtime_zip, staging)
        for name, path in code():
            target = staging / "runtime" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
        (staging / "runtime" / "store-managed").touch()
        shutil.copytree(ROOT / "build/msix-assets", staging / "Assets")
        configure_manifest(staging / "AppxManifest.xml", *identity)
        subprocess.run([options.makeappx, "pack", "/d", str(staging), "/p", str(output)], check=True)
    print(f"Built {'preview ' if options.preview else ''}MSIX {output}")


if __name__ == "__main__":
    main()
