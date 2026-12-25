"""What a household keeps in mind: plants, bills, people, chores, trips and their lists, what was spent and what is saved for, the books, the dinners, and the plus that understands plain words. One set of rules and sentences for the notch and the planner. No windows here.

All of it lies in the daybook. What was spent on a day is the tracker "money" and the pages of a day are the tracker "reading": there is no second number. Birthdays stay where Drift has always had them, in the tasks of every year and in the calendars.
A row that changes is a new one and so is its list, so whoever kept the old one can see that. h is the Hub, of which only o, daybook, handy, save and refresh are used. T is today. A command goes through act() with a Work, which knows the way back; whoever called it saves. What the notch calls (near, touch, left, jars, pay, reading, turn) saves by itself."""
from core import *
from year import number,span
from trackers import clean,even,low,money as cash,whole
from functools import lru_cache
import calendar,hashlib,math,re,secrets,daybook,tasks,trackers,year
MOST,LISTS,THINGS,JARS,BOOKS=200,24,200,24,1000   # Things at home, lists, things on one of them, jars and books.
KINDS='bill','plant','person','chore','own','birthday','trip'
SPENDS=dict(food='Food',home='Home',travel='Travel',fun='Fun',health='Health',shopping='Shopping',bills='Bills',other='Other')
SOON=dict(bill=5,birthday=14,trip=14);DID=dict(plant='watered',person='called',bill='paid',chore='done',own='done')
GONE='That one is no longer there.';OFF='Money is switched off.';ELSEWHERE='That birthday is kept in your calendar or your tasks. Change it there.';HOW='How often, or on which day?';BY='That day has gone by.'
class No(ValueError):
    """It was not done, and why. say is for people and may be empty."""
    def __init__(self,code='bad',say=''):super().__init__(say or code);self.code,self.say=code,say
def bad(say=''):raise No('bad',say)
def gone():raise No('gone',GONE)
# Days and rhythms
day=dt.date.fromisoformat
sure=lru_cache(4096)(lambda v:len(v)==10 and '2000'<=v<'2200' and tasks.isdate(v))   # The same few days come again and again.
isday=lambda v:isinstance(v,str) and sure(v)
ONE=dt.timedelta(1)
def on(y,m,d):"""A day of a month, or its last one when it has not so many. The month may lie outside of the year.""";y+=(m-1)//12;m=(m-1)%12+1;return dt.date(y,m,d if d<29 else min(d,calendar.monthrange(y,m)[1]))
@lru_cache(4096)
def add(d,n,unit='days'):return on(d.year,d.month+n,d.day) if unit=='months' else d+dt.timedelta(n*(7 if unit=='weeks' else 1))
def comes(r,d):
    """The first day from this one on that something of every month or every year falls on."""
    if r['type']=='year':a=on(d.year,r['month'],r['day']);return a if a>=d else on(d.year+1,r['month'],r['day'])
    a=on(d.year,d.month,r['day']);return a if a>=d else on(d.year,d.month+1,r['day'])
def went(r,d):
    """The last one up to this day."""
    if r['type']=='year':a=on(d.year,r['month'],r['day']);return a if a<=d else on(d.year-1,r['month'],r['day'])
    a=on(d.year,d.month,r['day']);return a if a<=d else on(d.year,d.month-1,r['day'])
def rhythm(r):
    """A rhythm as it is kept, or None."""
    if not isinstance(r,dict):return None
    t=r.get('type')
    if t=='every' and whole(r.get('n'),1,366) and r.get('unit') in ('days','weeks','months'):return dict(type=t,n=r['n'],unit=r['unit'])
    if t=='month' and whole(r.get('day'),1,31):return dict(type=t,day=r['day'])
    if t=='year' and whole(r.get('month'),1,12) and whole(r.get('day'),1,calendar.monthrange(2028,r['month'])[1]):return dict(type=t,month=r['month'],day=r['day'])
    if t=='once' and isday(r.get('date')):return dict(type=t,date=r['date'])
@lru_cache(8)
def soon(T):return (T+dt.timedelta(2)).isoformat()
def due(a,T):
    """When it comes next, None when it is over. What nobody did does not pile up: of the days that have gone by, the latest counts."""
    r=a['rhythm']
    t,upto,last,made=r['type'],a['upto'],a['last'],a['made']
    if t=='once':d=day(r['date']);return None if upto or a['kind']=='trip' and d<T else d
    late=soon(T);wild=a['wrote']>late or last>late or made>late   # The clock was far ahead when this was written.
    if t=='every':since=max(last or made,upto);return T if wild or not since else add(day(since),r['n'],r['unit'])
    d=comes(r,T if wild or not (upto or made) else day(upto)+ONE if upto else day(made));return went(r,T) if d<=T else d
# Words
soft=lambda s:s if re.match('.[A-Z0-9]',s) else low(s)            # ISP stays ISP.
the=lambda s:low(s) if re.match(r'(?:the|my|our|an?)\s',s,re.I) else s
of=lambda s:s+("'" if s[-1:] in 'sS' else "'s")
cap=lambda s:s[:1].upper()+s[1:]
COMMON=re.compile(r'(?:rent|electricity|water|gas|cooking gas|internet|broadband|phone|insurance|maintenance|milk|newspaper|school fees|tuition)\b',re.I)
@lru_cache(4096)
def dated(d,T):return f'{d.day} {tasks.months[d.month-1]}'+f' {d.year}'*(abs((d-T).days)>300)
@lru_cache(4096)
def when(d,T,word='on '):n=(d-T).days;return {0:'today',1:'tomorrow',-1:'yesterday'}.get(n) or word+(tasks.days[d.weekday()] if abs(n)<7 else dated(d,T))
often_=lru_cache(2048)(lambda n,unit:f'every {n} {unit}' if n>1 else f'every {unit[:-1]}')
def every(r):
    if r['type']=='every':return often_(r['n'],r['unit'])
    t=r['type'];return '' if t=='once' else f"on the {tasks.nth(r['day'])} of every month" if t=='month' else f"every year on {r['day']} {tasks.months[r['month']-1]}"
def todo(a):
    """What there is to do, in the middle of a sentence."""
    k,n=a['kind'],a['name'];return f'water {the(n)}' if k=='plant' else f'call {the(n)}' if k=='person' else f'pay {low(n) if COMMON.match(n) else the(n)}' if k=='bill' else f'{of(n)} birthday' if k=='birthday' else f'leave for {the(n)}' if k=='trip' else soft(n)
# The rows of the file. One that makes no sense stays there, out of sight, so nothing in it can stop Drift.
flag=lambda v:v is True
amount=lambda v:even(v) if type(v) in (int,float) and 0<=v<=1e9 else 0
aday=lambda v:v if v and isinstance(v,str) and sure(v) else ''
names=lambda v:[*dict.fromkeys(b for b in (clean(a,24) for a in v if isinstance(a,str)) if b)][:8] if isinstance(v,list) else []
def item(r):
    """A thing at home as the rules need it, or None."""
    k,n,x=r.get('kind'),clean(r.get('name'),60),rhythm(r.get('rhythm'));was=r.get('was')
    if k not in KINDS or k=='birthday' or not n or not x or k=='trip' and x['type']!='once':return None
    get=r.get;who=get('who');who=names(who) if who else [];turn=get('turn');sum_=get('amount');at=get('at')
    return {**r,'name':n,'rhythm':x,'note':clean(get('note')),'amount':sum_ and amount(sum_) or 0,'who':who,'turn':(turn if turn in who else who[0]) if who else '','remind':get('remind') is True,'at':at if whole(at,0,1439) else None,'made':aday(get('made')),'last':aday(get('last')),'upto':aday(get('upto')),'wrote':aday(get('wrote')),'was':was if isinstance(was,dict) and isday(was.get('on')) else None}
def alist(r):
    n=clean(r.get('name'),60);have=set();out=[]
    for a in r['items'] if isinstance(r.get('items'),list) else ():
        if isinstance(a,dict) and daybook.ident(a.get('id')) and a['id'] not in have and (t:=clean(a.get('text'),120)):have.add(a['id']);out.append({**a,'text':t,'done':flag(a.get('done'))})
    return {**r,'name':n,'items':out} if n else None
def ajar(r):n=clean(r.get('name'),40);goal=amount(r.get('goal'));return {**r,'name':n,'goal':goal,'have':amount(r.get('have')),'by':aday(r.get('by'))} if n and goal else None
def abook(r):
    n=clean(r.get('title'),120);p,at=(r.get(k) if whole(r.get(k),0,20000) else 0 for k in ('pages','at'))
    return {**r,'title':n,'by':clean(r.get('by'),80),'pages':p,'at':min(at,p or at),'state':r['state'] if r.get('state') in ('now','next','done') else 'next','began':aday(r.get('began')),'ended':aday(r.get('ended'))} if n else None
