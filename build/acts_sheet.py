"""Every activity of the companion on one page: dist/preview/acts.png. Arguments pick activities."""
import sys;sys.path.insert(0,'app')
from pathlib import Path
from PySide6.QtGui import QGuiApplication,QImage,QPainter,QColor
app=QGuiApplication([])
import acts,art
from art import *
from cast import Character,portrait
kinds=sys.argv[1:] or ['music','focus','focus music','rest','code','writing','design','tasks','calendar','calls','video','game','play','eat','happy','cheer','alert','nap','yawn','night','water','charge','battery','worried','rain','snow','sun','files','clip']
opt=dict(animal='Cat',fur=0,hat='None',scene='Plain');looks=[Character(Path('characters')/k) for k in ('moko','snowman')];cols=8;W,H=250,300;rows=-(-len(kinds)//cols)
im=QImage(cols*W,rows*H,QImage.Format_RGB32);im.fill(QColor('#101116'));p=QPainter(im)
for n,k in enumerate(kinds):
    x,y=n%cols*W,n//cols*H;label(p,x,y+4,W,20,k,14,col('#ffffff'),True,True);t=2.35
    opt['animal']=animals[n%4];art.outfit=None
    pet(p,x+70,y+140,4,opt,t*4,k,t=t);pet(p,x+190,y+140,4,opt,(t+.9)*4,k,True,t=t+.9)
    for j,a in enumerate(looks):portrait(p,a,x+70+j*115,y+250,3.6,t*4,0,k.split(),t+j*.7)
    pet(p,x+125,y+292,1.7,opt,t*4,k,True,t=t)
p.end();Path('dist/preview').mkdir(parents=True,exist_ok=True);im.save('dist/preview/acts.png')
