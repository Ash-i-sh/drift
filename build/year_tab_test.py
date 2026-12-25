"""The year tab in the notch and what stands behind it: its place among the tabs, its own notch, ticks by the name of a task, the log of the days, midnight, a disk that is full, rest, and the way into the planner."""
import os,sys,json,time,types,tempfile;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path[:0]=['app','build']
calls=[]
class Stand(types.ModuleType):
    """In place of app/yearview.py: the same names, and it writes down what it is asked."""
    SIZE=(500,284);moving=old=False
    def draw(self,i,p,w,h,k):calls.append(('draw',w,h,k));k.hit('open',0,0,w,h);k.hit('year:add',300,240,30,30);k.hit('tick:a1',20,60,24,24)
    def press(self,i,key):calls.append(('press',key));return key in ('open','add','tick:a1')
    def tip(self,i,x,y):return 'Tue 14 July: 3 done' if y>262 else ''
    def says(self,i,key):return ''
    def drop(self,i,id):calls.append(('drop',id,tasks.ticked(tasks.find(i.o['tasks'],id),dt.datetime.now())))
    def lively(self,i):return self.moving
    def stale(self,i):calls.append(('stale',));return self.old
    def turn(self,i,by):calls.append(('turn',by));return True
there=Path('app/yearview.py').is_file()
if not there:sys.modules['yearview']=Stand('yearview')
from film import Film,Clock,finish,app
from drift import *
import tasks,panels,island,report,daybook,year,native
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
from PySide6.QtCore import QPoint,QPointF,QEvent
from PySide6.QtGui import QMouseEvent,QHelpEvent
from PySide6.QtWidgets import QToolTip
from PySide6.QtTest import QTest
bad=[];caught=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more) if not ok else ''),flush=True);bad.append(text) if not ok else None
said=report.caught;report.caught=lambda ex,where='',*a:(caught.append((where,repr(ex))),said(ex,where,*a))[1] if where!='work forecast' else None
real=panels.yearview;stand=Stand('yearview');panels.yearview=stand;asked=lambda what:[c[1:] for c in calls if c[0]==what]
f=Film(size=(1180,620),music=False,season='Off',character='None');h=f.h;i=f.i;h.next.clear();h.job=lambda *a:None;o=h.o;now=lambda:dt.datetime.now();S=lambda d:d.timestamp()
new=lambda text,**more:tasks.make({**(tasks.read(text,now(),True) or dict(text=text)),**more},now());ids=lambda:[tasks.ident(r) for r in o['tasks']];TODAY=now().date().isoformat()   # Monday 14 December 2026, 10:09.
def put(*rows):o['tasks'][:]=rows;h.reminders.cards.clear();h.relay.items.clear();tasks.mark_ids(o['tasks']);h.refresh()
def beat(seconds=1):
    """The app does this all the time."""
    for _ in range(round(seconds)):Clock.at+=1;h.loop()
def keys(a=None):return [k for _,k in (a or i).items]
def open_(v):i.showpanel(v);i.leaveAt=0;f.run(.7,False)
# Its place.
check('the year stands right after the music for somebody new',i.tabs[:3]==['Home','Year','Timer'] and len(i.tabs)==8,i.tabs);check('and is called by its number',tabname('Year')=='2026' and i.tip('Year')=='2026 at a glance',(tabname('Year'),i.tip('Year')))
room=tempfile.TemporaryDirectory();spot=Path(room.name)/'c.json';base=dict(character='None',pet=False,season='Off',updates='Off',claude=False,media=False,hotkey=False,downloads=False,askedStart=True)
def start(clean=False,**saved):
    if clean:[a.unlink() for a in Path(room.name).iterdir()]
    if saved or clean:spot.write_text(json.dumps({**base,**saved}))
    g=Hub(app,spot);g.pulse.stop();g.tray.hide();g.job=lambda *a:None;return g
