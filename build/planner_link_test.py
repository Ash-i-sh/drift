"""The link between Drift and the window of the planner: what Drift tells, what the page may ask, and what happens when something goes wrong. First with a small program in place of the window, then with the real DriftPlanner.exe, outside every screen and on a desktop that nobody sees.

    toolchain/py/python.exe build/planner_link_test.py [--stand] [--window] [names of parts]        (one of them: only that)"""
import os,sys,json,threading,subprocess,time;from pathlib import Path
def child(address,*how):
    """In place of the window: it passes on every line it hears, and says what the test wants."""
    from multiprocessing.connection import Client
    c=Client(address);out=sys.stdout.buffer;deaf='deaf' in how
    def hear():
        for line in iter(sys.stdin.buffer.readline,b''):
            c.send(line)
            if line.strip()==b'!close' and not deaf:
                if 'words' in how:out.write(b'{"t":"do","n":990,"do":"water","by":1}\n');out.flush();time.sleep(.2)   # The page sends what was just written.
                os._exit(0)
        c.send(None)
        if not deaf:os._exit(0)
    threading.Thread(target=hear,daemon=True).start()
    while True:
        try:kind,v=c.recv()
        except (EOFError,OSError):os._exit(0)
        if kind=='exit':os._exit(v)
        out.write(v);out.flush()
if '--child' in sys.argv:child(*sys.argv[sys.argv.index('--child')+1:])
WINDOW='--window' in sys.argv;STAND='--stand' in sys.argv;ONLY=[a for a in sys.argv[1:] if a[:1]!='-'];APART='DRIFT_APART' in os.environ
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path[:0]=['app','build']
from multiprocessing.connection import Listener
import film
from film import Film,Clock,finish,app
from drift import *
import planner,tasks,year,daybook,report,native,random,statistics,copy,tempfile,types
from PySide6.QtTest import QTest
from PySide6.QtCore import QEventLoop
clock_=film.real[1];bad=[];caught=[];HERE=Path(__file__).resolve()
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more)[:900] if not ok else ''),flush=True);bad.append(text) if not ok else None
said=report.caught;report.caught=lambda ex,where='',*a:(caught.append((where,repr(ex))),said(ex,where,*a))[1]
def until(f,limit=10):
    end=clock_()+limit
    while not f():
        if clock_()>end:return False
        QTest.qWait(3)
    return True
f=Film(size=(1180,620),music=False,season='Off',character='None');h=f.h;i=f.i;h.next.clear();h.job=lambda *a:None;o=h.o;P=h.planner;room=Path(tempfile.mkdtemp(prefix='drift-link-'));now=lambda:dt.datetime.now()
o['date']=now().date().isoformat();h.save();opened=[];from PySide6.QtGui import QDesktopServices
QDesktopServices.openUrl=staticmethod(lambda u:(opened.append(u.toString()),True)[1])   # Nothing is opened for real.
class Stand:
    """The other end. words: what the window was told. seen: what the page heard. page: its topics, as it would have them."""
    def __init__(s,*how):s.ear=Listener();s.conns=[];s.lines=[];s.n=0;s.how=how;threading.Thread(target=s.take,daemon=True).start()
    def command(s):return [sys.executable,'-S','-E',str(HERE),'--child',s.ear.address,*s.how],str(room)
    def take(s):
        while True:
            try:c=s.ear.accept()
            except OSError:return
            s.conns.append(c);threading.Thread(target=s.hear,args=(c,),daemon=True).start()
    def hear(s,c):
        while True:
            try:s.lines.append(c.recv())
            except (EOFError,OSError):s.lines.append(None);return
    def raw(s,b):s.conns[-1].send(('say',b))
    def say(s,*all):s.raw(b''.join((m if isinstance(m,str) else json.dumps(m)).encode()+b'\n' for m in all))
    def exit(s,code):s.conns[-1].send(('exit',code))
    words=property(lambda s:[a.decode().strip() for a in s.lines if a and a[:1]==b'!'])
    seen=property(lambda s:[json.loads(a) for a in s.lines if a and a[:1]==b'{'])
    def replies(s):return {m['n']:m for m in s.seen if m['t']=='reply'}
    def topics(s):
        page={}
        for m in s.seen:
            if m['t']=='all':page=dict(m['topics'])
            elif m['t']=='topic':page[m['name']]=m['data']
        return page
    def ask(s,do,**m):
        s.n+=1;n=s.n;s.say(dict(m,t='do',n=n,do=do));until(lambda:n in s.replies());return s.replies().get(n) or {}
    def ok(s,do,**m):
        r=s.ask(do,**m)
        if not r.get('ok'):check(f'{do} is done',False,r)
        return r.get('data') or {}
    def calm(s):
        """Everything that was under way has arrived."""
        until(lambda:not(P.soon.isActive() or P.turn.isActive() or P.due))
        if P.later.isActive():P.later.stop();P.calm();until(lambda:not(P.turn.isActive() or P.due))   # Nobody waits for the lines here.
        s.ask('read',text='');return s
new=lambda text,**more:tasks.make({**(tasks.read(text,now(),True) or dict(text=text)),**more},now());ids=lambda:[r[3]['id'] for r in o['tasks']];row=lambda id:tasks.find(o['tasks'],id);TODAY=now().date().isoformat()   # Monday 14 December 2026, 10:09.
day=lambda n:(now().date()+dt.timedelta(n)).isoformat();at=lambda hour,m=0,n=0:dt.datetime.combine(now().date()+dt.timedelta(n),dt.time(hour,m)).timestamp()
def put(*rows):o['tasks'][:]=rows;h.reminders.cards.clear();h.relay.items.clear();tasks.mark_ids(o['tasks']);h.refresh()
SECRET='https://zoom.us/j/99887766?pwd=abc'
def life():
    """A day as somebody has it."""
    put(new('Send the invoice',date=TODAY,at=18*60+30,deadline=True),new('Water the garden',repeat='daily',at=19*60),new('Call Sam about the boat'),new('Pay the rent',date=day(3),at=600,deadline=True),new("Priya's birthday",repeat='yearly',day=20,month=12,at=540),new('Read the lease'));o['tasks'][2][3].update(spot=[TODAY,11*60],mins=45)
    m=h.handy.meet;m.rows=[dict(start=at(10,30),end=at(11),title='Team call '+SECRET,room='Zoom',link=SECRET),dict(start=at(14),end=at(15),title='Dentist',room='',link=''),dict(start=at(9,0,1),end=at(9,30,1),title='Planning\u202e',room='Meet',link='https://meet.google.com/abc-defg-hij')];m.days=[(now().date()+dt.timedelta(9),now().date()+dt.timedelta(9),'Office closed')]
    h.studio.weather=dict(place='Mumbai, IN',lat=19.07,lon=72.88,now=dict(weather_code=0,is_day=1,temperature_2m=27),hours=[],days=[],sky=[dict(t=int(at(0))+3600*j,cloud=.2,rain=0.,snow=0.,wind=3.1,**{'from':320},temp=22.,wet=.6) for j in range(168)]);h.save();h.refresh()
def whole():return json.dumps([o,h.daybook.days,h.daybook.look],default=str)
def after(seconds):
    for _ in range(max(1,round(seconds))):Clock.at+=1;h.loop()
def start(*how,shown=True):
    """A window that has said hello, and is on the screen unless the test says otherwise."""
    s=Stand(*how);P.command=s.command
    if shown:P.want=None;P.open(i.scr)
    else:P.ready()
    until(lambda:s.conns);s.say('!runtime 131.0','!mark start 40',dict(t='hello',v=1));until(lambda:any(m['t']=='all' for m in s.seen));s.say('!ready')
    if shown:until(lambda:any(a.startswith('!show') for a in s.words));s.say('!shown');until(lambda:P.shown)
    return s.calm() if shown else s
def stop():
    P.stop();QTest.qWait(5)

def words():
    C=planner.clean;check('control characters, line breaks and signs that turn the writing round are gone',C('Buy\x00 milk\r\n\tand \u202ebread\u2028 now\x9f')=='Buy milk and bread now',C('Buy\x00 milk\r\n\tand \u202ebread\u2028 now\x9f'))
    check('a text has 200 characters at most, and everything else is no text',len(C('a'*999))==200 and C(None)==C(7)==C(['x'])=='' and C('\ud83d x')=='x' and C('na\u00efve \U0001f600')=='na\u00efve \U0001f600',C('\ud83d x'))
    check('the page and the pictures are found beside the app',planner.folder() and (planner.folder()/'web/index.html').is_file(),planner.folder())
