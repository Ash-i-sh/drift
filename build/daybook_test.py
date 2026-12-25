"""The log of the days: what is written stays, whatever happens to the computer in between. Needs no window."""
import os,sys,json,time,tempfile,subprocess,datetime;from pathlib import Path
sys.dont_write_bytecode=True;sys.path[:0]=['app','build']
if sys.argv[1:2]==['write']:   # A second process, which is stopped in the middle of its work.
    from daybook import Daybook
    b=Daybook(Path(sys.argv[2]));n=0;print('ready',flush=True)
    while True:n+=1;b.mark(f'{n%400:04x}','x'*180,1.797e9+n,30);b.save()
import daybook,tasks;from daybook import Daybook
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more) if not ok else ''),flush=True);bad.append(text) if not ok else None
room=tempfile.TemporaryDirectory();count=0;D=datetime.datetime;at=lambda *a:int(D(*a).timestamp());empty=dict(done=[],focus=0,water=0,rest=0,line='',track={},page='')
def place(text=None):
    global count;count+=1;to=Path(room.name)/str(count);to.mkdir();file=to/'planner.json'
    if text is not None:file.write_bytes(text if isinstance(text,bytes) else (text if isinstance(text,str) else json.dumps(text)).encode())
    return file
names=lambda file:sorted(a.name for a in file.parent.iterdir());stored=lambda file:json.loads(file.read_bytes());TODAY='2026-12-23';NOON=at(2026,12,23,12)
# A new book.
f=place();b=Daybook(f);check('a new book is empty',b.day(TODAY)==empty and b.look=={} and b.goals==[] and b.ok,b.day(TODAY));check('and writes nothing before there is something',b.save() and names(f)==[],names(f))
b.mark('91ab','Water the garden',at(2026,12,23,7,12),10);b.mark('4f0c2a91be','Send the invoice',NOON,45);want=[['91ab','Water the garden',at(2026,12,23,7,12),10],['4f0c2a91be','Send the invoice',NOON,45]]
check('what is done stands in its day',b.day(TODAY)['done']==want,b.day(TODAY));check('it is saved, and nothing is left beside it',b.save() and names(f)==['planner.json'],names(f));check('and is there after a restart',Daybook(f).day(TODAY)=={**empty,'done':want},Daybook(f).day(TODAY))
b.mark('91ab','Water the big garden',at(2026,12,23,13),20);check('the same task on the same day is there once, in the order of the hour',[a[:2] for a in b.day(TODAY)['done']]==[['4f0c2a91be','Send the invoice'],['91ab','Water the big garden']],b.day(TODAY)['done'])
b.unmark('91ab',TODAY);b.unmark('gone',TODAY);b.unmark('91ab','2026-12-01');check('taken back it is gone, and what is not there does no harm',[a[0] for a in b.day(TODAY)['done']]==['4f0c2a91be'] and b.day('2026-12-01')==empty,b.day(TODAY))
a=b.day(TODAY);a['done'][0][1]='changed';a['done'].clear();a['line']='x';check('nobody can change the book by accident',b.day(TODAY)['done'][0][1]=='Send the invoice' and b.day(TODAY)['line']=='',b.day(TODAY))
b.mark('c1','  Two\n lines\x00 and\ta tab \x9f '+'y'*400,NOON+1,30);t=b.day(TODAY)['done'][-1][1];check('a title is one line of at most 200 characters',t.startswith('Two lines and a tab yyy') and len(t)==200,t);b.unmark('c1',TODAY)
b.mark('c2','Half \ud83d a sign, நன்றி',NOON+2,30);check('any letter can be saved',b.save() and Daybook(f).day(TODAY)['done'][-1][1]=='Half \ud83d a sign, நன்றி',b.ok)
# Tick, untick, tick again, and midnight. This is what Hub.tick has to do: the day of the old tick is read before the tick is taken back.
def tick(b,row,on,now):
    if tasks.ticked(row,now)==on:return
    x=tasks.info(row);before=x['doneAt'];tasks.done(row,now)
    if on:b.mark(tasks.ident(row),row[0],x['doneAt'],tasks.length(row))
    else:b.unmark(tasks.ident(row),D.fromtimestamp(before).date().isoformat())
