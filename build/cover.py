"""Paint the demo covers for the website: original art, no one else's album cover. python build/cover.py"""
import os,math,random;os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QGuiApplication,QImage,QPainter,QColor,QPen,QLinearGradient,QRadialGradient,QPainterPath,QPolygonF
app=QGuiApplication([]);N=1024;r=random.Random(11)

def rgba(c,a):c=QColor(c);c.setAlphaF(max(0,min(1,a)));return c
def glow(p,x,y,s,c,a):
    g=QRadialGradient(x,y,s);g.setColorAt(0,rgba(c,a));g.setColorAt(.35,rgba(c,a*.38));g.setColorAt(1,rgba(c,0));p.setBrush(g);p.setPen(Qt.NoPen);p.drawEllipse(QPointF(x,y),s,s)

def lights():
    """A long exposure of night traffic running into the glow at the end of the road."""
    m=QImage(N,N,QImage.Format_RGB32);p=QPainter(m);p.setRenderHint(QPainter.Antialiasing);hx,hy=560,470
    sky=QLinearGradient(0,0,0,N)
    for k,c in ((0,'#070817'),(.3,'#131a3d'),(.46,'#4a2350'),(.47,'#120d1d'),(1,'#05050c')):sky.setColorAt(k,QColor(c))
    p.fillRect(0,0,N,N,sky)
    # Towers on both sides, lower towards the end of the road.
    for side in (-1,1):
        x=hx+side*36
        while 0<x<N:
            far=abs(x-hx)/560;w=r.uniform(26,50)+far*62;h=r.uniform(60,150)+far*r.uniform(230,400);left=x if side>0 else x-w
            p.fillRect(QRectF(left,hy-h,w,h+6),QColor('#0a0b18').lighter(int(100+50*(1-far))))
            step=9+far*9
            for j in range(int(h/step)):
                for i in range(int(w/step)):
                    if r.random()<.3:p.fillRect(QRectF(left+i*step+3,hy-h+j*step+4,step*.42,step*.42),rgba(r.choice(['#ffd08a','#ff9e63','#8fc4ff','#ffe9c4']),r.uniform(.25,.85)))
            x+=side*(w+r.uniform(2,9))
    p.setCompositionMode(QPainter.CompositionMode_Plus)
    glow(p,hx,hy,560,'#ff7a3c',.34);glow(p,hx,hy,230,'#ffb066',.62)
    def trail(x1,y1,c,w,a,bend):
        path=QPainterPath(QPointF(hx,hy));path.cubicTo(QPointF(hx+(x1-hx)*.10,hy+(y1-hy)*.16+bend),QPointF(hx+(x1-hx)*.42,hy+(y1-hy)*.45+bend*.5),QPointF(x1,y1))
        for wide,k in ((7,.05),(3.2,.12),(1.5,.34),(.6,.9)):
            g=QLinearGradient(hx,hy,x1,y1);g.setColorAt(0,rgba(c,a*k));g.setColorAt(.5,rgba(c,a*k*.85));g.setColorAt(1,rgba(c,a*k*.5))
            p.setPen(QPen(g,w*wide,Qt.SolidLine,Qt.RoundCap));p.setBrush(Qt.NoBrush);p.drawPath(path)
    for _ in range(26):trail(r.uniform(-420,330),N+60,r.choice(['#fff0d2','#ffd99a','#ffc27a']),r.uniform(1.5,6),r.uniform(.25,.75),r.uniform(-8,10))
    for _ in range(26):trail(r.uniform(700,1500),N+60,r.choice(['#ff2d3f','#ff4a35','#e0203a']),r.uniform(1.5,6.5),r.uniform(.3,.85),r.uniform(-8,10))
    for _ in range(7):trail(r.choice([-260,1300])+r.uniform(-60,60),r.uniform(180,420),r.choice(['#5a8cff','#ff9e5e']),r.uniform(1,2.6),r.uniform(.1,.28),r.uniform(-4,4))
    for _ in range(46):
        x=r.uniform(0,N);y=r.uniform(250,700);s=r.uniform(8,34);c=r.choice(['#ffb765','#ff5a48','#7fb0ff','#ffe3b0']);a=r.uniform(.05,.2)
        p.setPen(QPen(rgba(c,a*1.2),1.6));p.setBrush(rgba(c,a));p.drawEllipse(QPointF(x,y),s,s)
    glow(p,hx,hy,120,'#fff3da',1);glow(p,hx,hy,44,'#ffffff',1)
    for ang,ln in ((0,620),(90,250),(38,200),(142,200)):
        p.save();p.translate(hx,hy);p.rotate(ang);g=QLinearGradient(-ln,0,ln,0)
        for k,a in ((0,0),(.5,.75),(1,0)):g.setColorAt(k,rgba('#ffe2b4',a))
        p.setPen(Qt.NoPen);p.setBrush(g);p.drawPolygon(QPolygonF([QPointF(-ln,0),QPointF(0,-3.4),QPointF(ln,0),QPointF(0,3.4)]));p.restore()
    p.setCompositionMode(QPainter.CompositionMode_SourceOver);v=QRadialGradient(hx,hy,900);v.setColorAt(.35,rgba('#05050c',0));v.setColorAt(1,rgba('#05050c',.8));p.fillRect(0,0,N,N,v);p.end();return m

def save(m,n):m.scaled(480,480,Qt.KeepAspectRatio,Qt.SmoothTransformation).save('website/assets/'+n,'JPG',88);print(n)
save(lights(),'cover-lights.jpg')
save(QImage('app/cover.png'),'cover-afterglow.jpg')
d=QImage('website/assets/dusk.jpg');s=int(d.height()*.62);save(d.copy(int(d.width()*.655),int(d.height()*.19),s,s),'cover-train.jpg')
