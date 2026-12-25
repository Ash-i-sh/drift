"""Packs Drift for people to download.

    python build/bundle.py [win] [mac] [browser]        (no names: everything, into dist/)"""
import os,sys,tarfile,zipfile,plistlib,stat,shutil,re,json,subprocess
from pathlib import Path
if not any(Path(a or '.').resolve()==Path(__file__).resolve().parent for a in sys.path):sys.path.insert(0,str(Path(__file__).parent))   # The Python in toolchain/ does not look beside the script by itself.
DIST=Path('dist');TOOLS=Path(os.environ.get('DRIFT_TOOLS','toolchain'));VERSION=json.loads(Path('app/channel.json').read_text('utf-8-sig'))['version']
def code():
    """The app's own files, with the path each gets in the package."""
    for p in sorted(Path('app').iterdir()):
        if p.suffix in ('.py','.wav','.json','.png') and not p.name.startswith('test_') or p.name=='Phosphor-license.txt':yield p.name,p
    selection=Path('build/starter-characters.json')
    starters=None
    if selection.is_file():
        starters=json.loads(selection.read_text('utf-8-sig'))
        if (not isinstance(starters,list) or not 1<=len(starters)<=64
            or not all(isinstance(k,str) and re.fullmatch(r'[a-z0-9-]{1,40}',k) for k in starters)
            or len(set(starters))!=len(starters)
            or not all((Path('characters')/k/'character.json').is_file() for k in starters)):
            raise ValueError('List distinct, known character IDs in build/starter-characters.json.')
        yield 'characters/starter.json',selection
    catalog=Path('characters/catalogue.json')
    if catalog.is_file():
        yield 'characters/catalogue.json',catalog
        # The catalogue pictures ship with the app, so the Characters page shows every card offline.
        data=json.loads(catalog.read_text('utf-8-sig'))
        for row in data.get('bodies',[])+data.get('characters',[])+data.get('companions',[]):
            for shot in (row.get('previews') or {}).values():
                picture=Path('characters')/shot['file']
                if picture.is_file():yield f"characters/{shot['file']}",picture
    for kind in ('themes','characters'):
        for p in sorted(Path(kind).glob('*/**/*')):
            # Each pack's own files, including folders inside it such as a character's rendered parts.
            path=p.relative_to(kind)
            if not p.is_file() or path.parts[0] in ('packs','library'):continue
            if kind=='characters' and starters is not None and path.parts[0] not in starters:continue
            # Originals ship as pixel art; their realistic look is a download.
            if kind=='characters' and len(path.parts)>2 and path.parts[1]=='parts':continue
            yield f'{kind}/{path.as_posix()}',p
def papers():
    for n in ('NOTICE.txt','GPL-3.0-only.txt','LGPL-3.0-only.txt'):yield n,Path('build')/n
def planner(box):
    """The planner of Windows: its window, the two files of Microsoft it needs, and the page."""
    import planner_host
    planner_host.build(box);shutil.copytree('planner/web',Path(box)/'web',ignore=shutil.ignore_patterns('.*','__pycache__'))
    for n in ('LICENSE.txt','NOTICE.txt'):shutil.copy(planner_host.tools()/n,Path(box)/('WebView2-'+n))
def win():
    root=DIST/'stage'/'Drift';shutil.rmtree(root.parent,ignore_errors=True);runtime=root/'runtime';runtime.mkdir(parents=True);py=TOOLS/'py';libs=py/'Lib/site-packages'
    csc=next(Path('C:/Windows/Microsoft.NET/Framework64').glob('v4*/csc.exe'))
    subprocess.run([str(csc),'/nologo','/target:winexe','/platform:x64','/reference:System.Windows.Forms.dll','/win32icon:'+str(Path('app/Drift.ico')),'/out:'+str(root/'Drift.exe'),str(Path('build/Launcher.cs'))],check=True)
    for n,p in papers():shutil.copy(p,root/n)
    for f in py.iterdir():
        if f.is_file() and f.suffix in ('.dll','.zip','.pyd','.exe') or f.name=='LICENSE.txt':shutil.copy(f,runtime)
    for n,p in code():(runtime/n).parent.mkdir(parents=True,exist_ok=True);shutil.copy(p,runtime/n)
    planner(runtime/'planner')
    (runtime/'python312._pth').write_text('python312.zip\n.\nLib/site-packages\nimport site\n')
    for f in libs.rglob('*'):
        if not f.is_file():continue
        n=f.relative_to(libs).as_posix()
        if any(k in n for k in ('__pycache__','/tests/','/test/','/demos/','/examples/','/samples/','/include/','/scripts/')) or n.endswith(('.pyi','.pyc','.h')):continue
        if n.startswith('PySide6/'):
            if 'Multimedia' in n or 'multimedia/' in n or n.startswith(('PySide6/av','PySide6/sw')):continue
            if not re.match(r'PySide6/(?:__init__.py|_.*?\.py|Qt(Core|Gui|Widgets|Svg|WebSockets|Network)\.pyd|Qt6(Core|Gui|Widgets|Svg|DBus|Network|WebSockets)\.dll|pyside6\.abi3\.dll|plugins/(platforms/qwindows|styles/.*|imageformats/.*)\.dll|(msvcp|vcruntime|concrt).*dll)$',n):continue
        elif '.dist-info/' in n:
            if n.startswith(('pyinstaller','altgraph','macholib','pefile','pillow','setuptools','packaging')) or not ('LICENSE' in n or 'METADATA' in n or 'COPYING' in n):continue
        elif not n.startswith(('psutil/','pycaw/','winrt/','comtypes/','typing_extensions.py','shiboken6/','pywin32','win32/','win32com/','pythoncom.py','wmi.py','uiautomation/','screen_brightness_control/')):continue
        to=runtime/f.relative_to(py);to.parent.mkdir(parents=True,exist_ok=True);shutil.copy(f,to)
    shutil.make_archive(str(DIST/'Drift-Windows-x64'),'zip',root.parent,'Drift');shutil.rmtree(root.parent,ignore_errors=True);print('Windows',VERSION)
