"""Everyday tools of the notch: keep awake, hide from screen sharing, copy text from the screen, convert files, device
batteries, the teleprompter, and the parts that live in their own files (downloads, phone, meetings, AI limits)."""
from core import *
import bridge,convert,math,native
from PySide6.QtCore import QObject,QTimer,Qt,QRectF,QPointF,QUrl
from PySide6.QtGui import QCursor,QDesktopServices,QPainter,QColor,QPen,QFontMetricsF
from PySide6.QtWidgets import QApplication,QWidget
extras=dict(downloads=WIN,browserKey='',hideShare='Never',readKey=False,gear=True,meetLead=5,limitCards=True,script='',promptRate=130,promptSize=22,phoneOk=False)

class Snip(QWidget):
    """A frozen picture of one display. Drag over the part to read."""
    def __init__(self,owner,screen):
        super().__init__(None,Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.Tool)
        self.owner=owner;self.shot=screen.grabWindow(0);self.start=self.end=None
        native.overlay(self);self.setGeometry(screen.geometry());self.setCursor(Qt.CrossCursor);self.setAttribute(Qt.WA_DeleteOnClose);self.setWindowTitle('Drift copy text')
    def area(self):return QRectF(self.start,self.end).normalized() if self.start and self.end else QRectF()
    def paintEvent(self,e):
        from art import font
        p=QPainter(self);whole=QRectF(self.rect());p.drawPixmap(whole,self.shot,QRectF(self.shot.rect()));p.fillRect(whole,QColor(8,8,12,96));a=self.area()
        if a.width()>2 and a.height()>2:
            k=self.shot.width()/max(1,self.width());p.drawPixmap(a,self.shot,QRectF(a.x()*k,a.y()*k,a.width()*k,a.height()*k));p.setPen(QPen(QColor('#ffffff'),1.5));p.drawRect(a)
        else:
            p.setRenderHint(QPainter.Antialiasing);text='Drag over the text to copy it. Esc cancels.';p.setFont(font(14,True));w=QFontMetricsF(p.font()).horizontalAdvance(text)+44
            box=QRectF((self.width()-w)/2,self.height()*.12,w,42);p.setPen(Qt.NoPen);p.setBrush(QColor(16,17,20,235));p.drawRoundedRect(box,21,21);p.setPen(QColor('#f4f5f7'));p.drawText(box,Qt.AlignCenter,text)
        p.end()
    def mousePressEvent(self,e):
        if e.button()!=Qt.LeftButton:self.owner.unsnip();return
        self.start=self.end=e.position();self.update()
    def mouseMoveEvent(self,e):
        if self.start:self.end=e.position();self.update()
    def mouseReleaseEvent(self,e):
        a=self.area();k=self.shot.width()/max(1,self.width())
        if a.width()>6 and a.height()>6:
            image=self.shot.copy(QRectF(a.x()*k,a.y()*k,a.width()*k,a.height()*k).toAlignedRect()).toImage();image.setDevicePixelRatio(1);self.owner.unsnip();self.owner.read(image)
        else:self.start=self.end=None;self.update()
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape:self.owner.unsnip()
def reading(image):
    """Small text reads better when it is enlarged first."""
    if max(image.width(),image.height())<1100:image=image.scaled(image.width()*2,image.height()*2,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
    return bridge.read_text(image).strip()

class Prompter:
    """The words to read, how far they have moved, and how fast."""
    def __init__(self,o):self.o=o;self.at=0.;self.playing=False;self.last=0.;self.key=None;self.lines=[]
    @property
    def tall(self):return round(self.o['promptSize']*1.42)
    def wrap(self,width):
        from island import wrap
        from art import font
        key=(self.o['script'],self.o['promptSize'],width)
        if key!=self.key:
            ratio=self.at/max(1,self.full());self.key=key;self.lines=wrap(self.o['script'].strip(),font(self.o['promptSize'],True),width,4000)[0] if self.o['script'].strip() else []
            self.at=ratio*self.full()
        return self.lines
    def full(self):return max(0,(len(self.lines)-1)*self.tall)
    def pace(self):
        """Points per second for the chosen words per minute."""
        words=max(1,len(self.o['script'].split()));return self.o['promptRate']/60*max(1,len(self.lines))*self.tall/words
    def move(self):
        now=time.perf_counter();gap=min(.1,now-self.last);self.last=now
        if self.playing:
            self.at+=gap*self.pace()
            if self.at>=self.full():self.at=float(self.full());self.playing=False
    def play(self):
        if not self.playing and self.at>=self.full():self.at=0.
        self.playing=not self.playing and bool(self.lines);self.last=time.perf_counter()
    def scroll(self,d):self.at=max(0.,min(float(self.full()),self.at+d))

class Handy(QObject):
    def __init__(self,hub):
        super().__init__(hub);self.h=hub;self.o=hub.o
        self.awake=0;self.snips=[];self.prompter=Prompter(self.o);self.veiled={};self.hiding=False;self.gear=[];self.known=None;self.low=set();self.waiting={};self.work=None;self.keys=None
        from downloads import Downloads
        from phone import Phone
        from meet import Meetings
        from limits import Limits
        self.downloads=Downloads(self.h);self.phone=Phone(self.h);self.meet=Meetings(self.h);self.limits=Limits(self.h)
        self.watch=QTimer(self);self.watch.setInterval(60);self.watch.timeout.connect(lambda:27 in native.keypress() and self.unsnip())
    def listen(self):
        """The extra shortcut. It needs the running app, so it starts after the notch."""
        if not native.Hotkey:return
        if not self.keys:self.keys=native.Hotkey(self.snip,0x54,0xD1F8);self.h.app.installNativeEventFilter(self.keys)
        self.keys.set(self.o['readKey'])
    def close(self):
        if self.awake:bridge.awake(False)
        if self.keys:self.keys.set(False)
        self.unsnip();self.downloads.stop();self.phone.stop()
    def changed(self,k):
        if k in ('downloads','browserKey'):self.downloads.sync()
        if k=='readKey':self.listen()
        if k=='hideShare':self.guard()
    def card(self,title,sub='',seconds=3.5,symbol='Info'):
        i=self.h.current()
        if i and i.panel!='Prompter':i.card(title,sub,seconds=seconds,symbol=symbol)
    def say(self,kind,source,title,body='',icon='',buttons=(),act=None,seconds=0):
        s=self.h.Signal(kind,source,title,body,seconds=seconds or max(8,self.o['signalSecs']));s.icon=icon;s.buttons=buttons;s.act=act;self.h.relay.push(s);return s
    def panel(self,k):return any(i.panel==k and i.isVisible() for i in self.h.windows.values())
    def tick(self,now):
        h=self.h;o=self.o
        if h.ready('handy',1):
            b=h.battery
            if self.awake>0 and now>self.awake:self.stay(0);self.card('Keep awake ended','The computer can sleep again',symbol='Awake')
            elif self.awake and b and not b.power_plugged and b.percent<=20:self.stay(0);self.card('Keep awake ended','The battery is getting low',symbol='Battery')
            self.guard();self.meet.tick(now)
        if (o['gear'] or self.panel('Devices')) and h.ready('gear',5 if WIN else 30):h.job('gear',bridge.gear)
        if o['ai'] and h.ready('limits',15 if self.panel('AI usage') else 60):h.job('limits',self.limits.read)
    def receive(self,k,v,err):
        """Results of background work. True when the result was one of these."""
        if k=='gear':self.found(v or [])
        elif k=='limits' and v is not None:self.limits.got(v)
        elif k=='meetings':self.meet.got(v,err)
        elif k=='read':self.copied(v,err)
        elif k=='convert':self.converted(v,err)
        else:return k=='limits'
        return True
    # ---- keep awake
    def stay(self,minutes):
        """0 is off, -1 is until it is switched off."""
        self.awake=0 if not minutes else -1 if minutes<0 else time.time()+minutes*60
        if not bridge.awake(bool(self.awake)):self.awake=0
        self.h.refresh()
    def staying(self):
        return '' if not self.awake else 'On' if self.awake<0 else 'To '+clocktext(self.o,dt.datetime.fromtimestamp(self.awake),False)
    # ---- hide from screen sharing
    def guard(self):
        """Keep the notch out of recordings. The teleprompter is always left out."""
        from island import Overlay
        mode=self.o['hideShare'];self.hiding=mode=='Always'
        if mode=='In calls':
            try:self.hiding=bool(self.h.sensors[0] if self.o['sensors'] else WIN and native.sensors()[0]) or bridge.recorded()
            except OSError:pass
        for a in QApplication.topLevelWidgets():
            if not isinstance(a,Overlay) or not a.isVisible():continue
            on=self.hiding or getattr(a,'panel','')=='Prompter';key=int(a.winId())
            if self.veiled.get(key,False)!=on:bridge.veil(a,on);self.veiled[key]=on
    # ---- copy text from the screen
    def snip(self):
        if self.snips:return
        for i in self.h.windows.values():
            if i.panel:i.showpanel('')
        QTimer.singleShot(340,self.freeze)
    def freeze(self):
        if self.snips:return
        self.snips=[Snip(self,s) for s in self.h.app.screens()]
        for a in self.snips:a.show();a.raise_()
        at=self.h.app.screenAt(QCursor.pos());first=next((a for a in self.snips if a.geometry().contains(QCursor.pos())),self.snips[0]) if at else self.snips[0];first.activateWindow();first.setFocus();self.watch.start()
    def unsnip(self):
        rows,self.snips=self.snips,[];self.watch.stop()
        for a in rows:a.close()
    def read(self,image):self.h.job('read',lambda:reading(image))
    def copied(self,text,err):
        if err:return self.card('The text could not be read',str(err)[:60] if isinstance(err,bridge.Missing) else 'Try a smaller area',symbol='Scan text')
        if not text:return self.card('No text found','Try a larger or sharper area',symbol='Scan text')
        QApplication.clipboard().setText(text);n=len(text.split());self.card('Text copied',f'{n} word{"s"*(n!=1)}  ·  '+' '.join(text.split())[:34],symbol='Scan text')
    # ---- files on the shelf
    def offer(self,paths):
        """The menu of what these files can become."""
        rows=convert.choices(paths);self.h.studio.popup('Convert',[(text,lambda k=k:self.convert(k,paths)) for k,text in rows] or [('Only photos and PDFs can be converted',None)])
    def convert(self,key,paths):
        paths=list(paths)
        if 'convert' in self.h.queued:return self.card('Still working on the last one','Try again in a moment',symbol='Convert')
        self.h.job('convert',lambda:convert.run(key,paths));QTimer.singleShot(700,self,self.working)
    def working(self):
        if 'convert' not in self.h.queued or self.h.quiet or self.work:return
        s=self.h.Signal('load','Files','Converting','Originals stay as they are.',seconds=0);s.icon='Convert';s.progress=-1;self.work=s;self.h.relay.push(s)
    def converted(self,v,err):
        old,self.work=self.work,None
        if err:self.say('note','Files','That did not work',str(err)[:140] if isinstance(err,bridge.Missing) else 'The file may be damaged or in use.','Convert')
        else:
            made,text=v
            for a in made:self.downloads.mine(a)
            self.h.files[:0]=[a for a in made if a not in self.h.files]
            def act(choice):
                from downloads import reveal
                if choice in ('show','open') and made:reveal(made[0])
                return False
            self.say('done' if made else 'note','Files',text,('Added to your Shelf.' if made else 'Nothing needed to change.'),'Convert',(('show','Show in folder'),) if made else (),act)
            if made:self.h.act('files',2.5)
        if old:self.h.relay.drop(old,False)
        self.h.refresh()
    # ---- devices
    def found(self,rows):
        """Tell when a device connects and when one runs low."""
        self.gear=rows;names={a['name'] for a in rows}
        if self.known is None:self.known=names;self.low={a['name'] for a in rows if (a['level'] or 100)<=15};return
        for a in rows:
            name,level=a['name'],a['level']
            if name not in self.known:
                # The battery level arrives a moment after the connection.
                n=self.waiting[name]=self.waiting.get(name,0)+1
                if level is None and n<3:continue
                self.known.add(name);self.waiting.pop(name,None)
                if self.o['gear'] and not self.h.quiet:self.card(name,'Connected'+(f'  ·  {level}% battery' if level is not None else ''),symbol=a['kind'])
            if level is None:continue
            if level<=15 and name not in self.low:
                self.low.add(name)
                if self.o['gear'] and not self.h.quiet:self.card(name,f'{level}% battery left',5,a['kind'])
            elif level>25:self.low.discard(name)
        self.known&=names
    # ---- what clicks do
    def action(self,i,k,x=0):
        """A click in the notch. True when it was one of these."""
        h=self.h;o=self.o;f=self.phone;t=self.prompter
        if k=='Keep awake':self.stay(0 if self.awake else -1)
        elif k=='Copy text':self.snip()
        elif k=='Convert':self.offer(h.files)
        elif k=='Bluetooth':QDesktopServices.openUrl(QUrl('ms-settings:bluetooth' if WIN else 'x-apple.systempreferences:com.apple.Bluetooth'))
        elif k=='Phone':
            i.showpanel('Phone')
            if o['phoneOk']:f.start()
        elif k=='phone:start':o['phoneOk']=True;h.save();f.start()
        elif k=='phone:stop':f.stop();i.showpanel('Home')
        elif k=='phone:link':QApplication.clipboard().setText(f.url);f.status='Link copied'
        elif k=='Devices':i.showpanel('Devices');h.next['gear']=0
        elif k=='Prompter':
            i.showpanel('Prompter');self.guard()
            if not o['script'].strip():QTimer.singleShot(250,self.write)
        elif k=='Meetings':h.settings('Meetings')
        elif k.startswith('join:'):
            a=next((a for a in self.meet.rows if str(round(a['start']))+a['title']==k[5:]),None)
            if a:self.meet.join(a);i.showpanel('')
        elif k.startswith('prompt:'):
            c=k[7:]
            if c=='play':t.play()
            elif c=='restart':t.at=0.
            elif c in ('slower','faster'):o['promptRate']=max(60,min(260,o['promptRate']+(10 if c=='faster' else -10)));h.save()
            elif c in ('smaller','larger'):o['promptSize']=max(16,min(38,o['promptSize']+(2 if c=='larger' else -2)));h.save()
            elif c=='edit':t.playing=False;self.write()
            elif c=='close':t.playing=False;i.showpanel('');self.guard()
        else:return False
        h.refresh();return True
    def write(self):
        text=self.h.studio.editor('Teleprompter','Paste or type what you want to say. It scrolls under your camera. Check your sharing preview before sharing private text.',self.o['script'],True)
        if text is not None:self.o['script']=text[:60000];self.prompter.at=0.;self.h.save();self.h.refresh()
    def context(self,i,k):
        """A right click. True when it opened its own menu."""
        h=self.h
        if k=='Keep awake':
            h.studio.popup('Keep awake',[(text,lambda n=n:self.stay(n)) for text,n in (('For 30 minutes',30),('For 1 hour',60),('For 2 hours',120),('For 4 hours',240),('Until I switch it off',-1),('Let it sleep',0))])
        elif k.startswith('file:'):
            from downloads import reveal
            path=k[5:];jobs=convert.choices([path])
            def remove():
                if path in h.files:h.files.remove(path);h.refresh()
            h.studio.popup(Path(path).name,[('Open',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(path))),('Show in folder',lambda:reveal(path))]+[(text,lambda n=n:self.convert(n,[path])) for n,text in jobs]+[('Remove from Shelf',remove)])
        else:return False
        if not i.underMouse():i.leaveAt=time.time()+.7
        return True
    def menu(self,add):
        """Rows for the right-click menu of the notch."""
        add('Let the computer sleep' if self.awake else 'Keep the computer awake',lambda:self.stay(0 if self.awake else -1));add('Copy text from the screen',self.snip)
    def slot(self,k):
        """Text and icon of an idle item."""
        if k=='Next meeting':
            a=self.meet.next();now=time.time()
            return ('–' if not a else 'Now' if a['start']<=now else f"{math.ceil((a['start']-now)/60)} min" if a['start']-now<3600 else clocktext(self.o,dt.datetime.fromtimestamp(a['start']),False)),'Meeting'
        a=next((a for a in sorted(self.gear,key=lambda a:a['level'] if a['level'] is not None else 101)),None)
        return (f"{a['level']}%" if a and a['level'] is not None else '–'),(a['kind'] if a else 'Devices')