def stop(g):g.cleanup();[a.hide() for a in g.windows.values()];[t.stop() for t in g.findChildren(QTimer)]
g=start(tabs=['Tasks','Tools']);row=next(iter(g.windows.values())).tabs;check('somebody with an earlier Drift gets it too, the other tabs as they were',row==['Home','Year','Tasks','Tools'],row);g.change('tabs',['Tasks','Tools']);stop(g);g=start();row=next(iter(g.windows.values())).tabs;check('and who switches it off keeps it off',row==['Home','Tasks','Tools'],row);stop(g)
import importlib.util as util
found,mod=util.find_spec,sys.modules.pop('planner',None);util.find_spec=lambda name,*a:None if name=='planner' else found(name,*a)
g=start(tabs=None);row=next(iter(g.windows.values())).tabs;check('saved tabs that make no sense do no harm',row[:3]==['Home','Year','Timer'],row);check('without the file of the planner everything else is there',g.planner is None and not g.opens and g.save(),(g.planner,g.opens));stop(g);util.find_spec=found
class Broken(types.ModuleType):
    def Planner(self,*a):raise RuntimeError('no planner')
sys.modules['planner']=Broken('planner');g=start(tabs=[7,'Tasks']);row=next(iter(g.windows.values())).tabs;check('nor when only some of them do',row==['Home','Year','Tasks'],row);check('a planner that fails does not stop Drift either',g.planner is None and not g.opens and g.save() and any('no planner' in b for _,b in caught),caught);stop(g);caught.clear();del sys.modules['planner']
if mod:sys.modules['planner']=mod
crowded=[];o['motion']=False
for v in island.tabs+island.details:
    open_(v);i.grab();spots={k:r for r,k in i.items if r.y()<14};line=[spots[k] for k in [*i.tabs,'Settings'] if k in spots]
    if len(line)!=9 or spots['pop:'+v if 'pop:'+v in spots else 'pin:'+v if 'pin:'+v in spots else 'pin:Home'].right()>line[0].left()+1 or any(a.right()>b.left()+.5 for a,b in zip(line,line[1:])) or line[-1].right()>500:crowded.append(v)
o['motion']=True;check('nine places in the row, and none lies on another',not crowded,crowded);i.cycle(1);open_('Home');i.cycle(1);check('the wheel over the row goes there as well',i.panel=='Year',i.panel);i.cycle(-1);check('and back',i.panel=='Home',i.panel);keep=o['tabs'];o['tabs']=['Year','Tasks'];open_('Tasks');xs=[r.center().x() for r,k in i.items if k in ('Home','Year','Tasks','Settings')];check('with fewer tabs they have the room they always had',{round(b-a) for a,b in zip(xs,xs[1:])}=={38},xs);o['tabs']=keep
# Its panel.
calls.clear();open_('Year');kit=asked('draw')[-1][2];check('its panel has the size of the page',i.goal==(500,284) and asked('draw')[-1][:2]==(500,284),(i.goal,asked('draw')[-1][:2]))
check('and gets every tool it draws with',all(hasattr(kit,a) for a in ('fg','mut','acc','bg','ink','txt','btn','tile','ib','bar','badge','right','circle','hit','warm','wide','ring','flow','roll')),vars(kit).keys());at=lambda x,y:next((k for r,k in reversed(i.items) if r.contains(QPointF(x,y))),'')
check('the page may fill all of it, the tabs lie on top',[at(r.center().x(),r.center().y()) for r,k in i.items if k in i.tabs]==i.tabs and at(250,150)=='open',[at(r.center().x(),r.center().y()) for r,k in i.items if k in i.tabs])
i.showpanel('Tasks');i.leaveAt=0;f.run(.12,False);i.showpanel('Year');i.leaveAt=0;f.run(.12,False);i.grab();half=[at(r.center().x(),r.center().y()) for r,k in i.items if k in i.tabs];check('also while one gives way to the other',half==i.tabs and not caught,(half,caught));f.run(.7,False)
calls.clear();i.activate('open');i.activate('year:add');check('what is pressed in it comes back to it, by its own name',asked('press')==[('open',),('add',)],asked('press'));calls.clear();i.activate('Notes');check('the other tabs stay the other tabs',i.panel=='Notes',(i.panel,calls));open_('Year');i.activate('pin:Year');check('it can be the one that always opens',o['pinned']=='Year' and i.default()=='Year');i.activate('pin:Year')
def hover(x,y):
    z=i.zoom;q=QPointF((x+i.off.x())*z,(y+i.off.y())*z);app.sendEvent(i,QMouseEvent(QEvent.MouseMove,q,QPointF(i.mapToGlobal(q.toPoint())),Qt.NoButton,Qt.NoButton,Qt.NoModifier));return q.toPoint()