def shapes():
    """Every topic has the form the page was built for."""
    life();h.battery=None;planner.trackers.set_goal(h,dict(name='Fix the balcony',date=day(40),steps=[dict(text='Buy the paint')]))
    for k,m in (('home.new',dict(kind='plant',name='Monty',rhythm=dict(type='every',n=4,unit='days'))),('home.new',dict(kind='trip',name='Goa',rhythm=dict(type='once',date=day(20)))),('home.new',dict(kind='bill',name='Broadband',amount=799,rhythm=dict(type='month',day=27))),('money.set',dict(on=True,budget=30000)),('spend.add',dict(amount=240,text='Lunch')),('jar.new',dict(name='Bike',goal=60000,by=day(170))),('book.new',dict(title='The Lantern Keeper',pages=320,state='now')),('week.meal',dict(date=TODAY,text='Pasta'))):P.act(k,m)
    P.act('list.add',dict(id=h.daybook.home['lists'][0]['id'],text='Sunscreen'));T=P.topics();h.daybook.goals.clear();h.daybook.home,h.daybook.money,h.daybook.books={},{},{};h.daybook.put(TODAY,meal='',spent=[],track={});h.daybook.turn+=1;N=type(None);num=(int,float);form=dict(
        tasks=[dict(id=str,text=str,mins=int,done=bool,doneAt=int,due=int,date=str,at=(int,N),deadline=bool,repeat=str,days=list,day=int,month=int,lead=int,nag=bool,streak=int,spot=(dict,N),wait=str,goal=str,left=str,kind=str,line=str)],
        day=dict(date=str,now=int,to=int,greeting=str,say=str,marks=[dict(key=str,kind=str,title=str,at=int,mins=int)],list=[str],noFit=list,tight=str,free=[list],done=int,**{'from':int}),lines=[dict(kind=str,title=str,sub=str,do=(dict,N),id=str)],
        meetings=[dict(key=str,title=str,start=int,end=int,room=str,join=bool)],days=[dict(date=str,name=str,kind=str,sure=bool)],
        sky=dict(known=bool,place=str,sun=dict(height=num,compass=num),moon=dict(height=num,compass=num,lit=num,growing=bool),up=int,golden=int,down=int,dark=int,hours=[dict(t=int,cloud=num,rain=num,snow=num,wind=num,temp=num,wet=num,**{'from':num})]),
        timer=dict(label=str,total=int,until=int,left=int,id=str),water=dict(now=int,goal=int),year=dict(year=int,left=int,today=int,lights=[int],marks=[dict(day=int,name=str,kind=str,sure=bool)],first=str,done=[int],focus=[int],rest=[int]),
        song=dict(playing=bool,call=bool),look=dict(motion=bool,clock24=bool,accent=str,start=int,end=int,battery=bool,level=str,theme=str,big=bool,hidden=list,weather=bool,sound=dict(music=str,scene=str,volume=num),opened=str,sky=str,festive=bool,page=str),life=dict(date=str,list=[dict(id=str,name=str,kind=str,thing=str,goal=num,unit=str,step=num,on=bool,private=bool,own=bool,order=int,parts=list,since=str,now=(N,int,float,bool,list),full=(int,float,N),say=str,first=str,detail=str)],habits=[dict(id=str,text=str,done=bool,doneAt=int,due=bool,next=str,row=int,seen=[int],say=str,tip=str)],more=int,out=[int],say=str,lamp=str),
        week=dict(days=[dict(date=str,name=str,marks=list,list=list,free=int,done=int,sky=(dict,N),say=str,freeSay=str,meal=str)],**{'from':str}),goals=dict(list=[dict(id=str,name=str,date=str,made=str,steps=[dict(id=str,text=str,done=int,task=str)],done=int,say=str,next=str,by=str,then=str,sailed=str)],say=str),journal=dict(date=str,text=str,line=str,facts=list,days=list),
        saved=dict(ok=bool,say=str),
        home=dict(date=str,items=[dict(id=str,kind=str,name=str,note=str,rhythm=dict(type=str),last=str,next=str,state=str,dry=num,amount=num,who=list,turn=str,remind=bool,at=(int,N),own=bool,say=str,tip=str,**{'in':(int,N)})],lists=[dict(id=str,name=str,items=[dict(id=str,text=str,done=bool)],say=str)],count=int,say=str),
        money=dict(on=bool,hide=bool,unit=str,month=str,budget=num,spent=num,left=num,today=dict(left=num,spent=num,say=str),kinds=[dict(id=str,name=str,sum=num)],spends=[dict(id=str,date=str,amount=num,kind=str,text=str)],bills=[dict(id=str,name=str,amount=num,next=str,paid=bool,say=str,**{'in':(int,N)})],jars=[dict(id=str,name=str,have=num,goal=num,by=str,monthly=num,say=str)],months=[dict(month=str,spent=num,budget=num)],say=str),
        books=dict(list=[dict(id=str,title=str,by=str,pages=int,at=int,state=str,began=str,ended=str,hue=int,say=str)],pace=num,today=num,year=dict(read=int,goal=int,say=str),say=str))
    def wrong(v,want,where):
        if isinstance(want,dict):
            if not isinstance(v,dict):return [where]
            return [a for k in want for a in (wrong(v[k],want[k],f'{where}.{k}') if k in v else [f'{where}.{k} is missing'])]
        if isinstance(want,list) and want and not isinstance(v,list) or want==[]:return [where]
        if isinstance(want,list):return [] if not isinstance(v,list) else [a for b in v for a in wrong(b,want[0],where+'[]')] or ([] if v else [where+' is empty'])
        return [] if isinstance(v,want) and (not isinstance(v,bool) or want is bool or isinstance(want,tuple) and bool in want) else [f'{where} is {v!r}']
    check('all nineteen topics are there, in their order',set(T)==set(form) and list(T)==[k for k in planner.ORDER if k in T],set(T)^set(form));check('nothing of the old look is left','view' not in T['look'],T['look']);hurt=[a for k in form for a in wrong(T.get(k),form[k],k)];check('and have the form the page expects',not hurt,hurt[:8])
    text=json.dumps(T);check('no link of a meeting, no folder and nothing of the settings goes along',not any(a in text for a in ('zoom.us','pwd','meet.google','https','link','Temp','c.json','\\u202e')),[a for a in ('zoom.us','pwd','meet.google','https','link','Temp','c.json','\\u202e') if a in text])
    m=h.handy.meet;check('a meeting has the name Drift knows it by',[a['key'] for a in T['meetings']]==[m.key(a) for a in m.rows] and [a['join'] for a in T['meetings']]==[True,False,True] and T['meetings'][0]['title']=='Team call',T['meetings'])
    check('the day is the one of the rules',T['day']['date']==TODAY and [a['title'] for a in T['day']['marks']]==['Team call','Call Sam about the boat','Dentist','Send the invoice','Water the garden'] and T['day']['marks'][1]['at']==660,T['day']['marks']);check('and says it in the same words as the notch',T['day']['say'] and T['day']['greeting']=='Good morning' and '\u202e' not in text)
    check('the next holidays, birthdays and entries stand in days',{'Christmas','Priya','Office closed'}<={a['name'].replace(' Day','') for a in T['days']},T['days'][:6]);y=T['year'];check('the year has a light for every day',len(y['lights'])==len(y['done'])==len(y['focus'])==len(y['rest'])==365 and y['today']==347 and y['left']==17,(len(y['lights']),y['today'],y['left']))
    s=T['sky'];check('the sun turns when it does in Mumbai',s['known'] and s['up']<s['golden']<s['down']<s['dark'] and 420<s['up']+(0 if abs(now().astimezone().utcoffset().total_seconds()-19800)<1 else 0)<1440 and len(s['hours'])==168,{k:s[k] for k in ('up','golden','down','dark')})
    h.studio.weather=None;s=P.topics(['sky'])['sky'];check('without a city there is a sky as well',not s['known'] and s['place']=='' and s['hours']==[] and isinstance(s['up'],int) and s['up']<s['down'],s)
    repeat=o['tasks'][1];h.tick(repeat[3]['id'],True);t=next(a for a in P.topics(['tasks'])['tasks'] if a['id']==repeat[3]['id']);check('a task that repeats is done for today',t['done'] and t['doneAt']>0,t);h.tick(repeat[3]['id'],False);repeat[3]['doneAt']=5;t=next(a for a in P.topics(['tasks'])['tasks'] if a['id']==repeat[3]['id']);check('and its last tick is not told as one of today',not t['done'] and t['doneAt']==0,t);repeat[3]['doneAt']=0
    o['tasks'].append(['Older than all of this',0,False]);o['tasks'].append(['Broken',0,False,dict(mins='x',days=None,id='a b')]);T=P.topics(['tasks','day']);check('tasks from before come along whole',{'Older than all of this','Broken'}<={a['text'] for a in T['tasks']} and all(a['id'] for a in T['tasks']),T['tasks'][-2:]);del o['tasks'][-2:]
    rnd=random.Random(5);same=[]
    for n in range(40):
        rows=[]
        for k in range(rnd.randrange(1,40)):
            r=new(f'Thing {k}',**rnd.choice([{},dict(date=day(rnd.randrange(-3,40)),at=rnd.randrange(1440),deadline=rnd.random()<.5),dict(repeat='daily',at=rnd.randrange(1440)),dict(repeat='weekly',days=[rnd.randrange(7)],at=600)]));r[3]['spot']=rnd.choice([None,None,[day(rnd.randrange(-1,3)),rnd.randrange(1440)]]);r[3]['wait']=rnd.choice(['','',day(rnd.randrange(-2,4))])
            if rnd.random()<.25:tasks.done(r,now())
            rows.append(r)
        put(*rows);T=P.topics(['tasks','day']);D=year.day(now(),rows,P.meets(),h.daybook.day(TODAY),(o['start'],o['end']),P.clock);same.append(T['day']==json.loads(json.dumps(D)) and [a['id'] for a in T['tasks']]==[rows[j][3]['id'] for j in tasks.order(rows,now())])
    check('the short way to the day and to the order gives the same as the rules, for forty lists',all(same),same)
