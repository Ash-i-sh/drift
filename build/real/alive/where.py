"""Where everything is. Nothing in this kit has a fixed path, so it works wherever the project lies."""
import os, shutil, sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
ROOT = KIT.parents[2]
APP = ROOT / 'app'
CHARACTERS = ROOT / 'characters'
WORK = Path(os.environ.get('DRIFT_WORK', ROOT / 'dist/alive'))      # renders, films and finished folders; not in git


def fonts():
    """Qt draws text without a window only when it knows a folder with fonts. Windows has one."""
    folder = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    if sys.platform == 'win32' and folder.is_dir(): os.environ.setdefault('QT_QPA_FONTDIR', str(folder))


def blender():
    """The Blender program: the BLENDER variable first, then the usual places."""
    if said := os.environ.get('BLENDER'): return said
    if found := shutil.which('blender'): return found
    places = [Path(os.environ[k]) / v for k, v in (('LOCALAPPDATA', 'Programs/Blender'), ('ProgramFiles', 'Blender Foundation')) if k in os.environ]
    for place in places:
        if found := sorted(place.glob('*/blender.exe')): return str(found[-1])
    mac = Path('/Applications/Blender.app/Contents/MacOS/Blender')
    if mac.is_file(): return str(mac)
    raise SystemExit('Blender was not found. Install it from blender.org, or set BLENDER to the full path of the program.')


def ffmpeg():
    if found := shutil.which('ffmpeg'): return found
    raise SystemExit('ffmpeg was not found. It is only needed for the film: install it from ffmpeg.org and put it on the PATH.')
