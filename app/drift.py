from preferences import *
from PySide6.QtWidgets import QSystemTrayIcon,QFileDialog
from PySide6.QtCore import QObject,Signal,QLockFile,QStandardPaths,Slot
from PySide6.QtGui import QIcon
from concurrent.futures import ThreadPoolExecutor
import random,traceback,clips,ledger,prices,report,updates

class Walker(Overlay):
    def __init__(self,h,island,point=None):
        super().__init__()
        self.h=h
        self.island=island
        self.resize(118,105)
        self.begin=time.time()
        self.origin=point or island.island().center()
        self.drag=None
        self.pause=0
        self.anim=QTimer(self,timerType=Qt.PreciseTimer)
        self.anim.timeout.connect(self.step)
        self.anim.start(24)
        self.step();self.show()
    def step(self):
        if self.drag:return
        n=time.time()-self.begin
        if n>26 or not self.island.isVisible() or not self.h.pet_on():self.h.recall();return
        g=self.island.scr.availableGeometry()
        a=self.origin
        b=self.island.island().center()
        k=max(0,min(1,n/1.3,(26-n)/1.3))
        x=max(g.left()+60,min(g.right()-60,a.x()+math.sin(n*.32)*min(380,g.width()/3)))
        y=g.bottom()-abs(math.sin(n*5))*4
        src=b if n>24 else a
        if not self.underMouse():
            self.move(round(src.x()*(1-k)+x*k)-59,round(src.y()*(1-k)+y*k*k)-102)
        self.update()
    def mousePressEvent(self,e):self.drag=e.position().toPoint();self.picked=False
    def mouseMoveEvent(self,e):
        if self.drag:self.move(e.globalPosition().toPoint()-self.drag);self.picked=True
    def mouseReleaseEvent(self,e):
        self.drag=None
        if self.island.island().contains(e.globalPosition().toPoint()):self.h.recall()
        elif self.picked:self.origin=e.globalPosition().toPoint();self.begin=time.time()
        else:self.h.care('Pet')
    def paintEvent(self,e):
        p=QPainter(self)
        t=time.time()
        p.setRenderHint(QPainter.Antialiasing)
        scene=self.h.o['scene']
        if scene!='Plain':
            for i in range(9):
                x=(i*29+12*math.sin(t+i))%118;y=(i*17+t*27)%101
                if scene=='Gaming':rect(p,(t*45)%99,95,15,6,2,col('#ff687c'))
                else:rect(p,x,y,5,5,2,col('#fff6ed' if scene=='Christmas' else '#ff9f47'))
        pet(p,59,102,3,self.h.o,t*10,self.h.expression(),walking=True,t=t)
        if 8<t-self.begin<14 or t<self.h.emote:
            rect(p,10,2,98,22,11,col('#16161b'))
            label(p,10,2,98,22,self.h.say if t<self.h.emote else 'A little pat?',11,col('white'),True,True)
        p.end()

def worker_init():
    if WIN:
        sys.coinit_flags=0
        import ctypes
        ctypes.windll.ole32.CoInitializeEx(None,0)