def talk():
    """From the first word to the last change."""
    life();P.nudge();check('without a window nothing runs',P.child is None and not P.up and not P.shown and not P.soon.isActive());n=threading.active_count()
    s=start(shown=False);check('it starts out of sight',not any(a.startswith('!show') for a in s.words) and P.up and not P.shown,s.words);first=s.seen
    check('hello is answered with everything, once',[m['t'] for m in first]==['all'] and first[0]['v']==1 and set(first[0]['topics'])==set(P.topics()),[m['t'] for m in first]);check('and it is what Drift knows',{k for k,v in P.topics().items() if v!=first[0]['topics'][k]}<={'sky'},[k for k,v in P.topics().items() if v!=first[0]['topics'][k]]);P.ready();QTest.qWait(60);check('ready twice does no harm',len(s.conns)==1)
    k=len(s.lines);h.tick(ids()[2],True);QTest.qWait(120);check('out of sight it is left alone',len(s.lines)==k,s.lines[k:]);h.tick(ids()[2],False)
    h.tick(ids()[2],True);P.want=dict(view='rest',session='minute',seconds=60);P.open(i.scr);check('what was asked for is taken once',P.want is None);until(lambda:any(m['t']=='open' for m in s.seen) and s.topics()['tasks']==P.topics(['tasks'])['tasks']);show=next((a for a in s.words if a.startswith('!show')),'!show {}')
    g=i.scr.geometry();r=i.scr.devicePixelRatio();check('it is shown on the screen of the click',json.loads(show[6:])==dict(x=g.x(),y=g.y(),w=round(g.width()*r),h=round(g.height()*r)),show);check('and told where to go',[{k:v for k,v in m.items() if k!='t'} for m in s.seen if m['t']=='open']==[dict(view='rest',session='minute',seconds=60)],[m for m in s.seen if m['t']=='open']);s.say('!shown');check('then it is there',until(lambda:P.shown));s.calm()
    check('what happened meanwhile has arrived',[a['done'] for a in s.topics()['tasks'] if a['id']==ids()[2]]==[True]);h.tick(ids()[2],False);s.calm()
    k=len(s.lines);h.tick(ids()[0],True);s.calm();names=[m['name'] for m in map(json.loads,s.lines[k:]) if m['t']=='topic'];check('a tick in the notch tells only what changed',{'tasks','day','year'}<=set(names)<={'tasks','day','year','lines','life','week','goals','journal'} and len(names)==len(set(names)),names);revs=[m['rev'] for m in s.seen if 'rev' in m];check('and the count of what is told always rises',revs==sorted(set(revs)),revs)
    k=len(s.lines);h.save();h.refresh();P.beat();s.calm();check('nothing new, nothing told',not [a for a in map(json.loads,s.lines[k:]) if a['t']=='topic'],s.lines[k:]);h.tick(ids()[0],False);s.calm()
    old=first[0]['rev'];s.say(dict(t='hello',v=1));until(lambda:sum(m['t']=='all' for m in s.seen)>1);a=[m for m in s.seen if m['t']=='all'];check('a page that starts again gets everything again, with a higher count',len(a)==2 and a[1]['rev']>max(revs)>=old and set(a[1]['topics'])==set(P.topics()),[m['rev'] for m in a]);s.calm()
    # A page that heard of something newer leaves the older alone, so the count may never fall, also with a new window.
    top=P.rev;stop();s=start();check('the count goes on with the next window',next(m for m in s.seen if m['t']=='all')['rev']>top)
    # A hundred times as fast as it goes, on both sides at once.
    a,b=ids()[2],ids()[5];k=len(s.lines);n=s.n
    for j in range(100):
        h.tick(a,j%2==0);s.n+=1;s.say(dict(t='do',n=s.n,do='task.tick',id=b,on=j%2==1))
        if j%10==9:QTest.qWait(12)
    done=until(lambda:s.n in s.replies(),25);s.calm();page={t['id']:t['done'] for t in s.topics()['tasks']};told=sum(json.loads(m).get('name')=='tasks' for m in s.lines[k:] if m)
    check('a hundred quick ticks on both sides end the same on both sides',done and page[a]==tasks.ticked(row(a),now())==False and page[b]==tasks.ticked(row(b),now())==True and all(s.replies()[j]['ok'] for j in range(n+1,s.n+1)),(page[a],page[b]));check('and were told together, not one by one',1<=told<=60,told);check('the log of the day has each of them once',[d[0] for d in h.daybook.day(TODAY)['done']]==[b],h.daybook.day(TODAY));Clock.at+=11
    h.timer.start(1500);h.studio.focus_on(row(a));h.refresh();s.calm();check('the timer goes along, with its task',s.topics()['timer']==dict(label='Focus',total=1500,until=int(h.timer.until),left=1500,id=a),s.topics()['timer']);k=len(s.lines);Clock.at+=5;P.beat();s.calm();check('a timer that runs is not told every second',not [1 for m in map(json.loads,s.lines[k:]) if m.get('name')=='timer'],s.lines[k:]);h.timer.stop();h.studio.focus_on()
    h.track=dict(title='Song',playing=True);h.context='calls';h.battery=types.SimpleNamespace(power_plugged=False,percent=50);P.beat();s.calm();t=s.topics();check('music, a call and the battery are seen within a second',t['song']==dict(playing=True,call=True) and t['look']['battery'] is True,(t['song'],t['look']));h.track={};h.context='';h.battery=None;h.sensors=('Zoom','');P.beat();s.calm();check('a call is a call also with the planner in front',s.topics()['song']==dict(playing=False,call=True),s.topics()['song']);h.sensors=('','')
    k=len(s.lines);Clock.at+=60;P.beat();s.calm();names={m['name'] for m in map(json.loads,s.lines[k:]) if m['t']=='topic'};check('every minute the day and the sun move on',{'day','sky'}<=names and s.topics()['day']['now']==now().hour*60+now().minute,names)
    m=h.handy.meet;m.rows=m.rows[1:];P.beat();s.calm();check('a new calendar is told',len(s.topics()['meetings'])==2 and [a['title'] for a in s.topics()['day']['marks'] if a['kind']=='meeting']==['Dentist'],s.topics()['meetings']);o['clock24']=False;h.refresh();s.calm();check('another clock changes the words at once','PM' in json.dumps(s.topics()['day']['say']+s.topics()['tasks'][0]['line']) and not s.topics()['look']['clock24'],s.topics()['day']['say']);o['clock24']=True;h.refresh();s.calm();stop()
