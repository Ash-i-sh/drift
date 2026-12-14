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
animals=['Cat','Hamster','Retriever','Parrot']
names=['Miso','Pip','Biscuit','Kiwi']
foods=['Fish','Seed','Bone','Berry']
toys=['Yarn','Wheel','Ball','Bell']
furs=['Natural','Ginger','Rose','Mint','Lilac','Smoke']
hats=['None','Bow','Crown','Beanie','Sprout','Wizard']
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
        line(2,6,7,10,2,14,2,6);p.drawEllipse(QRectF(7,6,11,8));disk(14,9,.6)
    elif k=='Play':disk(10,10,7.5);line(5,5,14,16);line(3,9,10,17);line(9,3,17,12)
    elif k=='Sound':
        line(2,8,6,8,11,4,11,16,6,12,2,12,2,8);p.drawArc(QRectF(5,4,11,12),-720,1440);p.drawArc(QRectF(1,1,18,18),-720,1440)
    else:label(p,0,-1,20,21,icons.get(k,k),16,color,True,True)
    p.restore()

# Each sprite is drawn on an integer pixel grid. The head and feet animate independently.
outfit=None
def pet(p,cx,base,unit,opt,phase=0,face='',head=False,look=0,walking=False,t=None,side=1):
    kinds=face.split();t=phase/4 if t is None else t;live=bool(phase);t=t if live else 1.4
    p.save()
    p.setRenderHint(QPainter.Antialiasing,False)
    p.translate(round(cx-10*unit),round(base-(13 if head else 22)*unit))
    p.scale(unit,unit)
    kind=animals.index(opt['animal'])
    coat=([['#ffe8c7','#edb984','#ffbecc','#98dfc3','#c4b2f2','#9faabb'],
           ['#e7ab6b','#ed884c','#ffa1b0','#87d8ad','#c59ded','#b5b8c2'],
           ['#f6be6a','#e89958','#ffb1a6','#80c7ac','#c89fe3','#a9a4a7'],
           ['#7adaae','#ffac63','#f4929a','#81e2e4','#b2a5ff','#acbad4']][kind])[opt['fur']]
    shade=QColor(coat).darker(128).name()
    ink='#382738';pink='#ff929d';cream='#fff5e2'
    def b(x,y,w,h,color=coat):p.fillRect(QRectF(x,y,w,h),QColor(color))
    if not head:
        dx=int(math.sin(phase)*2)
        if kind in (0,2):
            b(15,18,5,2,shade);b(18,15,3,4,shade);b(18+dx,13,3,3,coat);b(18+dx,13,3,1,cream)
        b(4,11,12,9,shade);b(3,14,14,5);b(5,12,10,8);b(7,14,6,6,cream)
        for a in [4,12]:
            dy=int(walking and (math.sin(phase)>0)==(a==4))
            b(a,19-dy,4,3,shade);b(a,19-dy,4,2,cream)
        b(5,15,2,3,shade);b(13,15,2,3,shade)
    if live and kinds:mx,my,_=acts.bob(kinds,t);p.translate(mx,my)
    else:p.translate(0,-int(live and math.sin(phase)>0.6 and not head))
    g=acts.gaze(kinds,t) if live else None
    if g is not None:look=g
    shut=acts.closed(kinds,t) if live else bool({'nap','happy','cheer','yawn'}&set(kinds))
    if kind==0:
        for a in (3,13):
            b(a,1,4,5);b(a+1,0,2,2);b(a+1,2,2,3,pink)
    elif kind in (1,2):
        for a in (0,15):
            b(a+1,1,3,6,shade);b(a,2,5,8 if kind==2 else 4,shade);b(a+1,3,3,2,pink if kind==1 else coat)
    else:b(8,0,2,4);b(10,1,3,2,shade)
    b(5,3,10,10,shade);b(3,4,14,8);b(2,6,16,5);b(5,3,10,9)
    if kind==0:
        for a in (8,11):b(a,3,1,2,shade)
    if kind==3:
        b(4,6,12,5,cream);b(8,9,4,2,'#ff9a32');b(9,11,2,1,'#ff9a32')
    else:
        b(6,9,8,3,cream);b(9,9,2,1,ink if kind==2 else '#d76875');b(9,10,2,1,ink)
    for a in (5,13):
        if shut:
            b(a-1,8,3,1,ink)
            if {'happy','music','cheer'}&set(kinds):b(a,7,1,1,ink)
        else:
            b(a+look,7,2,2,ink);b(a+look,7,1,1,'#ffffff')
        b(a-1,9,2,1,pink)
    if acts.glasses(kinds):
        for a in (4,12):b(a,6,4,1,ink);b(a,9,4,1,ink);b(a,7,1,2,ink);b(a+4,7,1,2,ink)
        b(8,7,4,1,ink)
    if opt['scene']=='Gaming' and not {'music','calls'}&set(kinds):
        b(1,6,2,5,'#8092fe');b(17,6,2,5,'#8092fe');b(3,3,14,1,'#8092fe')
    hat=opt['hat']
    if outfit:from kinds import wear;wear(p,outfit,acts.PET)
    if outfit and outfit.get('hat'):pass
    elif opt['scene']=='Christmas' or hat=='Beanie':
        b(6,1,9,3,'#e83e53');b(8,-1,5,3,'#e83e53');b(4,3,12,2,cream);b(12,-2,3,3,cream)
    elif hat=='Crown':
        b(6,1,9,3,'#f2b820')
        for a in (6,10,14):b(a,-1,1,3,'#ffda33')
    elif hat=='Sprout':b(10,-1,1,5,'#56b96d');b(7,-1,3,2,'#a7eb83');b(11,-2,3,2,'#7adc81')
    elif hat=='Bow':b(11,2,3,3,'#ff6386');b(15,2,3,3,'#ff6386');b(14,3,1,1,'#ffd38f')
    elif hat=='Wizard':
        for a in range(6):b(10-a,a-2,1+2*a,1,'#9278fc')
    if kinds:d=acts.Props(p,acts.PET,t,toy=('#ff8fab','#ffc46b','#7fd06a','#7fb4ff')[kind],side=side);d.draw(kinds)
    p.restore()