def mac(arch,label):
    prefix='Drift.app/Contents/'
    with zipfile.ZipFile(DIST/f'Drift-{label}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        def add(path,data,mode=0o644):
            if prefix+path in z.NameToInfo:return
            item=zipfile.ZipInfo(prefix+path);item.create_system=3;item.external_attr=(stat.S_IFREG|mode)<<16;item.compress_type=zipfile.ZIP_DEFLATED;z.writestr(item,data)
        add('Info.plist',plistlib.dumps(dict(CFBundleIconFile='Drift.icns',CFBundleName='Drift',CFBundleDisplayName='Drift',CFBundleIdentifier='local.drift.companion',CFBundleShortVersionString=VERSION,CFBundleVersion=VERSION,CFBundleExecutable='Drift',CFBundlePackageType='APPL',LSUIElement=True,NSHighResolutionCapable=True,LSMinimumSystemVersion='12.0',NSAppleEventsUsageDescription='Control playback in Music and Spotify and display the current song.')))
        add('MacOS/Drift','''#!/bin/sh
set -eu
cd "$(dirname "$0")/../Resources"
export QT_PLUGIN_PATH="$PWD/python/lib/python3.12/site-packages/PySide6/Qt/plugins"
exec ./python/bin/python3.12 -I -B -c 'import sys,os;sys.path.insert(0,os.getcwd());import drift;drift.main()'
''',0o755)
        add('Resources/Drift.icns',Path('build/Drift.icns').read_bytes())
        for n,p in (*papers(),*code()):add('Resources/'+n,p.read_bytes())
        with tarfile.open(TOOLS/f'mac/mac-{arch}.tgz') as tf:
            for m in tf:
                if not m.isfile() or not (m.name.startswith(('python/lib/','python/licenses/')) or m.name=='python/bin/python3.12'):continue
                if any(x in m.name for x in ('/pip/','/pip-','/ensurepip/','/tkinter/','/idlelib/','/tcl8','/tk8','/test/')):continue
                add('Resources/'+m.name,tf.extractfile(m).read(),m.mode)
        for f in sorted((TOOLS/'mac').glob('*.whl')):
            if f.name.startswith('psutil') and ('arm64' in f.name)!=(arch=='aarch64'):continue
            with zipfile.ZipFile(f) as wh:
                for n in wh.namelist():
                    if n.endswith(('/','.pyi')):continue
                    if n.startswith('PySide6/') and not re.match(r'PySide6/(?:__init__\.py|_.*?\.py|libpyside6\.abi3.*|Qt(Core|Gui|Widgets|Svg|Multimedia|WebSockets|Network)\.abi3\.so|Qt/(lib/lib(?:avcodec|avformat|avutil|swresample|swscale)\.\d+\.dylib|plugins/(multimedia/libffmpegmediaplugin|platforms/libqcocoa|styles/libqmacstyle|imageformats/.*)\.dylib|lib/Qt(Core|Gui|Widgets|DBus|Svg|Network|PrintSupport|Multimedia|WebSockets)\.framework/.*))$',n):continue
                    add('Resources/python/lib/python3.12/site-packages/'+n,wh.read(n),0o755 if n.endswith(('.so','.dylib')) or '/Versions/A/Qt' in n else 0o644)
    print(label,VERSION)
def browser():
    with zipfile.ZipFile(DIST/'Drift-Browser.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(Path('extension').iterdir()):
            if p.is_file():z.write(p,'Drift-Browser/'+p.name)
    print('Browser extension')
if __name__=='__main__':
    want=sys.argv[1:] or ['win','mac','browser'];DIST.mkdir(exist_ok=True)
    if 'win' in want:win()
    if 'mac' in want:mac('aarch64','Apple-Silicon');mac('x86_64','Intel')
    if 'browser' in want:browser()
