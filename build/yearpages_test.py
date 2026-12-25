"""The pages of the year tab: Now, Habits, Health, Home, Money, Week, Goals, Year. How they turn, what every press does and how it is taken back, and that nothing is painted while nothing moves.

    toolchain/py/python.exe build/yearpages_test.py          (yearview_test.py looks at the drawing: how well it reads and how long it takes)"""
import os,sys,re,math,random;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ.setdefault('QT_QPA_FONTDIR','C:/Windows/Fonts') if sys.platform=='win32' else None;sys.path[:0]=['app','build']
from film import Film,Clock,finish,app,real
from drift import *
import tasks,report,year,trackers,island,home as house
import yearview as Y,yearpages as P
from PySide6.QtCore import QPointF,QPoint
from PySide6.QtGui import QImage,QWheelEvent
from PySide6.QtTest import QTest
bad=[];caught=[];took=real[1]()
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more)[:900] if not ok else ''),flush=True);bad.append(text) if not ok else None
report.caught=lambda ex,where='',*a:caught.append((where,repr(ex)))
f=Film(size=(500,284),zoom=1,music=False,season='Off',character='None',clock24=True,start=8,end=22,tabs=['Year','Home','Tasks','Timer']);h,i=f.h,f.i;h.job=lambda *a:None;o=h.o;b=h.daybook;h.next.clear()
h.opens=True;asked=[];h.openday=lambda i_,view='',**m:asked.append((view,m));now=lambda:dt.datetime.now();iso=lambda n=0:(now().date()+dt.timedelta(n)).isoformat()
def at(*a):Clock.base=dt.datetime(*a).timestamp()-Clock.at;o['date']=iso()   # The glasses of water belong to the day Drift was started on, else the test fails on any other day.
def new(text,**more):r=tasks.make(dict(text=text,**{k:v for k,v in more.items() if k!='mins'}),now());r[3]['mins']=more.get('mins',30);return r
HABITS='Read 20 minutes','Morning walk','Water the plants','Stretch before bed','Practise the guitar','Call mum','Swim','Tidy the desk','Write a postcard','Feed the birds','Early night'
def topics(items=0,cash=False):
    """Things at home and money, made with the commands of the planner."""
    w=house.Work(h);b.home.clear();b.money.clear();b.sight.clear();b.turn+=1;ev=lambda n:dict(type='every',n=n,unit='days')
    rows=[dict(kind='plant',name='Fern by the window',rhythm=ev(4)),dict(kind='chore',name='Change the bed linen',rhythm=ev(14)),dict(kind='bill',name='Electricity',rhythm=dict(type='month',day=27),amount=1240),dict(kind='person',name='Grandmother',rhythm=ev(14)),dict(kind='own',name='Boiler check',rhythm=dict(type='year',month=2,day=2)),dict(kind='trip',name='Goa',rhythm=dict(type='once',date=iso(16)))][:items]
    ids=[house.act(w,'home.new',a)['id'] for a in rows]
    for id,back in list(zip(ids,(5,15,0,12))):back and house.act(w,'home.change',dict(id=id,last=iso(-back)))
    if cash:house.act(w,'money.set',dict(on=True,hide=cash=='hide',budget=24000,unit='\u20b9'));house.act(w,'spend.add',dict(amount=180,text='lunch',date=iso()));house.act(w,'jar.put',dict(id=house.act(w,'jar.new',dict(name='A new bicycle',goal=20000))['id'],amount=9000))
def nothing():b.news.clear();[a.clear() for a in (b.days,b.log,b.goals,b.trackers,b.look,b.home,b.money,b.books)];b.turn+=1;o['tasks'][:]=[];o['water']=0;h.handy.meet.rows=[];topics();h.refresh()
def much(habits=8,goals=3,items=6,cash=True):
    nothing();r=random.Random(4);today=now().date();rows=[new(a,repeat='daily',at=1260,mins=20) for a in HABITS[:habits]];tasks.mark_ids(rows)
    for n in range(120,0,-1):
        d=today-dt.timedelta(n);noon=dt.datetime.combine(d,dt.time(12)).timestamp();b.days[d.isoformat()]=dict(done=[[tasks.ident(a),a[0],int(noon+60*j),20] for j,a in enumerate(rows) if r.random()<.8 or n<9 and not j],focus=1500*(n%3),water=5,rest=60*(n%4),line='',track=dict(sleep=[-40,400],mood=1+n%5,energy=1+n%4))
    b.turn+=1;day=lambda n,h_,m=0:dict(date=iso(n),at=60*h_+m)
    rows+=[new('Send the draft',mins=45,**day(0,16)),new('Buy bread',mins=15,**day(0,18,30)),new('Pay the rent',mins=10,**day(1,12)),new('Long walk by the river',mins=90,**day(2,10,30)),new('Sort the photos')];o['tasks'][:]=rows;tasks.mark_ids(o['tasks'])
    trackers.change(h,'medicine',on=True,parts=['Morning','Noon','Evening']);[trackers.change(h,k,on=False) for k in ('focus','rest')];trackers.put(h,'sleep',iso(),[-30,410]);o['water']=3;b.count(iso(),focus=3000,rest=240)
    for name,n,done in (('Fix the balcony',5,1),('Learn to swim',6,4),('Read twelve books',12,9),('Visit Grandma',3,0),('Plant a tree',2,1),('Learn to bake',4,2))[:goals]:
        id=trackers.set_goal(h,dict(name=name,date='2027-01-30',steps=[dict(text=f'Step {j+1}') for j in range(n)]))
        for s in trackers.steps(trackers.goal(h,id))[:done]:trackers.step(h,id,s['id'],True)
    t=lambda n,h_,m=0:dt.datetime.combine(today+dt.timedelta(n),dt.time(h_,m)).timestamp();h.handy.meet.rows=[dict(start=t(0,14),end=t(0,15),title='Weekly planning',room='',link='https://x.test/1'),dict(start=t(4,11),end=t(4,11,45),title='Dentist',room='',link='')]
    topics(items,cash);h.refresh()
