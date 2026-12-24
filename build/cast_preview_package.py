"""Build local artifacts under new paths. No tag, updater feed or network activity."""
from pathlib import Path
import tempfile,sys,zipfile,json,subprocess,os
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build'))
import bundle

def check(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        assert z.testzip() is None
        for p in list((ROOT/'app').glob('*.py')):
            if p.name.startswith('test_'):continue
            matches=[f for f in z.namelist() if f.endswith('/'+p.name)
                     and '/site-packages/' not in f and '/python/' not in f]
            assert len(matches)==1 and z.read(matches[0])==p.read_bytes(),p
        print(zip_path.name,'integrity and application files verified',flush=True)


def standalone(target):
    dest=Path(target)
    dest.mkdir(parents=True,exist_ok=True)
    result=dest/'Drift-Cast-Studio-Windows.zip'
    with zipfile.ZipFile(bundle.DIST/'Drift-Windows-x64.zip') as win, \
         zipfile.ZipFile(result,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as out:
        base='Drift Cast Studio/'
        for file in win.namelist():
            if file.endswith('/') or file=='Drift/Drift.exe':continue
            rel=file.removeprefix('Drift/')
            if rel.startswith(('runtime/characters/','runtime/themes/')):continue
            out.writestr(base+rel,win.read(file))
        for name in ('engineer_preview.py','armour_preview.py'):
            out.write(ROOT/'build'/name,base+'build/'+name)
        for d in (ROOT/'characters').iterdir():
            if not (d/'character.json').is_file():continue
            for p in d.rglob('*'):
                if p.is_file() and p.suffix in ('.json','.png'):
                    out.write(p,base+p.relative_to(ROOT).as_posix())
        out.writestr(base+'Start Cast Studio.cmd',
            '@echo off\r\nsetlocal\r\npushd "%~dp0" || exit /b 1\r\n'
            '"runtime\\python.exe" -B -X utf8 "build\\engineer_preview.py" --cast\r\n'
            'if errorlevel 1 pause\r\npopd\r\nendlocal\r\n')
        out.writestr(base+'Start here.txt',
            'Extract this whole folder, then double-click Start Cast Studio.cmd.\r\n'
            'The local preview runs independently of Drift and saves its profile in dist/motion-lab.\r\n'
            'Desktop cues and displays are simulated. Close the preview to stop it.\r\n'
            'Choose a character, a scene or Cast tour. Try Close-up with Music, then try Drop.\r\n')
    check(result)
    with zipfile.ZipFile(result) as z:
        z.extractall(bundle.DIST/'unpacked')
    folder=bundle.DIST/'unpacked'/'Drift Cast Studio'
    env=dict(os.environ,QT_QPA_PLATFORM='windows',PYTHONDONTWRITEBYTECODE='1')
    test="""import sys
sys.path.insert(0,'build')
from engineer_preview import *
a=QApplication([])
fonts(a)
w=Studio(a,True,True)
w.setAttribute(Qt.WA_DontShowOnScreen)
w.show()
a.processEvents()
w.timer.stop()
for i,k in enumerate(ORDER):
    w.cast.setCurrentIndex(i)
    for _ in range(90):w.step(1/30)
    assert w.t.actor.id==k and w.t.actor.parts,k
    w.grab()
    w.zoom.click()
    w.faces.setCurrentText('Music')
    w.grab()
    w.zoom.click()
w.close()
print('Extracted package rendered all',len(ORDER),'actors and music portraits')"""
    subprocess.run([str((folder/'runtime/python.exe').resolve()),'-B','-X','utf8','-c',test],cwd=folder,check=True,env=env,timeout=55)


if __name__=='__main__':
    os.chdir(ROOT)
    root=ROOT/'dist'/'motion-lab'
    root.mkdir(exist_ok=True,parents=True)
    bundle.DIST=Path(tempfile.mkdtemp(prefix='local-packs-',dir=root))
    print(bundle.DIST,flush=True)
    bundle.win()
    check(bundle.DIST/'Drift-Windows-x64.zip')
    standalone(sys.argv[1])
    for arch,label in [('aarch64','Apple-Silicon'),('x86_64','Intel')]:
        bundle.mac(arch,label)
        check(bundle.DIST/f'Drift-{label}.zip')
