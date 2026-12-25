from art import *
from core import *
import native,calendar,panels,clips,report,lyrics,stand_in,tasks
from motion import *
from PySide6.QtCore import QTimer,QPoint,QMimeData,QUrl,QEvent,QRect
from PySide6.QtGui import QCursor,QDrag,QDesktopServices,QRadialGradient
from PySide6.QtWidgets import QWidget,QApplication,QMenu,QToolTip
from types import SimpleNamespace
def arrows():
    """The keys left (-1) and right (1): which are down, and which were pressed since the last look. No window of Drift has the keyboard, so they are looked at like Escape is."""
    if QApplication.platformName()=='offscreen':return [],[]
    if WIN:a=[(by,native.u.GetAsyncKeyState(k)) for by,k in ((-1,0x25),(1,0x27))];return [by for by,n in a if n&0x8000],[by for by,n in a if n&1]
    return [by for by,k in ((-1,123),(1,124)) if native.Q.CGEventSourceKeyState(0,k)],[]
tabs=['Home','Year','Timer','Tasks','Notes','Shelf','Clipboard','Tools']
details=['Media','Lyrics','Companion','Weather','Inbox','Calendar','System','AI usage','Alerts','Battery','Devices','Phone']
headed=set(tabs+details)
sizes={k:(500,244) for k in headed}
sizes.update({k:(500,276) for k in ('Notes','Tasks','Shelf','Clipboard','Inbox')})
sizes.update(Timer=(500,252),Tools=(500,262),Lyrics=(500,378),Calendar=(500,282),Weather=(500,268),System=(500,258))
sizes['Year']=(500,284);sizes['AI usage']=(500,206);sizes['Alerts']=(500,196);sizes['Battery']=(500,196)
sizes.update(Prompter=(540,206),Video=(396,302),Live=(164,36),Idle=(196,36),Playing=(300,36),Focus=(206,36),Sound=(300,48),Light=(300,48),
    Card=(392,68),Drop=(330,84),Tuck=(54,36))
BEACON=404
tips={'Home':'Music','Source':'Choose the player','Output':'Sound output','Water':'Log a glass of water','Companion':'Your companion','Pet':'Give it a pat','Feed':'Give it a treat','Play':'Play with it','Play video':'Play or pause','play':'Play or pause','previous':'Previous song','next':'Next song',
    'Favorite':'Save this song','Live video':'Video in the notch','Lyrics':'Lyrics','Lyrics notch':'The line being sung, always in sight','Weather':'Weather','Calendar':'Calendar','Shelf':'Shelf for files','Clipboard':'Clipboard history',
    'Tools':'More tools','Notes':'Notes','Tasks':'Tasks','Timer':'Timer','Settings':'Settings','New':'Add one','Search':'Search','Focus task':'Choose what to focus on','\u2212':'Less time','-':'Less time','+':'More time','Start':'Start or pause',
    'Earlier':'The month before','Later month':'The month after','City':'Choose a city','Later':'More','Find cover':'Look for the cover picture'}
# Compact views stretch with the notch. Panels keep their layout and are revealed by it.
fluid=('Idle','Playing','Focus','Live','Tuck','Sound','Light','Card')
# The overlay window keeps one size so a resize never reaches the compositor. Transparent pixels pass clicks through.
BOX=(1400,600)
def clock(n):
    m,s=divmod(max(0,math.ceil(n)),60)
    return f'{m:02}:{s:02}'
def mem(n):return f'{n/2**30:.1f} GB' if n>=2**30 else f'{n/2**20:.0f} MB'
def num(n):return f'{n/1e6:.2f}M' if n>999999 else f'{n/1e3:.1f}K' if n>999 else str(n)
class Overlay(QWidget):
    def __init__(self):
        super().__init__(None,Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.Tool|Qt.WindowDoesNotAcceptFocus|Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_AlwaysShowToolTips)   # Otherwise only the active window has tips, and this one never is.
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.NoFocus)
        native.overlay(self)
