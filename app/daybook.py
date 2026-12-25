"""The log of the days: what was done and when, how long somebody worked and rested, what else was counted, what was spent and for dinner, and a line or a page about the day. Also the goals, the trackers, the things at home, the money, the books and the settings of the planner.
All of it lives in planner.json beside the settings. A tick that is taken back leaves the log, a task that is removed does not. A file that cannot be read is kept under another name, never written over."""
from core import *
from tasks import isdate
import atexit,math,re,threading
EARLY=18000   # Until five in the morning, in seconds, a tick counts for the evening before.
PARTS=dict(home=('items','lists'),money=('jars',),books=('list',))   # What home.py keeps here, and the lists in it.
blank=lambda:dict(done=[],focus=0,water=0,rest=0,line='',track={},page='')
number=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and -1e15<v<1e15
amount=lambda v,most=86400:int(min(v,most)) if number(v) and v>0 else 0
plain=lambda text:' '.join(re.sub(r'[\x00-\x1f\x7f-\x9f]',' ',str(text)).split())[:200]
ident=lambda v:isinstance(v,str) and 0<len(v)<=40 and v.isascii() and v.isalnum()
worth=lambda v:isinstance(v,bool) or number(v) or isinstance(v,list) and len(v)==2 and all(type(a) is int and number(a) for a in v)   # What a tracker may write down for a day.
midnight=lambda iso:dt.datetime.fromisoformat(iso).timestamp()
def written(text):
    """A page of the journal: its lines stay, other control characters and halves of letters go. Nothing but spaces is nothing."""
    text=re.sub(r'\r\n?|[\u2028\u2029]','\n',str(text)).replace('\t',' ');text=re.sub('[\x00-\x09\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ufeff\ud800-\udfff]','',text)[:20000];return text if text.strip() else ''
def filed(day):
    """A day as it stands in the file. Without the parts that are empty and were not there in the first version."""
    return json.dumps({k:v for k,v in day.items() if v or k not in ('track','page','spent','meal')})
key=lambda iso:dt.date.fromisoformat(str(iso)).isoformat()   # A date that is none is a mistake in the program, so this may fail.
def paid(a):
    """A line of what was spent on a day: its id, the amount, what kind it is and a few words."""
    return isinstance(a,list) and len(a)>3 and ident(a[0]) and number(a[1]) and 0<round(a[1],2)<=1e9 and isinstance(a[2],str) and isinstance(a[3],str)
def mend(day):
    """A day as it should be, and whether something in it made no sense. Parts from a later version stay."""
    text=lambda v:isinstance(v,str);fine=dict(done=lambda v:isinstance(v,list),line=text,page=text,track=lambda v:isinstance(v,dict));new={**blank(),**day};hurt=False
    for k,v in blank().items():
        if not fine.get(k,lambda v:number(v) and v>=0)(new[k]):new[k]=v;hurt=True
    done=[a for a in new['done'] if isinstance(a,list) and len(a)>3 and isinstance(a[0],str) and isinstance(a[1],str) and number(a[2]) and 0<a[2]<1e11 and number(a[3])]
    if not isinstance(new.get('meal',''),str):del new['meal'];hurt=True
    if 'spent' in new:
        rows=new['spent'];new['spent']=[a for a in rows if paid(a)] if isinstance(rows,list) else [];hurt|=new['spent']!=rows
    track={k:v for k,v in new['track'].items() if ident(k) and worth(v)};return {**new,'done':done,'track':track},hurt or len(done)<len(new['done']) or len(track)<len(new['track'])
def sound(part,lists):
    """A part of the file as it should be: its lists have rows, its tables are tables. Says whether something in it made no sense."""
    hurt=False
    for k in lists:
        if k in part:
            rows=part[k];part[k]=[a for a in rows if isinstance(a,dict)] if isinstance(rows,list) else [];hurt|=part[k]!=rows
    for k in ('budgets','seen'):
        if k in part and not isinstance(part[k],dict):del part[k];hurt=True
    return hurt
def joined(file,mine,lists):
    """Two states of a part as one. What is in the book already goes over what is in the file."""
    name=lambda a:a['id'] if isinstance(a.get('id'),str) else None;new={**file,**mine}
    for k in lists:
        have={name(a) for a in mine.get(k,())}-{None};rows=[a for a in file.get(k,()) if name(a) not in have]+[*mine.get(k,())]
        if rows or k in new:new[k]=rows
    return {**new,**{k:{**file.get(k,{}),**mine.get(k,{})} for k in ('budgets','seen') if k in new}}
