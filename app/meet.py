"""The next meeting, with a button to join it. Reads the private calendar link that Google, Outlook and iCloud offer (ICS).

The link opens the whole calendar, so it is kept encrypted for this user and never written to a log or the settings file.
Drift asks the calendar service directly. There is no server in between."""
from core import *
import bridge,hashlib,math,re
from PySide6.QtCore import QTimeZone,QDateTime,QDate,QTime,QUrl
from PySide6.QtGui import QDesktopServices
from urllib.parse import urlsplit,unquote
# Only links to these places get a Join button. Anyone can send an invitation, so nothing else is opened.
ROOMS=(('Google Meet',r'meet\.google\.com',r'/[a-z]'),('Zoom',r'([\w-]+\.)*(zoom\.us|zoom\.com|zoomgov\.com)',r'/(j|my|w|s|wc)/'),('Teams',r'teams\.(microsoft|live|cloud\.microsoft)\.com|teams\.microsoft\.us|teams\.cloud\.microsoft',r'/(l/meetup-join|meet|dl/launcher)'),
    ('Webex',r'([\w-]+\.)+webex\.com',r'/'),('Whereby',r'([\w-]+\.)?whereby\.com',r'/\w'),('Jitsi',r'meet\.jit\.si',r'/\w'),('Zoho',r'(meeting|meet)\.zoho\.(com|in|eu)',r'/\w'),('GoTo',r'(meet\.goto\.com|([\w-]+\.)?gotomeeting\.com)',r'/\w'),
    ('Slack huddle',r'app\.slack\.com',r'/huddle/'),('Chime',r'(app\.)?chime\.aws',r'/\w'),('BlueJeans',r'([\w-]+\.)?bluejeans\.com',r'/\w'),('Around',r'meet\.around\.co',r'/\w'))
DAYS=dict(MO=0,TU=1,WE=2,TH=3,FR=4,SA=5,SU=6)

def room(*texts):
    """The first real meeting link in these texts, with the name of the service."""
    for text in texts:
        for url in re.findall(r'https://[^\s<>"\']+',text or ''):
            url=url.rstrip('.,;)>]');part=urlsplit(url)
            # Outlook wraps links in a safety page.
            if (part.hostname or '').endswith('safelinks.protection.outlook.com'):
                m=re.search(r'[?&]url=([^&]+)',url);url=unquote(m[1]) if m else '';part=urlsplit(url)
                if part.scheme!='https':continue
            if '@' in part.netloc:continue
            for name,host,path in ROOMS:
                if re.fullmatch(host,(part.hostname or '').lower()) and re.match(path,part.path):return name,url
    return '',''
def fields(block):
    """Property rows of one calendar entry: name, settings, value."""
    for line in re.sub(r'\r?\n[ \t]','',block).split('\n'):
        m=re.match(r'([A-Za-z0-9-]+)((?:;[^:;"=]+=(?:"[^"]*"|[^:;"]*))*):(.*)',line.rstrip('\r'))
        if m:yield m[1].upper(),{k.upper():v.strip('"') for k,v in re.findall(r';([^=;]+)=("[^"]*"|[^;]*)',m[2])},m[3]
def words(text):return re.sub(r'\\([nN,;\\])',lambda m:'\n' if m[1] in 'nN' else m[1],text)
def naive(text):
    d=dt.datetime.strptime(text[:8],'%Y%m%d');return d if len(text)<15 else d.replace(hour=int(text[9:11]),minute=int(text[11:13]),second=min(59,int(text[13:15])))