def run(seconds):
    """The notch as it is on the screen: a picture for every step."""
    for _ in range(max(1,round(seconds*30))):i.leaveAt=0;f.step();f.step();f.shot('#808080')
def open_():i.showpanel('Year');i.leaveAt=0;run(.5)
bk=lambda:P.book(i);leaf=lambda:bk().leaves[P.page(i)]
def go(name,wait=.6,**m):P.go(i,name,**m);run(wait);return bk().leaves.get(name)
def keys():i.items.clear();f.shot('#808080');return [k for r,k in i.items if k.removeprefix('year:').partition(':')[0] in i.parts]
def rect_(key):keys();return next(r for r,k in reversed(i.items) if k==key)
def said():Y.heard=[];f.shot('#808080');a=Y.heard;Y.heard=None;return a
words=lambda:[t for t,_,_ in said()]
def press(key,wait=.15):i.activate(key);run(wait)
def point(x=None,y=0):f.seen=float(x is not None);f.at=[x or 0.,float(y)] if x is not None else [250.,420.];i.pointer=QPointF(x,y) if x is not None else None;i.hot='' if x is None else i.hot;x is not None and P.tip(i,x,y);run(.2)
def wheel(y=-120,x=0,pixel=0,phase=Qt.NoScrollPhase,where=(200,150),mod=Qt.NoModifier,to=None):
    w=to or i;p=(QPointF(*where)+w.off)*w.zoom;w.wheelEvent(QWheelEvent(p,QPointF(w.mapToGlobal(p.toPoint())),QPoint(x,y) if pixel else QPoint(0,0),QPoint(x,y) if not pixel else QPoint(0,0),Qt.NoButton,mod,phase,False))
at(2026,12,24,10,12);much();open_()
# The names at the top.
spots=[]
for n in P.PAGES:go(n);spots.append([(k,rect_(k).x(),rect_(k).right()) for k in keys() if k[:5]=='page:'])
check('eight names on every page, always at the same place',len(P.PAGES)==8 and all(a==spots[0] and len(a)==8 for a in spots),spots[:2]);check('none lies on another, and the way into the planner has its room',all(a[2]<=c[1]+.1 for a,c in zip(spots[0],spots[0][1:])) and spots[0][-1][2]<=rect_('open').x()+.1,(spots[0],rect_('open')))
check('every page draws without a mistake',not caught,caught)
for n,to in zip(P.PAGES,('today','habits','health','home','money','week','goals','year')):go(n,.1);asked.clear();press('open',.05);check(f'the button leads into the planner from {n}',asked==[(to,{})],asked)
press('page:health',.5);check('a click on a name turns the page',P.page(i)=='health');i.showpanel('');run(1.);i.yearbook=None;open_();check('it opens on the page used last',P.page(i)=='health' and b.look['page']=='health',P.page(i))
b.look['page']='life';i.yearbook=None;check('a page kept under its old name is found again',P.page(i)=='health',P.page(i));b.money.clear();b.turn+=1;run(1.2);k=keys();check('Money is there only when somebody wants it','page:money' not in k and 'page:home' in k and 'Planner' in words(),k);b.look['page']='money';i.yearbook=None;check('and leads to Now when it is not',P.page(i)=='now');much();i.yearbook=None;run(.1)
def every(wait=.4):
    """What has no words to say what it does, on every page."""
    out={}
    for n in P.PAGES:go(n,wait);out[n]=[k for k in keys() if not (i.tip(k) or P.tip(i,rect_(k).center().x(),rect_(k).center().y()))]
    return {n:a for n,a in out.items() if a}
a=every();check('everything says what it does',not a,a)
small=[]
for n in P.PAGES:go(n,.3);keys();small+=[(n,k,r.width(),r.height()) for r,k in i.items if k.partition(':')[0] in i.parts and min(r.width(),r.height())<28]
check('nothing that can be pressed is smaller than 28',not small,small)
lost=[];got=[];press_,i.press=i.press,got.append
for n in P.PAGES:
    go(n,.3)
    for k in dict.fromkeys(keys()):
        got.clear();r=rect_(k);QTest.mouseClick(i,Qt.LeftButton,Qt.NoModifier,((r.center()+i.off)*i.zoom).toPoint())
        if got!=[k]:lost.append((n,k,got[:]))