WHERE=dict(item=('home','items',item),list=('home','lists',alist),jar=('money','jars',ajar),book=('books','list',abook))
def view(h,k):
    """The rows of one list by their id, in order. Only what changed is looked over again. To be read, not changed."""
    b=h.daybook;part,name,fix=WHERE[k];rows=getattr(b,part).get(name);was=b.sight.get(k)
    if was and was[0] is rows:return was[1]
    old=was[2] if was else {};seen={};out={};open_=False
    for r in rows if isinstance(rows,list) else ():
        if not isinstance(r,dict) or not daybook.ident(r.get('id')):continue
        a=old.get(id(r));a=a if a and a[0] is r else (r,fix(r));seen[id(r)]=a;a=a[1]
        if not a or a['id'] in out:continue
        if k=='book' and a['state']=='now':a,open_={**a,'state':'next'} if open_ else a,True   # One is open at a time.
        out[a['id']]=a
    b.sight[k]=rows,out,seen;return out
class Work:
    """What one command writes. It knows what stood there before, so all of it can be taken back: now() is what stands there at this moment, and as long as that is as it was left, back() is right."""
    def __init__(s,h):s.h,s.b,s.steps=h,h.daybook,[]
    def now(s):return [look() for look,_ in s.steps if look]
    def back(s):
        for _,back in reversed(s.steps):back()
    def did(s,look,back):s.steps.append((look,back))
    def part(s,k,**new):setattr(s.b,k,{**getattr(s.b,k),**new});s.b.turn+=1
    def rows(s,k):v=getattr(s.b,WHERE[k][0]).get(WHERE[k][1]);return v if isinstance(v,list) else []
    def set(s,k,rows):s.part(WHERE[k][0],**{WHERE[k][1]:rows})
    def at(s,k,key):view(s.h,k);seen=s.b.sight[k][2];return next((j for j,r in enumerate(s.rows(k)) if isinstance(r,dict) and r.get('id')==key and seen.get(id(r),(0,0))[1]),-1)
    def there(s,k,key):j=s.at(k,key);return s.rows(k)[j] if j>=0 else None
    def place(s,k,key,new,at=None):
        rows=[*s.rows(k)];j=s.at(k,key)
        if j>=0:rows[j:j+1]=[new]*bool(new)
        elif new:rows.insert(len(rows) if at is None else min(at,len(rows)),new)
        s.set(k,rows)
    def row(s,k,key,new):
        """One row is another one from now on, or comes, or goes with None."""
        j=s.at(k,key);old=s.rows(k)[j] if j>=0 else None;s.place(k,key,new);s.did(lambda:s.there(k,key),lambda:s.place(k,key,old,max(0,j)))
    def order(s,k,rows):
        """Another order. What came or went since then stays where it is."""
        old={a['id']:j for j,a in enumerate(s.rows(k)) if isinstance(a,dict) and isinstance(a.get('id'),str)};s.set(k,rows)
        def back():
            l=[*s.rows(k)];here=[j for j,a in enumerate(l) if isinstance(a,dict) and isinstance(a.get('id'),str) and a['id'] in old]
            for j,a in zip(here,sorted((l[j] for j in here),key=lambda a:old[a['id']])):l[j]=a
            s.set(k,l)
        s.did(None,back)
    def entry(s,key,item,new):
        """One thing on a list."""
        def get():return next((a for a in (view(s.h,'list').get(key) or {}).get('items',()) if a['id']==item),None)
        def put(v,at=None):
            l=view(s.h,'list').get(key)
            if not l:return
            a=[*l['items']];j=next((j for j,b in enumerate(a) if b['id']==item),-1)
            if j>=0:a[j:j+1]=[v]*bool(v)
            elif v:a.insert(len(a) if at is None else min(at,len(a)),v)
            s.place('list',key,{**l,'items':a})
        old=get();l=view(s.h,'list').get(key);j=l['items'].index(old) if old else None;put(new);s.did(get,lambda:put(old,j))
    def value(s,k,**new):
        """A setting of home, money or books."""
        old={a:getattr(s.b,k).get(a) for a in new};s.part(k,**new)
        def back():s.part(k,**old);setattr(s.b,k,{a:v for a,v in getattr(s.b,k).items() if a not in old or v is not None})
        s.did(lambda:[getattr(s.b,k).get(a) for a in new],back)
    def field(s,iso,k,new):
        """A field of a day."""
        get=lambda:(s.b.days.get(iso) or {}).get(k);old=get();s.b.put(iso,**{k:new});s.did(get,lambda:s.b.put(iso,**{k:type(new)() if old is None else old}))
    def spent(s,iso,key,new):
        """One line of what was spent on a day."""
        rows=lambda:(s.b.days.get(iso) or {}).get('spent') or [];get=lambda:next((a for a in rows() if a[0]==key),None)
        def put(v,at=None):
            a=[*rows()];j=next((j for j,b in enumerate(a) if b[0]==key),-1)
            if j>=0:a[j:j+1]=[v]*bool(v)
            elif v:a.insert(len(a) if at is None else min(at,len(a)),v)
            s.b.put(iso,spent=a)
        old=get();j=rows().index(old) if old else None;put(new);s.did(get,lambda:put(old,j))
    def move(s,id,iso,by):
        """The number of a tracker, so much more or less. Never below nothing. Gives how much it really was."""
        old=trackers.value(s.h,id,iso) or 0;new=even(old+by);new=min(new,1e9 if id=='money' else 100000) if new>0 else 0;s.b.write(iso,id,new or None);return even(new-old)
    def shift(s,id,iso,by):
        if by:n=s.move(id,iso,by);s.did(None,lambda:s.move(id,iso,-n))
    def track(s,fn,id,iso,v):
        """What trackers.put and trackers.add write, with everything that moves with it."""
        h,b=s.h,s.b;get=lambda:trackers.value(h,id,iso);old=get();raw=b.value(iso,id);open_=now_(h) if id=='reading' else None;was=open_ and s.there('book',open_['id']);spent=(b.days.get(iso) or {}).get('spent') if id=='money' else None;fn(h,id,iso,v)
        s.did(get,(lambda:trackers.put(h,id,iso,old)) if id=='water' else lambda:b.write(iso,id,raw))
        if spent:s.did(None,lambda:b.put(iso,spent=spent))
        if was and s.there('book',open_['id'])!=was:s.did(lambda:s.there('book',open_['id']),lambda:s.place('book',open_['id'],was))
    def setting(s,id,**new):
        get=lambda:{k:trackers.find(s.h,id)[k] for k in new};raw=next((a for a in s.b.trackers if a.get('id')==id),{});old={**trackers.change(s.h,id,**new),**({} if raw.get('unit') else dict(unit='') if 'unit' in new else {})};s.did(get,lambda:trackers.change(s.h,id,**old))
    def task(s,row):
        """A new task, in front of the others."""
        rows=s.h.o['tasks'];key=tasks.ident(row);get=lambda:(lambda r:r and json.dumps(r))(tasks.find(rows,key));rows.insert(0,row);s.did(get,lambda:rows.__setitem__(slice(None),[r for r in rows if len(r)<4 or r[3].get('id')!=key]))
def act(w,what,m):
    """Do what somebody asked for. m: the fields of the command. Gives the answer without its undo. When it is refused, nothing has changed."""
    try:
        if not isinstance(m,dict):bad()
        return DO[what](w,m)
    except BaseException:w.back();w.steps.clear();raise
new_id=lambda c:c+secrets.token_hex(5)
def pick(m,ok):
    """The fields of a command as they are kept. One that is not known is refused."""
    out={}
    for k,v in m.items():
        if k!='id':out[k]=ok[k](v) if k in ok else bad()
    return out
def today():return dt.date.today()
def one(h,k,key):return isinstance(key,str) and view(h,k).get(key) or gone()
def summed(v,least=0):return even(v) if type(v) in (int,float) and least<=v<=1e9 else bad()
def yes(v):return v if type(v) is bool else bad()
def words(v,most=200):return clean(v,most) if isinstance(v,str) else bad()
def named(v,most=60):return clean(v,most) or bad('Write a name first.')
def past(v):T=today();return v if isday(v) and 0<=(T-day(v)).days<=370 else bad()
# Home
def unit(h):return trackers.find(h,'money')['unit']
def packed(h,key):l=(view(h,'list').get(key) or {}).get('items');return f"{sum(a['done'] for a in l)} of {len(l)} packed" if l else ''
def births(h,T):
    """Birthdays as things at home. They stay where they are: in the tasks of every year and in the calendars."""
    m=getattr(getattr(h,'handy',None),'meet',None);days=getattr(m,'days',None) or ();rows=[r for r in h.o['tasks'] if len(r)>3 and isinstance(r[3],dict) and r[3].get('repeat')=='yearly' and not r[2]];mark=T,repr(rows),len(days);was=h.daybook.sight.get('births')
    if was and was[0]==mark and was[1] is days:return was[2]
    out=[]
    for a in year.birthdays(rows,days):
        name=clean(a['name'],60);d=day(str(a['date'])[:10]);x=None
        if not name:continue
        if a['id']:r=tasks.find(rows,a['id']);x=tasks.info(r);moved=dt.date.fromtimestamp(r[1])>T;r=dict(type='year',month=x['month'],day=x['day']);next_=comes(r,T);next_=comes(r,T+dt.timedelta(1)) if next_==T and moved else next_   # Ticked already.
        else:r=dict(type='year',month=d.month,day=d.day);next_=comes(r,T)
        out.append(dict(id='task-'+a['id'] if x else f'day-{d.month:02}-{d.day:02}-'+hashlib.sha256(name.lower().encode('utf8','replace')).hexdigest()[:8],kind='birthday',name=name,note='',rhythm=r,amount=0,who=[],turn='',remind=bool(x),at=(540 if x['at'] is None else x['at']) if x else None,made='',last='',upto='',wrote='',was=None,next=next_,own=False,**{'from':'From your tasks' if x else 'From your calendar'}))
    h.daybook.sight['births']=mark,days,out;return out
