"""Nothing may stay painted away from the character. Reads only Drift's own window, not the screen."""
import sys;sys.path.insert(0,'app')
import tempfile,json
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer,QRect
from drift import Hub,native
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
d=Path(tempfile.mkdtemp());(d/'c.json').write_text(json.dumps(dict(season='Off',character='moko',hover=False)));app=QApplication([]);app.setQuitOnLastWindowClosed(False);h=Hub(app,d/'c.json');bad=[]
def look():
    s=h.cast.stage;im=s.backingStore().paintDevice().copy(QRect(0,0,s.width(),s.height()));used=[a.rect().toAlignedRect() for a in (s.hero,*([s.rope] if s.rope else []),*s.shots,*s.things,*s.foes,*s.loose)]
    stray=sum(1 for y in range(0,s.height(),4) for x in range(0,s.width(),4) if im.pixelColor(x,y).alpha() and not any(r.adjusted(-6,-6,6,6).contains(x,y) for r in used) and not any(abs(b[0]-x)<10 and abs(b[1]-y)<10 for b in s.bits))
    corner=sum(1 for y in range(60) for x in range(60) if im.pixelColor(x,y).alpha());print('stray pixels',stray,'corner',corner,'hero at',round(s.hero.x),round(s.hero.y));bad.append(stray+corner)
QTimer.singleShot(3000,lambda:(look(),h.cast.stage.perform('villain')))
for t in (7000,10000,14000):QTimer.singleShot(t,look)
QTimer.singleShot(14500,app.quit);app.exec();h.cast.stop();print('FAILED' if any(bad) else 'Nothing left behind');sys.exit(bool(any(bad)))
