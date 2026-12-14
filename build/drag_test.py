"""Grab, throw and tap the hanging character with simulated mouse events. Uses a temporary profile and no real screen."""
import os,sys;os.environ['QT_QPA_PLATFORM']='offscreen';sys.path.insert(0,'app')
import tempfile,json,math
from pathlib import Path
from drift import *
from PySide6.QtTest import QTest
from PySide6.QtGui import QMouseEvent
from PySide6.QtCore import QEvent
app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.mkdtemp();bad=[]
(Path(d)/'c.json').write_text(json.dumps(dict(character='moko',fullscreen=False,chill='Never',guests=False)));h=Hub(app,Path(d)/'c.json');QTest.qWait(2500);h.cast.sync();QTest.qWait(3500);s=h.cast.stage
if s:s.next=1e9   # no tricks of its own, nobody can grab a character in the middle of one
def send(kind,x,y,held=True):
    p=QPointF(x,y);QApplication.sendEvent(s,QMouseEvent(kind,p,p,Qt.LeftButton if kind!=QEvent.MouseMove else Qt.NoButton,Qt.LeftButton if held else Qt.NoButton,Qt.NoModifier))
def check(ok,what):
    print('ok  ' if ok else 'BAD ',what);bad.append(what) if not ok else None
check(bool(s),'the character is out')
if s:
    a=s.hero;ax,ay=s.anchor();rest=(a.x,a.y);check(abs(a.x-ax)<60 and a.y>ay+30,'it hangs under the notch')
    send(QEvent.MouseButtonPress,a.x,a.y)
    x,y=a.x,a.y
    for n in range(14):send(QEvent.MouseMove,x+n*11,y+n*3);QTest.qWait(16)
    check(a.x>rest[0]+60,f'it follows the pointer ({a.x-rest[0]:.0f} px)');send(QEvent.MouseButtonRelease,x+143,y+39,False);far=0
    for _ in range(60):QTest.qWait(16);far=max(far,abs(a.x-ax))
    check(far>60,f'it keeps its swing when let go ({far:.0f} px)');QTest.qWait(9000);check(a.mode=='rope' and abs(a.x-ax)<90,f'it settles on the rope again ({a.mode}, {a.x-ax:.0f} px)')
    send(QEvent.MouseButtonPress,a.x,a.y);QTest.qWait(40);send(QEvent.MouseButtonRelease,a.x,a.y,False);QTest.qWait(300);check(h.cast.stage is s,'a tap does no harm')
    # Far enough to tear it off the rope
    QTest.qWait(3000);send(QEvent.MouseButtonPress,a.x,a.y);x,y=a.x,a.y
    for n in range(40):send(QEvent.MouseMove,x+n*14,y+n*10);QTest.qWait(16)
    off=a.mode;send(QEvent.MouseButtonRelease,x+546,y+390,False);check(off=='air','a hard pull takes it off the rope')
    for _ in range(50):
        QTest.qWait(500)
        if s.hero.mode=='rope':break
    check(s.hero.mode=='rope','it climbs back home by itself')
print('All good' if not bad else f'{len(bad)} problems');sys.stdout.flush();os._exit(bool(bad))
