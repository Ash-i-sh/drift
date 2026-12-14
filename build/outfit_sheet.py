"""Every outfit on a pet and on five characters, to check the fit. Writes dist/preview/outfits.png."""
import sys;sys.path.insert(0,'app');sys.path.insert(0,'build')
from film import Film,QImage,QPainter,QColor
import art
from cast import portrait
from PySide6.QtCore import QRectF,Qt
from PySide6.QtGui import QFont
f=Film(size=(620,300));h=f.h;k=h.packs;rows=[(a.name,a.outfit) for a in k.all.values() if a.outfit]+[(n,o) for n,o in k.wardrobe.values()];who=sys.argv[1:] or ['moko','wisp','snowman','gloop','thimble'];C=8;W,H=300,190
im=QImage(C*W,-(-len(rows)//C)*H,QImage.Format_RGB32);im.fill(QColor('#39424e'));p=QPainter(im);p.setFont(QFont('Segoe UI',9))
for n,(name,outfit) in enumerate(rows):
    x,y=n%C*W,n//C*H;p.setPen(Qt.white);p.drawText(x+6,y+14,name);art.outfit=outfit
    for j in range(6):
        cx,by=x+50+j%3*100,y+88+j//3*86
        if j==0:art.pet(p,cx,by,3,{**h.o,'animal':'Cat','hat':'None','scene':'Plain','fur':0},head=True)
        else:
            c=k.cast[who[j-1]];p.save();portrait(p,c,cx,by,2.6,outfit=outfit);p.restore()
p.end();im.save('dist/preview/outfits.png');print(len(rows));f.close()
