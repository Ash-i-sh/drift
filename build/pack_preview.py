"""Build an offline, portable Windows sprite player, without building or starting Drift.

    python build/pack_preview.py --pack "dist/puffin/Dockside Pip.zip" --check
    python build/pack_preview.py --pack "dist/luffy/Luffy.zip" --out "dist/luffy/Drift-Luffy-Windows.zip"
    python build/pack_preview.py --pack dist/sanji/Sanji.zip --guest dist/luffy/Luffy.zip --guest dist/zoro/Zoro.zip --check

An output ZIP is always checked using its own embedded Python and Qt before publication.
"""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build'))
MODULES = """acts armour art cast cast_routines cast_specials community_sprites core kinds
             motion plays real sprite_clips sprite_stage sprite_adventures sword_stage blade_fx crew_fx
             chef_stage jambe_fx rivals_fx galley_fx rope_race sea_effects resolve_fx treasure_fx
             navigator_stage navigator_guests tempo_fx
             sniper_stage sniper_guests star_fx prank_fx sprite_crossing
             doctor_stage doctor_visits clinic_fx rumble_fx
             fleur_stage fleur_fx petal_fx puppet_fx fleur_guests
             cyborg_stage cyborg_fx cyborg_guests steel_guests steel_bridge cyborg_cues
             brook_stage brook_fx brook_music brook_crossing brook_haunts brook_visits
             jinbe_stage jinbe_crossing jinbe_friends jinbe_crew jinbe_water jinbe_helm
             stories story_portrait suit_fx suit_show suit_views symbols""".split()
START = """Extract the whole folder, then double-click Drift Preview.exe.

The companion hangs from a small notch on the screen with your pointer.
Drag the character, pull the rope down to release it, or tap for a wave.
Play repeats the selected action. Next plays the next one. A busy character
will finish first, then play the most recent request.

Click the title or right-click the character to open the menu. When other
characters are included, choose Switch character to give someone else
the lead. This ends the current scene and clears queued actions.
Size and automatic adventure settings carry over to the next character.

Use the menu to pick an action, drop the character, adjust its size or
turn off automatic adventures. With the notch focused,
Space plays, Right plays the next action and Escape quits. Press 1 or 2 for
actual size or double size. If the character is on the ground, the new size
takes effect on returning to the rope. The × also quits.

For companions with a forecast, choose Preview weather from the action
menu. Selecting a condition plays that scene offline. Rain is the default.

This is an independent preview. It uses only local artwork and temporary
files. It never installs Drift, contacts a server or saves settings.
"""


def runtime_files(py):
    """Narrow subset of bundle.win. No Drift launcher, system integrations or other packs."""
    for p in py.iterdir():
        if p.is_file() and (p.suffix in ('.dll', '.zip', '.pyd') or p.name in ('LICENSE.txt', 'python.exe', 'pythonw.exe')):
            yield p.name, p
    libs = py / 'Lib/site-packages'
    qt = re.compile(r'PySide6/(?:__init__.py|_.*?\.py|Qt(Core|Gui|Widgets|Svg)\.pyd|'
                    r'Qt6(Core|Gui|Widgets|Svg)\.dll|pyside6\.abi3\.dll|'
                    r'plugins/(platforms/q(windows|offscreen)|styles/.*)\.dll|(msvcp|vcruntime|concrt).*dll)')
    for folder in libs.iterdir():
        if not folder.name.lower().startswith(('psutil', 'pyside6', 'shiboken6')):
            continue
        for p in folder.rglob('*'):
            if not p.is_file():
                continue
            rel = p.relative_to(libs).as_posix()
            if '__pycache__' in rel or '/tests/' in rel or p.suffix in ('.pyc', '.pyi', '.h'):
                continue
            if '.dist-info/' in rel:
                if not any(token in rel for token in ('LICENSE', 'COPYING', 'METADATA')):
                    continue
            elif folder.name == 'PySide6' and not qt.fullmatch(rel):
                continue
            yield p.relative_to(py).as_posix(), p


