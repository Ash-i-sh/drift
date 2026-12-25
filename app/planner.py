"""The link between Drift and the window of the planner. The window is a program of its own, started by Drift, and both talk over its input and output, one JSON message in a line. No port and no address, so nothing else can listen.
Drift's tasks and settings are only touched on the main thread. Starting the program, reading and writing have threads of their own, so a window that hangs never holds Drift."""
import datetime as dt,importlib.util,json,marshal,re,subprocess,sys,threading,time,unicodedata
from collections import OrderedDict,deque
from contextlib import contextmanager
from pathlib import Path
from PySide6.QtCore import QCoreApplication,QDeadlineTimer,QEvent,QLocale,QObject,QTimer,QUrl,Qt,Signal
from PySide6.QtGui import QDesktopServices,QGuiApplication
import daybook,home,report,skyclock,tasks,trackers,year
from core import WIN,clocktext
from trackers import ODD,clean
LINE=65536                       # The longest line the page may send, in bytes.
SLICE=.0012                      # So long one piece of work may hold the main thread, in seconds. The next piece waits for its turn.
MOST=200                         # Open tasks, and commands within ten seconds.
ORDER='tasks','saved','water','timer','song','look','day','meetings','days','sky','year','life','home','money','books','week','goals','journal','lines'
NOW=frozenset(('saved','water','timer','song','look'))   # So small that they are simply made again and compared.
MICROSOFT='https://developer.microsoft.com/microsoft-edge/webview2/'
CALLS=re.compile(r'zoom|teams|facetime|discord|skype|webex|slack|whatsapp|telegram|signal|chrome|edge|firefox|brave|opera|vivaldi',re.I)   # Programs people talk through, also in a browser.
UNSAVED='Not saved. The disk may be full.';HELD='Not saved yet. Another program is using the file with your tasks.';GONE='That one is no longer there.';CHANGED='It was changed since then.'
LINK=re.compile(r'(?:\b[a-z][a-z0-9+.-]*://|\bwww\.)[^\s<>"\')\]]+',re.I)
class Refused(Exception):
    """What the page asked for was not done, or, with data, done and not saved."""
    def __init__(self,code,say='',data=None):super().__init__(code);self.code,self.say,self.data=code,say,data
class Missing(Exception):
    """There is no program to start. The text says why, for people."""
def titled(text):
    """The title of a meeting without a link that somebody wrote into it."""
    return clean(re.sub(r'\(\s*\)|\[\s*\]|<\s*>',' ',LINK.sub('',text if isinstance(text,str) else ''))) or 'Meeting'
def folder():
    """planner/ with the page: beside the app in the package, or in the project."""
    here=Path(__file__).resolve();return next((a for a in (here.with_name('planner'),here.parents[1]/'planner') if (a/'web/index.html').is_file()),None)
def program():
    """The program of the window, or None."""
    a=folder();return a and next((p for p in (a/'DriftPlanner.exe',a.parent/'dist/planner-window/DriftPlanner.exe') if p.is_file()),None)
def built(old):
    """In the folder of a developer the program is made on the spot, when it is missing or older than its source."""
    make=folder().parent/'build/planner_host.py';source=folder()/'host/Planner.cs'
    if not make.is_file() or old and (not source.is_file() or old.stat().st_mtime>=source.stat().st_mtime):return old
    try:
        host=sys.modules.get('planner_host')
        if not host:spec=importlib.util.spec_from_file_location('planner_host',make);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
        return Path(host.build(folder().parent/'dist/planner-window')[0])
    except SystemExit as ex:why=str(ex)
    except StopIteration:why='The planner window has to be built first, and the compiler of Windows was not found.'
    except (OSError,subprocess.SubprocessError):why='The planner window could not be built. Try python build/planner_host.py to see why.'
    if old:return old
    raise Missing(why)
def land():
    """The land this computer is set to, for the holidays of somebody who named no city."""
    try:return QLocale.territoryToCode(QLocale.system().territory())
    except Exception:return ''
@contextmanager
def known():
    """These tasks were looked at a moment ago and are whole. The rules look at each of them several times more, and that would be most of the work."""
    look=tasks.info;tasks.info=lambda row:row[3]
    try:yield
    finally:tasks.info=look
class Step:
    """One thing a command wrote, for undo. get() is what stands there now, put(old) writes what was there before."""
    __slots__='get','put','old','new'
    def __init__(self,get,put,old):self.get,self.put,self.old=get,put,old;self.new=get()
    def back(self):
        """Only while it still is as the command left it: what somebody did since then stays."""
        if self.get()!=self.new:return False
        self.put(self.old);return True
whole=lambda v,a,b:type(v) is int and a<=v<=b
date=lambda v:tasks.isdate(v) and '2000'<=v[:4]<'2100'
name=lambda v:isinstance(v,str) and 0<len(v)<=40 and v.isascii() and v.isalnum()
plain=lambda v,most:isinstance(v,str) and len(v)<=most and v.isprintable()
def no(v):raise ValueError(v)
class Child:
    """One run of the program. What happens to it goes to heard(child, kind, what), from a thread of its own: up, word, page, over."""
    def __init__(self,command,heard):
        self.command,self.heard=command,heard;self.proc=None;self.pid=0;self.box=[];self.new=threading.Condition();self.ended=False;self.over=threading.Event();threading.Thread(target=self.live,name='planner',daemon=True).start()
    def say(self,kind,what=None):
        try:self.heard(self,kind,what)
        except RuntimeError:pass   # Drift itself is gone already.
    def live(self):
        code=None;why=''
        try:
            line,room=self.command()   # In the folder of a developer this may take a few seconds.
            if self.ended:return
            p=self.proc=subprocess.Popen(line,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=room,creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0);self.pid=p.pid
            threading.Thread(target=self.write,args=(p.stdin,),name='planner write',daemon=True).start();self.say('up')
            self.read(p.stdout);code=p.wait()
        except Missing as ex:why=str(ex)
        except OSError:why='The planner window could not be started.'
        finally:self.put(None);self.over.set();self.say('over',(code,why))
    def read(self,f):
        while line:=f.readline(LINE+1):
            if len(line)>LINE and line[-1:]!=b'\n':   # Too long, so it is passed over up to its end.
                while line and line[-1:]!=b'\n':line=f.readline(LINE)
                self.say('word','refused');continue
            line=line.strip()
            if line[:1]==b'!':self.say('word',line[1:200].decode('utf8','replace'))
            elif line:
                try:m=json.loads(line,parse_constant=no)
                except (ValueError,RecursionError):continue
                if isinstance(m,dict):self.say('page',m)
    def write(self,f):
        try:
            while True:
                with self.new:
                    while not self.box:self.new.wait()
                    text=self.box.pop(0)[1]
                if text is None:break
                f.write(text.encode()+b'\n');f.flush()
        except (OSError,ValueError):pass
        finally:
            try:f.close()
            except (OSError,ValueError):pass
    def put(self,text,name=''):
        """One line for the window. A topic that still waits here gives way to its newer self, so a window that does not read costs no memory."""
        with self.new:
            if name:self.box[:]=[a for a in self.box if a[0]!=name and (name!='all' or not a[0])]
            self.box.append((name,text));self.new.notify()
    def end(self):
        with self.new:self.ended=True;self.box[:]=[('','!close'),('',None)];self.new.notify()
    def kill(self):
        if self.proc and self.proc.poll() is None:self.proc.kill()
class Card:
    """One task as the page has it, and what is known about it for today."""
    __slots__='row','text','group','due','near','done','ahead','there'   # ahead: the days of the coming week it belongs to, there: what it looks like on them.
