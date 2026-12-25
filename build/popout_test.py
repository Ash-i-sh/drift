"""A widget in a notch of its own: it opens next to the main one, works like it, stays until it is closed, can be dragged, and is still there after a restart."""
import os,sys,json,tempfile,time;from pathlib import Path
room=tempfile.TemporaryDirectory();layout=Path(room.name)/'two.json'
layout.write_text(json.dumps({'screens':[dict(name=n,x=x,y=y,width=w,height=h,logicalDpi=96,logicalBaseDpi=96,dpr=1) for n,x,y,w,h in (('LEFT',-1600,120,1600,900),('MAIN',0,0,1920,1080))]}))
os.environ['QT_QPA_PLATFORM']='offscreen:configfile=two.json';sys.path[:0]=['app','build']
import native;keys=[];native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False);native.keypress=lambda:list(keys);native.volume=lambda delta:(42,False)
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
from drift import *
import tasks,island,handy,bridge
from PySide6.QtCore import QEvent,QPointF,QPoint,QMimeData,QUrl
from PySide6.QtGui import QMouseEvent,QWheelEvent,QImage,QPainter,QDropEvent,QDragEnterEvent
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more) if not ok else ''),flush=True);bad.append(text) if not ok else None
here=os.getcwd();os.chdir(room.name);app=QApplication([]);os.chdir(here)
MAIN=next(a for a in app.screens() if a.name()=='MAIN');LEFT=next(a for a in app.screens() if a.name()=='LEFT');app.primaryScreen=lambda:MAIN
app.setQuitOnLastWindowClosed(False);spot=Path(room.name)/'c.json'
base=dict(season='Off',character='None',pet=False,hover=False,updates='Off',themeSync=False,claude=False,media=False,sensors=False,hotkey=False,downloads=False,askedStart=True,clipboard=True,system=True,
    tasks=[[f'Task {n}',0,False] for n in range(7)],notes=[['Eggs',1,False],['Milk',2,False]])
def hub(**o):
    spot.write_text(json.dumps({**base,**o}));QCursor.setPos(900,700);h=Hub(app,spot);h.job=lambda *a:None;QTest.qWait(300);return h
def close(h):h.cleanup();[i.hide() for i in h.windows.values()];[t.stop() for t in h.findChildren(QTimer)]
def keysof(i):i.repaint();return [k for _,k in i.items]
def rect_(a):return a.island()
def mouse(a,kind,at,button=Qt.LeftButton):
    QCursor.setPos(at);held=Qt.NoButton if kind==QEvent.MouseButtonRelease else button
    app.sendEvent(a,QMouseEvent(kind,QPointF(a.mapFromGlobal(at)),QPointF(at),Qt.NoButton if kind==QEvent.MouseMove else button,held,Qt.NoModifier))
def carry(a,to,x=0):
    g=a.island();at=QPoint(g.x()+x if x else g.center().x(),g.y()+14);mouse(a,QEvent.MouseButtonPress,at)
    for j in range(1,9):mouse(a,QEvent.MouseMove,at+(to-at)*j/8)
    mouse(a,QEvent.MouseButtonRelease,to);QTest.qWait(80)
h=hub();i=h.windows['MAIN'];o=h.o
# The button.
have={}
for v in island.tabs+island.details:
    i.showpanel(v);i.leaveAt=0;QTest.qWait(20);have[v]='pop:'+('Home' if v=='Media' else v) in keysof(i)
check('every widget can go into its own notch, only the overview and the companion cannot',[v for v,on in have.items() if not on]==['Tools','Companion'],have)
i.showpanel('Tasks');QTest.qWait(600);k=dict((k,r) for r,k in i.items if k.startswith(('pin:','pop:')) or k in island.tabs);first=min(r.left() for a,r in k.items() if a in island.tabs)
check('the pin and the arrow have room',len(k)>2 and k['pin:Tasks'].right()<=k['pop:Tasks'].left()+1 and k['pop:Tasks'].right()<=first+1,[(a,r.left(),r.right()) for a,r in k.items()][:4]);check('and the arrow says what it does',i.tip('pop:Tasks')=='Open in its own notch',i.tip('pop:Tasks'))
# The flight.
def flight():
    i.showpanel('Notes');i.leaveAt=0;QTest.qWait(700);start=i.island().topLeft();i.activate('pop:Notes');n=h.pops.on['Notes'];at=[]
    for _ in range(12):QTest.qWait(25);at.append(n.island().topLeft())
    QTest.qWait(1500);end=n.island().topLeft();h.pops.close('Notes');return start,at,end
