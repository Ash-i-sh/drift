"""Every activity of the companion on one page: dist/preview/acts.png. Arguments pick activities."""
import sys;sys.path.insert(0,'app')
from pathlib import Path
from PySide6.QtGui import QGuiApplication,QImage,QPainter,QColor
app=QGuiApplication([])
import acts
from art import *
from cast import Character,portrait
kinds=sys.argv[1:] or ['music','focus','focus music','rest','code','writing','design','tasks','calendar','calls','video','game','play','eat','happy','cheer','alert','nap','yawn','night','water','charge','battery','worried','rain','snow','sun','files','clip']
looks=[Character(Path('characters')/k) for k in ('moko','snowman','wisp','gloop')];cols=8;W,H=250,300;rows=-(-len(kinds)//cols)
im=QImage(cols*W,rows*H,QImage.Format_RGB32);im.fill(QColor('#101116'));p=QPainter(im)
for n,k in enumerate(kinds):
    x,y=n%cols*W,n//cols*H;label(p,x,y+4,W,20,k,14,col('#ffffff'),True,True);t=2.35
    for j,a in enumerate(looks):portrait(p,a,x+70+j%2*115,y+130+j//2*115,3.6,t*4,0,k.split(),t+j*.7)
    portrait(p,looks[0],x+125,y+292,1.7,t*4,0,k.split(),t)   # The size it has in the closed notch.
p.end();Path('dist/preview').mkdir(parents=True,exist_ok=True);im.save('dist/preview/acts.png')