i.press=press_;check('a click of the mouse on each of them reaches it',not lost,lost)
# The wheel and the keys.
moved=[];h.adjust=lambda *a:moved.append(a);go('now');wheel();check('one click of the wheel turns one page',P.page(i)=='habits',P.page(i));wheel(-240);check('two clicks turn two',P.page(i)=='home',P.page(i));wheel(-1200);check('it ends at the last',P.page(i)=='year',P.page(i));wheel(2400);check('and at the first',P.page(i)=='now',P.page(i));check('the volume stays as it is',not moved,moved)
wheel(mod=Qt.ShiftModifier);check('with Shift the wheel still belongs to the light',moved and moved[0][1] and P.page(i)=='now',moved);at_=i.panel;wheel(where=(200,20));check('over the row at the top it turns the tabs',i.panel!=at_ and P.page(i)=='now',i.panel);open_();go('now',.3)
wheel(-20,pixel=1,phase=Qt.ScrollBegin);[wheel(-20,pixel=1,phase=Qt.ScrollUpdate) for _ in range(12)];check('fingers turn one page however far they go',P.page(i)=='habits',P.page(i));wheel(-90,pixel=1,phase=Qt.ScrollMomentum);check('what rolls on afterwards turns nothing',P.page(i)=='habits');wheel(0,-70,pixel=1,phase=Qt.ScrollBegin);check('sideways works too',P.page(i)=='health',P.page(i))
go('now',.3);i.held=None;i.browse([1],[1]);check('a key that was down before the pointer came turns nothing',P.page(i)=='now');i.browse([],[]);i.browse([1],[1]);check('Right turns a page',P.page(i)=='habits');[i.browse([1],[]) for _ in range(9)];check('held down it turns no more',P.page(i)=='habits');i.browse([],[]);i.browse([],[1]);check('a short press between two looks counts',P.page(i)=='health');i.browse([],[]);i.browse([-1],[]);check('Left turns back',P.page(i)=='habits');i.held=None
# Turning: from everywhere to everywhere.
slow=[]
for a in P.PAGES:
    for c in P.PAGES[::2] if a in P.PAGES[1::2] else P.PAGES[1::2]:
        P.go(i,a);run(.1);P.go(i,c);n=0
        while not (bk().last==c and bk().was is None and not bk().moving) and n<90:run(1/30);n+=1
        if n>30:slow.append((a,c,n))
check('every page has come and rests within a second',not slow,slow)
go('now');P.go(i,'habits');run(.1);P.go(i,'goals');run(.1);P.go(i,'now');run(.06);P.go(i,'year');run(.8);check('a turn can be changed on its way',bk().last=='year' and bk().was is None and not caught,(bk().last,caught))
# Now.
a=go('now');w=words();check('one thing matters, and what can be done in passing stands beside it',a.scene and a.scene.title in ' '.join(w) and [q.kind for q in a.side]==['water','habit','date'] and 'Tomorrow' in w,w);main=[k for k in keys() if k[:3]=='do:' or k[:4]=='tick'];check('it has its button',main,keys())
press('thing:water');check('a glass of water with one touch',o['water']==4 and '4 of 8 glasses' in words() and 'set:undo' in keys(),(o['water'],words()));press('set:undo');check('and back',o['water']==3 and '3 of 8 glasses' in words() and 'set:undo' not in keys(),o['water'])
id=next(k for k in keys() if k[:6]=='habit:')[6:];row=tasks.find(o['tasks'],id);press('habit:'+id,.3);check('the habit beside it is done and stays to be seen',tasks.ticked(row,now()) and row[0] in ' '.join(words()),words());run(2.2);check('then the next one stands there','habit:'+id not in keys() and any(k[:6]=='habit:' for k in keys()),keys());press('set:undo',.3);check('it can be taken back too',not tasks.ticked(row,now()))
o['tasks'][:]=[a for a in o['tasks'] if a[0] in ('Send the draft',)];h.handy.meet.rows=[];at(2026,12,24,16,2);h.refresh();run(1.2);a=leaf();id=a.scene.id;check('a task that is due is the thing itself',id and a.scene.title=='Send the draft' and 'tick:'+id in keys(),(a.scene,keys()));press('tick:'+id,.3);check('ticked, it is struck and still there',tasks.ticked(tasks.find(o['tasks'],id),now()) and 'Send the draft' in ' '.join(words()),words());run(1.2);check('then it makes room','Send the draft' not in ' '.join(words()),words());press('set:undo',.3);check('and comes back with Undo',not tasks.ticked(tasks.find(o['tasks'],id),now()))
h.focus();run(1.1);w=words();check('while the timer runs that is what matters',any(re.fullmatch(r'\d+:\d\d',t) for t in w) and 'do:timer' in keys(),w);t0=next(t for t in w if re.fullmatch(r'\d+:\d\d',t));check('and its picture is asked for again',P.stale(i));run(2);check('the time goes on',next(t for t in words() if re.fullmatch(r'\d+:\d\d',t))!=t0);press('do:timer');check('its button shows the timer',i.panel=='Timer');h.timer.stop();at(2026,12,24,10,12);much();open_()
# Habits.
l=go('habits');check('eight habits, eight kites',len(l.rows)==8 and not l.more and len([k for k in keys() if k[:6]=='habit:'])==8,keys());id=l.rows[1]['id'];row=tasks.find(o['tasks'],id);i.activate('habit:'+id);run(.1);u=l.fl[id].u.v;check('a press ticks the habit and its kite goes up',tasks.ticked(row,now()) and l.rows[1]['done'] and 0<u<1,(u,));run(2.5);check('it is up',abs(l.fl[id].u.v-1)<.01);press('habit:'+id,2.5);check('another press takes it down',not tasks.ticked(row,now()) and l.fl[id].u.v<.01 and not l.rows[1]['done'],l.fl[id].u.v)
h.tick(id,True);h.refresh();run(.3);check('a tick anywhere else lets it fly too',l.rows[1]['done'] and l.fl[id].u.to==1);h.tick(id,False);much(habits=11);run(.4);l=go('habits');check('with more habits seven are here and the rest is counted',len(l.rows)==7 and '4 more' in words() and 'more:habits' in keys(),words());asked.clear();press('more:habits');check('and leads to all of them',asked==[('habits',{})],asked)
for n in (1,2,3,5,7):much(habits=n);go('habits');check(f'beside {n} there is a place for another habit',keys().count('add')==2 and 'Add a habit' in words(),words())
much(habits=1);l=go('habits');id=l.rows[0]['id'];row=tasks.find(o['tasks'],id);check('a single habit has its button',keys()[:1]==['habit:'+id] and 'Done' in words() and 'Read 20 minutes' in words(),(keys(),words()));press('habit:'+id,.4);check('pressed it is done and says how to take it back',tasks.ticked(row,now()) and 'Undo' in words() and 'Done' not in words(),words());press('habit:'+id,.4);check('and so it goes back',not tasks.ticked(row,now()) and 'Done' in words(),words())
def writing(key,text):
    """Press it, write this in the window that comes, and add it."""
    from task_window import TaskWindow;seen=[]
    def look():
        for a in app.topLevelWidgets():
            if isinstance(a,TaskWindow) and a.isVisible():a.text.setText(text);seen.append((a.windowTitle(),a.plan()));a.accept()
    QTimer.singleShot(80,look);i.activate(key);run(.3);return seen
