"""One life, told twice: the same things and the same commands go to Drift (app/planner.py) and to the stand-in the pages are built with (planner/test/fake.js), on the same days and at the same minute. Every answer and every topic has to be the same, field by field. What differs and does no harm stands in FINE with its reason, and is printed. With a temporary folder, no window is shown.

    toolchain/py/python.exe build/planner_same_test.py [2026-12-23 ...]        (days; without one all five)"""
import os,sys,json,subprocess;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path[:0]=['app','build']
import film
from film import Film,Clock
from drift import *
import planner,tasks,trackers as T,year,report,home as H,re,shutil,calendar
from planner import Refused
HERE=Path(__file__).resolve();SHOW='--all' in sys.argv;DAYS=[a for a in sys.argv[1:] if a[:1]!='-'] or ['2026-12-23','2026-12-31','2027-01-31','2027-02-28','2027-12-31'];clock_=film.real[1]
bad=[];caught=[];fine={};said=set();count={'answers':0,'topics':0,'fields':0,'sentences':0,'kites':0}
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',ascii(text)[1:-1],(ascii(more)[:1500] if not ok else ''),flush=True);bad.append(text) if not ok else None
seen=report.caught;report.caught=lambda ex,where='',*a:(caught.append((where,repr(ex))),seen(ex,where,*a))[1]
# What may differ, where, and why it does no harm. far: so much at most.
far=lambda most:lambda x,y:type(x) in (int,float) and type(y) in (int,float) and min(abs(x-y),abs(360-abs(x-y)))<=most
FINE=[(r'sky\.sun\.(?:height|compass)',far(2),'The stand-in knows the sun to half a degree by day and to two degrees deep in the night. Nobody sees that on the meadow.'),
    (r'sky\.moon\.height',far(3),'The stand-in knows how high the moon stands to three degrees.'),
    (r'sky\.moon\.compass',far(9),'And where it stands to a few degrees, more when it is right overhead or under the ground.'),
    (r'sky\.moon\.lit',far(.03),'How much of the moon is lit, to three hundredths.'),
    (r'sky\.(?:up|down|golden|dark)',far(3),'Sunrise, sunset, the golden hour and the dark, to three minutes.'),
    (r'lines\b.*',lambda x,y:True,'What the notch says about the day. No page of the planner reads it, so the stand-in only has a short version. What it says about kites is compared.')]