open_('Year');hover(200,275);check('a day says at once what it held',QToolTip.text()=='Tue 14 July: 3 done' and i.pointer and abs(i.pointer.x()-200)<1,(QToolTip.text(),i.pointer));q=hover(200,150);app.sendEvent(i,QHelpEvent(QEvent.ToolTip,q,i.mapToGlobal(q)));check('and a button what a click does',QToolTip.text()=='Open your tasks',QToolTip.text());h.opens=True;check('or opens',i.tip('open')=='Open the day' and i.tip('year:add')=='Add a task' and i.tip('tick:a1')=='Mark as done',(i.tip('open'),i.tip('year:add')));h.opens=False;QToolTip.hideText()
# What moves.
def frames(n,step=1/60):
    """Let its own clock run, and say how many frames there were before it stopped."""
    for j in range(n):
        if not i.frame.isActive():return j
        Clock.at+=step;i.animate()
    return n
i.showpanel('Year');i.leaveAt=0;i.wake();stand.moving=True;check('while a thing on it moves there are frames',frames(200)==200 and i.frame.interval()==33,(i.frame.isActive(),i.frame.interval()));o['motion']=False;check('none with motion off',frames(200)<5);o['motion']=True;i.refresh();check('and they come back with it',i.frame.isActive());i.showpanel('');i.wake();check('closed, nothing runs on',frames(400)<400,i.view)
stand.moving=False;i.showpanel('Year');i.leaveAt=0;i.wake();check('nor when nothing moves',frames(400)<400);f.run(1,False)
def looks(seconds):
    """How often the app paints it again by itself, with nobody near."""
    n=[0];keep=i.repaint_area;i.inside=False;i.repaint_area=lambda *a:(n.__setitem__(0,n[0]+1),keep(*a))[1];i.leaveAt=0;i.wake();h.loop();frames(400);n[0]=0;calls.clear()
    for _ in range(seconds):Clock.at+=1;i.leaveAt=0;h.loop();frames(400)
    i.repaint_area=keep;return n[0],len(asked('stale'))
calm=looks(6);stand.old=True;fresh=looks(6);stand.old=False;check('at rest it is asked once a second and painted only when something changed',calm[0]==0 and calm[1]>=5 and fresh[0]>=5,(calm,fresh))
i.leaveAt=0;calls.clear();i.held=None;i.browse([1],[1]);i.browse([],[]);i.browse([1],[1]);i.browse([1],[]);i.browse([-1],[-1]);check('the keys left and right turn its pages, each press once',asked('turn')==[(1,),(-1,)],asked('turn'));i.held=None;check('a test never looks at the real keyboard',island.arrows()==([],[]),island.arrows());i.showpanel('');f.run(1,False)
# The planner: missing, there, and prepared.
put(new('Send the invoice, at 3pm'));open_('Year');h.opens=False;h.openday(i);check('without the planner the day opens as the list of tasks',i.panel=='Tasks',i.panel);log=[]
class Plan:
    up=shown=False;want=None
    def ready(self):log.append('ready')
    def open(self,screen):log.append(('open',screen,self.want))
    def hide(self):log.append('hide')
    def stop(self):log.append('stop')
    def nudge(self):log.append('nudge')