far=lambda word,n:f'{word} tomorrow' if n==1 else f'{word} in {n} days' if n>0 else f'{word} today'
def saying(k,who,last,n,d,T,pack):
    """The one line under a thing: the fact, then the time."""
    if k=='plant':return f"Dry since {when(d,T,'')}" if n<0 else far('Water',n)
    if k=='birthday':return f'Birthday {when(d,T)}'
    if k=='trip':return ('Tomorrow' if n==1 else f'In {n} days' if n else 'Today')+(', '+pack)*bool(pack)
    if k=='person':ago=(T-day(last)).days if n<0 and last else 0;return f'{number(ago//7,True)} weeks since the last call' if ago>13 else f'{ago} days since the last call' if ago>0 else far('Call',n)
    if k=='chore' and n>0 and len(who)>1:return f'Turns over {when(d,T)}'
    return f"Due since {when(d,T,'')}" if n<0 else f'Due {when(d,T)}'
def often(a,sign):
    """What the tip says about a thing whatever day it is: its name, and how often it comes."""
    r=a['rhythm'];return '' if r['type']=='once' else f"{a['name']}. "+(f"{cash(a['amount'],sign)} {every(r)}" if a['kind']=='bill' and a['amount'] else cap(every(r)))
def shown(a,T,sign,pack='',tip=''):
    """A thing as the topic "home" has it."""
    k,r=a['kind'],a['rhythm'];d=a.get('next') or due(a,T);over=d is None;n=None if over else (d-T).days;t=r['type'];own=a.get('own',True);last=a['last'];last='' if last>soon(T) else last;did=DID.get(k)
    if over:say=f"It was {when(day(r['date']),T)}" if k=='trip' and day(r['date'])<T else f"{cap(did or 'done')} {when(day(last) if last else T,T)}";dry=0
    else:
        say=saying(k,a['who'],last,n,d,T,pack)
        if n<=0:dry=1
        else:since=went(r,d-ONE) if t=='month' or t=='year' else day(last if last and t=='every' else a['made'] or T.isoformat());dry=(T-since).days/((d-since).days or 1);dry=1 if dry>=.995 else int(dry*100+.5)/100 if dry>=.005 else 0
    if not tip:on_=f"on {dated(day(r['date']),T)}" if t=='once' else '';tip=f"{a['name']}. {cash(a['amount'],sign)+' '+on_ if k=='bill' and a['amount'] else cap(on_)}" if on_ else often(a,sign)
    if last and did:tip+=f'. Last {did} {when(day(last),T)}'
    if a['turn'] and not over:tip+=f". It is {of(a['turn'])} turn"
    if not own:tip+='. '+a['from']
    return {'id':a['id'],'kind':k,'name':a['name'],'note':a['note'],'rhythm':r,'last':last,'next':'' if over else d.isoformat(),'in':n,'state':'done' if over else 'now' if n<=0 else 'soon' if n<=SOON.get(k,3) else 'fine','dry':dry,'amount':a['amount'],'who':a['who'],'turn':a['turn'],'remind':a['remind'],'at':a['at'],'own':own,'say':say,'tip':tip+'.'}
def things(h,T):
    """Everything at home, the nearest first. Only what changed is made again."""
    b=h.daybook;sign=unit(h);was=b.sight.get('shown') or {};new={};out=[]
    for a in [*view(h,'item').values(),*births(h,T)]:
        mark=T,sign,packed(h,a['id']) if a['kind']=='trip' else '';k=was.get(id(a))
        if not k or k[0] is not a or k[1]!=mark:tip=k[3] if k and k[0] is a and k[1][1]==sign else often(a,sign);k=a,mark,shown(a,*mark,tip),tip
        new[id(a)]=k;out.append(k[2])
    b.sight['shown']=new;return sorted(out,key=lambda a:(a['state']=='done',a['in'] or 0,KINDS.index(a['kind']),a['name'],a['id']))
def seen(h,key,T):a=one(h,'item',key);return shown(a,T,unit(h),packed(h,key) if a['kind']=='trip' else '')
def home(h,now):
    """The topic "home"."""
    T=now.date();all_=things(h,T);due_=[a for a in all_ if a['state']=='now'];n=len(due_);items=view(h,'item');out=[]
    for l in view(h,'list').values():
        k=len(l['items']);left=sum(not a['done'] for a in l['items']);trip=items.get(l['id']);trip=trip if trip and trip['kind']=='trip' else None
        out.append(dict(id=l['id'],name=trip['name'] if trip else l['name'],items=[dict(id=a['id'],text=a['text'],done=a['done']) for a in l['items']],say=('Nothing to pack yet' if not k else packed(h,l['id']) if left else 'Everything is packed') if trip else 'Nothing on it yet' if not k else f'{number(left,True)} left' if left else 'Everything is done'))
    say=f"{year.things(n,True)} today: {', '.join(todo(a) for a in due_[:3])}{f' and {number(n-3)} more' if n>3 else ''}." if n else 'Nothing at home today.';return dict(date=T.isoformat(),items=all_,lists=out,count=n,say=say)
def plan(h,a,T):
    """What will be kept, before it is kept. The plus says the same."""
    k,r=a['kind'],a['rhythm'];w=a['who'];turns=f", {tasks.joined(w)} in turns" if len(w)>1 else ''
    if k=='trip':d=day(r['date']);n=(d-T).days;return f"{a['name']} {when(d,T)}{f', in {n} days' if n>1 else ''}, with a packing list"
    if k=='birthday':return f"{of(a['name'])} birthday, {every(r)}"
    d=due(a,T) or T
    if k=='bill':sum_=cash(a['amount'],unit(h)) if a['amount'] else '';often=every(r);return ', '.join(filter(None,(a['name'],f'{sum_} {often}'.strip())))+f', next {when(d,T)}'
    return cap(todo(a))+(f" {when(day(r['date']),T)}{turns}" if r['type']=='once' else f', {every(r)}{turns}, next {when(d,T)}')
def fits(a):
    if a['kind']=='trip' and a['rhythm']['type']!='once':bad('A trip needs its day.')
    if a['kind']=='birthday' and a['rhythm']['type']!='year':bad('A birthday needs its day.')
def lasted(v):return v if v=='' or isday(v) and v<=today().isoformat() else bad()
def people(v):return names(v) if isinstance(v,list) and len(v)<=8 and all(isinstance(a,str) for a in v) else bad()
ITEM=dict(kind=lambda v:v if isinstance(v,str) and v in KINDS else bad(),name=named,rhythm=lambda v:rhythm(v) or bad(HOW),note=words,amount=summed,who=people,at=lambda v:v if v is None or whole(v,0,1439) else bad(),remind=yes,last=lasted)
def ours(h,key):
    """A thing that can be changed here."""
    a=isinstance(key,str) and view(h,'item').get(key)
    return a or (bad(ELSEWHERE) if isinstance(key,str) and any(b['id']==key for b in births(h,today())) else gone())
def fresh(f,T):
    """A new thing with everything it needs."""
    iso=T.isoformat();a=dict(note='',amount=0,who=[],at=None,remind=False,last='',made=iso,upto='',wrote=iso,was=None,**{k:v for k,v in f.items() if k in ('kind','name','rhythm')});a.update(f);return settled(a,a['last'])
def settled(a,upto):
    """From which day on it counts. Something that goes by the days counts from the last time by itself."""
    return {**a,'turn':a.get('turn') if a.get('turn') in a['who'] else a['who'][0] if a['who'] else '','upto':upto if a['rhythm']['type'] in ('month','year') else ''}
def home_new(w,m):
    f=pick(m,ITEM);h=w.h;T=today()
    if not f.get('kind'):bad()
    if not f.get('name'):bad('Write a name first.')
    if not f.get('rhythm'):bad('A trip needs its day.' if f['kind']=='trip' else HOW)
    fits(f)
    if f['rhythm']['type']=='once' and f['rhythm']['date']<T.isoformat():bad(BY)
    if f['kind']=='birthday':return birthday(w,f,T)
    if len(view(h,'item'))>=MOST:raise No('full',f'{MOST} things are already here.')
    a=dict(fresh(f,T),id=new_id('h'));w.row('item',a['id'],a)
    if a['kind']=='trip':w.row('list',a['id'],dict(id=a['id'],name=a['name'],items=[]))
    return dict(id=a['id'],say=plan(h,a,T))
