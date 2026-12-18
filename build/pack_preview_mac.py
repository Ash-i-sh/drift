"""Build a standalone macOS player from the same Python runtime as Drift.

Run build/bundle.py mac first. Then use this file with --runtime pointing
to the corresponding Drift ZIP, --pack for the lead and --guest per visitor.
"""
import argparse
from pathlib import Path
import plistlib
import stat
import zipfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bundle import papers
from pack_preview import MODULES, START


LAUNCHER = b'''#!/bin/sh
set -eu
cd "$(dirname "$0")/../Resources"
export QT_PLUGIN_PATH="$PWD/python/lib/python3.12/site-packages/PySide6/Qt/plugins"
exec ./python/bin/python3.12 -I -B -c 'import sys,os;sys.path.insert(0,os.path.abspath("runtime"));import preview_player;sys.exit(preview_player.main())' "$@"
'''


def assemble(runtime, output, lead, visitors):
    packs = [lead, *visitors]
    if len(packs)>10 or len({f.name.casefold() for f in packs})!=len(packs):
        raise ValueError('Choose one lead and up to nine distinct visitors.')
    if any(f.suffix.lower()!='.zip' or not 0 < f.stat().st_size <= 40_000_000 for f in packs):
        raise ValueError('Choose individual sprite ZIPs up to 40 MB.')
    prefix = 'Drift Preview.app/Contents/'
    resources = prefix + 'Resources/'
    source = 'Drift.app/Contents/Resources/'
    with zipfile.ZipFile(runtime) as parent, zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for item in parent.infolist():
            if not item.filename.startswith(source+'python/'):
                continue
            data = parent.read(item)
            item.filename = resources + item.filename[len(source):]
            z.writestr(item,data)
        if resources+'python/bin/python3.12' not in z.namelist():
            raise ValueError('Missing macOS runtime.')
        manifest = dict(CFBundleName='Drift Preview',CFBundleExecutable='Preview',
                        CFBundleIdentifier='local.drift.companion.preview',
                        CFBundleShortVersionString='1.0.0',CFBundleVersion='1',
                        CFBundleIconFile='Drift.icns',CFBundlePackageType='APPL',
                        LSUIElement=True,NSHighResolutionCapable=True,LSMinimumSystemVersion='12.0')
        z.writestr(prefix+'Info.plist',plistlib.dumps(manifest))
        exe = zipfile.ZipInfo(prefix+'MacOS/Preview')
        exe.create_system=3
        exe.external_attr=(stat.S_IFREG|0o755)<<16
        z.writestr(exe,LAUNCHER)
        z.write('build/Drift.icns',resources+'Drift.icns')
        z.write('app/Drift.ico',resources+'runtime/Drift.ico')
        for module in MODULES:
            z.write('app/'+module+'.py',resources+'runtime/'+module+'.py')
        for script in ('preview_player.py','preview_crossing.py'):
            z.write('build/'+script,resources+'runtime/'+script)
        z.write(lead,resources+'Artwork/'+lead.name,compress_type=zipfile.ZIP_STORED)
        for f in visitors:
            z.write(f,resources+'Artwork/Guest/'+f.name,compress_type=zipfile.ZIP_STORED)
        for name,path in papers():
            z.write(path,resources+name)
        z.write('app/Phosphor-license.txt',resources+'Phosphor-license.txt')
        z.writestr('Start here.txt',START.replace('Drift Preview.exe','Drift Preview.app').replace('on Windows','on macOS'))
    with zipfile.ZipFile(output) as z:
        assert not z.testzip()
        for f in packs:
            key=resources+'Artwork/'+('' if f==lead else 'Guest/')+f.name
            assert z.read(key)==f.read_bytes()
    print('Verified',output)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('runtime','pack','out'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--guest',action='append',type=Path,default=[])
    args=cli.parse_args()
    assemble(args.runtime,args.out,args.pack,args.guest)

