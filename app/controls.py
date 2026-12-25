"""Settings controls. Each one is painted by hand and moves on a spring."""
from art import *
from motion import *
from core import tabname
import time
from PySide6.QtCore import QEvent,QTimer,Signal,QRect,QSize
from PySide6.QtWidgets import (QWidget,QComboBox,QStyledItemDelegate,QStyle,QListView,QHBoxLayout,QVBoxLayout,QLabel,
    QFrame,QPushButton,QColorDialog,QSizePolicy,QLineEdit)
PAGE,CARD,RAISED,TEXT,MUTED,LINE='#0d0d0f','#161618','#232327','#f4f4f5','#a9a9b2','#25252a'
class Look:
    """Shared live values, so every control follows the accent and the motion setting."""
    accent='#85e6ca';motion=True
    @classmethod
    def ink(cls):return '#0b1512' if QColor(cls.accent).lightnessF()>.45 else '#ffffff'
class Moving(QWidget):
    """Base for painted controls. Frames run only while something moves."""
    def __init__(self,*springs):
        super().__init__();self.springs=list(springs);self.over=False;self.down=False
        self.clock=QTimer(self,timerType=Qt.PreciseTimer);self.clock.timeout.connect(self.frame);self.last=0
        self.setCursor(Qt.PointingHandCursor);self.setFocusPolicy(Qt.StrongFocus);self.setAttribute(Qt.WA_OpaquePaintEvent,False)
    kinds='settle',
    def go(self):
        if not Look.motion:
            for s in self.springs:s.snap()
        elif not self.clock.isActive():self.last=time.perf_counter();self.clock.start(8)
        self.update()
    def frame(self):
        now=time.perf_counter();dt=min(.034,now-self.last);self.last=now
        for j,s in enumerate(self.springs):s.step(dt,self.kind(j))
        if not any(s.moving for s in self.springs):self.clock.stop()
        self.update()
    def kind(self,j):return self.kinds[min(j,len(self.kinds)-1)]
    def enterEvent(self,e):self.over=True;self.update()
    def leaveEvent(self,e):self.over=False;self.update()
    def ring(self,p,r):
        if self.hasFocus() and self.property('keys'):
            p.setBrush(Qt.NoBrush);p.setPen(QPen(col(Look.accent,.8),1.5));p.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1),r,r)
    def focusInEvent(self,e):
        self.setProperty('keys',e.reason() in (Qt.TabFocusReason,Qt.BacktabFocusReason,Qt.ShortcutFocusReason));self.update()
    def focusOutEvent(self,e):self.setProperty('keys',False);self.update()
class Switch(Moving):
    """Toggle with a knob that stretches in the direction it travels."""
    toggled=Signal(bool)
    def __init__(self,on=False):
        super().__init__(Spring(1 if on else 0,.004),Spring(0,.004));self.on=on;self.setFixedSize(46,28)
    def isChecked(self):return self.on
    def setChecked(self,on):
        if on==self.on:return
        self.on=on;self.springs[0].to=1. if on else 0.;self.go()
    def show_value(self,v):self.setChecked(bool(v))
    def flip(self):self.setChecked(not self.on);self.toggled.emit(self.on)
    def mousePressEvent(self,e):self.down=True;self.springs[1].to=1.;self.go()
    def mouseReleaseEvent(self,e):
        self.down=False;self.springs[1].to=0.
        if self.rect().contains(e.position().toPoint()):self.flip()
        self.go()
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key_Space,Qt.Key_Return):self.flip()
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        k,press=self.springs[0].v,clamp(self.springs[1].v);c=clamp(k)
        rect(p,1,2,44,24,12,col(mix(mix('#3a3a41','#4a4a52',1 if self.over else 0),Look.accent,c)))
        wide=20+5*press+min(6,abs(self.springs[0].vel)*.55);x=3+20*k-(wide-20)*c
        rect(p,max(2,min(44-wide,x)),4,wide,20,10,col(mix('#f1f1f4','#ffffff' if Look.ink()=='#ffffff' else '#10231d',c)))
        self.ring(p,13);p.end()
