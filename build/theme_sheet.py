"""Every theme on the open notch. Writes dist/preview/themes-0.png and so on."""
import sys;sys.path.insert(0,'app');sys.path.insert(0,'build')
from film import Film,QImage,QPainter,QColor
from PySide6.QtCore import Qt
f=Film(size=(620,250),zoom=1,hat='None',animal='Cat');k=f.h.packs;only=sys.argv[1:];rows=sorted((a for a in k.all.values() if not only or a.id in only),key=lambda a:(a.week,a.id));C=4
ims=[]
for a in rows:
    k.trial=a;k.trialend=1e12;k.refresh(True);f.open('Home');f.run(2.4,keep=False);ims.append(f.shot(back=QColor('#8fa3b8')))
for part in range(0,len(ims),20):
    some=ims[part:part+20];w,h=some[0].width(),some[0].height();sheet=QImage(C*w,-(-len(some)//C)*h,QImage.Format_RGB32);sheet.fill(QColor('#8fa3b8'));p=QPainter(sheet)
    for j,im in enumerate(some):p.drawImage(j%C*w,j//C*h,im);p.setPen(Qt.black);p.drawText(j%C*w+10,j//C*h+h-8,rows[part+j].name)
    p.end();sheet.save(f'dist/preview/themes-{part//20}.png')
f.close()
