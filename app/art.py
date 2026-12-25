from PySide6.QtCore import Qt,QPointF,QRectF,QSize
from PySide6.QtGui import QColor,QPen,QPainter,QPainterPath,QFont,QFontMetricsF,QPixmap,QLinearGradient,QBrush,QPolygonF
import math,sys,acts

themes={
'Dark':('#050506','#f7f7fa','#a1a1ab','#85e6ca'),
'Light':('#fafafa','#15151c','#6b6b79','#0072c9'),
'Midnight':('#0c1020','#eff1ff','#97a0c6','#94a6ff'),
'Ocean':('#08232b','#e3fafa','#8fbabd','#44dfce'),
'Sakura':('#fff1f4','#422832','#935b70','#d73968'),
'Forest':('#101d16','#effaf0','#9fbea6','#85df8e'),
'Neon':('#08090a','#eff3ef','#a1a7aa','#c6ff3d'),
'Cat':('#241a20','#fff2e5','#c5a6a7','#ffb296')}
icons={'Media':'▶','Battery':'▰','Shelf':'▤','Timer':'◷','System':'▥','Settings':'⚙','Clipboard':'▣','AI usage':'✧','Alerts':'♢','Back':'‹','Close':'×','Water':'◊','Sound':'◖','Pet':'♥','Feed':'◀','Play':'◉','Light':'☼','Pause':'Ⅱ','Next':'▶','Prev':'◀','Stop':'■'}
def col(hex,alpha=1):
    q=QColor(hex)
    q.setAlphaF(max(0,min(1,alpha)))
    return q
def mix(a,b,t):
    """Blend two colors. t=0 keeps the first."""
    if t<=0:return a
    a,b=QColor(a),QColor(b);t=min(1,t)
    return QColor(*[round(x+(y-x)*t) for x,y in zip((a.red(),a.green(),a.blue()),(b.red(),b.green(),b.blue()))]).name()
def font(size,bold=False):
    f=QFont('Segoe UI' if sys.platform=='win32' else '.AppleSystemUIFont')
    f.setPixelSize(size)
    f.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    return f
def rect(p,x,y,w,h,r,color,line=None):
    p.setPen(QPen(line,1) if line else Qt.NoPen)
    p.setBrush(color)
    p.drawRoundedRect(QRectF(x,y,w,h),r,r)
def label(p,x,y,w,h,s,size,color,bold=False,center=False):
    f=font(size,bold)
    p.setFont(f)
    p.setPen(color)
    t=QFontMetricsF(f).elidedText(str(s).replace('\n',' '),Qt.ElideRight,max(1,w))
    p.drawText(QRectF(x,y,w,h),Qt.AlignCenter if center else Qt.AlignVCenter|Qt.AlignLeft,t)
from functools import lru_cache
from PySide6.QtCore import QByteArray
from PySide6.QtSvg import QSvgRenderer
from symbols import paths
@lru_cache(maxsize=170)
def glyph(k,tint):
    return QSvgRenderer(QByteArray(paths[k].replace('currentColor',tint).encode()))
def icon(p,x,y,k,color,s=18):
    if k in paths:
        glyph(k,color.name()).render(p,QRectF(x-s/2,y-s/2,s,s))
        return
    p.save()
    p.translate(x-s/2,y-s/2)
    p.scale(s/20,s/20)
    p.setPen(QPen(color,1.55,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    def line(*a):p.drawPolyline(QPolygonF([QPointF(*l) for l in zip(a[::2],a[1::2])]))
    def disk(x,y,r):p.drawEllipse(QPointF(x,y),r,r)
    def fill(*a):
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawPolygon(QPolygonF([QPointF(*l) for l in zip(a[::2],a[1::2])]))
    if k=='Timer':
        disk(10,11.5,6.6);line(8,1.6,12,1.6);line(10,8,10,12,13,13);line(15,5,16.5,3.5)
    elif k in ('Media','Next','Prev'):
        if k=='Prev':p.translate(20,0);p.scale(-1,1)
        if k!='Media':line(16,4,16,16)
        fill(5,3,16,10,5,17)
    elif k=='Pause':
        for a in (5,12):rect(p,a,3,3.5,14,1,color)
    elif k=='Stop':rect(p,4,4,12,12,2,color)
    elif k=='Shelf':
        line(2,11,5,4,15,4,18,11,18,16,2,16,2,11,7,11,8,13,12,13,13,11,18,11)
    elif k=='Battery':
        p.drawRoundedRect(QRectF(1,5,15,10),2,2);line(18.5,9,18.5,11);rect(p,3.3,7.3,8,5.4,1,color)
    elif k=='System':
        p.drawRoundedRect(QRectF(2,2,16,16),3,3)
        for a,b in [(6,11),(10,6),(14,9)]:line(a,14,a,b)
    elif k=='Settings':
        disk(10,10,3);disk(10,10,7)
        p.translate(10,10)
        for j in range(8):line(0,7,0,8.5);p.rotate(45)
    elif k=='Water':
        path=QPainterPath(QPointF(10,1))
        path.cubicTo(-10,24,30,24,10,1);p.drawPath(path)
    elif k=='Clipboard':
        p.drawRoundedRect(QRectF(3,2,10,12),2,2)
        rect(p,7,6,10,12,2,QBrush(Qt.NoBrush),color)
    elif k=='Alerts':
        path=QPainterPath(QPointF(3,15));path.cubicTo(6,11,2,3,10,3);path.cubicTo(18,3,14,11,17,15)
        path.closeSubpath();p.drawPath(path);line(9,18,11,18)
    elif k=='AI usage':
        line(9,2,11,8,17,10,11,12,9,18,7,12,1,10,7,8,9,2);line(16,1,16,5);line(14,3,18,3)
    elif k=='Back':line(12,4,6,10,12,16)
    elif k=='Close':line(5,5,15,15);line(5,15,15,5)
    elif k=='Feed':
        disk(10,10,7.5);disk(7,8,.8);disk(12,7,.6);disk(9,13,.7);disk(13,12,.8)
    elif k=='Play':disk(10,10,7.5);line(5,5,14,16);line(3,9,10,17);line(9,3,17,12)
    elif k=='Sound':
        line(2,8,6,8,11,4,11,16,6,12,2,12,2,8);p.drawArc(QRectF(5,4,11,12),-720,1440);p.drawArc(QRectF(1,1,18,18),-720,1440)
    else:label(p,0,-1,20,21,icons.get(k,k),16,color,True,True)
    p.restore()
