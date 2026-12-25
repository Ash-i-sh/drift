"""Widgets in a notch of their own. Each one is a real notch that always shows the same widget: it opens from the arrow in the
main notch, goes where it is dragged, and stays until its cross is clicked, also after a restart."""
from island import *
from island import headed,details
apart=('Tools','Companion','Media')   # An overview, a companion that lives on the screen, and another name for Home.
kinds=[k for k in dict.fromkeys(tabs+details) if k not in apart]
music=('Home','Lyrics')
lists=('Shelf','Clipboard','Tasks','Notes','Inbox')
class Popout(Island):
    def __init__(self,pops,kind,screen):
        self.pops=pops;self.kind=kind;self.fly=Spring(1.,.003);self.start=None;self.due=0.
        super().__init__(pops.h,screen);self.deco.dress(None)
        self.setAcceptDrops(kind=='Shelf');self.setWindowTitle('Drift • '+tabname(kind))
    # ---- it shows one widget and never opens, folds or carries messages
    def refresh(self):self.panel=self.kind;self.hud='';super().refresh()
    def beacon(self,live=True):pass
    def tick(self,t):pass
    def alive(self):return self.inside and super().alive()   # It is there all day, so things move only for somebody who is with it.
    def main(self):
        """The notch that takes everything that does not belong here."""
        i=self.h.windows.get(self.name);return i if i and i.isVisible() else self.h.current()
    def card(self,*a,**k):
        i=self.main()
        if i:i.card(*a,**k)
    def showpanel(self,k):
        """Steps between the player and the lyrics stay in here. Any other widget opens in the main notch."""
        if k=='Media':k='Home'
        if k in music and self.kind in music:self.pops.turn(self,k)
        elif k and k!=self.kind and k!='Home':
            i=self.main()
            if i:i.showpanel(k)
    def activate(self,k,x=0):
        if k=='pop:close':self.pops.close(self.kind)
        else:super().activate(k,x)
    # ---- where it is
    def placement(self):return ['Free',0,0]
    @property
    def resting(self):return not self.h.studio.song().get('playing')
    def hideEvent(self,e):super().hideEvent(e);self.dragging=False;self.pressed=''   # It may go while someone holds it, and then never hears the button go up.
    def area(self):return self.scr.availableGeometry()
    @property
    def springs(self):return *super().springs,self.fly
    def animate(self):
        now=time.perf_counter();self.fly.step(min(.034,now-self.last),'soft',{'Relaxed':.72,'Normal':1.08,'Fast':1.5}.get(self.o['speed'],1.08),self.o['bounce']);super().animate()
    def locate(self):
        if self.dragging:return
        g=self.area();self.zoom=z=min(self.o['scale']/100,g.width()/560,g.height()/480)
        w,h=max(self.w,self.goal[0]),max(self.ht,self.goal[1]);at=self.pops.spot(self)
        if self.start is not None:
            at=QPointF(lerp(self.start.x(),at.x(),self.fly.v),lerp(self.start.y(),at.y(),self.fly.v))
            if not self.fly.moving:self.start=None
        box=QRectF(at.x()-12*z,at.y()-10*z,(w+24)*z,(h+24)*z).toAlignedRect()
        if self.geometry()!=box:self.setGeometry(box)
        self.off=QPointF((at.x()-box.x())/z,(at.y()-box.y())/z)
    def live_on(self,screen):
        if self.scr is not screen:self.scr=screen;self.name=screen_id(screen);self.setScreen(screen)
    # ---- the pointer
    def track(self,pos):
        if self.inside or not self.island().contains(pos):return
        self.inside=True
        if self.kind=='Year':self.refresh();QTimer.singleShot(400,self,lambda:self.inside and self.h.prepare())   # Its things wake up, and the planner may be next.
    def leave(self):
        self.inside=False;self.hot='';self.pointer=None;self.told='';self.repaint_area()
        if self.o['motion']:self.wake()
    def mousePressEvent(self,e):
        if e.button()!=Qt.RightButton:return super().mousePressEvent(e)
        k=self.hit(e)
        if k.startswith('Shortcut '):self.h.studio.edit_slot(int(k[-1])-1)
        elif not self.h.handy.context(self,k):self.menu(e.globalPosition().toPoint())
    def mouseReleaseEvent(self,e):
        if not self.dragging:return super().mouseReleaseEvent(e)
        self.dragging=False;self.pressed='';self.pops.put(self,e.globalPosition().toPoint())
    def menu(self,at):
        q=QMenu();q.addAction('Close '+self.title(),lambda:self.pops.close(self.kind))
        if len(self.pops.on)>1:q.addAction('Close all widgets',self.pops.clear)
        q.addSeparator();q.addAction('Settings…',self.h.settings);q.exec(at)
    def wheelEvent(self,e):
        """It turns the pages of a list. Volume and songs belong to the main notch."""
        d=e.angleDelta()
        if self.kind=='Year':self.leaf(e);e.accept();return
        if not e.pixelDelta().isNull() or e.phase()!=Qt.NoScrollPhase:d=self.swipe(e)
        if self.panel in lists and d.y():self.page=max(0,min(self.pages-1,self.page-(1 if d.y()>0 else -1)));self.update()
        e.accept()
    def dragEnterEvent(self,e):
        if any(u.isLocalFile() for u in e.mimeData().urls()):e.setDropAction(Qt.CopyAction);e.accept()
    def dragLeaveEvent(self,e):pass
    def dropEvent(self,e):super().dropEvent(e);self.h.refresh()
    # ---- its own header
    def title(self):return tabname(self.kind)
    def draw(self,p,v,goal,part):
        if part!='head':return super().draw(p,v,goal,part)
        fg,mut=themes[self.look][1:3];x=goal[0]-31;k='pop:close';k_=self.heat.get(k,1. if self.hot==k and not self.o['motion'] else 0.)
        icon(p,33,26,'Mail' if self.kind=='Inbox' else self.kind,col(self.accent()),18);label(p,52,9,300,34,self.title(),14,col(fg),True)
        self.items.append((QRectF(x-17,9,34,34),k));rect(p,x-13,13,26,26,13,col(fg,.12*k_));icon(p,x,26,'Close',col(mix(mut,fg,k_)),14)
