"""Small notches of their own, next to the main one. For now: the line of the song that is being sung."""
import time
import native,lyrics,report
from island import Overlay,themes,squircle
from art import *
from motion import *
from PySide6.QtCore import QTimer,QRect,QRectF,QPointF,QPoint,Qt
from PySide6.QtGui import QPainter,QCursor
class LyricsNotch(Overlay):
    """Hangs under the main notch, or above it near the foot of the display, until it is dragged somewhere else."""
    BOX=(700,104);TALL=60
    def __init__(self,words,island):
        super().__init__()
        self.words,self.h,self.o,self.i=words,words.h,words.h.o,island
        self.setWindowTitle('Drift lyrics');self.setAttribute(Qt.WA_AlwaysShowToolTips)
        self.wide=Spring(260,.3);self.out=Spring(0,.004);self.turn=1.;self.lines=[];self.n=-1;self.was='';self.changed=-9.
        self.inside=False;self.grip=None;self.free=None;self.items=[];self.hot='';self.last=time.perf_counter();self.seen=None
        self.timer=QTimer(self,timerType=Qt.PreciseTimer);self.timer.timeout.connect(self.frame)
    @property
    def zoom(self):return self.i.zoom
    def wanted(self):return self.words.showing() and self.i.isVisible() and self.i.view!='Lyrics' and self.i.panel not in ('Lyrics','Prompter','Video')
    def spot(self):
        """Middle of its top edge on the desktop: where it was dragged to, or next to the main notch, clear of the second one."""
        if self.free:return self.free
        area=native.area(self.i.scr);at=self.o['lyricsSpot']
        if len(at)==3:return QPointF(area.x()+at[1]*area.width(),area.y()+at[2]*area.height())
        return self.dock()
    def dock(self):
        i=self.i;me=i.island();z=i.zoom;top=me.y();low=top+me.height();room=native.area(i.scr)
        if i.sig:r=i.sigrect();top,low=min(top,me.y()+r.top()*z),max(low,me.y()+r.bottom()*z)
        low+=(8+(i.deco.reach if i.deco.on else 0))*z;top-=(8+self.TALL)*z
        return QPointF(me.x()+me.width()/2,top if low+self.TALL*z>room.bottom()+1 and top>=room.top() else low)
    def docked(self):return not self.free and len(self.o['lyricsSpot'])!=3
    def now(self):
        """The words being sung and the ones after them."""
        L=self.lines
        if not L:return '',''
        return L[self.n][1],next((a[1] for a in L[self.n+1:] if a[1]),'')
    def body(self):
        """The notch itself, on the desktop."""
        z=self.zoom;w=self.wide.v*z;h=self.TALL*z
        return QRectF(self.x()+(self.width()-w)/2,self.y()+12*z,w,h).toRect()
    def drop(self):
        """How far below the main notch it reaches, for whoever hangs there."""
        return max(0.,(self.body().bottom()+1-(self.i.island().bottom()+1)))*clamp(self.out.v) if self.isVisible() and self.docked() else 0.
    def frame(self):
        now=time.perf_counter();dt=clamp(now-self.last,0,.05);self.last=now;song=self.h.studio.song();want=self.wanted();motion=self.o['motion']
        lines=self.h.studio.lines if want else self.lines
        if lines:
            n=lyrics.spot(lines,song.get('pos',0))
            if lines is not self.lines or n!=self.n:
                self.was=self.now()[0] if lines is self.lines else '';self.lines,self.n=lines,n;self.changed=now
                a,b=self.now();self.wide.to=clamp(max(lyrics.wrap(a or self.title(song),17,9999)[0][1],QFontMetricsF(font(12)).horizontalAdvance(b))+82,260,640)
        self.out.to=1. if want else 0.
        for s,kind in ((self.out,'soft'),(self.wide,'soft')):
            if motion:s.step(dt,kind)
            else:s.snap()
        if not want and self.out.v<.02:
            self.timer.stop();self.hide();return
        z=self.zoom;at=self.spot();rise=(1-clamp(self.out.v))*(self.TALL+8)*z*(1 if at.y()>self.i.island().y() else -1) if self.docked() else 0   # It comes out of the notch.
        area=self.i.scr.geometry();room=native.area(self.i.scr);w,h=round(self.BOX[0]*z),round(self.BOX[1]*z);half=self.wide.v*z/2+6
        x=clamp(at.x(),area.x()+half,area.right()-half);y=clamp(at.y(),room.y(),room.y()+room.height()-self.TALL*z)
        spot=QRect(round(x-w/2),round(y-12*z-rise),w,h)
        if spot!=self.geometry():self.setGeometry(spot)
        song=self.h.studio.song();k=lyrics.sung(self.lines,self.n,song.get('pos',0),song.get('duration',0)) if self.lines else 0
        look=(self.n,round(k*200),round(self.wide.v,1),round(self.out.v,2),self.inside,self.hot,now-self.changed<.6,song.get('playing'))
        if look!=self.seen or now-self.changed<.6 or self.lines and not self.now()[0]:self.seen=look;self.update()
        pace=33 if song.get('playing') or self.out.moving or self.wide.moving else 160
        if self.timer.interval()!=pace:self.timer.setInterval(pace)
    @staticmethod
    def title(song):return ' · '.join(a for a in (song.get('title'),song.get('artist')) if a)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
        try:
            p.scale(self.zoom,self.zoom);p.translate(self.BOX[0]/2-self.wide.v/2,12);p.setOpacity(clamp(self.out.v*1.4));self.draw(p,self.wide.v,self.TALL)
        except Exception as ex:report.caught(ex,'lyrics')
        finally:p.end()
    def draw(self,p,w,h):
        bg,fg,mut,acc=themes[self.i.look];tint=self.h.studio.tint();shape=squircle(w,h,20);song=self.h.studio.song();now=time.perf_counter();motion=self.o['motion']
        p.setBrush(Qt.NoBrush)
        if self.o['shadow']:
            for j in range(1,8):p.setPen(QPen(col('#000000',.028),j*1.9));p.drawPath(shape)
        p.setPen(QPen(col(fg,.1),1));p.setBrush(col(bg,max(.9,self.o['opacity']/100)));p.drawPath(shape);p.setClipPath(shape)
        g=QLinearGradient(0,0,w,0);g.setColorAt(0,col(tint,.34));g.setColorAt(.7,col(tint,.07));g.setColorAt(1,col(tint,.02));p.fillRect(QRectF(0,0,w,h),g)
        self.i.artwork(p,11,11,38);self.items=[]
        x=61;room=w-x-(40 if self.inside else 18);a,b=self.now();pos=song.get('pos',0);k=lyrics.sung(self.lines,self.n,pos,song.get('duration',0)) if self.lines else 0
        t=1. if not motion else soft((now-self.changed)/.42);y=11 if b else 20
        p.save();p.setClipRect(QRectF(x-3,4,room+6,h-8),Qt.IntersectClip)
        if self.was and t<1:
            full=lyrics.wrap(self.was,17,9999)[0][1];lyrics.fill(p,x-max(0,full-room),y-20*t,24,self.was,17,full,1.,fg,alpha=1-t)
        if a:
            full=lyrics.wrap(a,17,9999)[0][1];z=lerp(.72,1,t)
            # A line that is too long moves along with the singer.
            shift=clamp(full*k-room*.55,0,max(0,full-room))
            p.save();p.translate(x-shift,lerp(43,y+12,t));p.scale(z,z);lyrics.fill(p,0,-12,24,a,17,full,k,fg,alpha=lerp(.55,1,t));p.restore()
        else:
            label(p,x,y,room,24,self.title(song),13,col(fg,.8*t),True) if self.n==0 else None
            lyrics.dots(p,x+2,y+12 if self.n else 43,k,fg if self.n else mix(tint,fg,.5),now if motion else 0.,t)
        if b and (a or self.n):label(p,x,34+8*(1-t),room,18,b,12,col(mut,t))
        p.restore()
        if self.inside:
            r=QRectF(w-34,h/2-12,24,24);self.items=[(r.adjusted(-5,-8,6,8),'close')];rect(p,r.x(),r.y(),24,24,12,col(fg,.24 if self.hot=='close' else .12));icon(p,r.center().x(),r.center().y(),'Close',col(fg),12)
    # ---- the pointer
    def hit(self,at):
        q=QPointF(at.x()/self.zoom-(self.BOX[0]/2-self.wide.v/2),at.y()/self.zoom-12)
        return next((k for r,k in self.items if r.contains(q)),'')
    def enterEvent(self,e):self.inside=True;self.update()
    def hideEvent(self,e):self.grip=self.free=None   # It may go while someone holds it, and then never hears the button go up.
    def leaveEvent(self,e):self.inside=False;self.hot='';self.update()
    def mousePressEvent(self,e):
        if e.button()!=Qt.LeftButton:return
        self.grip=(e.globalPosition(),self.spot(),self.hit(e.position()))
    def mouseMoveEvent(self,e):
        if not e.buttons()&Qt.LeftButton:self.grip=self.free=None
        if not self.grip:
            k=self.hit(e.position());self.setCursor(Qt.PointingHandCursor if k else Qt.OpenHandCursor)
            self.setToolTip('Close. Lyrics brings it back.' if k else 'Drag to move, click for all the words')
            if k!=self.hot:self.hot=k;self.update()
            return
        start,spot,k=self.grip;d=e.globalPosition()-start
        if self.free is None and (k or d.manhattanLength()<6):return
        self.setCursor(Qt.ClosedHandCursor);screen=self.h.app.screenAt(e.globalPosition().toPoint())
        if screen and screen!=self.i.scr:
            other=next((i for i in self.h.windows.values() if i.scr==screen and i.isVisible()),None)
            if other:self.words.adopt(self,other)
        self.free=spot+d;self.frame()
    def mouseReleaseEvent(self,e):
        if not self.grip:return
        k=self.grip[2];self.grip=None;self.setCursor(Qt.OpenHandCursor)
        if self.free is None:
            if k and k==self.hit(e.position()):self.press(k)
            elif not k:self.press('open')
            return
        at,self.free=self.free,None;home=self.dock();area=native.area(self.i.scr)
        if self.i in self.words.homes() and abs(at.x()-home.x())<150*self.zoom and abs(at.y()-home.y())<46*self.zoom:self.o['lyricsSpot']=[]
        else:self.o['lyricsSpot']=[self.i.name,clamp((at.x()-area.x())/area.width()),clamp((at.y()-area.y())/area.height(),0,1-self.TALL*self.zoom/area.height())]
        self.h.save();self.words.sync();self.frame()
    def press(self,k):
        if k=='close':
            self.o['lyricsNotch']=False;self.h.save();self.words.sync();self.i.card('Lyrics notch closed','Open Lyrics to bring it back',symbol='Lyrics')
        elif k=='open':self.o['lyricsView']=True;self.i.showpanel('Lyrics')