b=Daybook(place());row=tasks.make(dict(text='Call Sam'),D(2026,12,23,9));late=D(2026,12,23,23,59,50);after=D(2026,12,24,0,0,10);marks=lambda *days:[len(b.day(d)['done']) for d in days]
tick(b,row,True,late);tick(b,row,True,late);check('ticked twice is done once',marks(TODAY,'2026-12-24')==[1,0],marks(TODAY,'2026-12-24'));tick(b,row,False,after);check('taken back after midnight it leaves the day it was in',marks(TODAY,'2026-12-24')==[0,0],marks(TODAY,'2026-12-24'))
tick(b,row,True,after);check('and ticked again it stands in the new day',marks(TODAY,'2026-12-24')==[0,1] and b.day('2026-12-24')['done'][0][2]==int(after.timestamp()),marks(TODAY,'2026-12-24'))
pill=tasks.make(tasks.read('Take medicine daily at 9pm',D(2026,12,23,9)),D(2026,12,23,9));[tick(b,pill,True,D(2026,12,d,21,5)) for d in (23,24,25)];tick(b,pill,False,D(2026,12,25,21,6));check('something for every day stands in every day it was done',marks(TODAY,'2026-12-24','2026-12-25')==[1,2,0],marks(TODAY,'2026-12-24','2026-12-25'))
# Counting.
f=place();log={'2026-12-20':5400.7,TODAY:100,'x':5,'2026-12-19':'often','2026-12-18':float('nan'),'2026-12-17':-4};b=Daybook(f,log);b.count(TODAY,focus=6600.4,water=3,line='A long walk by the lake');check('counting sets the values',b.day(TODAY)=={**empty,'focus':6600,'water':3,'line':'A long walk by the lake'},b.day(TODAY))
b.count(TODAY,water=2);b.count(TODAY);check('and leaves the others alone',(b.day(TODAY)['water'],b.day(TODAY)['focus'],b.day(TODAY)['line'])==(2,6600,'A long walk by the lake'),b.day(TODAY));b.count(TODAY,line='');check('a line can be taken away',b.day(TODAY)['line']=='')
b.rested(TODAY,60);b.rested(TODAY,300.4);b.rested(TODAY,-50);b.rested(TODAY,0);b.rested(TODAY,float('nan'));check('rest adds up',b.day(TODAY)['rest']==360,b.day(TODAY));check('the focus Drift noted before counts too',b.day('2026-12-20')['focus']==5400 and [b.day(f'2026-12-{d}')['focus'] for d in (17,18,19)]==[0,0,0],b.day('2026-12-20'))
log[TODAY]=7000;check('and goes on counting while somebody works',b.day(TODAY)['focus']==7000,b.day(TODAY));check('Drift\'s own list is only read',log['2026-12-20']==5400.7 and len(log)==6)
b.count('2026-12-01',water=0,focus=0);b.save();check('a day with nothing in it is not kept',list(stored(f)['days'])==[TODAY],stored(f)['days']);wrong=0
for iso in ('today','2026-02-30','',None,'../x'):
    try:b.count(iso,water=1)
    except ValueError:wrong+=1