def build(source, output, scratch, guests=()):
    import bundle
    py = (bundle.TOOLS / 'py').resolve()
    if not (py / 'pythonw.exe').is_file():
        raise SystemExit('Point DRIFT_TOOLS at the Drift Windows toolchain folder.')
    launcher = (ROOT / 'build/Launcher.cs').read_text('utf-8-sig')
    if launcher.count('"-B drift.py"') != 1:
        raise ValueError('Unexpected launcher template.')
    cs = scratch / 'Preview.cs'
    cs.write_text(launcher.replace('"-B drift.py"', '"-I -B -X utf8 preview_player.py"')
                  .replace('Drift could not start', 'Drift Preview could not start'), encoding='utf-8')
    csc = next((Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64').glob('v4*/csc.exe'))
    exe = scratch / 'Drift Preview.exe'
    subprocess.run([str(csc), '/nologo', '/target:winexe', '/platform:x64', '/reference:System.Windows.Forms.dll',
                    '/win32icon:app/Drift.ico', '/out:' + str(exe), str(cs)], check=True)
    base = 'Drift Preview/'
    runtime = base + 'runtime/'
    artwork = {base + 'Artwork/' + source.name: source}
    for guest in guests:
        artwork[base + 'Artwork/Guest/' + guest.name] = guest
    with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        z.write(exe, base + exe.name)
        z.writestr(base + 'Start here.txt', START.replace('\n', '\r\n').encode('utf-8-sig'))
        for name, path in artwork.items():
            z.write(path, name, compress_type=zipfile.ZIP_STORED)
        for name, path in bundle.papers():
            z.write(path, base + name)
        z.write('app/Phosphor-license.txt', base + 'Phosphor-license.txt')
        z.write('app/Drift.ico', runtime + 'Drift.ico')
        z.write('build/preview_player.py', runtime + 'preview_player.py')
        z.write('build/preview_crossing.py', runtime + 'preview_crossing.py')
        for name in MODULES:
            z.write('app/' + name + '.py', runtime + name + '.py')
        for name, path in runtime_files(py):
            z.write(path, runtime + name)
        z.writestr(runtime + 'python312._pth', 'python312.zip\n.\nLib/site-packages\nimport site\n')
    with zipfile.ZipFile(output) as z:
        for name, path in artwork.items():
            if z.read(name) != path.read_bytes():
                raise ValueError(f'{path.name} did not survive bundling.')
        z.extractall(scratch / 'test')
    runtime = scratch / 'test' / base / 'runtime'
    check(runtime / 'python.exe', runtime / 'preview_player.py', scratch)


def check(python, player, scratch, *args):
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', PYTHONDONTWRITEBYTECODE='1', USERNAME='DriftPreview')
    for key in ('QT_PLUGIN_PATH', 'QT_QPA_PLATFORM_PLUGIN_PATH', 'PYTHONPATH', 'PYTHONHOME'):
        env.pop(key, None)
    for key in ('APPDATA', 'LOCALAPPDATA', 'HOME', 'USERPROFILE', 'TEMP', 'TMP'):
        env[key] = str(scratch)
    subprocess.run([str(python), '-I', '-B', '-X', 'utf8', str(player), '--check', *args],
                   cwd=player.parent, env=env, check=True, timeout=150)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack', required=True, type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--guest', type=Path, action='append', default=[],
                        help='Add a visitor for crew scenes. Repeat for up to nine distinct visitors.')
    parser.add_argument('--check', action='store_true', help='Check a pack without requiring an output ZIP.')
    args = parser.parse_args()
    if len(args.guest) > 9:
        parser.error('Choose at most nine guest sprite ZIPs.')
    source = args.pack.resolve()
    guests = tuple(path.resolve() for path in args.guest)
    for pack in (source, *guests):
        if not pack.is_file() or pack.suffix.lower() != '.zip' or pack.stat().st_size > 40_000_000:
            parser.error(f'Supply a sprite ZIP up to 40 MB for {pack.name}.')
    if source in guests or len({path.name.casefold() for path in guests}) != len(guests):
        parser.error('Use distinct guest packs with unique filenames, separate from the main pack.')
    output = args.out.resolve() if args.out else None
    if not output and not args.check:
        parser.error('Use --out to build or --check to test only.')
    if output and (output.suffix.lower() != '.zip' or output in (source, *guests)):
        parser.error('Choose a different ZIP as the destination.')
    os.chdir(ROOT)
    work = output.parent if output else ROOT / 'dist/preview-player'
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as temp:
        scratch = Path(temp)
        if output is None:
            check(sys.executable, ROOT / 'build/preview_player.py', scratch, str(source), *map(str, guests))
        else:
            package = scratch / 'preview.zip'
            build(source, package, scratch, guests)
            package.replace(output)
            print(f'Verified {output} ({output.stat().st_size / 1048576:.1f} MiB)')


if __name__ == '__main__':
    main()