def birthday(w,f,T):
    """It becomes a task of every year, where the calendar of the planner and the year look for it."""
    rows=w.h.o['tasks']
    if sum(not r[2] for r in rows)>=200:raise No('full','That is 200 open tasks. Finish or remove one first.')
    r=f['rhythm'];row=tasks.make(dict(text=of(f['name'])+' birthday',repeat='yearly',day=r['day'],month=r['month'],at=f.get('at'),nag=False),dt.datetime.now())
    if not year.birthdays([row]):bad('Write a name first.')
    w.task(row);return dict(id='task-'+row[3]['id'],say=plan(w.h,dict(f,who=[]),T))
def home_change(w,m):
    h=w.h;T=today();iso=T.isoformat();a=ours(h,m.get('id'));f=pick(m,ITEM)
    if not f:bad()
    if f.get('kind')=='birthday':bad('Write a birthday down as a new one.')
    b={**a,**f};fits(b);other=b['rhythm']!=a['rhythm'];last=b['last']!=a['last']
    if other and b['rhythm']['type']=='once' and b['rhythm']['date']<iso:bad(BY)
    if other or last:b.update(was=None,wrote=iso);b=settled(b,b['last'] if last else (T-dt.timedelta(1)).isoformat())
    else:b=settled(b,b['upto']);b['upto']=a['upto']
    w.row('item',a['id'],b)
    if b['kind']=='trip' and a['id'] not in view(h,'list'):w.row('list',a['id'],dict(id=a['id'],name=b['name'],items=[]))
    return dict(say=plan(h,b,T))
def home_done(w,m):
    h=w.h;T=today();iso=T.isoformat();a=ours(h,m.get('id'));on_=past(m['date']) if 'date' in m else iso;off='off' in m and yes(m['off']);was=a['was'];say=lambda:dict(say=seen(h,a['id'],T)['say'])
    if off:
        if not was or was['on']!=iso:bad('That was not done today.')
        w.row('item',a['id'],{**a,**{k:was.get(k) or '' for k in ('last','upto','turn','wrote')},'was':None});key=was.get('spend');at=isinstance(key,str) and spent_on(h,key)
        if at:unspend(w,*at)
        return say()
    d=due(a,T)
    if d is None or d>T and a['last'] and on_<=a['last']<=iso:return say()   # The same press twice does no harm.
    r=a['rhythm'];w_=a['who'];spend_=''
    if a['kind']=='bill' and w.b.money.get('on') is True and a['amount']:spend_=spend(w,on_,a['amount'],'bills',a['name'])
    w.row('item',a['id'],{**a,'made':min(a['made'],iso),'last':on_ if a['last']>iso else max(on_,a['last']),'upto':'' if r['type']=='every' else on_ if r['type']=='once' else d.isoformat(),'wrote':iso,'turn':w_[(w_.index(a['turn'])+1)%len(w_)] if w_ else '','was':dict({k:a[k] for k in ('last','upto','turn','wrote')},on=iso,spend=spend_)});return say()
def home_skip(w,m):
    T=today();a=ours(w.h,m.get('id'))
    if a['rhythm']['type']=='once':bad('That one comes only once.')
    d=due(a,T);w.row('item',a['id'],{**a,'upto':(max(d,T) if a['rhythm']['type']=='every' else d).isoformat(),'wrote':T.isoformat(),'made':min(a['made'],T.isoformat()),'last':a['last'] if a['last']<=T.isoformat() else '','was':None});return dict(say=seen(w.h,a['id'],T)['say'])
def home_remove(w,m):
    a=ours(w.h,m.get('id'));w.row('item',a['id'],None)
    if a['kind']=='trip' and a['id'] in view(w.h,'list'):w.row('list',a['id'],None)
    return {}
def list_new(w,m):
    name=named(m.get('name'))
    if len(view(w.h,'list'))>=LISTS+sum(a['kind']=='trip' for a in view(w.h,'item').values()):raise No('full',f'{LISTS} lists are already here.')
    key=new_id('l');w.row('list',key,dict(id=key,name=name,items=[]));return dict(id=key)
def on_it(l,key):return next((a for a in l['items'] if a['id']==key),None) or gone()
def list_add(w,m):
    l=one(w.h,'list',m.get('id'));text=clean(m.get('text'),120) or bad('Write a few words first.')
    if len(l['items'])>=THINGS:raise No('full',f'{THINGS} things are already on it.')
    key=new_id('i');w.entry(l['id'],key,dict(id=key,text=text,done=False));return dict(item=key)
def list_tick(w,m):l=one(w.h,'list',m.get('id'));a=on_it(l,m.get('item'));w.entry(l['id'],a['id'],{**a,'done':yes(m.get('done'))});return {}
def list_drop(w,m):l=one(w.h,'list',m.get('id'));w.entry(l['id'],on_it(l,m.get('item'))['id'],None);return {}
def list_clear(w,m):
    l=one(w.h,'list',m.get('id'));out=[a['id'] for a in l['items'] if a['done']]
    for a in out:w.entry(l['id'],a,None)
    return dict(count=len(out))
def list_remove(w,m):
    l=one(w.h,'list',m.get('id'));a=view(w.h,'item').get(l['id'])
    if a and a['kind']=='trip':bad('That list belongs to the trip.')
    w.row('list',l['id'],None);return {}
# Money. The number of a day is the tracker, the lines beside it say what it was for.
WORDS=[(k,re.compile(rf'\b(?:{v})\b')) for k,v in (('bills','rent|electricity|broadband|internet|phone bill|recharge|insurance|school fees|bill'),('health','medicines?|doctor|dentist|pharmacy|clinic|gym|chemist'),('travel','taxi|cab|auto|bus|train|metro|petrol|diesel|fuel|flight|parking|toll|tickets? to'),('fun','film|movie|cinema|concert|game|play|museum|match'),
    ('food','lunch|dinner|breakfast|snacks?|coffee|tea|chai|groceries|vegetables|fruit|milk|bread|rice|sweets|cake|food|pizza'),('home','plumber|electrician|repairs?|furniture|soap|bulbs?|paint|curtains?|cleaning'),('shopping','shoes|shirt|saree|dress|clothes|jacket|bag|gifts?|presents?|books?|toys?'))]
def about(text):"""What money was spent on, from the word somebody wrote. In doubt: other.""";return next((k for k,a in WORDS if a.search(text.lower())),'other')
def number_of(day_):v=((day_ or {}).get('track') or {}).get('money');return even(v) if type(v) in (int,float) and 0<round(v,2)<=1e9 else 0
def lines(day_,v,loose=''):
    """What was spent on a day, line by line, the first one first. It always makes the number of the tracker: what nobody gave a word is a line of its own, and when the number is less, the newest are."""
    rows=[a for a in (day_ or {}).get('spent') or () if a[1]>0];left=v;out=[]
    for a in rows:
        n=min(even(a[1]),left)
        if n<=0:break
        out.append(a if n==a[1] else [a[0],n,*a[2:]]);left=even(left-n)
    if left>0 and loose:out.append(['m'+loose.replace('-',''),left,'other',''])
    return out
def spends(h,iso):
    d=h.daybook.days.get(iso);return [dict(id=a[0],date=iso,amount=a[1],kind=a[2] if a[2] in SPENDS else 'other',text=clean(a[3],80)) for a in lines(d,number_of(d),iso)]
def spent_on(h,key):
    """The day and the line with that id, or None."""
    if re.fullmatch(r'm\d{8}',key):iso=f'{key[1:5]}-{key[5:7]}-{key[7:]}';return next(((iso,a) for a in spends(h,iso) if a['id']==key),None)
    T=today();days=h.daybook.days
    for n in range(-2,400):
        iso=(T-dt.timedelta(n)).isoformat();d=days.get(iso)
        if d and any(a[0]==key for a in d.get('spent') or ()):return next(((iso,a) for a in spends(h,iso) if a['id']==key),None)
def spend(w,iso,amount_,kind,text):
    """One line more, and the number of the tracker with it."""
    d=w.b.days.get(iso);have=lines(d,number_of(d))
    if len(have)<len((d or {}).get('spent') or ()) or have!=((d or {}).get('spent') or []):w.b.put(iso,spent=have)   # The number was made smaller by hand, so what is hidden since then does not come back.
    key=new_id('x');w.spent(iso,key,[key,amount_,kind,text]);w.shift('money',iso,amount_);return key
def unspend(w,iso,a):
    if a['id'][0]!='m' or len(a['id'])!=9:w.spent(iso,a['id'],None)
    w.shift('money',iso,-a['amount'])
def follow(h,id,iso,old,new):
    """Somebody wrote another number into the tracker itself. The words of a day keep to it, and pages of today move the ribbon of the open book. Called by trackers.put before it writes."""
    old,new=old or 0,new or 0
    if id=='money':
        d=h.daybook.days.get(iso) or {};rows=d.get('spent') or [];all_=even(sum(a[1] for a in rows))
        if rows and new>old and old<all_ and new!=all_:h.daybook.put(iso,spent=lines(d,old))
    elif id=='reading' and iso==today().isoformat() and new!=old:
        b=now_(h)
        if b:w=Work(h);w.place('book',b['id'],{**b,'at':max(0,min(b['pages'] or 20000,b['at']+new-old))})