check('a date that is none is refused',wrong==5 and list(b.days)==[TODAY],(wrong,list(b.days)))
b.count(TODAY,water=float('nan'),focus=-5);check('numbers that make no sense become 0',(b.day(TODAY)['water'],b.day(TODAY)['focus'])==(0,7000),b.day(TODAY))
# Only when something changed.
f=place();b=Daybook(f);b.mark('a','A',NOON,30);b.save();was=f.stat().st_mtime_ns;os.utime(f,ns=(was,was-10**9));old=f.stat().st_mtime_ns;b.save();b.mark('a','A',NOON,30);b.count(TODAY,water=0);b.save();check('nothing new, nothing written',f.stat().st_mtime_ns==old)
b.look['level']='mid';b.save();check('settings of the planner count as a change',stored(f)['look']=={'level':'mid'},stored(f));b.goals.append(dict(id='g1',name='Read 200 pages',done=52,target=200,start='2026-01-01',end='2026-12-31',unit='pages'));b.save();c=Daybook(f);check('and so do goals',c.goals==b.goals and c.look==b.look,c.goals)
c.goals[0]['done']=53;c.save();check('also a small change in one',Daybook(f).goals[0]['done']==53)
# The lights of a year.
b=Daybook(place(),{'2026-02-01':3600});check('a year has 365 lights, or 366',[len(b.lights(y)) for y in (2026,2027,2028)]==[365,365,366]);check('a dark day is 0, a day with an hour of focus is lit',[(n,v) for n,v in enumerate(b.lights(2026)) if v]==[(31,b.lights(2026)[31])] and 25<b.lights(2026)[31]<75,b.lights(2026)[31])
b.mark('a','A',NOON,5);b.mark('n','N',at(2026,12,31,23,59),30);b.mark('m','M',at(2027,1,1,0,0),30);v=b.lights(2026);check('days are where they belong, also at the turn of the year',v[356]>0 and v[364]>0 and b.lights(2027)[0]>0 and sum(map(bool,v))==3 and sum(map(bool,b.lights(2027)))==1,[n for n,a in enumerate(v) if a])
check('one small thing can already be seen',v[356]>=10,v[356]);steps=[v[356]]
for n in range(60):[lambda:b.mark(f'k{n}','K',NOON+n,45),lambda:b.count('2026-12-23',focus=n*900),lambda:b.rested('2026-12-23',600)][n%3]();steps.append(b.lights(2026)[356])
log_=b.log;log_['2026-12-24']=60;dim=b.lights(2026)[357];log_['2026-12-24']=6000;check('a light grows with the focus of the day',b.lights(2026)[357]>dim>0,dim);del log_['2026-12-24'];check('more never makes it darker, and 100 is the most',steps==sorted(steps) and steps[-1]==100 and all(type(a) is int and 0<=a<=100 for a in steps),steps);b.count('2026-12-24',water=8,line='Snow');check('water and a line alone light nothing',b.lights(2026)[357]==0,b.lights(2026)[357])
usual=Daybook(place());[usual.mark(f'{n}','A',NOON,30) for n in range(3)];usual.count(TODAY,focus=6600);check('a good day is bright and leaves room above',60<=usual.lights(2026)[356]<=90,usual.lights(2026)[356])
check('the first day with a light is known',(b.first(),usual.first(),Daybook(place()).first())==('2026-02-01',TODAY,''),(b.first(),usual.first()))
# A file that is broken, or partly.
for what,text in (('is not JSON','{"days":{"2026-12-2'),('is empty',''),('is full of zeros',b'\0'*300),('is something else','[1,2]'),('holds no text at all',b'\xff\xfe\x00\xd8')):
    f=place(text);raw=f.read_bytes();b=Daybook(f);aside=[n for n in names(f) if n.startswith('planner.broken-')];check(f'a file that {what} is set aside whole',len(aside)==1 and (f.parent/aside[0]).read_bytes()==raw and aside[0]==f'planner.broken-{datetime.date.today().isoformat()}.json',names(f))
    b.mark('a','A',NOON,30);check('and Drift goes on with a new one',b.save() and len(Daybook(f).day(TODAY)['done'])==1 and len(names(f))==2,names(f))
