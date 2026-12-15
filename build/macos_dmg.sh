#!/bin/bash
set -euo pipefail
if [[ $# -ne 3 ]]; then
    echo "Usage: $0 APP_ZIP OUTPUT_DMG arm64|x86_64" >&2
    exit 2
fi
archive="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
output="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
architecture="$3"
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
import updates
from PySide6.QtWidgets import QApplication
app = QApplication([])
assert updates.channel()[0] == sys.argv[1]
starter = Path("characters/starter.json")
if starter.exists():
    from cast import Character
    from character_library import catalog, install, refresh
    from packs import CAST

    bundled = json.loads(starter.read_bytes())
    assert len(bundled) == 16
    assert {p.parent.name for p in CAST.glob("*/character.json")} == set(bundled)
    assert all(Character(CAST / key).parts is not None for key in bundled)

    local = catalog(Path("characters/library.json").read_bytes())
    repo = updates.channel()[1]
    live = refresh(repo)
    assert len(local) == 56
    assert {key for key, item in local.items() if item["collection"] == "Pixel originals"} == {
        key + "-pixel" for key in bundled
    }
    refreshed = (
        "batman", "c-3po", "chandler-bing", "darth-vader", "iron-man",
        "princess-leia", "rachel-green", "spider-man", "yoda",
    )
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for key in (*refreshed, "moko-pixel"):
            assert live[key]["digest"] == local[key]["digest"], key
            install(repo, live[key], root)
            actor = Character(root / key)
            assert actor.id == key
            if key == "moko-pixel":
                assert actor.parts is None and actor.collection == "Pixel originals"
            else:
                assert actor.version >= 3 and actor.parts.motion.get("idle"), key
    print("Verified 16 rendered originals and downloaded and loaded 10 live optional packs")
print("Drift", sys.argv[1], "loaded from the prepared app bundle")
    ' "$version"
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