n=len(o['tasks']);a=writing('add','Water the garden');row=o['tasks'][0];check('Add a habit writes something that comes back every day',len(a)==1 and len(o['tasks'])==n+1 and row[0]=='Water the garden' and tasks.info(row)['repeat']=='daily' and 'Water the garden' in ' '.join(words()),(a,row,words()));much()
# Health.
l=go('health');press('thing:water');check('a glass of water',o['water']==4 and '4 of 8 glasses' in words());press('set:less:water');check('one less',o['water']==3);press('set:less:water');press('set:undo') if 'set:undo' in keys() else None;o['water']=3;h.refresh();run(.2)
press('thing:sleep',.5);k=keys();press('set:b:15');press('set:a:-15');w=words();check('the hours are set in steps of a quarter',{'set:a:-15','set:a:15','set:b:-15','set:b:15','set:keep','set:leave'}<=set(k) and '07:05' in w and '23:15' in w and trackers.value(h,'sleep',iso())==[-30,410],(k,w));press('set:keep',.5);check('and written down with Keep',trackers.value(h,'sleep',iso())==[-45,425] and 'set:keep' not in keys() and 'set:undo' in keys(),trackers.value(h,'sleep',iso()));press('set:undo');check('Undo brings the night back',trackers.value(h,'sleep',iso())==[-30,410]);press('thing:sleep',.4);press('set:a:15');press('set:leave',.4);check('Not now leaves it as it was',trackers.value(h,'sleep',iso())==[-30,410])
def show(id):
    """The place of a thing may be on the second leaf."""
    for _ in range(4):
        if 'thing:'+id in keys():return True
        press('set:leaf',.4)
