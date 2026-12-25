#!/bin/bash
set -euo pipefail
if [[ $# -ne 3 ]]; then
    echo "Usage: $0 APP_ZIP OUTPUT_DMG arm64|x86_64" >&2
    exit 2
fi
archive="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
output="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
architecture="$3"
manifest_dir="$(cd "$(dirname "$0")" && pwd)"
case "$architecture" in arm64|x86_64) ;; *) exit 2 ;; esac
[[ "$(uname -m)" == "$architecture" ]] || { echo "Use a matching Mac to verify the bundled runtime." >&2; exit 2; }

work="$(mktemp -d)"
staging="$work/volume"
volume="$work/mount"
mkdir "$staging" "$volume"
mounted=false
detach_image() {
    for attempt in 1 2 3 4; do
        if hdiutil detach -quiet "$volume"; then
            mounted=false
            return 0
        fi
        sleep 1
    done
    # macOS indexing can briefly hold the verified read-only volume open.
    hdiutil detach -force "$volume" || return
    mounted=false
}
cleanup() {
    if $mounted; then detach_image || return; fi
    # Ensure this empty mount point can be removed before cleaning the staging tree.
    rmdir "$volume" || return
    rm -rf -- "$work"
}
trap cleanup EXIT

ditto -x -k "$archive" "$staging"
app="$staging/Drift.app"
[[ -x "$app/Contents/MacOS/Drift" ]]
ln -s /Applications "$staging/Applications"
smoke() {
    resources="$app/Contents/Resources"
    python="$resources/python/bin/python3.12"
    lipo "$python" -verify_arch "$architecture"
    version=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$app/Contents/Info.plist")
    (
        cd "$resources"
        export QT_QPA_PLATFORM=cocoa
        export QT_PLUGIN_PATH="$resources/python/lib/python3.12/site-packages/PySide6/Qt/plugins"
        "$python" -I -B -c '
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path.cwd()))
import drift
import updates, stories, prices, ledger
assert prices.table()["models"]
from PySide6.QtWidgets import QApplication
app = QApplication([])
assert updates.channel()[0] == sys.argv[1]
starter = Path("characters/starter.json")
if starter.exists():
    from cast import Character
    from character_library import catalog, install, refresh
    from packs import CAST

    bundled = json.loads(starter.read_bytes())
    manifests = Path(sys.argv[2])
    assert bundled == json.loads((manifests / "starter-characters.json").read_bytes())
    assert {p.parent.name for p in CAST.glob("*/character.json")} == set(bundled)
    assert all(Character(CAST / key).parts is None for key in bundled)
    local = catalog(Path("characters/catalogue.json").read_bytes())
    repo = updates.channel()[1]
    live = refresh(repo)
    crew = set(json.loads((manifests / "crew.json").read_bytes()))
    assert len(crew) == 10
    assert set(local) == set(bundled) | set(json.loads((manifests / "miniatures.json").read_bytes())) | crew
    assert set(live) == set(local)
    assert set(stories.PACKS) | {"iron-man"} | crew == set(local)
    for key in stories.PACKS:
        stories.module(key)
    from PySide6.QtGui import QImage
    from character_library import preview
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for key, row in local.items():
            assert live[key]["digest"] == row["digest"], key
            for kind in (["pixel","real"] if key in bundled else ["real"]):
                data = preview(repo, row, kind, CAST, root, online=False)
                assert data and not QImage.fromData(data).isNull(), key
        total = 0
        for key in ("iron-man", "batman", "moko", "lupe", "superman", *sorted(crew)):
            install(repo, live[key], root)
            actor = Character(root / key)
            assert actor.id == key and actor.parts is not None
            if key in crew:
                assert actor.collection == "One Piece" and actor.parts.motion["idle"] and actor.clips
                assert not actor.parts.raw["frame-01"].isNull()
                total += len(actor.clips)
            elif key == "superman":
                assert actor.parts.motion.get("sky-flight"), key
            elif key in ("moko", "lupe"):
                # One rendered body with its own actions, in place of the poses of a figure.
                assert actor.parts.living and any(k.startswith("act-") for k in actor.parts.motion), key
            elif key not in bundled:
                assert actor.parts.motion.get("collectible"), key
        assert total == 196
    print("Verified", len(bundled), "originals,", len(local)+len(bundled), "previews, 15 live downloads and", total, "crew routines")
print("Drift", sys.argv[1], "loaded from the prepared app bundle")
    ' "$version" "$manifest_dir"
    )
}

smoke
echo "Creating and verifying the disk image"
hdiutil create -quiet -volname "Drift" -fs HFS+ -format UDZO -imagekey zlib-level=4 -srcfolder "$staging" "$output"
hdiutil verify -quiet "$output"
hdiutil attach -quiet -nobrowse -readonly -mountpoint "$volume" "$output"
mounted=true

app="$volume/Drift.app"
[[ "$(readlink "$volume/Applications")" == /Applications ]]
cmp "$staging/Drift.app/Contents/MacOS/Drift" "$app/Contents/MacOS/Drift"
smoke
detach_image