f=place('broken once');Daybook(f);f.write_text('broken twice');Daybook(f);f.write_text('broken again');Daybook(f);kept=sorted((f.parent/n).read_text() for n in names(f) if 'broken' in n);check('three on one day are three files',kept==['broken again','broken once','broken twice'],(kept,names(f)))
good=[['a','A',NOON,30]];part=dict(v=1,days={TODAY:dict(done=good+[['b'],None,['c','C','soon',30],['d',5,NOON,30]],focus='much',water=3,rest=None,line=7),'2026-13-01':{},'2026-12-22':[],'2026-12-21':dict(done=[],focus=600,water=0,rest=0,line='')},goals=[dict(id='g',name='G'),5],look=[])
f=place(part);raw=f.read_bytes();b=Daybook(f);check('what can be read in a damaged file stays',b.day(TODAY)=={**empty,'done':good,'water':3} and b.day('2026-12-21')['focus']==600 and b.goals==[dict(id='g',name='G')] and b.look=={},(b.day(TODAY),b.goals));aside=[n for n in names(f) if 'broken' in n];check('and the whole of it is kept beside',len(aside)==1 and (f.parent/aside[0]).read_bytes()==raw,names(f));Daybook(f);check('once',len(names(f))==2,names(f))
later=dict(v=2,days={TODAY:dict(done=[['a','A',NOON,30,'more']],focus=0,water=0,rest=0,line='',mood=3)},goals=[],look={},week={'x':1});f=place(later);b=Daybook(f);b.count(TODAY,water=1);b.save();s=stored(f);check('what a later version wrote is not lost',s['week']=={'x':1} and s['days'][TODAY]['mood']==3 and s['days'][TODAY]['done'][0][4]=='more' and s['v']==2 and names(f)==['planner.json'],(s,names(f)))
thin=place({'days':{TODAY:{'done':good}}});check('missing parts are no damage',Daybook(thin).day(TODAY)=={**empty,'done':good} and names(thin)==['planner.json'],names(thin))
# The disk is full, or somebody holds the file.
f=place();b=Daybook(f);b.mark('a','A',NOON,30);b.save();raw=f.read_bytes();b.mark('b','B',NOON+60,30);write=open
def full(*a):raise OSError(28,'No space left on device')
class Full:
    """A file on a disk that has room for a few letters."""
    def __init__(self,*a,**k):self.f=write(*a,**k)
    def __enter__(self):return self
    def __exit__(self,*a):self.f.close()
    def write(self,text):self.f.write(text[:40]);self.f.flush();full()
daybook.open=Full;check('a full disk is said',b.save() is False and b.ok is False);check('and harms nothing that was there',f.read_bytes()==raw and names(f)==['planner.json'],names(f));check('it is said until it works again',b.save() is False and not b.ok);del daybook.open;check('then everything is written',b.save() and b.ok and len(Daybook(f).day(TODAY)['done'])==2)
swap=os.replace;tries=[]
def held(*a):
    tries.append(1)
    if len(tries)<3:raise PermissionError(13,'in use')
    swap(*a)