class Hub(QObject):
    done=Signal(str,object,object)
    def __init__(self,app,path):
        super().__init__()
        self.app=app
        self.path=path
        from studio import Studio,extras
        import handy
        self.o=json.loads(json.dumps({**defaults,**extras,**handy.extras}))
        saved={}
        try:
            saved=json.loads(path.read_text())
            if saved.get('look')!=2:saved.update(style='Docked',opacity=100,look=2)
            self.o.update(saved)
        except (OSError,ValueError):pass
        from live import Live
        self.windows={}
        self.live=Live(self)
        from relay import Relay,Signal
        self.Signal=Signal;self.relay=Relay(self);self.feed=[];self.load=(0,0)
        self.files=[];self.clips=[];self.track={}
        self.art=QPixmap();self.timer=Timer()
        self.tokens=self.battery=self.walk=self.pref=None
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
        self.pool=ThreadPoolExecutor(3,initializer=worker_init)
        self.audio=ThreadPoolExecutor(1,initializer=worker_init)
        self.done.connect(self.receive,Qt.QueuedConnection)
        self.pins=clips.Pins(path.with_name('pins.dat'),self.pool,self.pins_full);self.pins.again=30000
        if self.o['clipboard']:self.job('pins',self.pins.load)
        else:self.pins.ready=True;self.pins.forget()
        self.icon=self.makeicon()
        app.setWindowIcon(self.icon)
        self.tray=QSystemTrayIcon(self.icon,self);self.tray.setToolTip('Drift')
        self.tray.activated.connect(self.trayclick)
        self.traymenu=QMenu()
        self.traymenu.aboutToShow.connect(self.buildmenu)
        self.tray.setContextMenu(self.traymenu)
        self.tray.show()
        self.hidden=0
        self.nextwalk=time.time()+self.o['interval']*60
        self.idle=0;self.quiet=False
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
        self.cast=Cast(self);self.packs.changed.connect(self.cast.sync)
        self.handy=handy.Handy(self)
        self.sync()
        app.screenAdded.connect(self.sync);app.screenRemoved.connect(self.sync);app.primaryScreenChanged.connect(self.sync)
        app.clipboard().dataChanged.connect(self.clip);self.seen=native.clip_seq()
        self.pulse=QTimer(self);self.pulse.timeout.connect(self.loop)
        self.relay.listen(self.o['claude'])
        self.loop();self.pulse.start(200)
        self.hotkey=native.Hotkey(self.toggle) if native.Hotkey else None
        if self.hotkey:app.installNativeEventFilter(self.hotkey);self.hotkey.set(self.o['hotkey'])
        self.handy.listen()
        app.aboutToQuit.connect(self.cleanup)
        QTimer.singleShot(950,self.prepare_text)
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
            for k in ('Home','Timer','Tools','Tasks'):i.snapshot(k,i.wide(k))
    def toggle(self):
        i=self.current()
        if i and i.panel:
            for a in self.windows.values():a.showpanel('')
        else:self.openhome()
    def makeicon(self):
        pm=QPixmap(64,64);pm.fill(Qt.transparent);p=QPainter(pm)
        pet(p,32,52,3,self.o,head=True);p.end()
        return QIcon(pm)
    def cleanup(self):
        if self.ledger:self.ledger.halt()
        self.cast.stop();self.pins.close(self.clips)
        if self.hotkey:self.hotkey.set(False)
        self.handy.close()
        self.relay.listen(False)
        self.studio.ambient.close()
        self.live.stop()
        self.pulse.stop();self.tray.hide()
        self.pool.shutdown(False,cancel_futures=True);self.audio.shutdown(False,cancel_futures=True)
    def save(self):
        try:
            tmp=self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.o));tmp.replace(self.path)
        except OSError:pass
    def change(self,k,v):
        self.o[k]=v
        if k=='clipboard' and not v:self.clips.clear();self.pins.forget()
        if k=='character':self.cast.forgive(v)
        if k=='ai' and not v:
            if self.ledger:self.ledger.halt()
            self.tokens=self.book=self.ledger=None
        if k=='system' and not v:self.stats=(0,0,[])
        if k=='covers' and v:self.studio.fetch_cover()
        if k=='media' and not v:self.track={};self.art=QPixmap();self.studio.ambient.close()
        if k=='keepFiles':self.studio.remember()
        if k=='hotkey' and self.hotkey:self.hotkey.set(v)
        if k=='claude':self.relay.listen(v)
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
        if k in ('pet','animal','motion','roam','interval','pause'):
            self.recall();self.nextwalk=time.time()+self.o['interval']*60
        self.next.clear()
        self.save();self.sync();self.refresh()
    def place(self,i,edge,a,b):
        name=i if isinstance(i,str) else i.name
        self.o['positions'][name]=[edge,max(0,min(1,a)),0 if edge=='Top' else max(0,min(1,b))]
        self.save();self.refresh()
    def settings(self,index=0):
        spot=self.pref.geometry() if self.pref and self.pref.isVisible() else None
        if self.pref:self.pref.close()
        self.pref=Preferences(self,index)
        if spot:self.pref.setGeometry(spot)
        self.pref.show();self.pref.raise_();self.pref.activateWindow()
    def trayclick(self,reason):
        if reason==QSystemTrayIcon.Trigger:self.openhome()
    def openhome(self):
        self.hidden=0;self.sync()
        i=self.current()
        if i:i.showpanel('Home')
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
            if self.pet_on():add('Call home' if self.walk else 'Explore desktop',lambda:self.recall() if self.walk else self.explore(i))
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
                if self.walk and self.walk.island==i:self.recall()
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
        if hasattr(self,'cast'):self.cast.sync()
    def refresh(self,*args):
        for i in self.windows.values():
            if not i.dragging:i.refresh()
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
    def pet_on(self):return self.o['pet'] and self.o['pause']<=time.time()
    def calm(self):
        """Chill Mode: the characters stay on their line. They also do while alerts are held back."""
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
        b=self.battery;page={'Tasks':'tasks','Notes':'writing','Shelf':'files','Drop':'files','Clipboard':'clip','Weather':sky,'Calendar':'calendar','AI usage':'code','Battery':'charge' if not b or b.power_plugged else 'battery' if b.percent<=20 else ''}.get(view,'')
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
        now=now or time.time();return self.o['motion'] and self.pet_on() and (now<self.deed[1] or now<self.emote or bool(self.expression()))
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
        idx=animals.index(o['animal'])
        self.toy=k if k!='Pet' else ''
        self.say={'Pet':['Purr…','Squeak!','Woof!','Chirp!'][idx],'Feed':foods[idx]+'!','Play':toys[idx]+'!'}[k]
        before=o['xp']//10
        o['xp']+={'Pet':1,'Play':2,'Feed':3}[k]
        if k=='Feed':o['meals']+=1
        if before<o['xp']//10:self.say='Level up!'
        self.save();self.refresh()
    def explore(self,i,point=None):
        if not self.pet_on() or self.walk:return
        if not self.o['motion']:i.card('Motion is off','Enable animation to explore','Settings');return
        self.walk=Walker(self,i,point);self.refresh()
    def recall(self):
        if self.walk:
            self.walk.anim.stop();self.walk.close();self.walk.deleteLater();self.walk=None
            self.nextwalk=time.time()+self.o['interval']*60;self.refresh()
    def drink(self):
        self.o['water']+=1;self.save()
        self.say='Goal reached!' if self.o['water']==self.o['goal'] else 'Cheers!'
        self.act('water',4)
        self.due.pop('drink',None);self.refresh()
    def zip(self,i):
        paths=self.files.copy()
        path,_=QFileDialog.getSaveFileName(None,'Save shelf as a new archive','Shelf.zip','Zip file (*.zip)')
        if path:self.job('zip',lambda:archive(paths,path))
    def job(self,k,fn):
        if k in self.queued:return
        self.queued.add(k)
        def task():
            try:v=fn()
            except Exception as ex:self.done.emit(k,None,ex)
            else:self.done.emit(k,v,None)
        (self.audio if k in ('volume','media','control','switch') or k.startswith('vol:') else self.pool).submit(task)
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
        if k=='forecast':
            self.studio.weather=v
            self.studio.status='Check the city name or connection' if err else ''
        elif k=='lyrics' and self.o['lyrics']:
            if v and v[0]==self.studio.lyric_key:self.studio.lines=v[1]
            self.studio.status='Lyrics unavailable' if err or not self.studio.lines else ''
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
        return 'Volume' in (self.o['left'],self.o['center'],self.o['right']) or any(i.isVisible() and i.panel in ('Home','Media','Lyrics','Tools') for i in self.windows.values())
    def read_panel(self):
        panels=[i.panel for i in self.windows.values() if i.isVisible()]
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
            self.quiet=o['quiet'] or dnd or bool(self.full) or self.context=='calls'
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
            self.studio.heartbeat()
            today=dt.date.today().isoformat()
            if o['date']!=today:o['date']=today;o['water']=o['daily']=0;self.save()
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
            if o['roam'] and o['motion'] and not o['calm'] and not self.quiet and i and not i.panel and now>self.nextwalk:self.explore(i)
        if self.ready('battery',10):
            old=self.battery;self.battery=psutil.sensors_battery()
            a=self.battery
            if o['power'] and i and a and old and not self.quiet and (old.power_plugged!=a.power_plugged or old.percent>15>=a.percent):
                self.act('charge' if a.power_plugged else 'battery',6);i.card('Charging' if a.power_plugged else 'Low battery' if a.percent<=15 else 'On battery',f'{a.percent:.0f}% remaining','Battery',symbol='Battery')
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
        if o['media'] and self.ready('media',1.5 if self.track else 4):self.job('media',native.media)
        if WIN and o['sensors'] and self.ready('sensors',2):self.job('sensors',native.sensors)
        # On a Mac each reading starts a process, so it is read only while the notch shows it.
        if (WIN or self.volume_shown()) and self.ready('volume',1.6 if WIN else 3):self.job('volume',lambda:native.volume(0))
        self.read_panel()
        self.live.sync()
        acting=self.acting(now)
        for a in self.windows.values():
            if not a.isVisible() or a.dragging:continue
            a.tick(now)
            if a.view in ('Home','Media','Lyrics','Timer','Focus','Playing') or a.hud or a.panel=='System' or (a.view in ('Idle','Tuck') and (now%6<.55 or acting)) or acting and a.panel and a.inside:a.repaint_area()
        fast=o['motion'] and (self.studio.song().get('playing') or now<self.emote) and i
        interval=32 if fast or any(a.hoverAt for a in self.windows.values()) else 45 if acting else 160 if any(a.panel for a in self.windows.values()) else 205
        if self.pulse.interval()!=interval:self.pulse.setInterval(interval)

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
if __name__=='__main__':main()