# ---- Both sides
class Stand:
    """The stand-in, a program of node at the other end of a line."""
    def __init__(s):s.p=subprocess.Popen([shutil.which('node'),str(HERE.parents[1]/'planner/test/same.mjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,encoding='utf8');s.out={};s.n=0   # n: a little time passes from one command to the next, so nobody asks for too much at once.
    def ask(s,**m):
        s.n+=1;s.p.stdin.write(json.dumps(dict(m,time=round(Clock.base*1000)+60*s.n))+'\n');s.p.stdin.flush();line=s.p.stdout.readline()
        if not line:raise SystemExit('The stand-in has ended.')
        return json.loads(line)
    def act(s,do,m):return s.ask(do=do,m=m)
    def topics(s):return s.ask(topics=1)
    def clock(s,iso,mins):s.ask(clock=[iso,mins])
    def past(s,id,title,days,mins):s.ask(past=dict(id=id,title=title,days=days,mins=mins))
class Real:
    """Drift, with everything it has, in a folder of its own."""
    def __init__(s):s.f=Film(size=(1180,620),music=False,season='Off',character='None');h=s.h=s.f.h;h.next.clear();h.job=lambda *a:None;h.refresh=lambda *a:None;h.battery=None;s.out={};s.P=h.planner;planner.land=lambda:'IN';T.sign_='\u20b9'
    def start(s,iso,mins,meets,births,weather):
        h,b,o=s.h,s.h.daybook,s.h.o;set_time(iso,mins);o['tasks'][:]=[];b.days.clear();b.goals.clear();b.trackers.clear();b.look.clear();b.home,b.money,b.books={},{},{};b.log.clear();b.sight.clear();b.index=None;b.glow.clear();b.changes.clear();b.turn+=1;b.sums+=1;o.update(water=0,goal=8,focusgoal=120,date=iso,start=8,end=22,clock24=True,ampm=False,quiet=False,unit='Celsius',motion=True);h.timer.stop();h.resting=0.;h.quiet=False
        m=h.handy.meet;m.rows=[dict(start=a['start'],end=a['end'],title=a['title'],room=a['room'],link='https://zoom.us/j/1' if a['join'] else '') for a in meets];m.days=[(dt.date.fromisoformat(d),dt.date.fromisoformat(d),n) for d,n in births];h.studio.weather=weather;P=s.P;P.undos.clear();P.held.clear();P.held['land']=(0,'IN');P.token=0;P.paged=None;P.past=None;P.lit={};P.litmark=None;P.fresh=set();P.seven={};P.today=None;P.cards={};P.ids=();P.stale={};P.stamp=None;s.out={}
    def act(s,do,m):
        try:return dict(ok=json.loads(json.dumps(s.P.act(do,json.loads(json.dumps(m))) or {})))
        except Refused as ex:return dict(no=ex.code,say=ex.say)
    def topics(s):return s.P.topics()
    def clock(s,iso,mins):
        """What Drift does at midnight and every minute, without looking at anything else of this computer."""
        h=s.h
        while dt.date.today().isoformat()<iso:set_time((dt.date.today()+dt.timedelta(1)).isoformat(),0);h.newday(dt.date.today().isoformat());[tasks.roll(r,dt.datetime.now()) for r in h.o['tasks']]
        set_time(iso,mins);[tasks.roll(r,dt.datetime.now()) for r in h.o['tasks']]
    def past(s,id,title,days,mins):[s.h.daybook.mark(id,title,dt.datetime.fromisoformat(d).timestamp()+9*3600,mins) for d in days]
def set_time(iso,mins):Clock.at=0;Clock.base=dt.datetime.fromisoformat(iso).timestamp()+mins*60
# ---- The names of things are other ones on each side, so they are paired. The same name has to mean the same thing everywhere.
class Pairs:
    def __init__(s):s.a,s.b={},{}
    def same(s,x,y):
        for head in ('t:','d:','task-'):
            if x.startswith(head) and y.startswith(head):x,y=x[len(head):],y[len(head):]
        if bool(x)!=bool(y):return False
        if s.a.setdefault(x,y)!=y or s.b.setdefault(y,x)!=x:return False
        return True
NAMES={'id','task','goal','item','next','key'}
def differ(x,y,p,at=''):
    """Every place where the two are not the same: where, Drift, the stand-in."""
    key=at.rsplit('.',1)[-1]
    if isinstance(x,dict) and isinstance(y,dict):return [c for k in {**x,**y} for c in differ(x.get(k,'(missing)'),y.get(k,'(missing)'),p,f'{at}.{k}')]
    if isinstance(x,list) and isinstance(y,list):
        if len(x)!=len(y):return [(at+'.length',x,y)]
        return [c for n,(a,b) in enumerate(zip(x,y)) for c in differ(a,b,p,f'{at}[{n}]')]
    count['fields']+=1
    if isinstance(x,str) and isinstance(y,str):
        if key=='undo':return [] if bool(x)==bool(y) else [(at,x,y)]
        if (key in NAMES and not (key=='next' and tasks.isdate(x)) and not (key=='goal' and not at.startswith('tasks')) or re.search(r'\.(?:list|noFit|ids)\[\d+\]$',at)) and x!='(missing)'!=y:return [] if p.same(x,y) else [(at,x,y)]
        if key in ('say','tip','title','sub','line','freeSay','detail','by','then','plain','tight','count','usual'):said.add(x)
    if type(x) in (int,float) and type(y) in (int,float) and x==y:return []
    return [] if type(x) is type(y) and x==y else [(at,x,y)]
def sift(what,rows,where):
    """What is left when everything that does no harm is taken away."""
    left=[]
    for at,x,y in rows:
        for n,(place,test,why) in enumerate(FINE):
            if re.fullmatch(place,at) and test(x,y):
                f=fine.setdefault(n,[0,why,at,x,y]);f[0]+=1;break
        else:left.append((at,x,y))
    if left:wrong.append((where,what,left))
    return left
wrong=[]
# ---- One life
class Life:
    def __init__(s,real,stand):s.sides=real,stand;s.pairs=Pairs();s.tops=None;s.where='';s.n=0;s.kept=[]
    def put(s,side,v):
        """What stands for something of this side: $name is the id of what that step made, @topic.path anything it tells."""
        if isinstance(v,dict):return {k:s.put(side,a) for k,a in v.items()}
        if isinstance(v,list):return [s.put(side,a) for a in v]
        if isinstance(v,str) and v[:1]=='$':name,_,part=v[1:].partition('.');return (side.out.get(name) or {}).get(part or 'id','nothing')
        if isinstance(v,str) and v[:1]=='@':
            a=s.tops[s.sides.index(side)]
            for k in v[1:].split('.'):
                m=re.fullmatch(r'(\w+)=(.*)',k);a=next((b for b in a if b[m[1]]==m[2]),{}) if m else a[int(k)] if isinstance(a,list) else a.get(k,'nothing')
            return a
        return v
    def do(s,name,what,/,see=True,**m):
        s.n+=1;count['answers']+=1;s.sides[0].P.times.clear();a,b=(side.act(what,s.put(side,m)) for side in s.sides);where=f'{s.where} {s.n} {what} {json.dumps(m,ensure_ascii=False)[:90]}'
        for side,r in zip(s.sides,(a,b)):
            if name:side.out[name]=r.get('ok') or {}
        if 'ok' in a and 'undo' in a['ok']:s.kept.append((what,m))
        sift('answer',differ(a,b,s.pairs,what),where)
        if see:s.look(where)
        return a
    def look(s,where=''):
        s.tops=[side.topics() for side in s.sides];count['topics']+=1;a,b=s.tops;rows=[]
        for k in {**a,**b}:rows+=differ(a.get(k,'(missing)'),b.get(k,'(missing)'),s.pairs if k!='lines' else Pairs(),k)
        kites=[[dict(id=c['id'],title=c['title'],sub=c['sub']) for c in l if c['sub'].endswith('on the ground')] for l in (T.lines(s.sides[0].h,dt.datetime.now()),b['lines'])];rows+=differ(*kites,s.pairs,'kites');count['kites']+=bool(kites[0])   # Drift has three better lines on most evenings, so its own rule is asked.
        return sift('topics',rows,where or s.where)
    def clock(s,iso,mins):
        for side in s.sides:side.clock(iso,mins)
        s.look(f'{s.where} the clock is {iso} {mins//60}:{mins%60:02}')
    def past(s,name,days,mins=20):
        for side in s.sides:side.past(side.out[name]['id'],tasks.find(s.sides[0].h.o['tasks'],s.sides[0].out[name]['id'])[0],days,mins)
every=lambda n,unit='days':dict(type='every',n=n,unit=unit);monthly=lambda d:dict(type='month',day=d);once=lambda iso:dict(type='once',date=iso);yearly=lambda m,d:dict(type='year',month=m,day=d)
def begin(real,stand,iso,mins=585,bare=False):
    """The same things on both sides: three meetings, birthdays in the calendar, the forecast of five days, the holidays. bare: no meetings and no birthdays, and a clock of twelve hours."""
    set_time(iso,mins);day=dt.date.fromisoformat(iso);on=lambda n:(day+dt.timedelta(n)).isoformat();stamp=lambda n,m:dt.datetime.fromisoformat(on(n)).timestamp()+m*60
    meets=[(0,570,30,'Team call','Zoom',True),(0,870,60,'Design review','',True),(0,1215,90,'Dinner with Asha','',False),(2,600,45,'Client call','',True),(5,660,60,'Interview with Kavya','',False)][:0 if bare else 9];rows=[dict(start=stamp(n,a),end=stamp(n,a+b),title=t,room=r,join=j) for n,a,b,t,r,j in meets]
    births=[('2026-03-14',"Asha's birthday"),(on(4),"Meera's birthday"),(on(0)[:4]+on(20)[4:],'birthday of Nila')][:0 if bare else 9];sky=[(1,24.4,19,'Mostly clear','clear'),(3,27,20,'Cloudy','cloud'),(61,26,20,'Some rain','rain'),(95,29,21,'Thunderstorm','rain'),(0,30,20,'Clear','clear')]
    real.start(iso,mins,rows,births,dict(place='Mumbai, IN',lat=19.08,lon=72.88,now=dict(weather_code=0,is_day=1,temperature_2m=27),hours=[],sky=[],days=[dict(day=on(n),code=c,high=a,low=b) for n,(c,a,b,_,_) in enumerate(sky)]))
    real.h.o.update(clock24=not bare,ampm=bare);key=lambda a:year.key(dict(start=a['start'],title=a['title']));model=lambda a,m:dict(key=key(a),title=a['title'],at=m[1],mins=m[2],join=a['join'],room=a['room']);later={}
    for a,m in zip(rows,meets):
        if m[0]:later.setdefault(on(m[0]),[]).append(model(a,m))
    look=real.topics()['look'];stand.out={};stand.ask(start=dict(date=iso,now=mins,weather='none',births=[[d[5:],re.sub(r"'s birthday|birthday of ",'',n)] for d,n in births],meetings=[model(a,m) for a,m in zip(rows,meets) if not m[0]],meets=later,water=dict(now=0,goal=8),look={**look},
        days=[a for y in range(day.year-1,day.year+3) for a in year.holidays('IN',y)],skies={on(n):dict(say=s,high=round(a),low=round(b),kind=k) for n,(_,a,b,s,k) in enumerate(sky)}))
    s=Life(real,stand);s.where=iso;return s,day,on
def household(s,day,on):
    """Things at home, and what one does with them."""
    back=lambda n:on(-n);new=lambda key,/,**m:s.do(key,'home.new',**m);last=calendar.monthrange(day.year,day.month)[1];near=min(last,day.day+3)
    new('monty',kind='plant',name='Marigold',rhythm=every(4),last=back(4));new('fern',kind='plant',name='the fern',rhythm=every(3),last=back(5),note='By the\tdoor',remind=True,at=480);new('curry',kind='plant',name='  Curry   leaf ',rhythm=every(5));new('cactus',kind='plant',name='Aloe',rhythm=every(2,'months'),last=back(31))
    new('rent',kind='bill',name='House rent',amount=12000,rhythm=monthly(1),last=back(day.day-1));new('broadband',kind='bill',name='Broadband',amount=799,rhythm=monthly(near));new('gas',kind='bill',name='Cooking gas',amount=905.5,rhythm=monthly(31));new('insurance',kind='bill',name='Insurance',amount=8400,rhythm=yearly(2,28));new('milk',kind='bill',name='Milk',amount=60,rhythm=every(2),last=back(1));new('free',kind='bill',name='The library card',rhythm=yearly(2,29))
    new('leo',kind='person',name='Leo',rhythm=every(2,'weeks'),last=back(21));new('farida',kind='person',name='Farida',rhythm=every(5),last=back(8));new('mum',kind='person',name='my aunt',rhythm=every(1,'months'));new('ravi',kind='person',name='Ravi',rhythm=every(1,'weeks'),last=back(7))
    new('bins',kind='chore',name='Take the bins out',rhythm=every(1,'weeks'),who=['Anita','Vikram','Anita ',' '],last=back(6));new('fan',kind='chore',name='Dust the fan',rhythm=every(3,'weeks'),last=back(22),who=['James']);new('pass',kind='own',name='Renew the pass',rhythm=once(on(7)));new('isp',kind='own',name='ISP visit',rhythm=once(on(0)));new('boiler',kind='own',name='Boiler service',rhythm=monthly(day.day))
    new('goa',kind='trip',name='Goa',rhythm=once(on(22)));new('hills',kind='trip',name='The hills',rhythm=once(on(400)));new('soon',kind='trip',name='Pune',rhythm=once(on(1)));new('ooty',kind='trip',name='Ooty',rhythm=once(on(30)),pack=['Tickets',' A  warm\tcoat ']);s.do('','undo',token='$ooty.undo');new('coorg',kind='trip',name='Coorg',rhythm=once(on(31)),pack=['Hat']);new('priya',kind='birthday',name='Priya',rhythm=yearly(1,3));new('leap',kind='birthday',name='James',rhythm=yearly(2,29));new('own',kind='birthday',name='Kiran',rhythm=yearly(day.month,day.day),at=600)
    s.do('w1','home.done',id='$monty');s.do('','home.done',id='$monty');s.do('','home.done',id='$monty',off=True);s.do('','home.done',id='$fern',date=back(1));s.do('','home.done',id='$leo');s.do('','home.done',id='$bins');s.do('','home.done',id='$isp');s.do('','home.done',id='$isp',off=True);s.do('','home.done',id='$isp');s.do('','home.done',id='$gas');s.do('','home.done',id='$boiler');s.do('','home.skip',id='$ravi');s.do('','home.skip',id='$fan');s.do('','home.skip',id='$rent');s.do('','home.skip',id='$curry')
    s.do('','home.change',id='$curry',name='Curry',rhythm=every(1,'weeks'),note='Only the soil');s.do('','home.change',id='$bins',who=['Vikram','Tara']);s.do('','home.change',id='$farida',last=back(2));s.do('','home.change',id='$broadband',rhythm=monthly(5),amount=850);s.do('','home.change',id='$pass',kind='trip');s.do('','home.change',id='$insurance',at=600,remind=True);s.do('','home.change',id='$goa',name='Goa again');s.do('','home.remove',id='$hills')
def lists(s,day,on):
    add=lambda n,l,t:s.do(n,'list.add',id=l,text=t);tick=lambda l,i,on_=True:s.do('','list.tick',id=l,item=f'${i}.item',done=on_)
    add('hat','$goa','Hat');add('cream','$goa',' Sun\n cream ');add('book','$goa','Book');tick('$goa','hat');s.do('shop','list.new',name=' Shopping ');add('rice','$shop','Rice');add('soap','$shop','Soap');add('tea','$shop','Tea');tick('$shop','rice');tick('$shop','soap');tick('$shop','soap',False);s.do('','list.drop',id='$shop',item='$tea.item');s.do('','list.clear',id='$shop');s.do('','list.clear',id='$shop');tick('$shop','soap');tick('$goa','cream');tick('$goa','book');s.do('flat','list.new',name='For the flat');s.do('','list.remove',id='$flat')
def purse(s,day,on):
    back=lambda n:on(-n);s.do('','money.set',on=True);s.do('lunch','spend.add',amount=240,text='lunch');s.do('','money.set',budget=42000);s.do('auto','spend.add',amount=85.5,text='Auto to the station');s.do('shoes','spend.add',amount=1200,text='Shoes',date=back(3));s.do('old','spend.add',amount=700,text='Medicine for Appa',date=back(35));s.do('fun','spend.add',amount=50.25,kind='fun')
    s.do('','spend.change',id='$lunch',amount=260,text='Lunch with Leo');s.do('','spend.change',id='$fun',date=back(1),kind='food',text='Tea');s.do('','spend.remove',id='$auto');s.do('','home.done',id='$broadband');s.do('','home.done',id='$broadband',off=True);s.do('','home.done',id='$milk');s.do('','home.done',id='$insurance',date=back(2));s.do('','track.add',id='money',by=30);s.do('','track.set',id='money',value=100,date=back(1));s.do('','track.set',id='money',value=500,date=back(4));s.do('','spend.change',id='@money.spends.kind=other.id',text='Sofa',kind='home')
    s.do('bike','jar.new',name='Bike',goal=60000,by=on(180));s.do('','jar.put',id='$bike',amount=21500);s.do('','jar.put',id='$bike',amount=-1500.5);s.do('mixer','jar.new',name='Mixer',goal=3600);s.do('','jar.put',id='$mixer',amount=3600);s.do('','jar.change',id='$bike',goal=1500000,by='2028-01-31');s.do('','jar.change',id='$bike',by='');s.do('bed','jar.new',name='Bed',goal=900,by=on(1));s.do('','jar.remove',id='$bed')
    s.do('','money.set',budget=4000);s.do('','money.set',hide=True,unit='\u20ac');s.do('','money.set',unit='');s.do('','money.set',unit='kr');s.do('','money.set',hide=False,unit='\u20b9');s.do('','money.set',on=False);s.do('','money.set',on=True,budget=60000)
def shelf(s,day,on):
    for n,v in ((2,30),(3,10),(5,20),(9,20)):s.do('','track.set',id='reading',date=on(-n),value=v)
    s.do('lantern','book.new',title='The Lantern Keeper',by='Ila Menon',pages=320);s.do('tea','book.new',title='Tea for the Tailor',by='Asha Kini',pages=180);s.do('rain','book.new',title='A Year of Rain');s.do('old','book.new',title='Old one',pages=90,state='done');s.do('','book.page',id='$lantern',at=142);s.do('','book.page',id='$lantern',at=130);s.do('','track.add',id='reading',by=10);s.do('','track.set',id='reading',value=100);s.do('','book.move',id='$rain',to=0)
    s.do('','book.page',id='$tea',at=9);s.do('','book.begin',id='$rain');s.do('','book.page',id='$rain',at=12);s.do('','book.end',id='$rain');s.do('','book.begin',id='$lantern');s.do('','book.change',id='$tea',title='Tea for a Tailor',pages=200,state='next');s.do('','book.end',id='$lantern');s.do('','book.begin',id='$old');s.do('kim','book.new',title='Kim',pages=1,state='now');s.do('','book.remove',id='$old');s.do('fig','book.new',title='Fig Street',pages=50,state='done');s.do('','book.goal',goal=12);s.do('','book.goal',goal=1)
def dinners(s,day,on):
    for n,t in ((0,'Dal and rice'),(2,'  Pasta\n bake '),(0,''),(8,'Khichdi'),(-3,'Soup'),(1,'Poha')):s.do('','week.meal',date=on(n),text=t)
def habits(s,day,on):
    """Kites, one after the other, and twelve of them at the end."""
    add=lambda n,t:s.do(n,'task.add',text=t);tick=lambda n,on_=True:s.do('','task.tick',id=f'${n}',on=on_);back=lambda *a:[on(-n) for n in a];w=[tasks.days[(day.weekday()+n)%7] for n in range(7)]
    add('swim',f'swim every {w[2]} at 8:00');add('run',f'run every {w[3]} at 7:30');add('guitar','practise guitar every day at 18:00');tick('guitar');tick('guitar',False);s.past('guitar',back(1,2,3,5,6,7,8));s.look('the days before');tick('guitar');add('stretch','Stretch every day at 11:00');tick('stretch');add('walk','Morning walk every weekday at 19:00');s.past('walk',back(1,2,3,4,5,6,7,8,9,10,11,12,13,14));s.look('the days before');s.past('swim',back(5,12,19));s.look('the days before')
    for n in range(7):add(f'h{n}',f'Habit number {n} every day at 2{n%3}:00')
    tick('h1');s.do('','task.edit',id='$h2',plan=dict(plain=True));s.do('','task.edit',id='$walk',plan=dict(text='A long walk'));tick('stretch',False)
def tasks_(s,day,on):
    back=lambda n:on(-n);s.do('invoice','task.add',text='Send the invoice today at 18:30, 45 min');s.do('call','task.add',text='Call Meera about Sunday');s.do('pay','task.add',text='Pay the rent by tomorrow 10:00');s.do('ink','task.add',text='Order ink for the printer',mins=10);[s.do('placed','task.add',text='Air the room',mins=15,date=on(n),at=610) or s.do('','task.remove',id='$placed') for n in (0,1,4)];s.do('','task.place',id='$ink',date=on(0),at=660);s.do('lease','task.add',text='Read the lease on friday');s.do('','task.wait',ids=['$call'],until=on(2));s.do('','task.mins',id='$lease',mins=60);s.do('','week.move',id='$ink',date=on(3));s.do('','week.move',id='$lease',date=on(1),at=900);s.do('','task.tick',id='$ink',on=True);s.do('','task.edit',id='$pay',plan=dict(date=on(4),at=720));s.do('milk','task.add',text='Buy milk');s.do('','task.edit',id='$milk',plan=dict(date=on(0)));s.do('','task.edit',id='$milk',plan=dict(date='',at=None));s.do('','task.edit',id='$milk',plan=dict(date=on(0),deadline=True));s.do('','task.edit',id='$milk',plan=dict(date=on(1),at=None));s.do('','task.remove',id='$milk');s.do('','task.remove',id='$lease');s.do('','read',text='Gym at 7:15');s.do('','water',by=1);s.do('','water',by=1);s.do('','water',by=-1)
    s.do('','week.read',**{'from':on(7)});s.do('','week.read',**{'from':on(-7)});s.do('','look.set',theme='dark',big=True,hidden=['jar','jar','plants'],weather=False,page='health');s.do('','look.set',theme='auto',big=False,hidden=[],weather=True,page='now');s.do('','look.set',sound=dict(volume=.5,scene='rain'));s.do('','look.set',sound=dict(music='m1'),level='low',festive=False)
    s.do('','focus.start',id='$pay',mins=25);s.do('','focus.stop');s.do('','focus.start',mins=50);s.do('','focus.stop');s.do('','rest.begin',session='minute',seconds=60);s.do('','rest.end',seconds=185)
def eye(s,day,on):
    """Trackers."""
    set_=lambda id,v,n=0:s.do('','track.set',id=id,value=v,date=on(-n));change=lambda id,**m:s.do('','track.change',id=id,**m)
    set_('sleep',[-50,400]);[set_('sleep',[-60+10*n,380+15*(n%4)],n) for n in range(1,7)];set_('mood',4);set_('energy',2);[(set_('mood',2+n%3,n),set_('energy',1+n%5,n)) for n in range(1,14)];change('reading',on=True);change('movement',on=True,goal=45);s.do('','track.add',id='movement',by=20);s.do('','track.add',id='movement',by=10,date=on(-1));change('medicine',on=True,parts=['Vitamin D','Iron','B12']);set_('medicine',3);set_('medicine',5,2);set_('medicine',2,3);change('medicine',parts=['Iron','Zinc','Vitamin D']);set_('medicine',7,1);change('medicine',parts=['Iron','Zinc','Vitamin D3']);change('medicine',parts=['Iron','Zink','Vitamin D3','Omega']);change('medicine',parts=['Iron','Zinc','Vitamin D3']);s.do('fewer','track.change',id='medicine',parts=['Vitamin D3','Iron']);[s.do('','life.month',see=False,id='medicine',date=on(-n)) for n in (0,2)];set_('medicine',1);s.do('','undo',token='$fewer.undo');[s.do('','life.month',see=False,id='medicine',date=on(-n)) for n in (0,2)];s.do('fewer','track.change',id='medicine',parts=['Vitamin D3','Iron']);s.do('','undo',token='$fewer.undo')
    change('without',on=True,name='Days without sugar');set_('without',1,12);set_('without',1,2);change('cycle',on=True);[set_('cycle',1,n) for n in (2,3,30,31,59)];change('money',on=True);s.do('calls','track.new',name='Calls home',kind='count',goal=2,unit='calls');s.do('','track.add',id='$calls',by=1);s.do('cash','track.new',name='Cash',kind='amount');s.do('','track.add',id='$cash',by=12.5);s.do('nap','track.new',name='Nap',kind='hours');s.do('','track.set',id='$nap',value=[840,870]);s.do('pain','track.new',name='Pain',kind='scale');s.do('','track.set',id='$pain',value=3);s.do('floss','track.new',name='Floss',kind='yes');s.do('','track.set',id='$floss',value=1);s.do('quit','track.new',name='No coffee',kind='since',since=on(-5))
    change('water',goal=6);change('focus',goal=90);change('$calls',order=0,step=2,private=True);set_('mood',None);set_('mood',5);s.do('','track.set',id='water',value=4);s.do('','track.set',id='water',value=5,date=on(-1));s.do('','track.remove',id='$pain')
    for id in ('sleep','mood','energy','medicine','without','cycle','reading','movement','money','water','journal','focus','$calls','$cash','$quit','$floss'):s.do('','life.month',see=False,id=id);s.do('','life.month',see=False,id=id,date=on(-6))
def balloons(s,day,on):
    steps=lambda *a:[dict(text=t) for t in a];s.do('balcony','goal.set',name='Fix the balcony',date=on(40),steps=steps('Measure the railing',' Buy the  paint ','','ISP cable'));s.do('tamil','goal.set',name='Learn Tamil letters');s.do('run5','goal.set',name='Run 5 km',date=on(-3),steps=steps('Walk 3 km'));s.do('far','goal.set',name='A long trip',date=on(400),steps=steps('Save'))
    st=lambda g,n:f'@goals.list.{g}.steps.{n}.id';s.do('','goal.step',id='$balcony',step=st(0,0),done=True);s.do('place','goal.place',id='$balcony',step=st(0,1),date=on(1),at=600);s.do('','goal.place',id='$balcony',step=st(0,1),date=on(2));s.do('','task.tick',id='$place.task',on=True);s.do('','goal.step',id='$balcony',step=st(0,2),done=True);s.do('','goal.step',id='$balcony',step=st(0,2),done=False);s.do('','goal.step',id='$run5',step=st(2,0),done=True);s.do('','goal.set',id='$tamil',name='Learn Tamil',date=on(5),steps=steps('The vowels','Read a sign'));s.do('','goal.drop',id='$far')
def pages(s,day,on):
    s.do('p1','journal.set',date=on(0),text='Woke early.\r\nThe street was still.\t');s.do('p2','journal.set',date=on(0),text='Woke early. More.');s.do('p3','journal.set',date=on(-6),text='Only for a moment.');s.do('p4','journal.set',date=on(-6),text='');s.do('','undo',token='$p4.undo');s.do('','journal.set',date=on(-6),text=' \n ');s.do('','journal.set',date=on(-3),text='x'*300);s.do('','day.line',date=on(-4),text='A quiet  one');s.do('','day.line',date=on(0),text='Rain');s.do('','journal.read',date=on(-3));s.do('','journal.read',date=on(-1));s.do('','journal.read',date=on(-4))
SENTENCES='''water Monty every 4 days|rent 12000 on the 1st|call mum every 2 weeks|Goa on 14 January|spent 240 on lunch|save 60000 for a bike by June|read The Lantern Keeper 320 pages|dinner Friday pasta|drank 2 glasses|slept 23:10 to 6:40|read 20 pages|Asha's birthday on 3 March|birthday of Priya on 29 february|clean the fan every 3 weeks|stretch every day
Water the fern every other day|pay the rent \u20b912,000 on the 31st|broadband 799 every month|phone Leo every month|ring ISP every week|Trip to the hills on 29 February 2028|a holiday in sri lanka from 2 may|weekend trip on Saturday|paid 1,250.50 for shoes yesterday|SPENT 60|spent 85 on the 3rd|paid 500 for petrol on Monday|spent 40 on tea on 30 december|save 5000 for shoes|save 5000 for a bed by the end of march 2028|save up 900 for a rug until 3 may|save 100 for x by 31 december|read Kim by Rudyard Kipling 288 pages|read Emma 30 pages|biryani for dinner|soup for dinner tomorrow|dinner: dal|dinner sunday: rice and curd|had a glass of water|drank eleven glasses of water|slept 11 to 7|slept 12 to 6|slept 12:30 to 7|slept 12 to 2|slept 12:00 to 14:00|slept 12 pm to 6|slept 12 to 1 pm|slept from 11:30 pm until 7 am|slept 0:30 to 8.15|walked 45 minutes|ran for 1 hour|swam 2 h|electricity 1450.75 due on the 5th of every month|gym 900 a month
send the invoice|Dentist on 14 January|call Meera on Friday at 5 pm|dinner with Asha on Friday at 8 pm|spent 2 hours on the report|buy a gift for Asha's birthday on 3 March|read the contract|call Room 204 on the 5th|book a table for dinner on Friday|order 20 pens on the 5th|water|every 4 days|save 30 minutes for reading|read chapter 3|slept badly|spent 0 on lunch|rent 5 on the 1st|read 0 pages|drank 0 glasses|Goa on 31 February|slept 5 to 5|call mum|water the plants tomorrow|1|\u20b9|(((|on the 1st|spent on|dinner|read pages|birthday on 3 March|Gym every monday at 7am|Water the garden every weekday at 19:00|Pay the fees by friday 18:00, 20 min|Send the slides tomorrow 9:30|Run every tuesday and saturday|review the plan in 2 weeks|Call Sam in 20 minutes|Party every year on 14 july|Rates every month on the 15th|lunch at noon|write 45 min
water Lily every 0 days|water every 4 days|call the ISP every 3 months|clean every 1 week|bins every two weeks|save 0 for a bike|paid 500 on 31 february|goa today|Mum's birthday on 31 april|james' birthday on 3 March|Call Sam in 3 days at 5pm|Renew the pass at 9:30 in 2 weeks|Monthly report on 5 january|Monthly report by 31 january at 6pm|Monthly review tomorrow|Monthly report in 2 weeks at 6pm|Monthly report by friday|Weekly report on friday|Weekly report by monday 10am|Party 29 feb at 6pm|Exam on 31 june at 9|Party 29 feb 2027 at 6pm|Backup monthly on the 35th at 9|Check the 31 june photos tomorrow at 9|spent $12 on coffee|dinner tonight khichdi|dinner 24 december cake|read ten pages|walked 0 minutes|had 3 glasses|goa in may|mysore on monday|spent 1e9 on lunch|spent 12.5 for tea and a very long walk to the other end of the town where the good tea is, with everybody'''
def words(s,day,on):
    """Everything somebody may write into the plus: read, and kept, as it is and only as a task."""
    texts=[a for l in SENTENCES.split('\n') for a in l.split('|')];count['sentences']=len(texts)
    for t in texts:s.do('','plus.read',see=False,text=t)
    s.do('','money.set',on=False)
    for t in texts[1:6]+['save 5000 for shoes','paid 500 for petrol on Monday']:s.do('','plus.read',see=False,text=t)
    s.do('','plus.add',text='spent 240 on lunch');s.do('','money.set',on=True)
    for t in texts[:15]+['Water the garden every weekday at 19:00','call Meera on Friday at 5 pm','read ten pages']:s.do('','plus.add',text=t)
    for t in ('water Lily every 4 days','stretch every day','spent 240 on lunch'):s.do('','plus.add',text=t,plain=True)
def nonsense(s,day,on):
    """What makes no sense is refused in the same words, and changes nothing."""
    P=dict(kind='plant',name='X',rhythm=every(4));no=lambda what,/,**m:s.do('',what,see=False,**m);back=lambda n:on(-n)
    for more in (dict(name=' \x00'),dict(rhythm=None),dict(rhythm=every(0)),dict(rhythm=every(367)),dict(rhythm=every(True)),dict(rhythm=every(2,'years')),dict(rhythm=monthly(32)),dict(rhythm=yearly(2,30)),dict(rhythm=[1]),dict(rhythm=dict(type=['x'])),dict(kind='trip'),dict(kind='birthday'),dict(kind='cat'),dict(kind=None),dict(kind=['x']),dict(rhythm=once(back(1))),dict(rhythm=once('2027-02-30')),dict(amount=-1),dict(amount='5'),dict(at=1440),dict(at=5.5),dict(last=on(1)),dict(last='x'),dict(last=5),dict(who='Anita'),dict(who=[5]),dict(who=['a']*9),dict(remind=1),dict(note=5),dict(colour='red')):no('home.new',**{**P,**more})
    for m in ({},dict(kind='plant'),dict(kind='plant',name='x'),dict(kind='trip',name='x')):no('home.new',**m)
    trip=dict(kind='trip',name='Ooty',rhythm=once(on(30)))   # a trip and what to pack for it: all of it or nothing
    for m in (dict(P,pack=['Hat']),dict(trip,pack='Hat'),dict(trip,pack=[5]),dict(trip,pack=[' ']),dict(trip,pack=['Hat',' ']),dict(trip,pack=['x']*101),dict(trip,pack=dict(a=1))):no('home.new',**m)
    I='$monty';J='$bike';B='$tea'
    for what,m in (('home.change',dict(id=I)),('home.change',dict(id=I,kind='trip')),('home.change',dict(id=I,kind='birthday')),('home.change',dict(id=I,rhythm=once(back(2)))),('home.change',dict(id='nobody',name='x')),('home.change',dict(name='x')),('home.done',dict(id='nobody')),('home.done',dict(id=['x'])),('home.done',dict()),('home.done',dict(id=I,date=on(1))),('home.done',dict(id=I,date='2020-01-01')),('home.done',dict(id=I,off='yes')),('home.done',dict(id=I,off=True)),('home.skip',dict(id='$goa')),('home.remove',dict(id='x')),('home.done',dict(id='@home.items.name=Priya.id')),('home.change',dict(id='@home.items.name=Meera.id',name='x')),('home.remove',dict(id='@home.items.name=Asha.id')),('home.skip',dict(id='@home.items.name=Priya.id')),
        ('list.new',dict(name='')),('list.new',dict()),('list.add',dict(id='$shop',text='  ')),('list.add',dict(id='$shop')),('list.add',dict(id='$shop',text=5)),('list.add',dict(id='x',text='a')),('list.tick',dict(id='$shop',item='x',done=True)),('list.tick',dict(id='$shop',item='$soap.item')),('list.tick',dict(id='$shop',item='$soap.item',done=1)),('list.drop',dict(id='$shop',item=None)),('list.clear',dict(id=None)),('list.remove',dict(id='$goa')),('list.remove',dict(id='x')),
        ('spend.add',dict(amount=0)),('spend.add',dict(amount=.001)),('spend.add',dict(amount='240')),('spend.add',dict(amount=True)),('spend.add',dict(amount=2e9)),('spend.add',dict()),('spend.add',dict(amount=5,date=on(1))),('spend.add',dict(amount=5,date='2024-12-25')),('spend.add',dict(amount=5,kind='cats')),('spend.add',dict(amount=5,kind=['food'])),('spend.add',dict(amount=5,text=5)),('spend.change',dict(id='$lunch')),('spend.change',dict(id='x',amount=5)),('spend.remove',dict(id='x')),('spend.remove',dict()),
        ('jar.new',dict(name='Bed')),('jar.new',dict(goal=5)),('jar.new',dict()),('jar.new',dict(name='Bed',goal=5,by=on(0))),('jar.new',dict(name='Bed',goal=.5)),('jar.new',dict(name='Bed',goal=5,have=5)),('jar.put',dict(id=J,amount=0)),('jar.put',dict(id=J)),('jar.put',dict(id=J,amount=-30000000)),('jar.put',dict(id=J,amount=-3000000)),('jar.put',dict(id=J,amount=1e9)),('jar.put',dict(id=J,amount='5')),('jar.put',dict(id='x',amount=5)),('jar.change',dict(id=J)),('jar.change',dict(id=J,goal=0)),('jar.change',dict(id=J,by='x')),('jar.remove',dict(id=5)),('money.set',{}),('money.set',dict(budget=-1)),('money.set',dict(on='yes')),('money.set',dict(hide=1)),('money.set',dict(unit='x'*9)),('money.set',dict(unit=5)),('money.set',dict(colour=1)),
        ('book.new',dict(title='')),('book.new',dict()),('book.new',dict(title=5)),('book.new',dict(title='x',pages=1.5)),('book.new',dict(title='x',pages=20001)),('book.new',dict(title='x',state='soon')),('book.new',dict(title='x',at=5)),('book.page',dict(id=B,at=201)),('book.page',dict(id=B,at=-1)),('book.page',dict(id=B)),('book.page',dict(id=B,at='5')),('book.page',dict(id='$lantern',at=3)),('book.page',dict(id='x',at=1)),('book.move',dict(id='$kim',to=1)),('book.move',dict(id=B,to=-1)),('book.move',dict(id=B)),('book.move',dict(id='x',to=1)),('book.change',dict(id=B)),('book.change',dict(id=B,pages=5)),('book.change',dict(id=B,title=' ')),('book.change',dict(id='x',title='a')),('book.begin',dict(id=None)),('book.end',dict()),('book.remove',dict(id=['x'])),('book.goal',dict(goal=-1)),('book.goal',dict()),('book.goal',dict(goal=1000)),('book.goal',dict(goal='5')),
        ('week.meal',dict(date='x',text='a')),('week.meal',dict(date=on(400),text='a')),('week.meal',dict(text='a')),('week.meal',dict(date=on(0),text=5)),('week.meal',dict(date=on(0))),('week.read',dict()),('week.read',{'from':on(371)}),('week.read',{'from':'2027-02-29'}),('week.move',dict(id='x',date=on(1))),('week.move',dict(id='$stretch',date=on(1))),('week.move',dict(id='$call',date=on(-1))),('week.move',dict(id='$call',date=on(371))),('week.move',dict(id='$ink',date=on(1))),
        ('plus.read',dict()),('plus.read',dict(text=5)),('plus.read',dict(text=' ')),('plus.add',dict(text=' ')),('plus.add',dict()),('plus.add',dict(text='x',plain=1)),
        ('track.set',dict(id='mood')),('track.set',dict(id='mood',value=6)),('track.set',dict(id='mood',value=0)),('track.set',dict(id='mood',value=True)),('track.set',dict(id='mood',value=3,date=on(1))),('track.set',dict(id='mood',value=3,date='1999-01-01')),('track.set',dict(id='x',value=3)),('track.set',dict(value=3)),('track.set',dict(id='sleep',value=[0,5])),('track.set',dict(id='sleep',value=[-721,300])),('track.set',dict(id='sleep',value=[1,2,3])),('track.set',dict(id='focus',value=5)),('track.set',dict(id='journal',value=1)),('track.set',dict(id='water',value='3')),('track.set',dict(id='reading',value=1.5)),('track.set',dict(id='medicine',value=8)),('track.set',dict(id='money',value=-5)),('track.set',dict(id='money',value=.001)),('track.add',dict(id='mood',by=1)),('track.add',dict(id='water',by=0)),('track.add',dict(id='water',by=1.5)),('track.add',dict(id='water',by=20000)),('track.add',dict(id='water')),
        ('track.change',dict(id='water')),('track.change',dict(id='water',goal=0)),('track.change',dict(id='water',goal=25)),('track.change',dict(id='water',name=' ')),('track.change',dict(id='mood',goal=3)),('track.change',dict(id='mood',unit='x')),('track.change',dict(id='sleep',parts=['a'])),('track.change',dict(id='mood',on=1)),('track.change',dict(id='without',since=on(1))),('track.change',dict(id='mood',kind='count')),('track.change',dict(id='mood',order=-1)),('track.change',dict(id='x',on=True)),('track.new',dict(name='',kind='count')),('track.new',dict(name='x',kind='page')),('track.new',dict(name='x')),('track.new',dict(name='x',kind='count',on=False)),('track.new',dict(name='x',kind='yes',parts=[5])),('track.new',dict(name='x',kind='scale',goal=3)),('track.remove',dict(id='mood')),('track.remove',dict(id='x')),('life.month',dict(id='x')),('life.month',dict(id='mood',date=on(1))),
        ('goal.set',dict()),('goal.set',dict(name=' ')),('goal.set',dict(name='x',date='x')),('goal.set',dict(name='x',steps='a')),('goal.set',dict(name='x',steps=[5])),('goal.set',dict(name='x',steps=[dict(text='a')]*41)),('goal.set',dict(id='x',name='a')),('goal.set',dict(name='x',colour=1)),('goal.step',dict(id='x',step='y',done=True)),('goal.step',dict(id='$balcony',step='y',done=True)),('goal.step',dict(id='$balcony',step='@goals.list.0.steps.0.id')),('goal.place',dict(id='$balcony',step='@goals.list.0.steps.0.id',date=on(1))),('goal.place',dict(id='$balcony',step='@goals.list.0.steps.2.id',date=on(-1))),('goal.place',dict(id='$balcony',step='@goals.list.0.steps.2.id')),('goal.drop',dict(id='x')),
        ('journal.set',dict(text='a')),('journal.set',dict(date=on(1),text='a')),('journal.set',dict(date=on(0),text='a'*20001)),('journal.set',dict(date=on(0))),('journal.read',dict()),('journal.read',dict(date=on(1))),('day.line',dict(date='x',text='a')),('day.line',dict(date=on(1),text='a')),('day.line',dict(date=on(0),text=5)),
        ('task.add',dict(text=' ')),('task.add',dict()),('task.add',dict(text=5)),('task.add',dict(text='x',mins=4)),('task.add',dict(text='x',mins='30')),('task.add',dict(text='x',date=on(1))),('task.add',dict(text='x',date=on(-1),at=600)),('task.add',dict(text='x',date=on(1),at=1440)),('task.tick',dict(id='$pay')),('task.tick',dict(id='$pay',on=1)),('task.tick',dict(id='x',on=True)),('task.tick',dict(on=True)),('task.edit',dict(id='$pay')),('task.edit',dict(id='$pay',plan={})),('task.edit',dict(id='$pay',plan=dict(colour=1))),('task.edit',dict(id='$pay',plan=dict(text=' '))),('task.edit',dict(id='$pay',plan=dict(repeat='weekly'))),('task.edit',dict(id='$pay',plan=dict(repeat='hourly'))),('task.edit',dict(id='$pay',plan=dict(days=[7]))),('task.edit',dict(id='$pay',plan=dict(at=1440))),('task.edit',dict(id='$pay',plan=dict(date='2027-02-30'))),('task.edit',dict(id='$pay',plan=dict(lead=-1))),
        ('task.place',dict(id='$call')),('task.place',dict(id='$call',date=on(0))),('task.place',dict(id='$call',date=on(-1),at=600)),('task.place',dict(id='x',date=on(0),at=600)),('task.mins',dict(id='$call',mins=481)),('task.mins',dict(id='$call')),('task.wait',dict(ids=[],until=on(1))),('task.wait',dict(ids=['$call'],until=on(0))),('task.wait',dict(ids=['x'],until=on(1))),('task.wait',dict(ids='$call',until=on(1))),('task.remove',dict(id='x')),('task.remove',dict()),('read',dict(text=5)),('read',dict()),('read',dict(text='')),('focus.start',dict(mins=0)),('focus.start',dict(mins=25,id='x')),('focus.start',dict()),('rest.begin',dict(seconds=60)),('rest.begin',dict(session='minute',seconds=29)),('rest.begin',dict(session='x'*41,seconds=60)),('rest.end',dict(seconds=-1)),('rest.end',dict()),('meeting.join',dict()),('meeting.join',dict(key='x')),
        ('look.set',dict(sound=dict(volume=2))),('look.set',dict(sound=dict(colour=1))),('look.set',dict(sound='loud')),('look.set',dict(view='list')),('look.set',dict(theme='blue')),('look.set',dict(big=1)),('look.set',dict(hidden='jar')),('look.set',dict(hidden=['a b'])),('look.set',dict(weather=None)),('look.set',dict(page='life')),('look.set',{}),('water',dict(by=2)),('undo',dict(token='u999')),('undo',dict()),('fly',{}),('home.fly',{})):no(what,**m)
    s.look('after all that was refused')
def takeback(s,day,on):
    """Undo: the last steps, one after the other, each side as it was. Then what somebody changed since stays."""
    def flat(v):   # Things ticked in the same second may change places.
        if isinstance(v,list):v=[flat(a) for a in v];return sorted(v,key=lambda a:(a['at'],a['key'])) if v and isinstance(v[0],dict) and 'key' in v[0] and 'at' in v[0] else v
        return {k:flat(a) for k,a in v.items()} if isinstance(v,dict) else v
    was=[json.dumps(flat(t),sort_keys=True) for t in s.tops]
    for n,(what,m) in enumerate((('home.done',dict(id='$monty')),('home.skip',dict(id='$fern')),('home.change',dict(id='$fern',name='Fernando',rhythm=every(9))),('home.remove',dict(id='$goa')),('list.tick',dict(id='$goa',item='$hat.item',done=False)),('list.clear',dict(id='$goa')),('list.new',dict(name='New')),('spend.add',dict(amount=77,text='Cake')),('spend.change',dict(id='$lunch',amount=5,date=on(-2))),('spend.remove',dict(id='$lunch')),('jar.put',dict(id='$bike',amount=5)),('jar.remove',dict(id='$mixer')),('money.set',dict(budget=5,unit='\u00a3',hide=True)),('book.page',dict(id='$tea',at=99)),('book.begin',dict(id='$lantern')),('book.move',dict(id='$tea',to=9)),('book.remove',dict(id='$tea')),('book.goal',dict(goal=30)),('week.meal',dict(date=on(1),text='Idli')),('track.set',dict(id='sleep',value=[0,300])),('track.add',dict(id='money',by=9)),('track.change',dict(id='medicine',parts=['One'])),('track.new',dict(name='New',kind='count')),('goal.step',dict(id='$balcony',step='@goals.list.0.steps.0.id',done=False)),('goal.drop',dict(id='$tamil')),('goal.set',dict(name='New')),('journal.set',dict(date=on(-3),text='')),('task.tick',dict(id='$guitar',on=False)),('task.edit',dict(id='$pay',plan=dict(repeat='monthly',day=31,at=700))),('task.edit',dict(id='$pay',plan=dict(deadline=False,text='Rent'))),('task.place',dict(id='$call',date=on(1),at=600)),('task.wait',dict(ids=['$call','$invoice'],until=on(3))),('task.add',dict(text='New one')),('week.move',dict(id='$call',date=on(4))),('task.remove',dict(id='$call')),('plus.add',dict(text='read 20 pages')),('plus.add',dict(text='water Fig every 3 days')),('plus.add',dict(text="Uma's birthday on 3 May")))):
        a=s.do('undoing',what,see=n%4==0,**m)
        if 'ok' not in a:check(f'{s.where} {what} before undo',False,a);continue
        s.do('','undo',token='$undoing.undo');left=[k for side,t,w in zip(('Drift','stand-in'),s.tops,was) for k in t if json.dumps(flat(t[k]),sort_keys=True)!=json.dumps(json.loads(w)[k],sort_keys=True)]
        if left:wrong.append((f'{s.where} undo of {what} {m}','back',[(k,'it was other before','') for k in left]))
    for a,b in ((('home.done',dict(id='$monty')),('home.change',dict(id='$monty',note='Later'))),(('spend.add',dict(amount=9,text='A')),('spend.add',dict(amount=5,text='B'))),(('list.add',dict(id='$shop',text='One')),('list.add',dict(id='$shop',text='Two'))),(('jar.put',dict(id='$bike',amount=5)),('jar.change',dict(id='$bike',name='B'))),(('book.goal',dict(goal=7)),('book.goal',dict(goal=8))),(('week.meal',dict(date=on(1),text='A')),('week.meal',dict(date=on(1),text='B'))),(('track.set',dict(id='mood',value=1)),('track.set',dict(id='mood',value=2))),(('journal.set',dict(date=on(-2),text='A')),('journal.set',dict(date=on(-2),text='B')))):
        s.do('first',a[0],see=False,**a[1]);s.do('second',b[0],**b[1]);s.do('','undo',token='$first.undo');s.do('','undo',token='$second.undo');s.do('','undo',token='$second.undo')
    for n in range(21):s.do(f'g{n}','book.goal',see=False,goal=n)
    s.do('','undo',token='$g0.undo');s.do('','undo',token='$g1.undo')
def evening(s,day,on):
    """A day with nothing but three kites and a task: the last of them on the ground, one that flies after midnight, and undo when something else has changed since."""
    tick=lambda n,on_=True,**m:s.do(m.get('key',''),'task.tick',id=f'${n}',on=on_)
    for n,t in (('tea','Tea on the roof every day at 7:00'),('run','Run every weekday at 8:00'),('sing',f'Sing every {tasks.days[day.weekday()]} at 9:00'),('sort','Sort the photos')):s.do(n,'task.add',text=t)
    s.past('tea',[on(-n) for n in (1,2,3,6)],10);s.clock(on(0),1085);tick('tea');s.clock(on(0),1200);tick('sing');s.clock(on(1),30);tick('tea',key='late');tick('run');s.clock(on(1),500);tick('tea');s.do('','undo',token='$late.undo');tick('sort',key='sorted');s.do('','task.edit',id='$sort',plan=dict(text='Sort all the photos'));s.do('','undo',token='$sorted.undo');s.do('mins','task.mins',id='$sort',mins=90);s.do('','task.place',id='$sort',date=on(1),at=900);s.do('','read',text='Meet Leo tomorrow at 0:15');s.do('','task.add',text='Post the letter by tomorrow 13:05, 20 min');s.do('','plus.add',text='Dentist on 14 march at 12:00');s.do('','week.move',id='$sort',date=on(3));s.do('','undo',token='$mins.undo');s.clock(on(2),1300);s.clock(on(8),480)
def farther(s,day,on):
    """What only some pages ask for: a whole year of one thing, an earlier year, words in the journal, a goal that sails away, and a very long page."""
    y=day.year;ask=lambda what,/,**m:s.do('',what,see=False,**m);n=366 if calendar.isleap(y) else 365
    for id in ('habits','sleep','mood','medicine','water','focus','rest','reading','money','journal','without','cycle','$calls'):ask('life.year',id=id,year=y);ask('life.year',id=id,year=y-1)
    a=ask('life.year',id='mood',year=y);days=(a.get('ok') or {}).get('days') or [];j=(day-dt.date(y,1,1)).days;check(f'{s.where} a year of the mood',len(days)==n and days[j]==100 and all(type(v) is int and 0<=v<=100 for v in days) and not any(days[j+1:]),a if 'ok' not in a else days[j-3:j+3])
    a=ask('life.year',id='habits',year=y);days=(a.get('ok') or {}).get('days') or [];check(f'{s.where} a year of the habits',len(days)==n and any(days[max(0,j-8):j]) if j>8 else len(days)==n,a if 'ok' not in a else days[max(0,j-14):j+2])
    a=ask('year.read',year=y-1).get('ok') or {};check(f'{s.where} the year before',(a.get('year'),a.get('today'),a.get('left'))==(y-1,-1,0) and len(a['lights'])==len(a['done'])==365+calendar.isleap(y-1) and (y<2027 or any(m['name']=='Independence Day' for m in a['marks'])),a and {k:v for k,v in a.items() if k!='lights'})
    for m in ({},dict(year=y),dict(year=1999),dict(year=str(y-1)),dict(year=True)):ask('year.read',**m)
    for m in ({},dict(id='mood'),dict(id='x',year=y),dict(year=y),dict(id='mood',year=y+1),dict(id='mood',year=1999),dict(id=5,year=y)):ask('life.year',**m)
    a=ask('journal.find',text=' STREET ');ask('journal.find',text='quiet');ask('journal.find',text='rain');ask('journal.find',text='nothing like that');[ask('journal.find',**m) for m in ({},dict(text=' '),dict(text=5),dict(text='x'*81))];ask('journal.set',date=on(-9),text='Caf\u00e9 with \u00c9lodie');b=ask('journal.find',text='cafe with elodie');check(f'{s.where} words in the journal',b=={'ok':dict(days=[on(-9)])} and a=={'ok':dict(days=[])},(a,b))
    s.do('sail','goal.set',name='Read the atlas',steps=[dict(text='Borrow it')]);last=lambda:s.tops[0]['goals']['list'][-1];g=dict(id='$sail');check(f'{s.where} a goal that has not sailed',last().get('sailed')=='',last());ask('goal.sail',**g,on=True);s.do('','goal.step',**g,step=f"@goals.list.{len(s.tops[0]['goals']['list'])-1}.steps.0.id",done=True)
    for m in ({},dict(g,on=1),dict(id='x',on=True),dict(on=True)):ask('goal.sail',**m)
    s.do('gone','goal.sail',**g,on=True);check(f'{s.where} a finished goal sails, and the day is kept',last().get('sailed')==on(0),last());s.do('','undo',token='$gone.undo');check(f'{s.where} undo brings it back',last().get('sailed')=='',last());s.do('','goal.sail',**g,on=True);s.do('','goal.sail',**g,on=False);s.do('','goal.sail',**g,on=True);s.do('','goal.step',**g,step=f"@goals.list.{len(s.tops[0]['goals']['list'])-1}.steps.0.id",done=False);check(f'{s.where} with a step to do it is here again',last().get('sailed')=='',last());s.do('','goal.drop',**g)
    s.do('long','journal.set',date=on(-8),text='The hills. '*1800);a=ask('journal.read',date=on(-8));check(f'{s.where} a long page is kept whole',len((a.get('ok') or {}).get('text',''))>=19799,a.get('no'));s.do('','undo',token='$long.undo')
PARTS=household,lists,purse,shelf,dinners,habits,tasks_,eye,balloons,pages,farther,words,nonsense,takeback
def live(real,stand,iso):
    s,day,on=begin(real,stand,iso);s.look(f'{iso} nothing is there yet')
    for part in PARTS:
        n=len(wrong);t=clock_()
        try:part(s,day,on)
        except Exception as ex:import traceback;traceback.print_exc();check(f'{iso} {part.__name__} runs to its end',False,repr(ex))
        a=[w for w in wrong[n:]];check(f'{iso} {part.__name__}: the same in both',not a,'');print(f'     {clock_()-t:.1f} s') if clock_()-t>5 else None
    n=len(wrong)
    for ahead,mins in ((0,1085),(0,1330),(1,30),(1,480),(1,1170),(2,600),(9,700)):s.clock(on(ahead),mins)
    check(f'{iso} in the evening, after midnight, and on the days that follow',len(wrong)==n)
    s,day,on=begin(real,stand,iso,360,True);n=len(wrong);s.look(f'{iso} a new life with nothing in it');evening(s,day,on);check(f'{iso} a day with three kites and no more',len(wrong)==n)
def report_():
    """Every kind of difference once, in the order in which they came up."""
    by={}
    for where,what,rows in wrong:
        for at,x,y in rows:k=re.sub(r'\[\d+\]','[]',at);by.setdefault(k,[]).append((where,x,y))
    for k,v in by.items():
        print(f'---- {len(v)} x {k}');shown=set()
        for where,x,y in v:
            key=(ascii(x)[:300],ascii(y)[:300])
            if key in shown or len(shown)>(40 if SHOW else 3):continue
            shown.add(key);print(f'     {ascii(where)[1:-1]}\n        Drift     {key[0]}\n        stand-in  {key[1]}')
if not shutil.which('node'):print('node is not here, so the stand-in cannot be asked');sys.exit(1)
real=Real();film.freeze();stand=Stand();t=clock_()
try:
    for iso in DAYS:live(real,stand,iso)
except BaseException as ex:import traceback;traceback.print_exc();check('it runs to its end',False,repr(ex))
report_()
WRONG=re.compile(r'\b(overdue|missed|failed|failure|well done|great|boat|boats|lake|shore|jetty|stone|stones|lamp|cabin|porch)\b|[\u2013\u2014]',re.I);ill=[a for a in said if WRONG.search(a)];check(f'{len(said)} sentences, and none of them speaks of a lake, blames or has a dash',not ill,ill[:5])
check('nothing went wrong inside Drift',not caught,caught[:3]);print(f"     {count['answers']} answers, {count['topics']} times all topics, {count['fields']} fields, {count['sentences']} sentences for the plus, {count['kites']} times a kite still on the ground, {clock_()-t:.0f} s")
for n,(k,why,at,x,y) in sorted(fine.items()):print(f'     harmless, {k} times: {why}\n        {at}: Drift {ascii(x)[:120]}, stand-in {ascii(y)[:120]}')
print(f'{len(bad)} failed: {bad[:8]}' if bad else 'Drift and its stand-in are the same',flush=True)
try:stand.p.stdin.close();stand.p.wait(5)
except Exception:stand.p.kill()
try:real.f.close()
except Exception:pass
sys.stdout.flush();os._exit(bool(bad))
