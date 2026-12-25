"""The year tab and the planner: every rule and every sentence they share. No windows here, and nothing is kept.

Everything is passed in. Rows are Drift's own tasks and meetings, moments are what the clock on the wall shows. Places in a
day go out as minutes since midnight. clock turns a moment into words the way the user set it, without one it has 24 hours."""
from core import *
import re,math,calendar,hashlib,tasks,skyclock
TITLE,SUB=46,60   # Letters. The tab has no room for more.
D=dt.timedelta;clock24=lambda t:t.strftime('%H:%M')
NUMBERS='no one two three four five six seven eight nine ten eleven twelve'.split()
# Words
def span(mins):h,m=divmod(int(mins),60);return f'{m} min' if not h else f'{h} h {m} min' if m else f'{h} h'
def number(n,cap=False):text=NUMBERS[n] if n<len(NUMBERS) else str(n);return text[0].upper()+text[1:] if cap else text
def things(n,cap=False):return number(n,cap)+(' thing' if n==1 else ' things')
def cut(text,most):
    """Shorter, at the end of a word."""
    text=' '.join(str(text).split())
    if len(text)<=most:return text
    part=text[:most-1];whole=part if text[most-1]==' ' else part.rsplit(' ',1)[0];return (whole if len(whole)>most*.55 else part).rstrip(' ,;:.-')+'…'
def fill(head,name,tail='',most=SUB):return head+cut(name,most-len(head)-len(tail))+tail
def dated(v):return v.date() if isinstance(v,dt.datetime) else v if isinstance(v,dt.date) else dt.date.fromisoformat(v)
def short(d):return f'{tasks.days[d.weekday()][:3]} {d.day} {tasks.months[d.month-1][:3]}'
def away(d,today):n=(d-today).days;return {0:'Today',1:'Tomorrow'}.get(n) or f'{short(d)}, in {n} days'
def name(today=None):
    """What the tab is called."""
    return str((today or dt.date.today()).year)
def left(now):n=(dt.date(now.year,12,31)-dated(now)).days;return f'{n} days left' if n>1 else '1 day left' if n else 'The last day'
def greeting(now):
    h=now.hour;return 'Good night' if h<4 or h>=21 else 'Good morning' if h<12 else 'Good afternoon' if h<17 else 'Good evening'
def key(meet):
    """The name of a meeting between Drift and the planner, the same as in meet.py."""
    return meet.get('key') or 'm:'+hashlib.sha256(f"{round(meet['start'])}|{meet['title']}".encode('utf8','replace')).hexdigest()[:10]