was=h.planner,h.opens;h.planner=Plan();h.opens=True;open_('Year');h.openday(i);check('with it the window opens on the screen that was clicked, and the notch closes',log and ('open',i.scr,None) in log and not i.panel,(log,i.panel));log.clear();h.openday(i,'year');check('it is told where to go',('open',i.scr,dict(view='year')) in log,log);h.planner.want=None
log.clear();h.prepare();check('a test never starts the real window','ready' not in log,log);name=QApplication.platformName;QApplication.platformName=staticmethod(lambda:'windows');h.prepare();QApplication.platformName=staticmethod(name);check('on a real screen it is prepared',log==['ready'],log)
i.showpanel('');QTest.qWait(450);told=[];h.prepare=lambda:told.append(1);i.showpanel('Year');QTest.qWait(200);early=len(told);QTest.qWait(500);check('a moment after the tab opens',(early,len(told))==(0,1),(early,told));i.showpanel('Year');i.showpanel('');QTest.qWait(600);check('but not when somebody only passes by',len(told)==1,told);del h.prepare
log.clear();h.save();h.refresh();check('it hears of every change','nudge' in log and log.count('nudge')>=2,log);h.planner,h.opens=was
# Ticks go by the name of the task, never by its place in the list.
put(new('Call Meera'),new('Send the invoice'),new('Buy milk'));open_('Tasks');a,b,c=o['tasks'];A,B,C=ids();check('every button in the list carries the name of its task',{k for k in keys() if k.startswith('row:done')}=={f'row:done:Tasks:{n}' for n in (A,B,C)} and all(f'row:{q}:Tasks:{B}' in keys() for q in ('edit','focus','remove')),keys())
o['tasks'].insert(0,new('Made in the other window'));o['tasks'].remove(c);i.activate(f'row:done:Tasks:{B}');check('so a change elsewhere cannot tick the wrong one',b[2] and not a[2] and not o['tasks'][0][2],o['tasks']);i.activate(f'row:remove:Tasks:{C}');i.activate(f'row:done:Tasks:{C}');i.activate('row:done:Tasks:1');check('one that is gone does nothing',len(o['tasks'])==3 and sum(r[2] for r in o['tasks'])==1,o['tasks'])
check('what is done stands in the day',[d[:2]+d[3:] for d in h.daybook.day(TODAY)['done']]==[[B,'Send the invoice',30]] and h.daybook.day(TODAY)['done'][0][2]==tasks.info(b)['doneAt'],h.daybook.day(TODAY));h.daybook.flush();check('and on the disk',json.loads(h.path.with_name('planner.json').read_text())['days'][TODAY]['done'][0][0]==B)
r=h.tick(B,True);check('a tick says how it should be, so twice is once',b[2] and r['ok'] and not r['changed'] and len(h.daybook.day(TODAY)['done'])==1,r);i.activate(f'row:done:Tasks:{B}');check('taken back it leaves the day',not b[2] and not h.daybook.day(TODAY)['done'],h.daybook.day(TODAY));r=h.tick('gone',True);check('an unknown one is said to be gone',r['ok'] is False and r['error']=='gone',r)
put(*[new(f'Task {n}') for n in range(50)]);t0=time.process_time();[h.tick(k,True) for k in ids()];o['tasks'][:]=[new(f'More {n}') for n in range(50)];[h.tick(k,True) for k in ids()];check('100 ticks are 100 entries',len(h.daybook.day(TODAY)['done'])==100 and len({d[0] for d in h.daybook.day(TODAY)['done']})==100,len(h.daybook.day(TODAY)['done']));print(f'     100 ticks took {(time.process_time()-t0)*10:.1f} ms each');[h.daybook.unmark(d[0],TODAY) for d in h.daybook.day(TODAY)['done']]
pill=new('Take medicine every day at 9pm');put(pill);k=ids()[0];due=pill[1];h.tick(k,True);first=len(h.daybook.day(TODAY)['done']),pill[1]>due;h.tick(k,True);h.tick(k,False);check('one that repeats is done today and moves on, once',first==(1,True) and pill[1]==due and not h.daybook.day(TODAY)['done'],(first,pill))
calls.clear();h.pops.open('Year');y=h.pops.on['Year'];open_('Year');h.tick(k,True);check('it is seen done in every notch that shows the year, while the row still stands',asked('drop')==[(k,False)]*2,asked('drop'));calls.clear();h.tick(k,False);check('and none when it is taken back',not asked('drop'))
# The reminder in the second notch.
put(new('Call Sam at 10:10am'));beat(120);h.reminders.tick();s=next((s for s in h.relay.items if s.source=='Tasks'),None);check('a reminder comes',bool(s));s and h.relay.answer(s,'done');check('Done there is written down as well',o['tasks'][0][2] and [d[1] for d in h.daybook.day(TODAY)['done']]==['Call Sam'] and not h.relay.items,(o['tasks'],h.daybook.day(TODAY)))
# Its own notch.
check('it has a notch of its own, with its number',y.isVisible() and y.view=='Year' and y.title()=='2026' and y.goal==(500,284) and 'pop:close' in (y.grab(),keys(y))[1],(y.title(),y.goal));stand.moving=True;y.inside=False;y.lively=0;still=y.alive();y.inside=True;check('there things move while somebody is with it',not still and y.alive(),(still,y.alive()));stand.moving=False;y.inside=False;y.activate('open');check('and it is pressed there too',('open',) in asked('press'));h.pops.close('Year')
# Midnight, and the turn of the year.
o['water']=5;o['date']=TODAY;o['focuslog'][TODAY]=1800;done=len(h.daybook.day(TODAY)['done']);put(new('Late'));k=ids()[0];Clock.at+=S(dt.datetime(2026,12,14,23,59,57))-S(now());h.loop();h.tick(k,True);beat(5);d=h.daybook.day(TODAY);check('at midnight the water and the focus stay in the day that ends',(d['water'],d['focus'],len(d['done']),o['water'],o['date'])==(5,1800,done+1,0,'2026-12-15'),(d,o['water'],o['date']))
h.tick(k,False);check('taken back after midnight it leaves the day it was in',len(h.daybook.day(TODAY)['done'])==done,h.daybook.day(TODAY));h.drink();h.drink();h.drink(-1);check('a glass is in the log at once, and can be taken back',o['water']==1 and h.daybook.day('2026-12-15')['water']==1,(o['water'],h.daybook.day('2026-12-15')));h.drink(-5);check('but never below none',o['water']==0)
open_('Year');names=[];label_=island.label;island.label=lambda p,x,y,w,h_,s,*a,**n:(names.append(str(s)),label_(p,x,y,w,h_,s,*a,**n))[1];i.grab();Clock.at+=S(dt.datetime(2026,12,31,23,59,57))-S(now());h.loop();one=list(names);names.clear();beat(5);i.grab();check('on 1 January it has its new name by itself','2026' in one and '2027' in names and '2026' not in names and i.tip('Year')=='2027 at a glance',(one[:4],names[:4]));island.label=label_
# A disk that is full.
put(new('Pay the rent'));check('a save says that it worked',h.save() is True and h.stored);good=h.path;h.path=Path(room.name)/'nowhere'/'c.json';check('and when it did not',h.save() is False and not h.stored);check('not everybody has to know at once',not h.relay.items,h.relay.items);beat(4);s=next((s for s in h.relay.items if s.title=='Not saved'),None);check('the notch says it as long as it lasts',s is not None and s.body.startswith('The disk may be full.') and not s.expire,h.relay.items);f.run(2,False);im=f.shot();r=i.sigrect();at=lambda x,y:im.pixelColor(round((f.focus-i.w/2+r.x()+x)*f.zoom),round((r.y()+y)*f.zoom)).lightness();shine=max(at(x/2,y/2) for x in range(120,300) for y in range(70,96));check('in full brightness, though it is short',shine>235,shine);beat(30);check('once',sum(a.title=='Not saved' for a in h.relay.items)==1 and sum('Not saved' in b for _,b in h.studio.inbox)==1,h.studio.inbox)
h.path=good;beat(4);check('until it works again',h.stored and not h.relay.items and json.loads(good.read_text())['tasks'][0][0]=='Pay the rent',(h.stored,h.relay.items));swap=h.daybook.save;h.daybook.save=lambda *a:False;check('the log of the days counts too',h.save() is False);h.daybook.save=swap;check('and is saved with it',h.save())
# What a row holds beyond what this version knows.
o['notes'][:]=[['Eggs',1,True,{'color':'blue'},7]];h.studio.editor=lambda *a,**k:'Eggs and milk';h.studio.entry('Notes',0);check('a note that is changed keeps the parts nobody here knows',o['notes'][0][0]=='Eggs and milk' and o['notes'][0][2:]==[True,{'color':'blue'},7] and o['notes'][0][1]>1,o['notes'])
def other(*a,**k):o['notes'].insert(0,['From elsewhere',2,False]);return 'Eggs, milk and bread'
h.studio.editor=other;h.studio.entry('Notes',0);check('also when the list changed while somebody was writing',[n[0] for n in o['notes']]==['From elsewhere','Eggs, milk and bread'],o['notes'])
from task_window import TaskWindow
t=new('Call Sam');put(t,new('Other'));x=tasks.info(t);x.update(mins=75,tomorrow='kept',goal='g1');k=ids()[0];w=TaskWindow(h,t);w.text.setText('Call Sam tomorrow at 5pm');w.accept();check('a task too',tasks.info(o['tasks'][0])['tomorrow']=='kept' and tasks.length(t)==75 and ids()[0]==k and dt.datetime.fromtimestamp(t[1]).hour==17,t)
w=TaskWindow(h,t);w.text.setText('Call Sam and Anna');o['tasks'].remove(t);w.accept();check('one that was taken away meanwhile is not lost',[r[0] for r in o['tasks']]==['Call Sam and Anna','Other'],o['tasks'])
twin=json.loads(json.dumps(o['tasks'][0]));w=TaskWindow(h,o['tasks'][0]);w.text.setText('Call Anna');o['tasks'][0]=twin;w.accept();check('nor one that was put back by the other window',[r[0] for r in o['tasks']]==['Call Anna','Other'],o['tasks'])
b=new("Anna's birthday every year on 14 july at 9am");put(b);w=TaskWindow(h,b);check('a yearly one opens in the task window',w.plan()['repeat']=='yearly' and (w.plan()['day'],w.plan()['month'])==(14,7) and not w.rows['moon'].isHidden() and not w.rows['dom'].isHidden(),w.plan());w.moon.picked.emit(8);w.accept();check('and can be changed there',tasks.info(b)['month']==8 and dt.datetime.fromtimestamp(b[1]).month==8,b);w=TaskWindow(h);w.text.setText('Party every year on 14 july');check('and typed',w.said.text().startswith('Every year on 14 July at 09:00.'),w.said.text());w.reject()
# The forecast.
sky=dict(now=dict(weather_code=0,is_day=1,temperature_2m=20.,apparent_temperature=20.,wind_speed_10m=3),place='Mumbai, IN',lat=19.08,lon=72.88,sky=[],hours=[],days=[]);o['city']='Mumbai';h.studio.fetch_weather();h.receive('forecast',dict(sky),None);h.receive('forecast',None,OSError('offline'));check('a lost connection leaves the forecast that is there',h.studio.weather==sky and h.studio.skytime-time.time()<=600,h.studio.weather);Clock.at+=7*3600;h.receive('forecast',None,OSError('offline'));check('but not for half a day',h.studio.weather is None and 'connection' in h.studio.status,h.studio.weather)
asked_=[];h.job=lambda k,fn:(asked_.append(k),h.queued.add(k));h.studio.fetch_weather();o['city']='London';h.studio.weather=None;h.studio.fetch_weather();h.receive('forecast',dict(sky),None);check('an answer for the city before is not taken for the new one',h.studio.weather is None and asked_.count('forecast')>=2,(h.studio.weather,asked_));h.queued.clear();h.job=lambda *a:None;o['city']='';h.studio.weather=None
# Rest.
put();i.showpanel('');f.run(1,False);o.update(drink=30,start=0,end=24);h.due['drink']=time.time()+60;M=dict(start=time.time()+240,end=time.time()+1800,title='Team call',link='',room='');h.handy.meet.urls=['x'];h.handy.meet.due=1e12;h.handy.meet.rows=[M];h.handy.meet.told.clear();o['meetLead']=5
h.rest(300);check('a rest begins at once',h.quiet and h.resting>time.time()+299 and h.hushed() and h.hushed('water') and h.hushed('meeting',200) and not h.hushed('meeting',120));beat(100);check('reminders wait, and a meeting that is still minutes away',not i.hud and not h.relay.items,(i.hud,h.relay.items));beat(25);check('two minutes before, it comes through',[s.title for s in h.relay.items]==['Team call'],h.relay.items);check('and the rest goes on',h.quiet and h.hushed())
h.relay.items.clear();day_=now().date().isoformat();h.rested(135);check('what was rested is written down',h.daybook.day(day_)['rest']==135 and not h.resting,h.daybook.day(day_));beat(3);check('then the glass of water is due',not h.quiet and i.hud=='Card' and i.text=='Water break',(h.quiet,i.hud,i.text));i.activate('Dismiss');h.rest(60);beat(62);check('a rest nobody ended is over by itself',not h.resting and not h.quiet and not h.hushed());h.handy.meet.rows=[];h.handy.meet.urls=[];o['drink']=0
# The buttons of the three lines.
put(new('Send the invoice'),new('Other'));k=ids()[0];r=h.follow(dict(label='Start',act='focus.start',id=k,mins=45),i);check('Start starts the timer on that task',r and h.timer.total==2700 and h.studio.focusTask=='Send the invoice' and h.studio.focusId==k,(h.timer.total,h.studio.focusTask));h.timer.stop();open_('Tasks');i.activate(f'row:focus:Tasks:{ids()[1]}');check('and so does the list, for the one that was picked',h.studio.focusId==ids()[1] and i.panel=='Timer',h.studio.focusId)
check('one that is gone starts nothing',not h.follow(dict(act='focus.start',id='gone',mins=45),i) and not h.timer.total);went=[];h.handy.meet.join=lambda m:went.append(m['title']);M=dict(start=time.time()+240,end=time.time()+1800,title='Team call',link='x',room='');h.handy.meet.rows=[M];h.follow(dict(act='meeting.join',key=h.handy.meet.key(M)),i);check('Join opens the meeting',went==['Team call'],went);del h.handy.meet.join;h.handy.meet.rows=[]
h.follow(dict(act='rest.begin',session='minute',seconds=60),i);check('without the planner a rest is a break',h.timer.total==60 and h.timer.label=='Break',(h.timer.total,h.timer.label));h.timer.stop();h.planner=Plan();h.opens=True;log.clear();h.follow(dict(act='rest.begin',session='minute',seconds=60),i);check('with it the session opens there',('open',i.scr,dict(view='rest',session='minute',seconds=60)) in log and not h.timer.total,log);h.planner,h.opens=was
h.follow(dict(act='task.add',text="Anna's birthday on 14 July at 9am"),i);check('Remind me adds a task',o['tasks'][0][0]=="Anna's birthday" and dt.datetime.fromtimestamp(o['tasks'][0][1]).strftime('%d %m %H')=='14 07 09' and len(set(ids()))==3,o['tasks'][0]);check('a button nobody knows does no harm',h.follow(dict(act='fly'),i) is False and h.follow(None,i) is False)
# Settings.
h.settings('Notch');names=[a.names for a in h.pref.findChildren(__import__('controls').Chips)];check('it can be switched on and off in the settings',names and names[0][0]=='Year',names);chips=h.pref.findChildren(__import__('controls').Chips)[0];m=chips.spots;check('under its number, and the names have room',m[0].width()<90 and len({r.y() for r in m})<=2,m);chips.changed.emit([k for k in chips.on if k!='Year']);check('off is off','Year' not in i.tabs and 'Year' not in o['tabs'],i.tabs);h.change('tabs',list(defaults['tabs']));pick=[a for a in h.pref.findChildren(__import__('controls').Choice) if any(str(v)=='Year' for v,_ in a.choices)];check('and be the widget Drift opens on',pick and dict(pick[0].choices)['Year']==tabname('Year'),pick);h.pref.close()
# With its real pages.
if there:
    panels.yearview=real;caught.clear();check('its size is the one the notch expects',real.SIZE==(500,284),real.SIZE)
    put(new('Send the invoice',date=now().date().isoformat(),at=min(1430,now().hour*60+90),deadline=True),new('Water the plants'),new('Call Meera about Sunday'));open_('Year');i.grab();check('it draws',not caught,caught);own=[k for k in keys() if k not in i.tabs and k not in ('Settings','Companion','pin:Year','pop:Year')];check('it can be opened, and leads to its pages','open' in own and [k[5:] for k in own if k[:5]=='page:']==['now','habits','health','week','year'],own);mute=[k for k in own if not i.tip(k)];check('everything in it says what it does',not mute,mute)
    k=next((k for k in own if 'tick:' in k),'');check('one of the tasks is there to be done',k,own)
    if k:
        n=len(h.daybook.day(now().date().isoformat())['done']);i.activate(k);check('its button ticks the task',tasks.ticked(tasks.find(o['tasks'],k.split(':')[-1]),now()) and len(h.daybook.day(now().date().isoformat())['done'])==n+1,k)
        for _ in range(180):f.run(1/60,False);i.grab()
        check('and it goes without an accident',not caught,caught)
    i.activate(next(k for k in own if k.endswith('open')));check('without the planner it opens the tasks',i.panel=='Tasks',i.panel);h.pops.open('Year');y=h.pops.on['Year'];y.grab();check('it draws in its own notch',not caught,caught);h.pops.close('Year')
else:check('app/yearview.py is there',False,'not written yet: only its stand-in was tested')
check('nothing went wrong while drawing',not caught,caught)
print(f'{len(bad)} failed' if bad else 'The year tab works',flush=True);finish(bool(bad))
