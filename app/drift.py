from preferences import *
from PySide6.QtWidgets import QSystemTrayIcon,QFileDialog
from PySide6.QtCore import QObject,Signal,QLockFile,QStandardPaths,Slot
from PySide6.QtGui import QIcon
from concurrent.futures import ThreadPoolExecutor
import importlib.util,random,stand_in,traceback,clips,daybook,ledger,prices,remind,report,tasks,trackers,updates

SAYS={'Pet':('So nice!','Thank you!','More, please!'),'Feed':('Yum!','Tasty!','Delicious!'),'Play':('Again!','That was fun!','Catch!')}   # Words that suit any companion.

def worker_init():
    if WIN:
        sys.coinit_flags=0
        import ctypes
        ctypes.windll.ole32.CoInitializeEx(None,0)
def settings(raw):
    """What a settings file says, or None when it is damaged."""
    try:a=json.loads(raw.decode('utf-8-sig','replace'))
    except (ValueError,RecursionError):return None
    return a if isinstance(a,dict) else None
class Hub(QObject):
    done=Signal(str,object,object);unwritten=Signal()
    def __init__(self,app,path):
        super().__init__()
        self.app=app
        self.path=path;self.copied=-1e9;self.start=None
        from studio import Studio
        import handy
        saved=self.fetch()
        self.daybook=daybook.Daybook(path.with_name('planner.json'),self.o['focuslog'])
        self.unwritten.connect(self.notwritten,Qt.QueuedConnection);self.daybook.heard=lambda fine:self.unwritten.emit()   # It is written by a thread of its own.
        self.planner=None;self.opens=False;self.resting=0.;self.held=False;self.stored=self.known;self.failing=0;self.notsaved=None
        from live import Live
        self.windows={}
        from popout import Pops
        self.pops=Pops(self)
        self.live=Live(self)
        from relay import Relay,Signal
        self.Signal=Signal;self.relay=Relay(self);self.reminders=remind.Reminders(self);self.feed=[];self.load=(0,0)
        self.files=[];self.clips=[];self.track={}
        self.art=QPixmap();self.timer=Timer()
        self.tokens=self.battery=self.pref=None
        self.ledger=self.book=None;self.prices={'models':{}}
        self.stats=(0,0,[])
        self.media_status='Play music in a supported app'
        self.alert=('Waiting for an alert','Previews disappear automatically')
        self.lastalert=None;self.alert_expire=0
        self.vol=0;self.bright=0;self.muted=False
        self.emote=self.swstart=self.swtime=self.cool=self.sleepy=0
        self.say=self.context=self.remind=self.toy='';self.deed=('',0.)
        self.pokes=[];self.meals=[]
        self.queued=set();self.next={};self.due={};self.sensors=('','')
        sys.setswitchinterval(.0003)   # A job in the background gets its turn between two strokes of the drawing. With the usual 5 ms it waited for a gap that never came, and a download took a minute.
        self.pool=ThreadPoolExecutor(3,initializer=worker_init)
        self.audio=ThreadPoolExecutor(1,initializer=worker_init)
        self.player=ThreadPoolExecutor(1,initializer=worker_init)   # The music has its own, so a Windows that does not answer never holds up the volume.
        self.hung=0.;self.looped=time.monotonic();self.stuck=None;self.mending=False
        self.done.connect(self.receive,Qt.QueuedConnection)
        self.pins=clips.Pins(path.with_name('pins.dat'),self.pool,self.pins_full);self.pins.again=30000
        if self.o['clipboard']:self.job('pins',self.pins.load)
        elif self.sure:self.pins.ready=True;self.pins.forget()   # Otherwise nobody knows whether that is switched off, so what was pinned stays.
        self.icon=self.makeicon(None);self.worn=None
        app.setWindowIcon(self.icon)
        self.tray=QSystemTrayIcon(self.icon,self);self.tray.setToolTip('Drift')
        self.tray.activated.connect(self.trayclick)
        self.traymenu=QMenu()
        self.traymenu.aboutToShow.connect(self.buildmenu)
        self.tray.setContextMenu(self.traymenu)
        self.tray.show()
        self.hidden=0
        self.idle=0;self.quiet=False;self.going={}
        self.active='';self.full=set()
        self.studio=Studio(self)
        psutil.cpu_percent()
        from packs import Packs
        from updater import Updater
        from welcome import Welcome
        self.packs=Packs(self);self.updater=Updater(self);self.welcome=Welcome(self)
        if 'character' not in saved and self.packs.starters:
            self.o['character']=self.packs.starters[0]
        from cast import Cast
        from floats import Words
        self.words=Words(self)
        self.cast=Cast(self);self.packs.changed.connect(self.cast.sync)
        self.handy=handy.Handy(self)
        self.find_planner()
        self.sync()
        app.screenAdded.connect(self.sync);app.screenRemoved.connect(self.sync);app.primaryScreenChanged.connect(self.sync)
        app.clipboard().dataChanged.connect(self.clip);self.seen=native.clip_seq()
        self.pulse=QTimer(self);self.pulse.timeout.connect(self.loop)
        self.hear()
        self.loop();self.pulse.start(200)
        self.hotkey=native.Hotkey(self.toggle) if native.Hotkey else None
        if self.hotkey:app.installNativeEventFilter(self.hotkey);self.hotkey.set(self.o['hotkey'])
        self.handy.listen()
        app.aboutToQuit.connect(self.cleanup)
        QTimer.singleShot(950,self.prepare_text);QTimer.singleShot(1700,self.prepare_days)
        if not self.known:self.start=json.loads(json.dumps(self.o))   # What changes from here on, somebody has changed.
    def fetch(self,tries=30):
        """The settings, with the tasks and notes in them. A damaged file is kept under another name and never written over, and the copy of the last good one is taken. A file that cannot be opened now is left alone: known stays False, and save() writes nothing before it was read. Gives what was saved."""
        raw=old=to=None;self.tale=None;self.why='The disk may be full. Drift keeps trying.'
        for n in range(tries):
            if n:time.sleep(.05)   # A backup or a scanner may hold it for a moment.
            self.known=True
            try:raw=self.path.read_bytes();break
            except FileNotFoundError:break
            except OSError:self.known=False
        saved=None if raw is None else settings(raw)
        if saved is None:
            try:copy=self.path.with_suffix('.copy.json');old=settings(copy.read_bytes());t=dt.datetime.fromtimestamp(copy.stat().st_mtime)
            except OSError:pass
        self.sure=(saved or old) is not None or raw is None and self.known   # Whether anybody knows what the settings were.
        self.settle(saved or old or {});short=bool(saved) and any(k in saved and (not isinstance(saved[k],list) or len(saved[k])>len(self.o[k])) for k in ('tasks','notes'))
        if raw is None and not self.known:self.why='Another program is using the file with your tasks. Nothing is lost, and Drift keeps trying.'
        if raw is not None and saved is None or short:to=daybook.aside(self.path,raw);self.known=bool(to)
        if old is not None and self.known:self.tale=f"Your settings were {'damaged' if to else 'gone'}",f"Drift took its copy from {tasks.dayname(t,dt.datetime.now())}, {clocktext(self.o,t,False)}."+' The damaged file is kept beside it.'*bool(to)
        elif to:self.tale='Some tasks could not be read' if short else 'Your settings were damaged',f"The file is kept as {to.name}."+('' if short else ' Your tasks and notes may still be in it.')
        return saved or old or {}
    def settle(self,saved):
        """What was saved, over what Drift begins with."""
        from studio import extras
        import handy
        self.o=json.loads(json.dumps({**defaults,**extras,**handy.extras}))
        if saved and saved.get('look')!=2:saved.update(style='Docked',opacity=100,look=2)
        self.o.update(saved)
        for k in ('animal','fur','roam','interval'):self.o.pop(k,None)   # Until 1.6.2 these were the settings of a small pet.
        for k,v in {**defaults,**extras,**handy.extras}.items():
            if isinstance(v,(list,dict)) and not isinstance(self.o[k],type(v)):self.o[k]=json.loads(json.dumps(v))   # A damaged file must not keep Drift from starting.
        number=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
        for k in ('tasks','notes'):   # Each row is a text, a time, a mark and maybe more. What can be read stays.
            self.o[k]=[[r[0],r[1] if len(r)>1 and number(r[1]) else 0,bool(r[2]) if len(r)>2 else False,*r[3:]] for r in self.o[k] if isinstance(r,list) and r and isinstance(r[0],str)]
        self.o['positions']={k:v for k,v in self.o['positions'].items() if isinstance(v,list) and len(v)==3 and v[0] in ('Top','Left','Right','Free') and all(map(number,v[1:]))}
        tasks.mark_ids(self.o['tasks']);tasks.zoned(self.o)
        if saved and saved.get('yearTab')!=1:   # Somebody who had Drift before the year tab gets it once. Who hides it keeps it hidden.
            self.o['yearTab']=1
            if 'Year' not in self.o['tabs']:self.o['tabs'].insert(0,'Year')
    def prepare_days(self):
        # Go through the written days once while nobody is waiting: with ten years of them the first look takes 40 ms.
        try:trackers.habits(self,dt.datetime.now())
        except Exception as ex:report.caught(ex,'the days before')
    def prepare_text(self):
        # Resolve the UI fonts and symbol fallback before the first expansion.
        pm=QPixmap(300,40)
        pm.fill(Qt.transparent)
        p=QPainter(pm)
        for size in (11,12,13,15,23):
            for bold in (False,True):
                p.setFont(font(size,bold))
                p.drawText(0,28,"Drift 1:23 · ♥")
        p.end()
        # Draw each main panel once, so the first real expansion has fonts, icons and artwork ready.
        for i in list(self.windows.values())[:1]:
            for k in ('Home','Timer','Tools','Tasks',*(['Year'] if 'Year' in i.tabs else [])):i.snapshot(k,i.wide(k))
    def toggle(self):
        i=self.current()
        if i and i.panel:
            for a in self.windows.values():a.showpanel('')
        else:self.openlast()
    def makeicon(self,look):
        """The pixel face of the companion, for the taskbar. Without one it is Moko's."""
        return QIcon(QPixmap.fromImage(stand_in.picture(look,3.6)[0].copy(15,20,64,64)))
    def wear_icon(self):
        look=self.packs.cast.get(self.o['character']);key=look and (look.id,look.version)
        if key!=self.worn:self.worn=key;self.icon=self.makeicon(look);self.app.setWindowIcon(self.icon);self.tray.setIcon(self.icon)
    def cleanup(self):
        if self.planner:self.guard(self.planner.stop)   # Its window goes first, so nothing holds a file when an update begins.
        self.guard(self.daybook.save)   # What is not on the disk yet, is written before anything else ends.
        if self.ledger:self.ledger.halt()
        self.cast.stop();self.words.stop();self.pops.stop();self.pins.close(self.clips)
        if self.hotkey:self.hotkey.set(False)
        self.handy.close()
        self.relay.listen(False)
        self.studio.ambient.close()
        self.live.stop()
        self.pulse.stop();self.tray.hide()
        for a in (self.pool,self.audio,self.player):a.shutdown(False,cancel_futures=True)
    def save(self):
        """The settings and the log of the days. False when that cannot be done. The log is written while Drift goes on, see daybook.save()."""
        tasks.zoned(self.o);tasks.mark_ids(self.o['tasks']);fine=self.known or self.takeover();text=json.dumps(self.o);now=time.monotonic()
        try:
            if fine:self.write(self.path,text)
        except OSError:fine=False
        if fine and now-self.copied>600:   # The copy of the last good one, see fetch().
            self.copied=now
            try:self.write(self.path.with_suffix('.copy.json'),text)
            except OSError:pass
        self.stored=self.daybook.save(False) and fine;self.nudge();return self.stored
    def write(self,path,text):
        tmp=path.with_suffix('.tmp')
        with open(tmp,'w') as f:f.write(text);f.flush();os.fsync(f.fileno())   # On the disk before it takes the name, for the case that the power fails.
        for n in (.01,.03,0):   # Something that looks at new files may hold it for a moment.
            try:tmp.replace(path);break
            except PermissionError:
                if not n:raise
                time.sleep(n)
    def takeover(self):
        """The settings file could not be opened at the start. As soon as it can, what it says counts, with what was changed here since then on top."""
        was,o=self.start,self.o
        if was is None:return False   # Drift is still starting.
        self.fetch(1);new,self.o=self.o,o
        if not self.known:return False
        for k,v in o.items():
            a=was.get(k)
            if k in ('tasks','notes'):
                old,here={json.dumps(r) for r in a},{json.dumps(r) for r in v};gone=old-here;mine=[r for r in v if json.dumps(r) not in old];name=lambda rows:{r[3]['id'] for r in rows if k=='tasks'};ids=name(mine)|name(a)-name(v)
                new[k]=mine+[r for r in new[k] if json.dumps(r) not in gone and not (k=='tasks' and tasks.info(r)['id'] in ids)]
            elif v!=a:new[k]={**new[k],**{b:c for b,c in v.items() if a.get(b)!=c}} if isinstance(v,dict) and isinstance(a,dict) else v
        o.update(new);self.packs.mend_choices();self.daybook.log=o['focuslog'];self.daybook.turn+=1
        for k in o:self.handy.changed(k)
        if o['clipboard'] and not self.pins.ready:self.job('pins',self.pins.load)
        if self.hotkey:self.hotkey.set(o['hotkey'])
        self.hear();self.sync();self.refresh();return True
    def notwritten(self):
        """The thread of the log could not write. From here on keep_trying does."""
        if not self.daybook.ok:self.stored=False;self.nudge()
    def keep_trying(self):
        """Once a second: what could not be saved is tried again. When that lasts, the second notch says so until it works."""
        if self.tale and not self.quiet:s=self.Signal('note','Drift',*self.tale,seconds=0,session='drift-settings');s.icon='Info';self.tale=None;self.relay.push(s)
        if self.stored or self.save():
            self.failing=0
            if self.notsaved:s,self.notsaved=self.notsaved,None;self.relay.drop(s)
            return
        self.failing+=1
        if self.failing>1 and not self.notsaved and not self.quiet:
            s=self.notsaved=self.Signal('note','Drift','Not saved',self.why,seconds=0,session='drift-notsaved');s.icon='Info';self.relay.push(s)
    # The planner. Everything here also works when it is not there.
    def guard(self,fn,*a):
        try:return fn(*a)
        except Exception as ex:report.caught(ex,'planner')
    def find_planner(self):
        """opens says whether there is a window to open. Until it has been proven on a Mac, the list of tasks opens there."""
        try:
            if 'planner' not in sys.modules and not getattr(importlib.util.find_spec('planner'),'origin',None):return   # Not part of this copy of Drift. The folder of the page alone is no module.
            import planner
            self.planner=planner.Planner(self,self.daybook);self.opens=WIN and planner.folder() is not None and QApplication.platformName()!='offscreen'
        except Exception as ex:self.planner=None;self.opens=False;report.caught(ex,'planner')
    def prepare(self):
        """The year is open, so the planner may be next. It gets ready where nobody sees it."""
        if self.opens and QApplication.platformName()!='offscreen':self.guard(self.planner.ready)
    def nudge(self):
        if self.planner:self.guard(self.planner.nudge)
    def openday(self,i=None,view='',**more):
        """The planner on the screen where somebody asked for it, at a view if one is named."""
        i=i or self.current()
        if i and self.opens:
            try:
                self.planner.want=dict(view=view,**more) if view else None;self.planner.open(i.scr)
                for a in self.windows.values():a.showpanel('')
                return
            except Exception as ex:report.caught(ex,'planner')
        self.without(i,view,**more)
    def without(self,i,view='',seconds=None,**_):
        """There is no planner to open: a rest is a break of the timer then, and everything else the list of tasks."""
        if view=='rest':self.timer.start(max(30,min(3600,int(seconds or 60))),'Break');self.refresh()
        elif i:i.showpanel('Tasks')
    def follow(self,do,i=None):
        """What the button of a line does, the same in the notch and in the planner. True when it did something."""
        do=do if isinstance(do,dict) else {};act=do.get('act')
        if act=='focus.start':return self.focus(do.get('id'),do.get('mins'))
        if act=='meeting.join':
            a=self.handy.meet.find(do.get('key'))
            if a:self.handy.meet.join(a)
            return bool(a)
        if act=='rest.begin':self.openday(i,'rest',session=do.get('session'),seconds=do.get('seconds'));return True
        if act=='task.add':
            import year
            row=year.made(str(do.get('text') or ''),dt.datetime.now())
            if row:self.o['tasks'].insert(0,row);self.act('tasks',2.5);self.save();self.refresh()
            return bool(row)
        if act=='open':self.openday(i,do.get('view') or '');return True
        if act=='tick':return self.tick(do.get('id'))['ok']
        if act=='track.add':
            try:trackers.add(self,do.get('id'),dt.date.today().isoformat(),do.get('by',1))
            except ValueError:return False
            self.save();self.refresh();return True
        if act=='page':return self.leaf(i or self.current(),do.get('page'),do.get('id'))
        return False
    def leaf(self,i,page,id=None):
        """The year tab at one of its pages."""
        if page=='life':page='health'   # Its name until now.
        if page not in ('now','habits','health','home','money','week','goals','year'):return False
        self.daybook.look['page']=page;self.save()
        if i:
            i.showpanel('Year')
            try:
                import yearpages
                if hasattr(yearpages,'go'):yearpages.go(i,page,id=id)
            except Exception as ex:report.caught(ex,'yearpages')
        self.refresh();return True
    def focus(self,id=None,mins=None):
        """Start the timer, on a task when one is named."""
        row=tasks.find(self.o['tasks'],id)
        if id and not row:return False
        self.studio.focus_on(row);self.timer.start(max(1,min(180,int(mins or self.o['minutes'])))*60);self.refresh();return True
    def tick(self,id,on=True):
        """The one way to tick a task, from wherever. It says how the task should be, so the same twice does no harm."""
        row=tasks.find(self.o['tasks'],id);now=dt.datetime.now();on=bool(on)
        if not row:return dict(ok=False,error='gone',say='That one is no longer there.')
        new=tasks.ticked(row,now)!=on
        if new:
            x=tasks.info(row);was=x['doneAt'];last=x['last']
            if on:[i.fall(id) for i in self.notches()]   # Before the row changes, so it stays there and is seen done.
            tasks.done(row,now);x=tasks.info(row)
            if on:self.daybook.mark(id,row[0],x['doneAt'],tasks.length(row))
            else:self.daybook.unmark(id,dt.datetime.fromtimestamp(was).date().isoformat() if was else last if tasks.isdate(last) else now.date().isoformat())
            trackers.by_task(self,id,on);self.act('cheer' if on else 'tasks',2.5);self.reminders.tick()
        saved=self.save();self.refresh();return dict(ok=True,id=id,on=on,changed=new,saved=saved)
    # Rest: water, stretch, eyes and cards wait, whatever the timer does.
    def rest(self,seconds):
        """Until then it is quiet. Somebody who never says that it is over, is not kept in it."""
        self.resting=time.time()+max(0,min(3600,seconds));self.quiet=True;self.refresh()
    def rested(self,seconds=0):
        """It is over, and that many seconds were really rested."""
        self.resting=0.;self.quiet=self.held
        if seconds>0:self.daybook.rested(dt.date.today().isoformat(),seconds)
        self.save();self.refresh()
    def hushed(self,kind='',gap=None):
        """Whether something has to wait for the end of a rest. A meeting that is two minutes away does not."""
        return time.time()<self.resting and not (kind=='meeting' and gap is not None and gap<=120)
    def newday(self,today):
        """Midnight, or the first start of a day: what was counted stays with the day it belongs to."""
        o=self.o;old=o['date']
        if tasks.isdate(old):self.daybook.count(old,focus=o['focuslog'].get(old,0),water=o['water'])
        o['date']=today;o['water']=self.daybook.day(today)['water'];o['daily']=0   # Not 0 when the clock was set back.
        self.save();self.refresh()
    def hear(self):
        """The notices of Claude Code and its limits come through the same door."""
        self.relay.listen(bool(self.o['claude'] or self.o['limitsLine']))
    def change(self,k,v):
        if k=='character':
            # Remember who was there. Picking somebody else ends the hiding, and then the face is back too.
            if v=='None':self.o['lastCharacter']=self.o[k] if self.o[k]!='None' else self.o['lastCharacter']
            elif self.o['companionWas']:self.o['pet']=self.o['pet'] or bool(self.o['companionWas'][-1]);self.o['companionWas']=[]
        self.o[k]=v
        if k=='adventure' and self.cast.stage:s=self.cast.stage;s.next=min(s.next,s.clock+{'Calm':240,'Lively':12}.get(v,45))   # The new pace counts at once.
        if k=='clipboard' and not v:self.clips.clear();self.pins.forget()
        if k=='clipboard' and v and not self.pins.ready:self.job('pins',self.pins.load)
        if k=='character':self.cast.forgive(v)
        if k=='ai' and not v:
            if self.ledger:self.ledger.halt()
            self.tokens=self.book=self.ledger=None
        if k=='system' and not v:self.stats=(0,0,[])
        if k=='covers' and v:self.studio.fetch_cover()
        if k=='media' and not v:self.track={};self.art=QPixmap();self.studio.ambient.close()
        if k=='keepFiles':self.studio.remember()
        if k=='hotkey' and self.hotkey:self.hotkey.set(v)
        if k in ('claude','limitsLine'):self.hear()
        if k=='codex':self.relay.offsets=None
        self.handy.changed(k)
        if k=='sensors' and not v:self.sensors=('','')
        if k=='lyrics' and not v:self.studio.lines=[];self.studio.lyric_key=None
        if k=='alerts':
            self.alert=('Waiting for an alert','Previews disappear automatically');self.lastalert=None
            if v:
                if WIN:
                    try:self.request=native.listen().request_access_async()
                    except Exception:self.alert=('Notification access unavailable','Windows requires a packaged app and permission.')
                else:
                    import ApplicationServices as AX
                    AX.AXIsProcessTrustedWithOptions({AX.kAXTrustedCheckOptionPrompt:True})
        if k in ('eyes','drink','rest'):self.due.pop(k,None)
        self.next.clear()
        self.save();self.sync();self.refresh()
    def place(self,i,edge,a,b):
        name=i if isinstance(i,str) else i.name
        self.o['positions'][name]=[edge,max(0,min(1,a)),0 if edge=='Top' else max(0,min(1,b))]
        self.save();self.refresh()
    def settings(self,index=0):
        spot=self.pref.geometry() if self.pref and self.pref.isVisible() else None
        old=self.pref
        if old:old.close()
        from front import tray_only,forward
        self.pref=tray_only(Preferences(self,index))
        if spot:self.pref.setGeometry(spot)
        self.pref.show();forward(self.pref)
        if old and not QApplication.activeModalWidget():old.deleteLater()   # A dialog may still belong to it.
    def trayclick(self,reason):
        if reason==QSystemTrayIcon.Trigger:self.openlast()
    def newer(self,now):
        """A song, a timer or a video that starts is newer than the widget used last, so the notch opens on it. A short pause does not count."""
        for k,on in dict(Home=self.studio.song().get('playing'),Timer=self.timer.total,Video=self.live.source).items():
            if not on:continue
            if now-self.going.get(k,0)>20:self.o['last']=k   # A video is no widget: the notch opens on it because it is showing.
            self.going[k]=now
    def openhome(self,home=True):
        self.hidden=0;self.sync()
        i=self.current()
        if i:i.showpanel('Home' if home else i.default())
    def openlast(self):
        """On the same widget as when the pointer opens it."""
        self.openhome(False)
    def current(self):
        s=self.app.screenAt(QCursor.pos())
        return next((i for i in self.windows.values() if i.scr==s and i.isVisible()),next((i for i in self.windows.values() if i.isVisible()),None))
    def buildmenu(self):self.populate(self.traymenu,self.current())
    def menu(self,i,point):
        q=QMenu()
        self.populate(q,i)
        q.exec(point)
        if not i.underMouse():i.showpanel('')
    def populate(self,q,i):
        q.clear()
        def add(k,fn):q.addAction(k,lambda checked=False:fn())
        add('Open Home',self.openhome);add('Settings…',self.settings)
        add('Displays…',lambda:self.settings('Displays'))
        if i:
            live=self.live.menu(q.parent() if isinstance(q.parent(),Island) else i)
            live.setTitle('Live video')
            q.addMenu(live)
            for e in ('Top','Left','Right'):add('Dock '+e.lower(),lambda x=e:self.place(i,x,.5,.5))
            stage=self.cast.stage
            if stage and stage.i is not i and i in self.cast.notches():add(f'Bring {stage.c.name} here',lambda:self.cast.move(i))
            if trip:=self.outing():add(*trip)
        paused=self.o['pause']>time.time()
        add('Resume companion' if paused else 'Pause companion for 30 min',lambda:self.change('pause',0 if paused else time.time()+1800))
        def hide():self.hidden=time.time()+3600;self.sync()
        self.handy.menu(add)
        add('Hide for an hour',hide);q.addSeparator();add('Quit Drift',self.app.quit)
    def sync(self,*args):
        screens=self.app.screens()
        if not screens:return
        for k,i in list(self.windows.items()):
            if i.scr not in screens or screen_id(i.scr)!=k:
                i.close();i.deleteLater();del self.windows[k]
        for s in screens:
            if screen_id(s) not in self.windows:
                self.windows[screen_id(s)]=Island(self,s)
                s.availableGeometryChanged.connect(self.refresh)
                s.geometryChanged.connect(self.refresh)
                s.logicalDotsPerInchChanged.connect(self.refresh)
        self.visibility()
    def visibility(self):
        o=self.o;s=self.app.screenAt(QCursor.pos())
        enabled=displays(o['mode'],list(self.windows),o['selected'],screen_id(self.app.primaryScreen()),screen_id(s) if s else '',self.active)
        for k,i in self.windows.items():
            vis=k in enabled and (k not in self.full or i.panel=='Prompter') and time.time()>=self.hidden
            if i.isVisible()!=vis:
                if vis:i.refresh();i.show()
                else:i.hide();i.showpanel('')
        if hasattr(self,'cast'):self.cast.sync();self.words.sync();self.pops.sync();self.wear_icon()
    def notches(self):
        """The main notches and the widgets that have one of their own."""
        return [*self.windows.values(),*self.pops.on.values()]
    def refresh(self,*args):
        for i in self.notches():
            if not i.dragging:i.refresh()
        self.nudge()
    def clip(self):
        self.seen=native.clip_seq()
        if not self.o['clipboard'] or native.private_clip():return
        board=self.app.clipboard();text=board.text()
        if text.strip():
            if len(text)>65536:return
            row=[text,time.time(),False]
        else:
            pic=clips.take(board.image(),native.clip_source(),self.clips)
            if not pic:return
            row=[pic.label,time.time(),False,pic]
        k=clips.key(row)
        if self.clips and clips.key(max(self.clips,key=lambda i:i[1]))==k:return
        row[2]=any(i[2] for i in self.clips if clips.key(i)==k)
        self.clips=[row]+[i for i in self.clips if clips.key(i)!=k]
        self.clips.sort(key=lambda x:not x[2]);self.clips=self.clips[:self.o['limit']];self.act('clip',2.2)
        self.refresh()
    def pins_full(self,n):
        self.relay.push(self.Signal('note','Drift','Too large to keep after a restart',f"{n} pinned picture{'s' if n>1 else ''} will be gone when Drift closes. Save {'them' if n>1 else 'it'} as a file to keep {'them' if n>1 else 'it'}.",seconds=15,session='drift-pins'))
    def awake(self):return self.o['character']!='None' and self.o['pause']<=time.time()
    def pet_on(self):
        """Whether the companion has its face in the notch."""
        return bool(self.o['pet']) and self.awake()
    def absent(self):
        """Who is hidden, or somebody else when that one is gone, and whether its face was in the notch."""
        o=self.o;was=o['companionWas'];name,face=was if len(was)==2 else (o['lastCharacter'],True);cast=self.packs.cast
        return next((k for k in (name,o['lastCharacter'],*self.packs.starters,'moko',*cast) if isinstance(k,str) and k in cast),'None'),bool(face)
    def bring_back(self,bare=False):
        """Show the companion that was hidden. Bare: with its face in the notch, also if that was off."""
        name,face=self.absent();self.o['companionWas']=[];self.change('pet',face or bare);self.change('character',name);self.packs.library_changed.emit()
    def outing(self):
        """What the menu offers to send the companion off its line: a walk along the floor, or a ball for those who do not know that."""
        stage=self.cast.stage
        if not stage:return
        from companion_page import tricks
        walk=any(k=='patrol' for k,_ in tricks(stage.c)) and 'patrol' in (*stage.c.tricks,*stage.stories);key='patrol' if walk else 'fetch'
        return f'Take {stage.c.name} for a walk' if walk else f'Throw {stage.c.name} a ball',lambda:self.cast.stage and self.cast.stage.request_trick(key)
    def calm(self):
        """Keep calm: the characters stay on their line. They also do while alerts are held back."""
        k=self.o['chill'];return self.quiet or k=='Always' or k=='Automatic' and (bool(self.full) or bool(self.timer.until) and self.timer.label!='Break')
    def tops(self,stage):
        """Window tops on the display of a stage, in its own coordinates: left, top, width."""
        try:rows=native.tops()
        except Exception:return []
        g=stage.i.scr.geometry();a=stage.geometry();d=stage.i.scr.devicePixelRatio() if WIN else 1;out=[]
        for l,t,r in rows:
            x,y,w=(l-g.x())/d-(a.x()-g.x()),(t-g.y())/d-(a.y()-g.y()),(r-l)/d
            if x+w>60 and x<a.width()-60 and 0<y<a.height():out.append((x,y,w))
        return out
    def act(self,kind,seconds=3.):
        """Something just happened, so the companion acts it out for a moment."""
        if self.o['react'] and self.pet_on():self.deed=(kind,time.time()+seconds);self.pulse.setInterval(40);self.refresh()
    def expression(self,view=''):
        """What the companion is doing: words for acts.Props. The open page comes first, then what goes on in the background."""
        n=time.time();song=bool(self.studio.song().get('playing'));sky=self.studio.weather and self.studio.weather['now'];sky=acts.sky(sky['weather_code'],sky['is_day']) if sky else ''
        if n<self.cool:return 'worried'
        if n<self.emote:return {'Feed':'eat','Play':'play'}.get(self.toy,'happy')
        if not self.o['react']:return ''
        if n<self.deed[1]:return self.deed[0]
        if any(a.kind=='ask' for a in self.relay.items):return 'alert'
        b=self.battery;page={'Tasks':'tasks','Year':'calendar','Notes':'writing','Shelf':'files','Drop':'files','Clipboard':'clip','Weather':sky,'Calendar':'calendar','AI usage':'code','Battery':'charge' if not b or b.power_plugged else 'battery' if b.percent<=20 else ''}.get(view,'')
        if page:return page
        if self.idle>180:return 'nap'
        if self.idle>172:return 'yawn'
        t=self.timer
        if t.until:return ('rest' if t.label=='Break' else 'focus')+(' music' if song else '')
        if self.stats[0]>88:return 'worried'
        if song:return 'music'
        if b and not b.power_plugged and b.percent<=12:return 'battery'
        return (self.context if self.context!='music' else '') or ('night' if dt.datetime.now().hour<5 else sky if sky in ('rain','snow') else '')
    def acting(self,now=None):
        """Keep a reaction moving throughout an activity."""
        now=now or time.time();seen=self.pet_on() or self.awake() and any(i.panel=='Companion' for i in self.notches());return self.o['motion'] and seen and (now<self.deed[1] or now<self.emote or bool(self.expression()))
    def care(self,k):
        now=time.time();o=self.o
        if now<self.cool:return
        self.emote=now+1.8;self.toy=''
        self.pokes=[a for a in self.pokes if now-a<2]
        self.meals=[a for a in self.meals if now-a<180]
        if k=='Pet':self.pokes.append(now)
        if len(self.pokes)>3:self.cool=now+4;self.say='A moment!';return
        if len(self.meals)>=4 and k!='Pet':self.say='Full for now';return
        if k=='Feed':self.meals.append(now)
        self.toy=k if k!='Pet' else '';self.say=random.choice(SAYS[k])
        before=o['xp']//10
        o['xp']+={'Pet':1,'Play':2,'Feed':3}[k]
        if k=='Feed':o['meals']+=1
        if before<o['xp']//10:self.say='Level up!'
        self.save();self.refresh()
    def drink(self,n=1):
        today=dt.date.today().isoformat()
        if self.o['date']!=today:self.newday(today)   # The first glass after midnight may come before the clock was looked at.
        self.o['water']=max(0,self.o['water']+n);self.daybook.count(today,water=self.o['water']);self.save()
        if n<0:self.refresh();return
        self.say='Goal reached!' if self.o['water']==self.o['goal'] else 'Cheers!'
        self.act('water',4)
        self.due.pop('drink',None);self.refresh()
    def zip(self,i):
        paths=self.files.copy()
        from front import pick
        path,_=pick(QFileDialog.getSaveFileName,'Save shelf as a new archive','Shelf.zip','Zip file (*.zip)')
        if path:self.job('zip',lambda:archive(paths,path))
    def job(self,k,fn):
        if k in self.queued:return
        self.queued.add(k)
        def task():
            try:v=fn()
            except Exception as ex:self.done.emit(k,None,ex)
            else:self.done.emit(k,v,None)
        (self.player if k in ('media','control','switch') else self.audio if k=='volume' or k.startswith('vol:') else self.pool).submit(task)
    def listening(self):
        """Whether Windows still answers what plays. When it does not for a quarter of a minute, say so once and offer to repair it."""
        now=time.monotonic();self.hung+=min(1.,max(0.,now-self.looped));self.looped=now   # A computer that slept does not count.
        if not self.o['media'] or not self.queued&{'media','control','switch'}:
            self.hung=0.;self.mending=False
            if self.stuck:s,self.stuck=self.stuck,None;self.relay.drop(s)
        elif self.mending:
            if self.hung>12:self.mending=False;self.unmended()
        elif self.hung>14 and self.stuck is None and WIN:
            s=self.stuck=self.Signal('note','Drift','Your music is not showing','The part of Windows that tells apps what plays has stopped answering. Repair starts it again. Your music goes on.',seconds=0,session='drift-media')
            s.icon='Info';s.buttons=(('mend','Repair'),('no','Not now'));s.act=self.mend;self.relay.push(s)
    def mend(self,choice):
        if choice!='mend':return
        self.hung=0.;self.mending=True
        def task():
            try:return native.mend_media()
            except Exception:return False
        self.job('mend',task)
    def unmended(self):
        s=self.stuck=self.Signal('note','Drift','That did not repair it','Sign out of Windows and in again. Then your music shows here.',seconds=12,session='drift-media');s.icon='Info';self.relay.push(s)
    def media(self,k,val=0):self.job('switch' if k=='switch' else 'control',lambda:native.media(k,val))
    def adjust(self,i,light,d):
        if light:
            index=self.app.screens().index(i.scr)
            self.job('bright:'+i.name,lambda:native.brightness(d*5,index))
        else:self.job('vol:'+i.name+':'+str(time.time()),lambda:native.volume('mute' if d=='mute' else d*2))
    def meter(self,i,k):
        if i and i.isVisible() and i.panel!='Prompter':
            i.hud=k;i.until=time.time()+1.6;i.refresh()
    @Slot(str,object,object)
    def receive(self,k,v,err):
        self.queued.discard(k)
        if err:report.work(k,err)
        i=self.current()
        if k=='pins':
            # Another program is using the file. Nothing is written until it could be read.
            if (err or v is None) and self.o['clipboard']:QTimer.singleShot(self.pins.again,self,lambda:self.job('pins',self.pins.load))
            else:self.clips=self.pins.merge(v or [] if self.o['clipboard'] else [],self.clips);self.refresh()
            return
        if self.handy.receive(k,v,err):self.refresh();return
        if k=='forecast':self.studio.got_weather(v,err)
        elif k=='lyrics' and self.o['lyrics']:
            self.studio.got_lyrics(v,err)
        elif k=='cover':self.studio.got_cover(v)
        elif k=='update':self.updater.found(v,err)
        elif k=='package':self.updater.loaded(v,err)
        elif k=='packs':self.packs.synced(v,err)
        elif k in ('character-catalog','character-install','character-import'):self.packs.library_result(k,v,err)
        elif k=='stats' and v and self.o['system']:self.stats=v
        elif k=='sensors' and v and self.o['sensors']:
            for app,was,label,symbol in zip(v,self.sensors,('Microphone in use','Camera in use'),('Mic','Camera')):
                if app and not was and i and not i.panel and not self.quiet:i.card(app[:1].upper()+app[1:],label,seconds=2.6,symbol=symbol)
            self.sensors=v
        elif k=='usage' and self.o['ai'] and not err:
            if v and v[0] is self.ledger:
                reader,self.book,self.prices=v;self.tokens=self.book.today()
                if not self.book.full:self.job('usage',lambda:self.tally(reader))
            else:
                # A previous reading finished after a disable / re-enable.
                self.next.pop('usage',None)
        elif k=='prices' and self.o['ai'] and v:self.next['usage']=0
        elif k=='mend':
            if self.mending and not v:self.mending=False;self.unmended()
            else:self.next['media']=time.time()+4   # Windows needs three seconds to start it.
        elif k=='switch' and err and self.o['media']:
            # The player closed or refused: keep what is on screen and read again at once.
            if i:i.card('Player unavailable','It may have closed or does not accept play')
            self.next['media']=0
        elif k in ('media','control','switch') and self.o['media']:
            if err:
                self.media_status='System media session unavailable'
                self.next['media']=time.time()+15
                if k=='control' and i:i.card('Control unavailable','Check the player or its permissions')
                self.track={}
            else:
                self.media_status='Play music in a supported app'
                named=lambda t:(t.get('title'),t.get('artist'))
                if self.track.get('art')!=v.get('art') or named(self.track)!=named(v):
                    self.art=QPixmap()
                    if v.get('art'):self.art.loadFromData(v['art'])
                    elif v:QTimer.singleShot(1800,self.studio.fetch_cover)
                self.track=v
                if v:v["received"]=time.monotonic()
                if k=='control':self.next['media']=0
        elif k.startswith('vol'):
            if err:
                if i and k!='volume':i.card('Volume unavailable','Check the active output')
                return
            changed=(self.vol,self.muted)!=v
            self.vol,self.muted=v
            # macOS shows its own indicator when the volume keys are used.
            if k!='volume' or (WIN and changed and getattr(self,'volready',False)):self.meter(self.windows.get(k.split(':')[1],i) if ':' in k else i,'Sound')
            self.volready=True
            if k=='volume':return
        elif k.startswith('bright:'):
            if err and i:i.card('Brightness unavailable','This display did not accept the change')
            else:self.bright=v;self.meter(self.windows.get(k[7:],i),'Light')
        elif k=='codex' and v and self.o['codex']:
            for project,text,error,session in v:self.relay.push(self.Signal('note' if error else 'done','Codex','Stopped early' if error else 'Finished',text,project,seconds=self.o['signalSecs'],session=session))
        elif k=='zip' and i:i.card('Could not save the archive' if err else 'Archive saved',v or 'Choose a new file name','Shelf')
        elif k=='alerts' and self.o['alerts']:
            if err:self.alert=('Access unavailable','Check notification permissions and app identity.' if WIN else 'Allow Accessibility in Privacy & Security.')
            elif v and self.lastalert is not None and v[0]!=self.lastalert and not self.quiet and i:
                fresh=not self.o['quietFeed'] or self.alert!=v[1:] or time.time()>self.alert_expire
                self.alert=v[1:];self.alert_expire=time.time()+10
                # Agent apps also raise a system toast. The richer signal wins when that is connected.
                sender=v[5] if len(v)>5 else ''
                if fresh and not (v[1].lower().startswith('claude') and self.o['claude'] and self.relay.seen):
                    self.relay.push(self.Signal('note',v[1],v[3] or 'New notification',v[4],seconds=self.o['signalSecs'],app=sender))
                self.feed.insert(0,(time.time(),v[1],v[2],sender));del self.feed[20:]
            if not err:self.lastalert=v[0] if v else 0
        self.refresh()

    def ready(self,k,n):
        now=time.time()
        if self.next.get(k,0)>now:return False
        self.next[k]=now+n
        return True
    def volume_shown(self):
        return 'Volume' in (self.o['left'],self.o['center'],self.o['right']) or any(i.isVisible() and i.panel in ('Home','Media','Lyrics','Tools') for i in self.notches())
    def read_panel(self):
        panels=[i.panel for i in self.notches() if i.isVisible()]
        if self.o['system'] and 'System' in panels and self.ready('stats',2):self.job('stats',stats)
        if 'AI usage' in panels and self.o['ai']:
            # Bind queued work to this opt-in. A delayed task cannot restart a
            # stopped reader or begin a download after AI usage is turned off.
            if self.ledger is None:self.ledger=ledger.Ledger()
            reader=self.ledger
            if self.ready('usage',20):self.job('usage',lambda:self.tally(reader))
            cache=self.path.parent/'prices.json'
            if self.ready('prices',3600) and prices.stale(cache):
                self.job('prices',lambda:not reader.stopped and prices.refresh(cache,updates.fetch))
    def tally(self,reader):
        """In the background: new lines of the Claude Code and Codex logs, and the prices to show them with."""
        if reader.stopped:return
        book=reader.update(recent=not reader.reads)
        if reader.stopped:return
        return reader,book,prices.table(self.path.parent/'prices.json')
    def loop(self):
        now=time.time();o=self.o
        # The system does not always announce a copy (macOS never does while another app is in front), so check the counter too.
        if self.ready('copied',1) and native.clip_seq()!=self.seen:self.clip()
        if self.ready('focus',.8):
            (l,t,r,b),name,normal,self.idle,dnd=native.foreground(o['notice'])
            self.full.clear()
            self.context=''
            if o['notice']:
                for label,apps in [('code','code pycharm studio terminal powershell iterm codex'),('calls','zoom teams facetime discord'),('design','figma photoshop illustrator'),('video','vlc quicktime'),('music','music spotify'),('writing','word writer notes notepad'),('game','steam minecraft roblox epicgames')]:
                    if any(a in name for a in apps.split()):self.context=label;break
            for s in self.app.screens():
                g=s.geometry();d=s.devicePixelRatio() if WIN else 1
                if g.x()<=(l+r)/2<g.x()+g.width()*d and g.y()<=(t+b)/2<g.y()+g.height()*d:self.active=screen_id(s)
                if o['fullscreen'] and normal and l<=g.x() and t<=g.y() and r>=g.x()+g.width()*d and b>=g.y()+g.height()*d:self.full.add(screen_id(s))
            if self.resting<=now:self.resting=0.
            self.held=o['quiet'] or dnd or bool(self.full) or self.context=='calls';self.quiet=self.held or self.hushed()
            self.visibility()
        if o['mode']=='Follow pointer':self.visibility()
        i=self.current()
        self.studio.ambient.tick()
        if self.timer.until and now>=self.timer.until:
            self.studio.complete()
        if self.ready('second',1):
            for a in self.windows.values():
                if a.view=='Idle' and a.isVisible():
                    if a.wide('Idle')!=a.goal and not a.inside:a.refresh()
                    else:a.repaint_area()
            self.studio.heartbeat();self.newer(now);self.keep_trying()
            today=dt.date.today().isoformat()
            if o['date']!=today:self.newday(today)
            if o['pause'] and o['pause']<=now:self.change('pause',0)
            if self.alert_expire and now>self.alert_expire:self.alert_expire=0;self.alert=('Waiting for an alert','Previews disappear automatically')
            self.clips=[a for a in self.clips if a[2] or now-a[1]<86400];self.pins.save(self.clips)
            hour=dt.datetime.now().hour
            active=o['start']<=hour<o['end'] if o['start']<o['end'] else hour>=o['start'] or hour<o['end']
            for key,head,desc,act in [('drink','Water break','Log a glass of water','Drank it'),('rest','Time to stretch',str(o['breaklen'])+' minutes away','Take break'),('eyes','Rest your eyes','Look 20 feet away for 20 seconds','Dismiss')]:
                if not o[key]:continue
                if key not in self.due or (self.idle>180 and o['smart']) or not active:self.due[key]=now+o[key]*60
                if self.due[key]<=now and i and not self.quiet and not i.hud and not i.panel:
                    self.due[key]=now+o[key]*60;self.remind=key;i.card(head,desc,act,25,'Sun' if key=='eyes' else '')
        if self.ready('battery',10):
            old=self.battery;self.battery=psutil.sensors_battery()
            a=self.battery
            if o['power'] and i and a and old and not self.quiet and (old.power_plugged!=a.power_plugged or old.percent>15>=a.percent):
                self.act('charge' if a.power_plugged else 'battery',6);i.card('Charging' if a.power_plugged else 'Low battery' if a.percent<=15 else 'On battery',f'{a.percent:.0f}% remaining','Battery',symbol='Battery')
        if self.quiet and not self.held and any(-120<a['start']-now<=120 for a in self.handy.meet.rows):self.quiet=False;self.handy.meet.tick(now);self.quiet=True   # The one thing a rest lets through.
        self.handy.tick(now)
        if self.ready('updates',5):self.updater.tick(now);self.welcome.tick(now)
        if self.ready('report',60):report.tick()
        if self.ready('season',30):self.packs.refresh()
        self.relay.tick(now,any(a.near for a in self.windows.values()))
        if o['codex'] and self.ready('codex',4):self.job('codex',self.relay.codex)
        # Reuse this inexpensive sample for the suit. The System panel's full
        # process list is unnecessary when the only event is a busy processor.
        director=getattr(self.cast.stage,'director',None)
        suit_cpu=o['system'] and director and director.enabled
        if (suit_cpu or {'Processor','Memory'}&{o['left'],o['center'],o['right']}) and self.ready('load',3):
            self.load=(psutil.cpu_percent(),psutil.virtual_memory().percent)
        if o['alerts'] and self.ready('alerts',2):self.job('alerts',native.notifications)
        self.listening()
        if o['media'] and self.ready('media',1.5 if self.track else 4):self.job('media',native.media)
        if WIN and o['sensors'] and self.ready('sensors',2):self.job('sensors',native.sensors)
        # On a Mac each reading starts a process, so it is read only while the notch shows it.
        if (WIN or self.volume_shown()) and self.ready('volume',1.6 if WIN else 3):self.job('volume',lambda:native.volume(0))
        self.read_panel()
        self.live.sync()
        self.words.sync();self.pops.tick(now)
        acting=self.acting(now)
        for a in self.windows.values():
            if not a.isVisible() or a.dragging:continue
            a.tick(now)
            if a.view in ('Home','Media','Lyrics','Timer','Focus','Playing') or a.view=='Year' and self.ready('year:'+a.name,1) and a.ask('stale') or a.hud or a.panel=='System' or (a.view in ('Idle','Tuck') and (now%6<.55 or acting)) or acting and a.panel and a.inside:
                if not a.frame.isActive():a.repaint_area()   # It paints by itself while something moves.
        fast=o['motion'] and (self.studio.song().get('playing') or now<self.emote) and i
        interval=32 if fast or any(a.hoverAt for a in self.windows.values()) else 45 if acting else 160 if any(a.panel for a in self.windows.values()) else 205
        if self.pulse.interval()!=interval:self.pulse.setInterval(interval)