start,at,end=flight();check('it flies out of the main notch',(at[0]-start).manhattanLength()<(at[0]-end).manhattanLength() and len({(q.x(),q.y()) for q in at})>4,(start,at[:4],end))
# Opening.
i.activate('pop:Tasks');QTest.qWait(700);a=h.pops.on.get('Tasks');check('it opens in its own notch',bool(a) and a.isVisible() and a.view=='Tasks')
if not a:print('1 failed, nothing more to test');os._exit(1)
check('and the main notch closes',not i.panel,i.panel);full=MAIN.availableGeometry();check('all of it is on the screen, clear of the main notch',full.contains(rect_(a)) and not rect_(a).intersects(i.island()),rect_(a))
check('with its name and a way to close it','pop:close' in keysof(a) and not any(k in island.tabs or k.startswith('pin:') for k in keysof(a)),keysof(a));check('the main notch does not open on it as well',i.default()!='Tasks',i.default())
h.pops.open('Notes');QTest.qWait(700);b=h.pops.on['Notes'];check('a second one finds a free place',b.isVisible() and full.contains(rect_(b)) and not rect_(a).intersects(rect_(b)),(rect_(a),rect_(b)))
check('both are remembered',sorted(json.loads(spot.read_text())['popouts'])==['Notes','Tasks'],o['popouts'])
# Room for the main notch, wherever that is.
for name,place,wide in (('top on a small screen',['Top',.5,0],1536),('right',['Right',0,.5],1920),('left',['Left',0,.5],1920)):
    for k in list(h.pops.on):h.pops.close(k)
    g=QRect(0,0,wide,816 if wide<1900 else 1040);fake=type('Screen',(),dict(availableGeometry=lambda s:g,geometry=lambda s:g,__getattr__=lambda s,k:getattr(MAIN,k)))();keep=i.scr;i.scr=fake;h.place(i,*place);i.showpanel('Tasks');i.leaveAt=0;QTest.qWait(150);big=QRectF(i.island());i.showpanel('');QTest.qWait(80)
    spots=[]
    for k in ('Tasks','Notes','Weather','Shelf')[:3 if wide>1900 else 2]:
        s=h.pops.free(k,fake);o['popouts'].append(k);o['popoutSpots'][k]=s;z=i.zoom;w_,h_=i.wide(k);spots.append(QRectF(s[1]*g.width(),s[2]*g.height(),w_*z,h_*z));a=h.pops.make(k);a.scr=fake;a.island=lambda r=spots[-1]:r.toAlignedRect()
    check(f'main notch at the {name}: they leave it room',not any(r.intersects(big) for r in spots),(big,spots));[h.pops.remove(k) for k in list(h.pops.on)];o['popouts']=[];o['popoutSpots']={};i.scr=keep;h.place(i,'Top',.5,0);QTest.qWait(80)