def commands():
    life();s=start();B=lambda:h.daybook.day(TODAY);T=lambda name:s.calm().topics()[name]
    r=s.ok('read',text='Call Sam tomorrow at 4pm, 45 min');check('read understands a sentence',(r['title'],r['mins'],r['date'],r['at'])==('Call Sam',45,day(1),960) and 'Tomorrow' in r['say'],r);k=whole();s.ok('read',text='x');check('and changes nothing',whole()==k);check('no words are no mistake',s.ok('read',text='  ')['title']=='')
    k=len(o['tasks']);r=s.ok('task.add',text='Buy paint, 45 min');n=o['tasks'][0];check('add puts it on top, with its length',len(o['tasks'])==k+1 and n[0]=='Buy paint' and n[3]['mins']==45 and n[3]['id']==r['id'] and r['say'] and r['undo'],(n,r));check('and the page has it',any(t['id']==r['id'] for t in T('tasks')));s.ok('undo',token=r['undo']);check('undo takes it away again',row(r['id']) is None and len(o['tasks'])==k)
    r=s.ok('task.add',text='Glue the chair',mins=20,date=TODAY,at=900);check('add can place it at once',row(r['id'])[3]['spot']==[TODAY,900] and row(r['id'])[3]['mins']==20,row(r['id']));glue=r['id']
    r=s.ok('task.tick',id=glue,on=True);check('tick ticks, writes it down and stays when it is said twice',tasks.ticked(row(glue),now()) and glue in [d[0] for d in B()['done']] and s.ok('task.tick',id=glue,on=True) is not None and tasks.ticked(row(glue),now()));s.ok('undo',token=r['undo']);check('undo opens it again and clears the log',not tasks.ticked(row(glue),now()) and glue not in [d[0] for d in B()['done']],B())
    every=next(r[3]['id'] for r in o['tasks'] if r[3]['repeat']=='daily');s.ok('task.tick',id=every,on=True);was=copy.deepcopy(row(every));log=B()['done'];r=s.ok('task.tick',id=every,on=False);check('a repeating one can be unticked',not tasks.ticked(row(every),now()) and every not in [d[0] for d in B()['done']]);s.ok('undo',token=r['undo']);check('and undo gives tick and log back as they were',row(every)==was and B()['done']==log,(row(every),was));s.ok('task.tick',id=every,on=False)
    r=s.ok('task.edit',id=glue,plan=dict(text='Glue the old chair',date=day(2),at=16*60));check('edit changes what is named and leaves the rest',row(glue)[0]=='Glue the old chair' and row(glue)[1]==at(16,0,2) and row(glue)[3]['mins']==20 and row(glue)[3]['spot']==[TODAY,900] and r['say'],row(glue));e=row(glue)[1];s.ok('task.edit',id=glue,plan=dict(text='Glue it'));check('new words leave the time alone',row(glue)[1]==e and row(glue)[0]=='Glue it');s.ok('task.edit',id=glue,plan=dict(deadline=True));check('a deadline reminds an hour before',row(glue)[3]['deadline'] and row(glue)[3]['lead']==60 and row(glue)[1]==e,row(glue))
    s.ok('task.edit',id=glue,plan=dict(repeat='weekly',days=[4,0,4],at=600));check('it can repeat',row(glue)[3]['repeat']=='weekly' and row(glue)[3]['days']==[0,4] and row(glue)[1]>now().timestamp(),row(glue));s.ok('task.edit',id=glue,plan=dict(repeat='yearly',day=20,month=2));check('also every year',dt.datetime.fromtimestamp(row(glue)[1]).strftime('%m-%d')=='02-20',row(glue));s.ok('undo',token=r['undo']);check('an old undo leaves alone what was changed since',row(glue)[3]['repeat']=='yearly' and row(glue)[0]=='Glue it',row(glue));s.ok('task.edit',id=glue,plan=dict(repeat='',date='',at=None));check('and lose its time again',row(glue)[1]==0 and row(glue)[3]['repeat']=='',row(glue))
    r=s.ok('task.place',id=glue,date=TODAY,at=640);check('place says when Drift has to move it',row(glue)[3]['spot']==[TODAY,640] and r['moved'] is True,r);row(glue)[3]['wait']=day(1);r=s.ok('task.place',id=glue,date=TODAY,at=960);check('and when not, and it is back in today',r['moved'] is False and row(glue)[3]['wait']=='' and glue in T('day')['list'],(r,row(glue)));s.ok('undo',token=r['undo']);check('undo gives both back',row(glue)[3]['spot']==[TODAY,640] and row(glue)[3]['wait']==day(1),row(glue));s.ok('task.place',id=glue,date=day(1),at=600);check('tomorrow is a place too',row(glue)[3]['spot']==[day(1),600]);s.ok('task.place',id=glue,date=None);check('and none is none',row(glue)[3]['spot'] is None and row(glue)[3]['wait']=='')
    r=s.ask('task.place',id=glue,date=day(-1),at=600);check('yesterday is over',r['error']=='bad' and r['say']=='That time has gone by.',r);r=s.ok('task.mins',id=glue,mins=90);check('its length',row(glue)[3]['mins']==90);s.ok('undo',token=r['undo']);check('and back',row(glue)[3]['mins']==20)
    two=[glue,ids()[3]];row(two[0])[3]['spot']=[TODAY,960];r=s.ok('task.wait',ids=two,until=day(1));check('several can wait until tomorrow',all(row(a)[3]['wait']==day(1) and not row(a)[3]['spot'] for a in two) and not set(two)&set(T('day')['list']));s.ok('undo',token=r['undo']);check('and one undo brings all of them back',all(row(a)[3]['wait']=='' for a in two) and row(two[0])[3]['spot']==[TODAY,960])
    place=ids().index(glue);r=s.ok('task.remove',id=glue);check('remove removes',row(glue) is None);s.ok('undo',token=r['undo']);check('and undo puts it back in its place',ids().index(glue)==place and row(glue)[3]['mins']==20);r=s.ask('undo',token=r['undo']);check('an undo works once',r['error']=='gone' and r['say']=='That is too long ago to take back.',r)
    r=s.ok('task.mins',id=glue,mins=25);[s.ok('task.mins',id=glue,mins=30+j) for j in range(20)];check('twenty steps are kept',s.ask('undo',token=r['undo'])['error']=='gone')
    n=o['water'];check('a glass of water',s.ok('water',by=1)['now']==n+1==o['water'] and B()['water']==n+1 and s.ok('water',by=-1)['now']==n and T('water')==dict(now=n,goal=o['goal']),(o['water'],B()))
    r=s.ok('focus.start',id=glue,mins=25);check('the timer starts, for a task',h.timer.until and r['until']==int(h.timer.until) and h.timer.total==1500 and h.studio.focusId==glue and T('timer')['id']==glue,r);s.ok('focus.stop');check('and stops',not h.timer.until and not h.timer.total and T('timer')['until']==0);s.ok('focus.start',id=None,mins=180);check('or for none',h.timer.total==10800 and not h.studio.focusId);s.ok('focus.stop')
    # Rest.
    n=B()['rest'];s.ok('rest.begin',session='minute',seconds=60);check('while somebody rests the rest of Drift waits',h.resting>time.time() and P.hushed('water',None) and P.hushed('card',None) and h.hushed('water'));check('but a meeting in two minutes comes through',P.hushed('meeting',600) and not P.hushed('meeting',120));s.ok('rest.end',session='minute',seconds=55);check('afterwards it is written down',not h.resting and not P.hushed('water',None) and B()['rest']==n+55,B())
    r=s.ok('meeting.join',key=h.handy.meet.key(h.handy.meet.rows[0]));check('Drift opens the link of a meeting itself',opened==[SECRET],opened);r=s.ask('meeting.join',key='m:0000000000');check('one that is over is gone',r['error']=='gone' and r['say']=='That meeting is no longer there.',r);r=s.ask('meeting.join',key=h.handy.meet.key(h.handy.meet.rows[1]));check('one without a link cannot be joined',r['error']=='bad' and len(opened)==1,r)
    did=[];h.media=lambda k,v=0:did.append(k);o['media']=True;h.track=dict(title='Song',playing=False);s.ok('media.pause');h.track=dict(title='Song',playing=True);s.ok('media.pause');s.ok('media.pause');check('pause only stops what plays, and never starts it',did==['play'],did);o['media']=False;s.ok('media.pause');check('and does nothing without the permission',did==['play'] and not(h.pref and h.pref.isVisible()));h.track={}
    s.ok('look.set',level='mid',theme='dark',big=True,hidden=['jar','year','jar'],weather=False,page='money',opened=TODAY,sound=dict(scene='rain',volume=.5));t=T('look');h.daybook.save();check('the settings of the page are kept',(t['level'],t['theme'],t['big'],t['hidden'],t['weather'],t['page'],t['opened'],t['sound'])==('mid','dark',True,['jar','year'],False,'money',TODAY,dict(music='',scene='rain',volume=.5)) and json.loads(h.daybook.path.read_text('utf8'))['look']['level']=='mid',t);s.ok('look.set',sound=dict(volume=0));check('one part leaves the others',T('look')['sound']==dict(music='',scene='rain',volume=0))
    said_=[];h.studio.entry=lambda kind,index=None,source='':said_.append((kind,index));s.ok('task.window',id=glue);s.ok('task.window',id=None);until(lambda:len(said_)>1);check('the task window opens',said_==[('Tasks',glue),('Tasks',None)],said_);s.ok('day.line',date=TODAY,text='  A quiet\nday ');check('a line about the day',B()['line']=='A quiet day',B()['line'])
    # Undo keeps its hands off what happened since.
    a=s.ok('task.tick',id=glue,on=True);h.tick(glue,False);row(glue)[0]='Glue it well';s.ok('undo',token=a['undo']);check('undo of a tick that was taken back in the notch changes nothing',not tasks.ticked(row(glue),now()) and row(glue)[0]=='Glue it well' and glue not in [d[0] for d in B()['done']]);a=s.ok('task.mins',id=glue,mins=50);o['tasks'].remove(row(glue));s.ok('undo',token=a['undo']);check('nor does it bring back what was removed elsewhere',row(glue) is None);stop();caught_()