show('mood');press('thing:mood',.5);check('five faces and five words for the energy',sum(k[:9]=='set:mood:' or k[:11]=='set:energy:' for k in keys())==10,keys());press('set:mood:5');check('one touch sets it',trackers.value(h,'mood',iso())==5);press('set:energy:2');run(1.);QTest.qWait(1000);run(.4);check('when both are said the page comes back by itself',trackers.value(h,'energy',iso())==2 and 'set:mood:1' not in keys(),keys())
show('medicine');press('thing:medicine');one=trackers.value(h,'medicine',iso());press('thing:medicine');press('thing:medicine');check('the medicine: one part with every touch',one==1 and trackers.value(h,'medicine',iso())==7 and '3 of 3' in words(),(one,trackers.value(h,'medicine',iso()),words()))
for k in ('money','without','reading','movement','journal'):trackers.change(h,k,on=True)
b.money.clear();b.turn+=1;h.refresh();l=go('health');first=[q.id for q in l.rows()[0]];wheel();run(.4);check('with more things than places the wheel shows the others first',P.page(i)=='health' and l.leaf==1 and not {q.id for q in l.rows()[0]}&set(first),(P.page(i),l.leaf));wheel(120);run(.3);check('and back',P.page(i)=='health' and l.leaf==0,(P.page(i),l.leaf));kept=json.dumps(b.trackers);[trackers.change(h,a['id'],on=a['id']=='water') for a in trackers.life(h,now())['list']];h.refresh();go('now',.3);l=go('health');check('the water alone has the whole page',P.page(i)=='health' and not l.all and 'thing:water' in keys() and not caught,(P.page(i),caught));b.trackers[:]=json.loads(kept);b.turn+=1;h.refresh();run(.3)
show('money');press('thing:money',.5);had=trackers.value(h,'money',iso());k=next(k for k in keys() if k[:7]=='set:by:');press(k);check('an amount grows by what was pressed',trackers.value(h,'money',iso())==had+float(k[7:]),(k,trackers.value(h,'money',iso())));press('set:done',.4);show('journal');asked.clear();press('thing:journal');check('the notebook opens in the planner',asked==[('journal',{})],asked);trackers.change(h,'without',since=iso(-5));h.refresh();run(.2);show('without');w=words();press('thing:without',.5);press('set:again',.4);check('days are counted, and can begin again',{'5 days'}<=set(w) and 'Since today' in words() and not caught,(w,words(),caught))
trackers.put(h,'reading',iso(),18);h.save();h.refresh();show('reading');check('what the planner writes is here at once','18 of 20 pages' in words() or any('18' in t for t in words()),words());P.go(i,'now');go('health',.6,id='sleep');check('the planner can open one of them here','set:keep' in keys());press('page:health',.4);check('a click on the name closes it','set:keep' not in keys())
trackers.change(h,'mood',private=True);trackers.change(h,'energy',private=True);h.refresh();run(.2);l=leaf();check('what is private is not shown',not {'mood','energy'}&{a['id'] for q in l.all for a in q.parts},[q.id for q in l.all]);much()
# Home and money.
l=go('home');k=next(a for a in l.rows if a['kind']=='plant');check('what the house asks for, with a tick where it can be done',len(l.rows)==6 and 'home:'+k['id'] in keys(),keys());press('home:'+k['id'],.4);check('one touch waters the plant',next(a for a in l.rows if a['id']==k['id'])['done'],l.rows);press('home:'+k['id'],.4);check('and another takes it back',not next(a for a in l.rows if a['id']==k['id'])['done'])
run(.3);a=l.main;check('the nearest thing stands large, with its button',a['kind']=='plant' and 'Watered' in words() and len(l.side)==5,(a,words()));press('home:'+a['id'],1.);check('the can comes and the plant drinks',l.pour is not None and 'Watered today' in words() and 'Undo' in words(),words());run(2.2);check('then the next thing stands there, and what was done stays to be seen',l.main['id']!=a['id'] and not l.main['done'] and l.side[-1]['id']==a['id'] and l.pour is None and 'home:'+a['id'] in keys(),(l.main,l.side));press('home:'+a['id'],.5);check('from there it can be taken back too',l.main['id']==a['id'],l.main)
i.activate('home:'+a['id']);run(.2);i.activate('home:'+a['id']);run(.4);check('two quick presses leave it as it was',not next(q for q in house.near(h) if q['id']==a['id'])['done'] and l.pour is None and not l.main['done'],l.main);trip=next(q for q in l.rows if q['kind']=='trip');check('what cannot be done here has no ring','home:'+trip['id'] not in keys(),keys());[house.touch(h,q['id']) for q in house.near(h) if q['label'] and not q['done']];h.refresh();run(.5);asked.clear();check('a trip is opened in the planner',l.main['kind']=='trip' and keys().count('open')==2,l.main);press('open');check('there it is',asked==[('home',{})],asked)
for n in range(1,6):topics(n);h.refresh();run(.3);check(f'{n} at home: every one is there',all(q['name'].split()[0] in ' '.join(words()) for q in l.rows),words())
topics(6,True);h.refresh();run(1.2)   # The names at the top are looked at once a second.
l=go('money');had=house.left(h);k=next(k for k in keys() if k[:6]=='spend:');press(k,.3);check('one touch writes down what was spent',house.left(h)['spent']!=had['spent'] and 'set:undo' in keys(),(had,house.left(h)));press('set:undo',.3);check('and it can be taken back',house.left(h)['spent']==had['spent'],house.left(h))
editor,h.studio.editor=h.studio.editor,lambda *a,**k:'240 lunch with Priya';spent=lambda:house.number_of(b.days.get(iso()));sum_=spent();press('spend:other',.2);check('plus takes any amount and what it was for',spent()==sum_+240 and 'set:undo' in keys(),house.left(h));press('set:undo',.3);told=[];card,i.card=i.card,lambda *a,**k:told.append(a);h.studio.editor=lambda *a,**k:'lunch';press('spend:other',.2);check('without an amount it asks for it',told and 'How much' in told[0][1] and house.left(h)['spent']==had['spent'],(told,house.left(h)));h.studio.editor=lambda *a,**k:None;press('spend:other',.2);check('and nothing happens when somebody changes their mind',len(told)==1 and house.left(h)['spent']==had['spent']);i.card=card;h.studio.editor=editor
bill=l.d['bill'];press('bill:'+bill['id'],.3);check('the next bill is paid with one touch and shows it','Paid today' in words() and next(q for q in house.near(h) if q['id']==bill['id'])['done'],words());run(1.6);check('then it makes room',"Paid today" not in words(),words());press('set:undo',.4);check('and it can be taken back',l.d['bill'] and l.d['bill']['id']==bill['id'] and not next(q for q in house.near(h) if q['id']==bill['id'])['done'],l.d);w=house.Work(h);[house.act(w,'jar.new',dict(name=n,goal=900)) for n in ('A tent','Winter tyres','Piano lessons')];h.refresh();run(.3);asked.clear();check('with many jars the rest is counted','2 more' in words() or '3 more' in words(),words());press('more:money');check('and leads to all of them',asked==[('money',{})],asked)
topics(3,'hide');h.refresh();run(.3);go('money');check('hidden amounts are not shown',not any(re.search(r'\d',t) for t in words() if t[:1]!='\u20b9' and 'day' not in t and '2026' not in t) and not any('9,000' in t or '457' in t or '180' in t for t in words()),words())
# Hidden amounts and private things, on every page: in words, in tips and after a press.
for k in ('mood','energy','sleep'):trackers.change(h,k,private=True)
h.refresh();seen={}
def look(n):
    seen.update({t:n for t in words()});seen.update({P.tip(i,x,y):n for x in range(20,484,12) for y in range(52,276,12)});seen.update({i.tip(k):n for k in keys()})
