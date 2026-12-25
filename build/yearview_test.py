"""The drawing of the year tab: every thing whole and on its place, letters big enough, words that stand out from what lies behind them in every theme, and how long a picture takes. What the pages do is in yearpages_test.py.

    toolchain/py/python.exe build/yearview_test.py"""
import os,sys,re,math,random;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ.setdefault('QT_QPA_FONTDIR','C:/Windows/Fonts') if sys.platform=='win32' else None;sys.path[:0]=['app','build']
from film import Film,Clock,finish,app,real
from drift import *
import art,tasks,report,trackers,home as house
import yearview as Y,yearpages as P
from PySide6.QtCore import QPointF
from PySide6.QtGui import QImage,QPainter,QColor
bad=[];caught=[];took=real[1]()
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more)[:900] if not ok else ''),flush=True);bad.append(text) if not ok else None
report.caught=lambda ex,where='',*a:caught.append((where,repr(ex)))
if sys.platform=='win32':   # Counts the work of this thread alone, so a busy computer does not spoil the numbers.
    import ctypes as C
    k_=C.windll.kernel32;k_.GetCurrentThread.restype=C.c_void_p;k_.QueryThreadCycleTime.argtypes=[C.c_void_p,C.POINTER(C.c_uint64)];me=k_.GetCurrentThread();v_=C.c_uint64()
    def ticks():k_.QueryThreadCycleTime(me,C.byref(v_));return v_.value
    def rate():
        best=0
        for _ in range(30):
            a,t=ticks(),real[1]()
            while real[1]()-t<.002:pass
            best=max(best,(ticks()-a)/(real[1]()-t)/1000)
        return best
    MS=rate()
else:ticks=real[1];MS=.001
# The things.
def px(pm):im=pm.toImage().convertToFormat(QImage.Format_ARGB32);return im,bytes(im.constBits())
def edge(im,raw):
    """How much ink lies on the outermost row of pixels."""
    w,h_,L=im.width(),im.height(),im.bytesPerLine();a=lambda x,y:raw[y*L+4*x+3];return max([a(x,y) for x in range(w) for y in (0,h_-1)]+[a(x,y) for y in range(h_) for x in (0,w-1)])
ways=dict(clock=((0,),(615,)),hourglass=((1.,),(.4,True),(0.,)),cloud=(('rain',),('snow',)),balloon=[(n,3-n%4,float(n%2),n%2) for n in range(11)],dandelion=((.75,0),(.75,1)),bottle=((0,),(1,),(2,)),candle=((0.,),(1.,)),jar=((0.,),(.4,1),(1.,2)),postcard=((0,),(1,),(2,)),memo=((0,),(1,),(2,)),plant=[(d,k,Y.LIKES[k][j%3]) for k in Y.KINDS for j,d in enumerate((0.,.5,1.))],marble=((0,),(1,),(2,)),feeling=[(j,) for j in range(5)])
cutoff=[];blank=[]
for n in Y.THINGS:
    for a in ways.get(n,((),)):
        im,raw=px(Y.thing(n,96,2.,*a)[0]);e=edge(im,raw);ink=sum(v>40 for v in raw[3::4])/(im.width()*im.height());e>10 and cutoff.append((n,a,e));ink<.06 and blank.append((n,a,round(ink,3)))
