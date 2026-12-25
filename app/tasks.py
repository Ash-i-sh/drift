"""Tasks: what a typed sentence means, repeats and deadlines, and when a reminder shows. No windows here.
A task is a row [text, due, done, more], as in earlier versions, with everything new in the last part."""
from core import *
import re,calendar,math,secrets
from operator import itemgetter
days=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
months=['January','February','March','April','May','June','July','August','September','October','November','December']
repeats=['','daily','weekdays','weekly','monthly','yearly']
# mins is how long it takes, spot a place in a day that never rings, wait the day it comes back to the list, doneAt the second of the tick. plain: it repeats and is no habit, only a task.
blank=dict(repeat='',days=[],day=1,month=1,at=None,deadline=False,lead=0,nag=True,seen=0,snooze=0,streak=0,last='',was=None,id='',mins=30,spot=None,wait='',goal='',doneAt=0,plain=False)
kinds=[(k,(int,float) if isinstance(v,(int,float)) else type(v)) for k,v in blank.items() if v is not None]
stamp=lambda d:d.timestamp()
midnight=lambda d:d.replace(hour=0,minute=0,second=0,microsecond=0)
when=lambda day,at:dt.datetime.combine(day,dt.time(at//60,at%60))
def isdate(v):
    try:return isinstance(v,str) and dt.date.fromisoformat(v).isoformat()==v
    except ValueError:return False
take=itemgetter(*blank);sure={};most=4000   # sure: the parts that were looked over, with what stood in them then. most: so many of them, see mark_ids().
def info(row):
    """The new part of a task. Added to tasks from before, repaired when it makes no sense. The same one is asked for hundreds of times, so it is only looked over again when something in it is different."""
    x=row[3] if len(row)==4 else None;was=sure.get(id(x))
    if was and was[0] is x and x.keys()>=blank.keys() and take(x)==was[1]:return x
    x=row[3] if len(row)>3 and isinstance(row[3],dict) else {}
    del row[3:];row.append(x)
    for k in blank:
        if k not in x:x[k]=json.loads(json.dumps(blank[k]))
    for k,kind in kinds:
        if not isinstance(x[k],kind):x[k]=json.loads(json.dumps(blank[k]))
    if x['repeat'] not in repeats:x['repeat']=''
    if x['days']:x['days']=sorted({d for d in x['days'] if d in range(7)})
    if x['repeat']=='weekly' and not x['days']:x['repeat']=''
    if not isinstance(x['at'],int) or not 0<=x['at']<1440:x['at']=None
    x['day']=int(x['day']) if 1<=x['day']<=31 else 1;x['month']=int(x['month']) if 1<=x['month']<=12 else 1
    if not (isinstance(x['was'],list) and len(x['was'])==3):x['was']=None
    x['mins']=round(min(480,max(5,x['mins'])));spot=x['spot'];key=x['id']
    if spot is not None:x['spot']=[*spot] if isinstance(spot,(list,tuple)) and len(spot)==2 and isdate(spot[0]) and type(spot[1]) is int and 0<=spot[1]<1440 else None
    if x['wait'] and not isdate(x['wait']):x['wait']=''
    if key and not (key.isalnum() and key.isascii() and len(key)<=40):x['id']=''
    if not 0<x['doneAt']<1e11:x['doneAt']=0
    if len(sure)>most:sure.clear()
    sure[id(x)]=x,tuple(v[:] if type(v) is list else v for v in take(x));return x
# The same task everywhere: in the notch, in the planner and in the log of the days.
def ident(row):x=info(row);x['id']=x['id'] or secrets.token_hex(5);return x['id']
def mark_ids(rows):
    """Every row gets an id, and the second of two with the same id a new one. True when something changed."""
    global most
    seen=set();new=False;most=2*len(rows)+4000   # Room for all of them. With less, each one would be looked over again every second.
    for row in rows:
        x=info(row)
        if not x['id'] or x['id'] in seen:x['id']=secrets.token_hex(5);new=True
        seen.add(x['id'])
    return new
def find(rows,key):return next((a for a in rows if key and info(a)['id']==key),None)
def length(row):return info(row)['mins']
# Reading a sentence
DAY=r'(?:mon(?:day)?|tue(?:s|sday)?|wed(?:nesday)?|thu(?:rs?|rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)s?'
DAYS=rf'{DAY}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+|\s*&\s*){DAY})*'
MONTH=r'(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)'
NTH=r'(\d{1,2})(?:st|nd|rd|th)?'
BY=r'(?:(by|before|until|due(?:\s+(?:by|on))?|deadline)\s+)?'
PART=dict(morning=540,afternoon=840,evening=1080,night=1260)
def daynumber(text):return next(j for j,a in enumerate(days) if text.lower().startswith(a[:3].lower()))
def comingday(j,now):return now.date()+dt.timedelta(days=(j-now.weekday()-1)%7+1)
def coming(day,month,year,now):
    """The next such day. For 29 February that can take some years, and the 31st of June never comes."""
    for y in [int(year)] if year else range(now.year,now.year+9):
        try:d=dt.date(y,month,day)
        except ValueError:continue
        if year or d>=now.date():return d
def hour(h,m,half,guess=False):
    h,m=int(h),int(m or 0)
    if m>59 or h>23 or half and not 1<=h<=12:return None
    if half:h=h%12+12*(half.lower()=='pm')
    elif guess:
        if not h:return None
        h+=12*(h<7)   # "At 5" is in the afternoon.
    return h*60+m
def half(h,m,part):
    """An hour without am or pm, in the part of the day that was named. True with it when that is after midnight."""
    if part=='morning' or part!='night' and h==12:return h*60+m,False
    if part=='night' and (h==12 or h<5):return h%12*60+m,True
    return (h%12+12)*60+m,False
def clocktime(m,now):
    # A point is only a clock with "at" or am and pm around it. Otherwise it is a price or a version.
    if m[2] and '.' in m[0] and not (m[1] or m[4] or re.search(r'(?:^|\s)at\s|@',m[0],re.I)):return None
    at=hour(m[2],m[3],m[4]) if m[2] else hour(m[5],0,m[6]) if m[5] else hour(m[7],0,'',True) if m[7] else 720
    if at is None:return None
    out=dict(at=at,**(dict(deadline=True) if m[1] else {}));h=int(m[2] or m[7] or 0)
    if 1<=h<=12 and not m[4]:out['loose']=h,int(m[3] or 0)
    if m[8] or m[9]:out['part']=(m[8] or m[9]).lower()
    return out
def soon(m,now):
    n,u=int(m[1]),m[2].lower();t=now+(dt.timedelta(minutes=n) if u[0]=='m' else dt.timedelta(hours=n) if u[0]=='h' else dt.timedelta(days=n*(7 if u[0]=='w' else 1)))
    return dict(date=t.date().isoformat(),**(dict(at=t.hour*60+t.minute) if u[0] in 'mh' else {}))
def onday(d,m):return d and dict(date=d.isoformat(),**(dict(deadline=True) if m[1] else {}))
def weekday(m,now):return dict(onday(comingday(daynumber(m[2]),now),m),vague=True,**named(m[3]))   # vague: it is no certain day of the month.
def stillopen(now,low):
    """A time today that is still to come: the usual one, or the next full hour, or the last minute."""
    n=now.hour*60+now.minute;t=max(low,((n+29)//60+1)*60);return t if t<1440 else 1410 if n<1400 else 1439
def today(m,now,low=1080,part=''):return dict(date=now.date().isoformat(),soft=stillopen(now,low),**(dict(part=part) if part else {}),**(dict(deadline=True) if m[1] else {}))
def named(part):return dict(at=PART[part.lower()],part=part.lower()) if part else {}
number=lambda text:next(j+1 for j,a in enumerate(months) if text.lower().startswith(a[:3].lower()))
rules=[('at',BY+r'(?:at\s+|@\s*)?(?:(\d{1,2})[:.](\d\d)\s*(am|pm)?|(\d{1,2})\s*(am|pm)|at\s+(\d{1,2})|(?:at\s+)?noon)(?:\s+(?:in\s+the\s+(morning|afternoon|evening)|at\s+(night)))?',clocktime),
    ('all',r'in\s+(\d{1,3})\s*(minutes?|mins?|hours?|hrs?|h|days?|weeks?)',soon),
    ('repeat',r'(?:(?:every|each)\s+(?:single\s+)?day|daily)',lambda m,now:dict(repeat='daily')),
    ('repeat',r'(?:every|each)\s+(morning|afternoon|evening|night)',lambda m,now:dict(repeat='daily',**named(m[1]))),
    ('repeat',r'(?:(?:every|each)\s+(?:weekday|working\s+day|workday)|(?:on\s+)?weekdays)',lambda m,now:dict(repeat='weekdays')),
    ('repeat',r'(?:(?:every|each)\s+weekend|(?:on\s+)?weekends)',lambda m,now:dict(repeat='weekly',days=[5,6])),
    ('repeat',rf'(?:(?:every|each)\s+(?:week\s+(?:on\s+)?)?|weekly\s+(?:on\s+)?)({DAYS})(?:\s+(morning|afternoon|evening|night))?',lambda m,now:dict(repeat='weekly',days=sorted({daynumber(a) for a in re.findall(DAY,m[1],re.I)}),**named(m[2]))),
    ('repeat',r'(?:(?:every|each)\s+week|weekly)',lambda m,now:dict(repeat='weekly',days=[now.weekday()],open=True)),
    ('repeat',rf'(?:(?:every|each)\s+month|monthly)\s+on\s+the\s+(?:{NTH}|last(?:\s+day)?)',lambda m,now:dict(repeat='monthly',day=int(m[1] or 31)) if 1<=int(m[1] or 31)<=31 else None),
    ('repeat',rf'(?:on\s+)?the\s+(?:{NTH}|last(?:\s+day)?)\s+of\s+(?:every|each|the)\s+month',lambda m,now:dict(repeat='monthly',day=int(m[1] or 31)) if 1<=int(m[1] or 31)<=31 else None),
    ('repeat',r'(?:(?:every|each)\s+month|monthly)',lambda m,now:dict(repeat='monthly',day=now.day,open=True)),
    ('date',BY+r'tomorrow(?:\s+(morning|afternoon|evening|night))?',lambda m,now:dict(onday(now.date()+dt.timedelta(days=1),m),**named(m[2]))),
    ('date',BY+r'(?:(tonight)|this\s+evening)',lambda m,now:today(m,now,1200,'night' if m[2] else 'evening')),
    ('date',BY+r'today',today),
    ('date',BY+rf'(?:(?:on|next|this)\s+)({DAY})(?:\s+(morning|afternoon|evening|night))?',weekday),
    ('date',rf'(by|before|until|due|deadline)\s+({DAY})(?:\s+(morning|afternoon|evening|night))?',weekday),
    ('date',BY+rf'(?:on\s+)?(?:the\s+)?{NTH}\s+(?:of\s+)?({MONTH})(?:\s+(\d{{4}}))?',lambda m,now:onday(coming(int(m[2]),number(m[3]),m[4],now),m)),
    ('date',BY+rf'(?:on\s+)?({MONTH})\s+{NTH}(?:,?\s+(\d{{4}}))?',lambda m,now:onday(coming(int(m[3]),number(m[2]),m[4],now),m)),
    ('bare',rf'()({DAY})(?:\s+(morning|afternoon|evening|night))?',weekday)]
YEAR,ON,IN=r'(?:(?:every|each)\s+year|yearly|annually)',rf'(?:on\s+)?(?:the\s+)?{NTH}\s+(?:of\s+)?({MONTH})',rf'(?:on\s+)?(?:the\s+)?({MONTH})\s+{NTH}'
def birthday(m,day,month):
    day,month=int(day),number(month)
    return dict(repeat='yearly',day=day,month=month,**(dict(deadline=True) if m[1] else {})) if 1<=day<=calendar.monthrange(2024,month)[1] else None
yearly=[('repeat',rf'(?:{YEAR}|every|each)\s+{BY}{ON}',lambda m,now:birthday(m,m[2],m[3])),('repeat',rf'(?:{YEAR}|every|each)\s+{BY}{IN}',lambda m,now:birthday(m,m[3],m[2])),
    ('repeat',rf'{BY}{ON},?\s+{YEAR}',lambda m,now:birthday(m,m[2],m[3])),('repeat',rf'{BY}{IN},?\s+{YEAR}',lambda m,now:birthday(m,m[3],m[2])),
    ('repeat',YEAR,lambda m,now:dict(repeat='yearly',day=now.day,month=now.month))]
rules,yearly=([(kind,re.compile(rf'(?:^|[\s,]+){pattern}$',re.I),re.compile(rf'{pattern}(?:[\s,:]+|$)',re.I),fn) for kind,pattern,fn in a] for a in (rules,yearly))
loose=re.compile(r'(?:^|\s)(?:and|or|at|on|by|to|from|until|till|the|of|every|each|other|in|-)$',re.I)
def puzzled(text,years=False):
    """The words for a repeat Drift does not know, like every other week. They must not be taken for a different one."""
    m=re.search(rf'\b(?:every|each)\s+{rf"(?!{ON})" if years else ""}(?:other|second|third|few|\d+|hour{"" if years else "|year"})\b(?:\s+\w+)?|\b(?:hourly|biweekly|fortnightly{"" if years else "|yearly"})\b',text,re.I);return m[0] if m else ''
def read(text,now=None,years=False):
    """The plan in a sentence like "Gym every monday at 7am", or None when it has no day or time. With years also "Party every 14 july", for a window that can show that."""
    now=now or dt.datetime.now();rest=' '.join(text.split());got={};found=set();front=False
    if puzzled(rest,years):return None
    for _ in range(6):
        for kind,back,ahead,fn in yearly+rules if years else rules:
            slot='date' if kind in ('bare','all') else kind
            if slot in found or kind=='bare' and 'at' not in found:continue
            hit=None
            for side,m in (('end',back.search(rest)),('start',ahead.match(rest) if kind!='bare' else None)):
                if not m:continue
                left=(rest[:m.start()] if side=='end' else rest[m.end():]).strip(' ,;:')
                if not left or side=='end' and loose.search(left):continue
                part=fn(m,now)
                if not part and slot!='at':return None   # A day that does not exist. With only the time beside it, it would ring on a wrong one.
                if part and not (kind=='all' and 'at' in found and 'at' in part):hit=side,left,part;break
            if not hit:continue
            side,rest,part=hit;front|=side=='start'
            for k,v in part.items():
                if k=='at' and 'at' in got and kind!='at':continue
                got[k]=v
            # A part of the day only gives a usual hour. The real one may still follow.
            found|={slot}|({'at'} if 'at' in part and 'part' not in part else set());break
        else:break
    if not found:return None
    soft=got.pop('soft',None);loosely=got.pop('loose',None);part=got.pop('part','');vague=got.pop('vague',False);open_=got.pop('open',False)
    after=False
    if loosely and part:got['at'],after=half(*loosely,part)
    elif part=='night':after=got.get('at',999)<300
    if after:   # The night goes on past midnight, into the next day. Unless this is that night already.
        if got.get('date') and not (got['date']==now.date().isoformat() and now.hour<5 and got['at']>now.hour*60+now.minute):got['date']=(dt.date.fromisoformat(got['date'])+dt.timedelta(days=1)).isoformat()
        if got.get('days'):got['days']=sorted((a+1)%7 for a in got['days'])
    if soft and 'at' not in got:got['at']=soft
    if got.get('repeat'):
        date=got.pop('date','')
        if date:   # The day beside a repeat that names none of its own.
            d=dt.date.fromisoformat(date)
            if got['repeat']=='yearly':got.update(day=d.day,month=d.month)
            elif open_ and got['repeat']=='weekly':got['days']=[d.weekday()]
            elif open_ and not vague:got['day']=d.day
    return dict(text=rest[:1].upper()+rest[1:] if front else rest,**got)
# Plans and dates
def following(x,after):
    """The next date of a repeat, later than the given moment."""
    at=540 if x['at'] is None else x['at'];d=after.date()
    if x['repeat'] in ('monthly','yearly'):
        every=x['repeat']=='yearly';y,m=d.year,x['month'] if every else d.month
        while True:
            t=when(dt.date(y,m,min(x['day'],calendar.monthrange(y,m)[1])),at)
            if t>after:return t
            y,m=(y+1,m) if every else (y+1,1) if m==12 else (y,m+1)
    on={'daily':range(7),'weekdays':range(5)}.get(x['repeat'],x['days'])
    for j in range(9):
        t=when(d+dt.timedelta(days=j),at)
        if t.weekday() in on and t>after:return t
def first(plan,now):
    if plan.get('repeat'):return stamp(following({**blank,**plan},now))
    at,date=plan.get('at'),plan.get('date')
    if not date and at is None:return 0
    if at is None:at=1080 if plan.get('deadline') else 540
    t=when(dt.date.fromisoformat(date) if date else now.date(),at)
    if not date and t<=now:t+=dt.timedelta(days=1)
    return stamp(t)
def plan(row):
    """The task as the task window shows it."""
    x=info(row);t=dt.datetime.fromtimestamp(row[1]) if row[1] and not x['repeat'] else None
    return dict(text=row[0],repeat=x['repeat'],days=x['days'][:],day=x['day'],month=x['month'],at=t.hour*60+t.minute if t else x['at'] if x['repeat'] else None,date=t.date().isoformat() if t else '',deadline=x['deadline'],lead=x['lead'],nag=x['nag'],plain=bool(x['plain']))
def make(plan,now=None):
    now=now or dt.datetime.now();row=[plan['text'],0,False];x=info(row)
    change(row,plan,now,True);return row
def change(row,new,now=None,fresh=False):
    """Edit in place. The dates and the count in a row stay unless the days or the time changed, and with a new time it is open again. The place in the day, the length and the id always stay."""
    now=now or dt.datetime.now();x=info(row);old=plan(row);new={**dict(repeat='',days=[],day=1,month=x['month'],at=None,date='',deadline=False,nag=True,plain=old['plain']),**new}
    new.setdefault('lead',60 if new['deadline'] else 0);row[0]=new['text']
    moved=fresh or any(old[k]!=new[k] for k in ('repeat','days','day','at','date',*['month'][:new['repeat']=='yearly']))
    for k in ('repeat','days','day','month','deadline','lead','nag','plain'):x[k]=new[k]
    x['at']=(540 if new['at'] is None else new['at']) if new['repeat'] else None
    if moved:row[1]=first(new,now);x.update(seen=stamp(now),snooze=0,streak=0,was=None,last='',doneAt=0);row[2]=False
    ident(row)
def ticked(row,now):
    """Done, for a repeating task only on the day it was done. Done after midnight counts for the evening before, so in the morning the new day is still to come."""
    x=info(row);return bool(row[2]) or x['last']==now.date().isoformat() and (not x['repeat'] or row[1]>=stamp(midnight(now)+dt.timedelta(days=1)) or now.hour<5 and row[1]>stamp(now))
def done(row,now):
    """Tick, or take the tick back. A repeating task goes on to its next date."""
    x=info(row);today=now.date().isoformat();x['snooze']=0
    if not x['repeat']:row[2]=not row[2];x['last']=today if row[2] else '';x['doneAt']=int(stamp(now)) if row[2] else 0
    elif ticked(row,now) and x['was']:row[1],x['streak'],x['last']=x['was'];x['was']=None;x['doneAt']=0
    else:
        x['was']=[row[1],x['streak'],x['last'] if x['last']!=today else ''];x['streak']+=1;x['last']=today;x['doneAt']=int(stamp(now))
        row[1]=stamp(following(x,max(now,dt.datetime.fromtimestamp(row[1]))))
def skip(row,now):
    x=info(row);x['snooze']=0
    if x['repeat']:row[1]=stamp(following(x,max(now,dt.datetime.fromtimestamp(row[1]))))
def move(row,to,now):x=info(row);row[1]=to;x.update(seen=stamp(now),snooze=0)
def better(now):
    """The next half hour that leaves some time."""
    t=now+dt.timedelta(minutes=30);t=t.replace(second=0,microsecond=0)+dt.timedelta(minutes=(1 if t.second or t.microsecond else 0));return stamp(t+dt.timedelta(minutes=-t.minute%30))
def roll(row,now):
    """A repeat nobody did is late until its next day begins, at five in the morning. Then it moves on, so missed days never pile up."""
    if row[2]:return False   # Done for good, so there may be thousands of these.
    x=info(row);moved=False
    while x['repeat'] and row[1]:
        due=dt.datetime.fromtimestamp(row[1]);new=following(x,due)
        if now<max(due+dt.timedelta(hours=3),min(new,midnight(new)+dt.timedelta(hours=5))):break
        row[1]=stamp(new);x.update(streak=0,snooze=0,was=None);moved=True
    return moved
def zoned(o):
    """What repeats is meant by its day and hour, not by a moment, so it keeps both when the computer has gone to another time zone. A single date stays the moment it was, as before."""
    old=o.get('zone');new=o['zone']=round(dt.datetime.now().astimezone().utcoffset().total_seconds())
    if type(old) is not int or old==new:return
    for row in o['tasks']:
        x=info(row);at=540 if x['at'] is None else x['at']
        here=lambda t:stamp(when((dt.datetime(1970,1,1)+dt.timedelta(seconds=t+old-60*at+43200)).date(),at))   # The day it had there. Counted from its hour half a day is left on both sides, so summer time moves nothing.
        if x['repeat'] and row[1]:
            try:row[1]=here(row[1]);x['was']=x['was'] and [here(x['was'][0]),*x['was'][1:]]
            except (ValueError,OverflowError,OSError,TypeError):pass
# Reminding
def mark(row,n):
    """The last moment up to now at which this task speaks up."""
    x=info(row);due=row[1];lead=x['lead']*60;out=[due]
    if lead:out.append(due-lead)
    if x['deadline']:
        if lead>600:out.append(due-600)
        for back in range(4):
            m=stamp(when((dt.datetime.fromtimestamp(due)-dt.timedelta(days=back)).date(),540))
            if m<due-max(lead,600):out.append(m)
    if x['nag'] and n>due:
        out+=[due+60*m for m in (10,30,60,120,240)];m=stamp(when(dt.datetime.fromtimestamp(n).date(),540))
        if m>due+14400:out.append(m)
    return max((m for m in out if m<=n),default=0)
def wants(row,now):
    if row[2] or not row[1]:return False
    x=info(row);n=stamp(now)
    return n>=x['snooze'] if x['snooze'] else mark(row,n)>x['seen']
def shown(row,now):info(row).update(seen=stamp(now),snooze=0)
def later(row,now):
    """Ten minutes, or an hour when there is still plenty of time. Never past the moment it is due."""
    n=stamp(now);to=n+(600 if row[1]-n<=3600 else 3600);info(row).update(seen=n,snooze=min(to,row[1]) if row[1]>n else to)
# Words
def dayname(t,now,cap=False):
    n=(t.date()-now.date()).days;text={0:'today',1:'tomorrow',-1:'yesterday'}.get(n) or (days[t.weekday()] if abs(n)<7 else f'{t.day} {months[t.month-1]}')
    return text[0].upper()+text[1:] if cap else text
def joined(names):return names[0] if len(names)<2 else ', '.join(names[:-1])+' and '+names[-1]
def nth(n):return f"{n}{'th' if 10<n<20 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}"
def rhythm(x,brief=False):
    if x['repeat']=='daily':return 'Every day'
    if x['repeat']=='weekdays':return 'Weekdays' if brief else 'Every weekday'
    if x['repeat']=='monthly':return ('Monthly, on the ' if brief else 'Every month on the ')+(nth(x['day']) if x['day']<31 else 'last day')
    if x['repeat']=='yearly':return ('Yearly, on ' if brief else 'Every year on ')+f"{min(x['day'],calendar.monthrange(2024,x['month'])[1])} {months[x['month']-1]}"
    names=[days[d] for d in x['days']];return joined([a[:3] for a in names]) if brief and len(names)>1 else 'Every '+joined(names)
def say(row,now,clock):
    """The whole plan in a sentence, so nobody has to guess what was understood."""
    x=info(row)
    if not row[1]:return 'No date, no reminder.'
    t=dt.datetime.fromtimestamp(row[1]);near=(t.date()-now.date()).days in (0,1);date=dayname(t,now) if near else f'{days[t.weekday()]}, {t.day} {months[t.month-1]}'
    if x['repeat']:return f"{rhythm(x)}{', to be finished by' if x['deadline'] else ' at'} {clock(t)}. Next: {date}."
    if t<=now:return 'That time has already passed.'
    if x['deadline']:return f'To be finished {date} by {clock(t)}.' if near else f'To be finished by {date} at {clock(t)}.'
    return f'{date[0].upper()+date[1:]} at {clock(t)}.'
def left(row,now,clock):
    """How much time is left, and how urgent that is."""
    if not row[1] or row[2]:return '',''
    x=info(row);t=dt.datetime.fromtimestamp(row[1]);s=row[1]-stamp(now);n=(t.date()-now.date()).days
    if -60<s<=0:return 'Now','soon'   # It is due this very minute.
    if s<=0:
        s=-s;return (f'{max(1,int(s//60))} min late' if s<3600 else f'{int(s//3600)} h late' if s<86400 else f"{int(s//86400)} day{'s' if s>=172800 else ''} late"),'late'
    if s<=3600:return (f'{math.ceil(s/60)} min left' if x['deadline'] else f'In {math.ceil(s/60)} min'),'soon'
    return (clock(t),'today') if not n else (dayname(t,now,True) if n<7 else f'In {n} days','far')
def countdown(row,now,clock):
    s=row[1]-stamp(now);return (f'{int(s//60)}:{int(s%60):02} left','soon') if 0<s<600 and info(row)['deadline'] else left(row,now,clock)
def line(row,now,clock):
    x=info(row)
    if not row[1]:return ''
    t=dt.datetime.fromtimestamp(row[1]);at=clock(t)
    if stamp(now)-row[1]>=60 and not row[2]:return f'Was due at {at}' if t.date()==now.date() else f'Was due {dayname(t,now)}, {at}'
    if x['repeat']:
        unit={'daily':'days','weekdays':'weekdays','monthly':'months','yearly':'years'}.get(x['repeat'],'weeks' if len(x['days'])==1 else 'times')
        return rhythm(x,True)+(f"  ·  {x['streak']} {unit} in a row" if x['streak']>1 else '')
    return f"{'Deadline' if x['deadline'] else 'Reminder'} {dayname(t,now)}, {at}"
def order(rows,now):
    """Late first, then by date, then without one, and what is done at the end."""
    group=lambda a:3 if a[2] else 2 if ticked(a,now) else 0 if a[1] else 1
    return sorted(range(len(rows)),key=lambda j:(group(rows[j]),rows[j][1] if group(rows[j])==0 else 0))
def for_today(rows,now):
    """What is open for today, as places in the list: by its time, then by due date, then in the order it has. What was put off to a later day is left out."""
    end=midnight(now)+dt.timedelta(days=1);today=now.date().isoformat();out=[]
    for j,row in enumerate(rows):
        x=info(row);due=row[1];day,at=x['spot'] or ('',0)
        if ticked(row,now) or max(x['wait'],day)>today:continue
        if day==today:out.append((0,stamp(when(now.date(),at)),j))
        elif not due:out.append((2,0,j))
        elif due<stamp(end):out.append((0,due,j))
        elif x['deadline'] and not x['repeat'] and due<stamp(end+dt.timedelta(days=30)):out.append((1,due,j))   # Work for today, although it may take longer.
    return [j for *_,j in sorted(out)]
def tally(rows,now):
    """Done today, and how many there are for today."""
    end=stamp(midnight(now)+dt.timedelta(days=1));today=now.date().isoformat();n=sum(info(a)['last']==today and ticked(a,now) for a in rows)
    return n,n+sum(bool(a[1]) and a[1]<end and not ticked(a,now) for a in rows)