raised=[];up=type(i).raise_;i.raise_=lambda:raised.append(1);i.showpanel('Tasks');check('the open main notch comes to the front',raised,raised);raised.clear();i.showpanel('');i.card('Hello');check('and so does a message',raised);i.activate('Dismiss');del i.raise_
h.pops.open('Tasks');h.pops.open('Notes');QTest.qWait(300);a,b=h.pops.on['Tasks'],h.pops.on['Notes']
# It works.
row=o['tasks'][0];a.activate(next(k for k in keysof(a) if k.startswith('row:done:Tasks:')));check('a task can be ticked in it',row[2]);o['notes'].insert(0,['Bread',3,False]);h.refresh();QTest.qWait(400);check('it follows changes made elsewhere','row:edit:Notes:2' in keysof(b),keysof(b))
def wheel(a,d):q=QPointF(250,200);app.sendEvent(a,QWheelEvent(q,QPointF(a.mapToGlobal(q.toPoint())),QPoint(),QPoint(0,d),Qt.NoButton,Qt.NoModifier,Qt.NoScrollPhase,False))
wheel(a,-120);check('its list turns by itself',a.page==1 and i.page==0,(a.page,i.page));moved=[];h.adjust=lambda *k:moved.append(k);h.pops.open('Calendar');QTest.qWait(300);wheel(h.pops.on['Calendar'],-120);check('the wheel over it leaves the volume alone',not moved)
a.card('Copied');check('messages show in the main notch',a.view=='Tasks' and not a.hud and i.hud=='Card' and i.text=='Copied',(a.view,i.hud));i.activate('Dismiss');h.meter(a,'Sound');check('a volume bar never replaces it',a.view=='Tasks' and not a.hud,a.hud)
h.pops.open('Timer');t=h.pops.on['Timer'];QTest.qWait(200);t.activate('Start');check('a timer started in it stays in view',t.isVisible() and t.view=='Timer' and bool(h.timer.until));h.timer.stop()
b.showpanel('Tasks');check('a step to another widget opens in the main notch',i.panel=='Tasks' and b.view=='Notes',(i.panel,b.view));i.showpanel('')
# Lists search on their own, and music has its own ways.
h.clips[:]=[['Milk bottle',time.time(),False],['Paper',time.time(),False]];h.pops.open('Clipboard');c=h.pops.on['Clipboard'];h.studio.editor=lambda *k,**n:'eggs';b.activate('Search');QTest.qWait(200);n_=len({k for k in keysof(b) if k.startswith('row:edit:Notes')});m_=sum('Clipboard' in k and k.startswith('row:') for k in keysof(c))
check('a search in the notes leaves the clipboard alone',n_==1 and m_>=2,(n_,m_));i.showpanel('Clipboard');QTest.qWait(50);i.showpanel('');check('and stays while the main notch shows another list',len({k for k in keysof(b) if k.startswith('row:edit:Notes')})==1);h.studio.editor=lambda *k,**n:'';b.activate('Search');h.pops.close('Clipboard')
o['media']=o['lyrics']=o['lyricsView']=True;h.track=dict(title='A song with quite a long title that does not fit in here at all',artist='B',playing=True,pos=1.,duration=200,app='X',seek=True,players=[],received=time.monotonic());h.pops.open('Lyrics');check('with the lyrics out the main notch opens on the player',i.default()!='Lyrics',i.default());h.pops.close('Lyrics')
h.pops.open('Home');m=h.pops.on['Home'];QTest.qWait(200);asked=[];m.menu=lambda at:asked.append('menu');h.studio.edit_slot=lambda j:asked.append(j);spots=[r for r,k in m.items if k.startswith('Shortcut ')]
if spots:mouse(m,QEvent.MouseButtonPress,m.mapToGlobal(((spots[0].center()+m.off)*m.zoom).toPoint()),Qt.RightButton)
check('a right click on a shortcut changes it',asked==[0],(asked,len(spots)))
h.track['playing']=False;QTest.qWait(900);one=m.grab().toImage();QTest.qWait(1300);two=m.grab().toImage();check('a paused title does not jump along',one==two);h.pops.close('Home');h.track={};o['media']=o['lyrics']=o['lyricsView']=False
# Not in recordings, from the first moment.
veils=[];real_veil=bridge.veil;bridge.veil=lambda w,on:veils.append((getattr(w,'kind',''),on));o['hideShare']='Always';h.handy.guard();h.pops.open('Weather');check('a new one is hidden from recordings at once',('Weather',True) in veils,veils[-3:]);h.pops.close('Weather');o['hideShare']=dict(handy.extras)['hideShare'];h.handy.guard();bridge.veil=real_veil
# It stays.
QCursor.setPos(200,900);keys[:]=[1];[h.loop() for _ in range(3)];keys[:]=[27];h.loop();keys.clear();QTest.qWait(1500);check('clicks elsewhere, Escape and time do not close it',a.isVisible() and b.isVisible())
read=[];h.job=lambda k,fn:read.append(k);h.pops.open('System');h.next.clear();h.read_panel();check('what it shows is kept up to date','stats' in read,read);h.pops.open('Devices') if 'Devices' in island.details else None;check('also the devices',h.handy.panel('Devices'));h.job=lambda *a:None
for v in ('System','Devices','Calendar','Timer'):h.pops.close(v)
# Dragging.
size=a.island().size();carry(a,QPoint(700,640));at=rect_(a).topLeft();check('it can be dragged',abs(rect_(a).center().x()-700)<30 and abs(rect_(a).y()+14-640)<30,rect_(a));h.refresh();QTest.qWait(300);check('and stays where it was put',(rect_(a).topLeft()-at).manhattanLength()<=2,(at,rect_(a).topLeft()))
carry(a,QPoint(1900,1070));check('never partly off the screen',full.contains(rect_(a)),rect_(a));carry(b,QPoint(-700,500));check('it can go to another display',LEFT.geometry().contains(rect_(b)) and b.scr is LEFT,rect_(b));there=rect_(b).topLeft()
clicked=[];h.menu=lambda *k:clicked.append('main');b.menu=lambda at:clicked.append('own');mouse(b,QEvent.MouseButtonPress,rect_(b).center(),Qt.RightButton);del b.menu;check('a right click has its own menu',clicked==['own'],clicked)
# Taken away while someone holds it.
g=b.island();at=QPoint(g.center().x(),g.y()+14);mouse(b,QEvent.MouseButtonPress,at);mouse(b,QEvent.MouseMove,at+QPoint(40,10));h.full.add(b.name);h.visibility();h.full.clear();h.visibility();QTest.qWait(60);was_=rect_(b).topLeft();mouse(b,QEvent.MouseMove,at+QPoint(300,200),Qt.NoButton);check('it does not stick to the pointer',(rect_(b).topLeft()-was_).manhattanLength()<=2 and not b.dragging,(was_,rect_(b).topLeft()));h.pops.put(b,QPoint(-700,500));there=rect_(b).topLeft()
# Full screen, hidden, unplugged.
h.full.add(b.name);h.visibility();check('it makes way for a full screen app',not b.isVisible() and a.isVisible());h.full.clear();h.visibility();check('and comes back',b.isVisible())
h.hidden=time.time()+3600;h.visibility();check('hiding Drift hides it too',not a.isVisible() and not b.isVisible());h.hidden=0;h.visibility();check('and it comes back as well',a.isVisible() and b.isVisible())
real=h.app;h.app=type('One',(),dict(screens=lambda s:[MAIN],primaryScreen=lambda s:MAIN,screenAt=lambda s,at:MAIN,__getattr__=lambda s,k:getattr(app,k)))()
h.sync();QTest.qWait(200);check('without its display it is on the one that is left',b.isVisible() and full.contains(rect_(b)),rect_(b));h.app=real;h.sync();QTest.qWait(200);check('and goes back when that returns',(rect_(b).topLeft()-there).manhattanLength()<=2,(there,rect_(b).topLeft()))
# Restart.
saved=json.loads(spot.read_text());was=rect_(a).topLeft();close(h);h=hub(**{k:saved[k] for k in ('popouts','popoutSpots')});QTest.qWait(500);a,b=h.pops.on.get('Tasks'),h.pops.on.get('Notes');i=h.windows['MAIN'];o=h.o
check('after a restart they are back in place',bool(a and b) and a.isVisible() and (rect_(a).topLeft()-was).manhattanLength()<=2 and (rect_(b).topLeft()-there).manhattanLength()<=2,(a and rect_(a),was,b and rect_(b),there))
# Closing.
a.activate('pop:close');gone=not a.isVisible();QTest.qWait(100);check('the cross closes it for good','Tasks' not in h.pops.on and gone and o['popouts']==['Notes'],o['popouts']);i.showpanel('Notes');QTest.qWait(500);check('in the notch the arrow shows it is out',i.tip('pop:Notes')=='Close its own notch',i.tip('pop:Notes'));i.activate('pop:Notes');check('and closes it',not h.pops.on and o['popouts']==[]);i.showpanel('')
h.pops.open('Notes');QTest.qWait(400);check('opened again it is where it was',(rect_(h.pops.on['Notes']).topLeft()-there).manhattanLength()<=2,rect_(h.pops.on['Notes']))
# Names.
import popout
said=[];real_label=island.label;island.label=popout.label=lambda p,x,y,w,h,s,*k,**n:(said.append(str(s)),real_label(p,x,y,w,h,s,*k,**n))[1];h.handy.gear=[dict(name='Headset',kind='Sound',level=60)];h.feed[:]=[(time.time(),'Mail','Hello')];o['alerts']=o['claude']=True;twice={}
for v in popout.kinds:
    if not h.pops.out(v):h.pops.open(v);QTest.qWait(250)
    w=h.pops.on[v];w.items=[];w.grab();said.clear();w.grab();n=said.count(w.title())
    if n!=1:twice[v]=n
    if v!='Notes':h.pops.close(v)