def caught_():
    """Drift's error log stays empty."""
    check('without a mistake inside',not caught,caught);caught.clear()
def wrong():
    """Things a page must never be able to do."""
    life();s=start();a=ids()[0];Clock.at+=11
    gone=s.ask('task.tick',id='0123456789',on=True);check('an id that is gone is said',(gone['ok'],gone['error'],gone['say'])==(False,'gone','That one is no longer there.'),gone);check('an unknown command too',s.ask('file.open',path='c:/')['error']=='unknown' and s.ask('__init__')['error']=='unknown' and s.ask('act')['error']=='unknown' and s.ask('task_tick',id=a,on=True)['error']=='unknown')
    k=whole();table=[('task.tick',dict(id=a)),('task.tick',dict(id=a,on=1)),('task.tick',dict(id=a,on='true')),('task.tick',dict(id=7,on=True)),('task.tick',dict(id=[a],on=True)),('task.tick',dict(id='',on=True)),('task.add',{}),('task.add',dict(text=7)),('task.add',dict(text=' \n\x00')),('task.add',dict(text='x',mins=4)),('task.add',dict(text='x',mins=True)),('task.add',dict(text='x',mins=30.5)),('task.add',dict(text='x',date=TODAY)),('task.add',dict(text='x',at=600)),('task.add',dict(text='x',date='2026-02-30',at=600)),('task.add',dict(text='x',date=TODAY,at=1440)),
        ('task.edit',dict(id=a)),('task.edit',dict(id=a,plan=[])),('task.edit',dict(id=a,plan={})),('task.edit',dict(id=a,plan=dict(text=''))),('task.edit',dict(id=a,plan=dict(days=[7],repeat='weekly'))),('task.edit',dict(id=a,plan=dict(days=[],repeat='weekly'))),('task.edit',dict(id=a,plan=dict(repeat='hourly'))),('task.edit',dict(id=a,plan=dict(date='0001-01-01'))),('task.edit',dict(id=a,plan=dict(date='9999-12-31'))),('task.edit',dict(id=a,plan=dict(at=-1))),('task.edit',dict(id=a,plan=dict(day=32))),('task.edit',dict(id=a,plan=dict(month=0))),('task.edit',dict(id=a,plan=dict(lead=-5))),('task.edit',dict(id=a,plan=dict(nag=1))),('task.edit',dict(id=a,plan=dict(deadline=None))),('task.edit',dict(id=a,plan=dict(last='x'))),
        ('task.place',dict(id=a)),('task.place',dict(id=a,date=TODAY)),('task.place',dict(id=a,date=TODAY,at='600')),('task.place',dict(id=a,date='',at=600)),('task.place',dict(id=a,date='9999-12-31',at=600)),('task.mins',dict(id=a,mins=481)),('task.mins',dict(id=a,mins=None)),('task.wait',dict(ids=[],until=day(1))),('task.wait',dict(ids=a,until=day(1))),('task.wait',dict(ids=[a],until=TODAY)),('task.wait',dict(ids=[a]*201,until=day(1))),('task.wait',dict(ids=[a,7],until=day(1))),('undo',{}),('undo',dict(token=7)),('water',dict(by=2)),('water',dict(by=True)),('focus.start',dict(mins=0)),('focus.start',dict(mins=181)),('focus.start',dict(id=7,mins=25)),
        ('rest.begin',dict(session='minute',seconds=29)),('rest.begin',dict(session='',seconds=60)),('rest.begin',dict(session=None,seconds=60)),('rest.end',dict(session='minute',seconds=-1)),('rest.end',dict(session='minute',seconds=3601)),('meeting.join',{}),('meeting.join',dict(key=dict())),('look.set',{}),('look.set',dict(level='best')),('look.set',dict(view='list')),('look.set',dict(theme='blue')),('look.set',dict(big=1)),('look.set',dict(hidden='jar')),('look.set',dict(hidden=['A b'])),('look.set',dict(hidden=['a']*41)),('look.set',dict(weather=None)),('look.set',dict(page='life')),('home.new',{}),('spend.add',dict(amount='5')),('jar.put',dict(id=None,amount=5)),('week.meal',dict(date='x',text='Dal')),('plus.read',{}),('plus.add',dict(text=5)),('look.set',dict(sound='x')),('look.set',dict(sound=dict(volume=2))),('look.set',dict(sound=dict(path='x'))),('look.set',dict(sound=dict(scene='x'*300))),('look.set',dict(opened='today')),('look.set',dict(wallpaper='x')),('task.window',dict(id=5)),('day.line',dict(text='x')),('day.line',dict(date=TODAY,text=5)),('day.line',dict(date=day(1),text='x')),('read',{}),('read',dict(text=['x']))]
    got=[(do,m,s.ask(do,**m)) for do,m in table];check(f'{len(table)} wrong ones are all refused',all(r.get('ok') is False and r.get('error')=='bad' for _,_,r in got),[(d,m,r) for d,m,r in got if not(r.get('ok') is False and r.get('error')=='bad')][:5]);s.ask('task.wait',ids=[a,'0123456789'],until=day(1));check('and nothing at all changed',whole()==k)
    Clock.at+=11;n=o['water'];s.n+=1;m=dict(t='do',n=s.n,do='water',by=1);s.say(m,m,m);until(lambda:sum(r.get('n')==s.n for r in s.seen)>=3);r=[r for r in s.seen if r.get('n')==s.n];check('the same message three times is done once and answered three times',len(r)==3 and r[0]==r[1]==r[2] and o['water']==n+1,(r,o['water']))
    k=len(s.seen);c=whole();s.raw(b'{"t":"do","n":900,"do":"water","by":1,"x":"'+b'x'*65600+b'"}\n');s.say(dict(t='do',n=901,do='read',text=''));check('a line over 64 KB is dropped, and the next one is heard',until(lambda:901 in s.replies()) and 900 not in s.replies() and whole()==c);line=b'{"t":"do","n":902,"do":"read","text":"%s"}';s.raw(line%(b'y'*(65536-len(line)+2))+b'\n');check('one of exactly 64 KB is not',until(lambda:902 in s.replies()),len(s.seen)-k)
    for junk in (b'\n',b'nonsense\n',b'\xff\xfe\x00\n',b'[1,2]\n',b'17\n',b'null\n',b'{"t":"do"}\n',b'{"t":"do","n":"1","do":"water","by":1}\n',b'{"t":"do","n":true,"do":"water","by":1}\n',b'{"t":"do","n":-3,"do":"water","by":1}\n',b'{"t":"do","n":1e400,"do":"water","by":1}\n',b'{"t":"do","n":903,"do":7}\n',b'{"t":"do","n":904,"do":"water","by":NaN}\n',b'{"t":[]}\n',b'{"t":"hello","v":99}\n' if 0 else b'{"t":"later","v":9}\n',b'['*60000+b'\n',b'!\n',b'!mark\n',b'!nothing we know\n',b'!failed error something\n',b'!mark refused 40\n'):s.raw(junk)
    s.raw(b'{"t":"do","n":905,');s.raw(b'"do":"read","text":""}\n');check('nonsense is passed over, and a line may come in pieces',until(lambda:905 in s.replies()) and whole()==c and s.conns and P.up,s.lines[-2:]);check('a command that is no word is unknown, one without a number gets no answer',s.replies().get(903,{}).get('error')=='unknown' and 1 not in [m.get('n') for m in s.seen[k:]],s.replies().get(903))
    text='<img src=x onerror=alert(1)> \u202ex';r=s.ok('task.add',text=text);check('words stay words',row(r['id'])[0]=='<img src=x onerror=alert(1)> x',row(r['id'])[0])
    put(*[new(f'Thing {j}') for j in range(200)]);Clock.at+=11;r=s.ask('task.add',text='One more');check('two hundred open tasks are enough',r['error']=='full' and '200' in r['say'] and len(o['tasks'])==200,r);o['tasks'][0][2]=True;check('one that is done makes room',s.ask('task.add',text='One more')['ok'])
    Clock.at+=11;n=s.n;s.say(*[dict(t='do',n=n+1+j,do='read',text='') for j in range(230)]);s.n+=230;until(lambda:s.n in s.replies(),20);R=s.replies();late=[R[n+1+j].get('error') for j in range(230) if n+1+j in R];check('more than 200 in ten seconds are too many',len(late)==230 and late[:200]==[None]*200 and late[200:]==['busy']*30 and R[s.n]['say']=='That was a lot at once. Please wait a moment.',late[195:205]);Clock.at+=11;check('and afterwards it goes on',s.ask('read',text='')['ok'])
    # A topic that fails, for example from a calendar nobody thought of, does not take the others along.
    real=year.lines;year.lines=lambda *a,**k:1/0;h.tick(ids()[5],True);s.calm();check('one topic that cannot be made does not stop the others',s.topics()['tasks'][-1]['done'] or any(t['done'] and t['id']==ids()[5] for t in s.topics()['tasks']));year.lines=real;check('and it is written down',any('lines' in w for w,_ in caught),caught);caught.clear();stop();caught_()