for n in P.PAGES:go(n,.5);look(n)
go('money',.4);press('spend:100',.5);look('money');press(next(k for k in keys() if k[:5]=='bill:'),.4);look('money');bad_={t:n for t,n in seen.items() if re.search(r'9[.,]?000|24[.,]?000|20[.,]?000|1[.,]?240|\b(180|280|457|Mood|Sleep|Energy)\b',t)};check('nowhere is a hidden amount or a private thing told',not bad_ and len(seen)>90,(bad_,len(seen)));much()
# Week.
l=go('week');k=[a for a in keys() if a[:4]=='day:'];check('seven days',len(k)==7,k);r=rect_(k[2]);point(r.center().x(),r.center().y());check('pointing at a day tells of it','Saturday 26 December' in words() and 'Long walk by the river' in words(),words());asked.clear();press(k[2]);check('a click opens the week on it',asked==[('week',dict(date='2026-12-26'))],asked);r=rect_(k[3]);point(r.center().x(),r.center().y());check('a free day says so and takes a task','Nothing is planned.' in words() and 'set:plan' in keys(),words());n=len(o['tasks']);a=writing('set:plan','Buy a tent');row=o['tasks'][0];check('and it is for that day',len(a)==1 and len(o['tasks'])==n+1 and row[0]=='Buy a tent' and dt.datetime.fromtimestamp(row[1]).date().isoformat()=='2026-12-27',(a,row));run(.4);check('where it hangs at once','Buy a tent' in words() and len(l.rows[3].hang)==1,words());point()
l.day=0;run(1.);a=writing('set:plan','Post the letter');check('for today it needs no day',a and o['tasks'][0][0]=='Post the letter' and not a[0][1]['date'] and 'Post the letter' in [q.title for q in l.rows[0].list],(a,[q.title for q in l.rows[0].list]));much()
# Goals.
l=go('goals');g=l.all[0];key=next(k for k in keys() if k[:5]=='step:');press(key,.2);check('a click finishes the next step','2 of 5 steps' in words(),words());run(.6);press('set:undo');check('and it can be taken back','1 of 5 steps' in words(),words());g=trackers.goal(h,l.all[1]['id']);s=next(a for a in trackers.steps(g) if not a['done']);trackers.step(h,g['id'],s['id'],True);h.save();h.refresh();run(.2);check('a step done in the planner is here at once','5 of 6 steps' in words(),words())
other=l.others()[0];press('goal:'+other['id'],.6);check('a touch on another goal brings it to the front',l.main()['id']==other['id'] and other['name'] in ' '.join(words()) and any(k.startswith(f"step:{other['id']}:") for k in keys()),keys())
g=l.main();[trackers.step(h,g['id'],q['id'],True) for q in g['steps']];h.save();h.refresh();run(2.6);check('with every step done it says so and offers no more','Every step is done' in words() and not any(k[:5]=='step:' for k in keys()) and keys().count('open')==2,(words(),keys()));check('a number keeps its unit',Y.broken('It takes 30 min',Y.wide('It takes 30',Y.SMALL)+3,Y.SMALL,False,False,3)==('It takes','30 min'),Y.broken('It takes 30 min',Y.wide('It takes 30',Y.SMALL)+3,Y.SMALL,False,False,3));check('its balloon is at the top',l.up[g['id']].u.v==1. and not l.step(1/60),l.up[g['id']].u.v)
much(goals=1);l=go('goals');k=[q for q in keys() if q[:5]=='step:'];check('a single goal shows its steps',len(k)==5 and len(set(k))==4,k);press(k[-1],.3);check('and any of them can be done','2 of 5 steps' in words(),words());press('set:undo',.3);check('and taken back','1 of 5 steps' in words(),words())
much(goals=6);l=go('goals');wheel();run(.4);check('with six goals the wheel shows the others first',P.page(i)=='goals' and l.leaf==1 and len(l.rows())==2,(P.page(i),l.leaf));wheel();check('then the next page',P.page(i)=='year');much()
# Year.
l=go('year');check('a stem for every day',len(l.reeds.days)==365 and l.reeds.days[l.reeds.today] is not None);j=250;x,base,_=l.line(j);point(x,base-10);d=l.start+dt.timedelta(j);check('pointing at a stem names its day',f'{tasks.days[d.weekday()]} {d.day} {tasks.months[d.month-1]}' in words() and l.about(j) in ' '.join(words()),words());P.tip(i,x,base-10);run(1/30);P.tip(i,x+3,base-10);run(1/30);check('and the wind bends the stems there',max(map(abs,l.reeds.a[j-20:j+20]))>.001 and P.lively(i),max(map(abs,l.reeds.a)));asked.clear();press('day:year');check('a click opens the year on that day',asked and asked[0][0]=='year' and asked[0][1]['date'][:7]==d.isoformat()[:7],asked);point();run(.2);check('without the pointer it says what is left','7 days left' in words(),words())
# What is written.
texts=set();fit=[];round_=lambda r:(round(r.x()),round(r.y()),round(r.width()),round(r.height()))
def read_all(tag):
    for n in P.PAGES:
        go(n,.4);w=[a for a in said() if a[0].strip()];texts.update(t for t,_,_ in w);fit.extend((tag,n,t,round_(r)) for t,r,_ in w if r.x()<P.LEFT-1 or r.right()>P.RIGHT+1 or r.bottom()>P.LOW+3)
        fit.extend((tag,n,t,u) for j,(t,r,_) in enumerate(w) for u,q,_ in w[:j] if r.y()>P.TOP-4 and r.adjusted(2,4,-2,-4).intersects(q.adjusted(2,4,-2,-4)))