island.label=popout.label=real_label;check('no widget says its name twice',not twice,twice)
# Files.
h.pops.open('Shelf');c=h.pops.on['Shelf'];f=Path(room.name)/'a.txt';f.write_text('x');m=QMimeData();m.setUrls([QUrl.fromLocalFile(str(f))]);q=QPoint(200,120)
app.sendEvent(c,QDragEnterEvent(q,Qt.CopyAction,m,Qt.LeftButton,Qt.NoModifier));app.sendEvent(c,QDropEvent(QPointF(q),Qt.CopyAction,m,Qt.LeftButton,Qt.NoModifier));check('files can be dropped on the shelf',len(h.files)==1 and c.view=='Shelf',(h.files,c.view));check('and only there',not h.pops.on['Notes'].acceptDrops())
o['popouts']=['Nowhere','Tools',7,'Notes'];h.pops.sync();check('odd saved names do no harm',set(h.pops.on)<={'Notes'},list(h.pops.on));h.pops.stop();check('closing Drift closes them',not any(isinstance(w,island.Island) and w not in h.windows.values() and w.isVisible() for w in app.topLevelWidgets()))
# The main notch at a free place.
close(h);h=hub();i=h.windows['MAIN'];i.showpanel('Tasks');i.leaveAt=0;QTest.qWait(600);carry(i,QPoint(700,400),90);i.showpanel('');QTest.qWait(900);put,at=i.placement(),i.island().topLeft();saved=json.loads(spot.read_text())['positions'];close(h);h=hub(positions={**saved,'x':['Nowhere',0,0]});QTest.qWait(300);i=h.windows['MAIN'];h.save()
check('the main notch stays at a free place after a restart too',put[0]=='Free' and i.placement()==put and (i.island().topLeft()-at).manhattanLength()<=2 and json.loads(spot.read_text())['positions']==dict(MAIN=put),(put,i.placement(),at,i.island().topLeft()));close(h)
# A damaged file.
for n,broken in enumerate((dict(popouts=None),dict(popouts=5,popoutSpots=[]),dict(popouts=['Notes'],popoutSpots=dict(Notes=None)),dict(popouts=['Notes'],popoutSpots=dict(Notes=[MAIN.name(),float('nan'),1e9])),dict(tasks=None,notes=7))):
    try:h=hub(**broken);[h.pops.close(k) for k in list(h.pops.on)];h.loop();ok=h.o['popouts']==[] and isinstance(h.o['tasks'],list);why=h.o['popouts'];close(h)
    except Exception as ex:ok,why=False,repr(ex)
    check(f'a damaged file does not keep Drift from starting, {n+1}',ok,why)
try:
    h=hub(tasks=[None,'text',['only text'],['a','soon',False]],notes=[None,['a']],positions={'':None,'x':['Top']},companionWas=[['moko'],True]);h.loop();h.settings('Companion');h.pref.show_companion(True);i=h.windows[MAIN.name()];i.showpanel('Notes');i.grab();i.showpanel('Tasks');i.grab()
    ok=[r[0] for r in h.o['tasks']]==['only text','a'] and [r[0] for r in h.o['notes']]==['a'];why=(h.o['tasks'],h.o['notes']);h.pref.close();close(h)
except Exception as ex:ok,why=False,repr(ex)
check('damaged rows are repaired, and what can be read stays',ok,why)
print(f'{len(bad)} failed' if bad else 'Widgets live in their own notch',flush=True);os._exit(bool(bad))