class Planner(QObject):
    said=Signal(object,str,object);WAIT=25000,10000   # So long it may take until a window that is still starting, or one that is there, does what it was told.
    def __init__(self,hub,book):
        super().__init__(hub if isinstance(hub,QObject) else None);self.h,self.book=hub,book;self.child=None;self.up=self.shown=self.awake=False;self.want=None   # want: where to go, set right before open().
        self.wish=None;self.tries=0;self.again=False;self.cannot='';self.failed=0.;self.log=deque(maxlen=60);self.session=None;self.paused=-1e9
        self.rev=0;self.first=False;self.where=None;self.keys={};self.told={};self.due={};self.part=None;self.cards={};self.ids=();self.stale={};self.stamp=None;self.rows=0;self.held={};self.count=0;self.now=dt.datetime.now();self.past=None
        self.said_=None,{};self.answers=OrderedDict();self.times=deque();self.undos=OrderedDict();self.token=0;self.paged=None;self.lit={};self.litmark=None;self.litn=0;self.fresh=set();self.seven={};self.today=None
        def timer(ms,fn,once=True):t=QTimer(self);t.setSingleShot(once);t.setInterval(ms);t.timeout.connect(fn);return t
        self.soon=timer(40,self.begin);self.turn=timer(0,self.work);self.later=timer(900,self.calm);self.pulse=timer(1000,self.beat,False);self.unused=timer(180000,self.unneeded);self.mute=timer(0,self.frozen)
        self.said.connect(self.hear,Qt.QueuedConnection)
    # The window
    def command(self):
        """What to start and in which folder. Runs on the thread of the child."""
        exe=folder() and built(program())
        if not exe:raise Missing('The planner window is missing in this copy of Drift.')
        room=self.h.path.resolve().parent/'planner';room.mkdir(parents=True,exist_ok=True);return [str(exe),'--data',str(room),'--page',str(folder()/'web'),'--hidden','1'],str(room)
    def ready(self):
        """Start it where nobody sees it. No harm when it runs."""
        if self.child:
            if self.child.ended:self.again=True
            elif self.unused.isActive():self.unused.start()
        elif self.wish or not self.cannot and time.time()-self.failed>60:self.start()
    def start(self):
        self.again=False;self.log.clear();self.child=Child(self.command,self.said.emit)
    def open(self,screen):
        """Show it on that screen, as soon as it is there. Fails when it is known that there is nothing to show."""
        want,self.want=self.want,None
        if self.cannot:why,self.cannot=self.cannot,'';self.tell_why(why);raise RuntimeError('the window is missing')   # The next click tries again.
        g,r=screen.geometry(),screen.devicePixelRatio() if WIN else 1;self.wish=dict(x=g.x(),y=g.y(),w=round(g.width()*r),h=round(g.height()*r)),want,screen;self.tries=1;self.unused.stop()
        if self.child and not self.child.ended:self.reveal()
        else:self.ready()
    def reveal(self):
        """Its first picture may still be on the way, the window itself comes at once."""
        c=self.child
        if not c.pid:return
        if WIN and QGuiApplication.platformName()!='offscreen':
            import ctypes;ctypes.windll.user32.AllowSetForegroundWindow(c.pid)
        c.put('!show '+json.dumps(self.wish[0]));self.limit();self.awake=True;self.where=self.wish[1]
        if self.up and not self.first:self.guide();self.begin()
    def guide(self):
        """Tell the page where to go, when somebody came for something."""
        if self.where:self.child.put(json.dumps(dict(self.where,t='open')))
        self.where=None
    def hide(self):
        if self.child:self.child.put('!hide')
    def unneeded(self):
        if self.child and not self.shown and not self.wish:self.child.end();self.limit()
    def limit(self):
        if not self.mute.isActive():self.mute.start(self.WAIT[self.up])   # Pressing again does not make it wait longer.
    def frozen(self):
        """It does not answer any more. When it has ended, lost() starts another one or says so."""
        if self.child:report.note('planner window: no answer');self.child.kill()
    def stop(self):
        """Drift ends or updates. What the page still sends while its window closes is heard, or the last words would be lost. Only its own child is ended, and nobody waits longer than a second and a half."""
        c=self.child;self.wish=None;self.again=False
        if c:
            c.end();end=QDeadlineTimer(1500);heard=lambda:QCoreApplication.sendPostedEvents(self,QEvent.MetaCall)
            while not c.over.wait(.025) and not end.hasExpired():heard()
            if not c.over.is_set():c.kill()
            heard();self.child=None
        self.rest_ends();self.gone()
    def gone(self):
        self.up=self.shown=self.awake=self.first=False;self.due.clear();self.part=None;self.where=None
        for t in (self.soon,self.turn,self.later,self.pulse,self.unused,self.mute):t.stop()
    def rest_ends(self):
        """The window went in the middle of a rest. What was rested counts."""
        s,self.session=self.session,None
        if s and self.h.resting:self.h.rested(round(max(0,min(s[2],time.time()-s[1]))))
    def lost(self,code,why):
        """The program has ended."""
        self.child=None;self.gone();self.rest_ends()
        if not self.wish:
            if code==3:self.cannot='webview2'
            elif why:self.cannot=why
            elif code:self.failed=time.time()
            if self.again:self.ready()
        elif code!=3 and not why and self.tries<2:self.tries+=1;self.start()   # It may have been on its way out, or an earlier one was.
        else:
            _,want,screen=self.wish;self.wish=None;self.tell_why('webview2' if code==3 else why or 'It was tried twice. '+('The timer counts your break.' if want and want.get('view')=='rest' else 'Your tasks are here.'))
            i=next((a for a in self.h.windows.values() if a.scr==screen),None) or self.h.current();self.h.without(i,**want or {})
    def tell_why(self,why):
        if why=='webview2':s=self.h.Signal('note','Drift','The planner needs WebView2','It is a part of Windows that is missing here. Microsoft has it for free.',seconds=0,session='drift-planner');s.buttons=(('page','Open the page of Microsoft'),);s.act=self.visit
        else:s=self.h.Signal('note','Drift','The planner did not open',why,seconds=12,session='drift-planner')
        s.icon='Info';self.h.relay.push(s)
    def visit(self,choice):
        if choice=='page':QDesktopServices.openUrl(QUrl(MICROSOFT))
    # What is heard
    def hear(self,child,kind,what):
        if child is not self.child:return   # An earlier one.
        if kind=='page':return self.answer(what)
        if kind=='over':return self.lost(*what)
        if kind=='up':return self.reveal() if self.wish and not child.ended else None if child.ended else self.unused.start()
        word,_,more=what.partition(' ');self.log.append(what)
        if word=='shown':self.shown=self.awake=True;self.wish=None;self.unused.stop();self.mute.stop();self.pulse.start();self.nudge()
        elif word=='hidden':
            self.shown=False;self.pulse.stop()
            if not self.wish:self.awake=False;self.unused.start()
        elif word=='failed':report.note('planner window: '+more)
    def answer(self,m):
        t=m.get('t')
        if t=='hello':self.up=self.first=True;self.answers.clear();self.keys.clear();self.told.clear();self.begin();return
        n=m.get('n')
        if t!='do' or not whole(n,0,2**53):return
        if n not in self.answers:
            what=m.get('do');out=dict(t='reply',n=n)
            try:out.update(ok=True,data=self.act(what if isinstance(what,str) else '',{k:v for k,v in m.items() if k not in ('t','n','do')}) or {})   # n is the number of the message and never a part of what it asks for.
            except Refused as ex:out.update(ok=False,error=ex.code,say=ex.say,**({} if ex.data is None else dict(data=ex.data)))
            except Exception as ex:report.caught(ex,'planner '+str(what)[:20]);out.update(ok=False,error='bad',say='')
            self.answers[n]=json.dumps(out)
            if len(self.answers)>100:self.answers.popitem(False)
        if self.child:self.child.put(self.answers[n])
    # What the page may ask. Every command says how it should be, so the same one twice does no harm.
    @property
    def o(self):return self.h.o
    def clock(self,t):
        """The time as the user set it. The rules ask for it hundreds of times, and a day has only 1440 of them."""
        style=self.o['clock24'],self.o['ampm']
        if self.said_[0]!=style:self.said_=style,{}
        k=t.hour*60+t.minute;text=self.said_[1].get(k)
        if text is None:text=self.said_[1][k]=clocktext(self.o,t,False)
        return text
    def act(self,do,m):
        t=time.monotonic()
        while self.times and t-self.times[0]>10:self.times.popleft()
        if len(self.times)>=MOST:raise Refused('busy','That was a lot at once. Please wait a moment.')
        self.times.append(t);f=DO.get(do)
        if not f:raise Refused('unknown')
        return f(self,m)
    def row(self,id):
        if not name(id):raise Refused('bad')
        j=self.place(id)
        if j<0:raise Refused('gone',GONE)
        return self.o['tasks'][j]
    def place(self,id):
        """Where a task stands in the list, or -1. Every saved task has its id, so nothing has to be looked over for this."""
        return next((j for j,r in enumerate(self.o['tasks']) if len(r)>3 and r[3].get('id')==id),-1)
    def stored(self,data=None):
        """Save and show it in the notch. The page hears when it is only in memory."""
        fine=self.h.save();self.h.refresh();return self.kept(fine,data)
    def kept(self,fine,data):
        if not fine:raise Refused('unsaved',self.why(),data or {})
        return data or {}
    def why(self):return HELD if 'program' in self.h.why else UNSAVED
    # Undo gives back what a command changed, and only that: what somebody did since then stays.
    def entry(self,id,iso):return next((a[:4] for a in (self.book.days.get(iso) or {}).get('done',()) if a[0]==id),None)
    def shot(self,id,isos=()):
        rows=self.o['tasks'];j=self.place(id);x=tasks.info(rows[j]) if j>=0 else {};stamp=x.get('doneAt')
        days={*isos,dt.date.today().isoformat(),*([dt.date.fromtimestamp(stamp).isoformat()] if stamp else ()),*([x['last']] if tasks.isdate(x.get('last')) else ())};return j,marshal.loads(marshal.dumps(rows[j])) if j>=0 else None,{a:self.entry(id,a) for a in days}
    def before(self,*ids):return [(id,self.shot(id)) for id in dict.fromkeys(ids)]
    def undoable(self,was):
        """was: what before() gave, and Steps."""
        self.token+=1;key=f'u{self.token}';self.undos[key]=[a if isinstance(a,Step) else (a[0],a[1],self.shot(a[0],a[1][2])) for a in was]
        if len(self.undos)>20:self.undos.popitem(False)
        return key
    def do_undo(self,m):
        if not isinstance(m.get('token'),str):raise Refused('bad')
        steps=self.undos.pop(m['token'],None);rows=self.o['tasks']
        if not steps:raise Refused('gone','That is too long ago to take back.')
        if not sum([a.back() for a in reversed(steps) if isinstance(a,Step)]) and all(isinstance(a,Step) for a in steps):raise Refused('gone',CHANGED)
        now=dt.datetime.now();on=lambda r:bool(r) and tasks.ticked(r,now)
        for id,(at,was,days),(_,new,later) in reversed([a for a in steps if not isinstance(a,Step)]):
            j=self.place(id);row=rows[j] if j>=0 else None
            if was is None:rows[:]=[r for r in rows if r is not row]
            elif row is None:
                if new is None:rows.insert(min(at,len(rows)),was)
            elif new:
                for j in range(3):
                    if row[j]==new[j]:row[j]=was[j]
                for k,v in was[3].items():
                    if row[3].get(k)==new[3].get(k):row[3][k]=v
            for iso,a in days.items():
                if a!=later.get(iso)==self.entry(id,iso):self.book.mark(*a) if a else self.book.unmark(id,iso)
            row=tasks.find(rows,id)
            if row and new and was and on(marshal.loads(marshal.dumps(was)))!=on(marshal.loads(marshal.dumps(new))):trackers.by_task(self.h,id,on(row))   # The step of its goal goes too.
        return self.stored()
    def do_read(self,m):
        if not isinstance(m.get('text'),str):raise Refused('bad')
        return year.said(clean(m['text']),dt.datetime.now(),self.clock)
    def do_add(self,m,plain=False):
        text,mins,day,at=clean(m.get('text')),m.get('mins'),m.get('date'),m.get('at');now=dt.datetime.now();rows=self.o['tasks']
        if not isinstance(m.get('text'),str) or mins is not None and not whole(mins,5,480) or (day,at)!=(None,None) and not (date(day) and whole(at,0,1439)):raise Refused('bad')
        if not text:raise Refused('bad','Write a few words first.')
        if day and day<now.date().isoformat():raise Refused('bad','That time has gone by.')
        if sum(not r[2] for r in rows)>=MOST:raise Refused('full',f'That is {MOST} open tasks. Finish or remove one first.')
        row=year.made(text,now);x=tasks.info(row);id=tasks.ident(row);was=self.before(id)
        if mins is not None:x['mins']=mins
        if day:x['spot']=[day,at]
        if plain:x['plain']=True   # It repeats and is no habit.
        say=year.said(text,now,self.clock,mins)['say']
        if day:d=dt.date.fromisoformat(day);say=f"{ {0:'Today',1:'Tomorrow'}.get((d-now.date()).days) or f'{tasks.days[d.weekday()]} {d.day} {tasks.months[d.month-1]}'} at {self.clock(tasks.when(d,at))}, {year.span(x['mins'])}"   # The place that was chosen counts, not today.
        rows.insert(0,row);self.h.act('tasks',2.5);return self.stored(dict(id=id,say=say,undo=self.undoable(was)))
    def do_tick(self,m):
        self.row(m.get('id'))
        if type(m.get('on')) is not bool:raise Refused('bad')
        was=self.before(m['id']);r=self.h.tick(m['id'],m['on']);return self.kept(r['saved'],dict(undo=self.undoable(was)))
    def do_edit(self,m):
        row,p,now=self.row(m.get('id')),m.get('plan'),dt.datetime.now()
        if not isinstance(p,dict) or not p or any(k not in EDIT or not EDIT[k](v) for k,v in p.items()):raise Refused('bad')
        new={**tasks.plan(row),**p}
        if 'text' in p:new['text']=clean(p['text'],max(200,len(row[0])))   # Earlier versions had no limit, and what is there already stays.
        if not new['text'] or new['repeat']=='weekly' and not new['days']:raise Refused('bad')
        new['days']=sorted({*new['days']})
        if new['deadline'] and not tasks.info(row)['deadline'] and 'lead' not in p:del new['lead']
        if new['date']==now.date().isoformat() and new['at'] is None and not new['repeat']:new['at']=tasks.stillopen(now,1080 if new['deadline'] else 540)
        was=self.before(m['id']);tasks.change(row,new,now);return self.stored(dict(say=tasks.say(row,now,self.clock),undo=self.undoable(was)))
    def do_place(self,m):
        row,day,at=self.row(m.get('id')),m.get('date',0),m.get('at');now=dt.datetime.now();today=now.date().isoformat()
        if day is not None and not (date(day) and whole(at,0,1439)):raise Refused('bad')
        if day and day<today:raise Refused('bad','That time has gone by.')
        was=self.before(m['id']);x=tasks.info(row);x['spot']=[day,at] if day else None;x['wait']='';moved=False
        if day==today:self.look();t=year.Today(now,self.near(),self.meets(),self.hours());moved=t.place.get(m['id'])!=at
        return self.stored(dict(undo=self.undoable(was),moved=moved))
    def do_mins(self,m):
        row=self.row(m.get('id'))
        if not whole(m.get('mins'),5,480):raise Refused('bad')
        was=self.before(m['id']);tasks.info(row)['mins']=m['mins'];return self.stored(dict(undo=self.undoable(was)))
    def do_wait(self,m):
        ids,until,today=m.get('ids'),m.get('until'),dt.date.today().isoformat()
        if not isinstance(ids,list) or not 0<len(ids)<=MOST or not date(until) or until<=today:raise Refused('bad')
        rows=[self.row(id) for id in ids];was=self.before(*ids)
        for r in rows:
            x=tasks.info(r);x['wait']=until
            if x['spot'] and x['spot'][0]<until:x['spot']=None
        return self.stored(dict(undo=self.undoable(was)))
    def do_remove(self,m):
        row=self.row(m.get('id'));was=self.before(m['id']);rows=self.o['tasks'];rows[:]=[r for r in rows if r is not row];return self.stored(dict(undo=self.undoable(was)))
    def do_water(self,m):
        if type(m.get('by')) is not int or m['by'] not in (1,-1):raise Refused('bad')
        self.h.drink(m['by']);return self.kept(self.h.stored,dict(now=self.o['water']))
    def do_focus(self,m):
        if not whole(m.get('mins'),1,180):raise Refused('bad')
        if m.get('id') is not None:self.row(m['id'])
        self.h.focus(m.get('id'),m['mins']);return dict(until=int(self.h.timer.until))
    def do_halt(self,m):self.h.timer.stop();self.h.refresh();return {}
    def do_rest(self,m):
        if not plain(m.get('session'),40) or not m['session'] or not whole(m.get('seconds'),30,3600):raise Refused('bad')
        self.h.rest(m['seconds']);self.session=m['session'],time.time(),m['seconds'];return {}
    def do_rested(self,m):
        n=m.get('seconds')
        if type(n) not in (int,float) or not 0<=n<=3600:raise Refused('bad')
        self.session=None;self.h.rested(round(n));return self.kept(self.h.stored,{})
    def do_join(self,m):
        key=m.get('key')
        if not isinstance(key,str) or not 0<len(key)<=40:raise Refused('bad')
        a=self.h.handy.meet.find(key)
        if not a:raise Refused('gone','That meeting is no longer there.')
        if not a.get('link'):raise Refused('bad')
        self.h.follow(dict(act='meeting.join',key=key));return {}   # Drift opens the link itself. The page never sees it.
    def do_quiet(self,m):
        """Only a pause. The players know no more than play or pause, so it is not said twice while they are still stopping."""
        t=time.monotonic()
        if self.o['media'] and self.h.studio.song().get('playing') and t-self.paused>3:self.paused=t;self.h.studio.media('play')
        return {}
    def do_look(self,m):
        new={k:v for k,v in m.items() if k not in ('t','n','do')};s=new.get('sound')
        if not new or any(k not in LOOK or not LOOK[k](v) for k,v in new.items()) or s is not None and any(k not in SOUND or not SOUND[k](v) for k,v in s.items()):raise Refused('bad')
        if 'hidden' in new:new['hidden']=[*dict.fromkeys(new['hidden'])]
        if s is not None:old=self.book.look.get('sound');new['sound']={**(old if isinstance(old,dict) else {}),**s}
        self.book.look.update(new);return self.stored()
    def do_window(self,m):
        id=m.get('id')
        if id is not None:self.row(id)
        QTimer.singleShot(0,self,lambda:self.h.studio.entry('Tasks',id));return {}   # It stays open until somebody closes it, so the answer goes first.
    def do_line(self,m):
        if not date(m.get('date')) or m['date']>dt.date.today().isoformat() or not isinstance(m.get('text'),str):raise Refused('bad')
        self.book.count(m['date'],line=clean(m['text']));return self.stored()
    # Trackers, goals and the journal. The rules are in trackers.py, so the notch has the same ones.
    def tracker(self,id):
        if not name(id):raise Refused('bad')
        t=trackers.find(self.h,id)
        if not t:raise Refused('gone',GONE)
        return t
    def written(self,m):
        """The day something is written down for, up to today."""
        iso=m.get('date',dt.date.today().isoformat())
        if not date(iso) or iso>dt.date.today().isoformat():raise Refused('bad')
        return iso
    def attempt(self,fn,*a,**k):
        try:return fn(*a,**k)
        except trackers.Full as ex:raise Refused('full',str(ex))
        except LookupError:raise Refused('gone',GONE)
        except (ValueError,TypeError,OverflowError):raise Refused('bad')
    def step(self,w):
        """What a Work of home.py wrote, for undo."""
        return Step(w.now,lambda _:w.back(),None)
    def tracked(self,m,fn,v):
        t=self.tracker(m.get('id'));iso=self.written(m);id=t['id'];w=home.Work(self.h);self.attempt(w.track,fn,id,iso,v);now=trackers.value(self.h,id,iso);return self.stored(dict(now=now,say=trackers.say(t,now,self.h,iso),undo=self.undoable([self.step(w)])))
    def do_track(self,m):
        if 'value' not in m:raise Refused('bad')
        return self.tracked(m,trackers.put,m['value'])
    def do_track_add(self,m):return self.tracked(m,trackers.add,m.get('by'))
    def do_track_change(self,m):
        t=self.tracker(m.get('id'));id=t['id'];new={k:v for k,v in m.items() if k not in ('t','n','do','id')};value=lambda iso:self.book.value(iso,id);was={iso:v for iso in self.book.days if (v:=value(iso)) is not None} if 'parts' in new else {};old=self.attempt(trackers.change,self.h,id,**new);late={iso:value(iso) for iso in was}
        def back(v):   # With other parts the days have other values. A day nobody touched since then gets its own back, letter by letter.
            same=[iso for iso in was if value(iso)==late[iso]];trackers.change(self.h,id,**v)
            for iso in same:
                if value(iso)!=was[iso]:self.book.write(iso,id,was[iso])
        return self.stored(dict(undo=self.undoable([Step(lambda:(a:=trackers.find(self.h,id)) and {k:a[k] for k in old},back,old)])))
    def own(self,id):return next((dict(a) for a in self.book.trackers if a.get('id')==id),None)
    def do_track_new(self,m):
        if any(k not in ('t','n','do','name','kind','goal','unit','step','parts','since','private') for k in m) or not isinstance(m.get('kind'),str):raise Refused('bad')
        id=self.attempt(trackers.new,self.h,m.get('name'),m['kind'],**{k:m[k] for k in ('goal','unit','step','parts','since','private') if k in m});return self.stored(dict(id=id,undo=self.undoable([Step(lambda:self.own(id),lambda _:trackers.remove(self.h,id),None)])))
    def do_track_remove(self,m):
        id=self.tracker(m.get('id'))['id'];rows=self.book.trackers;j=next((j for j,a in enumerate(rows) if a.get('id')==id),0);old=self.attempt(trackers.remove,self.h,id)
        def back(a):rows.insert(min(j,len(rows)),a);self.book.turn+=1
        return self.stored(dict(undo=self.undoable([Step(lambda:self.own(id),back,old)])))
    def do_life_year(self,m):
        """A number from 0 to 100 for each day of a year, of one thing or of all habits together."""
        y,id=m.get('year'),m.get('id')
        if not whole(y,2000,dt.date.today().year):raise Refused('bad')
        return dict(id=id,year=y,days=trackers.year(self.h,id if id=='habits' else self.tracker(id)['id'],y))
    def do_year_read(self,m):
        """An earlier year, in the shape of the topic "year"."""
        y=m.get('year')
        if not whole(y,2000,dt.date.today().year-1):raise Refused('bad')
        a=year.row(dt.datetime(y,12,31),self.book,[*year.holidays(self.code,y),*year.birthdays(self.born,self.entries())]);return dict(a,marks=[dict(b,name=clean(b['name'])) for b in a['marks']],today=-1,left=0)
    def do_month(self,m):
        """The words of 30 days, and what was written down itself: which parts, from when to when."""
        id,iso=self.tracker(m.get('id'))['id'],self.written(m);end=dt.date.fromisoformat(iso);return dict(trackers.month(self.h,id,iso),values=[trackers.value(self.h,id,(end-dt.timedelta(j)).isoformat()) for j in range(29,-1,-1)])
    def aim(self,id):
        if not name(id):raise Refused('bad')
        g=trackers.goal(self.h,id)
        if not g:raise Refused('gone',GONE)
        return g
    def goalstep(self,id,old,at=None):
        """Undo for one goal as a whole. A goal that changes is a new one, so the old one can be kept as it is."""
        rows=self.book.goals
        def put(v):
            j=next((j for j,g in enumerate(rows) if g.get('id')==id),-1);self.book.turn+=1
            if j>=0:rows[j:j+1]=[v]*bool(v)
            elif v:rows.insert(len(rows) if at is None else min(at,len(rows)),v)
        return Step(lambda:trackers.goal(self.h,id),put,old)
    def do_goal(self,m):
        old=self.aim(m['id']) if m.get('id') is not None else None
        if any(k not in ('t','n','do','id','name','date','steps') for k in m) or m.get('date') and not date(m['date']):raise Refused('bad')
        id=self.attempt(trackers.set_goal,self.h,{k:m[k] for k in ('id','name','date','steps') if m.get(k) is not None});return self.stored(dict(id=id,undo=self.undoable([self.goalstep(id,old)])))
    def do_goal_step(self,m):
        old=self.aim(m.get('id'))
        if type(m.get('done')) is not bool:raise Refused('bad')
        s=self.step_of(old,m);was=self.before(s['task']) if s.get('task') and self.place(s['task'])>=0 else [];self.attempt(trackers.step,self.h,m['id'],s['id'],m['done']);return self.stored(dict(undo=self.undoable([*was,self.goalstep(m['id'],old)])))
    def step_of(self,g,m):
        s=next((s for s in trackers.steps(g) if s['id']==m.get('step')),None)
        if not s:raise Refused('gone' if name(m.get('step')) else 'bad',GONE)
        return s
    def do_goal_place(self,m):
        """A step gets a task on a day. When it has one already, that one moves."""
        old=self.aim(m.get('id'));s=self.step_of(old,m);rows=self.o['tasks'];now=dt.datetime.now();j=self.place(s.get('task') or '');row=rows[j] if j>=0 else None
        if s.get('done') or row and (row[2] or tasks.info(row)['repeat']):raise Refused('bad')
        self.someday(m)
        if not row:
            if sum(not r[2] for r in rows)>=MOST:raise Refused('full',f'That is {MOST} open tasks. Finish or remove one first.')
            row=tasks.make(dict(text=clean(s['text'])),now);id=tasks.ident(row);tasks.info(row)['goal']=old['id'];was=self.before(id);rows.insert(0,row);trackers.lay(self.h,old,{s['id']},task=id)
        else:id=s['task'];was=self.before(id)
        at,say=self.carry(row,m['date'],m.get('at'),now);return self.stored(dict(task=id,at=at,say=say,undo=self.undoable([*was,self.goalstep(m['id'],old)])))
    def do_goal_drop(self,m):old=self.aim(m.get('id'));at=self.book.goals.index(old);trackers.drop_goal(self.h,old['id']);return self.stored(dict(undo=self.undoable([self.goalstep(old['id'],old,at)])))
    def do_goal_sail(self,m):
        old=self.aim(m.get('id'))
        if type(m.get('on')) is not bool:raise Refused('bad')
        self.attempt(trackers.sail,self.h,old['id'],m['on']);return self.stored(dict(undo=self.undoable([self.goalstep(old['id'],old)])))
    def do_journal(self,m):
        """The page comes again and again while somebody writes. All of it is one step to take back, until they stop for a minute or most of the page goes at once."""
        iso=self.written(m);text=m.get('text')
        if 'date' not in m or not isinstance(text,str) or len(text)>20000:raise Refused('bad')
        get=lambda:self.book.day(iso)['page'];old=get();self.book.count(iso,page=text);p=self.paged;t=time.monotonic()
        if p and p[0]==iso and p[1] in self.undos and p[2].new==old and t-p[3]<60 and 2*len(text)>=len(old):key,step=p[1:3];step.new=get()
        else:step=Step(get,lambda v:self.book.count(iso,page=v),old);key=self.undoable([step])
        self.paged=iso,key,step,t;return self.stored(dict(undo=key))
    def do_journal_read(self,m):
        if 'date' not in m:raise Refused('bad')
        return trackers.journal(self.h,dt.datetime.now(),self.written(m))
    def do_journal_find(self,m):
        """The days whose page or line has these letters, the newest first. Capitals and accents do not matter."""
        plain_=lambda s:''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower();text=m.get('text')
        if not isinstance(text,str) or not text.strip() or len(text)>80:raise Refused('bad')
        want=plain_(text.strip());days=self.book.days;return dict(days=[iso for iso in sorted(days,reverse=True) if any(want in plain_(days[iso].get(k) or '') for k in ('page','line'))][:200])
    # Home, money, books, dinners and the plus. The rules are in home.py, so the notch has the same ones.
    def kept_at_home(self,do,m):
        w=home.Work(self.h);m={k:v for k,v in m.items() if k not in ('t','do')};pack=m.pop('pack',[]) if do=='home.new' else []   # A trip and what to pack for it are one thing to take back.
        if not isinstance(pack,list) or len(pack)>100 or pack and m.get('kind')!='trip':raise Refused('bad')
        try:
            r=home.act(w,do,m)
            for a in pack:home.act(w,'list.add',dict(id=r['id'],text=a))
        except home.No as ex:raise Refused(ex.code,ex.say)
        if do=='plus.read':return r
        if do=='plus.add' and 'id' not in r:text,plain=r.pop('text'),r.pop('plain');a=self.do_add(dict(text=text),plain);return dict(a,**r)   # Only a task, or a habit.
        return self.stored(dict(r,undo=self.undoable([self.step(w)])))
    # The week
    def someday(self,m):
        """A day from today on, and perhaps a minute."""
        today=dt.date.today()
        if not date(m.get('date')) or m.get('at') is not None and not whole(m['at'],0,1439) or dt.date.fromisoformat(m['date'])>today+dt.timedelta(370):raise Refused('bad')
        if m['date']<today.isoformat():raise Refused('bad','That time has gone by.')
    def do_week(self,m):
        if not date(m.get('from')) or abs((dt.date.fromisoformat(m['from'])-dt.date.today()).days)>370:raise Refused('bad')
        self.look();return self.seven_(dt.date.fromisoformat(m['from']))
    def do_move(self,m):
        row,now=self.row(m.get('id')),dt.datetime.now();self.someday(m)
        if tasks.info(row)['repeat']:raise Refused('bad','That one repeats, so its days stay.')
        if row[2]:raise Refused('bad','That one is done.')
        was=self.before(m['id']);at,say=self.carry(row,m['date'],m.get('at'),now);return self.stored(dict(at=at,say=say,undo=self.undoable(was)))
    def carry(self,row,iso,at,now):
        """Give a task another day. One with a time keeps its minute. One without gets a place there, and so does one with a due date, which stays. Gives the minute and what to say."""
        x=tasks.info(row);d=dt.date.fromisoformat(iso);today=d==now.date();dated=row[1] and not x['deadline'];full=False
        if at is None and dated:t=dt.datetime.fromtimestamp(row[1]);at=t.hour*60+t.minute
        elif at is None and x['spot'] and not dated and self.free(row,d,x['spot'][1],now):at=x['spot'][1]
        if at is None or today and at<now.hour*60+now.minute and not (dated and row[1]>=now.timestamp()):   # Nothing starts at a time that has gone by.
            at=self.room(row,d,now)
            if at is None:full=True;n=now.hour*60+now.minute;at=min(1439,-(-n//15)*15) if today else int(self.o['start'])*60
        if dated:
            tasks.change(row,{**tasks.plan(row),'date':iso,'at':at},now);x=tasks.info(row);x['spot']=None
        else:x['spot']=[iso,at]
        x['wait']='';n=(d-now.date()).days;day={0:'today',1:'tomorrow'}.get(n) or f'{tasks.days[d.weekday()]} {d.day} {tasks.months[d.month-1]}';return at,'It is a full day.' if full else f"{year.cut(clean(row[0]),60)}, {day} at {self.clock(tasks.when(d,at))}"
    def others(self,row,d,now):return year.sort(now,[r for r in self.o['tasks'] if r is not row],d,1)[d]
    def room(self,row,d,now):return year.room(now,d,self.others(row,d,now),self.meets(),self.hours(),tasks.length(row))
    def free(self,row,d,at,now):
        """Whether it can stand at the same minute on another day."""
        if d==now.date() and at<now.hour*60+now.minute:return False
        t=year.Today(now if d==now.date() else dt.datetime.combine(d,dt.time()),self.others(row,d,now),self.meets(),self.hours());end=at+tasks.length(row);long={r[3]['id']:r[3]['mins'] for r in t.open};return all(e<=at or b>=end for b,e in [*t.fixed,*((a,a+long[k]) for k,a in t.place.items())])
    def hushed(self,kind='',gap=None):
        """While somebody rests, everything else waits. A meeting that is two minutes away does not."""
        return self.h.hushed(kind,gap)
    # What the page is told
    def nudge(self):
        """Something was saved or drawn. What changed is collected for 40 ms, and costs nothing while nobody sees the page."""
        if self.up and self.awake and not self.first and not self.soon.isActive():self.soon.start()
    def beat(self):
        """Once a second while it can be seen: the minute, the music, the weather and the calendar say nothing by themselves."""
        if self.up and not self.first:self.begin()
    def calm(self):self.due['lines']=1;self.turn.start()
    def hours(self):return self.o['start'],self.o['end']
    def number(self,what,v,n=0):
        """A number that is another one as soon as this is another thing. It is held here, so its place in memory is not given to a new one."""
        a=self.held.get(what)
        if not a or a[0] is not v or a[1]!=n:self.count+=1;a=self.held[what]=v,n,self.count
        return a[2]
    def cached(self,what,mark,make):
        a=self.held.get(what)
        if not a or a[0]!=mark:a=self.held[what]=mark,make()
        return a[1]
    def meets(self):
        """The meetings without their links. All that is left of one is whether it has one."""
        m=self.h.handy.meet;return self.cached('meets',self.number('rows',m.rows,len(m.rows)),lambda:[dict(start=a['start'],end=a['end'],title=titled(a['title']),room=titled(a['room']) if a.get('room') else '',link='yes' if a.get('link') else '',key=m.key(a)) for a in m.rows[:300]])
    def entries(self):
        m=self.h.handy.meet;return self.cached('entries',self.number('days',m.days,len(m.days)),lambda:[(a,b,titled(c)) for a,b,c in m.days])
    def look(self):
        """What everything stands at now, one mark for each topic. A topic whose mark is as it was, is not made again."""
        h,o,book=self.h,self.o,self.book;now=self.now=dt.datetime.now();today=now.date().isoformat();minute=today,now.hour*60+now.minute;clock=self.style=o['clock24'],o['ampm'];cards=self.cards;fresh=False;ids=[];born=[]
        stamp=minute,clock;turned=stamp!=self.stamp;other=turned and (not self.stamp or self.stamp[0][0]!=today or self.stamp[1]!=clock);self.stamp=stamp;stale=self.stale
        for r in o['tasks']:
            if len(r)<4 or not isinstance(r[3],dict) or not r[3].get('id'):tasks.ident(r)
            x=r[3];id=x['id'];ids.append(id);c=cards.get(id)
            if c is None or c.row!=r:stale[id]=r;fresh=True
            elif turned and (other or r[1]):stale[id]=r   # Its words tell the time that is left.
            if x.get('repeat')=='yearly':born.append(r)
        if ids!=self.ids:
            self.ids=ids;fresh=True;keep={*ids}
            for k in [k for k in cards if k not in keep]:
                c=cards.pop(k);self.forget(c)
                if c.near:self.due['day']=1
            for k in [k for k in stale if k not in keep]:del stale[k]
        self.rows+=fresh;self.born=born;log=book.log;days=book.days;w=h.studio.weather;m=h.handy.meet;sky=self.number('sky',w);meets,whole_=self.number('rows',m.rows,len(m.rows)),self.number('days',m.days,len(m.days));hours=self.hours();code=self.code=(w or {}).get('place') or self.cached('land',0,land)
        mark=len(days),len(log),today;old=self.litmark;lit=self.lit;self.litmark=mark,len(book.changes),log.get(today)   # With years of days this would be most of the work, so only those are looked at that changed.
        for k in {*book.changes[old[1]:],*([today] if old[2]!=log.get(today) else ())} if old and old[0]==mark else {*days,*log,*lit}:
            a=days.get(k);new=(a['done'],a['focus'],a['rest'],log.get(k)) if a else ((),0,0,log[k]) if k in log else None
            if new!=lit.get(k):
                self.litn+=1;self.fresh.add(k)
                if new:lit[k]=new
                else:lit.pop(k,None)
        done=(days.get(today) or {}).get('done');names=today,code,repr(born),whole_;t=h.timer;busy=bool(t.until) and t.label=='Focus';life=trackers.stamp(h,now);part=lambda k:self.number('part '+k,getattr(book,k));sign=home.unit(h);self.weekmark=meets,hours,clock,names,sky,today,o['unit'],home.meals(h,now.date());self.daymark=minute,meets,done,hours,clock
        return dict({k:TOPICS[k](self) for k in NOW},tasks=(self.rows,minute,clock),day=self.daymark,meetings=meets,days=names,sky=(minute,sky),year=(names,self.litn),life=life,home=(part('home'),names,sign),money=(part('money'),self.number('items',book.home.get('items')),book.sums,sign,today),books=(part('books'),book.sums,today),week=(self.weekmark,self.rows,minute,done),goals=(self.cached('goals',(book.turn,len(book.goals)),lambda:repr(book.goals)),ids,today),journal=life,lines=(self.rows,minute,meets,done,hours,clock,names,sky,busy,life))
    def begin(self):
        """Put on the list what is not as it was told. The three lines wait until it is calm again: nobody is waiting for them, and they cost the most."""
        marks=self.look()
        for k in ORDER:
            if marks[k]!=self.keys.get(k):
                self.keys[k]=marks[k]
                if k!='lines' or self.first:self.due[k]=1
                elif not self.later.isActive():self.later.start()
        if self.due:self.turn.start()
    def work(self):
        """One piece of the list. Between two pieces Drift draws and listens."""
        t=time.perf_counter()
        while self.child and (self.due or self.part):
            if not self.part:k=next(k for k in ORDER if k in self.due);del self.due[k];self.part=k,self.make(k)
            k,steps=self.part
            try:text=next(steps)
            except Exception as ex:text=self.part=None;report.caught(ex,'planner '+k)   # The others are told all the same.
            if text is not None:self.part=None;self.tell(k,text)
            if time.perf_counter()-t>SLICE and (self.due or self.part):return self.turn.start()
        if self.first and self.child:
            self.first=False;self.rev+=1;self.child.put(f'{{"t":"all","v":1,"rev":{self.rev},"topics":{{'+','.join(f'"{k}":{v}' for k,v in self.told.items())+'}}','all');self.guide()
    def tell(self,k,text):
        if self.told.get(k)==text:return
        self.told[k]=text
        if not self.first:self.rev+=1;self.child.put(f'{{"t":"topic","rev":{self.rev},"name":"{k}","data":{text}}}',k)
    def topics(self,names=None):
        """The topics as they are now."""
        self.look();return {k:json.loads(next(a for a in self.make(k) if a is not None)) for k in (names or ORDER)}
    def make(self,k):
        """The text of a topic, after as many None as it has steps."""
        if k=='tasks':yield from self.list()
        elif k=='week':yield from self.week()
        else:yield json.dumps(TOPICS[k](self))
    # The topics
    def card(self,r):
        """A task in the words of the page. It stays until the task changes, or the minute when it has a time."""
        now=self.now;tasks.ident(r);x=r[3];c=Card();c.row=marshal.loads(marshal.dumps(r));p=tasks.plan(r);on=tasks.ticked(r,now);left,kind=('','') if on else tasks.left(r,now,self.clock)
        c.done=x['doneAt'] if on else 0;c.group=3 if r[2] else 2 if on else 0 if r[1] else 1;c.due=r[1];c.near=bool(tasks.for_today([r],now));c.ahead=year.ahead(now,r,[now.date()+dt.timedelta(j) for j in range(1,7)]);c.there=r[0],0 if x['repeat'] else r[1],x['at'],x['mins'],x['deadline'],x['spot'],x['wait'],x.get('plain'),x['repeat'],c.near and not x['repeat']
        c.text=json.dumps(dict(id=x['id'],text=clean(r[0],max(200,len(r[0]))),mins=x['mins'],done=on,doneAt=int(c.done),due=int(r[1]),date=p['date'],at=p['at'],deadline=x['deadline'],repeat=x['repeat'],days=x['days'],day=x['day'],month=x['month'],lead=int(x['lead']),nag=x['nag'],streak=int(x['streak']),spot=dict(date=x['spot'][0],at=x['spot'][1]) if x['spot'] else None,wait=x['wait'],goal=clean(x['goal'],40),left=left,kind=kind,line=clean(tasks.line(r,now,self.clock)),**(dict(plain=True) if x.get('plain') else {})));return c
    def made(self):
        """Bring the cards up to date, one at a step."""
        while self.stale:
            k,r=self.stale.popitem();old=self.cards.get(k);c=self.cards[k]=self.card(r);self.forget(c,old)
            if c.near or old and old.near:self.due['day']=1   # Only a task of today changes the day.
            yield None
    def forget(self,c,old=None):
        """The days of the week that this task belongs to are not as they were."""
        for d in {*c.ahead}^{*old.ahead} if old and old.there==c.there else [*c.ahead,*(old.ahead if old else ())]:self.seven.pop(d,None)
    def list(self):
        """Every task in the order of the notch, as tasks.order has it. Of those that are done for good, the last hundred."""
        yield from self.made();cards=[self.cards[k] for k in self.ids];gone=sorted((c.done for c in cards if c.group==3),reverse=True)[100:101]
        if gone:cards=[c for c in cards if c.group<3 or c.done>gone[0]]
        cards.sort(key=lambda c:(c.group,0 if c.group else c.due));yield '['+','.join([c.text for c in cards])+']'
    def near(self):
        """The tasks of today. The others do not change what the day looks like, and there may be many."""
        for _ in self.made():pass
        near={k for k in self.ids if self.cards[k].near};return [r for r in self.o['tasks'] if len(r)>3 and r[3].get('id') in near]
    def day(self):
        """The week begins with the same day, so it is kept for that."""
        near=self.near();mark=self.daymark,[self.cards[r[3]['id']].text for r in near]
        if not self.today or self.today[0]!=mark:
            with known():self.today=mark,year.day(self.now,near,self.meets(),self.book.day(self.now.date().isoformat()),self.hours(),self.clock)
        return self.today[1]
    def lines(self):
        o,t,w=self.o,self.h.timer,self.h.studio.weather or {};now=self.now;seen=getattr(self.h,'yearsaid',None);self.near();place=(w['lat'],w['lon']) if 'lat' in w and 'lon' in w else None
        days=year.coming(now,self.code,self.born,self.entries())
        with known():a=year.lines(now,[r for r in o['tasks'] if len(r)>3 and r[3].get('id') in self.cards],self.meets(),days,(),trackers.goal_line(self.h),place,None,max(0,t.total-t.remaining())/60 if t.until and t.label=='Focus' else 0,self.hours(),seen.seen(now) if seen else (),self.clock,w.get('sky'),trackers.lines(self.h,now))
        return [b.data() for b in year.three(a)]
    def week(self):
        """Seven days from today, one at a step. Those after today only change when something in them does, so they are kept."""
        now=self.now;today=now.date();a=self.seven
        if a.get('mark')!=self.weekmark:a=self.seven={'mark':self.weekmark,'names':year.named(today,self.code,self.born,self.entries()),'sky':year.skies(self.h.studio.weather,self.o['unit']=='Fahrenheit')};yield None
        near=self.near();self.day();yield None
        out=[self.bay(today,near,a,self.day())]
        for d in [today+dt.timedelta(j) for j in range(1,7)]:
            if d not in a:
                yield None
                a[d]=self.bay(d,year.sort(now,[r for r in self.o['tasks'] if len(r)>3 and (c:=self.cards.get(r[3].get('id'))) and d in c.ahead],d,1)[d],a)
            out.append(a[d])
        yield f'{{"from":"{today.isoformat()}","days":['+','.join(out)+']}'
    def bay(self,d,rows,a,known_=None):
        iso=d.isoformat()
        with known():return json.dumps(year.weekday(self.now,d,rows,self.meets(),self.hours(),(self.book.days.get(iso) or {}).get('done') or (),clean(a['names'].get(iso)),a['sky'].get(iso),self.clock,known_,clean((self.book.days.get(iso) or {}).get('meal'),80)))
    def seven_(self,first):
        """The answer for another week."""
        near=self.near();a=dict(names=year.named(first,self.code,self.born,self.entries()),sky=year.skies(self.h.studio.weather,self.o['unit']=='Fahrenheit'))
        return dict([('from',first.isoformat()),('days',[json.loads(self.bay(d,rows,a)) for d,rows in year.sort(self.now,self.o['tasks'],first,7,near).items()])])
    def life(self):return trackers.life(self.h,self.now)
    def home(self):return home.home(self.h,self.now)
    def money(self):return home.money(self.h,self.now)
    def books(self):return home.books(self.h,self.now)
    def goals(self):return trackers.goals(self.h)
    def journal(self):return trackers.journal(self.h,self.now)
    def meetings(self):return [dict(key=a['key'],title=a['title'],start=int(a['start']),end=int(a['end']),room=a['room'],join=bool(a['link'])) for a in self.meets()]
    def days(self):return [dict(date=str(a['date'])[:10],name=clean(a['name']),kind=a.get('kind','holiday'),sure=bool(a.get('sure',True))) for a in year.coming(self.now,self.code,self.born,self.entries())[:400]]
    def sky(self):
        w=self.h.studio.weather or {};here=self.now.astimezone();known='lat' in w and 'lon' in w;where=(w['lat'],w['lon']) if known else skyclock.guess(here.utcoffset().total_seconds()/60);high,compass=skyclock.where(here,*where);moon=skyclock.moon(here,*where);turn=year.turns(self.now.date(),where)
        return dict(known=bool(known and w.get('sky')),place=clean(w.get('place')),sun=dict(height=round(high,2),compass=round(compass,2)),moon=dict(height=round(moon['height'],2),compass=round(moon['compass'],2),lit=round(moon['lit'],3),growing=bool(moon['growing'])),
            **{k:t and t.hour*60+t.minute for k,t in turn.items()},hours=[{k:a[k] for k in ('t','cloud','rain','snow','wind','from','temp','wet') if k in a} for a in w.get('sky') or ()])
    def lights(self):
        """The year. After a change only the days that changed are looked at again."""
        now=self.now;today=now.date().isoformat();mark=today,self.code,repr(self.born),self.number('days',self.h.handy.meet.days,len(self.h.handy.meet.days));old=self.past;new=[k for k in self.fresh if tasks.isdate(k)];self.fresh.clear()
        if not old or old[0]!=mark:data=year.row(now,self.book,[*year.holidays(self.code,now.year),*year.birthdays(self.born,self.entries())]);data['marks']=[dict(a,name=clean(a['name'])) for a in data['marks']]
        else:
            data=old[1];start=dt.date(now.year,1,1)
            for k in new:
                if int(k[:4])==now.year:j=(dt.date.fromisoformat(k)-start).days;v=self.book.shine(k);a=self.book.day(k);data['lights'][j]=v;data['done'][j],data['focus'][j],data['rest'][j]=(len(a['done']),a['focus']//60,a['rest']//60) if v else (0,0,0)
            if any(k<=data['first'] for k in new):data['first']=self.book.first() or today
        self.past=mark,data;return data
    def timer(self):t=self.h.timer;return dict(label=t.label,total=int(t.total),until=int(t.until),left=int(t.left),id=self.h.studio.focusId if t.total and t.label=='Focus' else '')
    def water(self):return dict(now=int(self.o['water']),goal=int(self.o['goal']))
    def song(self):return dict(playing=bool(self.h.studio.song().get('playing')),call=self.h.context=='calls' or bool(CALLS.search(self.h.sensors[0] or '')))
    def saved(self):return dict(ok=bool(self.h.stored),say='' if self.h.stored else self.why())
    def seen(self):
        o,look,b=self.o,self.book.look,self.h.battery;s=look.get('sound');s=s if isinstance(s,dict) else {};i=next(iter(self.h.windows.values()),None);get=lambda k,v:look[k] if k in look and LOOK[k](look[k]) else v;part=lambda k,v:s[k] if k in s and SOUND[k](s[k]) else v
        return dict(motion=bool(o['motion']),clock24=bool(o['clock24']),ampm=bool(o['ampm']),accent=i.accent() if i else '#85e6ca',start=int(o['start']),end=int(o['end']),battery=bool(b and not b.power_plugged),level=get('level','auto'),theme=get('theme','auto'),big=get('big',False),hidden=get('hidden',[]),weather=get('weather',True),sound=dict(music=part('music',''),scene=part('scene',''),volume=part('volume',.8)),opened=get('opened',''),sky=get('sky',''),festive=get('festive',True),page='health' if look.get('page')=='life' else get('page','now'))   # Its name until now.
P=Planner
DO={'read':P.do_read,'task.add':P.do_add,'task.tick':P.do_tick,'task.edit':P.do_edit,'task.place':P.do_place,'task.mins':P.do_mins,'task.wait':P.do_wait,'task.remove':P.do_remove,'undo':P.do_undo,'water':P.do_water,'focus.start':P.do_focus,'focus.stop':P.do_halt,
    'rest.begin':P.do_rest,'rest.end':P.do_rested,'meeting.join':P.do_join,'media.pause':P.do_quiet,'look.set':P.do_look,'task.window':P.do_window,'day.line':P.do_line,
    'track.set':P.do_track,'track.add':P.do_track_add,'track.change':P.do_track_change,'track.new':P.do_track_new,'track.remove':P.do_track_remove,'life.month':P.do_month,'life.year':P.do_life_year,'year.read':P.do_year_read,'goal.set':P.do_goal,'goal.step':P.do_goal_step,'goal.place':P.do_goal_place,'goal.drop':P.do_goal_drop,'goal.sail':P.do_goal_sail,
    'journal.set':P.do_journal,'journal.read':P.do_journal_read,'journal.find':P.do_journal_find,'week.read':P.do_week,'week.move':P.do_move,**{k:lambda s,m,k=k:s.kept_at_home(k,m) for k in home.DO}}
TOPICS=dict(day=P.day,lines=P.lines,meetings=P.meetings,days=P.days,sky=P.sky,year=P.lights,timer=P.timer,water=P.water,song=P.song,saved=P.saved,look=P.seen,life=P.life,home=P.home,money=P.money,books=P.books,goals=P.goals,journal=P.journal)
EDIT=dict(text=lambda v:isinstance(v,str),date=lambda v:v=='' or date(v),at=lambda v:v is None or whole(v,0,1439),repeat=lambda v:isinstance(v,str) and v in tasks.repeats,days=lambda v:isinstance(v,list) and len(v)<8 and all(whole(d,0,6) for d in v),day=lambda v:whole(v,1,31),month=lambda v:whole(v,1,12),deadline=lambda v:type(v) is bool,lead=lambda v:whole(v,0,10080),nag=lambda v:type(v) is bool,plain=lambda v:type(v) is bool)
LOOK=dict(level=lambda v:v in ('auto','high','mid','low','still') if isinstance(v,str) else False,theme=lambda v:isinstance(v,str) and v in ('auto','light','dark'),big=lambda v:type(v) is bool,weather=lambda v:type(v) is bool,hidden=lambda v:isinstance(v,list) and len(v)<=40 and all(isinstance(a,str) and re.fullmatch('[a-z]{1,20}',a) for a in v),sound=lambda v:isinstance(v,dict),opened=date,
    sky=lambda v:isinstance(v,str) and v in ('','first','golden','night','snow','rain'),festive=lambda v:type(v) is bool,page=lambda v:isinstance(v,str) and v in ('now','habits','health','home','money','week','goals','year'))
SOUND=dict(music=lambda v:plain(v,40),scene=lambda v:plain(v,60),volume=lambda v:type(v) in (int,float) and 0<=v<=1)