class Pops:
    """Keeps the widgets on the screen in step with what is saved, the displays and full screen."""
    def __init__(self,h):self.h=h;self.on={}
    def names(self):
        """The ones that are out, without anything an older or newer version would not know."""
        o=self.h.o;return [k for k in dict.fromkeys(a for a in o['popouts'] if isinstance(a,str)) if k in kinds]
    def out(self,kind):return kind in self.names()
    # ---- opening and closing
    def open(self,kind,source=None):
        h=self.h;o=h.o
        if kind not in kinds:return
        if self.out(kind):
            if kind in self.on:self.on[kind].raise_();self.on[kind].fire('pop:close')
            return
        o['popouts']=self.names()+[kind];screen=source.scr if source else getattr(h.current(),'scr',None) or h.app.primaryScreen()
        if kind not in o['popoutSpots']:o['popoutSpots'][kind]=self.free(kind,screen)
        if o['last']==kind:o['last']=''
        a=self.make(kind)
        if source:
            a.sw,a.daily,a.aiTool,a.page=source.sw,source.daily,source.aiTool,source.page
        self.sync();h.save();h.refresh()
        if source and o['motion'] and a.isVisible():a.start=QPointF(source.island().topLeft());a.fly.snap(0);a.fly.to=1.;a.locate();a.wake()
    def toggle(self,kind,source):
        if self.out(kind):self.close(kind)
        else:self.open(kind,source);source.showpanel('')
    def close(self,kind):
        o=self.h.o;o['popouts']=[k for k in self.names() if k!=kind];self.remove(kind)
        if len(self.saved(kind) or [])>3:del o['popoutSpots'][kind]   # Drift chose that place. Next time another may be free.
        self.h.save();self.h.refresh()
    def clear(self):
        for k in self.names():self.close(k)
    def turn(self,a,kind):
        """From the player to the lyrics and back, in the same place."""
        if kind==a.kind:return
        if self.out(kind):return self.open(kind)
        o=self.h.o;o['popouts']=[kind if k==a.kind else k for k in self.names()]
        if a.kind in o['popoutSpots']:o['popoutSpots'][kind]=o['popoutSpots'].pop(a.kind)
        self.on[kind]=self.on.pop(a.kind);a.kind=kind;a.setWindowTitle('Drift • '+tabname(kind));self.h.save();a.refresh()
    def make(self,kind):
        a=self.on[kind]=Popout(self,kind,self.screen(kind));return a
    def remove(self,kind):
        a=self.on.pop(kind,None)
        if a:self.h.handy.veiled.pop(int(a.winId()),None);a.frame.stop();a.hide();a.deleteLater()   # Windows may give that number to a new window.
    def stop(self):
        for k in list(self.on):self.remove(k)
    # ---- places. Saved as a display and a share of its room, so they hold when the resolution changes.
    def saved(self,kind):
        at=self.h.o['popoutSpots'].get(kind);return at if isinstance(at,list) and len(at)>2 and isinstance(at[0],str) and all(isinstance(v,(int,float)) for v in at[1:3]) else None
    def screen(self,kind):
        at=self.saved(kind);h=self.h
        return next((s for s in h.app.screens() if at and screen_id(s)==at[0]),None) or h.app.primaryScreen()
    def spot(self,a):
        """The top left corner. All of it stays on the display, also when a list grows."""
        g=a.area();z=a.zoom;at=self.saved(a.kind) or [a.name,.7,.1];w,h=a.goal
        return QPointF(max(g.x(),min(g.x()+at[1]*g.width(),g.right()+1-w*z)),max(g.y(),min(g.y()+at[2]*g.height(),g.bottom()+1-h*z)))
    def put(self,a,pointer):
        body=a.island();screen=self.h.app.screenAt(pointer) or self.h.app.screenAt(body.center()) or a.scr;a.live_on(screen);g=a.area()
        self.h.o['popoutSpots'][a.kind]=[a.name,(body.x()-g.x())/g.width(),(body.y()-g.y())/g.height()];self.h.save();a.refresh()
    def free(self,kind,screen):
        """A place at the right of the screen, below the title bars, where no other widget is."""
        g=screen.availableGeometry();i=next(iter(self.h.windows.values()));z=min(self.h.o['scale']/100,g.width()/560,g.height()/480);w,h=(v*z for v in i.wide(kind));gap=16*z
        others=[QRectF(a.island()).adjusted(-gap,-gap,gap,gap) for a in self.on.values() if a.scr is screen];main=next((a for a in self.h.windows.values() if a.scr is screen and a.isVisible()),None)
        # Clear of the main notch, also when that is open. On a small screen clear of the closed one has to do.
        for keep in ([QRectF(main.span(516,340))],[QRectF(main.island()).adjusted(-gap,-gap,gap,gap)]) if main else ([],):
            taken=others+keep;x=g.right()+1-w-gap
            while x>=g.x():
                y=g.y()+min(96*z,g.height()*.12);wide=[]
                while y+h<=g.bottom()+1:
                    hit=next((t for t in taken if t.intersects(QRectF(x,y,w,h))),None)
                    if hit is None:return [screen_id(screen),(x-g.x())/g.width(),(y-g.y())/g.height(),True]
                    wide.append(hit.left());y=hit.bottom()+1
                x=min(x-1,max(wide,default=x)-w-1) if wide else x-w-gap
        n=len(self.on);return [screen_id(screen),(g.width()-w-gap-24*n)/g.width(),(96*z+24*n)/g.height(),True]
    # ---- in step
    def sync(self):
        h=self.h;names=self.names();fresh=False
        for k in list(self.on):
            if k not in names:self.remove(k)
        for k in names:
            a=self.on.get(k) or self.make(k);screen=self.screen(k)
            if not a.dragging and a.scr is not screen:a.live_on(screen);a.refresh()
            show=a.name not in h.full and time.time()>=h.hidden
            if a.isVisible()!=show:
                if show:a.refresh();a.show();fresh=True
                else:a.hide()
        if fresh:h.handy.guard()   # Not in recordings from the first moment, when that is on.
    def tick(self,now):
        """Bring up to date what moves by itself: a song often, a running timer a few times and everything else once a second."""
        h=self.h;playing=h.studio.song().get('playing')
        for a in self.on.values():
            if not a.isVisible() or a.dragging:continue
            if a.inside and not a.island().contains(QCursor.pos()):a.leave()
            if now<a.due:continue
            a.due=now+(0 if a.kind in music and playing else .2 if a.kind=='Timer' and (h.timer.until or h.swstart) else 1)
            if a.wide(a.kind)!=a.goal:a.refresh()
            elif not a.frame.isActive() and (a.kind!='Year' or a.ask('stale')):a.repaint_area()
