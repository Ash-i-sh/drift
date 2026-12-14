"""The trim of every theme under the closed notch. Writes dist/preview/trim.png."""
import sys;sys.path.insert(0,'app');sys.path.insert(0,'build')
from film import Film,QImage,QPainter,QColor
from PySide6.QtCore import Qt
f=Film(size=(300,70),zoom=2,hat='None',animal='Cat');k=f.h.packs;rows=sorted(k.all.values(),key=lambda a:(a.week,a.id));C=4;w,h=600,140
im=QImage(C*w,-(-len(rows)//C)*h,QImage.Format_RGB32);im.fill(QColor('#b9c6d2'));p=QPainter(im)
for j,a in enumerate(rows):
    k.trial=a;k.trialend=1e12;k.refresh(True);f.run(.8,keep=False);p.drawImage(j%C*w,j//C*h,f.shot());p.setPen(Qt.black);p.drawText(j%C*w+8,j//C*h+h-6,a.name)
p.end();im.save('dist/preview/trim.png');f.close()