def midnight():
    life();s=start();a=ids()[1];s.ok('task.tick',id=a,on=True);s.ok('task.tick',id=ids()[2],on=True);n=s.ok('water',by=1)['now'];before=s.calm().topics();Clock.at+=dt.datetime.combine(now().date(),dt.time(23,59,50)).timestamp()-time.time();h.loop();P.beat();s.calm();check('ten seconds before midnight it is still today',s.topics()['day']['date']==TODAY and s.topics()['day']['now']==1439)
    after(15);P.beat();s.calm();t=s.topics();check('after midnight the day is a new one',t['day']['date']==day(0)!=TODAY and t['day']['now']==0 and t['year']['today']==before['year']['today']+1 and t['year']['left']==before['year']['left']-1,(t['day']['date'],t['day']['now'],t['year']['today']));check('the water starts again and yesterday keeps its own',t['water']['now']==0 and h.daybook.day(TODAY)['water']==n and t['day']['done']==0 and t['year']['done'][before['year']['today']]==2,(t['water'],h.daybook.day(TODAY),t['day']['done']))
    Clock.at+=3600*7;after(2);P.beat();s.calm();t=s.topics();check('and in the morning what repeats is open again',[x['done'] for x in t['tasks'] if x['id']==a]==[False] and a in t['day']['list'],[x for x in t['tasks'] if x['id']==a]);r=s.ask('task.place',id=a,date=TODAY,at=600);check('yesterday cannot be planned any more',r['error']=='bad');stop();caught_()
def disk():
    life();s=start();a=ids()[2];away=h.path,h.daybook.path;h.path=room/'nowhere'/'c.json';h.daybook.path=room/'nowhere'/'planner.json';r=s.ask('task.mins',id=a,mins=75);check('what could not be saved is done and said',(r['ok'],r['error'],r['say'])==(False,'unsaved','Not saved. The disk may be full.') and row(a)[3]['mins']==75 and r['data']['undo'],r);t=s.calm().topics();check('the page knows both',t['saved']==dict(ok=False,say='Not saved. The disk may be full.') and [x['mins'] for x in t['tasks'] if x['id']==a]==[75],t['saved'])
    r=s.ask('task.tick',id=a,on=True);check('a tick as well',r['error']=='unsaved' and r['data']['undo'] and tasks.ticked(row(a),now()),r);r=s.ask('water',by=1);check('and water',r['error']=='unsaved' and r['data']['now']==o['water'],r);r=s.ask('look.set',theme='light');check('and a setting',r['error']=='unsaved',r)
    h.path,h.daybook.path=away;h.next.clear();after(2);t=s.calm().topics();check('as soon as it works again, everything is on the disk',t['saved']==dict(ok=True,say='') and tasks.find(json.loads(h.path.read_text())['tasks'],a)[3]['mins']==75 and h.daybook.save() and a in h.daybook.path.read_text('utf8'),t['saved'])
    away=h.daybook.path;h.daybook.path=room/'nowhere'/'planner.json';s.ask('look.set',theme='dark');check('when only the log cannot be written, that is said as well, a moment later',until(lambda:s.topics().get('saved')==dict(ok=False,say='Not saved. The disk may be full.')) and s.ask('look.set',theme='auto')['error']=='unsaved',s.topics().get('saved'));h.daybook.path=away;h.next.clear();after(2);t=s.calm().topics();check('and it comes back too',t['saved']==dict(ok=True,say='') and json.loads(away.read_text('utf8'))['look']['theme']=='auto',t['saved']);stop();caught_()
def ending():
    life();s=start();p=P.child.proc;t=clock_();h.guard(P.stop);t=clock_()-t;check('when Drift ends the window ends with it',p.poll()==0 and not P.up and not P.shown and P.child is None and t<1.5 and '!close' in s.words,(p.poll(),t));QTest.qWait(30);P.stop();P.nudge();P.hide();check('ending twice does no harm',P.child is None)
    s=start('deaf');p=P.child.proc;t=clock_();P.stop();t=clock_()-t;check('one that does not listen is ended after a second and a half',until(lambda:p.poll() is not None,3) and 1.3<t<2.6,(p.poll(),t))
    s=start();s.say('!hidden');check('closed, it is only out of sight',until(lambda:not P.shown) and P.up and P.child and P.unused.isActive() and P.unused.interval()==180000,(P.unused.interval(),P.unused.isActive()));P.open(i.scr);check('the next click has it at once',not P.unused.isActive() and len(s.conns)==1);s.say('!shown');until(lambda:P.shown);P.hide();until(lambda:'!hide' in s.words);s.say('!hidden');until(lambda:not P.shown);p=P.child.proc;P.unused.setInterval(1);P.unused.start();check('after three minutes without use it is closed',until(lambda:p.poll() is not None) and until(lambda:P.child is None) and s.words[-1]=='!close',s.words[-1:]);P.unused.setInterval(180000)
    s=start(shown=False);check('prepared and never opened, it goes as well',P.unused.isActive());P.unused.stop();stop()
    s=start('words');n=o['water'];h.guard(P.stop);check('what the page sends while it ends is still done',o['water']==n+1 and h.daybook.day(TODAY)['water']==n+1 and P.child is None,(o['water'],n));o['water']=n
    # One that is there and no longer answers.
    was=P.WAIT;s=start('deaf');P.WAIT=6000,400;P.shown=False;p=P.child.proc;k=len(s.conns);P.open(i.scr);check('a window that does not come is ended, and a new one comes',until(lambda:p.poll() is not None,5) and until(lambda:len(s.conns)>k,6),(p.poll(),len(s.conns)));s.say(dict(t='hello',v=1),'!shown');until(lambda:P.shown);QTest.qWait(600);check('and one that answers is left alone',P.shown and P.child.proc.poll() is None)
    h.relay.items.clear();i.showpanel('');P.shown=False;P.open(i.scr);until(lambda:[a for a in h.relay.items if a.session=='drift-planner'],20);check('when the second one does not come either, it is said, and the tasks open',[a.title for a in h.relay.items if a.session=='drift-planner']==['The planner did not open'] and i.panel=='Tasks' and P.child is None and not P.wish,(h.relay.items,i.panel));h.relay.items.clear();i.showpanel('');P.failed=0
    s=start('deaf',shown=False);p=P.child.proc;P.unneeded();check('one that does not end when it should is ended as well',until(lambda:p.poll() is not None and P.child is None,5),p.poll());P.WAIT=was;P.failed=0;check('a slow start is not taken for that',was[0]>=20000 and was[1]>=8000,was)
    # Killed, in the middle of a rest.
    s=start();n=h.daybook.day(TODAY)['rest'];s.ok('rest.begin',session='lake',seconds=300);Clock.at+=100;s.exit(-1);check('a window that dies is noticed',until(lambda:P.child is None) and not P.up and not P.shown);check('a rest that was going on ends with it, and counts',not h.resting and not h.quiet and h.daybook.day(TODAY)['rest']==n+100,(h.resting,h.quiet,h.daybook.day(TODAY)));h.tick(ids()[0],True);h.tick(ids()[0],False);s=start();check('and the next click opens a new one',P.shown and s.topics()['tasks']);p=P.child.proc
    s.exit(0);P.open(i.scr);ok=until(lambda:len(s.conns)>1);s.say(dict(t='hello',v=1));check('a click while it goes brings the next one',ok and until(lambda:P.up) and P.child.proc is not p,(len(s.conns),P.up));stop();caught_()