class Segments(Moving):
    """A few choices in one bar. The marker is a rubber pill: its front edge leads and the back edge catches up."""
    picked=Signal(object)
    def __init__(self,choices,value):
        self.choices=[(c,c) if isinstance(c,str) else c for c in choices]
        self.f=font(12,True);m=QFontMetricsF(self.f)
        self.sizes=[math.ceil(m.horizontalAdvance(a[1]))+26 for a in self.choices];self.hover=-1
        super().__init__(Spring(0),Spring(0));self.setFixedSize(sum(self.sizes)+6,32);self.setMouseTracking(True)
        self.at=max(0,next((j for j,a in enumerate(self.choices) if a[0]==value),0));self.dir=1
        l=self.left(self.at);self.springs[0].snap(l);self.springs[1].snap(l+self.sizes[self.at])
    def left(self,j):return 3+sum(self.sizes[:j])
    def kind(self,j):return 'lead' if (j==1)==(self.dir>0) else 'trail'
    def select(self,j,tell=True):
        if j==self.at:
            if tell and self.loose():self.picked.emit(self.choices[j][0])
            return
        self.dir=1 if j>self.at else -1;self.at=j;l=self.left(j);self.springs[0].to=l;self.springs[1].to=l+self.sizes[j];self.go()
        if tell:self.picked.emit(self.choices[j][0])
    def loose(self):
        """Whether the marked choice is only the nearest one. Then a click on it counts."""
        return False
    def show_value(self,v):self.select(next((j for j,a in enumerate(self.choices) if a[0]==v),0),tell=False)
    def find(self,x):return next((j for j in range(len(self.choices)) if x<self.left(j)+self.sizes[j]),len(self.choices)-1)
    def mouseMoveEvent(self,e):self.hover=self.find(e.position().x());self.update()
    def leaveEvent(self,e):self.hover=-1;super().leaveEvent(e)
    def mousePressEvent(self,e):self.select(self.find(e.position().x()))
    def keyPressEvent(self,e):
        step={Qt.Key_Right:1,Qt.Key_Left:-1}.get(e.key())
        if step:self.select(max(0,min(len(self.choices)-1,self.at+step)))
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        rect(p,0,0,self.width(),32,11,col(RAISED));l,r=self.springs[0].v,self.springs[1].v
        rect(p,l,3,r-l,26,8,col('#3d3d44'))
        for j,(_,text) in enumerate(self.choices):
            label(p,self.left(j),0,self.sizes[j],32,text,12,col(TEXT if j in (self.at,self.hover) else MUTED),True,True)
        self.ring(p,11);p.end()
class Slider(Moving):
    """Drag, scroll or use the arrow keys. The thumb swells while it is held."""
    moved=Signal(int)
    kinds='follow','pop'
    def __init__(self,low,high,value,step=1,unit=''):
        super().__init__(Spring(value,.01),Spring(0,.004));self.low,self.high,self.value,self.step_,self.unit=low,high,value,step,unit
        self.setFixedSize(232,32)
    def span(self):return 8,self.width()-66
    def put(self,v):
        v=max(self.low,min(self.high,round((v-self.low)/self.step_)*self.step_+self.low))
        if v==self.value:return
        self.value=v;self.springs[0].to=float(v);self.go();self.moved.emit(v)
    def show_value(self,v):
        if v!=self.value:self.value=v;self.springs[0].to=float(max(self.low,min(self.high,v)));self.go()
    def point(self,x):l,r=self.span();self.put(self.low+(self.high-self.low)*clamp((x-l)/(r-l)))
    def mousePressEvent(self,e):self.down=True;self.springs[1].to=1.;self.point(e.position().x());self.go()
    def mouseMoveEvent(self,e):
        if self.down:self.point(e.position().x())
    def mouseReleaseEvent(self,e):self.down=False;self.springs[1].to=0.;self.go()
    def keyPressEvent(self,e):
        step={Qt.Key_Right:1,Qt.Key_Up:1,Qt.Key_Left:-1,Qt.Key_Down:-1}.get(e.key())
        if step:self.put(self.value+step*self.step_)
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);l,r=self.span()
        x=l+(r-l)*clamp((self.springs[0].v-self.low)/(self.high-self.low));big=self.springs[1].v
        rect(p,l,14,r-l,4,2,col('#36363c'));rect(p,l,14,max(4,x-l),4,2,col(Look.accent))
        d=7+2.4*big+(.6 if self.over else 0);rect(p,x-d,16-d,2*d,2*d,d,col('#ffffff'))
        p.setFont(font(12,True));p.setPen(col(TEXT));p.drawText(QRectF(self.width()-56,0,54,32),Qt.AlignRight|Qt.AlignVCenter,f'{self.value}{self.unit}')
        self.ring(p,9);p.end()
