"""Record the interactive suit with real Drift rendering and a magnified notch portrait strip."""
from pathlib import Path
import sys
from math import sin, cos
sys.path[:0]=['app','build']
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QImage
from film import finish
from record import Stunt
from cast import portrait
from record_armour import encoder, text, OUT

def clip():
    f = Stunt(size=(512,288),zoom=2.5,fps=60,focus=256,backdrop='website/assets/alpine.jpg',
              themeSync=False,season='Off',updates='Off',claude=False,codex=False)
    f.h.tops = lambda s:[]
    f.h.quiet = False
    f.h.o.update(character='iron-man',pet=True,outfit='None',pause=0,motion=True)
    f.h.expression = lambda *args:''
    f.cast('iron-man',11,76)
    s = f.stage
    s.timer.stop()
    s.next = 1e8
    assert f.h.cast.look is s.hero.c
    counts = []
    with encoder('Walk-and-Meteor.mp4',1280,720) as video:
        for action in ('patrol','meteor'):
            for i in range(740):
                if i==24:
                    assert s.perform(action)
                    story = s.script
                if i==0:
                    f.h.expression = lambda *args:''
                if action=='patrol' and i==86:
                    f.h.expression = lambda *args:'music'
                if action=='patrol' and i==367:
                    f.h.expression = lambda *args:'code'
                if action=='meteor' and i==29:
                    f.h.expression = lambda *args:'alert'
                if action=='meteor' and i==168:
                    f.h.expression = lambda *args:'happy'
                    f.h.o['hat']='Crown'
                f.i.suit_gaze.to = max(-1,min(1,(s.hero.x-256)/54))
                f.step()
                frame = f.shot()
                video.stdin.write(bytes(frame.constBits()))
                if i>24 and s.script is not story:
                    counts.append(i+1)
                    break
            else:
                raise RuntimeError(action)
        for _ in range(38):
            f.step()
            frame = f.shot()
            video.stdin.write(bytes(frame.constBits()))
        video.stdin.close()
        if video.wait():raise RuntimeError('encode')
    print('Routines finished in frames',counts)
    with encoder('Notch-pet.mp4',1152,600) as video:
        choices = [('Follow','',None),('Music','music',None),('Crown','','Crown'),('Call','calls',None),
                   ('Code','code',None),('Reading','focus',None),('Knitwear','','Beanie'),('Nap','nap',None)]
        for i in range(348):
            frame = QImage(1152,600,QImage.Format_RGB32)
            frame.fill(QColor('#141b27'))
            with QPainter(frame) as p:
                p.setRenderHint(QPainter.Antialiasing)
                for index,(title,kind,hat) in enumerate(choices):
                    x = 144+(index%4)*288
                    y = (index//4)*300
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor('#05070a'))
                    p.drawRoundedRect(QRectF(x-135,y+9,270,282),20,20)
                    t = i/60+1.3
                    portrait(p,s.hero.c,x,y+202,11,4*t,sin(i/43),kind.split(),t,1,None,{'hat':hat})
                    text(p,(x-130,y+222,260,47),title,21,'#c9d8ec')
            video.stdin.write(bytes(frame.constBits()))
        video.stdin.close()
        if video.wait():raise RuntimeError('encode')
    f.close()


if __name__=='__main__':
    clip()
    finish()