# A day that settles
def settle(now_min,fixed,loose,end,grid=5):
    """Where the planned things stand by now. fixed: (start, end), these never move. loose: dicts with id, at and mins.
    What is under way stays, and so does a plan that still holds. The rest takes the first free time from now on. Gives {id: start} and the ids that no longer fit."""
    up=lambda t:-(-t//grid)*grid;busy=[(a[0],a[1]) for a in fixed];place={};out=[];rest=[]
    def free(s,mins):
        for b,e in sorted(busy):
            if s<e and s+mins>b:s=up(e)
        return s
    def put(a,s):place[a['id']]=s;busy.append((s,s+a['mins']))
    for a in sorted(loose,key=lambda a:a['at']):
        if a['at']<=now_min<a['at']+a['mins'] and free(a['at'],a['mins'])==a['at']:put(a,a['at'])
        else:rest.append(a)
    for a in rest:
        s=free(a['at'] if a['at']>=now_min else max(a['at'],up(now_min)),a['mins'])
        if s>a['at'] and s+a['mins']>end:out.append(a['id'])
        else:put(a,s)
    return place,out
def fits(at,mins,fixed):
    """What to say while something is held over the day. free: minutes from there to the next fixed thing, at most to midnight."""
    room=0 if any(a[0]<=at<a[1] for a in fixed) else min([a[0] for a in fixed if a[0]>at]+[1440])-at;ok=room>=mins
    return dict(ok=ok,say=f'{span(mins)}. It fits here.' if ok else f"Needs {span(mins)}, {'nothing' if room<=0 else room if room<60 and mins<60 else span(room)} free.",free=max(0,room))
class Today:
    """One day: what has a fixed time, what is open, and where the planned things stand by now."""
    def __init__(self,now,rows,meets,hours):
        for r in rows:tasks.ident(r)   # From here on every row is whole, and its last part can be read directly.
        self.now,self.date=now,now.date();self.n=now.hour*60+now.minute;self.stamp=now.timestamp();a,b=(int(h)*60 for h in hours);self.night=a>=b   # Somebody who works past midnight.
        self.begin,self.end=(0,1440) if self.night else (a,b);self.first,self.last=max(0,self.begin-60),min(1440,self.end+60)
        self.awake=self.n>=a-60 or self.n<b if self.night else self.first<=self.n<self.end
        self.close=tasks.midnight(now)+D(minutes=b+1440*(self.night and self.n>=b))   # The end of the active hours.
        self.evening=not self.night and (self.n>=b-min(120,(b-a)//2) or self.n<240)
        self.alive=[r for r in rows if not tasks.ticked(r,now) and r[3]['wait']<=self.date.isoformat()];self.open=[rows[j] for j in tasks.for_today(rows,now)]
        self.done=sum(r[3]['last']==self.date.isoformat() and tasks.ticked(r,now) for r in rows)   # Things done today.
        self.meets=[(max(0,s),min(1440,max(s+5,e)),m) for m in sorted(meets,key=lambda m:m['start']) for s,e in [(self.at(m['start']),self.at(m['end']))] if s<1440 and max(s+5,e)>0]
        self.fixed=[a[:2] for a in self.meets];self.typed={};loose=[]
        for r in self.open:
            x=r[3];k=x['id'];at=self.at(r[1]) if r[1] else -1
            if x['spot'] and x['spot'][0]==self.date.isoformat():loose.append(dict(id=k,at=x['spot'][1],mins=x['mins']))
            elif 0<=at<1440:
                self.typed[k]=at
                if not x['deadline']:self.fixed.append((at,at+x['mins']))   # It rings at that time, so it stays there.
        self.planned={a['id']:a['at'] for a in loose};self.place,self.out=settle(self.n,self.fixed,loose,self.end)
    def at(self,stamp):t=dt.datetime.fromtimestamp(stamp);return (t.date()-self.date).days*1440+t.hour*60+t.minute
    def clock(self,mins,clock):return clock(tasks.midnight(self.now)+D(minutes=mins))
# The three lines
class Line:
    """One line of the tab. do is what its button does, or None. uses holds what it tells about, so two lines never tell the same."""
    def __init__(self,score,kind,title,sub='',do=None,uses=(),id=''):self.score,self.kind,self.title,self.sub,self.do,self.uses,self.id=score,kind,cut(title,TITLE),cut(sub,SUB),do,set(uses),id
    @property
    def key(self):return f'{self.kind}:{self.title}'
    @property
    def about(self):
        """Its subjects. Free time with a task to start is about work as well."""
        return ('work',) if self.kind in ('meeting','task','deadline') else ('now',)+('work',)*bool(self.id) if self.kind in ('now','rest','evening') else ('air',) if self.kind in ('sky','rain') else (self.kind,)
    def data(self):return dict(kind=self.kind,title=self.title,sub=self.sub,do=self.do,id=self.id)
def button(label,act,**more):return dict(label=label,act=act,**more)
def begin(r):return button('Start','focus.start',id=r[3]['id'],mins=min(180,r[3]['mins']))   # The timer runs three hours at most.
def breathe(label,session,seconds):return button(label,'rest.begin',session=session,seconds=seconds)
def person(b):return (dated(b['date']),b['name'],b.get('id','')) if isinstance(b,dict) else (dated(b[0]),b[1],b[2] if len(b)>2 else '')
def again(d,today):
    """The next time a day of the year comes round."""
    for y in (today.year,today.year+1):
        try:t=d.replace(year=y)
        except ValueError:t=dt.date(y,2,28)
        if t>=today:return t
def overdue(stamp,now,clock,brief=False):
    """was due at 12:00, was due yesterday at 18:00, was due 8 December. Brief leaves out the time of another day."""
    t=dt.datetime.fromtimestamp(stamp);n=(t.date()-now.date()).days;return 'was due '+(f'at {clock(t)}' if not n else tasks.dayname(t,now)+(f' at {clock(t)}' if n>-7 and not brief else ''))
def whenline(r,x,now,clock,plan):
    """The second line of a task with a time."""
    t=dt.datetime.fromtimestamp(r[1]);a=(r[1]-now.timestamp())/60;n=(t.date()-now.date()).days;at=clock(t);day=tasks.dayname(t,now,not x['deadline'])
    if a<=0:return 'W'+overdue(r[1],now,clock)[1:]
    if x['deadline']:return (f'Due at {at}, {math.ceil(a)} min left' if a<=60 else f'Due {day} at {at}' if n<7 else f'Due {day}, in {n} days')+(f", planned for {'today at '*(n>0)}{plan}" if plan else '')
    return f'At {at}, in {math.ceil(a)} min' if a<=60 else f'{day} at {at}' if n<7 else f'{day}, in {n} days'
def turns(day,place):
    """Sunrise (up), golden light, sunset (down) and dusk (dark) of a date, to the minute, or None. place: latitude, longitude and, for another clock than the one of this computer, its zone."""
    return {k:t and (t.replace(tzinfo=None)+D(seconds=30)).replace(second=0,microsecond=0) for k,t in skyclock.times(day,*place[:2],*place[2:3]).items()}
def showers(now,sky):
    """The next rain or snow in a forecast: from, until, what. None when the next three hours stay dry."""
    n=now.timestamp();what=lambda h:'Snow' if h['snow']>=.1 else 'Rain' if h['rain']>=.2 else '';hours=[h for h in sky if h['t']+3600>n]
    j=next((j for j,h in enumerate(hours) if what(h)),None)
    if j is None or hours[j]['t']-n>10800:return None
    e=next((h['t'] for h in hours[j:] if not what(h)),hours[-1]['t']+3600);return dt.datetime.fromtimestamp(hours[j]['t']),dt.datetime.fromtimestamp(e),what(hours[j])
def lines(now,rows=(),meets=(),days=(),births=(),goal=None,place=None,rain=None,focus=0,hours=(8,22),seen=(),clock=None,sky=None,extra=()):
    """Everything worth saying at this moment, the best first.
    rows, meets: Drift's tasks and meetings. days: what holidays() gives. births: (date, name) or dicts, any year. goal: one of the daybook's. place: see turns.
    rain: (from, until), or sky: the hours of the forecast. focus: minutes of work without a pause. hours: the active hours.
    seen: the keys of lines that stood there all day, and 'rest' once a pause was offered twice today. extra: what trackers.lines() found, glasses and kites."""
    out=[];clock=clock or clock24;T=dt.datetime.fromtimestamp;d=Today(now,rows,meets,hours);n=d.stamp;today=d.date;hour=d.n/60
    def add(*a,**k):out.append(Line(*a,**k))
    days=[a if isinstance(a,dict) else dict(date=a[0],name=a[1],sure=a[2]) for a in days];births=[person(b) for b in births]+[person(b) for b in days if b.get('kind')=='birthday']
    ordered=sorted((m for m in meets),key=lambda m:m['start']);running=[m for m in ordered if m['start']<=n<m['end']];live=running[-1] if running else None;ahead=[m for m in ordered if m['start']>n]
    rings=[(r[1],r[0],('t',r[3]['id'])) for r in d.alive if r[1]>n and not r[3]['deadline']];coming=sorted([(m['start'],m['title'],('m',key(m))) for m in ahead]+rings)
    gap=(min([a[0] for a in coming[:1]]+[d.close.timestamp()])-n)/60;before=coming[0] if coming and coming[0][0]<=d.close.timestamp() else None
    urgent=lambda r:bool(r[1]) and r[1]<=(dt.datetime.combine(today+D(1),dt.time(12))).timestamp();work=d.awake and not live;late_day=d.evening and d.awake
    # Meetings.
    for m in ahead[:4]:
        a=(m['start']-n)/60;t=T(m['start']);day=(t.date()-today).days
        s=100 if a<=10 else (58 if live else 86) if a<=60 else 66 if a<=180 else 42-a/60 if not day else (56 if hour>=18 else 34) if day==1 else 12
        add(s,'meeting',m['title'],f'In {math.ceil(a)} min, at {clock(t)}' if a<=60 else f"{clock(t)} to {clock(T(m['end']))}" if not day and m['end']-m['start']>=60 else f'{tasks.dayname(t,now,True)} at {clock(t)}',button('Join','meeting.join',key=key(m)) if m.get('link') and a<=15 else None,[('m',key(m))])
    if live:
        e=T(live['end']);until=f'Until {clock(e)}';uses=[('m',key(live))];after=next((a for a in coming if a[0]>=live['end'] or a[2][0]=='m'),None)
        if e.date()!=today:sub=until
        elif not after or T(after[0]).date()!=today:sub=until+', then nothing more today'
        elif after[0]<live['end']+600:sub=fill(until+', then ',after[1]) if after[0]>=live['end'] else fill(until+'. ',after[1],f' starts at {clock(T(after[0]))}.');uses.append(after[2])
        else:sub=until+f', then free until {clock(T(after[0]))}'
        add(96 if n-live['start']<=600 else 62,'meeting',live['title'],sub,button('Join','meeting.join',key=key(live)) if live.get('link') else None,uses)
    # Tasks with a time, and tasks with a place in this day.
    for r in d.alive:
        x=r[3];k=x['id'];at=d.place.get(k);plan=at if at is not None and at>d.n else None;s=0;start=False
        if r[1]:
            a=(r[1]-n)/60;day=(T(r[1]).date()-today).days
            if a<=0:s=93 if a>-60 else max(46,90-5*int(-a//1440))
            elif x['deadline']:s=95 if a<=60 else (80 if a<=180 else 76) if not day else (70 if hour>=17 else 60) if day==1 else 46-day if day<=7 else 24 if day<=30 else 0
            else:s=88 if a<=10 else 72 if a<=60 else 52-a/60 if not day else (44 if hour>=18 else 26) if day==1 else 10 if day<=7 else 0
            if x['repeat'] and x['streak']>=3 and hour>=19 and a>0 and not day:s=max(s,68)
            sub=whenline(r,x,now,clock,d.clock(plan,clock) if plan is not None else '');start=x['deadline'] and work and plan is None and day<=1 and (-60<a<=60 or x['mins']<=gap-5) and (not late_day or urgent(r))
        if plan is not None and not (r[1] and (x['deadline'] or r[1]<=n)):
            a=plan-d.n;start=False;s=max(s,50-a/60 if live or a>60 else 74 if a<=10 else 64);was=d.planned[k];sub=f'Planned for {d.clock(plan,clock)}' if plan==was else f'Moved on from {d.clock(was,clock)} to {d.clock(plan,clock)}'
        elif plan is not None:s=max(s,50-(plan-d.n)/60)
        if s:add(s,'deadline' if x['deadline'] else 'task',r[0],sub,begin(r) if start else None,[('t',k)],k)
    # The free time from now on, and the one thing that fits into it.
    if work:
        def worth(j):
            """The lower, the sooner. None: not for now."""
            r=d.open[j];x=r[3];at=d.place.get(r[3]['id'])
            if at is not None and at<=d.n+5:return 0,at
            if r[1] and r[1]<=n:return None if r[1]>n-3600 or at is not None else (1,r[1])   # Within the hour it has a line of its own.
            if r[1]:return None if not x['deadline'] else (2 if (T(r[1]).date()-today).days<=7 else 4,r[1])
            return None if at is not None else (3,j)
        some=sorted((worth(j),j) for j in range(len(d.open)) if worth(j));good=[(w[0],d.open[j]) for w,j in some if not w[0] or d.open[j][3]['mins']<=gap-5];uses=[before[2]] if before else []
        if before:title=f'Your day is open until {clock(T(before[0]))}' if gap>360 else fill(f'{span(gap//5*5)} free before ',before[1],most=TITLE)
        else:title=('Your day is open' if hour<12 else 'The rest of the day is open' if hour<17 else 'Your evening is open') if gap>240 else f'{span(gap//5*5)} free until {clock(d.close)}'
        if gap>=20 and good:
            w,r=good[0];k=r[3]['id'];long=r[3]['mins'];tail=', '+span(long);head='Good for: '
            if not w:head='Planned for now: ' if d.place[k]==d.planned[k] else f'Moved on from {d.clock(d.planned[k],clock)}: '
            elif w==1:tail=', '+overdue(r[1],now,clock,True)
            add(90 if not w else 91 if w==1 else (87 if gap<=60 and before else {2:78,3:58,4:52}[w])-21*(late_day and not urgent(r)),'now',title,fill(head,r[0],tail),begin(r),uses+[('t',k)],k)
        elif gap>60 or gap>=20 and not before:
            if some:add(40,'now',title,'Everything on the list takes longer.',None,uses)
            elif d.done and not d.open:add(44,'now',title,f'{things(d.done,True)} done. Nothing left to carry today.',None,uses)
            else:add(40,'now',title,'Nothing is due. This time is yours.',None,uses)
        long=next((m for m in reversed(ordered) if m.get('link') and 0<=n-m['end']<=600 and m['end']-m['start']>=2700),None)
        if focus>=90:add(82,'rest','Time for a pause',f'You have worked for {span(focus)} without one.',breathe('Breathe','longout',300))
        elif focus>=60 and 6<=gap<20 and before:add(74,'rest',fill(f'{int(gap)} min before ',before[1],most=TITLE),f'{span(focus)} of focus. One quiet minute fits.',breathe('Breathe','minute',60))
        elif long and gap>=10:add(79,'rest','Time for a pause',fill('',long['title'],f" took {span((long['end']-long['start'])//60)}."),breathe('Breathe','longout',300))
    elif not live and not d.evening and d.n<d.begin or d.night and not d.awake:add(6,'now',f"Your day starts at {clock(tasks.midnight(now)+D(hours=hours[0]))}",'Until then the time is yours.')
    # Birthdays and holidays.
    party={}
    for b,who,k in births:party.setdefault(again(b,today),{}).setdefault(who,k)
    for b,who in party.items():
        a=(b-today).days;title=f"{tasks.joined([*who])}'s birthday" if len(who)<2 else 'Birthdays: '+tasks.joined([*who]);known=any(who.values()) or any(r[0]==title for r in d.alive)
        add(79 if not a else 59 if a==1 else 43-a if a<=7 else 26 if a<=14 else 14 if a<=45 else 10-a/100,'birthday',title,away(b,today),button('Remind me','task.add',text=f'{title} on {b.day} {tasks.months[b.month-1]} at 9am') if a>1 and not known else None,[('t',k) for k in who.values() if k])
    feasts={}
    for h in days:
        if h.get('kind')!='birthday' and dated(h['date'])>=today:feasts.setdefault(dated(h['date']),{})[h['name']]=h.get('sure',True)
    for b,named in feasts.items():
        a=(b-today).days;moves=next((k for k,sure in named.items() if not sure),'');sub=away(b,today)
        if moves:sub+='. The date may move by a day.' if len(named)<2 else fill('. ',moves,' may move by a day.',SUB-len(sub))
        add((70 if hour<12 else 42) if not a else 61 if a==1 else 42-a if a<=7 else 24-a/10 if a<=30 else 13-a/100,'holiday',tasks.joined([*named]),sub)
    # The sky.
    if place:
        s=turns(today,place);up,gold,down=s['up'],s['golden'],s['down'];mins=lambda t:math.ceil((t-now).total_seconds()/60);then=next((h for h in sky or () if down and h['t']<=down.timestamp()<h['t']+3600),None);grey=bool(then) and then['cloud']>=.85
        if down and now<down:
            if gold and not grey and mins(gold)<=0:add(51,'sky','Golden light now',f'Sunset at {clock(down)}, in {mins(down)} min')
            elif gold and not grey and mins(gold)<=45:add(48,'sky',f'Golden light from {clock(gold)}',f'Sunset at {clock(down)}. A good time to go out.')
            else:add(22,'sky',f'Sunset at {clock(down)}','Behind clouds, as it looks now.' if grey else f'Golden light from {clock(gold)}.' if gold else 'The light stays golden all day.')
        if up and 0<mins(up)<=45:add(45,'sky',f'Sunrise at {clock(up)}',f'In {mins(up)} min')
        noon=dt.datetime.combine(today,dt.time(12));noon=noon.replace(tzinfo=place[2]) if place[2:] else noon.astimezone()
        if down and now>=down:
            t=turns(today+D(1),place)['up'];t and add(16,'sky',f'Sunrise at {clock(t)}','Tomorrow')
            if skyclock.full(noon)<=noon+D(1) and skyclock.moon(noon+D(hours=12),*place[:2])['height']>5:add(30,'sky','Full moon tonight','It stays up until morning.')
        elif not down and not up:
            top=max(skyclock.where(noon+D(hours=j),*place[:2])[0] for j in range(-6,7))
            add(22,'sky','The sun does not set today' if top>0 else 'The sun stays down today','It stays light all night.' if top>0 else 'Some twilight around midday.' if top>-6 else 'It stays dark at midday too.')
    rain=rain or sky and showers(now,sky)
    if rain and rain[1]>now and rain[0]-now<=D(hours=3):
        what=rain[2] if len(rain)>2 else 'Rain';add(63,'rain',f'{what} now' if rain[0]<=now else f'{what} from about {clock(rain[0])}',f'Dry again around {clock(rain[1])}.' if rain[1].date()==today else 'It goes on into the night.')
    # The goal. Its pace counts from the day it was made.
    if goal and all(goal.get(k) for k in ('start','end','target')) and dated(goal['start'])<=today<=dated(goal['end']):
        a,b=dated(goal['start']),dated(goal['end']);want=goal['target'];have=goal['done'];pace=want*((today-a).days+1)/((b-a).days+1);week=(want-have)/max(1,(b-today).days/7);slow=pace-have>.02*want
        add(47 if slow and (now.weekday()==0 and hour<12 or today.day==1) else 32 if now.weekday()==0 and hour<12 else 29,'goal',goal['name'],f'{have:g} of {want:g}. '+('Reached.' if have>=want else 'On pace.' if not slow else f"Pace is {round(pace)}. {math.ceil(week if week>=1 else week*4.35)} a {'week' if week>=1 else 'month'} gets you there."))
    # The turn of a year or a week.
    rest=(dt.date(today.year,12,31)-today).days;dates=sum(bool(r[1]) and not r[3]['repeat'] and T(r[1]).year==today.year for r in d.alive);still=f"{things(dates,True)} with a date {'is' if dates==1 else 'are'} still open."
    monday=tasks.midnight(now)-D(now.weekday());week=sum(r[3]['doneAt']>=monday.timestamp() for r in rows)
    if today.month==today.day==1:add(66,'turn',f'{today.year} starts today',f'{rest+1} days ahead. The first is a {tasks.days[now.weekday()]}.')
    elif not rest:add(37,'turn',f'The last day of {today.year}',still if dates else 'Nothing with a date is left open.')
    elif now.weekday()==4 and hour>=15 and week:add(41,'turn',f'{things(week,True)} done since Monday','Two days of this week are left.',button('Look back','open',view='year'))
    elif rest<=14:add(21,'turn',f'{left(now)} in {today.year}',still if dates else f'The year ends on a {tasks.days[dt.date(today.year,12,31).weekday()]}.')
    else:add(4,'turn',f'{tasks.days[now.weekday()]} {today.day} {tasks.months[today.month-1]}',f'Day {now.timetuple().tm_yday} of {now.timetuple().tm_yday+rest}, in week {today.isocalendar()[1]}.')
    if not d.alive and not d.done and not any(r[3]['wait']>today.isoformat() for r in rows):add(18,'hint','Your list is empty','Press + and type: Call Sam tomorrow at 10')
    # What somebody keeps an eye on.
    for a in extra:add(a['score'],a['kind'],a['title'],a['sub'],a['do'],[('t' if a['do'] and a['do']['act']=='tick' else a['kind'],a['id'])],a['id'])
    # The evening looks at tomorrow.
    if d.evening and not live:
        day=today if d.n<240 else today+D(1);first=next((a for a in coming if T(a[0]).date()==day),None);due=next((r for r in sorted(d.alive,key=lambda r:r[1]) if r[1]>n and T(r[1]).date()==day and r[3]['deadline']),None);which='Today' if day==today else 'Tomorrow'
        if first:title,sub,uses=f'{which} starts at {clock(T(first[0]))}',first[1],[first[2]]
        elif due:title,sub,uses=f'Nothing has a time {which.lower()}',fill('',due[0],f' is due by {clock(T(due[1]))}.'),[('t',due[3]['id'])]
        else:title,sub,uses=f'Nothing has a time {which.lower()}','The morning is yours.',()
        add(71,'evening',title,sub,breathe('Wind down','longout',300),uses)
    for a in out:
        if a.kind=='rest' and 'rest' in seen:a.score=0
        elif a.kind in ('holiday','birthday','sky','goal','turn','hint') and (a.key in seen or (a.kind,a.title) in seen):a.score-=15
    return sorted(out,key=lambda a:-a.score)
def three(lines,n=3):
    """The best ones: at most two about work, one about every other subject, and nothing twice."""
    got=[];used=set();count={}
    for a in lines:
        if a.score<=0 or a.uses&used or any(count.get(k,0)>=(2 if k=='work' else 1) for k in a.about):continue
        got.append(a);used|=a.uses
        for k in a.about:count[k]=count.get(k,0)+1
        if len(got)==n:break
    return got
# The day in the planner
def day(now,rows,meets,book_day,hours,clock=None):
    """The topic "day". book_day: the daybook's day, or None."""
    clock=clock or clock24;d=Today(now,rows,meets,hours);done=(book_day or {}).get('done') or [];marks=[];at=lambda m:d.clock(m,clock)
    for s,e,m in d.meets:marks.append(dict(key=key(m),kind='meeting',title=m['title'],at=s,mins=e-s,join=bool(m.get('link'))))
    for r in d.open:
        x=r[3];k=x['id'];s=d.place.get(k,d.typed.get(k))
        if s is not None:marks.append(dict(key='t:'+k,kind='todo',id=k,title=r[0],at=s,mins=x['mins'],movedFrom=d.planned[k] if k in d.place and s!=d.planned[k] else None,late=0<r[1]<=d.stamp,deadline=x['deadline']))
    marks+=[dict(key='d:'+a[0],kind='done',id=a[0],title=a[1],at=min(1439,max(0,d.at(a[2]))),mins=a[3]) for a in done];marks.sort(key=lambda m:(m['at'],m['kind']!='meeting'))
    stands={m['id']:m['at'] for m in marks if m['kind']=='todo'};ids=[r[3]['id'] for r in d.open];ids.sort(key=lambda k:(k not in stands,stands.get(k,0)))
    # Free: what nothing covers, from now to the end of the active hours. A deadline is an end, not a stretch of time.
    free=[];t=max(d.n,d.first)
    for s,e in sorted((m['at'],m['at']+m['mins']) for m in marks if m['kind']=='meeting' or m['kind']=='todo' and (m['id'] in d.place or not m['deadline']))+[(d.end,d.end)]:
        if min(s,d.end)-t>=20:free.append([t,min(s,d.end)])
        t=max(t,e)
    # What was planned and has to be ready today, but not in time any more.
    noFit=[*d.out];tight=''
    for r in d.open:
        k=r[3]['id'];x=r[3];end=d.at(r[1]) if r[1] else 0
        if k in d.place and x['deadline'] and d.n<end<1440 and d.place[k]!=d.planned[k] and d.place[k]+x['mins']>end:noFit.append(k)
        if k in noFit and x['deadline'] and r[1] and not tight:tight=f"{cut(r[0],60)} no longer fits {f'before {at(end)}' if d.n<end<1440 else 'today'}."
    return dict(date=d.date.isoformat(),now=d.n,**{'from':d.first},to=d.last,greeting=greeting(now),say=told(now,d,marks,len(ids),len(done),meets,at,clock),marks=marks,list=ids,noFit=noFit,tight=tight,free=free,done=len(done))
def told(now,d,marks,open_,done,meets,at,clock):
    """One or two sentences of plain fact under the greeting."""
    todo=[m for m in marks if m['kind']!='done'];on=[m for m in todo if m['at']<=d.n<m['at']+m['mins'] and not m.get('late') and m.get('movedFrom') is None];moved=[m for m in todo if m.get('movedFrom') is not None]
    ahead=[m for m in todo if m['at']>d.n or m in moved];past=[m for m in todo if m not in ahead and m not in on];late=[m for m in past if m.get('late')];after=lambda t:next((m for m in ahead if m['at']>=t and m not in moved),None) or next((m for m in ahead if m['at']>=t),None)
    title=lambda m:cut(m['title'],42);when=lambda m:f"{title(m)}{', due' if m.get('deadline') and m['id'] not in d.place else ''} at {at(m['at'])}";follows=lambda m:f'The next thing is {when(m)}.' if m else 'Nothing has a time after that.';say=[]
    if on:
        a=max(on,key=lambda m:(m['kind']=='meeting',m['at']));end=a['at']+a['mins'];b=after(end);say=[f"{title(a)} {'runs' if a['kind']=='meeting' else 'is planned'} until {at(end)}.",f'{title(b)} follows right after.' if b and b['at']-end<10 and b not in moved else follows(b)]
    elif late and ahead:say=[f"{title(late[-1])} was due at {at(late[-1]['at'])}.",follows(after(0))]
    elif moved and moved[0]['at']<=d.n+5:say=[f"{title(moved[0])} has moved on from {at(moved[0]['movedFrom'])}.",follows(next((m for m in ahead if m not in moved),None))]
    elif len(ahead)>1:say=[f"{things(len(ahead),True)} {'still ' if past else ''}have a time today.",f"The {'next' if past else 'first'} is {when(after(0))}."]
    elif ahead:say=[f"One thing {'still ' if past else ''}has a time today: {when(ahead[0])}."]
    else:
        if late:say=[f"{title(late[-1])} was due at {at(late[-1]['at'])}."]
        elif past:say=['Everything with a time is behind you.']
        elif open_ or not done:say=['Nothing has a time today.']
        if d.evening and d.n>=240:
            first=min(((m['start'],m['title']) for m in meets if (dt.datetime.fromtimestamp(m['start']).date()-d.date).days==1),default=None)
            if first:say.append(f'Tomorrow starts with {cut(first[1],42)} at {clock(dt.datetime.fromtimestamp(first[0]))}.')
        if len(say)<2 and not open_ and done:say.append('Nothing left to carry today.')
        elif len(say)<2 and open_ and not late:say.append(f"{things(open_,True)} {'is' if open_==1 else 'are'} on the list.")
    return ' '.join(say)
# The week
def asks(x,d):
    """Whether something that repeats comes round on that day."""
    last=calendar.monthrange(d.year,d.month)[1];return {'daily':True,'weekdays':d.weekday()<5,'weekly':d.weekday() in x['days'],'monthly':d.day==min(x['day'],last),'yearly':d.month==x['month'] and d.day==min(x['day'],last)}.get(x['repeat'],False)
def ahead(now,r,days):
    """Those of these days, all of them after today, that a task has to do with: its place or its date, the day it is due, the day it comes back to the list. What repeats stands on all its days."""
    if r[2]:return []
    x=r[3];due=dt.datetime.fromtimestamp(r[1]).date() if r[1] else None
    if x['repeat']:return [d for d in days if d>=due and asks(x,d)] if due else []
    today=now.date().isoformat();spot=x['spot'][0] if x['spot'] and x['spot'][0]>=today else '';own={spot or due and due.isoformat(),x['deadline'] and due and due.isoformat(),not spot and x['wait']};return [d for d in days if d.isoformat() in own] if any(own) and not tasks.ticked(r,now) else []
def sort(now,rows,first,n=7,near=None):
    """What each day of a stretch has to do with: {date: rows}. Every task is looked at once. near: the tasks of today, when somebody knows them already."""
    today=now.date();out={first+D(j):[] for j in range(n)};later=[d for d in out if d>today]
    for r in rows:
        tasks.ident(r);x=r[3]
        for d in ahead(now,r,later):t=x['repeat'] and tasks.stamp(tasks.when(d,540 if x['at'] is None else x['at']));out[d].append(r if not t or t==r[1] else [r[0],t,False,{**x,'last':'','spot':None}])
    if today in out:out[today]=rows if near is None else near   # Today knows by itself what belongs to it.
    return out
def weekday(now,d,rows,meets,hours,done=(),name='',sky=None,clock=None,known=None,meal=''):
    """One day of the topic "week". rows: what sort() found for it, done: the entries of the daybook, known: what day() has said about it already, meal: what there is for dinner. Habits have their own place there, so only their time counts here."""
    clock=clock or clock24;today=now.date();iso=d.isoformat();noon=dt.datetime.combine(d,dt.time())
    if d<today:
        marks=[dict(key=key(m),kind='meeting',title=m['title'],at=t.hour*60+t.minute,mins=max(5,int(m['end']-m['start'])//60),join=False) for m in meets for t in [dt.datetime.fromtimestamp(m['start'])] if t.date()==d]
        marks+=[dict(key='d:'+a[0],kind='done',id=a[0],title=a[1],at=t.hour*60+t.minute,mins=a[3]) for a in done for t in [dt.datetime.fromtimestamp(a[2])]];marks.sort(key=lambda m:(m['at'],m['kind']!='meeting'));return dict(date=iso,name=name,marks=marks,list=[],free=0,done=len(done),sky=None,meal=meal,say=(name+'. ' if name else '')+(f'{things(len(done),True)} done.' if done else 'Nothing was written on this day.'),freeSay='')
    a=known or day(now if d==today else noon,rows,meets,dict(done=done),hours,clock);by={r[3]['id']:r[3] for r in rows};at=lambda k:next(r for r in rows if r[3]['id']==k);other=lambda k:by[k]['spot'][0]!=iso if by[k]['spot'] and by[k]['spot'][0]>=today.isoformat() else d>today and by[k]['deadline'] and not by[k]['repeat'] and bool(tasks.for_today([at(k)],now));quiet={k for k,x in by.items() if x['repeat'] in ('daily','weekdays') and not x.get('plain')}
    marks=[m for m in a['marks'] if m.get('id') not in quiet and not (m['kind']=='todo' and other(m['id']))];there={m['id'] for m in marks if m['kind']=='todo'};due=[m for m in a['marks'] if m['kind']=='todo' and by[m['id']]['deadline'] and m['id'] not in there];free=sum(e-b for b,e in a['free'])
    list_=[k for k in a['list'] if k not in there and k not in quiet and not other(k)];meet=sum(m['kind']=='meeting' for m in marks);n=len(there)+len(list_)
    text=', '.join([f"{number(meet)} meeting{'s'*(meet!=1)}"]*bool(meet)+[things(n)]*bool(n));say=text[0].upper()+text[1:]+'.' if text else '' if due else f"Nothing is planned for {'today' if d==today else tasks.days[d.weekday()]}."
    if due:say=(say+' '+(cut(due[0]['title'],42)+' is due.' if len(due)<2 else things(len(due),True)+' are due.')).strip()   # Work that stands on another day.
    return dict(date=iso,name=name,marks=marks,list=list_,free=free,done=len(done),sky=sky,meal=meal,say=(name+'. ' if name else '')+say,freeSay=f"{span(free)} free {'today' if d==today else 'on '+tasks.days[d.weekday()]}." if free else '')
def named(first,code,born,whole,n=7):
    """The names of these days: holidays and birthdays, {date: name}."""
    out={}
    for a in coming(first,code,born,whole,n-1):
        if a['kind']!='entry':out.setdefault(str(a['date'])[:10],[]).append(a['name']+"'s birthday"*(a['kind']=='birthday'))
    return {k:tasks.joined(v[:2]) for k,v in out.items()}
def skies(weather,fahrenheit=False):
    """What the forecast says about whole days, {date: say, high, low, kind}."""
    out={};to=lambda c:round(c*9/5+32 if fahrenheit else c)
    for a in (weather or {}).get('days') or ():
        try:c=int(a['code']);say,kind=next((b,k) for top,b,k in ((0,'Clear','clear'),(1,'Mostly clear','clear'),(2,'Sun and clouds','clear'),(3,'Cloudy','cloud'),(48,'Fog','cloud'),(57,'Drizzle','rain'),(61,'Some rain','rain'),(67,'Rain','rain'),(77,'Snow','snow'),(82,'Showers','rain'),(86,'Snow showers','snow'),(999,'Thunderstorm','rain')) if c<=top);out[str(a['day'])[:10]]=dict(say=say,high=to(a['high']),low=to(a['low']),kind=kind)
        except (KeyError,TypeError,ValueError,StopIteration):pass
    return out
def week(now,rows,meets,hours,book=None,names={},skies={},clock=None,first=None,meals={}):
    """The topic "week": seven days from today, or from another day."""
    first=first or now.date();parts=sort(now,rows,first);return dict([('from',first.isoformat()),('days',[weekday(now,d,r,meets,hours,book.day(d.isoformat())['done'] if book else (),names.get(d.isoformat(),''),skies.get(d.isoformat()),clock,meal=meals.get(d.isoformat(),'')) for d,r in parts.items()])])
def room(now,d,rows,meets,hours,mins):
    """The first quarter of an hour of a day from which on something of this length has room, or None. rows: what sort() found for that day, without the thing itself."""
    today=d==now.date();t=Today(now if today else dt.datetime.combine(d,dt.time()),rows,meets,hours);long={r[3]['id']:r[3]['mins'] for r in rows};busy=t.fixed+[(at,at+long[k]) for k,at in t.place.items()];at=max(t.begin,-(-t.n//15)*15) if today else t.begin
    while at+mins<=t.end:
        hit=max((e for b,e in busy if b<at+mins and at<e),default=0)
        if not hit:return at
        at=-(-hit//15)*15
    return None
def lighter(now,rows,meets,hours):
    """What could wait until tomorrow, the longest first. Never a meeting, never what is due today or late, or comes back by itself. What is due tomorrow is not ticked in advance."""
    d=Today(now,rows,meets,hours);end=tasks.stamp(tasks.midnight(now)+D(1));out=[]
    for r in d.open:
        x=r[3]
        if r[1] and r[1]<end or x['repeat']:continue
        out.append(dict(id=r[3]['id'],title=r[0],mins=x['mins'],on=not r[1] or r[1]>=end+86400))
    return sorted(out,key=lambda a:-a['mins'])
# Writing
LONG=r'(?:for\s+)?(?:(?P<h>\d{1,2})(?P<half>[.,]5)?\s*(?:hours?|hrs?|h)(?:\s*(?:and\s+)?(?P<m>[1-5]?\d)\s*(?:minutes?|mins?|m)?)?|(?P<only>\d{1,3})\s*(?:minutes?|mins?)|(?P<word>half\s+an\s+hour|(?:an|one)\s+hour(?P<more>\s+and\s+a\s+half)?))'
back,front=re.compile(rf'(?:^|[\s,(]+){LONG}\)?$',re.I),re.compile(rf'{LONG}\s',re.I);notlong=re.compile(r'\b(?:in|within|every|each|after|before|until|last|next|past|than|by|at|of|to)$',re.I)
def length(text):
    """The words without how long it takes, and the minutes, or None: "Send the invoice, 45 min". In front it stays part of the name."""
    for m,rest in ((m:=back.search(text),text[:m.start()].rstrip(' ,;:') if m else ''),(m:=front.match(text),text if m else '')):
        if not m or not rest or notlong.search(rest) and rest!=text:continue
        mins=30 if (m['word'] or '')[:4].lower()=='half' else 60+30*bool(m['more']) if m['word'] else int(m['only']) if m['only'] else int(m['h'])*60+30*bool(m['half'])+int(m['m'] or 0)
        if 5<=mins<=480:return rest,mins
    return text,None
def plan(text,now=None):
    """A typed sentence as a plan for tasks.make, with mins when a length was in it. It begins with a capital, but iPhone stays iPhone."""
    text,mins=length(' '.join(text.split()));p=tasks.read(text,now,True) or dict(text=text)
    if mins is None:p['text'],mins=length(p['text'])
    if p['text'].split(' ')[0].islower():p['text']=p['text'][0].upper()+p['text'][1:]
    return dict(p,mins=mins) if mins else p
def made(text,now=None):
    """A new row from a typed sentence, with its id and its length."""
    p=plan(text,now);row=tasks.make(p,now);tasks.info(row)['mins']=p.get('mins',30);return row
def said(text,now,clock=None,mins=None):
    """The answer to "read": what Drift understood, while somebody still types. mins: a length that was chosen beside it."""
    clock=clock or clock24
    if not text.strip():return dict(title='',when=0,mins=30,say='',date='',at=None,repeat='',days=[],deadline=False)
    row=made(text,now);x=tasks.info(row);p=tasks.plan(row);typed=mins or plan(text,now).get('mins');t=dt.datetime.fromtimestamp(row[1]);n=(t.date()-now.date()).days;odd=tasks.puzzled(text,True);long=f', {span(typed)}' if typed else ''
    day=tasks.dayname(t,now) if n in (0,1) else f'{t.day} {tasks.months[t.month-1]}'+f' {t.year}'*(n>300)
    if odd:say=f'Drift does not know "{odd}" yet. The words stay, without a time.'
    elif not row[1]:say=f"Today, {span(typed or x['mins'])}"
    elif x['repeat']:say=f"{tasks.rhythm(x)} {'by' if x['deadline'] else 'at'} {clock(t)}, starting {day}{long}"
    else:
        if n not in (0,1):day=f'{tasks.days[t.weekday()]} {day}'
        say=(f'Due {day}' if x['deadline'] else day[0].upper()+day[1:])+f' at {clock(t)}{long}'+('. That time has passed.' if t<=now else '')
    return dict(title=row[0],when=int(row[1]),mins=x['mins'],say=say,date=p['date'],at=p['at'],repeat=x['repeat'],days=p['days'],deadline=x['deadline'])
# The days of the year
SHIPPED=Path(__file__).with_name('holidays.json');table=None
def holidays(place_code,year):
    """The holidays of a country, "IN" or "Mumbai, IN", in a year. Empty for a country or a year Drift does not know."""
    global table
    if table is None:
        try:table=json.loads(SHIPPED.read_text(encoding='utf8'))
        except (OSError,ValueError):table={}
    return [dict(date=d,name=n,kind='holiday',sure=bool(s)) for d,n,s in table.get(str(place_code or '').split(',')[-1].strip().upper(),{}).get(str(year),[])]
def birthdays(rows=(),whole=()):
    """Birthdays among the tasks of every year and the all-day entries of the calendars: date, name and, for a task, its id."""
    out={}
    def born(r):x=tasks.info(r);y=dt.datetime.fromtimestamp(r[1]).year;return dt.date(y,x['month'],min(x['day'],calendar.monthrange(y,x['month'])[1]))   # Its day is the one in its rule. The moment may be another day, in another time zone.
    for text,d,k in [(r[0],born(r),tasks.info(r)['id']) for r in rows if r[1] and tasks.info(r)['repeat']=='yearly']+[(a[2],dated(a[0]),'') for a in whole]:
        m=re.fullmatch(r"(?:birthday (?:of|:) ?|bday:? )(.+)|(.+?)(?:['\u2019]s|['\u2019])? (?:birthday|bday)",text.strip(),re.I)
        if m and (who:=(m[1] or m[2]).strip(' :')).lower() not in ('happy','my'):out.setdefault((d.month,d.day,who.lower()),dict(date=d.isoformat(),name=who,kind='birthday',id=k,sure=True))
    return [*out.values()]
def coming(now,place_code='',rows=(),whole=(),until=366):
    """The topic "days": holidays, birthdays and all-day entries from today on, in order. whole: (first date, last date, title), as the calendars have them."""
    today=dated(now);out=[a for y in sorted({today.year,today.year+1,(today+D(until)).year}) for a in holidays(place_code,y)];b=birthdays(rows,whole);names={a['name'].lower() for a in out};known={(a['date'],a['name'].lower()) for a in out}
    out+=[{**a,'date':again(dated(a['date']),today).isoformat()} for a in b]
    for first,last,title in whole:
        if not birthdays((),[(first,last,title)]) and dated(last)>=today and (max(dated(first),today).isoformat(),title.lower()) not in known:out.append(dict(date=max(dated(first),today).isoformat(),name=title,kind='entry',sure=True))
    return sorted((a for a in out if 0<=(dated(a['date'])-today).days<=until),key=lambda a:a['date'])
def row(now,book,days=(),births=()):
    """The topic "year": 365 or 366 lights, what each day holds, and the days that have a name. days: everything known of this year, see holidays()."""
    today=dated(now);start=dt.date(today.year,1,1);n=(dt.date(today.year+1,1,1)-start).days;lights=book.lights(today.year) if book else [0]*n;did,focus,rest=[0]*n,[0]*n,[0]*n
    for j,v in enumerate(lights):
        if v:a=book.day((start+D(j)).isoformat());did[j],focus[j],rest[j]=len(a['done']),a['focus']//60,a['rest']//60
    marks=[dict(day=(dated(a['date'])-start).days,name=a['name'],kind=a.get('kind','holiday'),sure=a.get('sure',True)) for a in days if a.get('kind')!='birthday' and dated(a['date']).year==today.year]
    marks+=[dict(day=(again(d,start)-start).days,name=who,kind='birthday',sure=True) for d,who,_ in [person(b) for b in births]+[person(b) for b in days if b.get('kind')=='birthday']]
    return dict(year=today.year,left=n-1-(today-start).days,today=(today-start).days,lights=lights,marks=sorted({(m['day'],m['name']):m for m in marks}.values(),key=lambda m:m['day']),first=book and book.first() or today.isoformat(),done=did,focus=focus,rest=rest)
def light(year,j):
    """The words for one light of the topic "year": Tue 14 July: 3 done, 1 h 50 min of focus."""
    d=dt.date(year['year'],1,1)+D(j);parts=[m['name']+"'s birthday"*(m['kind']=='birthday') for m in year['marks'] if m['day']==j]+[f"{year['done'][j]} done"]*bool(year['done'][j])+[f"{span(year['focus'][j])} of focus"]*bool(year['focus'][j])+[f"{span(year['rest'][j])} of rest"]*bool(year['rest'][j])
    parts=parts or (['nothing written down'] if j<year['today'] and d.isoformat()>=year['first'] else ['today']*(j==year['today']));return f'{tasks.days[d.weekday()][:3]} {d.day} {tasks.months[d.month-1]}'+(': '+', '.join(parts) if parts else '')