def aside(path,raw):
    """Keep a damaged file whole, under a name that is still free. Gives its place, or None when that cannot be done."""
    for n in range(1,1000):
        to=path.with_name(f"{path.stem}.broken-{dt.date.today().isoformat()}{f'-{n}' if n>1 else ''}.json")
        try:f=open(to,'xb')
        except FileExistsError:continue
        except OSError:return None
        try:
            with f:f.write(raw)
            return to
        except OSError:to.unlink(missing_ok=True);return None
def light(day,focus):
    """How bright a day is, from 0 to 100: things done, focus and rest together. The first hour counts for more than the fifth."""
    n=focus/60+day['rest']/40
    for a in day['done']:n+=8+min(480,max(0,a[3]))/5
    return max(10,round(100*(1-math.exp(-n/90)))) if n>=1 else 0
class Daybook:
    def __init__(self,path,focuslog={}):
        self.path=Path(path);self.log=focuslog;self.days={};self.goals=[];self.trackers=[];self.look={};self.home,self.money,self.books={},{},{};self.more=dict(v=1);self.ok=True;self.turn=0;self.changes=[];self.index=None   # turn: another number after every change. changes: the days that changed, one after the other. index: what trackers.py has counted here.
        self.sums=0;self.sight={}   # sums: another number after every change of what was counted or spent. sight: what home.py has made of its parts. These are new ones after a change.
        self.job=0,();self.wrote=0;self.busy=False;self.gate,self.disk=threading.Condition(),threading.Lock();self.thread=None;self.texts={};self.heard=lambda fine:None   # job: the newest state that has to be written, and its number. wrote: the number of the last one that was. heard: is told when the thread could not write.
        self.lines={};self.blocks={};self.news=set();self.glow={};self.told=self.head();self.open=self.load()   # lines: the days as they stand in the file, by month. blocks: whole months of it. glow: their lights. So a tick costs little, also after ten years.
        if self.told is None:self.save()
    # Reading
    def load(self):
        """False when the file is there but cannot be opened now. What is in the book already goes over what is in the file."""
        try:raw=self.path.read_bytes()
        except FileNotFoundError:return True
        except OSError:return False
        try:data=json.loads(raw)
        except (ValueError,RecursionError):data=None
        hurt=not isinstance(data,dict);data={} if hurt else data;days,goals,look,trackers={},[],{},[];parts={k:{} for k in PARTS}
        for k,v in dict(days=days,goals=goals,look=look,trackers=trackers,**parts).items():
            part=data.pop(k,v)
            if not isinstance(part,type(v)):hurt=True;continue
            v.update(part) if isinstance(v,dict) else v.extend(part)
        for iso,day in list(days.items()):
            if isdate(iso) and isinstance(day,dict):days[iso],bad=mend(day);hurt|=bad
            else:del days[iso];hurt=True
        for part in (goals,trackers):
            if any(not isinstance(a,dict) for a in part):part[:]=[a for a in part if isinstance(a,dict)];hurt=True
        for k,v in parts.items():hurt|=sound(v,PARTS[k])
        if hurt and not aside(self.path,raw):return False
        self.told=None if hurt else self.head(goals,look,trackers,parts);self.turn+=1;self.more.update(data)
        for iso,day in days.items():
            mine=self.days.get(iso)
            if mine:
                more={};a,b=day.get('spent') or [],mine.get('spent') or [];have={c[0] for c in b};track={**day['track'],**(mine.get('track') or {})};p,q=day['track'].get('money'),(mine.get('track') or {}).get('money')
                if a or b:more['spent']=[c for c in a if c[0] not in have]+b
                if number(p) and number(q):track['money']=round(p+q,2)   # Both are true: one was spent before and the other since then.
                if mine.get('meal') or day.get('meal'):more['meal']=mine.get('meal') or day['meal']
                have={a[0] for a in mine['done']};day={**day,'done':sorted([a for a in day['done'] if a[0] not in have]+mine['done'],key=lambda a:a[2]),'focus':max(day['focus'],mine['focus']),'water':mine['water'] or day['water'],'rest':day['rest']+mine['rest'],'line':mine['line'] or day['line'],'track':track,'page':mine.get('page') or day['page'],**more}
            self.days[iso]=day;self.changes.append(iso);self.lines.setdefault(iso[:7],{})[iso]=filed(day);self.glow.pop(iso,None)
        self.blocks.clear();self.sums+=1;name=lambda a:a['id'] if isinstance(a.get('id'),str) else None
        for mine,part in ((self.goals,goals),(self.trackers,trackers)):have={name(a) for a in mine}-{None};mine[:0]=[a for a in part if name(a) not in have]
        for k,v in parts.items():setattr(self,k,joined(v,getattr(self,k),PARTS[k]))
        self.look.update({k:v for k,v in look.items() if k not in self.look});return True
    # A day
    def day(self,iso):
        """A copy, with the focus Drift has noted by itself. focus and rest are seconds."""
        iso=key(iso);a=self.days.get(iso) or blank();return dict(done=[b[:4] for b in a['done']],focus=max(int(a['focus']),amount(self.log.get(iso))),water=a['water'],rest=a['rest'],line=a['line'],track={k:v[:] if isinstance(v,list) else v for k,v in (a.get('track') or {}).items()},page=a.get('page') or '')
    def put(self,iso,**new):
        """A day that changes is a new one, so whoever kept the old one can see that."""
        iso=key(iso);day=self.days.get(iso) or blank()
        if any(day.get(k)!=v for k,v in new.items()):self.sums+=any((day.get(k) or None)!=(new[k] or None) for k in ('track','spent') if k in new);self.days[iso]={**day,**new};self.turn+=1;self.changes.append(iso);self.news.add(iso);self.glow.pop(iso,None)
    def mark(self,id,title,epoch,mins):
        """Done, at that second. The same task on the same day is there once. When it was done after midnight and now again, the first time was for the evening before and goes there."""
        day=dt.datetime.fromtimestamp(epoch).date();iso=day.isoformat();old=self.days.get(iso) or blank();id=str(id);before=(day-dt.timedelta(1)).isoformat();was=next((a for a in old['done'] if a[0]==id),None);five=midnight(iso)+EARLY
        if was and was[2]<five<=epoch:
            eve=(self.days.get(before) or blank())['done']
            if all(a[0]!=id for a in eve):self.put(before,done=eve+[was])
        elif epoch<five and before in self.days:self.put(before,done=[a for a in self.days[before]['done'] if a[0]!=id or a[2]!=int(epoch)])   # Taken back, so it stands where it was.
        self.put(iso,done=sorted([a for a in old['done'] if a[0]!=id]+[[id,plain(title),int(epoch),amount(mins,480)]],key=lambda a:a[2]))
    def unmark(self,id,iso):self.put(iso,done=[a for a in (self.days.get(key(iso)) or blank())['done'] if a[0]!=id])
    def count(self,iso,*,focus=None,water=None,rest=None,line=None,page=None):self.put(iso,**{k:amount(v,100000 if k=='water' else 86400) for k,v in dict(focus=focus,water=water,rest=rest).items() if v is not None},**({} if line is None else dict(line=plain(line))),**({} if page is None else dict(page=written(page))))
    def rested(self,iso,seconds):self.put(iso,rest=amount((self.days.get(key(iso)) or blank())['rest']+amount(seconds)))
    def value(self,iso,id):v=((self.days.get(key(iso)) or {}).get('track') or {}).get(id);return v[:] if isinstance(v,list) else v
    def write(self,iso,id,value):
        """What a tracker has for that day, None takes it away: nothing written is not the same as 0. Gives what stood there."""
        old=self.value(iso,id);track={k:v for k,v in ((self.days.get(key(iso)) or {}).get('track') or {}).items() if k!=id}
        if value is not None:
            if not ident(id) or not worth(value):raise ValueError(id)
            track[id]=value
        self.put(iso,track=track);return old
    # The year
    def shine(self,iso):
        focus=self.log.get(iso);was=self.glow.get(iso)
        if not was or was[0]!=focus:day=self.days.get(iso) or blank();was=self.glow[iso]=focus,light(day,max(day['focus'],amount(focus)))
        return was[1]
    def lit(self,start=''):
        return {iso:n for iso in {*self.days,*self.log} if iso.startswith(start) and (iso in self.days or isdate(iso)) and (n:=self.shine(iso))}
    def lights(self,year):
        first=dt.date(year,1,1);out=[0]*(dt.date(year+1,1,1)-first).days
        for iso,n in self.lit(f'{year}-').items():out[(dt.date.fromisoformat(iso)-first).days]=n
        return out
    def first(self):
        """The first day that has a light, or nothing."""
        return min(self.lit(),default='')
    # Writing
    @property
    def sent(self):return self.job[0]
    def head(self,goals=None,look=None,trackers=None,parts=None):
        """Everything but the days, as it stands in the file. What is empty and was not there in the first version is left out, and a part that is still the same is not put into words again."""
        if parts is None:goals,look,trackers,parts=self.goals,self.look,self.trackers,{k:getattr(self,k) for k in PARTS}
        out=['"goals":'+json.dumps(goals),'"look":'+json.dumps(look)]+['"trackers":'+json.dumps(trackers)]*bool(trackers)
        for k,v in parts.items():
            if v:
                a=self.texts.get(k)
                if not a or a[0] is not v:a=self.texts[k]=v,f'"{k}":{json.dumps(v)}'
                out.append(a[1])
        return ',\n'.join(out)
    def save(self,wait=True):
        """Only when something changed. The old file is there until the new one is complete, whatever happens. True when everything is on the disk.
        Without wait a thread of its own does the writing, because a disk may take a tenth of a second and Drift draws meanwhile. True then means that nothing speaks against it: when it fails, heard is told, and from then on everybody waits until it works again. The newest state always wins."""
        if not self.open:self.open=self.load()   # It could not be read when Drift started, so what is in it is not known yet.
        try:
            if not self.open:raise ValueError
            head=self.head()
            if head!=self.told or self.news:
                self.turn+=head!=self.told
                for iso in self.news:self.lines.setdefault(iso[:7],{})[iso]=filed(self.days[iso]);self.blocks.pop(iso[:7],None)
                for month in self.lines.keys()-self.blocks.keys():self.blocks[month]=',\n'.join(f'"{iso}":{line}' for iso,line in sorted(self.lines[month].items()))
                text=json.dumps(self.more)[:-1]+',\n'+head+',\n"days":{\n',[self.blocks[month] for month in sorted(self.blocks)]   # The thread puts it together, after years that is most of the work.
                with self.gate:self.job=self.job[0]+1,text
                self.told=head;self.news.clear()
        except (TypeError,ValueError):self.ok=False;return False
        if wait or not self.ok:return self.flush(2. if wait else .04)
        with self.gate:self.busy=self.wrote<self.job[0];self.gate.notify()
        if not self.thread:atexit.register(self.flush)   # Whoever ends without a word loses nothing either.
        if not self.thread or not self.thread.is_alive():self.thread=threading.Thread(target=self.run,name='daybook',daemon=True);self.thread.start()
        return True
    def run(self):
        """The thread: whenever there is something newer, write the newest."""
        while True:
            with self.gate:
                while not self.busy:self.gate.wait()
            fine=self.flush(2.)
            with self.gate:self.busy=fine and self.wrote<self.job[0]
            if not fine:
                try:self.heard(False)
                except RuntimeError:pass   # Drift itself is gone already.
    def flush(self,patience=2.):
        """Write what is not written yet. True when everything is on the disk. Nobody writes while somebody else does. Patience is how long another program may hold the file, in seconds."""
        with self.disk:
            n,text=self.job
            if n>self.wrote:
                self.ok=self.onto(text,patience)
                if self.ok:self.wrote=n
            else:self.ok=True
            return self.ok
    def onto(self,text,patience):
        tmp=self.path.with_suffix('.tmp');end=time.monotonic()+patience
        try:
            with open(tmp,'w',encoding='utf8') as f:f.write(text[0]+',\n'.join(text[1])+'\n}}');f.flush();os.fsync(f.fileno())   # On the disk before it takes the name, for the case that the power fails.
            while True:   # Something that looks at new files, or a backup, may hold it for a moment.
                try:os.replace(tmp,self.path);break
                except PermissionError:
                    if time.monotonic()>=end:raise
                    time.sleep(.01)
            return True
        except OSError:
            try:tmp.unlink(missing_ok=True)
            except OSError:pass
            return False