class Stepper(Moving):
    """A number with minus and plus. Digits roll in the direction of the change."""
    moved=Signal(int)
    def __init__(self,low,high,value,step=1,unit='',zero=''):
        super().__init__(Spring(0,.01));self.low,self.high,self.value,self.step_,self.unit,self.zero=low,high,value,step,unit,zero
        self.before=value;self.hot=0;self.setFixedSize(132,32);self.setMouseTracking(True)
        self.rep=QTimer(self);self.rep.timeout.connect(self.again);self.sign=0
    def put(self,v):
        v=max(self.low,min(self.high,v))
        if v==self.value:return
        self.before,self.value=self.value,v;s=self.springs[0];s.v=-1. if v>self.before else 1.;s.to=0.;self.go();self.moved.emit(v)
    def show_value(self,v):
        if v!=self.value:self.before=self.value=v;self.springs[0].snap(0.);self.update()
    def again(self):self.rep.setInterval(70);self.put(self.value+self.sign*self.step_)
    def mousePressEvent(self,e):
        x=e.position().x();self.sign=-1 if x<36 else 1 if x>self.width()-36 else 0
        if self.sign:self.put(self.value+self.sign*self.step_);self.rep.start(380)
        self.down=True;self.update()
    def mouseReleaseEvent(self,e):self.rep.stop();self.down=False;self.update()
    def mouseMoveEvent(self,e):
        x=e.position().x();hot=-1 if x<36 else 1 if x>self.width()-36 else 0
        if hot!=self.hot:self.hot=hot;self.update()
    def leaveEvent(self,e):self.hot=0;super().leaveEvent(e)
    def keyPressEvent(self,e):
        step={Qt.Key_Right:1,Qt.Key_Up:1,Qt.Key_Left:-1,Qt.Key_Down:-1}.get(e.key())
        if step:self.put(self.value+step*self.step_)
        else:super().keyPressEvent(e)
    def show_(self,v):return self.zero if self.zero and not v else f'{v}{self.unit}'
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);w=self.width()
        rect(p,0,0,w,32,11,col(RAISED))
        for side,x,k,on in ((-1,16,'Minus',self.value>self.low),(1,w-16,'Add',self.value<self.high)):
            if self.hot==side and on:rect(p,x-13,3,26,26,8,col('#3d3d44'))
            icon(p,x,16,k,col(TEXT if on else '#55555c'),13)
        k=self.springs[0].v;p.setClipRect(QRectF(32,4,w-64,24))
        label(p,32,k*-24,w-64,32,self.show_(self.value),12,col(TEXT,1-abs(clamp(k,-1,1))),True,True)
        if k:label(p,32,(k-(1 if k>0 else -1))*-24,w-64,32,self.show_(self.before),12,col(TEXT,abs(clamp(k,-1,1))),True,True)
        p.setClipping(False);self.ring(p,11);p.end()
