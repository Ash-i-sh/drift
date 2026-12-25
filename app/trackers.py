"""Everything somebody keeps an eye on: water, sleep, mood, habits, goals, a page for the day. One engine for all of it, and every sentence about it, for the tab and for the planner. No windows here.

What a day holds lies in the daybook, once: water, focus, rest and what was done where Drift has always had them, everything else under the name of its tracker.
Nothing written is never the same as 0. h is the Hub, of which only o, daybook, drink, tick and timer are used. Whoever changes something here saves afterwards, with h.save() and h.refresh()."""
from core import *
from year import span,number,things
import math,re,secrets,daybook,tasks
KINDS='count','hours','scale','yes','amount','since','dates','page'
OWN=KINDS[:6]              # What somebody may make for themselves.
READ='focus','rest'        # Drift counts these by itself, so nobody writes them.
MOST,KITES=24,8            # Trackers together, and goals. Habits that have a kite.
blank=dict(id='',name='',kind='count',thing='stone',goal=0,unit='',step=1,on=True,private=False,own=False,order=0,parts=[],since='')
FIRST={a[0]:{**blank,**dict(zip(('id','name','kind','thing','goal','unit','step','on','private'),a)),'order':n} for n,a in enumerate((
    ('water','Water','count','glass',8,'glasses',1,True),('sleep','Sleep','hours','clock',480,'',15,True),('mood','Mood','scale','lamp',5,'',1,True),('energy','Energy','scale','lamp',5,'',1,True),
    ('focus','Focus','count','hourglass',120,'min',5,True),('rest','Rest','count','hourglass',0,'min',1,True),('reading','Reading','count','book',20,'pages',5,False),('movement','Movement','count','boots',30,'min',10,False),
    ('medicine','Vitamins','yes','box',1,'',1,False),('money','Money','amount','jar',0,'',10,False),('without','Days without','since','tally',0,'',1,False),('cycle','Cycle','dates','disc',0,'',1,False,True),('journal','Journal','page','notebook',0,'',1,True)))}
MOOD='','Low','A bit low','Even','Good','Very good'
ENERGY='','Worn out','A bit tired','Steady','Lively','Full of energy'
MORE=dict(sleep='You slept longer',journal='You wrote more',water='You drank more',reading='You read more',movement='You moved more',focus='You focused longer',rest='You rested longer',mood='Your mood was brighter',energy='You had more energy',money='You spent more',medicine='You took more')
class Full(ValueError):
    """There is no room for one more."""
# Small rules
ODD=re.compile('[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069\ufeff\ud800-\udfff]')
def clean(text,most=200):
    """One line of plain text: without control characters and signs that turn the writing round."""
    if not isinstance(text,str):return ''
    if text.isascii() and text.isprintable() and '  ' not in text:return text.strip()[:most].strip()   # Most texts are fine as they are.
    return ' '.join(ODD.sub(' ',text).split())[:most].strip()
whole=lambda v,a,b:type(v) is int and a<=v<=b
real=lambda v:type(v) in (int,float) and -1e12<v<1e12
low=lambda text:text[:1].lower()+text[1:]
def even(v):v=round(v,2);return int(v) if v==int(v) else v
def ordinal(iso):return dt.date.fromisoformat(iso).toordinal()
def isoday(n):return dt.date.fromordinal(n).isoformat()
sign_=None
def currency():
    """The sign of the money of this computer."""
    global sign_
    if sign_ is None:
        try:
            from PySide6.QtCore import QLocale;sign_=clean(QLocale.system().currencySymbol(),16)
        except Exception:sign_=''
    return sign_
def money(v,unit=''):
    """240 with its sign. In India the thousands go in pairs. Letters stand behind the number."""
    text=f'{v:,.2f}';text=text[:-3] if text.endswith('.00') else text
    if unit=='\u20b9' and v>=100000:a,_,b=text.replace(',','').partition('.');text=re.sub(r'(?<=\d)(?=(?:\d\d)+$)',',',a[:-3])+','+a[-3:]+('.'+b if b else '')
    return f'{text} {unit}' if unit[-1:].isalpha() else unit+text
def one(unit):
    """glass, page, call: one of them."""
    return unit[:-2] if re.search('(?:ss|sh|ch|x)es$',unit) else unit[:-3]+'y' if unit.endswith('ies') and unit not in ('movies','cookies') else unit[:-1] if re.search('[^s]s$',unit) else unit
def clock(h,mins):o=h.o if h else dict(clock24=True,seconds=False);return clocktext(o,dt.datetime(2000,1,3)+dt.timedelta(minutes=mins),False)
def length(v,iso=''):
    """Minutes asleep. With the day it also is right when the clocks were changed in that night."""
    if not iso:return v[1]-v[0]
    day=dt.datetime.fromisoformat(iso);return max(0,round(((day+dt.timedelta(minutes=v[1])).timestamp()-(day+dt.timedelta(minutes=v[0])).timestamp())/60))
def day_of(d,today):
    """on Saturday, today, tomorrow, on 3 January."""
    n=(d-today).days;return {0:'today',1:'tomorrow'}.get(n) or 'on '+(tasks.days[d.weekday()] if 0<n<7 else f'{d.day} {tasks.months[d.month-1]}'+f' {d.year}'*(abs(n)>300))
# What there is to track
def isparts(v):return isinstance(v,list) and len(v)<=6 and all(isinstance(a,str) for a in v)
fine=dict(name=lambda v:bool(clean(v,40)),goal=lambda v:real(v) and 0<=v<=100000,unit=lambda v:isinstance(v,str),step=lambda v:real(v) and 0<v<=10000,on=lambda v:type(v) is bool,private=lambda v:type(v) is bool,parts=isparts,since=lambda v:v=='' or daybook.isdate(v),order=lambda v:whole(v,0,9999))
def index(h):
    """What was counted in the days so far, see Index."""
    book=h.daybook;book.index=book.index or Index();return book.index.read(book)