def missing():
    """No program, no WebView2, or one that will not start."""
    life();panel=lambda:i.panel;cards=lambda:[a for a in h.relay.items if a.session=='drift-planner'];i.showpanel('');Clock.at+=61;s=Stand();P.command=s.command;P.ready();until(lambda:s.conns);s.say('!missing webview2');s.exit(3);until(lambda:P.child is None);check('that WebView2 is missing is not said before somebody asks for the planner',not cards());k=len(s.conns);P.ready();QTest.qWait(150);check('nor tried again and again',len(s.conns)==k)
    import re;h.opens=True;h.openday(i);until(lambda:cards());c=cards();check('then a card says it',len(c)==1 and 'WebView2' in c[0].title+c[0].body and len(c[0].buttons)==1 and not re.search('[\u2013\u2014]',c[0].title+c[0].body),[(a.title,a.body,a.buttons) for a in c]);check('and the tasks open in the notch',i.panel=='Tasks',i.panel);opened.clear();h.relay.answer(c[0],c[0].buttons[0][0]);check('its button leads to the page of Microsoft',len(opened)==1 and opened[0].startswith('https://developer.microsoft.com/') and 'webview2' in opened[0],opened)
    s=Stand();P.command=s.command;h.relay.items.clear();i.showpanel('');P.cannot='';h.openday(i);until(lambda:s.conns);s.say('!missing webview2');s.exit(3);until(lambda:cards());check('also when the click came first',len(cards())==1 and i.panel=='Tasks',(len(cards()),i.panel));s=start();check('once it is there, the planner opens',P.shown and P.up);stop()
    # Somebody wanted to rest. Without the planner that is a break of the timer.
    s=Stand();P.command=s.command;h.relay.items.clear();i.showpanel('');P.cannot='';h.timer.stop();rest=dict(act='rest.begin',session='lake',seconds=90);r=h.follow(rest,i);until(lambda:s.conns);s.say('!missing webview2');s.exit(3);until(lambda:cards());check('a rest without WebView2 is a break, and it is said once why',r and h.timer.until and (h.timer.total,h.timer.label)==(90,'Break') and len(cards())==1 and i.panel!='Tasks',(r,h.timer.total,h.timer.label,i.panel))
    P.cannot='webview2';h.timer.stop();r=h.follow(rest,i);check('also when that is known already',r and (h.timer.total,h.timer.label)==(90,'Break') and i.panel!='Tasks',(r,h.timer.total,i.panel));h.timer.stop();h.relay.items.clear();P.cannot=''
    def none():raise planner.Missing('The program is not here. It is built with build/planner_host.py.')
    P.command=none;h.relay.items.clear();i.showpanel('');h.openday(i);until(lambda:cards());c=cards();check('a program that is not there is said in words, and the tasks open',len(c)==1 and 'planner_host' in c[0].body and i.panel=='Tasks',[(a.title,a.body) for a in c]);P.command=lambda:(['Z:/nothing/DriftPlanner.exe'],str(room));h.relay.items.clear();i.showpanel('');P.cannot='';h.openday(i);until(lambda:cards());check('so is one that does not start',len(cards())==1 and i.panel=='Tasks',len(cards()))
    s=Stand();P.command=s.command;h.relay.items.clear();i.showpanel('');P.cannot='';h.openday(i)
    for k in (1,2):
        until(lambda:len(s.conns)>=k);s.exit(4)
        if k==1:until(lambda:len(s.conns)>1)
    until(lambda:cards());check('one that gives up is tried twice, then it is said',len(s.conns)==2 and len(cards())==1 and i.panel=='Tasks' and 'tasks are here' in cards()[0].body,(len(s.conns),len(cards())))
    s=Stand();P.command=s.command;h.relay.items.clear();i.showpanel('');P.cannot='';h.follow(rest,i)
    for k in (1,2):until(lambda:len(s.conns)>=k);s.exit(4)
    until(lambda:cards());check('when somebody wanted to rest, it speaks of the break and not of the tasks',len(cards())==1 and 'break' in cards()[0].body and 'tasks' not in cards()[0].body and h.timer.label=='Break' and i.panel!='Tasks',[a.body for a in cards()]);h.timer.stop();h.opens=False;P.cannot='';h.relay.items.clear()
    # The real way to the program, without starting it.
    del P.command;real=planner.program;built=[];planner.program=lambda:None
    try:
        import planner_host;make=planner_host.build
        def no(*a):raise SystemExit('The planner window needs WebView2Loader.dll in a folder.')
        planner_host.build=no
        try:P.command();check('without the parts it says what is missing',False)
        except planner.Missing as ex:check('without the parts it says what is missing','WebView2Loader' in str(ex),str(ex))
        planner_host.build=lambda out:(built.append(Path(out)),[Path(out)/'DriftPlanner.exe'])[1];line,where=P.command();check('a developer who has them gets it built',len(built)==1 and line[0].endswith('DriftPlanner.exe'),(built,line))
    finally:planner_host.build=make;planner.program=real
    if planner.program():
        line,where=P.command();check('it is started out of sight, with the page and a folder of its own beside the settings',line[1::2]==['--data','--page','--hidden'] and Path(line[2])==h.path.parent/'planner'==Path(where) and (Path(line[4])/'index.html').is_file() and line[6]=='1',line)
    caught.clear()
def cost():
    """What one change costs the thread that draws the notch, with 200 tasks and a full year."""
    rnd=random.Random(1);rows=[]
    for n in range(200):
        k=n%10;r=new(f'Something to do number {n}, with a few more words',**({} if k<3 else dict(date=day(rnd.randrange(1,60)),at=rnd.randrange(480,1300),deadline=k==3) if k<8 else dict(date=TODAY,at=rnd.randrange(620,1300)) if k==8 else dict(repeat='weekly',days=[rnd.randrange(7)],at=600)))
        if n%20==0:r[3]['spot']=[TODAY,rnd.randrange(620,1300)]
        if k in (1,2) and n%3 or n%20==10:r[3]['wait']=day(rnd.randrange(1,9))
        rows.append(r)
    life();rows+=o['tasks'][:1];put(*rows)
    for n in range(340):h.daybook.days[day(-n)]=dict(done=[[f'a{j}','Something',int(at(9))-86400*n,30] for j in range(6)],focus=3000,water=3,rest=120,line='')
    h.daybook.glow.clear();s=start();turns=[];real=P.begin,P.work;P.soon.timeout.disconnect();P.turn.timeout.disconnect();P.later.timeout.disconnect()
    def timed(fn):
        def go():
            t=clock_();fn();turns.append((clock_()-t)*1000)
        return go
    P.soon.timeout.connect(timed(P.begin));P.turn.timeout.connect(timed(P.work));P.later.timeout.connect(timed(P.calm));cheap=time.perf_counter;time.perf_counter=clock_;all_=[];most=[];acts=[];pure=[]
    try:
        for n in range(24):
            a=rows[20*(n%9)][3];a['mins']=20+n;turns.clear();P.nudge();until(lambda:not(P.soon.isActive() or P.turn.isActive() or P.due));all_.append(sum(turns));most.append(max(turns));until(lambda:not P.later.isActive() and not P.turn.isActive() and not P.due) if n%8==7 else None
        P.later.stop();P.calm()
        for n in range(60):   # The work alone. Between two pieces of it the app does other things, which makes them a little slower.
            rows[20*(n%9)][3]['mins']=60+n;t=clock_();P.begin()
            while P.due or P.part:P.work()
            pure.append((clock_()-t)*1000)
            if n%20==19 and min(pure)<1.6:break
        keep=h.save,h.refresh;h.save=lambda:True;h.refresh=lambda *a:None
        for n in range(24):t=clock_();P.act('task.mins',dict(id=rows[8*n+7][3]['id'],mins=30+n));acts.append((clock_()-t)*1000)
        h.save,h.refresh=keep
    finally:time.perf_counter=cheap
    print(f'     {len(P.near())} of {len(rows)} tasks are for today');print(f'     the command {statistics.median(acts):.2f} ms (best {min(acts):.2f}), telling the page {statistics.median(pure):.2f} ms (best {min(pure):.2f}). In the running app, in pieces: {statistics.median(all_):.2f} ms (best {min(all_):.2f}), the longest {statistics.median(most):.2f} ms')
    # The best round is the cost, the others also count what else this computer does.
    check('one change with 200 tasks costs at most 2 ms',min(pure)+min(acts)<=2,(min(pure),min(acts)));stop()
    P.soon.timeout.disconnect();P.turn.timeout.disconnect();P.later.timeout.disconnect();P.soon.timeout.connect(P.begin);P.turn.timeout.connect(P.work);P.later.timeout.connect(P.calm);h.daybook.days.clear();h.daybook.glow.clear();life();caught_()

