"""Offline integration test of every expanded suit activity, using Drift's real clock steps."""
import sys,os,math
from pathlib import Path
sys.path[:0]=['app','build']
os.environ['QT_QPA_PLATFORM']='offscreen'
from armour_preview import Preview,QApplication
from suit_show import SCENES
from native import exposed_tops
assert exposed_tops([(0,0,1200,900),(80,190,920,470)])==[(0,0,1200)]
assert exposed_tops([(300,85,680,500),(0,290,1010,480)])==[(300,85,680),(0,290,300),(680,290,1010)]
from PySide6.QtGui import QPainter,QImage,QColor
app=QApplication([])
f=Preview()
f.timer.stop()
surface=QImage(620,360,QImage.Format_ARGB32_Premultiplied)
runs=0
for hz,width,height,face in ((60,560,315,1),(30,1920,1080,-1)):
    for key in sys.argv[1:] or SCENES:
        f.canvas.use(True)
        s=f.canvas.stage
        s.right=width
        s.floor=height-4
        s.anchor=lambda:(width/2,31.)
        s.hero.face=face
        s.gx,s.gy=width/2,129
        s.want=98
        s.len.snap(98)
        s.join()
        s.hang()
        if face<0:
            s.h.tops=lambda stage:[(130,515,680)]
        else:
            s.h.tops=lambda stage:[]
        assert s.perform(key),key
        story=s.script
        frames=0
        for i in range(17*hz):
            s.advance(1/hz)
            b=s.hero
            assert math.isfinite(b.x+b.y)
            if i%4==0:
                surface.fill(QColor('#263141'))
                with QPainter(surface) as p:
                    p.translate(310-b.x,190-b.y)
                    s.paint(p)
                frames+=1
            if s.script is not story:
                break
        assert frames>3 and s.script is not story and b.mode=='rope' and s.rope and not s.performing,key
        assert b.armour.scene is None and s.suit_scene is None and not b.hidden,key
        assert not s.things and not s.strings and not s.shots and not s.foes and not s.grab,key
        assert s.director.snapshot()['recent'][-1]==key,key
        runs+=1
        if hz==60:print(key,round((i+1)/hz,2),flush=True)
        app.processEvents()
print(runs,'scenes completed and cleaned up')
