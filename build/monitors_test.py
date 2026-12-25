"""Drag the character from one display to another: it follows the pointer across, lives where it is dropped, and is still there after a restart."""
import os,sys,json,tempfile;from pathlib import Path
room=tempfile.TemporaryDirectory();layout=Path(room.name)/'two.json'
# A second display to the left of the main one, and not as tall.
layout.write_text(json.dumps({'screens':[dict(name=n,x=x,y=y,width=w,height=h,logicalDpi=96,logicalBaseDpi=96,dpr=1) for n,x,y,w,h in (('LEFT',-1600,120,1600,900),('MAIN',0,0,1920,1080))]}))
os.environ['QT_QPA_PLATFORM']='offscreen:configfile=two.json';sys.path[:0]=['app','build']
import native;native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False);native.keypress=lambda:[];native.volume=lambda delta:(42,False)
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
from drift import *
import cast
from PySide6.QtCore import QEvent,QPointF
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None
def until(done,seconds=8):
    for _ in range(seconds*25):
        if done():break
        QTest.qWait(40)
    return bool(done())
# Qt splits this option at colons, so a full Windows path does not work.
here=os.getcwd();os.chdir(room.name);app=QApplication([]);os.chdir(here)
MAIN=next(a for a in app.screens() if a.name()=='MAIN');app.primaryScreen=lambda:MAIN  # The virtual desktop always calls the leftmost display the main one.
app.setQuitOnLastWindowClosed(False);spot=Path(room.name)/'c.json'
base=dict(season='Off',character='moko',hover=False,updates='Off',themeSync=False,claude=False,media=False,sensors=False,hotkey=False,downloads=False,askedStart=True)
def hub(**o):
    spot.write_text(json.dumps({**base,**o}));h=Hub(app,spot);until(lambda:h.cast.stage);return h
def close(h):h.cast.stop();[i.hide() for i in h.windows.values()];h.save();[t.stop() for t in h.findChildren(QTimer)]
def shown():return [s for s in app.topLevelWidgets() if isinstance(s,cast.Stage) and s.isVisible() and not s.hero.hidden]
def body(s):return QPointF(s.mapToGlobal(QPointF(s.hero.x,s.hero.y)))
def send(s,kind,at):
    button=Qt.NoButton if kind==QEvent.MouseMove else Qt.LeftButton;held=Qt.NoButton if kind==QEvent.MouseButtonRelease else Qt.LeftButton
    QCursor.setPos(at.toPoint());app.sendEvent(s,QMouseEvent(kind,QPointF(s.mapFromGlobal(at)),at,button,held,Qt.NoModifier))
def carry(s,at,steps=14):
    """Take the character by the body and pull it to a place, without letting go."""
    a=body(s);send(s,QEvent.MouseButtonPress,a)
    for j in range(1,steps+1):send(s,QEvent.MouseMove,a+(at-a)*j/steps);QTest.qWait(12)
def near(a,b,far=60):return abs(a.x()-b.x())<far and abs(a.y()-b.y())<far

h=hub();main,left=h.windows['MAIN'],h.windows['LEFT'];QTest.qWait(1500);s=h.cast.stage
check('it starts on the main display',s.i is main)
there=QPointF(-700,600);carry(s,there);now=shown()
check('while it is held it shows on the other display, under the pointer',len(now)==1 and now[0].i is left and near(body(now[0]),there),[(a.i.name,body(a)) for a in now])
back=QPointF(900,500)
for at in (QPointF(-200,560),QPointF(300,520),back):send(s,QEvent.MouseMove,at);QTest.qWait(30)
now=shown();check('pulled back it is on the main display again, and only there',len(now)==1 and now[0].i is main and near(body(now[0]),back),[(a.i.name,body(a)) for a in now])
for at in (QPointF(100,560),QPointF(-300,560),there):send(s,QEvent.MouseMove,at);QTest.qWait(30)
send(s,QEvent.MouseButtonRelease,there);QTest.qWait(200)
check('dropped there, it lives there',h.cast.stage.i is left and len(shown())==1,h.cast.stage.i.name)
check('the choice is saved',json.loads(spot.read_text())['characterScreen']=='LEFT')
h.refresh();h.sync();QTest.qWait(1500);check('it does not go home by itself',h.cast.stage.i is left)
check('it climbs back to the notch of that display',until(lambda:h.cast.stage.hero.mode=='rope',25) and h.cast.stage.i is left,h.cast.stage.hero.mode)
check('it can be grabbed there and brought home',(carry(h.cast.stage,back),send(h.cast.stage,QEvent.MouseButtonRelease,back),QTest.qWait(200)) and h.cast.stage.i is main)
h.cast.stage.i.h.suit_home='LEFT';h.suit_actor='moko'
s=h.cast.stage;h.cast.sync();h.cast.move(main);check('a place chosen by hand wins over an earlier flight',h.cast.place() is main)
names=[];q=QMenu();h.populate(q,left);names=[a.text() for a in q.actions()];bring=next((a for a in q.actions() if a.text()=='Bring Moko here'),None)
check('the menu of another notch can call it over',bool(bring),names)
if bring:bring.trigger();QTest.qWait(200);check('and it comes',h.cast.stage.i is left and len(shown())==1)
q.clear();h.populate(q,left);check('the menu of its own notch does not offer that','Bring Moko here' not in [a.text() for a in q.actions()])
close(h)