b.mark('c','C',NOON+120,30);os.replace=held;check('a virus scanner that looks at the file for a moment does not matter',b.save() and len(tries)==3 and len(Daybook(f).day(TODAY)['done'])==3,tries);os.replace=swap
read=Path.read_bytes;raw=f.read_bytes()
def shut(p):raise PermissionError(13,'in use')
Path.read_bytes=shut;b=Daybook(f,{});b.mark('z','Z',NOON+300,30);b.mark('a','A again',NOON+400,30);b.rested(TODAY,60);check('a file that cannot be opened is not written over',b.save() is False and not b.ok and len(b.day(TODAY)['done'])==2);Path.read_bytes=read;check('nor set aside',f.read_bytes()==raw and names(f)==['planner.json'],names(f))
check('and when it opens again both are one',b.save() and b.ok and [a[:2] for a in Daybook(f).day(TODAY)['done']]==[['b','B'],['c','C'],['z','Z'],['a','A again']] and Daybook(f).day(TODAY)['rest']==60,b.day(TODAY))
f=place('broken');daybook.open=lambda *a,**k:full();b=Daybook(f);b.mark('a','A',NOON,30);check('a broken file that cannot be set aside stays where it is',b.save() is False and f.read_text()=='broken' and names(f)==['planner.json'],names(f));del daybook.open;check('until there is room',b.save() and sorted(names(f))[0].startswith('planner.broken-') and len(Daybook(f).day(TODAY)['done'])==1,names(f))
# Home, money and books.
f=place();b=Daybook(f);b.mark('a','A',NOON,30);b.save();check('what is empty is not in the file',not {'home','money','books'}&set(stored(f)) and not {'spent','meal'}&set(stored(f)['days'][TODAY]),stored(f))
b.home=dict(items=[dict(id='h1',name='Monty')],lists=[],seen={'h1':TODAY});b.money=dict(on=True,budgets={'2026-12':30000},jars=[dict(id='j1',name='Bike')]);b.books=dict(list=[dict(id='b1',title='The Lantern Keeper')],goal=12);b.put(TODAY,spent=[['x1',240,'food','Lunch']],meal='Pasta');n=b.sums;b.write(TODAY,'money',240);check('what was counted or spent has another number',b.sums==n+1);b.put(TODAY,meal='Dal');check('a dinner has not',b.sums==n+1)
check('saved',b.save());c=Daybook(f);check('and there after a restart',(c.home,c.money,c.books,c.days[TODAY]['spent'],c.days[TODAY]['meal'],c.value(TODAY,'money'))==(b.home,b.money,b.books,[['x1',240,'food','Lunch']],'Dal',240),(c.home,c.money,c.books,c.days[TODAY]))
raw=stored(f);raw['home']['later']=dict(a=1);raw['home']['items']+=[5,None,dict(id=[1],name='odd')];raw['money']['jars']='x';raw['money']['budgets']=[];raw['books']=7;raw['days'][TODAY]['spent']+=[['x2','much','food',''],'x',['x3',5]];raw['days'][TODAY]['meal']=5;raw['goals']=[dict(id={},name='odd')];raw['trackers']=[dict(id=[],name='odd')];f.write_text(json.dumps(raw),'utf8');c=Daybook(f)
check('what makes no sense goes, what a later version wrote stays, and the file is kept',c.home['later']==dict(a=1) and [a['id'] for a in c.home['items']]==['h1',[1]] and c.money['jars']==[] and 'budgets' not in c.money and c.books=={} and c.days[TODAY]['spent']==[['x1',240,'food','Lunch']] and 'meal' not in c.days[TODAY] and any('broken' in n for n in names(f)),(c.home,c.money,c.books,c.days[TODAY],names(f)))
# Written by a thread of its own.
f=place();b=Daybook(f);b.mark('a','A',NOON,30);check('it says yes at once',b.save(False) is True);b.mark('c','C',NOON+9,30);b.save(False);check('and at the end everything is on the disk',b.save() and [a[0] for a in stored(f)['days'][TODAY]['done']]==['a','c'] and names(f)==['planner.json'],names(f))
# Stopped in the middle of a write.
f=place();(f.parent/'planner.tmp').write_text('{"days":{"2026-12-2');b=Daybook(f);b.mark('a','A',NOON,30);check('half a file from last time is no problem',b.save() and names(f)==['planner.json'] and len(Daybook(f).day(TODAY)['done'])==1,names(f));lost=[];most=between=0
for n in range(8):
    p=subprocess.Popen([sys.executable,'-B',__file__,'write',str(f)],stdout=subprocess.PIPE);p.stdout.readline();time.sleep(.09+.037*n);p.kill();p.wait();p.stdout.close()
    try:s=stored(f);most=max(most,sum(len(d['done']) for d in s['days'].values()))
    except ValueError as ex:lost.append((n,str(ex)))
    if len(Daybook(f).day(TODAY)['done'])!=1:lost.append((n,'the old day is gone'))
    if not (f.parent/'planner.tmp').exists():between+=1
check('stopped eight times while writing, the file is always whole',not lost and most>2 and not any('broken' in n for n in names(f)),(lost,most,names(f)));print(f'     {8-between} of 8 stops fell into the writing itself, {most} entries')
# Ten years.
b=Daybook(place());day=datetime.date(2026,1,1)
for n in range(3650):
    d=day+datetime.timedelta(n);t=int(D.combine(d,datetime.time(12)).timestamp());b.news.add(d.isoformat());b.days[d.isoformat()]=dict(done=[[f'{n:05x}{j:05x}','Send the invoice to the garden shop',t+j,30] for j in range(8)],focus=6600,water=6,rest=300,line='')
b.save();n=0
def best(do,times=9):
    out=[]
    for _ in range(times):t=time.perf_counter();do();out.append(time.perf_counter()-t)
    return min(out)
def one():
    global n;n+=1;b.mark(f'x{n}','Tick',NOON+n,30);b.save()
one,two,three,four=best(one),best(lambda:Daybook(b.path)),best(lambda:b.lights(2030)),best(b.save,50)
print(f'     ten full years, {b.path.stat().st_size/1e6:.1f} MB: a tick and its save {one*1000:.1f} ms, start {two*1000:.0f} ms, the lights {three*1000:.2f} ms, a save without news {four*1e6:.0f} us');check('ten years are no burden',one<.1 and two<.5 and three<.004 and four<.0005,(one,two,three,four))
print(f'{len(bad)} failed' if bad else 'The log of the days works',flush=True);sys.exit(bool(bad))