class Island(Overlay):
    resting=False   # True keeps long titles still.
    def __init__(self,hub,screen):
        super().__init__()
        self.h=hub
        self.o=hub.o
        self.name=screen_id(screen)
        self.scr=screen
        self.setWindowTitle('Drift • '+self.name)
        self.setScreen(screen)
        self.setAcceptDrops(True)
        # The notch is hardly ever the active window, and Qt shows hints only there unless told otherwise.
        self.setAttribute(Qt.WA_AlwaysShowToolTips)
        self.selection=None
        self.video_rect=QRectF()
        self.panel=self.hud=self.hot=self.pressed=self.aiTool='';self.pointer=None;self.told=''
        self.text=self.sub=self.action=self.symbol=''
        self.until=self.hoverAt=self.leaveAt=self.pressAt=0
        self.sw_,self.sh_=Spring(196),Spring(36)
        self.tabl_,self.tabr_=Spring(186),Spring(220)
        self.gap_,self.bw_,self.tall_=Spring(0),Spring(84),Spring(34)
        self.side=1;self.peek=False;self.ping=0;self.dirty=QRect()
        self.hero_=Spring(1,.004);self.level_=Spring(0,.002);self.glow_=Spring(0,.004);self.load_=Spring(0,.002)
        from packs import Decor
        self.deco=Decor(self);self.deco.dress(hub.packs.now)
        self.hero=None;self.skip='';self.dir=0
        self.sig=None;self.sigOn=False;self.near=False;self.sigAt=self.sigNew=0
        self.fx={};self.seen={};self.lively=0;self.pull=0;self.born=0;self.stand=False
        self.soft_old=self.soft_new=None
        self.goal=(196,36);self.verse=lyrics.Flow();self.keeps={}
        self.off=QPointF(12,10)
        self.zoom=1
        self.suit_gaze=Spring(0,.012)
        self.suit_pitch=Spring(0,.012)
        self.suit_mask=Spring(0,.012)
        self.suit_prompt=''
        self.suit_held=False
        self.suit_toss=0.
        self.heat={}
        self.old=self.new=None
        self.changed=0
        self.items=[]
        self.pages=1
        self.page=0
        self.month=0
        self.sw=False
        self.daily=False
        self.scrub=0
        self.dragging=False
        self.inside=False
        self.view='Idle'
        self.last=0
        self.frame=QTimer(self,timerType=Qt.PreciseTimer)
        self.frame.timeout.connect(self.animate)
        self.refresh()
    was='';cached=body_items=();still=False
    @property
    def tabs(self):return ['Home']+[k for k in tabs if k in self.o['tabs']]
    @property
    def w(self):return self.sw_.v
    @property
    def ht(self):return self.sh_.v
    def placement(self):
        return self.o['positions'].get(self.name,['Top',.5,0])
    def area(self):
        """Only a notch at the top reaches over the menu bar of a Mac. At the sides it would cover the clock."""
        return native.area(self.scr) if self.placement()[0]=='Top' else self.scr.availableGeometry()
    def docked(self):return self.placement()[0]=='Top' and self.o['style']=='Docked'
    def span(self,w,h):
        """Screen rectangle for an island of this logical size, including its 12 by 10 shadow margin."""
        g=self.area()
        edge,a,b=self.placement();z=self.zoom
        w,h=(w+24)*z,(h+24)*z
        x=g.x()+g.width()*a-w/2
        y=g.y()+g.height()*b
        if edge in ('Left','Right'):
            x=g.x()-12*z if edge=='Left' else g.right()+1-w+12*z
            y-=h/2
        else:
            x=max(g.x(),min(g.right()+1-w,x))
            if self.docked():y-=10*z
        return QRectF(x,max(g.y()-10*z,min(y,g.bottom()+1-h)),w,h)
    def locate(self):
        if self.dragging:return
        g=self.area()
        self.zoom=z=min(self.o['scale']/100,g.width()/560,g.height()/480)
        area=self.span(self.w,self.ht)
        if WIN:box=self.span(min(BOX[0],g.width()/z)-24,min(BOX[1],g.height()/z)-24).toAlignedRect()
        else:
            box=area
            if self.sig:r=self.sigrect();box=area.united(QRectF(area.x()+(r.x()-12)*z,area.y()+(r.y()-2)*z,(r.width()+48)*z,(r.height()+28)*z))
            if self.deco.on:box=box.adjusted(0,0,0,self.deco.reach*z)
            if self.deco.bits:box=box.adjusted(-200*z,0,200*z,220*z)
            box=box.toAlignedRect()
        if self.geometry()!=box:self.setGeometry(box)
        self.off=QPointF((area.x()-box.x())/self.zoom+12,(area.y()-box.y())/self.zoom+10)
    def island(self):
        """Visible island in screen coordinates."""
        z=self.zoom
        return QRectF(self.x()+self.off.x()*z,self.y()+self.off.y()*z,self.w*z,self.ht*z).toAlignedRect()
    def point(self,e):return (e.position() if hasattr(e,'position') else QPointF(e.pos()))/self.zoom-self.off   # A request for a tip has only the second.
    def repaint_area(self):
        """Repaint only what the notches cover now and covered in the last frame."""
        z=self.zoom;w,h=max(self.w,self.goal[0]),max(self.ht,self.goal[1])
        now=QRectF(-(w-self.w)/2-16,-13,w+32,h+33)
        if self.sig:now=now.united(self.sigrect().adjusted(-26,-13,26,20))
        if self.deco.on:now=now.adjusted(0,0,0,self.deco.reach)
        if self.deco.bits:now=now.united(QRectF(self.w/2-460,-13,920,self.ht+300))
        area=QRectF((now.x()+self.off.x())*z,(now.y()+self.off.y())*z,now.width()*z,now.height()*z).toAlignedRect()
        self.update(area.united(self.dirty));self.dirty=area
    def wide(self,v):
        """Compact activities hug their text. Lists are as tall as their rows."""
        o=self.o;h=self.h
        if panels.size(h,v):return panels.size(h,v)
        if v in ('Home','Media','Lyrics') and o['media'] and len(h.track.get('players') or [])>1:return sizes[v][0],sizes[v][1]+40
        if v=='Idle':
            side=max(self.slot(o['left'])[0],self.slot(o['right'])[0])
            return max(o['idlew'],math.ceil(2*side+self.slot(o['center'])[0]+60)),o['idleh']
        if v in ('Tasks','Notes','Clipboard','Shelf','Inbox','Alerts'):
            n={'Shelf':h.files,'Inbox':h.studio.inbox,'Alerts':h.feed}.get(v)
            n=len(h.studio.rows(v) if n is None else n)
            if not n or v=='Clipboard' and not o['clipboard'] or v=='Alerts' and not o['alerts']:return 500,232
            return 500,102+37*min(4,n)+(14 if n>4 else 0)
        if v=='Playing':
            title=self.h.studio.song().get('title') or 'Music'
            return min(300,max(176,round(QFontMetricsF(font(12,True)).horizontalAdvance(title))+92)),o['idleh']
        if v=='Video' and self.h.live.portrait:return 290,421
        if v in ('Focus','Live','Tuck'):return sizes[v][0],o['idleh']
        return sizes[v]
    def refresh(self):
        h=self.h
        v=self.hud or self.panel
        if not v:
            if self.placement()[0] in ('Left','Right') and not self.inside:v='Tuck'
            elif h.live.source:v='Live'
            elif h.timer.total and self.o['timerPill']:v='Focus'
            elif h.studio.song().get('playing') and self.o['musicPill']:v='Playing'
            else:v='Idle'
        target=self.wide(v)
        if not self.panel and not self.hud and self.o['motion']:
            if self.pull:target=(target[0]-self.pull*.3,target[1]+self.pull)
            elif self.pressed=='base':target=(target[0]-7,target[1]-1.5)
            elif self.inside and self.o['grow']:target=(target[0]+12,target[1]+3)
        live=self.o['motion'] and self.isVisible()
        if v!=self.view:
            if live:
                self.travel(self.view,v)
                self.old=self.snapshot(self.view,(self.w,self.ht) if self.view in fluid else self.goal)
                self.soft_old=blurred(self.old)
                self.changed=time.perf_counter()
            self.was,self.view=self.view,v
            self.hot='';self.heat={}
            self.items=[]
        self.beacon(live)
        self.new=None
        x=self.tabspot(v)
        if x:
            was=(self.tabl_.to+self.tabr_.to)/2;half=20 if v=='Year' else 17 if self.stride>33 else 16   # Four digits are wider than a picture.
            if x!=was:self.dir=1 if x>was else -1
            self.tabl_.to,self.tabr_.to=x-half,x+half
            if not live or self.was not in headed:self.tabl_.snap();self.tabr_.snap()
        self.glow_.to=1. if v in ('Home','Media','Lyrics','Playing') and self.o['media'] and self.o['glow'] and self.o['theme'] in ('Dark','Midnight','Neon') else 0.
        if v in ('Sound','Light'):
            self.level_.to=0 if v=='Sound' and h.muted else (h.vol if v=='Sound' else h.bright)/100
            if not live or self.was in ('Sound','Light') and self.was!=v:self.level_.snap()
        if target!=self.goal:
            self.goal=target
            self.sw_.to,self.sh_.to=map(float,target)
        if live:
            if not self.settled():self.wake()
        else:
            for s in self.springs:s.snap()
            self.old=None
        self.locate()
        self.repaint_area()
    @property
    def springs(self):return self.sw_,self.sh_,self.tabl_,self.tabr_,self.gap_,self.bw_,self.tall_,self.hero_,self.level_,self.glow_,self.load_,self.suit_gaze,self.suit_pitch,self.suit_mask
    def fire(self,k,seconds=.7):
        """Start a short effect, such as the pop after a press."""
        if self.o['motion']:self.fx[k]=time.perf_counter();self.keep(seconds)
    def keep(self,seconds):
        """Keep drawing frames for a moment."""
        self.lively=max(self.lively,time.perf_counter()+seconds)
        if self.isVisible():self.wake()
    def age(self,k):return time.perf_counter()-self.fx.get(k,-9)
    def travel(self,a,b):
        """Artwork and the timer ring move between the small and the open notch instead of fading."""
        self.hero=None;self.skip='';home=('Home','Media','Lyrics');o=self.o
        ht=o['idleh'];art=((12,(ht-22)/2,22),(22,56,122));ring=((23,ht/2,8,2.6),(87,125,57,7))
        for kind,small,big,spots,ok in (('cover',('Playing',),home,art,o['media']),('ring',('Focus',),('Timer',),ring,self.h.timer.total and not self.sw)):
            if not ok:continue
            if kind=='cover' and 'Lyrics' in (a,b):spots=(art[0],(22,54,48))
            if a in small and b in big:self.hero=(kind,*spots)
            elif a in big and b in small:self.hero=(kind,spots[1],spots[0])
        if self.hero:self.skip=self.hero[0];self.hero_.snap(0);self.hero_.to=1.
    def beacon(self,live=True):
        """Point the second notch at the most urgent signal."""
        top=self.h.relay.items[0] if self.h.relay.items else None
        if top and top is not self.sig:
            self.sig=top;self.heat={};self.sigNew=time.perf_counter();self.load_.snap(max(0.,top.progress or 0.))
            if not self.sigOn:
                g,me,z=self.signal_geometry()
                room=(g.right()-me.right())/z
                self.side=1 if room>=BEACON+60 or room>=(me.x()-g.x())/z else -1
                self.sigAt=self.sigNew;self.bw_.snap(84);self.tall_.snap(self.o['idleh']-2);self.gap_.snap(self.hidden())
                if live:self.sw_.vel+=150;self.sh_.vel+=90
        self.sigOn=bool(top)
        self.stage()
        if not live:
            if not top:self.sig=None
            else:self.sigAt-=1;self.stage()
    def signal_geometry(self):
        """Screen, primary notch and scale in one coordinate system."""
        return native.area(self.scr),self.island(),self.zoom
    def beside(self):
        """Reserve room for the expanded alert, its gap and the screen margin."""
        if not self.docked() or self.o['signalPlace']!='Beside':return False
        g,me,z=self.signal_geometry()
        room=g.right()-me.right() if self.side>0 else me.left()-g.left()
        return room/z>=BEACON+60
    def flipped(self):
        g,me,z=self.signal_geometry()
        return me.bottom()+(self.sigheight(self.sig)+30)*z>g.bottom()
    def hidden(self):return -self.bw_.to-6 if self.beside() else -self.tall_.to-2
    def unfolded(self):
        """Details are open on arrival and under the pointer. After that only a slim notch stays."""
        s=self.sig;mode=self.o['signalFold']
        if self.near or mode=='Stay open':return True
        return time.perf_counter()-self.sigNew<(14 if s.kind=='ask' else 0 if mode=='Slim' else 5)
    def stage(self):
        """The drop leaves the notch first, then opens up. It folds before it goes back."""
        if not self.sig:return
        if self.sigOn:
            self.gap_.to=34 if self.beside() else 10
            if self.gap_.v>.7*self.gap_.to or self.bw_.to>84 or time.perf_counter()-self.sigAt>.6:
                self.peek=self.unfolded()
                self.bw_.to,self.tall_.to=(BEACON,self.sigheight(self.sig)) if self.peek else (self.slim(),self.o['idleh'])
        else:
            self.bw_.to,self.tall_.to=84,self.o['idleh']-2
            if self.bw_.v<190 and self.tall_.v<self.o['idleh']+30:
                self.gap_.to=self.hidden()
                if self.gap_.v<self.gap_.to+14:self.sig=None
    def slimtext(self,s):
        """One line for the folded state."""
        if s.kind=='ask':return 'Needs you',s.title
        if s.source in ('Claude Code','Codex'):return s.title,s.project
        if s.source=='Drift':return s.title,'' if s.progress is None else f'{round(100*self.load_.v)}%'
        if s.task:return short(s.title),s.left
        if s.source=='Calendar':return short(s.title),s.body.split('  ')[0]
        if s.source in ('Downloads','Files','Phone'):return short(s.title),'Done' if s.progress is None else f'{round(100*clamp(self.load_.v))}%' if s.progress>=0 else s.body.split('  ')[0]
        return s.source,s.title
    def slim(self):
        one,two=self.slimtext(self.sig)
        return min(300,44+QFontMetricsF(font(12,True)).horizontalAdvance(one)+(QFontMetricsF(font(12,bool(self.sig.task))).horizontalAdvance(two)+7 if two else 0)+17)
    def sigheight(self,s):
        if s.task:return 131+(12 if s.share is not None else 0)
        if s.kind=='ask':return 130+17*max(1,len(wrap(s.code,mono(12),BEACON-56,6)[0]))
        if s.buttons or s.progress is not None:return 70+17*max(1,len(wrap(s.body,font(12),BEACON-104,3)[0]))+(44 if s.buttons else 16)
        return 62+17*len(wrap(s.body,font(12),BEACON-104,3)[0]) if s.body else 66
    def sigrect(self):
        """Second notch, relative to the first one."""
        g,me,z=self.signal_geometry();w,h,gap=self.bw_.v,self.tall_.v,self.gap_.v
        if self.sig and self.sig.kind=='ask' and self.o['motion']:nudge=shake(time.perf_counter()-self.sigNew-.5)
        else:nudge=0
        low,high=(g.x()-me.x())/z+14,(g.right()+1-me.x())/z-14
        if self.beside():
            x=self.w+gap if self.side>0 else -gap-w
            return QRectF(max(low,min(high-w,x))+nudge,0,w,h)
        x=max(low+BEACON/2,min(high-BEACON/2,self.w/2))
        return QRectF(x-w/2+nudge,-gap-h if self.flipped() else self.ht+gap,w,h)
    def slot(self,k):
        """Width, text and icon of one idle item."""
        o=self.o;h=self.h;s=h.studio;bat=h.battery
        if k in ('Nothing','Companion') and (k=='Nothing' or h.pet_on()):return (0 if k=='Nothing' else 34),'',''
        if k in ('Music bars','Companion'):return 20,'',''
        if k in ('Next meeting','Device battery'):text,ic=h.handy.slot(k);return QFontMetricsF(font(12,True)).horizontalAdvance(text)+20,text,ic
        sky=s.weather and s.weather['now']
        text,ic={'Time':lambda:(clocktext(o),''),'Date':lambda:(dt.datetime.now().strftime(dates.get(o['datefmt'],'%a %d')),''),
            'Weather':lambda:(s.degrees(sky['temperature_2m']) if sky else '–',sky_icon(sky['weather_code'],sky['is_day']) if sky else 'Weather'),
            'Battery':lambda:(f'{bat.percent:.0f}%' if bat else 'AC','Charge' if not bat or bat.power_plugged else 'Battery'),
            'Water':lambda:(f"{o['water']}/{o['goal']}",'Water'),'Processor':lambda:(f'{h.load[0]:.0f}%','Cpu'),'Memory':lambda:(f'{h.load[1]:.0f}%','Memory'),
            'Volume':lambda:(f'{h.vol}%','Mute' if h.muted else 'Sound'),'Next task':lambda:(next((o['tasks'][n][0][:22] for n in tasks.order(o['tasks'],dt.datetime.now()) if not tasks.ticked(o['tasks'][n],dt.datetime.now())),'No tasks'),'Todo')}[k]()
        return QFontMetricsF(font(12 if ic or k=='Date' else 13,True)).horizontalAdvance(text)+(20 if ic else 0),text,ic
    @property
    def stride(self):return 38 if len(self.tabs)<8 else 33   # From one tab to the next. All of them have to leave room for the name.
    def tabspot(self,v):
        if v not in headed:return 0
        k='Home' if v in ('Media','Lyrics') else 'Tools' if v in details else v
        row=self.tabs
        return 469-self.stride*(len(row)-(row.index(k) if k in row else 0))
    def fading(self):return self.old is not None and time.perf_counter()-self.changed<.52
    def settled(self):return self.ambient() and not self.deco.moving and not self.alive()
    def alive(self):
        """Something on the year tab still moves. Never with motion off."""
        return self.view=='Year' and self.o['motion'] and self.isVisible() and bool(panels.yearview) and bool(self.ask('lively'))
    def ask(self,name,*a):
        """Something of the year tab. A mistake in there must not stop the notch."""
        try:return getattr(panels.yearview,name)(self,*a) if panels.yearview else None
        except Exception as ex:report.caught(ex,'year')
    def fall(self,id):
        """A task was ticked somewhere, so the year tab shows it done for a moment."""
        if self.view=='Year' and self.isVisible():self.ask('drop',id);self.keep(.3)
    def ambient(self):
        """Nothing of the notch itself moves, at most the snow and the lights."""
        return not (self.fading() or time.perf_counter()<self.lively or any(s.moving for s in self.springs) or self.sig and (not self.sigOn or time.perf_counter()-self.sigNew<1.5))
    def showEvent(self,e):
        """Grow out of the screen edge."""
        super().showEvent(e)
        if self.o['motion'] and self.docked():
            self.sw_.v=self.goal[0]*.5;self.sh_.v=1.;self.born=time.perf_counter();self.keep(.6)
    def wake(self):
        if not self.frame.isActive():
            self.last=time.perf_counter()
            self.frame.start(max(7,int(1000/max(60,self.scr.refreshRate()))))
    def animate(self):
        now=time.perf_counter();dt=min(.034,now-self.last);self.last=now
        if not self.o['motion']:
            for s in self.springs:s.snap()
            self.old=None;self.heat={};self.fx={};self.lively=0
        pace={'Relaxed':.72,'Normal':1.08,'Fast':1.5}.get(self.o['speed'],1.08);feel=self.o['bounce']
        open_=self.sh_.to>=self.sh_.v;kind='follow' if self.pull else 'soft' if open_ else 'fade'
        # Width leads and height follows, so the shape flows instead of scaling.
        self.sw_.step(dt,kind,pace*1.07,feel);self.sh_.step(dt,kind,pace*.97,feel)
        self.hero_.step(dt,'soft',pace,'None' if feel=='None' else 'Subtle')
        self.suit_gaze.step(dt,'trail',pace,feel)
        self.suit_pitch.step(dt,'trail',pace,feel)
        self.suit_mask.step(dt,'soft',pace,feel)
        self.tabl_.step(dt,'trail' if self.dir>0 else 'lead',pace,feel);self.tabr_.step(dt,'lead' if self.dir>0 else 'trail',pace,feel)
        self.stage()
        # Surface tension holds the drop back for a moment before it lets go.
        if self.sigOn and 0<self.gap_.v<27:self.gap_.vel*=math.exp(-dt*(34 if self.beside() else 12))
        self.gap_.step(dt,'settle',pace*1.05,feel);self.bw_.step(dt,'soft',pace*1.1,feel);self.tall_.step(dt,'soft',pace*1.05,feel)
        self.level_.step(dt,'follow',1,feel);self.glow_.step(dt,'fade',pace*.6,'None');self.load_.step(dt,'soft',1,'None');self.deco.step(dt)
        self.fx={key:at for key,at in self.fx.items() if now-at<1.2}
        k=1-math.exp(-dt*24)
        if self.hot not in ('','base') and self.o['motion']:self.heat.setdefault(self.hot,0.)
        for key,val in list(self.heat.items()):
            to=1. if key==self.hot else 0.
            self.heat[key]=val+(to-val)*k
            if abs(to-val)<.02:
                if to:self.heat[key]=1.
                else:del self.heat[key]
        warm=any(val!=1. for val in self.heat.values())
        if not self.fading():self.old=None
        if self.settled() and not warm:
            self.frame.stop();self.old=self.new=self.soft_old=self.soft_new=self.hero=None;self.skip=''
        elif self.frame.isActive():
            # Snow and swinging lights alone do not need every frame of the screen.
            quick=max(7,int(1000/max(60,self.scr.refreshRate())));pace=33 if self.ambient() and not warm else quick
            if self.frame.interval()!=pace:self.frame.setInterval(pace)
        self.locate()
        self.repaint_area()
    def showpanel(self,k):
        if k!=self.panel and not self.h.pops.out(k):self.h.studio.search.pop(k,None)
        if k:self.raise_()   # A widget may lie over it.
        if k!=self.panel:self.aiTool=''
        if k=='Weather' and self.o['city'] and not self.h.studio.weather:self.h.studio.fetch_weather()
        if k=='Lyrics' and k!=self.panel:self.h.studio.lyric_next=0.   # Somebody wants to see them, so what could not be loaded is asked for at once.
        place=k or self.panel
        if place in headed and self.o['last']!=place:self.o['last']=place;self.h.save()
        self.panel=k
        self.hud=''
        self.hoverAt=0
        self.page=self.month=0
        self.leaveAt=time.time()+2 if k and not self.inside and k not in panels.sticky else 0
        self.refresh()
        self.h.read_panel()
        self.h.live.sync()
        if k=='Year':QTimer.singleShot(400,self,lambda:self.panel=='Year' and self.h.prepare())   # Whoever stays a moment may open the day.
    def card(self,title,sub='',action='',seconds=4,symbol=''):
        if self.panel=='Prompter':return
        self.hud='Card'
        self.text,self.sub,self.action=title,sub,action
        self.symbol=symbol or {'Drank it':'Water','Take break':'Timer','Dismiss':'Sun','Battery':'Battery','Shelf':'Shelf','Settings':'Settings','Inbox':'Mail','Timer':'Timer','Alerts':'Alerts'}.get(action,'Info')
        self.until=time.time()+seconds
        self.raise_();self.refresh()
    def leave(self):
        self.inside=False
        self.hoverAt=0
        self.hot='';self.pointer=None;self.told=''
        if self.panel and self.panel not in panels.sticky:self.leaveAt=time.time()+self.o['delay']/1000
        self.refresh()
        if self.o['motion']:self.wake()
    def follow_suit(self,pos,t):
        """Drive the portrait from this display's cursor and its own stage."""
        centre=self.island().center()
        if self.view=='Idle':
            # The closed notch can put its companion in any of three slots.
            step=round((self.w/2-34)*self.zoom)
            if self.o['center']!='Companion':
                if self.o['left']=='Companion':centre.setX(centre.x()-step)
                elif self.o['right']=='Companion':centre.setX(centre.x()+step)
                else:return
        elif self.view in headed:
            centre=self.island().topLeft()+QPoint(round(34*self.zoom),round(25*self.zoom))
        dx=(pos.x()-centre.x())/self.zoom
        dy=(pos.y()-centre.y())/self.zoom
        gaze=clamp(dx/110,-1.,1.)
        pitch=clamp(dy/240,-1.,1.)
        hover=(self.view in ('Idle','Tuck') and abs(dx)<17 and abs(dy)<14) or self.hot in ('Pet','Companion')
        stage=getattr(getattr(self.h,'cast',None),'stage',None)
        mask=float(hover)
        prompt=''
        if stage and stage.i is self and getattr(stage,'director',None) and self.o['react']:
            body=stage.hero
            held=stage.grab is body
            if self.suit_held and not held:
                self.suit_toss=t+.85
            self.suit_held=held
            scene=getattr(stage,'suit_scene',None)
            if held:
                prompt='pull'
            elif t<self.suit_toss:
                prompt='throw'
            elif scene:
                prompt={'service':'weld','repair':'weld','workshop':'weld','escape':'scan',
                        'shower':'scan','invasion':'scan','guard':'nap','fireworks':'shades',
                        'terminal':'code','focus_mode':'focus','dance_music':'music'}.get(scene.key,'peek')
                if scene.key in ('craft','encounter','playtime','festival'):prompt=scene.key
                if scene.key in ('assembly','heist') and scene.helmet<.65:
                    mask=1.
            elif stage.performing or t%17<2.2:
                prompt='peek'
            if prompt and not hover:
                # Stage positions are logical pixels relative to native.area.
                gaze=clamp((stage.x()+body.x-centre.x())/(98*self.zoom),-1.,1.)
                pitch=clamp((stage.y()+body.y-centre.y())/(160*self.zoom),0.,1.)
        elif self.suit_held:
            self.suit_held=False
        if prompt!=self.suit_prompt:
            self.suit_prompt=prompt
            self.wake()
        for spring,target in ((self.suit_gaze,gaze),(self.suit_pitch,pitch),(self.suit_mask,mask)):
            if abs(target-spring.to)>.035:
                spring.to=target
                self.wake()
        if prompt in ('pull','throw','scan','weld') or hover:
            self.keep(.18)

    def tick(self,t):
        if QApplication.activeModalWidget() or QApplication.activePopupWidget():
            if self.leaveAt:self.leaveAt=t+1
            return
        pos=QCursor.pos();main=self.island().adjusted(-8,-8,8,8).contains(pos);self.near=self.onsignal(pos)
        if self.o['character']!='None' and self.o['motion'] and self.h.pet_on():
            self.follow_suit(pos,t)
        if self.sig and self.sigOn:
            if self.unfolded()!=self.peek:self.wake()
            elif self.sig.kind=='ask' and not self.peek and t-self.ping>4:self.ping=t;self.fire('ping',.95)
        over=main or self.near
        if self.inside and not main and not self.pressed:self.leave()
        if self.hoverAt and t>=self.hoverAt:
            self.hoverAt=0
            if self.inside and not self.hud and not self.pressed and not self.panel:self.showpanel(self.default())
        if self.leaveAt and t>=self.leaveAt and not self.pressed:
            self.leaveAt=0
            if not self.inside:self.showpanel('')
        if self.hud and self.hud!='Drop' and t>self.until and not (self.hud=='Card' and self.inside):
            self.hud=self.text=self.sub=self.action=''
            self.refresh()
        if self.panel and self.panel!='Prompter' and not self.hud and not self.pressed:
            keys=native.keypress()
            if 27 in keys or (1 in keys and not over):self.showpanel('')
        if over and self.view=='Year' and not self.hud:self.browse(*arrows())
        else:self.held=None
    held=None
    def browse(self,down,pressed):
        """Left and right turn the pages of the year while the pointer is on them. What was pressed before it came does not count."""
        if self.held is not None:
            for by in (-1,1):(by in pressed or by in down and by not in self.held) and self.ask('turn',by)
        self.held=down
    def default(self):
        """Where the notch opens: on the pinned widget, or the one used last, or on what is going on."""
        k={'Live':'Video','Focus':'Timer','Playing':'Media'}.get(self.view,'Home');o=self.o;song=self.h.studio.song();music='Home','Media','Lyrics';last=o['last']
        if self.h.pops.out(last) or last in tabs and last not in self.tabs:last=''   # In a notch of its own, or hidden in Settings.
        want=next((a for a in (o['pinned'],last) if a in headed),'')
        if want and want not in music:return want
        if want and k not in music:k='Home'
        # Whoever left the notch with the lyrics open finds them again while music plays.
        if k in ('Home','Media') and o['media'] and o['lyrics'] and (o['lyricsView'] or want=='Lyrics') and not self.h.pops.out('Lyrics') and song.get('playing') and not song.get('local'):return 'Lyrics'
        return k
    def onsignal(self,pos):
        if not self.sigOn:return False
        z=self.zoom;r=self.sigrect();g=self.island()
        return QRectF(g.x()+r.x()*z,g.y()+r.y()*z,r.width()*z,r.height()*z).adjusted(-4,-4,4,4).contains(QPointF(pos))
    def enterEvent(self,e):self.track(QCursor.pos())
    def track(self,pos):
        """Only the main notch opens on hover. Moving over the second notch keeps it in place."""
        if self.inside or not self.island().contains(pos):return
        self.inside=True
        self.leaveAt=0
        if self.o['hover'] and not self.panel and not self.hud:self.hoverAt=time.time()+self.o['dwell']/1000;self.h.pulse.setInterval(25)
        self.refresh()
    def leaveEvent(self,e):
        if self.inside:self.leave()
    def along(self,x):
        """How far along the bar of the song. The lyrics have it somewhere else."""
        a,n=(66,368) if self.panel=='Lyrics' else (166,308);return max(0,min(1,(x-a)/n))
    def hit(self,e):
        pt=self.point(e)
        for r,k in reversed(self.items):
            if r.contains(pt):return k
        return 'base'
    def mousePressEvent(self,e):
        self.hoverAt=0
        if e.button()==Qt.RightButton:
            k=self.hit(e)
            if k.startswith('Shortcut '):self.h.studio.edit_slot(int(k[-1])-1)
            elif self.h.handy.context(self,k):pass
            else:self.h.menu(self,e.globalPosition().toPoint())
            return
        self.pressed=self.hit(e)
        if self.pressed=="Scrub":self.scrub=self.along(self.point(e).x())
        if self.pressed=='Crop':
            self.crop_start=self.point(e)
            self.selection=None
        self.down=e.globalPosition().toPoint()
        self.delta=self.down-self.pos()
        self.pressAt=time.time()
        if self.pressed=='base' and not self.panel:self.refresh()
        self.update()
    def mouseMoveEvent(self,e):
        self.track(e.globalPosition().toPoint())
        if self.sig and self.near!=self.onsignal(e.globalPosition().toPoint()):self.near=not self.near;self.wake()
        k=self.hit(e)
        if self.hot!=k:
            self.hot=k
            self.setCursor(Qt.PointingHandCursor if k!='base' or not self.panel else Qt.OpenHandCursor)
            if self.o['motion']:self.wake()
            self.repaint_area()
        if self.view=='Year' and not self.pressed:self.over(e)
        if self.pressed=='Scrub':
            self.scrub=self.along(self.point(e).x());self.update();return
        if not self.pressed or (e.globalPosition().toPoint()-self.down).manhattanLength()<6:return
        if self.pressed=='Crop':
            self.selection=QRectF(self.crop_start,self.point(e)).normalized().intersected(self.video_rect)
            self.update()
        elif self.pressed.startswith('file:'):
            path=self.pressed[5:]
            self.pressed=''
            drag=QDrag(self);m=QMimeData();m.setUrls([QUrl.fromLocalFile(path)]);drag.setMimeData(m)
            drag.exec(Qt.CopyAction)
        elif self.pressed=='base' and self.docked() and self.o['motion'] and not self.panel and not self.hud and self.stretch(e.globalPosition().toPoint()-self.down):pass
        elif self.pressed=='base':
            self.pull=0
            self.dragging=True
            self.frame.stop()
            self.move(e.globalPosition().toPoint()-self.delta)
        elif self.pressed=='Pet' and abs(e.globalPosition().x()-self.down.x())>16:
            self.h.care('Pet')
            self.down=e.globalPosition().toPoint()
    def stretch(self,d):
        """Pull the notch down against its spring. Let go to open it, or pull further to move it."""
        if abs(d.x())/self.zoom>70 or d.y()/self.zoom>170:return False
        self.pull=rubber(d.y()/self.zoom);self.refresh()
        return True
    def mouseReleaseEvent(self,e):
        k=self.pressed
        self.pressed=''
        self.update()
        if self.pull:
            far=self.pull>26;self.pull=0
            if far:self.showpanel(self.default())
            else:self.refresh()
            return
        if k=='base' and not self.panel:self.refresh()
        if k=='Crop':
            area=self.selection
            self.selection=None
            view=self.video_rect
            if area and area.width()>15 and area.height()>15 and view.width()>0 and view.height()>0:
                prev=self.h.live.crop
                self.h.live.crop=QRectF(prev.x()+prev.width()*(area.x()-view.x())/view.width(),
                    prev.y()+prev.height()*(area.y()-view.y())/view.height(),
                    prev.width()*area.width()/view.width(),prev.height()*area.height()/view.height())
            return
        if self.dragging:
            self.dragging=False
            g=self.scr.availableGeometry();body=self.island()
            a=(body.center().x()-g.x())/g.width()
            b=(body.y()-10*self.zoom-g.y())/g.height()
            edge='Left' if body.x()<g.x()+8 else 'Right' if body.right()>g.right()-8 else 'Top' if b<.02 else 'Free'
            self.h.place(self,edge,a,(body.center().y()-g.y())/g.height() if edge in ('Left','Right') else b)
            return
        if k and (k=='Scrub' or k==self.hit(e)):self.activate(k,self.point(e).x())
    def over(self,e):
        """The pointer over the year. A day says at once what it held, without the usual wait."""
        at=self.pointer=self.point(e);tip=self.ask('tip',at.x(),at.y()) or ''
        if tip:QToolTip.showText(e.globalPosition().toPoint(),tip,self)
        elif self.told:QToolTip.hideText()
        if tip!=self.told:self.told=tip;self.repaint_area()
    def tip(self,k):
        """What a click does, in a few words."""
        if k=='Year':return tabname(k)+' at a glance'
        if k in ('base','Scrub') or self.view=='Tools' and k not in tabs+['Settings','Calendar','Companion']:return ''
        head,_,rest=k.removeprefix('year:').partition(':')
        if self.view=='Year' and head in self.parts:return self.ask('says',k) or {'open':'Open the day' if self.h.opens else 'Open your tasks','add':'Add a task','tick':'Mark as done','do':'Do this now'}.get(head,'')
        if head=='row':
            what=rest.split(':')[0];return {'done':'Mark as done','edit':'Edit','focus':'Start a focus session on this','remove':'Remove','pin':'Pin to the top','copy':'Copy','note':'Save as a note'}.get(what,what.capitalize())
        if head=='signal':return {'open':'Open','close':'Close','later':'Remind me again in a while','done':'Mark as done','skip':'Leave this one out','tomorrow':'Same time tomorrow','move':'Remind me then','focus':'Start a focus session on this','join':'Join the meeting','allow':'Allow it','deny':'Do not allow it'}.get(rest.split(':')[-1],'')
        if head=='pop':return 'Close' if rest=='close' else 'Close its own notch' if self.h.pops.out(rest) else 'Open in its own notch'
        if head=='pin':return 'Stop opening here' if self.o['pinned']==rest else 'Always open here'
        if head=='player':
            who=next((a for a in self.h.track.get('players') or [] if a['id']==rest),None);return f"Play {who['app']}" if who else 'Play this one'
        if head in ('prompt','phone'):return {'slower':'Slower','faster':'Faster','restart':'From the start','edit':'Edit the text','play':'Play or pause','link':'Copy the address'}.get(rest,rest.capitalize())
        if head=='Line':return 'Jump to this line'
        if head=='file':return 'Right-click to convert or open'
        if head=='remove':return 'Remove from the shelf'
        if head in ('ai','alert'):return 'Back' if rest=='back' else ''   # These rows already say what they are.
        if head=='join':return 'Join'
        if k.startswith('Shortcut '):return (self.o['shortcuts'][int(k[-1])-1] or 'Add a shortcut')+' · Right-click to change'
        return tips.get(k,rest or k)
    def event(self,e):
        if e.type()==QEvent.ToolTip:
            k=self.hit(e);at=self.point(e)
            tip=self.view=='Year' and self.ask('tip',at.x(),at.y()) or self.tip(k)
            if tip:QToolTip.showText(e.globalPos(),tip,self)
            else:QToolTip.hideText()
            return True
        return super().event(e)
    roll=(0,0);rolled=0;turned=False
    def swipe(self,e):
        """Steps of a trackpad or Magic Mouse, which send dozens of small moves where a wheel sends one click."""
        if e.phase()==Qt.ScrollMomentum:return QPoint()
        now=time.time()
        if e.phase()==Qt.ScrollBegin or now-self.rolled>.3:self.roll=(0,0);self.turned=False
        self.rolled=now;d=e.pixelDelta();x,y=self.roll=self.roll[0]+d.x(),self.roll[1]+d.y()
        if abs(x)>abs(y):
            # One song per swipe, however long it is.
            if self.turned or abs(x)<60:return QPoint()
            self.turned=True;return QPoint(x,0)
        if abs(y)<24:return QPoint()
        self.roll=(0,0);return QPoint(0,y)
    def leaf(self,e):
        """Over the year a wheel turns one page for each of its clicks. Fingers turn one page and then rest until they are lifted."""
        if e.phase()==Qt.ScrollMomentum:return
        d=e.angleDelta() if e.pixelDelta().isNull() else e.pixelDelta();now=time.time();fresh=e.phase()==Qt.ScrollBegin or now-self.rolled>.3;self.rolled=now;n=d.y() if abs(d.y())>=abs(d.x()) else d.x();self.hoverAt=0
        if e.pixelDelta().isNull() and e.phase()==Qt.NoScrollPhase and n and not n%120:
            for _ in range(abs(n)//120):self.ask('turn',-1 if n>0 else 1)
            return
        if fresh:self.roll=(0,0);self.turned=False
        self.roll=(0,self.roll[1]+n)
        if not self.turned and abs(self.roll[1])>=60:self.turned=True;self.ask('turn',-1 if self.roll[1]>0 else 1)
    def wheelEvent(self,e):
        if self.view=='Year' and self.point(e).y()>=46 and not e.modifiers()&Qt.ShiftModifier:self.leaf(e);return
        d=e.angleDelta()
        if self.panel!='Prompter' and (not e.pixelDelta().isNull() or e.phase()!=Qt.NoScrollPhase):d=self.swipe(e)
        if d.x() and abs(d.x())>abs(d.y()):self.h.studio.media('next' if d.x()>0 else 'previous');return
        if not d.y():return
        self.hoverAt=0
        sign=1 if d.y()>0 else -1
        if self.panel in headed and self.point(e).y()<46:
            self.cycle(-sign)
        elif self.panel=='Prompter':self.h.handy.prompter.scroll(-d.y()/2.4);self.repaint_area()
        elif self.panel in ('Shelf','Clipboard','Tasks','Notes','Inbox'):
            self.page=max(0,min(self.pages-1,self.page-sign))
            self.update()
        else:
            light=bool(e.modifiers()&Qt.ShiftModifier);level=self.h.bright if light else self.h.vol
            if self.o['motion'] and self.hud in ('Sound','Light') and (sign>0 and level>=100 or sign<0 and level<=0):self.sw_.vel+=230*sign;self.keep(.3)
            self.h.adjust(self,light,sign)
    def cycle(self,step):
        row=self.tabs;at=round((self.tabspot(self.panel)-469)/self.stride)+len(row)
        self.showpanel(row[(at+step)%len(row)])
    def dragEnterEvent(self,e):
        if any(u.isLocalFile() for u in e.mimeData().urls()):
            e.setDropAction(Qt.CopyAction);e.accept()
            self.hud='Drop';self.refresh()
    def dragMoveEvent(self,e):e.setDropAction(Qt.CopyAction);e.accept()
    def dragLeaveEvent(self,e):
        self.hud='';self.refresh()
    def dropEvent(self,e):
        old=len(self.h.files)
        for u in e.mimeData().urls():
            path=u.toLocalFile()
            if path and path not in self.h.files:self.h.files.append(path)
        e.setDropAction(Qt.CopyAction);e.accept()
        self.pages=1
        self.page=0
        self.sh_.vel+=260;self.sw_.vel-=320;self.h.act('files',2.5)
        self.card(f'{len(self.h.files)-old} added to Shelf','Original files stay in place','Shelf',1.9)
    parts=('page','open','more','add','tick','do','set','thing','habit','home','list','spend','jar','bill','day','step','goal')   # What can be pressed on the pages of the year.
    def press(self,key):
        """The page knows best what its parts do. What it leaves to the notch happens here."""
        h=self.h;head,_,rest=key.partition(':')
        if self.ask('press',key):pass
        elif head=='open':h.openday(self)
        elif head=='add':h.studio.entry('Tasks')
        elif head=='tick':row=tasks.find(self.o['tasks'],rest);row and h.tick(rest,not tasks.ticked(row,dt.datetime.now()))
        h.refresh()
    def activate(self,k,x=0):
        h=self.h;o=self.o;t=h.timer
        self.new=None;self.fire(k)
        if k.startswith('year:') or self.view=='Year' and k.partition(':')[0] in self.parts:self.press(k.removeprefix('year:'));return
        if k.startswith('signal:'):
            _,n,choice=k.split(':');s=next((a for a in h.relay.items if a.id==int(n)),None)
            if s and choice!='peek':h.relay.answer(s,choice)
            return
        if k.startswith('player:'):h.studio.switch(k[7:]);return
        if k.startswith('pop:'):h.pops.toggle(k[4:],self);return
        if k.startswith('pin:'):o['pinned']='' if o['pinned']==k[4:] else k[4:];h.save();h.refresh();return
        if k.startswith('Line:'):
            L=h.studio.lines;j=int(k[5:])
            if j<len(L):h.studio.media('seek',L[j][0])
            return
        if k=='Home' and self.panel=='Lyrics':o['lyricsView']=False;h.save()
        if k.startswith('ai:'):
            part=k[3:]
            if part in ('claude','codex'):self.aiTool=part
            elif part=='back':self.aiTool=''
            elif part in ('1','7','30'):o['aiPeriod']=int(part);h.save()
            return
        if k.startswith('alert:'):
            j=int(k[6:])
            if j<len(h.feed):e=h.feed[j];native.show_app(e[1],e[3] if len(e)>3 else '')
            return
        if h.handy.action(self,k,x) or h.studio.action(self,k,x):return
        if k=='Displays':h.settings('Displays')
        elif k=='Companion settings':h.settings('Companion')
        elif k=='Choose one':h.settings('Characters')
        elif k=='Bring back':h.bring_back()
        elif k=='Wake up':h.change('pause',0)
        elif k=='base':
            if self.onsignal(QCursor.pos()):return
            if self.hud=='Card':self.activate(self.action or 'Dismiss')
            elif not self.panel:self.showpanel(self.default())
        elif k=='Close':self.showpanel('')
        elif k=='Live video':
            h.live.menu(self).exec(QCursor.pos())
        elif k=='Reset crop':h.live.crop=QRectF(0,0,1,1)
        elif k=='Disconnect':h.live.stop()
        elif k=='Play video':h.live.control('play')
        elif k=='Back':self.showpanel('Home')
        elif k in sizes:self.showpanel(k)
        elif k=='Settings':h.settings(self.panel if self.panel in ('Alerts','AI usage','Media','Clipboard','System') else 0)
        elif k in ('Pet','Feed','Play'):h.care(k)
        elif k in ('Water','Drank it'):
            self.hud=''
            h.drink()
        elif k=='Dismiss':self.hud=self.text=self.action=self.sub='';self.refresh()
        elif k=='Later':h.due[h.remind]=time.time()+600;self.activate('Dismiss')
        elif k=='Take break':
            if t.total:self.card('Timer in use','Finish your current timer first','Timer')
            else:t.start(o['breaklen']*60,'Break');self.showpanel('')
        elif k=='Mute':h.adjust(self,False,'mute')
        elif k in ('play','previous','next'):h.studio.media(k)
        elif k=='Seek':h.media('seek',max(0,min(1,(x-22)/376))*h.track['duration'])
        elif k=='Power settings':native.power_settings()
        elif k in ('5 min','15 min','25 min','50 min'):o['minutes']=int(k.split()[0]);h.save()
        elif k in ('−','+'):o['minutes']=min(180,max(1,o['minutes']+(1 if k=='+' else -1)));h.save()
        elif k=='Start':t.start(o['minutes']*60);self.showpanel('')
        elif k=='Stop':t.stop()
        elif k=='+1 min':t.extend()
        elif k in ('Pause','Resume'):t.pause()
        elif k in ('Stopwatch','Countdown'):self.sw=not self.sw
        elif k=='Go':h.swstart=time.time()
        elif k=='Hold':h.swtime+=time.time()-h.swstart;h.swstart=0
        elif k=='Reset':h.swstart=h.swtime=0
        elif k=='Clear shelf':h.files.clear()
        elif k=='Copy paths':QApplication.clipboard().setText('\n'.join(h.files));self.card('Paths copied',seconds=1.5)
        elif k=='Zip':h.zip(self)
        elif k.startswith('file:'):QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(k[5:]).parent)))
        elif k.startswith('remove:') and k[7:] in h.files:h.files.remove(k[7:])
        elif k=='Clear history':h.clips.clear();h.pins.forget()
        elif k.startswith('copy:') and int(k[5:])<len(h.clips):
            clips.put(h.clips[int(k[5:])]);self.card('Copied',seconds=1)
        elif k.startswith('pin:') and int(k[4:])<len(h.clips):
            item=h.clips[int(k[4:])];item[2]=not item[2]
            h.clips.sort(key=lambda i:not i[2])
        elif k in ('‹','›'):self.page=max(0,min(self.pages-1,self.page+(1 if k=='›' else -1)))
        elif k in ('Hourly','Five days'):self.daily=k=='Five days'
        elif k in ('Earlier','Later month'):self.month+=1 if k=='Later month' else -1
        elif k=='Today':self.month=0
        h.refresh()

    def snapshot(self,v,goal):
        """Render one view's body once, so a transition only has to move pixels."""
        z=self.zoom;d=self.devicePixelRatioF()
        pm=QPixmap(math.ceil(goal[0]*z*d),math.ceil(goal[1]*z*d))
        pm.setDevicePixelRatio(d)
        keep=self.items;self.still=True
        def canvas(again):
            self.items=[];pm.fill(Qt.transparent);p=QPainter(pm)
            p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform);p.scale(z,z);return p
        try:self.steady(canvas,lambda p:self.draw(p,v,goal,'body'))
        finally:self.still=False
        self.cached,self.items=self.items,keep
        return pm
    def outline(self,w,h):
        edge=self.placement()[0]
        r=min(h/2,17 if self.o['theme']=='Neon' else self.o['corner'])
        if edge in ('Left','Right'):
            path=QPainterPath();path.addRoundedRect(QRectF(0,0,w,h),r,r)
            return path.united(box(0 if edge=='Left' else w-r,0,r,h))
        if self.docked():return notch(w,h,min(r,max(6,self.o['corner']*(.54+.46*smooth((h-40)/120)))),min(11,h*.28) if self.o['shoulders'] else 0)
        if h<60:
            path=QPainterPath();path.addRoundedRect(QRectF(0,0,w,h),r,r);return path
        return squircle(w,h,r)
    def paintEvent(self,e):
        def canvas(again):
            p=QPainter(self)
            if again:p.setCompositionMode(QPainter.CompositionMode_Source);p.fillRect(self.rect(),Qt.transparent);p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.scale(self.zoom,self.zoom);p.translate(self.off);return p
        try:self.steady(canvas,self.shell)
        except Exception as ex:report.caught(ex,'notch')
    def steady(self,canvas,paint):
        """Paint. When the character turns out to be broken, start once more with a plain one, and then with the one that stands in."""
        for n in range(3):
            self.stand=n>1
            p=canvas(n>0)
            try:paint(p);return
            except report.Unfit:
                if n>1:raise
            finally:p.end()
    def shade(self,p,path,clip=None):
        """The soft shadow around a notch: ten wide strokes on top of each other."""
        p.save();p.setBrush(Qt.NoBrush)
        if clip:p.setClipRect(clip,Qt.IntersectClip)
        for j in range(1,11):p.setPen(QPen(col('#000000',.024),j*1.9));p.translate(0,.28);p.drawPath(path)
        p.restore()
    def kept(self,p,name,key,box,paint):
        """Things that look the same frame after frame are drawn once and kept as a picture, on exactly the same pixels."""
        t=p.deviceTransform();z=t.m11();p.save();p.resetTransform();dpr=p.deviceTransform().m11();p.restore()   # The target may have another scale than this window.
        if t.m12() or t.m21() or abs(z-t.m22())>.001:return paint(p)
        at=t.map(box.topLeft());ox,oy=math.floor(at.x()),math.floor(at.y());fx,fy=at.x()-ox,at.y()-oy
        key=(key,round(z,3),round(fx,2),round(fy,2),dpr);old=self.keeps.get(name)
        if not old or old[0]!=key:self.keeps[name]=[key,None];return paint(p)
        if old[1] is None:
            pm=QPixmap(math.ceil(box.width()*z+fx)+1,math.ceil(box.height()*z+fy)+1);pm.fill(Qt.transparent);q=QPainter(pm)
            q.setRenderHint(QPainter.Antialiasing);q.setRenderHint(QPainter.SmoothPixmapTransform);q.translate(fx,fy);q.scale(z,z);q.translate(-box.x(),-box.y());paint(q);q.end()
            pm.setDevicePixelRatio(dpr);old[1]=pm
        p.save();p.resetTransform();p.drawPixmap(p.deviceTransform().inverted()[0].map(QPointF(ox,oy)),old[1]);p.restore()
    def shell(self,p):
        p.save();self.body(p);p.restore();self.deco.front(p)
    def skin(self,p,shape,cw):
        """A notch without anything on it."""
        o=self.o;bg,fg,mut,acc=themes[self.look];docked=self.docked()
        if o['theme']=='Cat' and not docked:
            for x in (16,cw-32):rect(p,x,-6,14,16,6,col(bg))
        line=QPen(col(acc,.6),1) if o['theme']=='Neon' else Qt.NoPen if docked else QPen(col(fg,.13),1)
        p.setPen(line);p.setBrush(col(bg,o['opacity']/100));p.drawPath(shape)
    def body(self,p):
        o=self.o;v=self.view;cw,ch=self.w,self.ht;w,ht=self.goal
        bg,fg,mut,acc=themes[self.look]
        shape=self.outline(cw,ch);docked=self.docked()
        if self.sig:self.second(p,'shadow')
        if o['shadow']:self.kept(p,'shadow',(round(cw,2),round(ch,2),self.placement()[0],docked,o['theme'],o['corner'],o['shoulders']),QRectF(-24,-14,cw+48,ch+44),lambda q:self.shade(q,shape,QRectF(-40,0,cw+80,ch+40) if docked else None))
        if self.sig:self.second(p,'body')
        self.deco.behind(p)
        self.skin(p,shape,cw)
        p.setClipPath(shape)
        self.deco.inside(p,cw,ch);light=clamp(self.glow_.v)
        if light>0:
            tint=self.h.studio.tint()
            g=QRadialGradient(60,ch*.5,270);g.setColorAt(0,col(tint,light*lerp(.17,.27,smooth((ch-40)/160))));g.setColorAt(1,col(tint,0))
            p.fillRect(QRectF(-12,0,cw+24,ch),g)
        now=time.perf_counter()
        if self.born:
            # First content fades in once the notch has grown out of the edge.
            k=smooth((now-self.born-.2)/.25);p.setOpacity(k)
            if k>=1:self.born=0
        x=(cw-w)/2;y=0 if self.placement()[0] not in ('Left','Right') else (ch-ht)/2
        self.items=[]
        t=now-self.changed if self.old is not None else 9
        if 'Year' in (v,self.was if self.old is not None else ''):   # Its pages have a row of names of their own. The row of tabs lies on top, also while it comes and goes.
            solid=p.opacity();self.view_(p,v,t,x,y)
            if v in headed:
                under,self.items=self.items,[];p.save();p.setOpacity(solid);p.translate(x,y);self.draw(p,v,self.goal,'head');p.restore()
                self.items=under+[(r.translated(x,y),key) for r,key in self.items]
            return
        if v in headed:
            p.save();p.translate(x,y);self.draw(p,v,self.goal,'head');p.restore()
        self.view_(p,v,t,x,y)
    def view_(self,p,v,t,x,y):
        """What is under the row of tabs. While one view gives way to the next, both are pictures."""
        cw,ch=self.w,self.ht;w,ht=self.goal
        resting=self.sw_.v==self.sw_.to and self.sh_.v==self.sh_.to
        if self.old is None and (v in fluid or resting):
            self.hero=None;self.skip=''
            self.draw(p,v,(cw,ch) if v in fluid else self.goal,'body');self.items+=self.sigitems()
            return
        across=self.was in headed and v in headed   # The year is one piece with its row of names, so that one does not slide.
        if self.old is not None and t<.2:
            # The old view softens as it leaves.
            size=self.old.deviceIndependentSize()/self.zoom;a=1-soft(t/.2);b=smooth(t/.1)
            k=1 if across or self.was=='Year' else 1-.06*smooth(t/.2);dx=-26*self.dir*soft(t/.2) if across and self.was!='Year' else 0
            to=QRectF((cw-size.width()*k)/2+dx,0,size.width()*k,size.height()*k)
            p.setOpacity(a*(1-b));p.drawPixmap(to,self.old,QRectF(self.old.rect()))
            p.setOpacity(a*b);p.drawPixmap(to,self.soft_old,QRectF(self.soft_old.rect()))
        if self.new is None:
            self.new=self.snapshot(v,self.goal);self.soft_new=blurred(self.new)
            self.body_items=self.cached
        self.items=[(r.translated(x,y),key) for r,key in self.items+list(self.body_items)]+self.sigitems()
        sx,sy=self.new.width()/w,self.new.height()/ht;bx,by=self.soft_new.width()/w,self.soft_new.height()/ht
        for j,r in enumerate(blocks(v,w,ht)):
            # Each block arrives a little after the one before it, from soft to sharp.
            n=t-.05-j*.03
            if n<=0:continue
            a=smooth(n/.2);b=smooth((n-.03)/.17);k=1-settle(n/.6)
            if v=='Year' and a*b>=1:   # It is all there, so from here on it moves by itself.
                was,self.items=self.items,[];p.save();p.setOpacity(1);p.translate(x,y);self.draw(p,v,self.goal,'body');p.restore();self.items=was;continue
            dx,dy=(0,0) if v=='Year' else (24*self.dir*k,0) if across else (0,18*k)
            to=r.translated(x+dx,y+dy)
            if a*b>0:p.setOpacity(a*b);p.drawPixmap(to,self.new,QRectF(r.x()*sx,r.y()*sy,r.width()*sx,r.height()*sy))
            if b<1:p.setOpacity(a*(1-b));p.drawPixmap(to,self.soft_new,QRectF(r.x()*bx,r.y()*by,r.width()*bx,r.height()*by))
        if self.hero:
            kind,one,two=self.hero;k=self.hero_.v;spot=[lerp(a,b,k) for a,b in zip(one,two)]
            p.setOpacity(1)
            if kind=='cover':self.artwork(p,*spot)
            else:self.timering(p,*spot)
    def words(self,p,ht,k):
        """The lyrics view: a slim player, then the words on a card in the color of the cover."""
        h=self.h;s=h.studio;o=self.o;song=k.song;fg,mut,tint=k.fg,k.mut,k.tint
        k.cover(22,54,48);k.hit('Source',22,54,48,48)
        k.flow(82,56,214,24,song['title'] or song.get('app') or 'Untitled',16,fg,True);k.txt(82,79,214,19,song.get('artist') or 'System media',12,mut)
        k.ib('previous',326,78,'Prev',17);k.circle('play',368,78,17,'Pause' if song.get('playing') else 'Media');k.ib('next',410,78,'Next',17)
        k.ib('Favorite',458,78,'Liked' if k.liked else 'Favorite',18,'#ff746e' if k.liked else mut)
        ratio=self.scrub if self.pressed=='Scrub' else min(1,k.pos/max(1,k.dur));thick=3+2*k.warm('Scrub');k.bar(66,118-thick/2,368,ratio,mix(tint,fg,.55),thick)
        if k.dur and song.get('seek'):k.hit('Scrub',58,107,384,22)
        k.txt(22,109,40,18,clock(int(k.pos)),10,mut);k.right(438,109,40,18,clock(k.dur) if k.dur else 'LIVE',10,mut)
        top=136
        if k.row:k.mates(134);top+=40
        box=QRectF(20,top,460,ht-top-54);shape=QPainterPath();shape.addRoundedRect(box,18,18)
        g=QLinearGradient(box.topLeft(),box.bottomRight());g.setColorAt(0,col(tint,.36));g.setColorAt(.55,col(tint,.16));g.setColorAt(1,col(tint,.07))
        p.fillPath(shape,g);mid=box.center().y()
        if song.get('local'):icon(p,250,mid-16,'Music',col(fg,.6),24);k.txt(40,mid+4,420,24,'This one is instrumental',14,fg,True,True)
        elif not o['lyrics']:
            # Asked here instead of in a window that can end up behind something.
            icon(p,250,box.y()+30,'Lyrics',col(fg,.85),24);k.txt(40,box.y()+48,420,24,'See the words as they are sung?',16,fg,True,True)
            k.txt(40,box.y()+73,420,18,'Drift sends the artist, title and length of what you play to',12,mut,False,True);k.txt(40,box.y()+90,420,18,'LRCLIB, a free lyrics site. Nothing else is sent.',12,mut,False,True)
            k.btn('Show lyrics',182,box.y()+118,136,32,'Show lyrics',True)
        else:
            s.fetch_lyrics()
            if s.lines:self.verse.draw(p,box,s.lines,k.pos,k.dur,fg,o['motion'],k.hit if song.get('seek') else None)
            elif 'lyrics' in h.queued:lyrics.dots(p,238,mid,(time.perf_counter()*.7)%1.2,fg,time.perf_counter())
            else:icon(p,250,mid-16,'Lyrics',col(fg,.5),24);k.txt(40,mid+4,420,24,s.status or 'No synced lyrics for this song',14,fg,False,True)
        y=ht-26
        if o['lyrics']:
            on=o['lyricsNotch'];a=k.wide('Show in its own notch',12,True)+58;k.tile('Lyrics notch',22,y-15,a,30,False,r=10)
            rect(p,30,y-8,28,16,8,col(k.acc if on else fg,1 if on else .2));rect(p,44 if on else 32,y-6,12,12,6,col(k.bg if on else fg))
            k.txt(66,y-15,a-40,30,'Show in its own notch',12,fg if on else mut,True)
        size=k.wide(f'{h.vol}%',12,True)+38;x=442-size;k.tile('Output',x,y-15,size,30,False,r=10);icon(p,x+15,y,'Mute' if h.muted else 'Sound',col(mut),17);k.txt(x+28,y-15,size-27,30,f'{h.vol}%',12,mut,True)
        k.ib('Home',461,y,'Lyrics',17,k.acc,True)
    def artwork(self,p,x,y,a):
        s=self.h.studio;path=QPainterPath();path.addRoundedRect(QRectF(x,y,a,a),a*.16,a*.16)
        p.save();p.setClipPath(path,Qt.IntersectClip)
        pm=s.picture();tint=s.tint()
        if pm is None:
            g=QLinearGradient(x,y,x+a,y+a);g.setColorAt(0,col(tint));g.setColorAt(1,col(mix(tint,'#08080c',.72)))
            ask=a>90 and not self.o['covers'] and not s.song().get('local')
            busy=a>90 and not ask and 'cover' in self.h.queued
            p.fillRect(QRectF(x,y,a,a),g);icon(p,x+a/2,y+a/2-(8 if ask or busy else 0),'Home',col('#ffffff',.92),a*(.34 if ask or busy else .42))
            if ask:label(p,x,y+a-36,a,24,'Find cover',11,col('#ffffff',.9),True,True)
            elif busy:label(p,x,y+a-36,a,24,'Looking…',11,col('#ffffff',.8),True,True)
        else:
            new=smooth(self.age('cover')/.45)
            if new<1:
                p.fillRect(QRectF(x,y,a,a),col(mix(tint,'#08080c',.5)));p.setOpacity(p.opacity()*new);z=1.12-.12*new
                p.translate(x+a/2,y+a/2);p.scale(z,z);p.translate(-x-a/2,-y-a/2)
            size=min(pm.width(),pm.height())
            p.drawPixmap(QRectF(x,y,a,a),pm,QRectF((pm.width()-size)/2,(pm.height()-size)/2,size,size))
        p.restore()
    def timering(self,p,x,y,r,width):
        t=self.h.timer;val=t.remaining()/max(1,t.total) if t.total else 1
        p.setBrush(Qt.NoBrush);p.setPen(QPen(col(themes[self.look][1],.13),width));p.drawEllipse(QPointF(x,y),r,r)
        if val>0:
            p.setPen(QPen(col(self.accent()),width,Qt.SolidLine,Qt.RoundCap));p.drawArc(QRectF(x-r,y-r,r*2,r*2),1440,-round(5760*min(1,val)))
    def sigitems(self):
        if not self.sig or not self.sigOn:return []
        r=self.sigrect();return [(q.translated(r.x(),r.y()),k) for q,k in self.sighits]
    sighits=()
    def neck(self,r):
        """Liquid bridge between the two notches. It thins out as they part, then lets go."""
        gap=self.gap_.v
        if self.beside():
            if not 0<gap<31:return None
            q=gap/31;one,two=(self.w,r.x()) if self.side>0 else (r.right(),0);mid=(one+two)/2
            ends=lerp(min(self.ht,r.height())-7,9,q);low=ends*(1-q)**1.5
            path=QPainterPath(QPointF(one-1,-2));path.lineTo(one-1,ends);path.quadTo(one+gap*.14,low,mid,low)
            path.quadTo(two-gap*.14,low,two+1,ends);path.lineTo(two+1,-2);path.closeSubpath()
            return path
        if not -30<gap<9.5 or self.flipped():return None
        k=clamp(1-(gap+2)/11.5);cx=r.center().x();n=(min(self.w,r.width())/2-26)*k**1.7;a=n+7+max(0,gap+2)*.9
        top,low=self.ht-1.5,r.y()+1.5;mid=(top+low)/2
        if low<=top:return None
        path=QPainterPath(QPointF(cx-a,top));path.quadTo(cx-n,top,cx-n,mid);path.quadTo(cx-n,low,cx-a,low)
        path.lineTo(cx+a,low);path.quadTo(cx+n,low,cx+n,mid);path.quadTo(cx+n,top,cx+a,top);path.closeSubpath()
        return path
    def second(self,p,part):
        """The second notch. It pulls away from the first one like a drop, then opens."""
        o=self.o;s=self.sig;r=self.sigrect();w,h=r.width(),r.height();beside=self.beside()
        bg,fg,mut,_=themes[self.look];ask=s.kind=='ask';now=time.perf_counter();motion=o['motion']
        if beside:path=notch(w,h,min(h/2,max(6,o['corner']*(.54+.46*smooth((h-40)/80)))),min(11,h*.28) if o['shoulders'] else 0)
        else:path=squircle(w,h,min(24,h/2))
        path.translate(r.x(),r.y())
        if part=='shadow':
            if o['shadow']:self.kept(p,'second',(round(w,2),round(h,2),beside,o['corner'],o['shoulders']),r.adjusted(-24,-14,24,30),lambda q:self.shade(q,path,QRectF(r.x()-40,0,w+80,h+40) if beside else None))
            return
        p.save();fill=col(bg,o['opacity']/100);neck=self.neck(r)
        if neck:p.setPen(Qt.NoPen);p.setBrush(fill);p.drawPath(neck)
        p.setPen(Qt.NoPen if beside or self.gap_.v<5 else QPen(col(fg,.11*smooth((self.gap_.v-5)/5)),1));p.setBrush(fill);p.drawPath(path)
        p.setClipPath(path);p.translate(r.x(),r.y())
        self.sighits=hits=[]
        tone=s.task and (s.tone or self.accent()) or {'Claude Code':'#e58a62','Codex':'#b9c0ff',**{a:self.accent() for a in ('Drift','Downloads','Files','Phone','Calendar')}}.get(s.source,'#ffc46b')
        fresh=smooth((now-self.sigNew)/.22) if motion else 1
        t=now-self.sigNew-.24 if motion else 9
        base=o['idleh'];wide=smooth(((h-base)/clamp(self.sigheight(s)-base,1,60)-.27)/.73)*fresh;thin=(1-smooth((h-base)/18))*fresh*smooth((w-96)/40)
        def badge(x,y,a):
            """Icon tile. A tick draws itself, everything else pops."""
            rect(p,x-a/2,y-a/2,a,a,a*.32,col(tone,.17));z=a/38
            for start,on in ((t,0<t<.9),(self.age('ping'),0<self.age('ping')<.9)):
                if on and motion:
                    k=soft(start/.9);d=a/2+17*z*k;p.setBrush(Qt.NoBrush);p.setPen(QPen(col(tone,.55*(1-k)),1.6*z));p.drawRoundedRect(QRectF(x-d,y-d,2*d,2*d),(12+14*k)*z,(12+14*k)*z)
            if s.kind=='done':
                k=soft((t-.04)/.42) if motion else 1
                at=lambda q:QPointF(x+q[0]*z,y+q[1]*z);a1,a2,a3=(-7.5,.5),(-2,6),(8.5,-5.5);first=clamp(k/.36)
                tick=QPainterPath(at(a1));tick.lineTo(at([lerp(m,n,first) for m,n in zip(a1,a2)]))
                if k>.36:tick.lineTo(at([lerp(m,n,(k-.36)/.64) for m,n in zip(a2,a3)]))
                if k>0:p.setBrush(Qt.NoBrush);p.setPen(QPen(col(tone),max(1.8,2.6*z),Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.drawPath(tick)
            else:icon(p,x,y,s.icon if s.icon else 'Keyboard' if ask else 'AI usage' if s.source in ('Claude Code','Codex') else 'Alerts',col(tone),21*z*(1+pop(t)))
        if thin>0:
            p.setOpacity(thin);one,two=self.slimtext(s);f=QFontMetricsF(font(12,True)).horizontalAdvance(one)
            if s.progress is None:badge(26,base/2,22)
            else:
                # The ring fills up while something loads.
                p.setBrush(Qt.NoBrush);p.setPen(QPen(col(fg,.16),2.4));p.drawEllipse(QPointF(26,base/2),9.5,9.5);k=clamp(self.load_.v)
                if s.progress>=0 and k>.005:p.setPen(QPen(col(tone),2.4,Qt.SolidLine,Qt.RoundCap));p.drawArc(QRectF(16.5,base/2-9.5,19,19),1440,-round(5760*k))
                icon(p,26,base/2,s.icon or 'Down',col(tone),11)
            label(p,44,0,f+2,base,one,12,col(fg),True);label(p,44+f+7,0,w-44-f-22,base,two,12,col(tone if s.task and s.tone else mut),bool(s.task))
            if thin>.5:hits.append((QRectF(0,0,w,h),f'signal:{s.id}:'+('peek' if ask else 'open')))
        if wide<=0:p.restore();return
        p.setOpacity(wide)
        if not beside:p.translate((w-BEACON)/2,0)
        elif self.side<0:p.translate(w-BEACON,0)
        w=BEACON;shift=0 if beside else (r.width()-BEACON)/2
        badge(33,33,38)
        more=len(self.h.relay.items)-1;room=w-104-(42 if more>0 else 0)
        label(p,64,13,room,17,s.source+('  ·  '+s.project if s.project else ''),11,col(mut),True)
        label(p,64,30,w-104,21,s.title,14,col(fg),True)
        if more>0:rect(p,w-78,15,34,18,9,col(fg,.1));label(p,w-78,15,34,18,f'+{more}',10,col(mut),True,True)
        key=lambda c:f'signal:{s.id}:{c}'
        def zone(x,y,a,b,c):
            if wide>.6:hits.append((QRectF(x+shift,y,a,b),key(c)))
        def warm(c):return self.heat.get(key(c),1. if self.hot==key(c) and not motion else 0.)
        def btn(c,x,y,a,text,fill,ink):
            zone(x,y,a,32,c);d=1.2 if self.pressed==key(c) else -.6*warm(c)
            rect(p,x+d,y+d,a-2*d,32-2*d,16,col(mix(fill,fg if c=='deny' else bg,.14*warm(c))));label(p,x,y,a,32,text,12,col(ink),True,True)
        if not ask:zone(0,0,w,h,'open')
        zone(w-38,10,28,28,'close');rect(p,w-38,10,28,28,14,col(fg,.1*warm('close')));icon(p,w-24,24,'Close',col(mix(mut,fg,warm('close'))),13)
        if ask:
            lines,cut=wrap(s.code,mono(12),w-56,6);box_h=17*max(1,len(lines))+14
            rect(p,14,62,w-28,box_h,12,col(fg,.065));p.setFont(mono(12));p.setPen(col(fg,.94))
            for j,line in enumerate(lines):p.drawText(QRectF(28,69+17*j,w-56,17),Qt.AlignVCenter|Qt.AlignLeft|Qt.TextDontClip,line)
            y=62+box_h+9
            zone(14,y,92,32,'open');label(p,20,y,90,32,'Open Claude' if not cut else 'Open to read',12,col(mix(mut,fg,warm('open'))),True)
            if cut:label(p,118,y,w-136,32,'Too long to approve from here',12,col(mut),False)
            else:
                btn('deny',w-184,y,78,'Deny',mix(bg,'#ff6b6b',.2),'#ff9c96');btn('allow',w-100,y,86,'Allow',fg,bg)
        else:
            lines,_=wrap('' if s.task else s.body,font(12),w-104,3)
            if s.task:
                a=QFontMetricsF(font(12,True)).horizontalAdvance(s.left);label(p,64,51,a+4,17,s.left,12,col(tone),True);label(p,64+a,51,w-84-a,17,'  ·  '+s.body,12,col(mut))
            p.setFont(font(12));p.setPen(col(mut))
            for j,line in enumerate(lines):p.drawText(QRectF(64,51+17*j,w-84,17),Qt.AlignVCenter|Qt.AlignLeft|Qt.TextDontClip,line)
            y=51+17*max(1,len(lines))+8
            if s.share is not None:rect(p,64,y,w-92,4,2,col(fg,.14));rect(p,64,y,max(4,(w-92)*s.share),4,2,col(tone));y+=12
            if s.progress is not None:
                k=clamp(self.load_.v);rect(p,64,y+3,w-128,4,2,col(fg,.14))
                if s.progress>=0:rect(p,64,y+3,max(4,(w-128)*k),4,2,col(tone));label(p,w-56,y-6,42,22,f'{round(100*k)}%',11,col(mut),True)
                else:
                    # The full size is unknown, so a short piece travels along the bar.
                    q=.5-.5*math.cos(now*2.1) if motion else .35;rect(p,64+(w-128)*.74*q,y+3,(w-128)*.26,4,2,col(tone))
                    if motion and self.peek:self.keep(.12)
            x=64
            for j,(c,text) in reversed(list(enumerate(s.buttons))):
                a=QFontMetricsF(font(12,True)).horizontalAdvance(text)+32;prime=j==len(s.buttons)-1
                btn(c,x,y,a,text,fg if prime else mix(bg,fg,.13),bg if prime else fg);x+=a+8
        p.restore()
    @property
    def look(self):
        """Colour theme in use. A seasonal pack recolours the default theme and leaves a chosen one alone."""
        a=self.h.packs.now;return 'season:'+a.id if a and a.colors and self.o['theme']=='Dark' else self.o['theme']
    def accent(self):
        o=self.o
        if self.look!='Dark':return themes[self.look][3]
        return {'Mint':'#85e6ca','Tangerine':'#ffa274','Lavender':'#c7b0ff','Sky':'#79bfff','Rose':'#ff9fb5','Lemon':'#f2dc7a','White':'#ffffff','Custom':o['accentc']}.get(o['accent'],'#85e6ca')
    def draw(self,p,v,goal,part):
        o=self.o;h=self.h;w,ht=goal
        bg,fg,mut,_=themes[self.look];acc=self.accent()
        ink=('#06110e' if QColor(acc).lightnessF()>.45 else '#ffffff') if self.look=='Dark' or self.look.startswith('season') else bg
        s=h.studio;t=h.timer;bat=h.battery
        now=time.time();today=dt.datetime.now();left=t.remaining()
        song=s.song();tint=s.tint() if o['theme'] not in ('Light','Sakura') else acc
        power=f'{bat.percent:.0f}%' if bat else 'AC'
        def warm(k):return self.heat.get(k,1. if self.hot==k and not o['motion'] else 0.)
        def hit(k,x,y,a,b):self.items.append((QRectF(x,y,a,b),k))
        def txt(x,y,a,b,text,z=12,c=fg,bold=False,center=False):label(p,x,y,a,b,text,z,col(c),bold,center)
        def wide(text,z,bold=False):return QFontMetricsF(font(z,bold)).horizontalAdvance(text)
        def right(x,y,a,b,text,z=12,c=fg,bold=False):
            p.setFont(font(z,bold));p.setPen(col(c));p.drawText(QRectF(x,y,a,b),Qt.AlignRight|Qt.AlignVCenter,str(text))
        def flow(x,y,a,b,text,z,c=fg,bold=False):
            """Long titles drift sideways instead of being cut off."""
            full=wide(text,z,bold)
            if full<=a or not o['motion'] or self.resting:return txt(x,y,a,b,text,z,c,bold)
            span=full-a+6;cycle=span/26+3.2;n=now%(2*cycle)
            n=n if n<cycle else 2*cycle-n
            shift=span*smooth((n-1.6)/(cycle-3.2))
            g=QLinearGradient(x,0,x+a,0);solid,none=col(c),col(c,0)
            g.setColorAt(0,none if shift>1 else solid);g.setColorAt(.06,solid);g.setColorAt(.92,solid);g.setColorAt(1,none if shift<span-1 else solid)
            p.save();p.setClipRect(QRectF(x,y,a,b),Qt.IntersectClip);p.setFont(font(z,bold));p.setPen(QPen(QBrush(g),1))
            p.drawText(QRectF(x-shift,y,full+10,b),Qt.AlignVCenter|Qt.AlignLeft,text);p.restore()
        def tile(k,x,y,a,b,fill=True,primary=False,r=13):
            hit(k,x,y,a,b)
            down=self.pressed==k;over=warm(k)
            color=col(mix(acc,fg,.18*over),.8 if down else 1) if primary else col(fg,(.2 if down else .075+.075*over) if fill else (.14 if down else .085*over))
            rect(p,x+down,y+down,a-2*down,b-2*down,min(r,b/2),color)
        def btn(k,x,y,a,b=30,text=None,prime=False):
            tile(k,x,y,a,b,True,prime,b/2)
            txt(x,y,a,b,text or k,12,ink if prime else fg,True,True)
        clk=time.perf_counter();live=o['motion'] and not self.still
        def swap(key,ic,x,y,c,z):
            """Icons that change state trade places with a small spring."""
            name,before,at=self.seen.get(key,(ic,ic,0))
            if name!=ic:
                before,name,at=name,ic,clk if live else 0;self.seen[key]=(name,before,at)
                if live:self.keep(.5)
            elif key not in self.seen:self.seen[key]=(ic,ic,0)
            q=(clk-at)/.42 if live else 1
            if q>=1:icon(p,x,y,ic,c,z);return
            a=p.opacity();k=settle(q)
            if q<.4:p.setOpacity(a*(1-soft(q/.4)));icon(p,x,y,before,c,max(1,z*(1-.5*soft(q/.4))))
            p.setOpacity(a*smooth(q/.35));icon(p,x,y,ic,c,max(1,z*(.45+.55*k)));p.setOpacity(a)
        def roll(key,x,y,a,b,text,z,c,bold=True,side='left'):
            """Digits roll like a counter instead of jumping."""
            text=str(text);f=font(z,bold);m=QFontMetricsF(f)
            last,before,at=self.seen.get('#'+key,(text,text,0))
            if last!=text:
                before,last,at=last,text,clk if live else 0;self.seen['#'+key]=(last,before,at)
                if live:self.keep(.62)
            elif '#'+key not in self.seen:self.seen['#'+key]=(text,text,0)
            size=m.horizontalAdvance(text);left_=x if side=='left' else x+a-size if side=='right' else x+(a-size)/2
            p.setFont(f);p.setPen(col(c))
            if not live or clk-at>.62 or len(before)!=len(text):
                p.drawText(QRectF(left_,y,size+4,b),Qt.AlignVCenter|Qt.AlignLeft|Qt.TextDontClip,text);return
            alpha=p.opacity();tall=z*1.25;changed=0
            p.save();p.setClipRect(QRectF(x-2,y+b/2-tall/2,a+4,tall),Qt.IntersectClip)
            for j,(one,two) in enumerate(zip(before,text)):
                here=QRectF(left_+m.horizontalAdvance(text[:j]),y,m.horizontalAdvance(two)+4,b)
                if one==two:p.setOpacity(alpha);p.drawText(here,Qt.AlignVCenter|Qt.AlignLeft|Qt.TextDontClip,two);continue
                k=settle((clk-at-changed*.04)/.5);changed+=1
                p.setOpacity(alpha*clamp(1-k));p.drawText(here.translated(0,-tall*k),Qt.AlignVCenter|Qt.AlignLeft|Qt.TextDontClip,one)
                p.setOpacity(alpha*clamp(k));p.drawText(here.translated(0,tall*(1-k)),Qt.AlignVCenter|Qt.AlignLeft|Qt.TextDontClip,two)
            p.restore()
        def ib(k,x,y,ic=None,z=17,c=fg,fill=False,n=15):
            tile(k,x-n,y-n,n*2,n*2,fill,r=n)
            swap(k,ic or k,x,y,col(mix(c,fg,.7*warm(k))),(z-(1 if self.pressed==k else 0))*(1+pop(self.age(k))))
        def bar(x,y,a,val,c=acc,b=5):
            rect(p,x,y,a,b,b/2,col(fg,.14))
            if val>0:rect(p,x,y,max(b,a*min(1,val)),b,b/2,col(c))
        def ring(x,y,r,val,c=acc,width=2.6):
            p.setBrush(Qt.NoBrush);p.setPen(QPen(col(fg,.13),width));p.drawEllipse(QPointF(x,y),r,r)
            if val>0:
                p.setPen(QPen(col(c),width,Qt.SolidLine,Qt.RoundCap))
                p.drawArc(QRectF(x-r,y-r,r*2,r*2),1440,-round(5760*min(1,val)))
        def badge(x,y,a,ic,c=acc):
            rect(p,x,y,a,a,a*.3,col(c,.16));icon(p,x+a/2,y+a/2,ic,col(c),a*.54)
        def companion(x,y,u):
            lift=abs(math.sin((h.emote-now)*7))*4 if o['motion'] and h.emote>now else 0
            who=h.cast.look if hasattr(h,'cast') else None;act=h.expression(v if self.panel or v=='Drop' else '');side=-1 if x>w*.6 else 1
            t=now
            if who:
                from cast import portrait
                turn=self.suit_gaze.v if o['motion'] else 0.
                styles=act.split()
                options=o
                if o['motion']:
                    options=dict(hat=o.get('hat'),scene=o.get('scene'),suit_pitch=self.suit_pitch.v,
                                 suit_mask=self.suit_mask.v)
                    if self.suit_prompt:
                        if self.suit_prompt=='peek':
                            styles.append('peek')
                        else:
                            styles=[self.suit_prompt]
                    if self.suit_mask.v>.02 or self.suit_prompt:
                        t=now
                ease=h.cast.ease(who)
                if ease>1 or self.stand:stand_in.draw(p,who,x,y-lift,u);return
                try:portrait(p,who,x,y-lift,u,0,turn,(),t,side) if ease else portrait(p,who,x,y-lift,u,now*4 if o['motion'] else 0,turn,styles,t,side,h.packs.outfit,options)
                except Exception as ex:
                    h.cast.stumble(who,ex);raise report.Unfit(who.id) from ex
                return
            stand_in.draw(p,h.packs.cast.get(o['character']) if hasattr(h,'packs') else None,x,y-lift,u)
        def cover(x,y,a):
            if self.skip!='cover':self.artwork(p,x,y,a)
        def circle(k,x,y,n,ic,active=True):
            hit(k,x-n,y-n,n*2,n*2);d=(n+.9*warm(k)-(2 if self.pressed==k else 0))*(1+.6*pop(self.age(k)))
            rect(p,x-d,y-d,d*2,d*2,d,col(fg) if active else col(fg,.085+.1*warm(k)))
            swap('go' if active else k,ic,x+(ic=='Media'),y,col(bg if active else fg),n*1.02)
        def wave(x,y,c,n=5,tall=1):
            for a in range(n):
                size=(8+math.sin(now*8.4+a*2.1)*4+math.cos(now*5.2+a*1.3)*3.4)*tall if o['motion'] and song.get('playing') else (4,8,12,7,5,9,4)[a]*tall
                size=max(3,size);rect(p,x+4.2*a,y-size/2,2.5,size,1.25,col(c))
        def off(text,y):
            txt(20,y,w-40,24,text,14,mut,False,True);btn('Settings',w/2-84,y+34,168,32,'Open settings',True)

        if part=='head':
            fresh=clk-self.changed if self.old is not None and self.was not in headed else 9;base=p.opacity()
            p.setOpacity(base*smooth((fresh-.06)/.2))
            l,r=self.tabl_.v,self.tabr_.v;squash=min(5,max(0,r-l-(self.tabr_.to-self.tabl_.to))*.12);rect(p,l,10+squash,r-l,32-2*squash,12,col(fg,.1))
            x=24
            if h.pet_on():hit('Companion',15,9,38,32);companion(34,37,1.55);x=58
            here='Home' if v in ('Home','Media') else v
            if here=='Home':hit('Calendar',x-4,10,92,33);txt(x,9,92,34,today.strftime('%a, %b %d'),13,mix(fg,acc,warm('Calendar')),True)
            else:txt(x,9,92,34,tabname(v),14,fg,True)
            for k,x,ic,held in (('pin:'+here,150,'Pin',o['pinned']==here),('pop:'+here,172,'Popout',h.pops.out(here))):
                if ic=='Popout' and here in ('Tools','Companion'):continue
                hit(k,x-11,13,22,26)
                if held or warm(k):rect(p,x-11,15,22,22,7,col(acc if held else fg,.16 if held else .1*warm(k)))
                icon(p,x,26,ic,col(acc if held else mix(mut,fg,warm(k))),14*(1+pop(self.age(k))))
            on='Home' if v in ('Media','Lyrics') else 'Tools' if v in details else v
            row=self.tabs+['Settings']
            for j,k in enumerate(row):
                x=469-self.stride*(len(row)-1-j);hit(k,x-self.stride/2,9,self.stride,34)
                n=fresh-.07-j*.022;p.setOpacity(base*smooth(n/.16))
                if k=='Year':txt(x-20,9+9*(1-settle(n/.5)),40,34,tabname(k),12,acc if k==on else mix(mut,fg,warm(k)),True,True)
                else:icon(p,x,26+9*(1-settle(n/.5)),k,col(acc if k==on else mix(mut,fg,warm(k))),(19-(1 if self.pressed==k else 0))*(1+pop(self.age(k))))
                if k=='Timer' and t.total or k=='Tools' and s.inbox:rect(p,x+8,14,5,5,2.5,col(acc))
            p.setOpacity(base);return

        if v=='Idle':
            for place,k in (('left',o['left']),('center',o['center']),('right',o['right'])):
                size,text,ic=self.slot(k);x=17 if place=='left' else w-17-size if place=='right' else (w-size)/2
                if k=='Nothing':continue
                if k=='Companion' and size==34:companion(x+17,ht-(ht-26)/2,1.7)
                elif not text:wave(x,ht/2,acc)
                else:
                    if ic:icon(p,x+7,ht/2,ic,col({'Weather':'#ffc46b','Water':'#68bffe'}.get(k,acc)),14)
                    if k=='Time' and o['seconds']:txt(x,0,size+6,ht,text,13,fg,True)
                    else:roll(place,x+(20 if ic else 0),0,size+6,ht,text,12 if ic or k=='Date' else 13,fg if k=='Time' or ic else mut)
            if h.handy.awake:icon(p,w/2-29,ht/2,'Awake',col(acc),13)
            for j,(on,c) in enumerate(zip(h.sensors,('#ff9f43','#4cd471'))):
                if on:rect(p,w/2+23+j*8,ht/2-3,6,6,3,col(c))
            return
        if v=='Tuck':
            if h.pet_on():companion(w/2,ht-5,1.8)
            else:icon(p,w/2,ht/2,'Timer',col(acc))
            return
        if v=='Live':
            rect(p,18,ht/2-4,8,8,4,col('#ff6879'));txt(35,0,96,ht,'Live preview',12,fg,True);icon(p,w-24,ht/2,'Video',col(acc),16);return
        if v=='Playing':
            cover(12,(ht-22)/2,22);txt(43,0,w-84,ht,song.get('title') or 'Music',12,fg,True);wave(w-35,ht/2,tint,5,.85);return
        if v=='Focus':
            if self.skip!='ring':ring(23,ht/2,8,left/max(1,t.total))
            txt(41,0,76,ht,t.label if t.until else 'Paused',12,mut,True)
            if song.get('playing'):wave(102,ht/2,tint,5,.7)
            right(w-82,0,64,ht,clock(left),13,fg,True);return
        if v in ('Sound','Light'):
            val=h.vol if v=='Sound' else h.bright;quiet=v=='Sound' and h.muted
            if v=='Sound':ib('Mute',29,ht/2,'Mute' if quiet else 'Sound',19,acc)
            else:icon(p,29,ht/2,'Light',col(acc),19)
            # The bar follows its own spring and thins out while it moves fast.
            room=w-120;level=clamp(self.level_.v,0,1.04);thick=7*(1-min(.3,abs(self.level_.vel)*.07))
            rect(p,54,ht/2-3.5,room,7,3.5,col(fg,.14))
            if level>.004:rect(p,54,ht/2-thick/2,max(thick,room*min(1,level)),thick,thick/2,col(fg))
            if quiet:right(w-64,0,46,ht,'Muted',12,fg,True)
            else:roll('level',w-64,0,46,ht,f'{val}%',13,fg,True,'right')
            return
        if v=='Drop':
            p.setPen(QPen(col(acc,.65),1.5,Qt.DashLine));p.setBrush(col(acc,.07));p.drawRoundedRect(QRectF(12,12,w-24,ht-24),18,18)
            badge(27,23,38,'Shelf');txt(79,22,230,21,'Drop to add to Shelf',14,fg,True);txt(79,43,230,18,'Files stay where they are',12,mut);return
        if v=='Card':
            c={'Water':'#68bffe','Mic':'#ff9f43','Camera':'#4cd471','Alerts':'#ffc46b'}.get(self.symbol,acc)
            if self.symbol in ('Battery','Charge') and bat:
                c='#ff7a6e' if bat.percent<=15 and not bat.power_plugged else '#66cc92'
                ring(37,ht/2,18,bat.percent/100,c,3);icon(p,37,ht/2,'Charge' if bat.power_plugged else 'Battery',col(c),17)
            else:
                n=clk-self.changed-.12 if self.old is not None else 9;a=40*(1+.8*pop(n));badge(37-a/2,ht/2-a/2,a,self.symbol,c)
            reminder=self.action in ('Drank it','Take break')
            space=150 if reminder else 280
            if self.sub:txt(70,13,space,21,self.text,14,fg,True);txt(70,34,space,19,self.sub,12,mut)
            else:txt(70,0,space,ht,self.text,14,fg,True)
            if reminder:btn(self.action,224,ht/2-15,88,30,prime=True);btn('Later',318,ht/2-15,58)
            else:ib('Dismiss',w-28,ht/2,'Close',14,mut,n=13)
            return

        if v in ('Home','Media','Lyrics'):
            if not o['media']:off('Media controls are off',96);return
            liked=song['title']+' · '+song.get('artist','') in o['favorites']
            dur=max(0,song.get('duration',0));pos=max(0,song.get('pos',0))
            if self.pressed=='Scrub':pos=dur*self.scrub
            mates=(h.track.get('players') or [])[:3];row=40 if len(mates)>1 else 0
            def mate_row(top):
                    # Every player with something in it. A tap shows it and plays it; the one playing pauses.
                    gap=8;a=(452-gap*(len(mates)-1))/len(mates)
                    for j,m in enumerate(mates):
                        x=24+j*(a+gap);key='player:'+m['id'];here=m['shown'] and not s.forced
                        tile(key,x,top,a,30,True,False,15)
                        if here:rect(p,x,top,a,30,15,col(tint,.2))
                        if m['playing']:wave(x+11,top+15,tint if here else fg,3,.6)
                        else:icon(p,x+17,top+15,'Media',col(mut),11)
                        name=wide(m['app'],11,True);name=min(name,a*.5)
                        txt(x+29,top,name+2,30,m['app'],11,fg,True)
                        txt(x+35+name,top,max(1,a-47-name),30,m['title'] or m['artist'],11,mut)
            if v=='Lyrics':
                self.words(p,ht,SimpleNamespace(fg=fg,mut=mut,bg=bg,acc=acc,tint=tint,hit=hit,tile=tile,txt=txt,right=right,flow=flow,ib=ib,btn=btn,bar=bar,circle=circle,cover=cover,wide=wide,warm=warm,mates=mate_row,row=row,song=song,liked=liked,dur=dur,pos=pos));return
            cover(22,56,122);hit('Find cover' if s.picture() is None and not o['covers'] and not song.get('local') else 'Source',22,56,122,122)
            flow(164,54,246,28,song['title'] or song.get('app') or 'Untitled',19,fg,True)
            txt(164,81,246,20,song.get('artist') or 'System media',13,mut)
            if song.get('playing'):wave(420,71,tint)
            n=self.age('Favorite')
            if liked and 0<n<.6:
                for j in range(8):
                    a=j*math.pi/4+.3;d=8+17*soft(n/.6);size=3.4*(1-n/.6)
                    rect(p,464+math.cos(a)*d-size/2,71+math.sin(a)*d-size/2,size,size,size/2,col('#ff746e' if j%2 else '#ffc46b'))
            ib('Favorite',464,71,'Liked' if liked else 'Favorite',19,'#ff746e' if liked else mut)
            ratio=min(1,pos/max(1,dur));thick=4+2.2*warm('Scrub')
            bar(166,118-thick/2,308,ratio,mix(tint,fg,.55),thick)
            if dur and song.get('seek'):
                hit('Scrub',158,107,324,22);d=4.2*warm('Scrub')+(1.6 if self.pressed=='Scrub' else 0)
                if d>.3:rect(p,166+ratio*308-d,118-d,d*2,d*2,d,col(fg))
            txt(166,124,62,17,clock(int(pos)),10,mut);right(412,124,62,17,clock(dur) if dur else 'LIVE',10,mut)
            ib('Source',178,162,'Music',19,mut);ib('previous',268,162,'Prev',19)
            circle('play',320,162,21,'Pause' if song.get('playing') else 'Media')
            ib('next',372,162,'Next',19);ib('Live video',463,162,'Video',21,mut)
            if row:mate_row(190)
            y=ht-26;rect(p,24,y-24,452,1,0,col(fg,.08))
            used=[j for j,a in enumerate(o['shortcuts']) if a];x=38
            for j in used:
                tile('Shortcut '+str(j+1),x-15,y-15,30,30,r=10);p.drawPixmap(round(x-9),round(y-9),18,18,s.file_icon(o['shortcuts'][j]));x+=36
            spare=next((j for j in range(3) if j not in used),None)
            if spare is not None:
                tile('Shortcut '+str(spare+1),x-15,y-15,30 if used else 116,30,bool(used),r=10);icon(p,x,y,'Add',col(mut),14)
                if not used:txt(x+14,y-15,84,30,'Add shortcut',12,mut)
            x=480
            chips=[('Battery','Battery',power,mut)] if bat else []
            chips+=[('Water','Water',f"{o['water']}/{o['goal']}",'#68bffe')]
            sky=s.weather and s.weather['now']
            chips+=[('Weather',sky_icon(sky['weather_code'],sky['is_day']) if sky else 'Weather',s.degrees(sky['temperature_2m']) if sky else '','#ffc46b' if sky else mut)]
            chips+=[('Output','Mute' if h.muted else 'Sound',f'{h.vol}%',mut),('Lyrics','Lyrics','',mut)]
            for k,ic,text,c in chips:
                size=wide(text,12,True)+38 if text else 30
                x-=size;tile(k,x,y-15,size,30,False,r=10);icon(p,x+15,y,ic,col(mix(c,fg,.6*warm(k) if c==mut else 0)),17)
                if text:txt(x+28,y-15,size-27,30,text,12,fg if k=='Water' else mut,True)
                x-=3
            return
        if v=='Timer':
            if self.sw:
                txt(0,62,w,62,clock(int(h.swtime+(now-h.swstart if h.swstart else 0))),46,fg,True,True)
                btn('Hold' if h.swstart else 'Go',134,140,112,36,'Pause' if h.swstart else 'Start',True);btn('Reset',254,140,112,36)
                btn('Countdown',185,200,130,30,'Back to timer');return
            if self.skip!='ring':ring(87,125,57,left/t.total if t.total else 1,acc,7)
            roll('timer',30,94,114,39,clock(left if t.total else o['minutes']*60),27,fg,True,'center')
            txt(30,130,114,18,'Paused' if t.total and not t.until else t.label,12,mut,True,True)
            tile('Focus task',170,64,142,32,r=16);txt(182,64,118,32,s.focusTask or 'Choose a task',12,fg if s.focusTask else mut,True,True)
            circle(('Pause' if t.until else 'Resume') if t.total else 'Start',216,142,23,'Pause' if t.until else 'Media')
            if t.total:circle('Stop',268,142,18,'Stop',False)
            else:circle('Stopwatch',268,142,18,'Clock',False)
            day=today.date();vals=[o['focuslog'].get((day-dt.timedelta(days=j)).isoformat(),0)/60 for j in range(6,-1,-1)]
            txt(336,60,100,20,'Last 7 days',13,fg,True);right(400,60,76,20,f'{sum(vals):.0f} min',12,mut)
            for j,d in enumerate(vals):
                x=337+j*21;rect(p,x,90,12,62,6,col(fg,.085));a=62*min(1,d/max(1,o['focusgoal']))
                if a>.5:rect(p,x,152-max(a,12),12,max(a,12),6,col(acc if j==6 else mix(acc,bg,.4)))
                txt(x-4,158,20,18,'MTWTFSS'[(day.weekday()+j+1)%7],10,acc if j==6 else mut,True,True)
            if t.total:
                btn('+1 min',24,204,84);btn('Stopwatch',116,204,98)
                right(230,204,246,30,f"{o['daily']} sessions today  ·  {o['focusgoal']} min goal",12,mut)
            else:
                for j,n in enumerate((5,15,25,50)):btn(str(n)+' min',24+j*84,204,77,30,prime=o['minutes']==n)
                ib('−',398,219,'Minus',14,fg,True);roll('minutes',413,204,32,30,o['minutes'],13,fg,True,'center');ib('+',460,219,'Add',14,fg,True)
            return
        kit=SimpleNamespace(**{n:a for n,a in locals().items() if n in ('fg','mut','acc','bg','ink','txt','btn','tile','ib','bar','badge','right','circle','hit','warm','wide','ring','flow','roll')})
        if v in panels.views and v!='AI usage':panels.draw(self,p,v,w,ht,kit);return
        if v in ('Clipboard','Notes','Shelf','Inbox'):
            files=v=='Shelf';clip=v=='Clipboard';mail=v=='Inbox'
            if clip and not o['clipboard']:off('Clipboard history is off',112);return
            data=list(enumerate(h.files)) if files else list(enumerate(s.inbox)) if mail else s.rows(v)
            self.pages=max(1,math.ceil(len(data)/4));self.page=min(self.page,self.pages-1)
            one={'Notes':'note','Clipboard':'item','Shelf':'file','Inbox':'notice'}[v]   # The header already names the widget.
            if data:txt(24,53,140,28,f"{len(data)} {one}{'s' if len(data)!=1 else ''}",14,mut)
            if files or clip or mail:
                if data:btn('Clear shelf' if files else 'Clear history' if clip else 'Clear notices',410,53,66,28,'Clear')
                if files and data:btn('Convert',172,53,72,28);btn('Copy paths',250,53,94,28);btn('Zip',350,53,54,28)
            else:btn('New',380,53,96,28,'New note',True)
            seek=s.search.get(v,'')
            if (clip or v=='Notes') and (data or seek):
                x=390 if clip else 358;ib('Search',x,67,'Search',17,acc if seek else mut)
                if seek:right(x-160,53,140,28,'“'+seek+'”',12,mut)
            if not data:
                badge(w/2-23,100,46,'Mail' if mail else v)
                first,second={'Notes':('No notes yet','Notes stay on this computer.'),'Clipboard':('Nothing copied yet','Copies go when you quit, unless you pin them.'),'Shelf':('Shelf is empty','Drag files onto the notch to park them here.'),'Inbox':('All caught up','Reminders and activity appear here.')}[v]
                txt(22,158,456,24,'No matches' if seek and (clip or v=='Notes') else first,15,fg,True,True);txt(22,181,456,20,second,12,mut,False,True)
            shown=data[self.page*4:self.page*4+4]
            for j,(idx,row) in enumerate(shown):
                y=106+j*37
                def key(act):return f'row:{act}:{v}:{idx}'
                if mail:txt(24,y-15,160,30,row[0],12,fg,True);txt(192,y-15,284,30,row[1],12,mut)
                elif files:
                    tile('file:'+row,18,y-16,424,33,False,r=10)
                    if Path(row).exists():p.drawPixmap(27,round(y-9),18,18,s.file_icon(row))
                    else:icon(p,36,y,'Folder',col(mut),17)
                    txt(55,y-15,374,30,Path(row).name,13);ib('remove:'+row,460,y,'Close',14,mut,n=13)
                else:
                    ib(key('pin'),36,y,'Pin',17,acc if row[2] else mut,n=14)
                    tile(key('copy' if clip else 'edit'),54,y-16,332,33,False,r=10)
                    pic=clip and clips.picture(row)
                    if pic:
                        t=row[3].thumb;box=QRectF(62,y-12,40,24);cw,ch=min(t.width(),t.height()*5/3),min(t.height(),t.width()*.6)
                        p.save();frame=QPainterPath();frame.addRoundedRect(box,5,5);p.setClipPath(frame,Qt.IntersectClip)
                        p.drawImage(box,t,QRectF((t.width()-cw)/2,(t.height()-ch)/2,cw,ch));p.restore()
                    txt(112 if pic else 62,y-15,264 if pic else 314,30,row[0],13)
                    for a,act in enumerate([('copy','Copy'),None if pic else ('note','Notes') if clip else ('edit','Edit'),('remove','Close')]):
                        if act:ib(key(act[0]),402+a*30,y,act[1],15,mut,n=13)
                if j<len(shown)-1:rect(p,24,y+18,452,1,0,col(fg,.06))
            if self.pages>1:
                n=min(9,self.pages)
                for j in range(n):rect(p,w/2-n*5+j*10,ht-14,5,5,2.5,col(fg if j==self.page else mut,1 if j==self.page else .35))
            return
        if v=='Weather':
            r=s.weather
            if not r:
                badge(w/2-23,74,46,'Weather');txt(22,130,456,24,s.status or 'Add your city',15,fg,True,True)
                txt(22,154,456,20,'Forecasts come from Open-Meteo.',12,mut,False,True);btn('City',w/2-70,190,140,32,'Choose a city',True);return
            cur=r['now'];sun='#ffc46b'
            icon(p,46,82,sky_icon(cur['weather_code'],cur['is_day']),col(sun),40)
            txt(76,58,90,46,s.degrees(cur['temperature_2m']),36,fg,True)
            txt(152,60,200,22,r['place'],14,fg,True)
            txt(152,82,252,20,f"{sky_name(cur['weather_code'])}  ·  feels {s.degrees(cur['apparent_temperature'])}  ·  {cur['wind_speed_10m']:.0f} km/h",12,mut)
            ib('Refresh',428,72,'Repeat',16,mut);ib('City',460,72,'Edit',16,mut)
            if self.daily:
                low=min(a['low'] for a in r['days']);high=max(a['high'] for a in r['days'])
                for j,a in enumerate(r['days']):
                    y=114+j*23
                    txt(24,y,70,20,'Today' if not j else a['day'].strftime('%a'),12,fg if not j else mut,True);icon(p,104,y+10,sky_icon(a['code'],1),col(sun),16)
                    txt(122,y,50,20,f"{a['rain']}%",11,'#68bffe',True);right(170,y,40,20,s.degrees(a['low']),12,mut,True)
                    span=max(1,high-low);x1=224+(a['low']-low)/span*190;x2=224+(a['high']-low)/span*190
                    rect(p,224,y+8,190,5,2.5,col(fg,.09));rect(p,x1,y+8,max(6,x2-x1),5,2.5,col(sun));right(422,y,40,20,s.degrees(a['high']),12,fg,True)
            else:
                hours=r['hours'][:9];temps=[a['temp'] for a in hours];lo,hi=min(temps),max(temps);step=452/len(hours)
                pts=[QPointF(24+step*(j+.5),188-(a['temp']-lo)/max(1.5,hi-lo)*24) for j,a in enumerate(hours)]
                line=QPainterPath(pts[0])
                for a,b in zip(pts,pts[1:]):line.cubicTo(QPointF((a.x()+b.x())/2,a.y()),QPointF((a.x()+b.x())/2,b.y()),b)
                fill=QPainterPath(line);fill.lineTo(pts[-1].x(),208);fill.lineTo(pts[0].x(),208);fill.closeSubpath()
                g=QLinearGradient(0,150,0,208);g.setColorAt(0,col(sun,.28));g.setColorAt(1,col(sun,0));p.fillPath(fill,g)
                p.setBrush(Qt.NoBrush);p.setPen(QPen(col(sun),2,Qt.SolidLine,Qt.RoundCap));p.drawPath(line)
                for j,a in enumerate(hours):
                    x=pts[j].x()-22
                    icon(p,x+22,127,sky_icon(a['code'],a['day']),col(fg,.85),17);txt(x,pts[j].y()-22,44,17,s.degrees(a['temp']),11,fg,True,True)
                    txt(x,208,44,14,'Now' if not j else a['hour'] if o['clock24'] else str(int(a['hour'])%12 or 12)+('a' if int(a['hour'])<12 else 'p'),10,mut,True,True)
            btn('Hourly',24,234,66,24,prime=not self.daily);btn('Five days',96,234,76,24,prime=self.daily)
            right(230,234,246,24,'Open-Meteo',11,mut);return
        if v=='Companion':
            who=h.packs.cast.get(o['character'] if o['character']!='None' else h.absent()[0]);name=who.name if who else 'Your companion'
            if not h.awake():
                away=o['character']=='None';badge(w/2-23,66,46,'Hidden' if away else 'Moon')
                txt(22,124,w-44,24,f'{name} is '+('hidden' if away else 'resting'),15,fg,True,True)
                txt(22,147,w-44,20,'Bring it back, or choose somebody else.' if away else 'Until '+clocktext(o,dt.datetime.fromtimestamp(o['pause']),False)+', or until you wake it.',12,mut,False,True)
                if away:btn('Bring back',w/2-136,184,132,32,prime=True);btn('Choose one',w/2+4,184,132,32)
                else:btn('Wake up',w/2-66,184,132,32,prime=True)
                return
            g=QRadialGradient(102,140,92);g.setColorAt(0,col(acc,.14));g.setColorAt(1,col(acc,0));p.fillRect(QRectF(10,50,190,180),g)
            hit('Pet',26,58,152,160);companion(102,200,5.4)
            if h.emote>now:txt(30,52,142,24,h.say,13,acc,True,True)
            txt(214,66,262,32,name,next((z for z in (23,20,17) if QFontMetricsF(font(z,True)).horizontalAdvance(name)<=258),15),fg,True)
            txt(214,98,250,22,f"Level {1+o['xp']//10}  ·  {o['meals']} meal{'s'*(o['meals']!=1)}",13,mut);bar(214,130,250,(o['xp']%10)/10,b=6)
            for j,(k,ic) in enumerate((('Pet','Pet'),('Feed','Feed'),('Play','Play'),('Companion settings','Settings'))):ib(k,234+j*52,178,ic,19,fg,True,20)
            return
        if v=='Battery':
            val=bat.percent/100 if bat else 1;c='#66cc92' if val>.2 else '#ff7a6e'
            ring(78,118,44,val,c,7);icon(p,78,118,'Charge' if not bat or bat.power_plugged else 'Battery',col(c),27)
            txt(150,76,200,38,power if bat else 'AC power',27,fg,True)
            state='Fully charged' if bat and bat.percent>=100 else 'Charging' if bat and bat.power_plugged else 'On battery' if bat else 'This computer has no battery'
            txt(150,110,320,22,state+(f' · {bat.secsleft//3600}h {bat.secsleft%3600//60}m left' if bat and bat.secsleft>0 else ''),13,mut)
            btn('Power settings',150,142,132);return
        if v in ('System','AI usage','Alerts') and not o[{'AI usage':'ai','System':'system','Alerts':'alerts'}[v]]:
            off({'System':'System monitor is off','AI usage':'Local AI usage is off','Alerts':'Alert previews are off'}[v],78);return
        if v=='System':
            ram,cpu,rows=h.stats
            for j,(k,val,ic) in enumerate((('Memory',ram,'Memory'),('Processor',cpu,'Cpu'))):
                x=72+j*112;c='#ff965c' if val>85 else acc
                ring(x,124,39,val/100,c,7);txt(x-40,104,80,26,f'{val:.0f}%',18,fg,True,True);icon(p,x,138,ic,col(mut),15);txt(x-50,178,100,20,k,12,mut,True,True)
            txt(262,56,200,22,'Using the most memory',12,mut,True);top=max([a[1] for a in rows] or [1])
            for j,(name,size) in enumerate(rows[:5]):
                y=82+j*32;txt(262,y,136,18,name.removesuffix('.exe'),12,fg,True);right(400,y,76,18,mem(size),11,mut,True);bar(262,y+21,214,size/top,mix(acc,bg,.25),3)
            if not rows:txt(262,112,214,24,'Reading…',13,mut)
            return
        if v=='AI usage':panels.draw(self,p,v,w,ht,kit);return
        if v=='Alerts':
            if h.feed:txt(24,53,200,28,f"{len(h.feed)} alert{'s' if len(h.feed)!=1 else ''}",14,mut);btn('Clear alerts',410,53,66,28,'Clear')
            else:
                badge(w/2-23,96,46,'Alerts');txt(22,154,456,24,h.alert[0],15,fg,True,True);txt(22,177,456,20,h.alert[1],12,mut,False,True)
            for j,(stamp,app,text,*_) in enumerate(h.feed[:4]):
                y=106+j*37;hit(f'alert:{j}',22,y-17,456,34);txt(24,y-15,110,30,app,12,fg,True);txt(142,y-15,274,30,text,12,mut);right(420,y-15,56,30,clocktext(o,dt.datetime.fromtimestamp(stamp),False),11,mut)
                if j<min(4,len(h.feed))-1:rect(p,24,y+18,452,1,0,col(fg,.06))
            return
        if v=='Calendar':
            m=today.month-1+self.month;year,month=today.year+m//12,m%12+1
            txt(24,54,170,26,calendar.month_name[month]+' '+str(year),15,fg,True)
            ib('Earlier',208,67,'Back',14,mut,n=13);ib('Later month',262,67,'Forward',14,mut,n=13)
            hit('Today',222,54,26,26);rect(p,232,64,6,6,3,col(acc if self.month else mut,1 if self.month else .5))
            sunday=o['weekstart']=='Sunday'
            for j,k in enumerate('SMTWTFS' if sunday else 'MTWTFSS'):txt(20+36*j,86,36,18,k,10,mut,True,True)
            for row,week in enumerate(calendar.Calendar(6 if sunday else 0).monthdayscalendar(year,month)):
                for j,d in enumerate(week):
                    if not d:continue
                    a=(year,month,d)==(today.year,today.month,today.day);x=20+j*36;y=106+row*27
                    if a:rect(p,x+5.5,y,25,25,12.5,col(acc))
                    txt(x,y,36,25,d,12,ink if a else mut if j in ((0,6) if sunday else (5,6)) else fg,a,True)
            rect(p,294,60,1,ht-84,0,col(fg,.08));txt(316,54,130,26,'Up next',15,fg,True);panels.upnext(self,p,w,ht,kit)
            return

        ib('Back',26,26,c=mut);txt(48,11,w-230,30,'Live video',15,fg,True);ib('Close',w-26,26,z=15,c=mut)
        live=h.live;btn('Live video',w-166,12,118,28,'Change source')
        image=live.frame;viewport=QRectF(12,48,w-24,ht-100);r=18
        rect(p,12,48,w-24,ht-100,r,col('#0b0b0e'))
        if image.isNull():
            txt(19,ht/2-30,w-38,26,live.status or 'Waiting for the player…',14,'#dedee6',True,True);txt(19,ht/2-4,w-38,22,'Keep the source window open',12,'#aaaab4',False,True)
        else:
            c=live.crop;src=QRectF(c.x()*image.width(),c.y()*image.height(),c.width()*image.width(),c.height()*image.height())
            scale=min(viewport.width()/src.width(),viewport.height()/src.height())
            self.video_rect=QRectF(0,0,src.width()*scale,src.height()*scale);self.video_rect.moveCenter(viewport.center())
            p.save();clip=QPainterPath();clip.addRoundedRect(viewport,r,r);p.setClipPath(clip,Qt.IntersectClip)
            p.drawImage(self.video_rect,image,src)
            if live.cap:self.items.append((self.video_rect,'Crop'))
            if self.selection:p.setPen(QPen(col(acc),1.5));p.setBrush(col(acc,.17));p.drawRect(self.selection)
            p.restore()
        rect(p,24,60,52,20,10,col('#111118',.85));rect(p,32,67,6,6,3,col('#ff6776'));txt(41,60,30,20,'LIVE',10,'#ffffff',True,True)
        playing=live.playing if live.peer else song.get('playing')
        ib('Play video',32,ht-26,'Pause' if playing else 'Media',15,fg,True)
        if live.peer:txt(58,ht-42,w-194,32,'Paired tab',12,mut)
        elif live.crop.width()<.999:btn('Reset crop',56,ht-40,92,28)
        else:txt(58,ht-42,w-194,32,'Drag to crop' if w<350 else 'Drag over the video to crop',12,mut)
        btn('Disconnect',w-124,ht-40,106,28,'Stop preview')

def blurred(pm):
    """A cheap soft copy: scaled down with smoothing, then stretched back when it is drawn."""
    if pm.isNull():return pm
    size=pm.size()
    out=pm.scaled(max(2,size.width()//9),max(2,size.height()//9),Qt.IgnoreAspectRatio,Qt.SmoothTransformation);out.setDevicePixelRatio(1)
    return out
def blocks(v,w,h):
    """Parts of a panel that arrive one after another."""
    R=QRectF
    if v=='Year':return [R(0,0,w,h)]
    if v in ('Home','Media','Lyrics'):
        parts=[R(0,44,154,h-94),R(154,44,w-154,58),R(154,102,w-154,40)]
        if v=='Lyrics':parts=[R(0,44,w,88),R(0,132,w,h-182)]
        else:parts.append(R(154,142,w-154,h-192))
        return parts+[R(0,h-50,w,50)]
    if v=='Tasks' and h!=232:return [R(0,44,w,46)]+[R(0,90+46*j,w,46 if j<max(1,(h-96)//46)-1 else h-90-46*j) for j in range(int(max(1,(h-96)//46)))]
    if v in ('Tasks','Notes','Clipboard','Shelf','Inbox','Alerts'):
        if h==232:return [R(0,44,w,44),R(0,88,w,60),R(0,148,w,h-148)]
        rows=max(0,math.ceil((h-88-14)/37));return [R(0,44,w,44)]+[R(0,88+37*j,w,37 if j<rows-1 else max(1,h-88-37*j)) for j in range(max(1,rows))]
    if v=='Tools':return [R((0,134,250,366)[c],50+49*r,(134,116,116,w-366)[c],49 if r<3 else h-197) for r in range(4) for c in range(4)]
    if v=='Timer':return [R(0,44,158,154),R(158,44,166,154),R(324,44,w-324,154),R(0,198,w,h-198)]
    if v=='Weather':return [R(0,44,w,64),R(0,108,w,h-146),R(0,h-38,w,38)]
    if v=='Calendar':return [R(0,44,292,42),R(0,86,292,h-86),R(292,44,w-292,h-44)]
    if v=='System':return [R(0,44,126,h-44),R(126,44,128,h-44),R(254,44,w-254,h-44)]
    if v in ('Companion','Battery'):return [R(0,44,146,h-44),R(146,44,w-146,h-44)]
    return [R(0,0,w,h)]
def short(text,n=24):
    """Long file names keep their start and their ending."""
    return text if len(text)<=n else text[:n-9].rstrip()+'…'+text[-8:]
def mono(size):
    f=QFont('Cascadia Mono' if WIN else 'Menlo');f.setStyleHint(QFont.Monospace);f.setPixelSize(size);return f
def wrap(text,f,width,limit):
    """Break text into lines that fit. Returns the lines and whether anything was left out."""
    fm=QFontMetricsF(f);out=[];cut=False
    for part in str(text).replace('\t','  ').split('\n'):
        while True:
            if len(out)==limit:return out[:-1]+[fm.elidedText(out[-1]+' …',Qt.ElideRight,width) if fm.horizontalAdvance(out[-1]+' …')<=width else out[-1][:-2]+' …'],True
            if fm.horizontalAdvance(part)<=width:out.append(part);break
            low,high=1,len(part)
            while low<high:
                mid=(low+high+1)//2
                if fm.horizontalAdvance(part[:mid])<=width:low=mid
                else:high=mid-1
            space=part.rfind(' ',1,low+1);n=space+1 if space>low*.5 else low
            out.append(part[:n].rstrip());part=part[n:]
    return out,cut
def box(x,y,w,h):
    path=QPainterPath();path.addRect(QRectF(x,y,w,h))
    return path
def squircle(w,h,r):
    """Rounded rectangle with a softer, continuous corner."""
    e=min(r*1.28,w/2,h/2);k=e*.3;p=QPainterPath(QPointF(e,0))
    p.lineTo(w-e,0);p.cubicTo(w-k,0,w,k,w,e);p.lineTo(w,h-e);p.cubicTo(w,h-k,w-k,h,w-e,h)
    p.lineTo(e,h);p.cubicTo(k,h,0,h-k,0,h-e);p.lineTo(0,e);p.cubicTo(0,k,k,0,e,0);p.closeSubpath()
    return p
def notch(w,h,r,s):
    """Flush with the screen edge, with concave shoulders like a display notch."""
    e=min(r*1.28,w/2,h-s);k=e*.3;p=QPainterPath(QPointF(-s,-2))
    p.lineTo(-s,0);p.cubicTo(-s*.4,0,0,s*.4,0,s);p.lineTo(0,h-e);p.cubicTo(0,h-k,k,h,e,h)
    p.lineTo(w-e,h);p.cubicTo(w-k,h,w,h-k,w,h-e);p.lineTo(w,s);p.cubicTo(w,s*.4,w+s*.4,0,w+s,0);p.lineTo(w+s,-2);p.closeSubpath()
    return p
def sky_icon(code,day=1):
    for top,k in ((0,'Sun' if day else 'MoonClear'),(2,'SunCloud' if day else 'MoonCloud'),(3,'Cloud'),(48,'Fog'),(67,'Rain'),(77,'Snow'),(82,'Rain'),(86,'Snow')):
        if code<=top:return k
    return 'Storm'
def sky_name(code):
    for top,k in ((0,'Clear'),(1,'Mostly clear'),(2,'Partly cloudy'),(3,'Cloudy'),(48,'Fog'),(57,'Drizzle'),(67,'Rain'),(77,'Snow'),(82,'Showers'),(86,'Snow showers')):
        if code<=top:return k
    return 'Thunderstorm'