def budget(h,m,now=False):
    """What was planned for a month: its own sum, or the last one before it."""
    a=h.daybook.money.get('budgets');a={k:v for k,v in a.items() if tasks.isdate(f'{k}-01') and type(v) in (int,float) and 0<=v<=1e9} if isinstance(a,dict) else {};k=max((k for k in a if k<=m),default=min(a,default='') if now else '');return even(a[k]) if k else 0
def month_of(T,n=0):return on(T.year,T.month+n,1).isoformat()[:7]
def spent_in(h,m,T):
    """Everything of a month, up to today."""
    days=h.daybook.days;end=T.isoformat();return even(sum(number_of(days.get(f'{m}-{n:02}')) for n in range(1,32) if f'{m}-{n:02}'<=end and f'{m}-{n:02}' in days))
def bills(h,T):
    """The bills, those to be paid first."""
    m=T.isoformat()[:7];out=[]
    for a in things(h,T):
        if a['kind']=='bill':paid=a['last'][:7]==m and (not a['next'] or a['next'][:7]>m);out.append(dict(id=a['id'],name=a['name'],amount=a['amount'],next=a['next'],**{'in':a['in']},paid=paid,say=f"Paid {when(day(a['last']),T)}" if paid else a['say']))
    return sorted(out,key=lambda a:(a['paid'],a['next'] or '9'))
def to_come(h,b,T,end):
    """What a bill still takes this month. One that comes every few days may come more than once."""
    if b['paid'] or not b['next'] or b['next']>end.isoformat():return 0
    r=view(h,'item')[b['id']]['rhythm'];n=1;d=max(day(b['next']),T)
    if r['type']=='every':
        while (d:=add(d,r['n'],r['unit']))<=end:n+=1
    return n*b['amount']
def ajar_(h,j,T,sign=''):
    left=max(0,even(j['goal']-j['have']));n=max(1,math.floor((day(j['by'])-T).days/30.44+.5)) if j['by'] else 0;sign=sign or unit(h)
    return dict(id=j['id'],name=j['name'],have=j['have'],goal=j['goal'],by=j['by'],monthly=math.ceil(left/n) if n and left else 0,say=f"{cash(j['have'],sign)} of {cash(j['goal'],sign)}{'' if left else ', it is full'}")
def today_left(h,T,due_=None):
    """What is left for today, or None without a sum for the month: the month without the days before today and without the bills, by the days that are left, minus what was spent today. A bill paid today was set aside before, so paying it takes nothing from the day."""
    iso=T.isoformat();m=iso[:7];sum_=budget(h,m,True);now=number_of(h.daybook.days.get(iso))
    if not sum_:return None
    keys={a['was'].get('spend') for a in view(h,'item').values() if a['kind']=='bill' and a['was'] and a['was'].get('on')==iso};paid=even(sum(b['amount'] for b in spends(h,iso) if b['id'] in keys)) if keys else 0
    end=on(T.year,T.month,31);still=sum(to_come(h,b,T,end) for b in (bills(h,T) if due_ is None else due_));return math.floor((sum_-(spent_in(h,m,T)-now)-still-paid)/(end.day-T.day+1)-(now-paid)+1e-9)
def told(left,now,sign):return (f'{cash(now,sign)} spent today.' if now else 'Nothing spent today.') if left is None else f'{cash(-left,sign)} more than planned for today.' if left<0 else f'{cash(left,sign)} left for today.'
def money(h,now):
    """The topic "money". While it is off it tells nothing."""
    a=h.daybook.money;sign=unit(h)
    if a.get('on') is not True:return dict(on=False,hide=False,unit=sign)
    T=now.date();iso=T.isoformat();m=iso[:7];spent=spent_in(h,m,T);today_=number_of(h.daybook.days.get(iso));sum_=budget(h,m,True);due_=bills(h,T);left=today_left(h,T,due_);days=h.daybook.days
    here=[a for n in range(T.day,0,-1) if f'{m}-{n:02}' in days for a in reversed(spends(h,f'{m}-{n:02}'))];by={k:0 for k in SPENDS}
    for b in here:by[b['kind']]+=b['amount']
    months=[dict(month=k,spent=spent_in(h,k,T),budget=budget(h,k,k==m)) for k in (month_of(T,n) for n in range(-5,1))];name=tasks.months[T.month-1]
    return dict(on=True,hide=flag(a.get('hide')),unit=sign,month=m,budget=sum_,spent=spent,left=even(sum_-spent) if sum_ else None,today=dict(left=left,spent=today_,say=told(left,today_,sign)),kinds=[dict(id=k,name=v,sum=even(by[k])) for k,v in SPENDS.items()],spends=here[:80],bills=due_,jars=[ajar_(h,j,T,sign) for j in view(h,'jar').values()],months=months,say=f"{cash(spent,sign)}{f' of {cash(sum_,sign)}' if sum_ else ''} spent in {name}." if spent else f'Nothing spent in {name} yet.')
def active(w):
    if w.b.money.get('on') is not True:bad(OFF)
def paid_for(h,a,T):return f"{cash(a['amount'],unit(h))}{' for '+soft(a['text']) if a['text'] else ''}, under {SPENDS[a['kind']].lower()}, {when(day(a['date']),T)}"
def plan_jar(h,j,T):
    d=day(j['by']) if j['by'] else None;by='' if not d else tasks.months[d.month-1]+f' {d.year}'*((d-T).days>300) if d.day==calendar.monthrange(d.year,d.month)[1] else dated(d,T)
    return f"{j['name']}: {cash(j['goal'],unit(h))}"+(f" by {by}, {cash(ajar_(h,j,T)['monthly'],unit(h))} a month" if d else '')
SPEND=dict(amount=lambda v:summed(v,.01),kind=lambda v:v if isinstance(v,str) and v in SPENDS else bad(),text=lambda v:words(v,80),date=past)
JAR=dict(name=lambda v:named(v,40),goal=lambda v:summed(v,1),by=lambda v:v if v=='' else bad() if not isday(v) else v if v>today().isoformat() else bad(BY))
def money_set(w,m):
    f=pick(m,dict(on=yes,hide=yes,budget=summed,unit=lambda v:clean(v,8) if isinstance(v,str) and len(v.strip())<=8 else bad()))
    if not f:bad()
    new={k:f[k] for k in ('on','hide') if k in f}
    if 'budget' in f:a=w.b.money.get('budgets');new['budgets']={**(a if isinstance(a,dict) else {}),today().isoformat()[:7]:f['budget']}
    if new:w.value('money',**new)
    if 'unit' in f:w.setting('money',unit=f['unit'])
    return {}
def spend_add(w,m):
    active(w);f=pick(m,SPEND)
    if not f.get('amount'):bad('How much was it?')
    f={'date':today().isoformat(),'kind':about(f.get('text','')),'text':'',**f};return dict(id=spend(w,f['date'],f['amount'],f['kind'],f['text']),say=paid_for(w.h,f,today()))
def line_of(w,m):active(w);return isinstance(m.get('id'),str) and spent_on(w.h,m['id']) or gone()
def spend_change(w,m):
    iso,a=line_of(w,m);f=pick(m,SPEND)
    if not f:bad()
    b={**a,**f};key=a['id'];loose=key[0]=='m'
    if loose or b['date']!=iso:unspend(w,iso,a);key=spend(w,b['date'],b['amount'],b['kind'],b['text'])
    else:w.spent(iso,key,[key,b['amount'],b['kind'],b['text']]);w.shift('money',iso,even(b['amount']-a['amount']))
    return dict(id=key,say=paid_for(w.h,b,today()))
def spend_remove(w,m):unspend(w,*line_of(w,m));return {}
def jar_new(w,m):
    active(w);f=pick(m,JAR)
    if not f.get('name'):bad('Write a name first.')
    if not f.get('goal'):bad('How much should be in it?')
    if len(view(w.h,'jar'))>=JARS:raise No('full',f'{JARS} jars are already here.')
    j=dict(id=new_id('j'),by='',have=0);j.update(f);w.row('jar',j['id'],j);return dict(id=j['id'],say=plan_jar(w.h,j,today()))
def jar_change(w,m):
    active(w);j=one(w.h,'jar',m.get('id'));f=pick(m,JAR)
    if not f:bad()
    j={**j,**f};w.row('jar',j['id'],j);return dict(say=plan_jar(w.h,j,today()))
def jar_put(w,m):
    active(w);j=one(w.h,'jar',m.get('id'));v=m.get('amount')
    if type(v) not in (int,float) or not .01<=abs(v)<=1e9:bad('How much?')
    have=even(j['have']+v)
    if have<0:bad(f"There is {cash(j['have'],unit(w.h))} in it.")
    if have>1e9:bad()
    j={**j,'have':have};w.row('jar',j['id'],j);return dict(say=ajar_(w.h,j,today())['say'])
def jar_remove(w,m):active(w);w.row('jar',one(w.h,'jar',m.get('id'))['id'],None);return {}
# Books
def hue(title):
    """One of twelve colours, always the same for the same title."""
    n=7
    for c in title.lower():n=(n*31+ord(c))%9973
    return n%12