read_all('much');much(habits=11,goals=6);read_all('more');much(habits=1,goals=1,items=1);read_all('few');much(habits=3,goals=2,items=4);read_all('some');much()
for a,c in zip([a for a in o['tasks'] if not a[3].get('repeat')],('Ask the notary about the papers for the house and the garden before the long weekend','Collect the signed papers for the house')):a[0]=c
o['tasks'][0][0]='Practise the slow second movement of the sonata with both hands';h.refresh();read_all('long');a=every(.2);check('what does not fit says all of itself under the pointer',not a and any('\u2026' in t for t in texts),a);go('habits',.3);r=rect_('habit:'+tasks.ident(o['tasks'][0]));check('also the long name of a habit','both hands' in (P.tip(i,r.x()+30,r.bottom()-30) or i.tip('habit:'+tasks.ident(o['tasks'][0]))),P.tip(i,r.x()+30,r.bottom()-30))
nothing();read_all('nothing');check('with nothing at all every page has something to say',not caught and {'Give a habit a kite','What the house asks for','Something you want to reach'}<=texts,(caught,sorted(texts)));go('habits',.3);check('and a way to begin','add' in keys() and (go('goals',.3) or 1) and 'open' in keys() and (go('home',.3) or 1) and keys().count('open')==2,keys())
# Without the planner, as on a Mac: nothing asks for what can only be written down there, and nothing leads somewhere else than it says.
def away():
    """Every page, what stands on it, and the presses that lead out of it without saying so."""
    out={};wrong=[]
    for n in list(bk().names()):
        l=go(n,.3);out[n]=[]
        for _ in range(l.leaves() if n=='health' else 1):out[n]+=keys();'lanner' in ' '.join(words()) and wrong.append((n,words()));l.turn(1);run(.4)
        for k in dict.fromkeys(out[n]):
            if k in ('add','set:plan'):continue   # The window for a task. It is tried above.
            if i.panel!='Year':open_()
            go(n,.1);asked.clear();told=i.tip(k);i.activate(k);h.timer.stop();asked and told not in ('Open your tasks','Show all of them') and wrong.append((n,k,told))
    i.panel!='Year' and open_();return out,wrong
editor,h.studio.editor=h.studio.editor,lambda *a,**k:None
h.opens=False;run(1.2);out,wrong=away();check('without the planner Home and Goals are not there while they are empty',list(out)==['now','habits','health','week','year'] and not wrong,(list(out),wrong));b.look['page']='home';i.yearbook=None;run(.1);check('and lead to Now',P.page(i)=='now' and not caught,(P.page(i),caught))
nothing();trackers.change(h,'journal',on=True);run(1.2);l=go('health');check('no journal is offered',not any(k=='thing:journal' for k in away()[0]['health']) and all(q.id!='journal' for q in l.all),[q.id for q in l.all]);check('three things fill the room beside the water',len(l.places())==3 and l.places()[-1][0]+l.places()[-1][2]==P.RIGHT,l.places());[trackers.change(h,a['id'],on=a['id']=='journal') for a in trackers.life(h,now())['list']];h.refresh();run(1.2);check('with nothing to keep an eye on Health goes too','page:health' not in keys() and not P.go(i,'health') and P.page(i)!='health',keys())
at(2026,12,11,16,0);nothing();o['tasks'][:]=[new('Send the invoice')];tasks.mark_ids(o['tasks']);h.tick(tasks.ident(o['tasks'][0]),True);h.refresh();run(1.2);l=go('now');asked.clear();do=l.line and l.line.do or {};check('a week can be looked back on',do.get('view')=='year',l.line);press('do:0',.5);check('on the page of the year',P.page(i)=='year' and not asked,(P.page(i),asked));at(2026,12,24,10,12)
much();w_=house.Work(h);[house.act(w_,'jar.new',dict(name=n,goal=900)) for n in ('A tent','Winter tyres','Piano lessons')];h.refresh();run(1.2);out,wrong=away();check('what somebody brought with them is there, and nothing leads nowhere',list(out)==[*P.PAGES] and not wrong and all(a.count('open')==1 for a in out.values()),(list(out),wrong));h.studio.editor=editor;h.opens=True;nothing();run(1.2)
wrong=[t for t in texts if re.search(r'[\u2012-\u2015]|\b(lost|failed|broken|missed|late|overdue|well done|amazing|awesome|healthy|streak|lake|shore|jetty|boat|boats|stone|stones)\b',t,re.I)];check('no dash, no praise, no blame, nothing of the lake',not wrong,wrong);check('every word has its room',not fit,fit[:8])
# At rest nothing is painted, and the notch is asked for a picture only when something changed.
much();open_();drew=[];keep=P.draw;P.draw=lambda *a:(drew.append(1),keep(*a))[1]
def quiet(sec):
    """As drift.py does it: a frame while the notch is not settled, and a look each second."""
    n=0
    for j in range(round(sec*30)):
        Clock.at+=1/30;i.leaveAt=0
        if not i.settled() or i.alive() or any(v!=1. for v in i.heat.values()):i.last=time.perf_counter()-1/30;i.animate();f.shot('#808080');n+=1
        if j%30==0 and i.ask('stale'):f.shot('#808080');n+=1
    return n