def listed(h):
    """All of them in their order: what Drift begins with, what somebody changed laid over it, and their own. What a later version adds appears by itself. To be read, not changed."""
    i=index(h);o=h.o;stamp=[*h.daybook.trackers],o.get('goal'),o.get('focusgoal');was=i.kept.get('listed')
    if was and was[0]==stamp:return was[1]
    out=[];mine={}
    for a in h.daybook.trackers:
        if daybook.ident(a.get('id')):mine.setdefault(a['id'],a)
    for id,a in [*FIRST.items(),*((id,{**blank,'id':id,'kind':a.get('kind'),'name':'Something of my own','own':True,'order':99}) for id,a in mine.items() if id not in FIRST and a.get('own') is True and a.get('kind') in OWN)]:
        t={**a,**{k:v for k,v in mine.get(id,{}).items() if k in fine and fine[k](v)}};kind=t['kind'];t['name']=clean(t['name'],40);t['parts']=[b for b in dict.fromkeys(clean(b,24) for b in t['parts']) if b];t['unit']=clean(t['unit'],16)
        if id=='water':t['goal']=o.get('goal',8)
        elif id=='focus':t['goal']=o.get('focusgoal',120)
        elif kind=='yes':t['goal']=len(t['parts']) or 1
        elif kind=='scale':t['goal']=5
        elif kind in ('count','hours'):t['goal']=int(t['goal'])
        else:t['goal']=0
        if kind!='amount':t['step']=max(1,int(t['step']))
        elif not t['unit']:t['unit']=currency()
        out.append(t)
    out.sort(key=lambda t:t['order']);i.kept['listed']=stamp,out;return out
def find(h,id):return next((t for t in listed(h) if t['id']==id),None)
def check(t,v):
    """Whether a day may hold this."""
    k=t['kind']
    if k=='hours':return isinstance(v,(list,tuple)) and len(v)==2 and whole(v[0],-720,1439) and whole(v[1],v[0]+10,min(1439,v[0]+1080))
    if k=='amount':return real(v) and 0<round(v,2)<=1e9
    return k in ('count','scale','yes','since','dates') and whole(v,1,dict(count=100000,scale=5,yes=2**(len(t['parts']) or 1)-1).get(k,1))