def now_(h):
    """The open book, or None."""
    return next((b for b in view(h,'book').values() if b['state']=='now'),None)
def pages_on(h,iso):return trackers.value(h,'reading',iso) or 0
def pace(h,T):
    """Pages a day: the last 14 days with reading before today, or today when there are none."""
    iso=T.isoformat();a=[v for d in trackers.latest(trackers.index(h),'reading',T.toordinal()-1,14) if (v:=pages_on(h,d))] or [v for v in (pages_on(h,iso),) if v];return max(1,math.floor(sum(a)/len(a)+.5)) if a else 0
def volume(b,T,p):
    """A book as the topic "books" has it."""
    n,at=b['pages'],b['at'];left=n-at;s=b['state'];here=f'Page {at} of {n}.' if n else f'Page {at}.'
    if s=='done':say=f"Done {when(day(b['ended']),T)}" if b['ended'] else 'Done'
    elif s=='next':days=-(-n//p) if p else 0;say=f"Stopped at page {at}{f' of {n}' if n else ''}" if at else f"{n} pages{f', about {days} day'+'s'*(days!=1) if p else ''}" if n else 'On the pile'
    elif not n:say=here if at else 'Not begun yet.'
    elif left<=0:say=here+' Every page is read.'
    elif p:say=f"{here} Done {when(T+dt.timedelta(-(-left//p)),T)} at {p} page{'s'*(p!=1)} a day."
    else:say=here
    return dict(id=b['id'],title=b['title'],by=b['by'],pages=n,at=at,state=s,began=b['began'],ended=b['ended'],hue=hue(b['title']),say=say)
def books(h,now):
    """The topic "books": the open one, the pile in its order, then what is done, the last one first."""
    T=now.date();p=pace(h,T);iso=T.isoformat();rows=view(h,'book').values();b=h.daybook;was=b.sight.get('books') or {};new={};out=[];goal=b.books.get('goal');goal=goal if whole(goal,0,999) else 0
    for s in ('now','next','done'):
        a=[r for r in rows if r['state']==s]
        if s=='done':a.sort(key=lambda r:r['ended'],reverse=True)
        elif s=='next':pile=len(a)
        for r in a:
            k=was.get(r['id'])
            if not k or k[0] is not r or k[1]!=(T,p*(s!='done')):k=r,(T,p*(s!='done')),volume(r,T,p)
            new[r['id']]=k;out.append(k[2])
    b.sight['books']=new;n=sum(r['state']=='done' and r['ended'][:4]==iso[:4] for r in rows);open_=out[0] if out and out[0]['state']=='now' else None
    say=[*([f"You are reading {open_['title']}."] if open_ else ()),*([f"{number(pile,True)} {'more ' if open_ else ''}{'is' if pile==1 else 'are'} on the pile."] if pile else ())]
    return dict(list=out,pace=p,today=pages_on(h,iso),year=dict(read=n,goal=goal,say=f"{n} of {goal} book{'s'*(goal!=1)} this year." if goal else f"{number(n,True)} book{'s'*(n!=1)} this year." if n else 'No book is finished yet this year.'),say=' '.join(say) or 'No book is open.')
def told_book(h,key):T=today();return volume(view(h,'book')[key],T,pace(h,T))['say']
def put(w,key,state):
    """A book is in another state. One is open at a time: the one before goes on top of the pile and keeps its page. Of those done on one day the last one stands first."""
    h=w.h;iso=today().isoformat();old=[a for a in view(h,'book').values() if a['state']=='now' and a['id']!=key] if state=='now' else [];top={a['id'] for a in old} if state=='now' else {key};b=view(h,'book')[key]
    if top:rows=w.rows('book');first=lambda r:isinstance(r,dict) and isinstance(r.get('id'),str) and r['id'] in top;w.order('book',[r for r in rows if first(r)]+[r for r in rows if not first(r)])
    for a in old:w.row('book',a['id'],{**a,'state':'next'})
    if state=='now':b={**b,'at':0 if b['state']=='done' else b['at'],'began':iso if b['state']=='done' or not b['began'] else b['began'],'ended':''}
    elif state=='done':b={**b,'ended':b['ended'] if b['state']=='done' else iso,'began':b['began'] or iso,'at':b['pages'] or b['at']}
    else:b={**b,'ended':''}
    w.row('book',key,{**b,'state':state})
def plan_book(b):return ', '.join(filter(None,(b['title'],b['by'] and 'by '+b['by'],b['pages'] and f"{b['pages']} pages",dict(now='open from today',next='on the pile',done='done')[b['state']])))
BOOK=dict(title=lambda v:clean(v,120) or bad('What is the book called?'),by=lambda v:words(v,80),pages=lambda v:v if whole(v,0,20000) else bad(),state=lambda v:v if isinstance(v,str) and v in ('now','next','done') else bad())
def book_new(w,m):
    f=pick(m,BOOK);h=w.h
    if not f.get('title'):bad('What is the book called?')
    if len(view(h,'book'))>=BOOKS:raise No('full',f'{BOOKS} books are already here.')
    state=f.get('state') or ('next' if now_(h) else 'now');b={**dict(id=new_id('b'),by='',pages=0,at=0,began='',ended=''),**f,'state':'next'};w.row('book',b['id'],b)
    if state!='next':put(w,b['id'],state)
    return dict(id=b['id'],say=plan_book(dict(b,state=state)))
def book_change(w,m):
    b=one(w.h,'book',m.get('id'));f=pick(m,BOOK);state=f.pop('state','')
    if not f and not state:bad()
    if f.get('pages') and f['pages']<b['at'] and b['state']!='done':bad(f"You are on page {b['at']} already.")
    if f:a={**b,**f};a['at']=a['pages'] if a['state']=='done' and a['pages'] else a['at'];w.row('book',b['id'],a)
    if state and state!=b['state']:put(w,b['id'],state)
    return dict(say=told_book(w.h,b['id']))
def book_page(w,m):
    b=one(w.h,'book',m.get('id'));at=m.get('at');iso=today().isoformat()
    if b['state']=='done':bad('That book is done.')
    if not whole(at,0,b['pages'] or 20000):bad(f"It has {b['pages']} pages." if b['pages'] else '')
    if b['state']!='now':put(w,b['id'],'now')
    w.row('book',b['id'],{**view(w.h,'book')[b['id']],'at':at});w.shift('reading',iso,at-b['at']);return dict(at=at,today=pages_on(w.h,iso),say=told_book(w.h,b['id']))
def book_state(state):
    def do(w,m):
        b=one(w.h,'book',m.get('id'))
        if b['state']!=state:put(w,b['id'],state)
        return dict(say=told_book(w.h,b['id']))
    return do
def book_move(w,m):
    b=one(w.h,'book',m.get('id'));to=m.get('to')
    if b['state']!='next' or not whole(to,0,999):bad()
    pile=[a for a,r in view(w.h,'book').items() if r['state']=='next'];rows=[*w.rows('book')];at=[w.at('book',a) for a in pile];by=dict(zip(pile,(rows[j] for j in at)));pile.remove(b['id']);pile.insert(to,b['id'])
    for j,a in zip(at,pile):rows[j]=by[a]
    w.order('book',rows);return {}
def book_remove(w,m):w.row('book',one(w.h,'book',m.get('id'))['id'],None);return {}
def book_goal(w,m):
    """How many books somebody would like to read this year. The page has to call it goal: n is the number of its message."""
    n=m.get('goal',m.get('n'));w.value('books',goal=n if whole(n,0,999) else bad());return {}
# Dinners
def meals(h,first,n=7):
    """{date: dinner} for these days."""
    return {iso:v for j in range(n) if (v:=clean((h.daybook.days.get(iso:=(first+dt.timedelta(j)).isoformat()) or {}).get('meal'),80))}
def meal(w,m):
    T=today();iso=m.get('date')
    if not isday(iso) or abs((day(iso)-T).days)>370:bad()
    text=words(m.get('text'),80);w.field(iso,'meal',text);return dict(say=f"{text or 'Nothing is written'} for dinner {when(day(iso),T)}")
# The plus: what somebody wrote, in plain words
DAY='(?:mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|thu(?:rs(?:day)?)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)';MONTH='(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)'
DATE=rf'(?:\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTH}(?:\s+20\d\d)?|{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+20\d\d)?)';WHEN=f'(?:today|tonight|tomorrow|{DAY}|{DATE})';LAST=f'(?:today|yesterday|{DAY}|{DATE})'
SUM='(?:\u20b9|rs\\.?|inr|\\$|\u20ac|\u00a3)?\\s*(\\d[\\d,]*(?:\\.\\d{1,2})?)(?:\\s*(?:rupees|rs|inr|/-))?';COUNT='(\\d{1,3}|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|other)';TIME=r'\d{1,2}(?:[:.]\d\d)?\s*(?:am|pm)?'
VERB=re.compile(r'(?:a|an|the|ask|bake|book|bring|buy|call|celebrate|check|clean|collect|email|finish|fix|gift|get|give|make|meet|order|organi[sz]e|party|phone|pick|plan|prepare|remember|return|see|send|sort|take|tell|visit|watch|wrap|write)\b',re.I)
PLACES='goa|ooty|kodaikanal|munnar|kochi|kerala|alleppey|wayanad|coorg|hampi|mysuru|mysore|bengaluru|bangalore|chennai|madurai|coimbatore|pondicherry|puducherry|rameswaram|kanyakumari|tirupati|hyderabad|mumbai|pune|lonavala|nashik|ahmedabad|kutch|surat|indore|bhopal|jaipur|udaipur|jodhpur|agra|delhi|amritsar|shimla|manali|leh|ladakh|srinagar|kashmir|rishikesh|varanasi|lucknow|patna|kolkata|darjeeling|gangtok|sikkim|guwahati|shillong|andaman|nepal|kathmandu|bhutan|sri lanka|colombo|maldives|dubai|singapore|malaysia|bali|bangkok|thailand|vietnam|hanoi|tokyo|kyoto|japan|seoul|hong kong|sydney|melbourne|new zealand|london|edinburgh|dublin|paris|rome|venice|florence|italy|spain|madrid|barcelona|lisbon|portugal|berlin|munich|vienna|prague|amsterdam|zurich|switzerland|athens|greece|istanbul|cairo|nairobi|cape town|new york|san francisco|boston|chicago|toronto'
SAID={k:re.compile(v,re.I|re.A) for k,v in dict(
    birthday=rf'(\S+(?:\s+\S+)?)\s+birthday(?:\s+is)?(?:\s+on)?\s+({DATE})',birthday2=rf'birthday\s+of\s+(\S+(?:\s+(?!on\b|is\b)\S+)?)(?:\s+is)?(?:\s+on)?\s+({DATE})',care=rf'(water|call|phone|ring)\s+(.+?)\s+every\s+(?:{COUNT}\s+)?(days?|weeks?|months?)',
    bill=rf'(?:pay\s+(?:the\s+)?)?(.+?)\s+{SUM}\s+(?:(?:due\s+)?on|by|every\s+month\s+on|monthly\s+on)\s+the\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:\s+(?:of\s+)?(?:every|each)\s+month)?',bill2=rf'(?:pay\s+(?:the\s+)?)?(.+?)\s+{SUM}\s+(?:every\s+month|monthly|a\s+month)()',spent=rf'(?:spent|paid)\s+{SUM}(?:\s+(?:on|for|at)\s+(.+?))??(?:\s+(?:on\s+)?({LAST}))?',
    save=rf'save(?:\s+up)?\s+{SUM}\s+for\s+(?:an?\s+|the\s+|my\s+)?(.+?)(?:\s+(?:by|until|before)\s+(?:({DATE})|(?:the\s+end\s+of\s+)?({MONTH})(?:\s+(20\d\d))?))?',pages=r'read\s+(\d{1,4})\s+pages?',book=r'read\s+(.+?)(?:\s+by\s+(.+?))?,?\s+(\d{2,4})\s+pages',
    glass=r'(?:drank|had)\s+(an?|one|two|three|four|five|six|seven|eight|nine|ten|\d{1,2})\s+glass(?:es)?(?:\s+of\s+water)?',slept=rf'slept\s+(?:from\s+)?({TIME})\s*(?:to|until|till|-|\u2013)\s*({TIME})',moved=r'(?:walked|ran|cycled|swam|moved|exercised)\s+(?:for\s+)?(\d{1,3})\s*(min(?:ute)?s?|h|hours?)',
    dinner=rf'dinner\s*(?:on\s+)?({WHEN})?\s*[:,]?\s+(.+)',dinner2=rf'(.+?)\s+for\s+dinner(?:\s+(?:on\s+)?({WHEN}))?',trip=rf'(?:an?\s+)?(?:trip|journey|holiday|travel|fly)\s+(?:to|in)\s+(.+?)\s+(?:on\s+|from\s+)?({WHEN})',trip2=rf'(.+?)\s+trip\s+(?:on\s+|from\s+)?({WHEN})',trip3=rf'(?:go\s+to\s+)?({PLACES})\s+(?:on\s+|from\s+)?({WHEN})',
    chore=rf'(.+?)\s+every\s+{COUNT}\s+(days|weeks|months|day|week|month)').items()}
NOTFOOD=re.compile(r'(?:with|at|for|by|in|on|near)\b|.*?(?:\b\d{1,2}(?:[:.]\d\d|\s*(?:am|pm))\b|\bat\s+\d)',re.I|re.A)
def count(s):s=s.lower();return int(s) if s.isdigit() else 1 if s in ('a','an') else 2 if s=='other' else year.NUMBERS.index(s)
def spoken(s):
    """A date in words: the day, the month and the year when there is one."""
    a=re.findall(r'\d+',s);m=re.search(MONTH,s,re.I)[0].lower();return int(a[0]),next(j for j,b in enumerate(tasks.months,1) if b.lower().startswith(m[:3])),int(a[1]) if len(a)>1 else 0
def day_of(s,T,back=False):
    """The day somebody means, or None. back: one that has been, for what is done already."""
    s=s.lower();near=dict(today=0,tonight=0,tomorrow=1,yesterday=-1).get(s)
    if near is not None:return T+dt.timedelta(near)
    if not re.search(r'\d',s):n=(tasks.daynumber(s)-T.weekday())%7;return T+dt.timedelta(n-7 if back and n else n)
    d,m,y=spoken(s);out=[dt.date(a,m,d) for a in ([y] if y else [T.year,T.year-1] if back else [T.year,T.year+1]) if isday(f'{a}-{m:02}-{d:02}')];return next((a for a in out if (a<=T if back else a>=T)),None)
def minute(s,evening=False):
    m=re.fullmatch(r'(\d{1,2})(?:[:.](\d\d))?\s*(am|pm)?',s.strip(),re.I);h,n=int(m[1]),int(m[2] or 0)
    if h>23 or n>59:return None
    if m[3]:h=h%12+12*(m[3].lower()=='pm')
    elif evening and 8<=h<12:h+=12
    return h*60+n
def understood(h,t,T):
    """What it is besides a task: kind, the page where it stands, what will be kept, and keep(work), which does it. None in doubt."""
    m=None;said=lambda *k:any((m:=SAID[a].fullmatch(t)) for a in k) and m;number_=lambda s:float(s.replace(',',''));summed_=lambda s:even(number_(s));money_on=h.daybook.money.get('on') is True
    def thing(kind,name,r,**more):f=dict(kind=kind,name=cap(clean(name,60)),rhythm=r,**more);return dict(kind=kind,page='home',say=plan(h,fresh(f,T),T),keep=lambda w:home_new(w,f)) if f['name'] else None
    def paying(kind,say,keep):return dict(kind=kind,page='money',say=say,keep=keep) if money_on else dict(kind=kind,page='money',say=OFF+' Switch it on first, or keep this as a task.',keep=None)
    def track(id,fn,v,say):
        def keep(w):
            if not trackers.find(h,id)['on']:w.setting(id,on=True)   # Otherwise the page of the trackers would not show what was just written down.
            w.track(fn,id,T.isoformat(),v);return dict(id=id)
        return dict(kind='track',page='health',say=say,keep=keep)
    often=lambda n,u:dict(type='every',n=n,unit=u.lower().rstrip('s')+'s')
    if m:=said('birthday','birthday2'):
        d,mo,_=spoken(m[2]);name=re.sub("['\u2019]s?$",'',m[1]);r=rhythm(dict(type='year',month=mo,day=d))
        if r and name and not VERB.match(name):return thing('birthday',name,r)
    m=said('care')
    if m and (m[3] or not m[4].lower().startswith('day')) and (not m[3] or 0<count(m[3])<367):return thing('plant' if m[1].lower()=='water' else 'person',m[2],often(count(m[3]) if m[3] else 1,m[4]))
    m=said('bill','bill2')
    if m and not VERB.match(m[1]) and len(m[1].split(' '))<4 and (not m[3] or 1<=int(m[3])<=31) and 10<=number_(m[2])<=1e9:return thing('bill',m[1],dict(type='month',day=int(m[3] or 0) or T.day),amount=summed_(m[2]))
    m=said('spent')
    if m and .01<=number_(m[1])<=1e9:
        d=day_of(m[3],T,True) if m[3] else T;text=cap(clean(m[2] or '',80));f=dict(amount=summed_(m[1]),text=text,kind=about(text),date=d and d.isoformat())
        if d and (T-d).days<=370:return paying('spend',paid_for(h,f,T),lambda w:spend_add(w,f))
    m=said('save')
    if m and 1<=number_(m[1])<=1e9:
        d=day_of(m[3],T) if m[3] else None
        if m[4]:mo=spoken('1 '+m[4])[1];d=on(int(m[5] or T.year),mo,31);d=on(T.year+1,mo,31) if not m[5] and d<=T else d
        j=dict(name=cap(clean(m[2],40)),goal=summed_(m[1]),by=d.isoformat() if d else '')
        if (not m[3] and not m[4] or d and d>T) and j['name']:return paying('jar',plan_jar(h,dict(j,id='',have=0),T),lambda w:jar_new(w,j))
    m=said('pages')
    if m and int(m[1]):n=int(m[1]);return track('reading',trackers.add,n,f"{n} page{'s'*(n!=1)} read today")
    m=said('book')
    if m and int(m[3])>39:f=dict(title=cap(clean(m[1],120)),pages=int(m[3]),**(dict(by=clean(m[2],80)) if m[2] else {}));return dict(kind='book',page='books',say=plan_book({'by':'',**f,'state':'next' if now_(h) else 'now'}),keep=lambda w:book_new(w,f))
    m=said('glass')
    if m and count(m[1]):n=count(m[1]);return track('water',trackers.add,n,f"{number(n,True)} glass{'es'*(n!=1)} of water")
    m=said('slept')
    if m:
        a,b=minute(m[1],True),minute(m[2])
        if None not in (a,b):
            if m[1].strip()[-1].isdigit() and 720<=a<780 and a>b:a-=720   # Twelve is midnight for who goes to bed, unless the sleep ends after noon.
            a-=1440*(a>b)
            if a+10<=b<=a+1080 and a>=-720:return track('sleep',trackers.put,[a,b],f'Slept {trackers.clock(h,a%1440)} to {trackers.clock(h,b)}, {span(b-a)}')
    m=said('moved')
    if m and 0<(n:=int(m[1])*(60 if m[2][0] in 'hH' else 1))<=720:return track('movement',trackers.add,n,f'{span(n)} of movement today')
    m=said('dinner');what=m and (m[1] or re.match(r'dinner\s*:',t,re.I)) and (m[1],m[2])
    if not what:m=said('dinner2');what=m and (m[2],m[1])
    if what and not VERB.match(what[1]) and not NOTFOOD.match(what[1]):
        d=day_of(what[0],T) if what[0] else T;text=cap(clean(what[1],80))
        if d and text and (d-T).days<=370:return dict(kind='meal',page='week',say=f'{text} for dinner {when(d,T)}',keep=lambda w:dict(meal(w,dict(date=d.isoformat(),text=text)),id=d.isoformat()))
    m=said('trip')
    if not m:m=said('trip2');m=m if m and not VERB.match(m[1]) else said('trip3')
    if m and (d:=day_of(m[2],T)):return thing('trip',re.sub(r'(^|\s)\S',lambda a:a[0].upper(),m[1]) if m[1]==m[1].lower() and not m[1].startswith('the ') else m[1],dict(type='once',date=d.isoformat()))
    m=said('chore')
    if m and 1<count(m[2])<367:return thing('chore',m[1],often(count(m[2]),m[3]))
def read(h,text,now):
    """The answer to "plus.read": what it is, what will be kept, and what it would be if it were only a task."""
    t=words(text)
    if not t:return dict(kind='task',say='',plain='')
    a=understood(h,t,now.date());r=year.said(t,now,lambda d:clocktext(h.o,d,False));habit=r['repeat'] in ('daily','weekdays','weekly')
    if a:return dict(kind=a['kind'],say=a['say'],plain=r['say'])
    return dict(kind='habit' if habit else 'task',say=f"A habit: {soft(r['title'])}. {r['say']}" if habit else r['say'],plain=r['say'])
def plus_read(w,m):return read(w.h,m.get('text'),dt.datetime.now())
def plus_add(w,m):
    """Keep it. A task and a habit are only named here, without an id: the planner writes them the way it writes every task."""
    t=clean(m.get('text')) or bad('Write a few words first.');plain='plain' in m and yes(m['plain']);now=dt.datetime.now();a=None if plain else understood(w.h,t,now.date())
    if a:
        if not a['keep']:bad(a['say'])
        return dict(id=a['keep'](w)['id'],kind=a['kind'],page=a['page'],say=a['say'])
    r=read(w.h,t,now);p=year.said(t,now);kind='task' if plain else r['kind'];return dict(kind=kind,page='habits' if kind=='habit' else 'today' if not p['date'] or p['date']<=now.date().isoformat() else 'week',say=r['say'] if kind=='habit' else r['plain'],text=t,plain=plain)
DO={'home.new':home_new,'home.change':home_change,'home.done':home_done,'home.skip':home_skip,'home.remove':home_remove,'list.new':list_new,'list.add':list_add,'list.tick':list_tick,'list.drop':list_drop,'list.clear':list_clear,'list.remove':list_remove,
    'money.set':money_set,'spend.add':spend_add,'spend.change':spend_change,'spend.remove':spend_remove,'jar.new':jar_new,'jar.change':jar_change,'jar.put':jar_put,'jar.remove':jar_remove,
    'book.new':book_new,'book.change':book_change,'book.page':book_page,'book.begin':book_state('now'),'book.end':book_state('done'),'book.move':book_move,'book.remove':book_remove,'book.goal':book_goal,'week.meal':meal,'plus.read':plus_read,'plus.add':plus_add}
# For the notch. No amount goes out when somebody hides them or keeps the tracker to themselves.
def hidden(h):t=trackers.find(h,'money');return h.daybook.money.get('hide') is True or bool(t['private'])
def kept(h,what,**m):
    """One command from the notch, saved and shown."""
    out=act(Work(h),what,m);h.save();h.refresh();return out
def near(h,now=None,most=6):
    """The things at home, the nearest first. label: what one touch does, empty when it cannot be done here. done: it was done today, so a touch takes that back; it stays among the things of today."""
    T=(now or dt.datetime.now()).date();iso=T.isoformat();rows=view(h,'item');off=hidden(h);sign=unit(h);out=[]
    for a in things(h,T):
        r=rows.get(a['id']);done=bool(r and r['was'] and r['was']['on']==iso)
        if a['state']=='done' and not done:continue
        out.append(dict({k:a[k] for k in ('id','kind','name','note','say','state','in','dry','turn')},done=done,label=cap(DID.get(a['kind'],'')) if a['own'] else '',amount='' if off or not a['amount'] else cash(a['amount'],sign)))
    return sorted(out,key=lambda a:0 if a['done'] else a['in'])[:most]
def touch(h,id):
    """Do one, or take it back when it was done today. None when it is gone or cannot be done here."""
    a=isinstance(id,str) and view(h,'item').get(id)
    if not a or a['kind'] not in DID:return None
    on_=not (a['was'] and a['was']['on']==today().isoformat());return dict(on=on_,name=a['name'],say=kept(h,'home.done',id=id,**({} if on_ else dict(off=True)))['say'])
def jars(h):
    """The jars. full: 0 to 1."""
    T=today();off=hidden(h);return [dict(id=j['id'],name=j['name'],full=round(min(1,j['have']/j['goal']),3),say='' if off else ajar_(h,j,T)['say']) for j in view(h,'jar').values()] if h.daybook.money.get('on') is True else []
def left(h):
    """What is left for today, the next bill and the jars. None while money is off. hide: only the words, no amount."""
    if h.daybook.money.get('on') is not True:return None
    T=today();sign=unit(h);off=hidden(h);all_=bills(h,T);b=next((b for b in all_ if not b['paid'] and b['next']),None);now=number_of(h.daybook.days.get(T.isoformat()))
    return dict(hide=off,say='The amounts are hidden.' if off else told(today_left(h,T,all_),now,sign),spent='' if off else f'{cash(now,sign)} spent today' if now else 'Nothing spent today',bill=b and dict(id=b['id'],name=b['name'],say=b['say'],amount='' if off or not b['amount'] else cash(b['amount'],sign)),jars=jars(h))
def pay(h,text):
    """What was spent, from a few words: 240 lunch. ok says whether it was understood, say what to tell."""
    t=clean(text);t=re.sub(r'^(?:spent|paid)\s+','',t,flags=re.I);m=re.fullmatch(rf'{SUM}(?:\s+(?:(?:on|for|at)\s+)?(.+))?',t,re.I|re.A);a=m and (m[1],m[2] or '')
    if not a:m=re.fullmatch(rf'(.+?)\s+{SUM}',t,re.I|re.A);a=m and (m[2],m[1])
    try:return dict(ok=True,**kept(h,'spend.add',amount=float(a[0].replace(',','')),text=cap(a[1])) if a else bad('How much was it?'))
    except No as ex:return dict(ok=False,say=ex.say or 'How much was it?')
def reading(h):
    """The open book, or None. full: how far, 0 to 1."""
    b=now_(h);T=today()
    if b:a=volume(b,T,pace(h,T));return dict({k:a[k] for k in ('id','title','by','pages','at','hue','say')},full=round(b['at']/b['pages'],3) if b['pages'] else 0)
def turn(h,by):
    """So many pages more in the open book, or less. None when none is open."""
    b=now_(h);at=b and max(0,min(b['pages'] or 20000,b['at']+by));return kept(h,'book.page',id=b['id'],at=at) if b else None
# For the reminders
def calls(h,now):
    """Things that speak up now: it is their day or it has gone by, their minute has come, and somebody wants to be told. Birthdays among the tasks have their own reminder."""
    T=now.date();n=now.hour*60+now.minute;return [a for a in things(h,T) if a['own'] and a['remind'] and a['state']=='now' and n>=(540 if a['at'] is None else a['at'])] if any(a['remind'] for a in view(h,'item').values()) else []
