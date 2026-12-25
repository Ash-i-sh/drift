"""The error log on this computer, and the report a user can copy. Private details stay out of both."""
import os,sys;os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,'app')
import native;native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False);native.keypress=lambda:[]
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
from drift import *
import tempfile,threading,urllib.error,clips,report,preferences,studio
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None
def offline(*a):raise urllib.error.URLError('no network in tests')
studio.weather=studio.lookup=offline
app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.TemporaryDirectory();spot=Path(d.name)
sys.stderr=None  # pythonw has no console
(spot/'crash.txt').write_text('Windows fatal exception: code 0x8001010d\n\nThread 0x1 (most recent call first):\n  File "a.py", line 1 in quiet\n'
    'Windows fatal exception: access violation\n\nThread 0x2 (most recent call first):\n  File "island.py", line 7 in shell\n')
quiet='Windows fatal exception: code 0x8001010d\n\n'+'  File "a.py", line 1 in quiet\n'*25
(spot/'many').mkdir();(spot/'many'/'crash.txt').write_text(quiet*90+'Windows fatal exception: access violation\n\n  File "C:\\Users\\Asha\\Drift\\runtime\\last.py", line 3 in end\n')
report.install(spot/'many');many=(spot/'many'/'drift.log').read_text('utf8')
check('the crash at the end is found behind a lot of noise','access violation' in many and 'last.py' in many and 'Asha' not in many,many[-300:])
os.write(report.dump.fileno(),b'x'*250_000);report.tick();check('a full crash file starts over and stays on',(spot/'many'/'crash.txt').stat().st_size<1000 and report.dump is not None and report.faulthandler.is_enabled())
report.install(spot);log=spot/'drift.log';read=lambda:log.read_text('utf8') if log.exists() else ''
check('a crash of the last run is kept','access violation' in read() and 'line 7 in shell' in read(),read())
check('harmless system noise is left out','0x8001010d' not in read())

def slot():raise TypeError('slot broke')
QTimer.singleShot(0,slot);QTimer.singleShot(150,app.quit);app.exec()
check('an error in the event loop is written with its place','slot broke' in read() and 'report_test.py' in read(),read()[-300:])
t=threading.Thread(target=lambda:1/0);t.start();t.join();check('an error in a thread is written','ZeroDivisionError' in read())
for _ in range(43):
    try:raise ValueError('same again')
    except ValueError as ex:report.caught(ex,'notch')
check('the same error is written once, with a count',read().count('notch  ValueError')==2 and '10 times' in read(),read().count('notch  ValueError'))

home=str(Path.home())
dirty=f'{home}\\Music\\a.mp3 and {home.replace(chr(92),"/")}/x and C:\\Users\\Asha Rao\\b.txt see https://calendar.example/private-abc/basic.ics or webcal://x.y/z from asha@example.com'
clean=report.scrub(dirty)
check('folders, links and addresses are taken out',Path.home().name not in clean and 'Asha' not in clean and 'private-abc' not in clean and 'x.y' not in clean and 'example.com' not in clean,clean)
try:raise ValueError(dirty)
except ValueError as ex:report.caught(ex,'private')
check('also in the log','private-abc' not in read() and 'asha@' not in read())
def spill(ex,where):
    try:raise ex
    except Exception as ex:report.caught(ex,where)
import http.client,subprocess
spill(FileExistsError(17,'File exists','C:\\Users\\me\\Documents\\Asha Rao divorce\\Case files.zip'),'zip')
spill(ValueError('D:\\Clients\\Asha Rao\\Payslip March.pdf'),'convert');spill(RuntimeError('Salary Vijay.pdf: 0x80004005'),'photo')
spill(http.client.InvalidURL("nonnumeric port: 'Pa55@word!x'"),'meet');spill(subprocess.CalledProcessError(1,['tool','Secret plan.docx']),'tool')
spill(TypeError('bad D:\\Clients\\Rao\\a.pdf'),'typed');spill(KeyError('Asha Rao'),'key')
check('names from files, links and lists never get in',not [a for a in ('Asha','Rao','Case','Payslip','Salary','Pa55','Secret','Clients') if a in read()],[a for a in ('Asha','Rao','Case','Payslip','Salary','Pa55','Secret','Clients') if a in read()])
check('but the kind of error does','FileExistsError: File exists' in read() and 'work zip' not in read() and 'InvalidURL' in read())
check('links without https are taken out','basic' not in report.scrub('at calendar.google.com/calendar/ical/private-1/basic.ics today'))
try:raise TypeError('long '*400)
except TypeError as ex:report.caught(ex,'long')
check('a long message is cut',max(map(len,read().splitlines()))<600,max(map(len,read().splitlines())))
for n in range(3000):report.note(f'line {n} '+'x'*120)
check('the log stays small',log.stat().st_size<=210_000 and 'line 2999' in read(),log.stat().st_size)

# Work in the background, and the report itself.
(spot/'c.json').write_text(json.dumps(dict(season='Off',character='None',pet=False,hover=False,updates='Off',themeSync=False,claude=False,media=False,sensors=False,hotkey=False,downloads=False,notes=[['my secret note',0,False]],city='Chennai')))
h=Hub(app,spot/'c.json');QTest.qWait(400)
def fail(ex):
    def go():raise ex
    return go
for _ in range(3):
    h.job('lyrics',fail(urllib.error.URLError('offline')))
    for _ in range(60):
        if 'lyrics' not in h.queued:break
        QTest.qWait(50)
lines=read().splitlines();at=[n for n,l in enumerate(lines) if 'work lyrics' in l]
check('being offline is one line',len(at)==1 and 'URLError' in lines[at[0]] and not any(l.startswith('  ') for l in lines[at[0]+1:at[0]+2]),at)
h.job('stats',fail(KeyError('cpu')))
for _ in range(60):
    if 'stats' not in h.queued:break
    QTest.qWait(50)
check('failing background work is written',"KeyError: 'cpu'" in read())
text=report.text(h)
check('the report names version and system',f'Drift {h.updater.version}' in text and 'Qt 6' in text and 'Screens' in text,text[:300])
check('and the latest errors',"KeyError: 'cpu'" in text)
check('but nothing of the user',not any(a in text for a in ('secret note','Chennai',Path.home().name)),text[:600])
held=[];clips.QApplication=type('Stand',(),{'clipboard':staticmethod(lambda:type('B',(),{'setText':staticmethod(held.append)}))})
h.settings('About');QTest.qWait(300)
press=next((b for a in app.topLevelWidgets() for b in a.findChildren(preferences.Press) if b.text=='Copy report'),None)
check('About has a Copy report button',press is not None)
if press:press.clicked.emit()
check('it copies the report',held and held[0].startswith('Drift '),held[:1])
print('The error log works' if not bad else f'{len(bad)} failed',flush=True);os._exit(bool(bad))
