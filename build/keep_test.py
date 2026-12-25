"""The shadow and the lights are kept as pictures between frames. They must look exactly as if they were drawn, and really be reused."""
import os,sys,time;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path[:0]=['app','build']
from film import Film,Clock,finish,app
from PySide6.QtGui import QImage,QPainter
from PySide6.QtCore import Qt,QPoint
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None
f=Film(size=(1180,470),music=False,season='Off',character='None');h=f.h;i=f.i;h.job=lambda *a:None;theme=h.packs.all['christmas'];i.deco.dress(theme);f.run(.5,False)
def picture(zoom):
    im=QImage(round(i.width()*zoom),round(i.height()*zoom),QImage.Format_ARGB32_Premultiplied);im.fill(Qt.white);p=QPainter(im);p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.scale(zoom,zoom);p.translate(i.off);i.shell(p);p.end();return im
def far(a,b):
    a,b=bytes(a.constBits()),bytes(b.constBits());return max((abs(x-y) for x,y in zip(a,b) if x!=y),default=0)
calls=[];shade=i.shade;i.shade=lambda *a:(calls.append(1),shade(*a))[1]
for v in ('','Timer'):
    i.showpanel(v);i.leaveAt=0;f.run(2.5,False)
    for l in i.deco.lights:l[0]=l[1]=0.
    i.deco.flakes=[];i.deco.fade=0.
    for zoom in (1,1.25,2):
        i.keeps={};first=picture(zoom);picture(zoom);calls.clear();third=picture(zoom)
        check(f"{v or 'closed'} at {zoom}: kept and drawn look the same",far(first,third)<=3 and 'shadow' in i.keeps and i.keeps['shadow'][1] is not None,far(first,third))
        check(f"{v or 'closed'} at {zoom}: the shadow is not drawn again",not calls,len(calls))
    check(f"{v or 'closed'}: the lights are kept too",i.keeps.get('lights',[0,None])[1] is not None,list(i.keeps))
def sharp():
    # A screen at 200 percent, or a picture of the notch: the window counts in points, the target in twice as many pixels.
    im=QImage(i.width()*2,i.height()*2,QImage.Format_ARGB32_Premultiplied);im.setDevicePixelRatio(2);im.fill(Qt.white);p=QPainter(im);i.render(p,QPoint());p.end();return im
i.showpanel('');i.leaveAt=0;f.run(2.5,False)
for l in i.deco.lights:l[0]=l[1]=0.
i.keeps={};first=sharp();sharp();check('and on a sharp screen',far(first,sharp())<=3 and i.keeps['shadow'][1] is not None,far(first,sharp()))
o=h.o;i.keeps={};o['corner']=30;picture(1);picture(1);o['corner']=20;now=picture(1);i.keeps={};check('other corners give other lights at once',far(now,picture(1))<=3,far(now,picture(1)));i.keeps={}
i.deco.shake();first=picture(1);Clock.at+=.02;i.deco.step(.1);check('swinging lights still move',far(first,picture(1))>20)
print(f'{len(bad)} failed' if bad else 'Kept pictures match',flush=True);finish(bool(bad))
