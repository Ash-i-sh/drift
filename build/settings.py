"""Render every settings page to dist/preview/settings.png."""
import sys;sys.path.insert(0,'app')
from drift import *
from preferences import pages
import tempfile,os
from PySide6.QtTest import QTest
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
d=tempfile.TemporaryDirectory();(Path(d.name)/'c.json').write_text(json.dumps(dict(character='None',pet=False,season=os.environ.get('SEASON','Off'))));h=Hub(app,Path(d.name)/'c.json');QTest.qWait(500);h.pulse.stop()
want=sys.argv[1:] or [k for k,_ in pages];shots=[]
for k in want:
    h.settings(k);h.pref.resize(868,int(os.environ.get('TALL',664)));QTest.qWait(160);shots.append(h.pref.grab())
w,hh=shots[0].width(),shots[0].height();cols=min(3,len(shots));sheet=QPixmap(cols*(w+16),math.ceil(len(shots)/cols)*(hh+16));sheet.fill(QColor('#5d7590'));p=QPainter(sheet)
for j,s in enumerate(shots):p.drawPixmap(j%cols*(w+16)+8,j//cols*(hh+16)+8,s)
p.end();sheet.save('dist/preview/settings.png');h.pref.close();h.cleanup()