class Zones:
    """Local time to the clock of this computer. Known names first, then the rules inside the calendar file."""
    def __init__(self,text=''):
        self.own={};self.seen={}
        for block in re.findall(r'BEGIN:VTIMEZONE(.*?)END:VTIMEZONE',text,re.S):
            name=next((v for k,_,v in fields(block) if k=='TZID'),'');rows=[]
            for part in re.findall(r'BEGIN:(?:STANDARD|DAYLIGHT)(.*?)END:(?:STANDARD|DAYLIGHT)',block,re.S):
                f={k:v for k,_,v in fields(part)}
                try:rows.append((naive(f['DTSTART']),f.get('RRULE',''),offset(f['TZOFFSETTO']),offset(f['TZOFFSETFROM'])))
                except (KeyError,ValueError):pass
            self.own[name]=rows
    def find(self,name):
        if name not in self.seen:
            z=QTimeZone(name.encode('ascii','ignore'))
            if not z.isValid():
                other=QTimeZone.windowsIdToDefaultIanaId(name.encode('ascii','ignore'));z=QTimeZone(other) if not other.isEmpty() else None
            self.seen[name]=z if z and z.isValid() else None
        return self.seen[name]
    def stamp(self,when,name):
        """Seconds since 1970 for a local time in this zone."""
        if name=='UTC':return when.replace(tzinfo=dt.timezone.utc).timestamp()
        if not name:return when.timestamp()
        z=self.find(name)
        if z:return float(QDateTime(QDate(when.year,when.month,when.day),QTime(when.hour,when.minute,when.second),z).toSecsSinceEpoch())
        best=None
        for begin,rule,to,_ in self.own.get(name,()):
            last=begin
            if rule:
                for a in repeat(rule,begin,when):
                    if a>when:break
                    last=a
            if last<=when and (best is None or last>best[0]):best=(last,to)
        if best is None:
            rows=self.own.get(name)
            if not rows:return when.timestamp()
            best=(0,min(rows)[3])
        return when.replace(tzinfo=dt.timezone.utc).timestamp()-best[1]
def offset(text):
    sign=-1 if text[0]=='-' else 1;text=text.lstrip('+-');return sign*(int(text[:2])*3600+int(text[2:4])*60+(int(text[4:6]) if len(text)>=6 else 0))
