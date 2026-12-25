"""Where the notch and its companion stand: the top edge of a Mac, a camera housing, and a window that was moved away."""
import os,sys;os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,'app')
import native;native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False);native.keypress=lambda:[];native.volume=lambda delta:(42,False)
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
from drift import *
import tempfile
from PySide6.QtCore import QRect
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None
def until(done,seconds=6):
    for _ in range(seconds*20):
        if done():break
        QTest.qWait(50)
    return done()

# A 1512 x 982 display with a 37 point menu bar and the Dock at the bottom.
whole=QRect(0,0,1512,982);free=QRect(0,37,1512,875)
check('without a camera the notch reaches the real top edge',native.top_area(free,whole,0)==QRect(0,0,1512,912),native.top_area(free,whole,0))
check('with a camera it stays below the menu bar',native.top_area(free,whole,32)==free,native.top_area(free,whole,32))
hidden=QRect(0,0,1512,912);check('a menu bar that hides itself still leaves room for the camera',native.top_area(hidden,whole,32)==QRect(0,32,1512,880),native.top_area(hidden,whole,32))
second=QRect(1512,-98,1920,1080);room=QRect(1512,-73,1920,1055)
check('a second display uses its own top edge',native.top_area(room,second,0)==QRect(1512,-98,1920,1080),native.top_area(room,second,0))
check('the display area handed in stays as it was',free==QRect(0,37,1512,875) and room==QRect(1512,-73,1920,1055))

app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.TemporaryDirectory();spot=Path(d.name)/'c.json'
spot.write_text(json.dumps(dict(season='Off',character='moko',hover=False,updates='Off',themeSync=False,claude=False,media=False,sensors=False,hotkey=False,downloads=False,askedStart=True)))
h=Hub(app,spot);until(lambda:h.cast.stage);s=h.cast.stage;home=s.geometry()
QTest.qWait(1800);check('a companion that stays in place is not rebuilt',h.cast.stage is s)
s.move(300,200)
if sys.platform=='darwin':
    # macOS may move an overlay itself. Rebuilding it each time would restart the companion.
    QTest.qWait(1800)
    check('a Mac window adjustment keeps the same companion',h.cast.stage is s and not native.misplaced(s))
    # Exercise the Windows recovery path on the offscreen Mac test runner too.
    native.misplaced=lambda window:window.geometry()!=window.area
check('a companion window that was moved goes back',until(lambda:h.cast.stage and h.cast.stage.geometry()==home,4),h.cast.stage and h.cast.stage.geometry())
print(f'{len(bad)} failed' if bad else 'Everything stands where it should',flush=True);os._exit(bool(bad))