def leave(pools,wait=3.):
    """End without waiting for a question to the system that never gets an answer. Python itself would wait for it for ever, and an update with it."""
    end=time.monotonic()+wait
    for t in [t for a in pools for t in a._threads]:
        t.join(max(0.,end-time.monotonic()))
        if t.is_alive():sys.stdout and sys.stdout.flush();os._exit(0)
def main():
    app=QApplication(sys.argv)
    app.setStyleSheet("""QMenu,QDialog,QDialog QLabel,QToolTip{background:#101114;color:#f3f3f6;font-size:13px}
    QMenu{padding:6px;border:1px solid #323438;border-radius:9px} QMenu::item{padding:7px 22px;border-radius:6px}
    QMenu::item:disabled{color:#83868a} QMenu::item:selected,QDialog QPushButton:hover{background:#30453f}
    QDialog QLineEdit,QDialog QPlainTextEdit,QDialog QPushButton{color:white;background:#25272b;padding:8px;border:1px solid #404244;border-radius:8px}
    QDialog QPushButton:default{background:#85e6ca;color:#121215}""")
    if not WIN:
        import AppKit
        AppKit.NSApplication.sharedApplication().setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)
    app.setApplicationName('Drift');app.setQuitOnLastWindowClosed(False)
    path=Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    import tempfile
    for folder in (path,Path(__file__).resolve().parent/'DriftData',Path(tempfile.gettempdir())/'Drift'):
        try:
            folder.mkdir(parents=True,exist_ok=True)
            lock=QLockFile(str(folder/'instance.lock'))
            if lock.tryLock(0):
                path=folder
                break
            if lock.error()==QLockFile.LockFailedError:return
        except OSError:continue
    else:return
    report.install(path)
    hub=Hub(app,path/'preferences.json')
    app.exec()
    lock.unlock();leave((hub.pool,hub.audio,hub.player))
if __name__=='__main__':main()
