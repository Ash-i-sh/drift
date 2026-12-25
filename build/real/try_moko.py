r"""Try the one-body Moko before he goes into Drift. Quit Drift first, then:

    .\toolchain\py\pythonw.exe build\real\try_moko.py

It runs with a copy of your settings in a temporary folder, so your own settings, tasks and characters stay as they are.
To end it, quit Drift from its icon by the clock."""
import json,os,shutil,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'app'))
own=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'Drift';home=Path(tempfile.gettempdir())/'drift-moko-try';new=ROOT/'build/real/moko-parts'
if not (new/'parts.json').is_file():raise SystemExit('Moko is not packed yet: run build/real/rig/pack.py')
home.mkdir(exist_ok=True);shutil.rmtree(home/'characters',ignore_errors=True);shutil.copytree(ROOT/'characters/moko',home/'characters/moko',ignore=shutil.ignore_patterns('parts'));shutil.copytree(new,home/'characters/moko/parts')
try:o=json.loads((own/'preferences.json').read_text('utf-8'))
except (OSError,ValueError):o={}
o.update(character='moko',looks={},updates='Off',askedStart=True);(home/'preferences.json').write_text(json.dumps(o),'utf-8')
import drift,native,packs
from PySide6.QtCore import QLockFile,QStandardPaths
from PySide6.QtWidgets import QApplication,QMessageBox
def busy():
    """Whether the real Drift is open. Two notches would lie on top of each other."""
    lock=QLockFile(str(own/'instance.lock'));free=not own.is_dir() or lock.tryLock(0);lock.unlock();return not free
packs.CAST=home/'characters'
class Paths:
    """Everything Drift saves goes to the temporary folder."""
    AppLocalDataLocation=QStandardPaths.AppLocalDataLocation
    @staticmethod
    def writableLocation(where):return str(home) if where==QStandardPaths.AppLocalDataLocation else QStandardPaths.writableLocation(where)
    def __getattr__(self,name):return getattr(QStandardPaths,name)
drift.QStandardPaths=Paths()
native.autostart=lambda on=None:None   # a try-out never starts with the computer
if __name__=='__main__':
    if busy():
        a=QApplication(sys.argv);QMessageBox.information(None,'Try Moko','Quit Drift from its icon by the clock first, then start this again.');sys.exit(1)
    drift.main()