busy={}
for n in P.PAGES:P.go(i,n);quiet(5)   # What much() changed has moved there.
for n in P.PAGES:P.go(i,n);first=quiet(2);busy[n]=(first,quiet(5))
check('at rest no page is painted again',all(b_<=1 and a<=30 for a,b_ in busy.values()),busy);P.go(i,'health');quiet(2);trackers.add(h,'water',iso(),1);h.save();check('what changes elsewhere is seen',quiet(1.5)>0 and '4 of 8 glasses' in words());quiet(3)
i.showpanel('');[(f.step(),f.shot('#808080')) for _ in range(60)];drew.clear();[(f.step(),f.shot('#808080')) for _ in range(40)];check('closed, it draws nothing',not drew and not i.alive(),len(drew));P.draw=keep;bk().forget();check('after a while its pictures are given back',not Y.store);open_();check('and made again',bool(Y.store) and not caught,caught)
late={};bk().soon=P.Row(start=lambda n:None)   # Without a screen its clock does not run, so it is asked here.
for n,k,wait in (('home','home:',2.),('money','spend:100',1.6),('goals','step:',2.)):
    go(n,1.);bk().ahead();had=set(Y.store);i.activate(next(a for a in keys() if a[:len(k)]==k));run(wait);late[n]=[a for a in Y.store if a not in had and a[0] in ('plant','can','purse','balloon')]
check('what a touch needs is painted before it is touched',not any(late.values()) and bk().primed is not None and not caught,(late,caught));much();open_();run(2.5)
for _ in range(12):bk().ahead()
check('and the pages beside this one too',len(bk().warmed)==8 and len(Y.store)<=Y.MOST,(bk().warmed,len(Y.store)));print('     pictures kept:',len(Y.store));bk().soon=None
# With motion off.
o['motion']=False;h.refresh();run(.3);still=[];below=lambda:(lambda im:im.copy(0,round(48*f.zoom),im.width(),im.height()))(f.shot('#808080'))   # Not the pet in the row at the top.
for n in P.PAGES:P.go(i,n);run(1/30);a=below();run(.2);still.append((n,a==below(),bk().last==n))
check('with motion off a page is there at once and nothing moves',all(a and c for _,a,c in still) and not i.alive(),still);l=go('habits',.05);id=l.rows[2]['id'];i.activate('habit:'+id);run(1/30);check('a press answers at once',l.rows[2]['done'] and l.fl[id].u.v==1.);go('health',.05);i.activate('thing:water');run(1/30);l=leaf();check('and so does the water',l.water.level==l.water.to and l.water.pour==0);o['motion']=True;h.refresh()
# In a notch of its own.
much();go('health');h.pops.open('Year');w=h.pops.on['Year'];at_=P.page(w);seen=[]
for n in P.PAGES:P.go(w,n);w.grab();im=w.grab().toImage();seen.append((n,P.page(w)==n,any(k=='page:'+n for r,k in w.items)))
check('every page is there in a notch of its own',all(a and c for _,a,c in seen) and not caught,(seen,caught));check('it starts where the notch was and keeps its own page',at_=='health' and P.page(i)=='health' and b.look['page']=='health',(at_,P.page(i)));P.go(w,'habits');wheel(to=w);check('its wheel turns its own pages',P.page(w)=='health' and P.page(i)=='health',(P.page(w),P.page(i)));h.pops.close('Year')
# A mistake costs one picture, never the notch.
go('habits',.3);keep=P.Habits.paint
def wrong_(s,w):w.p.save();w.p.translate(40,40);w.p.save();raise ValueError('test')
P.Habits.paint=wrong_;run(.1);w=words();P.Habits.paint=keep;check('a mistake in a page is written down once and Now is there again',len(caught)==1 and P.page(i)=='now' and '3 of 8 glasses' in w,(caught,w));caught.clear();go('habits');check('and the page can be opened again','Morning walk' in words() and not caught,caught)
check('nothing went wrong while drawing',not caught,caught);print(f'     {real[1]()-took:.0f} seconds');print(f'{len(bad)} failed' if bad else 'The pages of the year work',flush=True);finish(bool(bad))