def repeat(rule,start,until):
    """Dates of a repeating entry in its own local time, in order, up to a moment."""
    r=dict(a.split('=',1) for a in rule.upper().split(';') if '=' in a);kind=r.get('FREQ');step=max(1,int(r.get('INTERVAL',1)));left=int(r['COUNT']) if 'COUNT' in r else None
    days=[(int(a[:-2] or 0),DAYS[a[-2:]]) for a in r.get('BYDAY','').split(',') if a[-2:] in DAYS];dates=[int(a) for a in r.get('BYMONTHDAY','').split(',') if a];months=[int(a) for a in r.get('BYMONTH','').split(',') if a];picks=[int(a) for a in r.get('BYSETPOS','').split(',') if a]
    week0=DAYS.get(r.get('WKST','MO'),0);at=start.time();one=dt.timedelta(1)
    def month(y,m):
        first=dt.date(y,m,1);n=((first.replace(day=28)+dt.timedelta(4)).replace(day=1)-one).day;out=set()
        if dates:out={first.replace(day=d if d>0 else n+1+d) for d in dates if 0<(d if d>0 else n+1+d)<=n}
        if days:
            hit=set()
            for pos,wd in days:
                row=[first+one*j for j in range(n) if (first+one*j).weekday()==wd]
                hit|=set(row) if not pos else {row[pos-1]} if 0<pos<=len(row) else {row[pos]} if -len(row)<=pos<0 else set()
            out=out&hit if dates else hit
        if not dates and not days and start.day<=n:out={first.replace(day=start.day)}
        return sorted(out)
    # A series without a count can start close to the moment we care about.
    n=0;span={'DAILY':step,'WEEKLY':7*step,'MONTHLY':31*step,'YEARLY':366*step}.get(kind)
    if not span:yield start;return
    for turn in range(20000):
        if kind=='DAILY':
            d=(start+one*step*n).date();row=[d] if (not days or d.weekday() in {a for _,a in days}) and (not months or d.month in months) and (not dates or d.day in dates) else []
        elif kind=='WEEKLY':
            monday=start.date()-one*((start.weekday()-week0)%7)+one*7*step*n;d=monday;row=sorted(monday+one*((wd-week0)%7) for _,wd in days) if days else [monday+one*((start.weekday()-week0)%7)]
            if months:row=[a for a in row if a.month in months]
        elif kind=='MONTHLY':
            m=start.month-1+step*n;d=dt.date(start.year+m//12,m%12+1,1);row=month(d.year,d.month) if not months or d.month in months else []
        else:
            d=dt.date(start.year+step*n,1,1);row=sorted(a for m in (months or [start.month]) for a in month(d.year,m))
        if picks and row:row=sorted({row[p-1 if p>0 else p] for p in picks if 0<abs(p)<=len(row)})
        n+=1
        if dt.datetime.combine(d,dt.time())>until:return
        for a in row:
            when=dt.datetime.combine(a,at)
            if when<start:continue
            if left is not None:
                if left<=0:return
                left-=1
            yield when
def parse(text,begin,end):
    """Timed entries between two moments: start, end, title, service, link."""
    zones=Zones(text);out=[];moved=set();series=[];far=dt.datetime.fromtimestamp(end)+dt.timedelta(2)
    old=dt.datetime.fromtimestamp(begin)-dt.timedelta(40);cut=old.strftime('%Y%m%d')
    for block in re.findall(r'BEGIN:VEVENT(.*?)END:VEVENT',text,re.S):
        m=re.search(r'^DTSTART[^:\r\n]*:(\d{8})',block,re.M)
        if not m or m[1]<cut and 'RRULE' not in block and 'RECURRENCE-ID' not in block and 'RDATE' not in block:continue
        # Reminders inside an entry have fields with the same names.
        block=re.sub(r'BEGIN:VALARM.*?END:VALARM\s*','',block,flags=re.S);f={};skip=[];extra=[]
        for k,s,v in fields(block):
            if k in ('EXDATE','RDATE'):
                for a in v.split(','):
                    if len(a)>=8 and a[:8].isdigit():(skip if k=='EXDATE' else extra).append((a,s))
            else:f.setdefault(k,(v,s))
        try:out_=read(f,skip,extra,zones,begin,end,far)
        except (ValueError,KeyError,IndexError,OverflowError):continue
        if 'RECURRENCE-ID' in f:
            v,s=f['RECURRENCE-ID'];moved.add((f.get('UID',('',))[0],zones.stamp(naive(v),'UTC' if v.endswith('Z') else s.get('TZID',''))))
            out+=[(None,a) for a in out_]
        else:series+=[(f.get('UID',('',))[0],a) for a in out_]
    rows=[a for _,a in out]+[a for uid,a in series if (uid,a['start']) not in moved]
    return sorted({(a['start'],a['title']):a for a in rows}.values(),key=lambda a:a['start'])
def read(f,skip,extra,zones,begin,end,far):
    v,s=f['DTSTART'];zone='UTC' if v.endswith('Z') else s.get('TZID','')
    if len(v)<15 or f.get('STATUS',('',))[0]=='CANCELLED':return []
    first=naive(v);start=zones.stamp(first,zone)
    if 'DTEND' in f:e,q=f['DTEND'];long=zones.stamp(naive(e),'UTC' if e.endswith('Z') else q.get('TZID',zone))-start
    elif 'DURATION' in f:
        m=re.match(r'P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?',f['DURATION'][0]);long=sum(int(a or 0)*b for a,b in zip(m.groups(),(604800,86400,3600,60))) if m else 0
    else:long=0
    gone={zones.stamp(naive(a),'UTC' if a.endswith('Z') else q.get('TZID',zone)) for a,q in skip if len(a)>=15};gonedays={a for a,q in skip if len(a)<15};times=[]
    if 'RRULE' in f and 'RECURRENCE-ID' not in f:
        rule=f['RRULE'][0];m=re.search(r'UNTIL=(\w+)',rule,re.I);last=None
        if m:last=zones.stamp(naive(m[1]),'UTC' if m[1].endswith('Z') else zone)+(86399 if len(m[1])<15 else 0)
        for a in repeat(re.sub(r';?UNTIL=\w+','',rule,flags=re.I),first,far):
            t=zones.stamp(a,zone)
            if t>end or last is not None and t>last:break
            if t+long>=begin:times.append((t,a))
    elif start+long>=begin and start<=end:times=[(start,first)]
    times+=[(zones.stamp(naive(a),'UTC' if a.endswith('Z') else q.get('TZID',zone)),naive(a)) for a,q in extra if len(a)>=15]
    if not times:return []
    get=lambda k:words(f.get(k,('',))[0]);name,link=room(*(get(k) for k in ('X-GOOGLE-CONFERENCE','X-MICROSOFT-SKYPETEAMSMEETINGURL','X-MICROSOFT-ONLINEMEETINGEXTERNALLINK','CONFERENCE','URL','LOCATION','DESCRIPTION')))
    title=' '.join(get('SUMMARY').split())[:120] or 'Meeting'
    return [dict(start=t,end=t+long,title=title,room=name,link=link) for t,a in times if begin<=t+long and t<=end and t not in gone and a.strftime('%Y%m%d') not in gonedays]
def day(text):
    """The date a value of an all-day entry means. Some programs write a local midnight as UTC."""
    if text.endswith('Z') and text[9:15]!='000000':return QDateTime.fromSecsSinceEpoch(int(naive(text).replace(tzinfo=dt.timezone.utc).timestamp())).date().toPython()
    return naive(text[:8]).date()
def whole(text,begin,end):
    """Entries without a time that touch the dates between two moments: first date, last date, title. A date is the same date in every zone."""
    one=dt.timedelta(1);a,b=(dt.datetime.fromtimestamp(t).date() for t in (begin,end));out=set();moved=set();series=[]
    for block in re.findall(r'BEGIN:VEVENT(.*?)END:VEVENT',text,re.S):
        timed=not re.search(r'^DTSTART[^:\r\n]*:\d{8}\r?$',block,re.M);change='RECURRENCE-ID' in block
        if timed and not change:continue
        f={};skip=set();extra=set()
        try:
            for k,_,v in fields(re.sub(r'BEGIN:VALARM.*?END:VALARM\s*','',block,flags=re.S)):
                if k in ('EXDATE','RDATE'):(skip if k=='EXDATE' else extra).update(day(c) for c in v.split(',') if c[:8].isdigit())
                else:f.setdefault(k,v)
            uid=f.get('UID','')
            # One date of a series that was moved, cancelled or got a time leaves the series.
            if change:moved.add((uid,day(f['RECURRENCE-ID'])))
            if timed or f.get('STATUS')=='CANCELLED':continue
            first=day(f['DTSTART']);long=1;m=re.match(r'P(?:(\d+)W)?(?:(\d+)D)?',f.get('DURATION',''))
            # The end of the file format is the day after the last one.
            if re.match(r'\d{8}',f.get('DTEND','')):long=(day(f['DTEND'])-first).days
            elif m:long=int(m[1] or 0)*7+int(m[2] or 0)
            more=one*(max(1,long)-1);starts={first}|extra
            if 'RRULE' in f and not change:
                rule=f['RRULE'];m=re.search(r'UNTIL=(\w+)',rule,re.I);stop=min(b,day(m[1])) if m else b;starts=set(extra)
                for c in repeat(re.sub(r';?UNTIL=\w+','',rule,flags=re.I),dt.datetime.combine(first,dt.time()),dt.datetime.combine(stop,dt.time())):
                    if c.date()>stop:break
                    starts.add(c.date())
            title=' '.join(words(f.get('SUMMARY','')).split())[:120] or 'All day'
            rows=[(c,c+more,title) for c in starts if c<=b and c+more>=a and c not in skip]
        except (ValueError,KeyError,IndexError,OverflowError):continue
        if change:out.update(rows)
        else:series+=[(uid,r) for r in rows]
    return sorted(out|{r for uid,r in series if (uid,r[0]) not in moved})
def links(text):
    """Calendar links from what the user pasted. Only encrypted addresses are accepted."""
    found=re.findall(r'(?:https|webcals?)://[^\s<>"]+',text,re.I);return list(dict.fromkeys(re.sub(r'^webcals?://','https://',a,flags=re.I) for a in found))[:5]
def fetch(urls,kept,now=None):
    """Read every calendar. Returns the entries of the next days and what to remember for the next time."""
    from urllib.request import Request,urlopen
    from urllib.error import HTTPError
    now=now or time.time();rows=[];keep={}
    for url in urls:
        tag,text=kept.get(url,('',''));head={'User-Agent':'DriftDesktop','Accept':'text/calendar'}
        if tag and text:head['If-None-Match']=tag
        try:
            with urlopen(Request(url,headers=head),timeout=20) as r:
                if urlsplit(r.url).scheme!='https':raise ValueError('The calendar link is not private.')
                raw=r.read(20_000_001)
                if len(raw)>20_000_000:raise ValueError('This calendar is too large.')
                tag,text=r.headers.get('ETag') or '',raw.decode('utf8','replace')
        except HTTPError as ex:
            if ex.code!=304:raise ValueError('The calendar link no longer works. Copy it again.' if ex.code in (401,403,404,410) else 'The calendar did not answer.') from None
        if 'BEGIN:VCALENDAR' not in text[:2000]:raise ValueError('This link is a web page. Use the one that ends in .ics.')
        keep[url]=(tag,text);rows+=parse(text,now-3600,now+8*86400)
    # The same meeting in two calendars is one meeting. The entry with a link wins.
    same={}
    for a in rows:
        k=key(a)
        if k not in same or a['link'] and not same[k]['link']:same[k]=dict(a,key=k)
    return sorted(same.values(),key=lambda a:a['start']),keep
def key(row):
    """A name for this meeting that stays the same after every reading and tells nothing about it."""
    return 'm:'+hashlib.sha256(f"{round(row['start'])}|{row['title']}".encode('utf8','replace')).hexdigest()[:10]
def look(urls,kept):
    """One round for the worker thread: the meetings of the next days, and the all-day entries from 1 January to a year ahead."""
    rows,kept=fetch(urls,kept);now=dt.datetime.now();a,b=dt.datetime(now.year,1,1).timestamp(),now.timestamp()+370*86400
    return urls,rows,kept,sorted({d for _,text in kept.values() for d in whole(text,a,b)})

class Meetings:
    key=staticmethod(key)
    def __init__(self,hub):
        self.h=hub;self.o=hub.o;self.file=hub.path.with_name('calendar.bin');self.rows=[];self.days=[];self.kept={};self.error='';self.told=set();self.due=0;self.card=None;self.checked=0
        self.urls=links(bridge.unseal(self.file)) if self.file.exists() else []
    def change(self,text):
        """Save what the user pasted. Returns a sentence for the settings page."""
        urls=links(text)
        if text.strip() and not urls:return 'That is not a calendar link. It starts with https:// and ends in .ics.'
        try:bridge.seal('\n'.join(urls),self.file)
        except OSError:
            return 'That calendar link could not be saved securely. Your existing settings are unchanged.'
        self.urls=urls;self.rows=[];self.days=[];self.kept={};self.error='';self.due=0;self.checked=0
        return 'Looking for meetings…' if urls else ''
    def tick(self,now):
        if not self.urls:return
        self.recount(now)
        if now>=self.due:self.due=now+600;urls,kept=self.urls,self.kept;self.h.job('meetings',lambda:look(urls,kept))
        lead=self.o['meetLead']
        if not lead:return
        for a in self.rows:
            key=(a['start'],a['title']);gap=a['start']-now
            if gap>lead*60+1:break
            if -120<gap and key not in self.told and not self.h.quiet:self.told.add(key);self.remind(a,now)
    def got(self,v,err):
        self.checked=time.time()
        if err:self.error=str(err) if isinstance(err,ValueError) else 'The calendar could not be reached. Drift will try again.';self.due=min(self.due,time.time()+120);return
        urls,rows,kept,days=v
        if urls==self.urls:self.rows,self.kept,self.days,self.error=rows,kept,days,''
    def find(self,key):
        """The meeting with this name, or None when it is over or was changed."""
        return next((a for a in self.rows if self.key(a)==key),None)
    def next(self,now=None,timed=3600*18):
        """The meeting that runs now or comes next."""
        now=now or time.time();return next((a for a in self.rows if a['end']>now+60 and a['start']-now<timed),None)
    def remind(self,a,now):
        s=self.h.Signal('note','Calendar',a['title'],self.line(a,now),seconds=max(60,a['start']-now+120))
        s.icon='Meeting' if a['link'] else 'Calendar';s.buttons=(('join','Join'),) if a['link'] else ()
        s.act=lambda choice:self.join(a) if choice=='join' else choice=='open' and not a['link'] and self.show()
        self.card=s;s.meet=a;self.h.relay.push(s)
    def line(self,a,now):
        gap=math.ceil((a['start']-now)/60);t=lambda n:clocktext(self.o,dt.datetime.fromtimestamp(n),False)
        return f"{'Now' if gap<1 else f'In {gap} min'}  ·  {t(a['start'])} to {t(a['end'])}"+(f"  ·  {a['room']}" if a['room'] else '')
    def recount(self,now):
        """The minutes on the card count down."""
        s=self.card
        if not s:return
        if s not in self.h.relay.items:self.card=None;return
        text=self.line(s.meet,now)
        if text!=s.body:s.body=text;self.h.refresh()
    def show(self):
        i=self.h.current()
        if i:i.showpanel('Calendar')
    def join(self,a):
        # Checked again right before opening.
        if a['link'] and room(a['link'])[1]==a['link']:QDesktopServices.openUrl(QUrl(a['link']))
