"""The closed notch as it looks now, large, at the top of the Notch page."""
import report
from controls import *

class Shown(Moving):
    """Drawn by the notch itself, only without the decoration of the season. The real one does not notice."""
    def __init__(self,h):
        super().__init__();self.h=h;self.setFixedSize(570,90);self.setFocusPolicy(Qt.NoFocus);self.setCursor(Qt.ArrowCursor)
        self.tick=QTimer(self,interval=1000);self.tick.timeout.connect(self.update)   # For the time and the battery.
    def showEvent(self,e):super().showEvent(e);self.tick.start()
    def hideEvent(self,e):super().hideEvent(e);self.tick.stop()
    def fit(self,width):self.setFixedWidth(width)
    def paintEvent(self,e):
        p=QPainter(self)
        try:
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform);clip=QPainterPath();clip.addRoundedRect(QRectF(self.rect()),13,13);p.setClipPath(clip);p.fillRect(self.rect(),col('#5f7488'))
            i=next((i for i in self.h.windows.values() if i.isVisible()),next(iter(self.h.windows.values()),None))
            if i:self.notch(p,i)
        except Exception as ex:report.caught(ex,'picture of the notch')
        finally:p.end()
    def notch(self,p,i):
        o=self.h.o;w,h=i.wide('Idle');W,H=self.width(),self.height();z=min(1.35*o['scale']/100,(W-60)/w,(H-10)/h);docked=i.docked()
        p.translate((W-w*z)/2,0 if docked else (H-h*z)/2);p.scale(z,z)
        if i.placement()[0] in ('Left','Right'):shape=QPainterPath();shape.addRoundedRect(QRectF(0,0,w,h),min(h/2,o['corner']),min(h/2,o['corner']))
        else:shape=i.outline(w,h)
        i.skin(p,shape,w)
        keep=i.zoom,i.cached,i.stand,dict(i.seen);i.zoom=z
        try:pm=i.snapshot('Idle',(w,h))
        finally:i.zoom,i.cached,i.stand,seen=keep;i.seen.clear();i.seen.update(seen)
        p.drawPixmap(QRectF(0,0,w,h),pm,QRectF(0,0,pm.width(),pm.height()))
