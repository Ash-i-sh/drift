"""End-to-end Windows Setup test. Use real registration only on a disposable Actions VM."""
import argparse
import configparser
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import winreg
import zipfile

sys.path[:0] = ["build", "app"]
import updates
from windows_setup import DIST, ROOT, build

KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Drift"


def check(ok, message):
    if not ok:
        raise AssertionError(message)
    print("OK", message, flush=True)


def test(compiler, production):
    if production and (os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise SystemExit("Production installation is restricted to a fresh GitHub-hosted Windows runner")
    with tempfile.TemporaryDirectory(prefix="Drift-QA-") as folder:
        root = Path(folder)
        setup = build(compiler, None if production else root)
        local = Path(os.environ["LOCALAPPDATA"]) if production else root / "Local App Data"
        link = (Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs" if production else root) / "Drift.lnk"
        target = local / "Programs/Drift"
        package = DIST / "Drift-Windows-x64.zip"
        version = updates.channel()[0]
        def registration(field):
            if production:
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
                        return winreg.QueryValueEx(key, field)[0]
                except FileNotFoundError:
                    return None
            ini = configparser.ConfigParser(interpolation=None)
            ini.read(root / "test.ini")
            return ini.get("Uninstall", field, fallback=None)

        def install(path=None, success=True):
            if production:
                print("Install target", path or registration("InstallLocation") or target, flush=True)
            command = f'"{setup}" /S' + (f' /D={path}' if path else '')
            code = subprocess.run(command, timeout=90).returncode
            check((code == 0) == success, f"Setup exit code {code}, expected success={success}")

        def remove(path):
            subprocess.run([path / "Uninstall.exe", "/S"], check=True, timeout=40)
            for _ in range(150):
                if not registration("InstallLocation") and not link.exists() and not (path / "Drift.install").exists():
                    break
                time.sleep(.1)
            check(not link.exists() and not registration("InstallLocation"), "Unregistered and removed the shortcut")
            check(not (path / "Drift.exe").exists() and not (path / "runtime").exists(), "App removed")

        check(not target.exists() and not registration("InstallLocation") and not link.exists(), "Fresh environment")
        other = root / "Unrelated files"
        other.mkdir()
        note = other / "notes.txt"
        note.write_text("untouched")
        install(other, False)
        check(list(other.iterdir()) == [note] and note.read_text() == "untouched", "Unrelated directory refused")
        install()
        check(registration("InstallLocation") == str(target) and link.is_file(), "Default location and shortcut")
        check(registration("DisplayVersion") == version, "Registered release version")
        check(registration("UninstallString") == f'"{target / "Uninstall.exe"}"', "Quoted uninstaller path")
        with zipfile.ZipFile(package) as z:
            for name in z.namelist():
                if not name.endswith("/") and z.read(name) != (target.parent / name).read_bytes():
                    raise AssertionError(name)
            check(True, "All installed files match the published ZIP byte for byte")
            z.extractall(root / "incoming")
        python = target / "runtime/python.exe"
        subprocess.run([python, "-B", "-c", "import sys, updates, drift, stories, prices, ledger; from PySide6 import QtCore; "
                        "assert prices.table()['models']; "
                        "assert all(stories.module(k) for k in stories.PACKS); "
                        "assert str(updates.home())==sys.argv[1] and updates.package()==sys.argv[2]",
                        target, package.name], check=True)
        check(True, "Installed runtime starts, loads Qt and picks the correct in-place update")
        prefs = target / "runtime/DriftData/preferences.json"
        prefs.parent.mkdir()
        prefs.write_text("keep")
        personal = target / "notes.txt"
        personal.write_text("personal")
        with subprocess.Popen([python, "-B", "-c", "import time; time.sleep(120)"]) as running:
            try:
                time.sleep(.6)
                install(success=False)
                check(running.poll() is None and python.is_file(), "Running installation left intact")
            finally:
                running.terminate()
        install()
        check(prefs.read_text() == "keep" and personal.read_text() == "personal", "Reinstall preserves data")
        stage = root / "incoming/Drift"
        channel = stage / "runtime/channel.json"
        meta = json.loads(channel.read_text("utf-8-sig"))
        major, minor, patch = version.split(".")
        meta["version"] = f"{major}.{minor}.{int(patch)+1}"
        channel.write_text(json.dumps(meta))
        check(updates.swap(stage, target), "In-place update with a simulated next release")
        if production:
            check(registration("DisplayVersion") == meta["version"], "Installed Apps version refreshed")
        install(success=False)
        check((target / "runtime/channel.json").read_bytes() == channel.read_bytes(), "Downgrade refused")
        check(prefs.read_text() == "keep" and personal.read_text() == "personal", "Update preserves data")
        remove(target)
        check((target / "DriftData/preferences.json").read_text() == "keep" and
              personal.read_text() == "personal", "Uninstall leaves personal files and fallback data")
        custom = root / "Custom app folder"
        install(custom)
        install()
        check(Path(registration("InstallLocation")).samefile(custom) and (custom / "Drift.exe").is_file(),
              "Custom location remembered")
        remove(custom)
        check(not custom.exists(), "Clean uninstall of a default set of files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--makensis", default="makensis.exe")
    parser.add_argument("--production", action="store_true")
    args = parser.parse_args()
    test(args.makensis, args.production)