def held(h,t,iso,today):
    """What that day holds of a tracker, None when there is nothing."""
    id=t['id'];day=h.daybook.days.get(iso)
    if id=='water':return (h.o.get('water',0) if iso==today and h.o.get('date') in (None,'',today) else day['water'] if day else 0) or None
    if id=='focus':return int(max(day['focus'] if day else 0,daybook.amount(h.daybook.log.get(iso)))//60) or None
    if id=='rest':return int(day['rest']//60) or None if day else None
    if t['kind']=='page':return bool(day and (day['line'] or day.get('page'))) or None
    v=(day.get('track') or {}).get(id) if day else None
    if v is None:return None
    if t['kind']=='yes' and type(v) is int:v&=2**(len(t['parts']) or 1)-1   # One of the parts may be gone since then.
    return (list(v) if isinstance(v,list) else v) if check(t,v) else None
def value(h,id,iso):t=find(h,id);return held(h,t,iso,dt.date.today().isoformat()) if t else None
def put(h,id,iso,v):
    """How it should be on that day, None takes it away. Gives what it was. A value that makes no sense is a ValueError."""
    t=find(h,id);today=dt.date.today().isoformat()
    if not t or id in READ or t['kind']=='page' or not daybook.isdate(iso) or not '2000'<=iso<=today:raise ValueError(id)
    if v is not None:
        if not check(t,v):raise ValueError(v)
        v=[*v] if t['kind']=='hours' else even(v)
    old=held(h,t,iso,today)
    if id in ('money','reading'):import home;home.follow(h,id,iso,old,v)   # What was spent and the open book have the same number.
    if id!='water':h.daybook.write(iso,id,v)
    elif iso!=today:h.daybook.count(iso,water=v or 0)
    elif v!=old:h.drink((v or 0)-(old or 0))   # Drift's own way, with everything that belongs to it. It saves by itself.
    return old
def add(h,id,iso,by):
    """So much more, or less. Never below nothing. Gives what there is now."""
    t=find(h,id)
    if not t or t['kind'] not in ('count','amount') or not real(by) or not 0<abs(by)<=10000 or t['kind']=='count' and type(by) is not int:raise ValueError(by)
    new=even((value(h,id,iso) or 0)+by);put(h,id,iso,min(new,100000 if t['kind']=='count' else 1e9) if new>0 else None);return value(h,id,iso)
def fit(t,k,v):
    """A setting as it is kept, or a ValueError."""
    kind=t['kind']
    if k not in fine or not fine[k](v):raise ValueError(k)
    if k=='name':return clean(v,40)
    if k=='goal':
        a,b=dict(water=(1,24),focus=(5,600)).get(t['id'],(0,1080 if kind=='hours' else 100000))
        if kind not in ('count','hours') or not whole(v,a,b):raise ValueError(k)
    if k in ('unit','step') and (kind not in ('count','amount','hours')[:3 if k=='step' else 2] or k=='step' and kind!='amount' and type(v) is not int):raise ValueError(k)
    if k=='unit':return clean(v,16)
    if k=='step':return even(v) or .01
    if k=='parts':
        if kind!='yes':raise ValueError(k)
        return [a for a in dict.fromkeys(clean(a,24) for a in v) if a]
    if k=='since' and (kind!='since' or v and not '2000'<=v<=dt.date.today().isoformat()):raise ValueError(k)
    return v
def note(h,id,**new):
    """Write settings down. From the first change on the whole list is there, each with what is different from the beginning."""
    book=h.daybook;have={a.get('id') for a in book.trackers};book.trackers+=[dict(id=k) for k in FIRST if k not in have]
    for j,a in enumerate(book.trackers):
        if a.get('id')==id:
            a={**a,**new};book.trackers[j]={k:v for k,v in a.items() if k not in fine or id not in FIRST or v!=FIRST[id][k]};break
    book.turn+=1
def change(h,id,**new):
    """Other settings for one of them. Gives those that were there. Everything is looked at before anything is changed."""
    t=find(h,id)
    if not t or not new:raise ValueError(id)
    new={k:fit(t,k,v) for k,v in new.items()};old={k:t[k] for k in new};today=dt.date.today()
    if t['kind']=='since' and new.get('on') and not (new.get('since') or t['since'] or index(h).at.get(id)):old['since']=t['since'];new['since']=today.isoformat()   # It has to start somewhere.
    if 'parts' in new:   # What was taken stays with its name on every day, wherever that stands now. A new name in the place of one that is gone is the same thing, written another way.
        a,b=t['parts'],new['parts'];still=len(a)==len(b) or len(a)<len(b) and all(p==q or p not in b and q not in a for p,q in zip(a,b))   # Or there are only more at the end.
        place=[a.index(p) if p in a else j if still and j<len(a) and a[j] not in b else 99 for j,p in enumerate(b)]
        for iso in [k for k,d in h.daybook.days.items() if id in (d.get('track') or {})]:
            v=held(h,t,iso,today.isoformat());n=v and (1 if not b else 2**len(b)-1 if not a else sum(1<<j for j,k in enumerate(place) if v>>k&1))
            if n!=v:h.daybook.write(iso,id,n or None)
    if 'goal' in new and id in ('water','focus'):h.o['goal' if id=='water' else 'focusgoal']=new.pop('goal')
    if 'order' in new:
        ids=[a['id'] for a in listed(h) if a['id']!=id];ids.insert(new.pop('order'),id)
        for n,k in enumerate(ids):note(h,k,order=n)
    if new:note(h,id,**new)
    h.daybook.turn+=1;return old
def new(h,name,kind,**more):
    """Something of my own. Gives its id."""
    if kind not in OWN or not clean(name,40):raise ValueError(kind)
    have=listed(h);ids={t['id'] for t in have}
    if len(have)>=MOST:raise Full(f'{MOST} things are already here.')
    while (id:='t'+secrets.token_hex(4)[:7]) in ids:pass
    t={**blank,'id':id,'name':clean(name,40),'kind':kind,'own':True,'order':max(t['order'] for t in have)+1,**(dict(step=15) if kind=='hours' else dict(step=10,unit=currency()) if kind=='amount' else dict(since=dt.date.today().isoformat()) if kind=='since' else dict(goal=5) if kind=='scale' else {})}
    t.update({k:fit(t,k,v) for k,v in more.items() if k!='order'});note(h,'');h.daybook.trackers.append(t);h.daybook.turn+=1;return id
def remove(h,id):
    """Only their own ones. What was written down for the days stays there. Gives what it was."""
    j=next((j for j,a in enumerate(h.daybook.trackers) if a.get('id')==id and id not in FIRST),None)
    if j is None:raise ValueError(id)
    h.daybook.turn+=1;return h.daybook.trackers.pop(j)
# What all the days hold
class Index:
    """What the days hold of one thing, so that nobody has to look through ten years for thirteen days in a row. After a change only the days that changed are read again: a day that changes is a new one."""
    def __init__(s):s.was={};s.turn=None;s.seen=0;s.at={};s.first={};s.did={};s.planned={};s.runs={};s.said={};s.ticks_=0;s.kept={}   # at: the days that have something of a tracker. did: the days a habit was done on, and whether that was before five in the morning.
    def read(s,book):
        if s.turn!=(book.turn,len(book.days)):
            for iso in {*book.changes[s.seen:]}:
                if iso in book.days:s.look(iso,book.days[iso])
            if len(s.was)!=len(book.days):   # Somebody else has been at them.
                if s.was.keys()-book.days.keys():s.__init__()
                for iso,day in book.days.items():s.look(iso,day)
            s.seen=len(book.changes);s.turn=book.turn,len(book.days)
        return s
    def look(s,iso,day):
        old=s.was.get(iso)
        if old is not day:s.put(iso,old,day);s.was[iso]=day
    def holds(s,day):return {*(day.get('track') or ()),*(k for k,there in (('water',day['water']),('focus',day['focus']>=60),('rest',day['rest']>=60),('journal',day['line'] or day.get('page'))) if there)}
    def put(s,iso,old,new):
        n=ordinal(iso);a,b=s.holds(old) if old else set(),s.holds(new)
        for k in a-b:
            s.at[k].discard(n)
            if s.first[k]==n:s.first[k]=min(s.at[k],default=None)
        for k in b-a:
            s.at.setdefault(k,set()).add(n);f=s.first.get(k)
            if f is None or n<f:s.first[k]=n
        if s.did:
            a,b=(old['done'] if old else []),new['done'];gone=[c for c in a if c not in b];come=[c for c in b if c not in a]
            for c in gone:
                if c[0] in s.did:s.did[c[0]].pop(n,None);s.planned.pop(c[0],None)
            if gone or come:s.ticks_+=1;s.ticks(iso,come,s.did)
    def ticks(s,iso,done,into):
        n=0
        for a in done:
            d=into.get(a[0])
            if d is not None:n=n or ordinal(iso);d[n]=a[2]<daybook.midnight(iso)+daybook.EARLY;s.planned.pop(a[0],None)
    def watch(s,ids):
        """These are the habits from now on."""
        for k in [k for k in s.did if k not in ids]:del s.did[k];s.planned.pop(k,None);s.runs.pop(k,None);s.said.pop(k,None)
        more={k:{} for k in ids if k not in s.did}
        if more:
            for iso,day in s.was.items():s.ticks(iso,day['done'],more)
            s.did.update(more);s.ticks_+=1
    def done(s,id,on):
        """The planned days a habit was done for, and the first of them. on: the days of the week it asks for."""
        was=s.planned.get(id)
        if not was or was[0]!=on:d=credited(s.did[id],on);was=s.planned[id]=on,d,min(d,default=0)
        return was[1:]
    def run(s,id,on,k,late):
        """How many planned days in a row were done, up to that one. late: a day that is still open."""
        did,first=s.done(id,on);was=s.runs.get(id)
        if was and was[0] is did and was[1:3]==(k,late):return was[3]
        n=0;j=k
        while first and j>=first and (j in did or j==late or (j+6)%7 not in on):n+=j in did;j-=1
        s.runs[id]=did,k,late,n;return n
def credited(days,on):
    """After midnight something was done for the evening before. Between two planned days it was for the last one, when that was still open, else for the next. So does tasks.done()."""
    out={n for n,early in days.items() if not early and (n+6)%7 in on}
    for n in sorted(n for n,early in days.items() if early or (n+6)%7 not in on):
        k=n-1
        while (k+6)%7 not in on:k-=1
        if k in out:
            k=n
            while (k+6)%7 not in on:k+=1
        out.add(k)
    return out
def earliest(h,id):
    """The first day with a value, or nothing."""
    i=index(h);n=i.first.get(id);iso=isoday(n) if n else ''
    if id=='focus':
        log=h.daybook.log;was=i.kept.get('log')
        if not was or was[0]!=len(log):was=i.kept['log']=len(log),min((k for k,v in log.items() if daybook.amount(v)>=60 and daybook.isdate(k)),default='')
        iso=min(filter(None,(iso,was[1])),default='')
    return iso
# Words and pictures
def bits(v):return bin(v or 0).count('1')
def full(t,v,iso=''):
    """0 to 1 against the goal, None for what has none."""
    k=t['kind'];goal=t['goal']
    if not goal or k not in ('count','hours','scale','yes'):return None
    return round(min(1,(0 if v is None else bits(v) if k=='yes' else length(v,iso) if k=='hours' else v)/goal),3)
def bare(t,v,iso=''):
    """A value alone, as it stands under a day of the month: 6 h 20 min, 3 glasses, Good."""
    k=t['kind'];id=t['id'];n=len(t['parts'])
    if k=='hours':return span(length(v,iso))
    if k=='scale':return (MOOD if id=='mood' else ENERGY)[v] if id in ('mood','energy') else f'{v} of 5'
    if k=='yes':return f'{bits(v)} of {n}' if n>1 else 'Taken' if id=='medicine' else 'Done'
    if k=='amount':return money(v,t['unit'])
    if k=='count':return span(v) if t['unit']=='min' else f"{v:,} {one(t['unit']) if v==1 else t['unit']}".strip()
    return 'Started again' if k=='since' else 'Marked'
def say(t,v,h=None,iso=''):
    """The one line under the thing. iso: its day, when that is not today."""
    k=t['kind'];id=t['id'];today=dt.date.today();now=not iso or iso==today.isoformat();there=v is not None and v is not False
    if k=='page':
        if not there:return 'Nothing yet' if now else 'Nothing was written on this day.'
        page=((h.daybook.days.get(iso or today.isoformat()) or {}).get('page') or '') if h else '';return ('A line' if len(page)<200 else 'A page')+' today'*now
    if k=='since':
        points=starts(h,t,today) if h else [ordinal(t['since'])]*bool(t['since']);n=today.toordinal()-points[-1] if points else 0;return 'Since today' if not n else '1 day' if n==1 else f'{n:,} days'
    if k=='dates':
        n=day_n(h,t,today) if h else 0;return f'Day {n}' if n else 'Mark a first day'
    if not there:return {'hours':'Not written down yet','yes':'Not yet','amount':('Nothing spent' if id=='money' else 'Nothing')+' today'*now}.get(k,'Nothing yet')
    text=bare(t,v,iso)
    if k=='hours':return text+' asleep'*(id=='sleep')
    if k=='yes':n,all_=bits(v),len(t['parts']);word='taken' if id=='medicine' else 'done';return text if all_<2 else f'All {all_} {word}' if n==all_ else f'{n} of {all_} {word}'
    if k=='amount':return text+' spent'*(id=='money')+' today'*now
    if id in READ:return f'{text} of {id}'
    return f"{v:,} of {t['goal']:,} {one(t['unit']) if t['goal']==1 else t['unit']}".strip() if k=='count' and t['goal'] else text
def lamp(mood=None,energy=None):
    """Mood and energy are one lamp: Good, a bit tired."""
    a=[*([MOOD[mood]] if mood else ()),*([ENERGY[energy]] if energy else ())];return a[0]+(', '+low(a[1]) if len(a)>1 else '') if a else 'Nothing yet'
def detail(h,t,v,iso):
    """One more sentence of plain fact about a day, or nothing."""
    k=t['kind'];today=dt.date.today()
    if k=='hours' and v:return f"{'Slept ' if t['id']=='sleep' else ''}{clock(h,v[0])} to {clock(h,v[1])}."
    if k=='yes' and v and len(t['parts'])>1 and bits(v)<len(t['parts']):left=[p for j,p in enumerate(t['parts']) if not v>>j&1];return f"{tasks.joined(left)} {'is' if len(left)==1 else 'are'} still to come."
    if k=='amount':a=month_sum(h,t,iso);return f"{money(a,t['unit'])} this month." if a else ''
    if k=='since':
        p=starts(h,t,today);n=today.toordinal()
        if len(p)<2:return f'It began {day_of(dt.date.fromordinal(p[0]),today)}.' if p else ''
        most=max(b-a for a,b in zip(p,p[1:]+[n]));return f"The longest so far is {most:,} day{'s'*(most!=1)}."
    if k=='dates':
        p=first_days(h,t,today);g=[b-a for a,b in zip(p,p[1:])][-3:]
        return '' if not g else f'The last one was {g[0]} days long.' if len(g)<2 else f"The last {number(len(g))} were {min(g)}{f' to {max(g)}' if max(g)>min(g) else ''} days apart."
    return ''
def starts(h,t,today):
    """The days from which "days without" was counted, up to today."""
    n=today.toordinal();return sorted(a for a in {*index(h).at.get(t['id'],()),*([ordinal(t['since'])] if t['since'] else ())} if a<=n)
def first_days(h,t,today):
    """The first days of a cycle. Marks close together are one."""
    out=[];last=-99;n=today.toordinal()
    for a in sorted(index(h).at.get(t['id'],())):
        if a-last>7 and a<=n:out.append(a)
        last=a
    return out
def day_n(h,t,today):p=first_days(h,t,today);n=today.toordinal()-p[-1]+1 if p else 0;return n if n<=120 else 0
def month_sum(h,t,iso):
    """Everything spent in the month of that day, up to it."""
    return even(sum(held(h,t,f'{iso[:8]}{n:02}',iso) or 0 for n in range(1,int(iso[8:])+1)))
def shown(h,t,today,extra=True):
    """One tracker as the topic "life" has it."""
    iso=today.isoformat();v=held(h,t,iso,iso);out={**t,'now':v,'full':full(t,v,iso),'say':say(t,v,h,iso),'first':min(filter(None,(earliest(h,t['id']),t['since'])),default=''),'detail':detail(h,t,v,iso)}
    if t['kind']=='amount':out['month']=month_sum(h,t,iso)
    if t['id']=='focus' and (timer:=getattr(h,'timer',None)) and timer.until and timer.label=='Focus':out['say']=f'{max(1,math.ceil(timer.remaining()/60))} min left'
    return out
def stamp(h,now):
    """What everything here depends on, except the days themselves. Cheap, so it is looked at every time."""
    o=h.o;t=getattr(h,'timer',None);busy=bool(t and t.until and t.label=='Focus');book=h.daybook
    return book.turn,len(book.days),now.strftime('%y%j%H%M'),o.get('water'),o.get('date'),o.get('goal'),o.get('focusgoal'),o.get('clock24'),o.get('ampm'),int(daybook.amount(book.log.get(now.date().isoformat()))//60),math.ceil(t.remaining()/60) if busy else -1,repeating(h)
def repeating(h):return [(r[3].get('id'),r[0],r[1],r[2],r[3].get('last'),r[3]['repeat'],r[3].get('days'),r[3].get('plain')) for r in h.o['tasks'] if len(r)>3 and r[3].get('repeat')]
def kept(h,now,name,make):
    """Made once, until something changes."""
    i=index(h);mark=stamp(h,now);was=i.kept.get(name)
    if not was or was[0]!=mark:was=i.kept[name]=mark,make()
    return was[1]
def life(h,now):
    """The topic "life": every tracker as it stands today, the habits that have a kite, and how many of them are up. To be read, not changed."""
    def make():
        today=now.date();all_=habits(h,now);kites=all_[:KITES];out=[sum(a['done'] for a in kites),sum(a['due'] for a in kites)];rows=[shown(h,t,today) for t in listed(h)];by={a['id']:a for a in rows};there=lambda k:by[k]['now'] if by[k]['on'] else None
        return dict(date=today.isoformat(),list=rows,habits=kites,more=len(all_)-len(kites),out=out,say=fleet(*out,len(kites),len(all_)-len(kites)),lamp=lamp(there('mood'),there('energy')))
    return kept(h,now,'life',make)
# Habits
ASK=dict(daily=(0,1,2,3,4,5,6),weekdays=(0,1,2,3,4))
def ishabit(row):
    """Something that repeats by the day or by the week, unless somebody keeps it as a task."""
    return not row[2] and len(row)>3 and row[3].get('repeat') in ('daily','weekdays','weekly') and not row[3].get('plain')
def fleet(up,due,kites,more=0):
    """How many kites are up."""
    if not kites:return ''
    if not due:text='All kites rest today.' if kites>1 else 'The kite rests today.'
    elif due==1:text='The kite is up.' if up else 'One kite is waiting for wind.'
    else:text=f"{'Both' if due==2 else 'All '+number(due)} kites are up." if up==due else f'None of {number(due)} kites is up yet.' if not up else f"{number(up,True)} of {number(due)} kites {'is' if up==1 else 'are'} up."
    return text+(f" {number(more,True)} more {'is' if more==1 else 'are'} in your tasks." if more else '')
def habits(h,now):
    """All of them in the order of the list, the first eight have kites. row: planned days in a row, seen: how many of the last ones. To be read, not changed."""
    i=index(h);mark=i.ticks_,now.strftime('%y%j%H%M'),repeating(h);was=i.kept.get('habits')
    if not was or was[0]!=mark:out=every(h,now);was=i.kept['habits']=(i.ticks_,*mark[1:]),out   # Somebody looked for the first time, so it may count another way now.
    return was[1]
def every(h,now):
    rows=[r for r in h.o['tasks'] if ishabit(r)];ids=[tasks.ident(r) for r in rows];i=index(h);i.watch(ids);today=now.date();n=today.toordinal();out=[]
    for r,id in zip(rows,ids):
        x=tasks.info(r)
        if not x['repeat']:continue   # Every week, but on no day.
        on=ASK.get(x['repeat']) or tuple(x['days']);daily=len(on)==7;ticked=tasks.ticked(r,now);next=dt.date.fromtimestamp(r[1]) if r[1] else today;due=ticked or next<=today;did,first=i.done(id,on);mark=n,r[0],r[1],ticked,x['doneAt'];was=i.said.get(id)
        if was and was[0] is did and was[1]==mark:out.append(was[2]);continue
        mine=ticked and next>today;late=next.toordinal() if not ticked and next<=today else 0   # After midnight a tick is one for the evening before. late: still open, so it is not counted yet, neither way.
        run=int(mine)+i.run(id,on,n-1,late);seen=int(mine);most=28 if daily else 12;b=int(mine);k=n-1
        while first and k>=first and b<most:
            if (k+6)%7 in on and k!=late:b+=1;seen+=k in did
            k-=1
        unit='days' if daily else 'times';row=f'{run} {unit} in a row' if run>1 else '';part=(f'{seen} of the last {b} {unit}' if b>3 else ('Once','Twice','Three times')[seen-1]+' so far') if seen else ''
        old=bool(did) and first<n;words=(row or part or 'Begins today' if old else 'Begins today') if due else ('Next ' if old else 'Begins ')+day_of(next,today)
        both=[words]+[a for a in ((part,) if row and seen<b else ()) if due]+[a for a in (row or part,) if a and old and not due]
        out.append(dict(id=id,text=clean(r[0]),done=ticked,doneAt=int(x['doneAt']) if ticked else 0,due=due,next='' if due else next.isoformat(),row=run,seen=[seen,b],say=words,tip=f"{clean(r[0]).rstrip('.')}. "+(', '.join(both) if due else '. '.join(both))+'.'));i.said[id]=did,mark,out[-1]
    return out
# The nearest things
def lines(h,now):
    """At most two for year.lines(extra=...): what is a hand away from being done. Never about something private."""
    o=h.o;mins=now.hour*60+now.minute;a,b=int(o.get('start',8)),int(o.get('end',22));end=b*60 if b>a else 1440;today=now.date();iso=today.isoformat();by={t['id']:t for t in listed(h)};out=[];there=lambda k:by[k]['on'] and not by[k]['private']
    if there('sleep') and a*60<=mins<720 and held(h,by['sleep'],iso,iso) is None:
        last=max(index(h).at.get('sleep') or (0,))
        if not last or today.toordinal()-last<=14:out.append(dict(kind='track',id='sleep',title='Sleep: not written down yet',sub='Two hands to set',score=44 if last else 24,do=dict(label='Set it',act='page',page='health',id='sleep')))   # Somebody who never does this is not asked first every morning.
    if there('water') and 900<=mins<end:
        have=held(h,by['water'],iso,iso) or 0;goal=by['water']['goal']
        if 1<=goal-have<=3:out.append(dict(kind='track',id='water',title=f"{goal-have} glass{'es'*(goal-have>1)} to go",sub=f'{have} of {goal} so far',score=40,do=dict(label='One glass',act='track.add',id='water',by=1)))
    if mins>=1080:
        left=[a for a in life(h,now)['habits'] if a['due'] and not a['done']]
        if 1<=len(left)<=2:out.append(dict(kind='track',id=left[0]['id'],title=left[0]['text'],sub='The last kite on the ground' if len(left)<2 else 'Two kites are still on the ground',score=42,do=dict(label='Done',act='tick',id=left[0]['id'])))
    return sorted(out,key=lambda a:-a['score'])[:2]
# A month and a year of one thing
def month(h,id,iso):
    """The answer to "life.month": 30 days up to that one, and what can be said about them."""
    t=find(h,id)
    if not t:raise ValueError(id)
    end=ordinal(iso);first=end-29;today=dt.date.today();now=today.isoformat();isos=[isoday(first+j) for j in range(30)];kind=t['kind'];v=[held(h,t,a,now) for a in isos];last='the last 30 days' if iso==now else 'these 30 days'
    if kind=='page':
        pages=[(h.daybook.days.get(a) or {}).get('page') or '' for a in isos];v=[None if a is None else 2 if len(p)>=200 else 1 for a,p in zip(v,pages)];days=[a and a/2 for a in v];words=[a and ('A line','A page')[a-1] for a in v]
    elif kind=='since':
        p=starts(h,t,today);far=[next((n-a for a in reversed(p) if a<=n),None) for n in range(first,end+1)];most=max([1]+[a for a in far if a]);days=[None if a is None else round(a/most,3) for a in far];words=[None if a is None else 'Started again' if not a and b else f"{a:,} day{'s'*(a!=1)}" if a else 'The first day' for a,b in zip(far,v)]
        return dict(id=id,**{'from':isos[0]},days=days,words=words,say=detail(h,t,None,iso),count=f"{far[-1]:,} day{'s'*(far[-1]!=1)}." if far[-1] else 'Since today.' if far[-1]==0 else '',usual='')
    else:
        num=[None if a is None else length(a,b) if kind=='hours' else bits(a) if kind=='yes' else a for a,b in zip(v,isos)];top=t['goal'] or max([1]+[a for a in num if a]);days=[None if a is None else round(min(1,a/top),3) for a in num];words=[None if a is None else bare(t,a,b) for a,b in zip(v,isos)];v=num
    n=sum(a is not None for a in v);count=f"{number(n,True)} of {last} {'has' if n==1 else 'have'} something." if n else f'Nothing in {last}.'
    if kind=='dates':return dict(id=id,**{'from':isos[0]},days=days,words=words,say=detail(h,t,None,iso),count=count,usual='')
    usual=commonly(t,v,isos);return dict(id=id,**{'from':isos[0]},days=days,words=words,say='It takes a few more days to say something.' if n<5 else sides(t,v,first) or (usual and usual+'.'),count=count,usual=usual if n>=5 else '')
def sides(t,v,first):
    """Whether weekends are different, when that can be told."""
    a,b=([x for j,x in enumerate(v) if x is not None and ((first+j+6)%7>4)==end] for end in (True,False))
    if len(a)+len(b)<12 or min(len(a),len(b))<3:return ''
    p,q=sum(a)/len(a),sum(b)/len(b)
    if max(p,q)<1.1*min(p,q):return ''
    return f"{MORE.get(t['id']) or t['name']+': more'} on {'weekends' if p>q else 'weekdays'}."
def commonly(t,v,isos):
    """What is usual, without a point at the end."""
    a=sorted(x for x in v if x is not None);kind=t['kind']
    if not a:return ''
    mid=a[len(a)//2];lo,hi=a[0],a[-1]
    if kind=='hours':
        mid=round(mid/5)*5;most=sum(abs(x-mid)<=45 for x in a)*2>len(a);night='night' if t['id']=='sleep' else 'day';return f'{span(mid)} on most {night}s' if most else f'Between {span(round(lo/5)*5)} and {span(round(hi/5)*5)} a {night}'
    if kind=='page':return ''
    if kind=='scale':
        most=max(set(a),key=a.count);return f'{bare(t,most)} on most days' if a.count(most)*2>len(a) else f'Between {low(bare(t,lo))} and {low(bare(t,hi))}'
    if kind=='yes':
        n=len(t['parts'])
        if n>1:return f'All {n} on most days' if a.count(n)*2>len(a) else f'Between {lo} and {hi} of {n} a day' if lo<hi else f'{lo} of {n} on most days'
        d=dt.date.fromisoformat(next(b for x,b in zip(reversed(v),reversed(isos)) if x is not None));return f'The last time was {tasks.days[d.weekday()]} {d.day} {tasks.months[d.month-1]}'
    if kind=='amount':return f"Between {money(lo,t['unit'])} and {money(hi,t['unit'])} a day" if lo<hi else f"{money(lo,t['unit'])} a day"
    return f"{'' if lo==hi else 'Between '}{(span(lo) if t['unit']=='min' else f'{lo:,}')+' and ' if lo<hi else ''}{bare(t,hi)} a day"
def year(h,id,y):
    """A number from 0 to 100 for each day of a year. id: a tracker, "habits" for the part of them that was done, or nothing for the light of the day."""
    book=h.daybook
    if not id:return book.lights(y)
    a=ordinal(f'{y}-01-01');n=ordinal(f'{y+1}-01-01')-a;today=dt.date.today();iso=today.isoformat()
    if id=='habits':
        rows=[r for r in h.o['tasks'] if ishabit(r)];ids=[tasks.ident(r) for r in rows];i=index(h);i.watch(ids);have=[0]*n;all_=[0]*n;end=min(n,today.toordinal()-a+1)
        for r,k in zip(rows,ids):
            on=ASK.get(r[3]['repeat']) or tuple(r[3]['days'])
            if not on:continue
            did,first=i.done(k,on)
            for d in range(max(a,first),a+end) if first else ():
                if (d+6)%7 in on:all_[d-a]+=1;have[d-a]+=d in did
        return [round(100*b/c) if c else 0 for b,c in zip(have,all_)]
    t=find(h,id)
    if not t:raise ValueError(id)
    if t['kind']=='since':
        p=starts(h,t,today);out=[0]*n
        for s,e in zip(p,p[1:]+[today.toordinal()+1]):
            for d in range(max(s,a),min(e,a+n)):out[d-a]=d-s+1
        most=max(out) or 1;return [round(100*v/most) for v in out]
    days=index(h).at.get(id,());out=[0]*n;num={}
    for d in {*(d for d in days if a<=d<a+n),*([today.toordinal()] if today.year==y else ()),*((ordinal(k) for k in book.log if k[:4]==str(y) and daybook.isdate(k)) if id=='focus' else ())}:
        k=isoday(d);v=held(h,t,k,iso)
        if v is not None:num[d-a]=length(v,k) if t['kind']=='hours' else bits(v) if t['kind']=='yes' else (2 if len(book.days[k].get('page') or '')>=200 else 1) if t['kind']=='page' else v
    top=2 if t['kind']=='page' else t['goal'] or max(num.values(),default=1)
    for d,v in num.items():out[d]=max(6,min(100,round(100*v/top)))
    return out
# Goals
def steps(goal):a=goal.get('steps');return [s for s in a if isinstance(s,dict) and isinstance(s.get('id'),str) and s['id'] and clean(s.get('text'),120)] if isinstance(a,list) else []
def goal(h,id):return next((g for g in h.daybook.goals if g.get('id')==id),None) if id else None
def goals(h):
    """The topic "goals"."""
    out=[];today=dt.date.today();there={r[3].get('id') for r in h.o['tasks'] if len(r)>3}-{''};when=[]
    for g in h.daybook.goals:
        name=clean(g.get('name'),80)
        if not name or not daybook.ident(g.get('id')):continue
        a=[dict(id=s['id'],text=clean(s['text'],120),done=int(s['done']) if daybook.number(s.get('done')) else int(bool(s.get('done'))),task=s['task'] if isinstance(s.get('task'),str) and s['task'] in there else '') for s in steps(g)];n=sum(bool(s['done']) for s in a);date=g['date'] if daybook.isdate(g.get('date')) else '';d=dt.date.fromisoformat(date) if date else None;next_=next((s for s in a if not s['done']),None)
        by=f"{'By' if d>=today else 'The date was'} {d.day} {tasks.months[d.month-1]}"+f' {d.year}'*(abs((d-today).days)>300) if d else ''
        if d and d>=today and not (a and n==len(a)):when.append(d)
        out.append(dict(id=g['id'],name=name,date=date,made=g['made'] if daybook.isdate(g.get('made')) else '',steps=a,done=n,say='Nothing yet' if not n else 'Every step is done' if n==len(a) else f'{n} of {len(a)} steps',next=next_['id'] if next_ else '',by=by,then=f"Next: {low(next_['text']) if next_['text'][1:2].islower() else next_['text']}" if next_ else '',sailed=g['sailed'] if a and n==len(a) and daybook.isdate(g.get('sailed')) else ''))
    if not out:text='Every step you take lets the balloon rise. Name a goal, and its first step.'
    else:
        text=f"{number(len(out),True)} goal{'s'*(len(out)>1)}.";d=min(when,default=None)
        if d:text+=f" The next date is {d.day} {tasks.months[d.month-1]}"+f' {d.year}'*((d-today).days>300)+'.'
    return dict(list=out,say=text)
def goal_line(h):
    """The first goal with a date that is still to come and steps, the way year.lines() wants it, or None."""
    today=dt.date.today().isoformat()
    for g in h.daybook.goals:
        a=steps(g)
        if a and daybook.isdate(g.get('date')) and g['date']>=today and clean(g.get('name'),80):made=g.get('made');return dict(name=clean(g['name'],80),start=made if daybook.isdate(made) and made<=today else today,end=g['date'],target=len(a),done=sum(bool(s.get('done')) for s in a))
def set_goal(h,new):
    """A new goal, or other words, another date and other steps for one. A step keeps its tick and its task as long as it is in the list. Gives the id."""
    book=h.daybook;id=new.get('id');old=goal(h,id);name=clean(new.get('name') if 'name' in new else (old or {}).get('name'),80);date=new.get('date',(old or {}).get('date',''));rows=new.get('steps',None if old is None else steps(old))
    if id and not old:raise LookupError(id)
    if not name or date!='' and not daybook.isdate(date) or rows is not None and (not isinstance(rows,(list,tuple)) or len(rows)>40 or not all(isinstance(a,dict) and isinstance(a.get('text'),str) for a in rows)):raise ValueError(name)
    if not old and len(book.goals)>=MOST:raise Full(f'{MOST} goals are already here.')
    have={s.get('id'):s for s in steps(old or {})};used=set();out=[]
    for a in rows or ():
        text=clean(a['text'],120);was=have.get(a.get('id')) if a.get('id') not in used else None
        if not text:continue
        k=was['id'] if was else next(k for k in iter(lambda:'s'+secrets.token_hex(3),'') if k not in have and k not in used);used.add(k);out.append({**dict(done=0,task=''),**(was or {}),'id':k,'text':text})
    if old:book.goals[book.goals.index(old)]={**old,'name':name,'date':date,'steps':out}
    else:
        while goal(h,id:='g'+secrets.token_hex(4)):pass
        book.goals.append(dict(id=id,name=name,date=date,made=dt.date.today().isoformat(),steps=out))
    book.turn+=1;return id
def lay(h,g,ids,**new):
    """Other fields for some steps of a goal."""
    b=h.daybook;b.goals[b.goals.index(g)]={**g,'steps':[{**s,**new} if isinstance(s,dict) and s.get('id') in ids else s for s in g['steps']]};b.turn+=1
def step(h,id,step,done):
    """A step is done, or not any more, together with its task. Gives how it was."""
    find_=lambda:(lambda g:(g,next((s for s in steps(g) if s.get('id')==step),None) if g and step else None))(goal(h,id));g,s=find_()
    if not s:raise LookupError(id)
    old=bool(s.get('done'));row=tasks.find(h.o['tasks'],s.get('task') or '')
    if row and tasks.ticked(row,dt.datetime.now())!=done:h.tick(s['task'],done);g,s=find_()   # That comes back here through by_task.
    if bool(s.get('done'))!=done:lay(h,g,{step},done=int(time.time()) if done else 0)
    return old
def sail(h,id,on):
    """A goal with all its steps done flies away over the hills, or comes back. The day is kept, for the picture of the year."""
    g=goal(h,id);a=steps(g or {})
    if not g:raise LookupError(id)
    if on and not (a and all(s.get('done') for s in a)):raise ValueError(id)
    h.daybook.goals[h.daybook.goals.index(g)]={**g,'sailed':dt.date.today().isoformat() if on else ''};h.daybook.turn+=1
def drop_goal(h,id):
    """Its tasks stay. Gives what it was."""
    g=goal(h,id)
    if not g:raise LookupError(id)
    h.daybook.goals.remove(g);h.daybook.turn+=1;return g
def by_task(h,task,on):
    """A task was ticked, or not any more: so is the step it was made for. True when there is one."""
    hit=False
    for g in h.daybook.goals[:]:
        ids={s['id'] for s in steps(g) if task and s.get('task')==task and s.get('id') and bool(s.get('done'))!=bool(on)}
        if ids:lay(h,g,ids,done=int(time.time()) if on else 0);hit=True
    return hit
# The journal
def facts(h,iso,now):
    """What is known of a day, ready to be read."""
    today=now.date().isoformat();book=h.daybook;by={t['id']:t for t in listed(h)};out=[];v=held(h,by['sleep'],iso,today) if by['sleep']['on'] else None
    if v:out.append('Slept '+span(length(v,iso)))
    done=(book.days.get(iso) or {}).get('done') or ()
    if iso==today:
        a=life(h,now)
        if a['out'][1]:out.append(a['say'].split('. ')[0].rstrip('.'))
        ids={b['id'] for b in habits(h,now)};n=sum(d[0] not in ids for d in done)
    else:n=len(done)
    if n:out.append(things(n,True)+' done')
    for k in ('focus','water'):
        v=held(h,by[k],iso,today)
        if v and by[k]['on']:out.append(say(by[k],v,h,iso))
    return out
def latest(i,id,n,most):
    """The last days up to that one with something of a tracker."""
    at=i.at.get(id) or ();out=[]
    for a in range(n,(i.first.get(id) or n+1)-1,-1):
        if a in at:
            out.append(isoday(a))
            if len(out)==most:break
    return out
def journal(h,now,iso=''):
    """The topic "journal", or the answer to "journal.read" for another day."""
    today=now.date().isoformat();day=h.daybook.days.get(iso or today) or {};out=dict(date=iso or today,text=day.get('page') or '',line=day.get('line') or '',facts=facts(h,iso or today,now))
    if not iso:n=now.date().toordinal();out['days']=latest(index(h),'journal',n,60)
    return out
