"""Validate the packaged runtime with a temporary profile after MakeAppx unpack."""
import json
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

package = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(package / "runtime"))

import drift
import native
import updates
from PySide6.QtWidgets import QApplication

assert updates.store_managed()
assert updates.home() is None
assert native.autostart() is None
root = ET.parse(package / "AppxManifest.xml").getroot()
identity = root.find("{http://schemas.microsoft.com/appx/manifest/foundation/windows10}Identity")
assert identity.get("Version") == updates.channel()[0] + ".0"
assert identity.get("ProcessorArchitecture") == "x64"
app = QApplication([])
native.foreground = lambda notice: ((0,0,0,0), "", False, 0, False)
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / "preview.json"
    path.write_text(json.dumps(dict(character="None", pet=False, season="Off", media=False, hover=False,
        hotkey=False, claude=False, themeSync=False, downloads=False, system=False)), encoding="utf-8")
    hub = drift.Hub(app, path)
    hub.pulse.stop()
    assert hub.updater.managed
    requested = []
    hub.job = lambda kind, fn: requested.append(kind)
    hub.updater.check(True)
    assert "update" not in requested
    hub.settings("About")
    assert hub.pref
    hub.cleanup()
print("MSIX manifest, runtime and Store update behavior validated.")