class Swatches(Moving):
    """Accent colours, with a free choice at the end."""
    picked=Signal(str,str)
    kinds='pop',
    def __init__(self,colors,value,custom):
        self.colors=list(colors.items());self.value=value;self.custom=custom
        super().__init__(*[Spring(1 if k==value else 0,.004) for k,_ in self.colors],Spring(1 if value=='Custom' else 0,.004));self.setFixedSize(32*(len(self.colors)+1),34)
    def show_value(self,v):
        if v!=self.value:
            self.value=v
            for (k,_),s in zip([*self.colors,('Custom','')],self.springs):s.to=1. if k==v else 0.
            self.go()
    def choose(self,j):
        if j==len(self.colors):
            c=QColorDialog.getColor(QColor(self.custom),self,'Accent colour')
            if not c.isValid():return
            self.custom=c.name();self.value='Custom'
        else:self.value=self.colors[j][0]
        for n,s in enumerate(self.springs):s.to=1. if n==j else 0.
        self.go();self.picked.emit(self.value,self.custom)
    def mousePressEvent(self,e):self.choose(min(len(self.colors),int(e.position().x()//32)))
    def keyPressEvent(self,e):
        step={Qt.Key_Right:1,Qt.Key_Left:-1}.get(e.key());at=next((j for j,s in enumerate(self.springs) if s.to),0)
        if step:self.choose(max(0,min(len(self.colors)-1,at+step)))
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        for j,s in enumerate(self.springs):
            x=16+32*j;k=s.v;last=j==len(self.colors);c=self.custom if last else self.colors[j][1]
            if k>.02:p.setBrush(Qt.NoBrush);p.setPen(QPen(col(c,clamp(k)),2));p.drawEllipse(QPointF(x,17),9+4*k,9+4*k)
            if last and self.value!='Custom':rect(p,x-10,7,20,20,10,col(RAISED));icon(p,x,17,'Add',col(MUTED),12)
            else:rect(p,x-9,8,18,18,9,col(c))
        self.ring(p,12);p.end()
class Chips(Moving):
    """Pick any number of tabs."""
    changed=Signal(list)
    kinds='pop',
    def __init__(self,names,on,width=380):
        self.names=names;self.on=[k for k in names if k in on];self.hover=-1
        super().__init__(*[Spring(1 if k in on else 0,.004) for k in names]);self.fit(width);self.setMouseTracking(True)
    def fit(self,width):
        """As many in a row as there is room for."""
        m=QFontMetricsF(font(12,True));self.spots=[];x=y=0
        for k in self.names:
            w=m.horizontalAdvance(tabname(k))+41
            if x+w>width:x=0;y+=40
            self.spots.append(QRectF(x,y,w,32));x+=w+6
        self.setFixedSize(width,y+32)
    def show_value(self,on):
        self.on=[k for k in self.names if k in on]
        for k,s in zip(self.names,self.springs):s.to=1. if k in on else 0.
        self.go()
    def find(self,e):return next((j for j,r in enumerate(self.spots) if r.contains(e.position())),-1)
    def mouseMoveEvent(self,e):self.hover=self.find(e);self.update()
    def leaveEvent(self,e):self.hover=-1;super().leaveEvent(e)
    def mousePressEvent(self,e):
        j=self.find(e)
        if j<0:return
        k=self.names[j];on=k not in self.on
        self.on=[a for a in self.names if a in self.on and a!=k or a==k and on];self.springs[j].to=1. if on else 0.
        self.go();self.changed.emit(self.on)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        for j,(k,r) in enumerate(zip(self.names,self.spots)):
            v=self.springs[j].v;a=clamp(v)
            rect(p,r.x(),r.y(),r.width(),32,11,col(mix(mix(RAISED,'#2d2d32',self.hover==j),Look.accent,.2*a)))
            c=col(mix(MUTED,Look.accent if a>.5 else TEXT,max(a,.5*(self.hover==j))));icon(p,r.x()+17,r.y()+16,k,c,15*(.9+.1*v));label(p,r.x()+31,r.y(),r.width()-36,32,tabname(k),12,c,True)
        self.ring(p,11);p.end()
class Rows(QStyledItemDelegate):
    def sizeHint(self,o,i):return QSize(140,32)
    def paint(self,p,o,i):
        p.save();p.setRenderHint(QPainter.Antialiasing);r=QRectF(o.rect).adjusted(5,1,-5,-1);on=i.row()==self.parent().currentIndex()
        if o.state&(QStyle.State_MouseOver|QStyle.State_Selected):rect(p,r.x(),r.y(),r.width(),r.height(),8,col('#3a3a40'))
        label(p,r.x()+10,r.y(),r.width()-34,r.height(),i.data(),12,col(TEXT if on else '#d5d5da'),on)
        if on:icon(p,r.right()-13,r.center().y(),'Check',col(Look.accent),13)
        p.restore()
class Choice(QComboBox):
    """Drop-down list."""
    picked=Signal(object)
    def __init__(self,choices,value,width=0):
        super().__init__();self.choices=[(c,c) if isinstance(c,str) else c for c in choices]
        view=QListView();self.setView(view);self.setItemDelegate(Rows(self));self.setMaxVisibleItems(12)
        view.setMouseTracking(True);view.window().setWindowFlags(Qt.Popup|Qt.FramelessWindowHint|Qt.NoDropShadowWindowHint);view.window().setAttribute(Qt.WA_TranslucentBackground)
        for _,text in self.choices:self.addItem(str(text))
        self.setCurrentIndex(max(0,next((j for j,a in enumerate(self.choices) if a[0]==value),0)))
        m=QFontMetricsF(font(12,True));w=width or max(132,math.ceil(max(m.horizontalAdvance(str(a[1])) for a in self.choices))+52)
        self.setFixedSize(w,32);view.setMinimumWidth(w);self.setCursor(Qt.PointingHandCursor);self.setFocusPolicy(Qt.StrongFocus)
        self.currentIndexChanged.connect(self.emit_choice)
    def emit_choice(self,index):
        if 0<=index<len(self.choices):self.picked.emit(self.choices[index][0])
    def replace_choices(self,choices,value):
        # Updating the list must not overwrite the selected character.
        blocked=self.blockSignals(True)
        try:
            self.choices=list(choices)
            self.clear()
            for _,title in self.choices:self.addItem(str(title))
            self.setCurrentIndex(next((i for i,a in enumerate(self.choices) if a[0]==value),0))
        finally:
            self.blockSignals(blocked)
    def show_value(self,v):
        blocked=self.blockSignals(True);self.setCurrentIndex(next((j for j,a in enumerate(self.choices) if a[0]==v),0));self.blockSignals(blocked)
    def wheelEvent(self,e):e.ignore()
    def enterEvent(self,e):super().enterEvent(e);self.update()
    def leaveEvent(self,e):super().leaveEvent(e);self.update()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        rect(p,0,0,self.width(),32,11,col('#2d2d32' if self.underMouse() else RAISED),col(Look.accent,.8) if self.hasFocus() and self.view().isHidden() and False else None)
        label(p,13,0,self.width()-40,32,self.currentText(),12,col(TEXT),True);icon(p,self.width()-17,16,'Down',col(MUTED),13);p.end()
class Press(Moving):
    """Button that gives a little under the pointer."""
    clicked=Signal()
    kinds='pop',
    def __init__(self,text,prime=False,danger=False):
        super().__init__(Spring(0,.004));self.prime,self.danger=prime,danger;self.setText(text)
    def setText(self,text):
        self.text=text;self.setFixedSize(math.ceil(QFontMetricsF(font(12,True)).horizontalAdvance(text))+34,32);self.update()
    def mousePressEvent(self,e):self.springs[0].to=1.;self.go()
    def mouseReleaseEvent(self,e):
        self.springs[0].to=0.;self.go()
        if self.rect().contains(e.position().toPoint()):self.clicked.emit()
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key_Space,Qt.Key_Return):self.clicked.emit()
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);w=self.width();k=1-.05*self.springs[0].v
        p.translate(w/2,16);p.scale(k,k);p.translate(-w/2,-16)
        fill=mix(Look.accent,'#ffffff',.18*self.over) if self.prime else '#34343a' if self.over else RAISED
        ink=Look.ink() if self.prime else '#ff9c96' if self.danger else TEXT
        if not self.isEnabled():fill,ink=RAISED,MUTED
        rect(p,1,0,w-2,32,11,col(fill));label(p,0,0,w,32,self.text,12,col(ink),True,True)
        self.ring(p,11);p.end()
class Year(Moving):
    """The themes of a year as a wall of small tiles, one for each week. A frame slides to the chosen one."""
    picked=Signal(int)
    W,H=38,36;kinds='lead','lead'
    def __init__(self,rows,now=-1,pin=''):
        super().__init__(Spring(0),Spring(0));self.rows=rows;self.now=now;self.pin=pin;self.at=max(0,now);self.hover=-1;self.cols=13;self.setMouseTracking(True);self.setMinimumWidth(8*self.W);self.setMaximumWidth(13*self.W);self.setFixedHeight(-(-len(rows)//13)*self.H);self.frameto(True);self.setAccessibleName('Themes of the year')
    def sizeHint(self):return QSize(13*self.W,self.height())
    def frameto(self,jump=False):
        self.springs[0].to=float(self.at%self.cols*self.W);self.springs[1].to=float(self.at//self.cols*self.H)
        if jump:[s.snap() for s in self.springs]
        self.go()
    def resizeEvent(self,e):
        n=max(8,min(13,self.width()//self.W))
        if n!=self.cols:self.cols=n;self.setFixedHeight(-(-len(self.rows)//n)*self.H);self.frameto(True)
    def choose(self,j):
        if 0<=j<len(self.rows):self.at=j;self.frameto();self.picked.emit(j)
    def spot(self,e):
        x,y=int(e.position().x())//self.W,int(e.position().y())//self.H;j=y*self.cols+x;return j if 0<=x<self.cols and 0<=j<len(self.rows) else -1
    def mouseMoveEvent(self,e):
        j=self.spot(e)
        if j!=self.hover:self.hover=j;self.setToolTip(self.rows[j].name if j>=0 else '');self.update()
    def leaveEvent(self,e):self.hover=-1;super().leaveEvent(e)
    def mousePressEvent(self,e):self.choose(self.spot(e))
    def keyPressEvent(self,e):
        d={Qt.Key_Left:-1,Qt.Key_Right:1,Qt.Key_Up:-self.cols,Qt.Key_Down:self.cols}.get(e.key())
        if d:self.choose(self.at+d)
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
        for j,a in enumerate(self.rows):
            x,y=j%self.cols*self.W,j//self.cols*self.H;back=mix(a.colors[0],a.glow or a.colors[3],.62 if j==self.hover else .42)
            rect(p,x+2,y+2,self.W-4,self.H-4,9,col(back));pm=a.cover
            if pm:p.drawPixmap(QRectF(x+self.W/2-11,y+self.H/2-11,22,22),pm,QRectF(0,0,96,96))
            if j==self.now:p.setPen(Qt.NoPen);p.setBrush(col(Look.accent));p.drawEllipse(QPointF(x+self.W-8,y+8),2.6,2.6)
        x,y=(s.v for s in self.springs);p.setBrush(Qt.NoBrush);p.setPen(QPen(col(TEXT),1.8));p.drawRoundedRect(QRectF(x+1.5,y+1.5,self.W-3,self.H-3),10,10);p.end()
class Tiles(Moving):
    """The colours of the notch as small pictures of it, picked with one click. A frame slides to the chosen one."""
    picked=Signal(str)
    W,H=145,92;kinds='lead','lead'
    def __init__(self,looks,value):
        super().__init__(Spring(0),Spring(0));self.looks=looks;self.names=list(looks);self.at=self.names.index(value) if value in looks else 0;self.hover=-1;self.cols=4
        self.setMouseTracking(True);self.setMinimumWidth(2*self.W-12);self.setMaximumWidth(4*self.W-12);self.measure()
    def sizeHint(self):return QSize(4*self.W-12,self.height())
    def measure(self):self.setFixedHeight(-(-len(self.names)//self.cols)*self.H-8);self.frameto(True)
    def frameto(self,jump=False):
        self.springs[0].to=float(self.at%self.cols*self.W);self.springs[1].to=float(self.at//self.cols*self.H)
        if jump:[s.snap() for s in self.springs]
        self.go()
    def resizeEvent(self,e):
        n=max(2,min(4,(self.width()+12)//self.W))
        if n!=self.cols:self.cols=n;self.measure()
    def show_value(self,v):
        if v in self.names and self.names.index(v)!=self.at:self.at=self.names.index(v);self.frameto()
    def choose(self,j):
        if 0<=j<len(self.names) and j!=self.at:self.at=j;self.frameto();self.picked.emit(self.names[j])
    def spot(self,j):return QRectF(j%self.cols*self.W,j//self.cols*self.H,self.W-12,self.H-10)
    def find(self,e):return next((j for j in range(len(self.names)) if self.spot(j).contains(e.position())),-1)
    def mouseMoveEvent(self,e):
        j=self.find(e)
        if j!=self.hover:self.hover=j;self.update()
    def leaveEvent(self,e):self.hover=-1;super().leaveEvent(e)
    def mousePressEvent(self,e):self.choose(self.find(e))
    def keyPressEvent(self,e):
        d={Qt.Key_Left:-1,Qt.Key_Right:1,Qt.Key_Up:-self.cols,Qt.Key_Down:self.cols}.get(e.key())
        if d:self.choose(self.at+d)
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        for j,k in enumerate(self.names):
            bg,fg,mut,acc=self.looks[k];r=self.spot(j);x,y=r.x(),r.y();p.save();clip=QPainterPath();clip.addRoundedRect(QRectF(x+4,y+4,125,52),10,10);p.setClipPath(clip);rect(p,x,y,133,60,0,col('#6d8296' if j==self.hover else '#5f7488'))
            rect(p,x+20,y-14,92,42,12,col(bg));label(p,x+29,y+4,40,22,'10:09',11,col(fg),True);rect(p,x+78,y+10,9,9,4.5,col(acc));rect(p,x+91,y+10,12,9,3,col(mut));p.restore()
            label(p,x,y+60,133,20,k,13,col(TEXT if j in (self.at,self.hover) else MUTED),True,True)
        x,y=(s.v for s in self.springs);p.setBrush(Qt.NoBrush);p.setPen(QPen(col(Look.accent),2.2));p.drawRoundedRect(QRectF(x+1.2,y+1.2,130.6,57.6),12.5,12.5)
        self.ring(p,12);p.end()
class Nav(Moving):
    """Page list with the same rubber marker as the notch tabs."""
    picked=Signal(int);ROW=42
    def __init__(self,pages):
        self.pages=pages;super().__init__(Spring(0),Spring(self.ROW));self.setFixedSize(188,self.ROW*len(pages)+4);self.at=0;self.hover=-1;self.dir=1;self.setMouseTracking(True);self.setAccessibleName('Pages')
    def kind(self,j):return 'lead' if (j==1)==(self.dir>0) else 'trail'
    def mark(self,j,jump=False):
        """Show where people are. With -1 on no page, while they search."""
        if j!=self.at:self.dir=1 if j>self.at else -1
        jump=jump or self.at<0;self.at=j
        if j>=0:
            self.springs[0].to=float(self.ROW*j);self.springs[1].to=float(self.ROW*(j+1))
            if jump:[s.snap() for s in self.springs]
        self.go()
    def select(self,j,jump=False):self.mark(j,jump);self.picked.emit(j)
    def mouseMoveEvent(self,e):self.hover=int(e.position().y()//self.ROW);self.update()
    def leaveEvent(self,e):self.hover=-1;super().leaveEvent(e)
    def mousePressEvent(self,e):
        j=int(e.position().y()//self.ROW)
        if 0<=j<len(self.pages):self.select(j)
    def keyPressEvent(self,e):
        step={Qt.Key_Down:1,Qt.Key_Up:-1}.get(e.key())
        if step:self.select((self.at+step if self.at>=0 else min(step,0))%len(self.pages))
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);a,b=self.springs[0].v,self.springs[1].v;H=self.ROW;pinch=min(6,max(0,b-a-H)*.1)
        if self.at>=0:rect(p,pinch,a+2,self.width()-2*pinch,b-a-4,12,col(RAISED))
        for j,(k,ic) in enumerate(self.pages):
            on=j==self.at;c=TEXT if on or j==self.hover else MUTED
            icon(p,22,H*j+H/2,ic,col(Look.accent if on else c),18);label(p,43,H*j,self.width()-50,H,k,14,col(c),True)
        self.ring(p,12);p.end()
class Find(Moving):
    """The search box over the menu."""
    def __init__(self):
        super().__init__();self.setFixedSize(188,38);self.setFocusPolicy(Qt.NoFocus);self.setCursor(Qt.IBeamCursor)
        e=self.edit=QLineEdit(self);e.setGeometry(39,2,119,34);e.setMaxLength(60);e.setPlaceholderText('Search settings');e.setAccessibleName('Search settings');e.setToolTip('Ctrl + F')
        e.setStyleSheet(f'QLineEdit{{background:transparent;border:none;color:{TEXT};font-size:14px;placeholder-text-color:{MUTED};selection-background-color:#4c4c54}}')
        e.textChanged.connect(lambda *_:self.update());e.installEventFilter(self);self.setFocusProxy(e)
    def eventFilter(self,w,e):
        if e.type() in (QEvent.FocusIn,QEvent.FocusOut):self.update()
        return False
    def mouseMoveEvent(self,e):self.setCursor(Qt.PointingHandCursor if self.edit.text() and e.position().x()>156 else Qt.IBeamCursor)
    def mousePressEvent(self,e):
        if e.position().x()>156:self.edit.clear()
        self.edit.setFocus()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);on=self.edit.hasFocus() or bool(self.edit.text())
        p.setBrush(col(RAISED));p.setPen(QPen(col(Look.accent),1.5) if on else QPen(col('#4a4a52' if self.over else '#3a3a41'),1));p.drawRoundedRect(QRectF(1,1,186,36),12,12)
        icon(p,22,19,'Search',col(Look.accent if on else MUTED),16)
        if self.edit.text():icon(p,170,19,'Close',col(MUTED),13)
        p.end()
class Credit(Moving):
    """Made with love. The heart beats when you point at it."""
    kinds='pop',
    def __init__(self,size=12):
        super().__init__(Spring(0,.003));self.size_=size;m=QFontMetricsF(font(size,True));self.parts=[m.horizontalAdvance(a) for a in ('Made with ',' by Vijay')]
        self.setFixedSize(math.ceil(sum(self.parts)+size*1.5)+22,size+18);self.setFocusPolicy(Qt.NoFocus);self.setCursor(Qt.ArrowCursor);self.beat=QTimer(self);self.beat.timeout.connect(self.thump)
    def thump(self):self.springs[0].vel=9. if abs(self.springs[0].vel)<1 else self.springs[0].vel;self.go();self.beat.setInterval(820)
    def showEvent(self,e):super().showEvent(e);QTimer.singleShot(700,self.thump)
    def enterEvent(self,e):super().enterEvent(e);self.thump();self.beat.start(820)
    def leaveEvent(self,e):super().leaveEvent(e);self.beat.stop()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);a,b=self.parts;h=self.height();s=self.size_;c=col(TEXT if self.over else MUTED)
        label(p,12,0,a+2,h,'Made with ',s,c,True);icon(p,12+a+s*.72,h/2+.5,'Liked',col('#ff6b78'),s*1.18*(1+.5*self.springs[0].v));label(p,12+a+s*1.5,0,b+4,h,' by Vijay',s,c,True);p.end()
class Back(Press):
    """The way back to the page this one belongs to."""
    def setText(self,text):self.text=text;self.setFixedSize(math.ceil(QFontMetricsF(font(13,True)).horizontalAdvance(text))+30,28);self.setAccessibleName('Back to '+text);self.update()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);c=col(TEXT if self.over else MUTED);icon(p,8-2*self.springs[0].v,14,'Back',c,14);label(p,20,0,self.width()-20,28,self.text,13,c,True);self.ring(p,9);p.end()
class Card(QFrame):
    """Group of settings."""
    def __init__(self):
        super().__init__();self.aside='';self.box=QVBoxLayout(self);self.box.setContentsMargins(18,4,16,4);self.box.setSpacing(0);self.first=True
        self.setStyleSheet(f'Card{{background:{CARD};border-radius:18px}}')
    def line(self):
        """Between two rows."""
        if self.first:self.first=False;return None
        line=QFrame();line.setFixedHeight(1);line.setStyleSheet(f'background:{LINE}');self.box.addWidget(line);return line
    def add(self,name,control=None,hint='',stack=False):
        row=QWidget();row.line=self.line();out=QVBoxLayout(row) if stack else QHBoxLayout(row);out.setContentsMargins(0,10,0,10);out.setSpacing(10 if stack else 14);row.setMinimumHeight(52)
        words=QVBoxLayout();words.setSpacing(1);words.addStretch();title=QLabel(name);title.setWordWrap(True);title.setStyleSheet(f'color:{TEXT};font-size:14px;font-weight:600;background:transparent');words.addWidget(title)
        row.note=None;row.title=title
        if hint:
            note=QLabel(hint);note.setWordWrap(True);note.setStyleSheet(f'color:{MUTED};font-size:13px;background:transparent');words.addWidget(note);row.note=note
        words.addStretch();out.addLayout(words,1)
        if control is not None:
            out.addWidget(control,0,Qt.AlignLeft if stack else Qt.AlignRight|Qt.AlignVCenter)
            if isinstance(control,(Moving,QComboBox)) and not control.accessibleName():control.setAccessibleName(name.strip())
        self.box.addWidget(row);return row