# The real window.
PAGE='''import {createLink} from './link.js';
const host=window.chrome.webview,link=createLink(),say=m=>host.postMessage(m);let hellos=0,opens=[],revs=[];
host.addEventListener('message',async e=>{const m=e.data;if(m.t==='all')hellos++;if(m.t==='open')opens.push(m);if(m.rev)revs.push(m.rev);if(!m.ask)return;let value=null;
  try{value=await ({topics:()=>link.all(),call:()=>link.call(m.do,m.args).then(v=>({ok:true,...v}),x=>({ok:false,...x})),state:()=>({hellos,opens,rising:revs.every((r,i)=>!i||r>revs[i-1]),hidden:document.hidden,text:document.querySelector('p').textContent}),
    ticks:async()=>{const r=[];for(let i=0;i<100;i++)r.push(link.call('task.tick',{id:m.id,on:i%2===0}).then(()=>'done',e=>e.error));const all=await Promise.all(r);return all.reduce((a,b)=>({...a,[b]:(a[b]||0)+1}),{})},big:()=>{say({t:'do',n:9999,do:'water',by:1,x:'x'.repeat(70000)});return true},again:()=>{location.reload();return true},speed:async()=>{const a=[];for(let i=0;i<60;i++){const t=performance.now();await link.call('read',{text:''});a.push(performance.now()-t)}a.sort((x,y)=>x-y);return[a[30],a[54]]}})[m.ask]()}catch(x){value=String(x)}
  say({answer:m.k,value})});
link.on('day',d=>{document.querySelector('h1').textContent=d.greeting;document.querySelector('p').textContent=d.say});
say('ready');requestAnimationFrame(()=>{say('frame');say('warm')});'''
def window():
    import planner_window_test as W,psutil
    exe=os.environ.get('DRIFT_PLANNER_EXE') or str(W.planner_host.build(room/'app')[0]);page=W.page(room/'page');(page/'page.js').write_text(PAGE,'utf8');(page/'link.js').write_bytes(Path('planner/web/link.js').read_bytes());guard=W.Guard();answers={};count=[0]
    P.command=lambda:([exe,'--data',str(room/'data'),'--page',str(page),'--hidden','1','--test','1'],str(room));P.said.connect(lambda c,kind,m:answers.__setitem__(m['answer'],m['value']) if kind=='page' and 'answer' in m else None)
    class Seen:   # The guard looks after every window it is told about.
        def __init__(s,p):s.p=p;s.keys=False
    def ask(what,limit=20,**m):count[0]+=1;k=count[0];P.child.put(json.dumps(dict(m,ask=what,k=k)));return answers.pop(k) if until(lambda:k in answers,limit) else 'no answer'
    call=lambda do,**args:ask('call',do=do,args=args)
    life();t=clock_();P.ready();until(lambda:P.child and P.child.proc,20);W.Window.all.append(Seen(P.child.proc));check('the real window says hello',until(lambda:P.up,60),[*P.log]);print(f'     {1000*(clock_()-t):.0f} ms until the page has everything');check('and the page has all of it, out of sight',until(lambda:set(ask('topics'))==set(P.topics())) and not P.shown,P.log)
    P.want=dict(view='year',date='2026-12-25');t=clock_();P.open(i.scr);check('it opens',until(lambda:P.shown,30),[*P.log]);print(f'     {1000*(clock_()-t):.0f} ms from the click until it is shown');check('and the page knows where to go',[a['view'] for a in ask('state')['opens']]==['year'] and ask('state')['hidden'] is False,ask('state'));check('it shows the day in Drift\u2019s words',ask('state')['text']==P.topics(['day'])['day']['say'],ask('state'))
    a,b=ids()[2],ids()[5];Clock.at+=11;threading.Timer(.05,lambda:None).start();k=count[0]+1;count[0]=k;P.child.put(json.dumps(dict(ask='ticks',k=k,id=a)))
    for j in range(100):
        h.tick(b,j%2==0)
        if j%10==9:QTest.qWait(10)
    until(lambda:k in answers,30);got=answers.get(k) or {};check('a hundred quick ticks on both sides, none refused',sum(got.values())==100 and set(got)<={'done','late'} and until(lambda:sum('"ok": true' in a for a in P.answers.values())>=100),got);print(f'     {got.get("late",0)} of them answered later than 4 s, all at once on a busy computer');h.tick(b,True);same=until(lambda:{x['id']:x['done'] for x in ask('topics')['tasks']}=={r[3]['id']:tasks.ticked(r,now()) for r in o['tasks']},10);check('end the same on both sides',same and tasks.ticked(row(b),now()) and not tasks.ticked(row(a),now()));check('and the count only ever rose',ask('state')['rising'] is True);Clock.at+=11
    r=call('task.add',text='Call the bank tomorrow at 11');check('a sentence from the page is a task in Drift',r.get('ok') and row(r['id'])[0]=='Call the bank' and until(lambda:any(x['id']==r['id'] for x in ask('topics')['tasks'])),r);r=call('task.tick',id='0123456789',on=True);check('what is gone is said there',r=={'ok':False,'error':'gone','say':'That one is no longer there.'},r);n=o['water'];ask('big');check('a message that is too long goes nowhere, and the page lives on',ask('state')['hellos']>=1 and o['water']==n)
    loop=QEventLoop();count[0]+=1;k=count[0];w=QTimer();w.timeout.connect(lambda:k in answers and loop.quit());w.start(20);QTimer.singleShot(15000,loop.quit);P.child.put(json.dumps(dict(ask='speed',k=k)));loop.exec();w.stop();ms=answers.get(k) or [0,0];check('a question and its answer take less than a picture on the screen',0<ms[0]<16,ms);print(f'     {ms[0]:.1f} ms there and back, nine of ten within {ms[1]:.1f} ms');Clock.at+=11
    ask('again',limit=2);check('a page that starts again has everything again',until(lambda:isinstance(ask('topics',5),dict) and set(ask('topics',5))==set(P.topics()),30));P.hide();check('it hides',until(lambda:not P.shown,20) and P.child is not None);P.open(i.scr);check('and is back',until(lambda:P.shown,20));fam=psutil.Process(P.child.pid).children(recursive=True);p=P.child.proc;p.kill();check('killed, it is noticed',until(lambda:P.child is None,20));P.open(i.scr);until(lambda:P.child and P.child.proc,20);W.Window.all.append(Seen(P.child.proc));check('and the next click opens a new one',until(lambda:P.up and P.shown,60),[*P.log][-8:])
    p=P.child.proc;fam+=psutil.Process(p.pid).children(recursive=True);t=clock_();P.stop();t=clock_()-t;check('it ends with Drift, and nobody waits longer than a second and a half for it',until(lambda:p.poll() is not None,5) and t<2.2,(p.poll(),t));print(f'     {1000*t:.0f} ms until it was gone');guard.go=False;check('no window was ever on a screen and none took the keyboard',not guard.seen,guard.seen);check('nothing is left running',until(lambda:not[x for x in fam if x.is_running() and W.alive(x)],20),[x.pid for x in fam if x.is_running()]);caught_()
def apart():
    """The part with the window again, on a desktop of its own."""
    s=subprocess.STARTUPINFO();import win32service,win32con;desk=win32service.CreateDesktop('DriftPlannerTest',0,win32con.GENERIC_ALL,None);import win32process,win32event,win32api,msvcrt
    s=win32process.STARTUPINFO();s.lpDesktop='winsta0\\DriftPlannerTest';s.dwFlags=win32con.STARTF_USESTDHANDLES;me=win32api.GetCurrentProcess();sys.stdout.flush();s.hStdOutput=s.hStdError=win32api.DuplicateHandle(me,msvcrt.get_osfhandle(1),me,0,True,win32con.DUPLICATE_SAME_ACCESS);os.environ['DRIFT_APART']='1'
    p,*_=win32process.CreateProcess(None,subprocess.list2cmdline([sys.executable,'-u',str(HERE),'--window']),None,None,True,win32con.CREATE_NO_WINDOW,None,None,s);del os.environ['DRIFT_APART']
    if win32event.WaitForSingleObject(p,240000):win32process.TerminateProcess(p,1);return 1
    return win32process.GetExitCodeProcess(p)
if __name__=='__main__':
    began=clock_()
    try:
        for part in (window,) if WINDOW and APART else () if WINDOW else [p for p in (words,shapes,talk,commands,wrong,disk,ending,missing,cost,midnight) if not ONLY or p.__name__ in ONLY]:   # Time only goes forward, so midnight is last.
            print('--',part.__name__,flush=True);t=clock_()
            try:part();print(f'     {clock_()-t:.1f} s')
            except Exception:
                import traceback;check(part.__name__+' ran to its end',False,traceback.format_exc()[-900:]);h.guard(P.stop)
        if not APART and not STAND and sys.platform=='win32':bad+=['the real window'] if apart() else []
    finally:
        h.guard(P.stop);import shutil
        for _ in range(40):   # The ended browser holds its files for a moment longer.
            shutil.rmtree(room,ignore_errors=True)
            if not room.exists():break
            film.real_sleep(.25)
    print(f'{len(bad)} failed: {bad}' if bad else 'all fine',f'in {clock_()-began:.0f} s');finish(bool(bad))