h=hub(characterScreen='LEFT');check('after a restart it is where it was left',h.cast.stage.i.name=='LEFT')
real=h.app;h.app=type('One',(),dict(screens=lambda s:[MAIN],primaryScreen=lambda s:MAIN,screenAt=lambda s,at:MAIN,__getattr__=lambda s,k:getattr(app,k)))()
h.sync();QTest.qWait(300);check('without that display it comes to the main one',bool(h.cast.stage) and h.cast.stage.i.name=='MAIN')
h.app=real;h.sync();QTest.qWait(300);check('and goes back when the display returns',h.cast.stage.i.name=='LEFT' and h.o['characterScreen']=='LEFT');close(h)

# Questions open where the pointer is.
import front;from PySide6.QtWidgets import QDialog
for name,at in (('LEFT',QPointF(-800,600)),('MAIN',QPointF(900,500)),('LEFT',QPointF(-700,500))):
    QCursor.setPos(at.toPoint());d=QDialog();d.resize(300,200);front.front(d).show();QTest.qWait(60);check(f'a question opens on {name}, where the pointer is',app.screenAt(d.geometry().center()) and app.screenAt(d.geometry().center()).name()==name,d.geometry());d.close()
# A character that visits other displays starts from the one it lives on now.
from sprite_crossing import Crossing
h=hub();QTest.qWait(1200);s=h.cast.stage;s.crossing=Crossing(s.i,stage=s);carry(s,QPointF(-700,600));send(s,QEvent.MouseButtonRelease,QPointF(-700,600));QTest.qWait(200);c=h.cast.stage.crossing
check('its visits start from its new display',c is None or c.window is h.cast.stage.i and h.cast.stage.i.name=='LEFT',c and c.window.name);close(h)

h=hub(mode='Primary only');QTest.qWait(1200);s=h.cast.stage;carry(s,there)
check('a display without a notch cannot take it',len(shown())==1 and shown()[0].i.name=='MAIN')
send(s,QEvent.MouseButtonRelease,there);QTest.qWait(150)
check('and Drift says why',h.windows['MAIN'].text=='No notch on that display' and h.cast.stage.i.name=='MAIN',h.windows['MAIN'].text)
x=h.cast.stage.hero.x;check('it stays inside the display it is on',0<=x<=1920,x)
carry(h.cast.stage,QPointF(900,400));h.cast.stop_host();check('closing while it is held leaves nothing behind',not shown());close(h)

h=hub();h.place(h.windows['LEFT'],'Right',0,.5);QTest.qWait(1200);s=h.cast.stage;carry(s,there);send(s,QEvent.MouseButtonRelease,there);QTest.qWait(150);check('a notch at the side is not called missing',h.windows['MAIN'].text=='The notch there is not at the top',h.windows['MAIN'].text);import symbols;check('its picture exists',h.windows['MAIN'].symbol in symbols.paths,h.windows['MAIN'].symbol);close(h);h=hub();h.full={'LEFT'};h.visibility();QTest.qWait(1200);h.full={'LEFT'};h.visibility();s=h.cast.stage;carry(s,there);send(s,QEvent.MouseButtonRelease,there);QTest.qWait(150);check('a hidden notch is not called missing',h.windows['MAIN'].text=='A full-screen app is on that display',h.windows['MAIN'].text);close(h)
print(f'{len(bad)} failed' if bad else 'The character moves between displays',flush=True);os._exit(bool(bad))