class Words:
    """Keeps the lyrics notches in step with the song, the settings and the displays."""
    def __init__(self,hub):self.h=hub;self.on={};self.sung=-99.
    def ready(self):
        o=self.h.o;song=self.h.studio.song();return o['media'] and o['lyrics'] and o['lyricsNotch'] and not song.get('local') and bool(song.get('title'))
    def showing(self):return self.ready() and bool(self.h.studio.lines) and time.monotonic()-self.sung<6
    def homes(self):return [i for i in self.h.windows.values() if i.isVisible() and i.placement()[0]!='Left' and i.placement()[0]!='Right']
    def places(self):
        """Under every notch, or only where it was dragged to."""
        at=self.h.o['lyricsSpot'];i=self.h.windows.get(at[0]) if len(at)==3 else None
        return [i] if i and i.isVisible() else self.homes()
    def adopt(self,notch,island):
        """It was dragged to another display."""
        other=self.on.pop(island.name,None)
        if other:other.timer.stop();other.hide();other.deleteLater()
        self.on.pop(notch.i.name,None);notch.i=island;self.on[island.name]=notch;notch.setScreen(island.scr)
    def sync(self):
        h=self.h
        if self.ready() and h.studio.song().get('playing'):self.sung=time.monotonic();h.studio.fetch_lyrics()
        held=next((a for a in self.on.values() if a.free),None);places=[held.i] if held else self.places() if self.showing() else []
        for k,a in list(self.on.items()):
            if a.i not in h.windows.values():a.timer.stop();a.hide();a.deleteLater();del self.on[k]
            elif a.i not in places and a.isVisible() and a.out.to:a.timer.stop();a.hide();a.out.snap(0)
        for i in places:
            a=self.on.get(i.name)
            if a is None:a=self.on[i.name]=LyricsNotch(self,i);a.setScreen(i.scr)
            if a.wanted() and not a.isVisible():
                a.last=time.perf_counter();a.out.snap(0 if h.o['motion'] else 1);a.frame();a.show();a.timer.start(33);i.raise_()
        for a in self.on.values():
            if a.isVisible() and not a.timer.isActive():a.timer.start(33)
    def drop(self,island):
        a=self.on.get(island.name);return a.drop() if a else 0.
    def stop(self):
        for a in self.on.values():a.timer.stop();a.hide();a.deleteLater()
        self.on={}
