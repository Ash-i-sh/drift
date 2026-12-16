"""Close-ups of characters and toys, one row each, to judge the drawing.

    python build/cast_look.py out.png fern:berry moko:theme@diwali ...      (trick, and after @ a theme)
Wide=1 in the environment shows twice the area."""
import sys;sys.path.insert(0,'app');sys.path.insert(0,'build')
from film import Film,QImage,QPainter,QColor
from cast import Stage
import random,math,os
from PySide6.QtCore import QRectF,Qt
from PySide6.QtGui import QFont
out,rows=sys.argv[1],sys.argv[2:];f=Film(size=(620,300));h=f.h;N=8;W,H=300,230;V=2 if os.environ.get('Wide') else 1;sheet=QImage(N*W,len(rows)*H,QImage.Format_RGB32);sheet.fill(QColor('#5f7890'));q=QPainter(sheet);q.setRenderHint(QPainter.Antialiasing)
for r,row in enumerate(rows):
    name,_,rest=row.partition(':');trick,_,theme=rest.partition('@')
    if theme:h.packs.trial=h.packs.all[theme];h.packs.trialend=1e12;h.packs.refresh(True)
    shots=[]
    for go in (0,1):
        random.seed(5);s=Stage(h,f.i,h.packs.cast[name])
        for _ in range(150):s.advance(1/60)
        s.perform(trick);story=s.script;n=0
        while s.script is story and n<2400:
            s.advance(1/60);n+=1
            if go and n in want:
                b=s.hero;x=min(max(b.x,W*V/2),s.width()-W*V/2);y=min(max(b.y,H*V/2-10),s.height()-H*V/2);im=QImage(W*2,H*2,QImage.Format_ARGB32_Premultiplied);im.fill(0);p=QPainter(im);p.scale(2/V,2/V);p.translate(W*V/2-x,H*V/2-y);g=s.geometry();k=s.i.island().translated(-g.x(),-g.y());p.setPen(Qt.NoPen);p.setBrush(QColor('#050506'));p.drawRoundedRect(QRectF(k),14,14);p.setBrush(QColor(0,0,0,50));p.drawRect(QRectF(0,s.floor,s.width(),9));s.paint(p);p.end();shots.append(im)
        if not go:want={round(n*(k+.6)/N) for k in range(N)}
        s.deleteLater()
    for k,im in enumerate(shots[:N]):q.drawImage(QRectF(k*W,r*H,W-2,H-2),im);q.setPen(QColor(255,255,255,40));q.drawRect(QRectF(k*W,r*H,W-2,H-2))
    q.setPen(Qt.white);q.setFont(QFont('Segoe UI',10));q.drawText(6,r*H+H-10,row)
q.end();sheet.save(out);f.close()