check('every thing is whole, nothing of it is cut off',len(Y.THINGS)>24 and not cutoff,cutoff);check('and there is something to see of each',not blank,blank)
kites=[px(Y.kite(n,60,2.))[1] for n in range(8)];check('eight kites, no two alike',len(set(kites))==8)
one=lambda z:Y.thing('gift',60,z)[0];check('a picture is made once and kept',one(2.) is one(2.) and one(1.) is not one(2.));check('at every scale it is as sharp as the screen',[abs(one(z).width()-one(1.).width()*z)<=2 for z in (1.25,1.5,2.)]==[True]*3)
check('three sizes of letters, none too small',Y.BIG>Y.TEXT>Y.SMALL>=12.5)
source=Path('app/yearview.py').read_text('utf8')+Path('app/yearpages.py').read_text('utf8');low=[a for a in re.findall(r'\b(?:lake|shore|jetty|boat|webp|tab\.json)\w*',source)];check('nothing is left of the lake',not low,low)
# The tab.
f=Film(size=(500,284),zoom=1,music=False,season='Off',character='None',clock24=True,start=8,end=22,tabs=['Year','Home','Tasks','Timer']);h,i=f.h,f.i;h.job=lambda *a:None;o=h.o;b=h.daybook;h.next.clear();h.opens=True;h.openday=lambda *a,**k:None;now=lambda:dt.datetime.now();iso=lambda n=0:(now().date()+dt.timedelta(n)).isoformat()
def at(*a):Clock.base=dt.datetime(*a).timestamp()-Clock.at
def new(text,**more):r=tasks.make(dict(text=text,**{k:v for k,v in more.items() if k!='mins'}),now());r[3]['mins']=more.get('mins',30);return r
HABITS='Read 20 minutes','Morning walk','Water the plants','Stretch before bed','Practise the guitar','Call mum','Swim','Tidy the desk','Write a postcard','Feed the birds'
def much(habits=8,goals=3):
    [a.clear() for a in (b.days,b.log,b.goals,b.trackers,b.look,b.home,b.money,b.books,b.sight)];r=random.Random(4);today=now().date();rows=[new(a,repeat='daily',at=1260,mins=20) for a in HABITS[:habits]];tasks.mark_ids(rows)
    for n in range(330,0,-1):
        d=today-dt.timedelta(n);noon=dt.datetime.combine(d,dt.time(12)).timestamp();b.days[d.isoformat()]=dict(done=[[tasks.ident(a),a[0],int(noon+60*j),20] for j,a in enumerate(rows) if r.random()<(.3+.55*abs(math.sin(n/19))) or n<9 and not j],focus=1500*(n%3),water=5,rest=60*(n%4),line='',track=dict(sleep=[-40+(n*37)%90,400+(n*23)%70],mood=1+(n*7+n//5)%5,energy=1+n%4))
    b.turn+=1;day=lambda n,h_,m=0:dict(date=iso(n),at=60*h_+m);rows+=[new('Send the draft to Priya',mins=45,**day(0,16)),new('Buy bread',mins=15,**day(0,18,30)),new('Pay the rent',mins=10,**day(1,12)),new('Long walk by the river',mins=90,**day(2,10,30)),new('Sort the photos')];o['tasks'][:]=rows;tasks.mark_ids(o['tasks'])
    trackers.change(h,'medicine',on=True,parts=['Morning','Noon','Evening']);trackers.change(h,'reading',on=True);trackers.change(h,'movement',on=True);trackers.put(h,'sleep',iso(),[-30,410]);trackers.put(h,'mood',iso(),4);o['water']=3;b.count(iso(),focus=3000,rest=240)
    for name,n,done in (('Fix the balcony',5,1),('Learn to swim',6,4),('Read twelve books',12,9))[:goals]:
        id=trackers.set_goal(h,dict(name=name,date='2027-01-30',steps=[dict(text=f'Step {j+1}') for j in range(n)]))
        for s in trackers.steps(trackers.goal(h,id))[:done]:trackers.step(h,id,s['id'],True)
    t=lambda n,h_,m=0:dt.datetime.combine(today+dt.timedelta(n),dt.time(h_,m)).timestamp();h.handy.meet.rows=[dict(start=t(0,14),end=t(0,15),title='Weekly planning',room='',link='https://x.test/1'),dict(start=t(4,11),end=t(4,11,45),title='Dentist',room='',link='')]
    w=house.Work(h);ev=lambda n:dict(type='every',n=n,unit='days')
    for k,name,how in (('plant','Fern by the window',ev(4)),('chore','Change the bed linen',ev(14)),('bill','Electricity',dict(type='month',day=27)),('person','Grandmother',ev(14)),('trip','Goa',dict(type='once',date=iso(16))),('own','Boiler check',dict(type='year',month=2,day=2))):house.act(w,'home.new',dict(kind=k,name=name,rhythm=how,**(dict(amount=1240) if k=='bill' else {})))
    house.act(w,'money.set',dict(on=True,budget=24000));house.act(w,'spend.add',dict(amount=180,text='lunch',date=iso()));house.act(w,'jar.put',dict(id=house.act(w,'jar.new',dict(name='A new bicycle',goal=20000))['id'],amount=9000));[h.tick(tasks.ident(a),True) for a in rows[:3]];h.refresh()
def run(seconds):
    for _ in range(max(1,round(seconds*60))):i.leaveAt=0;f.step();f.shot('#808080')
def go(name,wait=.05,**m):P.go(i,name,**m);run(wait);return P.book(i).leaves.get(name)
# How well it reads: the ink of every word against every point behind it, with the letters themselves left away.
lin=[(v/255/12.92 if v<=10 else ((v/255+.055)/1.055)**2.4) for v in range(256)];shine=lambda c:.2126*lin[int(c[0])]+.7152*lin[int(c[1])]+.0722*lin[int(c[2])]
def reads(tag):
    f.shot('#808080');i.still=True
    try:Y.heard=[];f.shot('#808080');words=Y.heard;Y.heard=None;Y.mute=True;im=f.shot('#808080').convertToFormat(QImage.Format_RGB32)
    finally:Y.heard=None;Y.mute=False;i.still=False
    raw=bytes(im.constBits());L=im.bytesPerLine();z=f.zoom;out=[]
    for text,r,c in words:
        if not text.strip():continue
        a=c.alphaF();ink=c.red(),c.green(),c.blue();seen={raw[o_:o_+3] for y in range(max(0,int((r.top()+2)*z)),min(im.height(),int((r.bottom()-2)*z)),2) for x in range(max(0,int(r.left()*z)),min(im.width(),int(r.right()*z)),2) for o_ in (y*L+4*x,)}
        for q in seen:back=q[2],q[1],q[0];lo,hi=sorted((shine(back),shine([u*a+v*(1-a) for u,v in zip(ink,back)])));out.append(((hi+.05)/(lo+.05),text,tag))
    return min(out)
at(2026,12,24,10,12);much();o['motion']=False;i.showpanel('Year');i.leaveAt=0;run(.5);worst=[];o['tasks'][4][3].update(repeat='weekly',days=[0]);o['tasks'][4][1]=int((now()+dt.timedelta(3)).timestamp());themes=list(art.themes);main_='Dark','Light','Midnight','Ocean','Sakura','Forest','Neon','Cat'
for th in themes:
    o['theme']=th;h.refresh();run(.1)
    for n in P.PAGES if th in main_ else ('now','year'):go(n);worst.append(reads((th,n)))
    if th not in main_:continue   # The cards are the same in all of them, only the names at the top have other colours.
    l=go('health');i.activate('set:leaf');run(.05);worst.append(reads((th,'health, the others')));l.turn(-1)
    for id in ('sleep','mood'):l.open(id);run(.05);worst.append(reads((th,id)));l.shut()
    h.focus();go('now');worst.append(reads((th,'focus')));h.timer.stop();go('year');j=200;P.tip(i,*(lambda a:(a[0],a[1]-9))(l_.line(j)) if (l_:=P.book(i).leaves['year']) else (0,0));run(.02);worst.append(reads((th,'a day of the year')));P.book(i).leaves['year'].day=None
check(f'every word stands out 4.5 to 1 from what lies behind it, on every page in the {len(main_)} themes of Drift, and at the top in all {len(themes)}',set(main_)<=set(themes) and min(worst)[0]>=4.5,[(round(a,2),*b_) for a,*b_ in sorted(worst)[:8]]);a=sorted(worst)[0];print(f'     the weakest: {a[0]:.1f}',ascii(a[1:]))
o['theme']='Dark';o['motion']=True;h.refresh();check('nothing went wrong up to here',not caught,caught)
# How long a picture takes, at rest and while things move.
much();inner=P.Book.paint;spent=[]
def timed(s,*a):t=ticks();inner(s,*a);spent.append((ticks()-t)/MS)
middle=lambda a:sorted(a)[len(a)//2]
def moves(n,j):
    """What somebody does on a page."""
    l=P.book(i).leaves[n]
    if n=='year':P.tip(i,40+j*6%430,190)
    elif n=='week':P.tip(i,40+j*6%430,110)
    elif n=='habits' and j%10==0:i.activate('habit:'+l.rows[j//10%8]['id'])
    elif n in ('now','health') and j==0:i.activate('thing:water')
    elif n=='home' and j==0:l.rows and i.activate('home:'+l.rows[0]['id'])
    elif n=='goals' and j==0:i.activate(next((k for _,k in i.items if k[:5]=='step:'),None) or next(k for _,k in i.items if k[:5]=='goal:'))
    elif n=='money' and j==0:i.activate(next(k for _,k in i.items if k[:6]=='spend:'))
for z in (1,1.5,2):
    f.zoom=z;Y.store.clear();calm={};wild={};turn=[]
    for n in P.PAGES:go(n,.35)
    P.Book.paint=timed
    for again in range(3):   # A busy computer only ever adds to a time, so the calmest of three rounds counts.
        if calm and max(*calm.values(),*wild.values())<=6:break
        for n in P.PAGES:
            spent.clear();P.go(i,n);run(.3);turn.append(middle(spent));run(.8);spent.clear();run(.2);calm[n]=min(calm.get(n,99),middle(spent));spent.clear()
            for j in range(24):moves(n,j);run(1/60)
            wild[n]=min(wild.get(n,99),middle(spent))
    P.Book.paint=inner;print(f'     {z:.0%}:',', '.join(f'{n} {calm[n]:.1f}/{wild[n]:.1f}' for n in P.PAGES),f'ms at rest/in motion, turning {middle(turn):.1f}')
    check(f'at {z:.0%} a picture takes at most 6 ms, also while things move',max(*calm.values(),*wild.values(),middle(turn))<=6,(calm,wild,turn))
f.zoom=1;run(.1)
# Without its pages it still says something.
keep=Y.yearpages;Y.yearpages=None;Y.heard=[];f.shot('#808080');w=[t for t,_,_ in Y.heard];Y.heard=None;check('without its pages the tab says how much of the year is left',w==['7 days left'] and Y.press(i,'open') is False and Y.tip(i,100,100)=='' and Y.says(i,'open')=='' and not Y.lively(i) and Y.turn(i,1) is False,w);Y.yearpages=keep
check('nothing went wrong while drawing',not caught,caught);print(f'     {real[1]()-took:.0f} seconds');print(f'{len(bad)} failed' if bad else 'The year tab is drawn well',flush=True);finish(bool(bad))
