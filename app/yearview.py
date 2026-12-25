"""What the year tab is drawn with, and what the notch asks of it: the letters, the coloured cards, the buttons, and every thing that stands on a card.

It is the planner in small: the same cards, kites, carafe, hourglass, balloons and reeds as in planner/web, painted here with QPainter. Words stand on the plain colour of a card
or on the notch itself, never on a thing. A thing is painted once for its size and kept as a picture; only what somebody touches is painted again, by its own small physics.
The pages are in yearpages.py. What they say comes from year.py, trackers.py and the topics of planner.py."""
from art import *
from core import *
from motion import Spring,smooth,soft,settle,clamp,lerp
import random,re,report,skyclock,tasks,trackers,year
from array import array
from collections import OrderedDict,namedtuple
from functools import lru_cache
from PySide6.QtCore import QLineF,QLocale,QTimer
from PySide6.QtGui import QGuiApplication,QImage,QRadialGradient,QTransform
SIZE=W,H=500,284
LEFT,RIGHT,TOP,LOW=16,484,86,274   # Where the pages stand. Above them lie the row of the notch and the names of the pages.
BIG,TEXT,SMALL=20,14,12.5          # The three sizes of letters: what matters, what is said, the rest.
heard=None   # A test puts a list here and gets every text with its place and its color.
mute=False   # A test sets this to see what lies behind the words.
cut=[]       # Words that did not fit, with their place, so the pointer can read them whole.
# Letters
@lru_cache(24)
def face(size,bold=False,head=False):
    """Large names and numbers in Sitka, everything else in Segoe UI, as in the planner."""
    f=QFont();f.setFamilies(['Sitka Display','Sitka','New York','Georgia'] if head else ['Segoe UI Variable','Segoe UI'] if sys.platform=='win32' else ['.AppleSystemUIFont']);screen=QGuiApplication.primaryScreen();f.setPointSizeF(size*72/(screen.logicalDotsPerInch() if screen else 96));f.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    if sys.platform=='win32':
        try:f.setVariableAxis(QFont.Tag('opsz'),27.5 if head else 10.5);f.setVariableAxis(QFont.Tag('wght'),600 if bold else 400);head and f.setFeature(QFont.Tag('lnum'),1)
        except Exception:pass   # Letters of one shape for all sizes do as well.
    return f
@lru_cache(24)
def gauge(size,bold=False,head=False):return QFontMetricsF(face(size,bold,head))
@lru_cache(3000)
def wide(text,size=SMALL,bold=False,head=False):return gauge(size,bold,head).horizontalAdvance(text)
def say(p,x,y,w,h,text,size,color,bold=False,side='left',head=False,whole=''):
    """One line of text in its room. Shortened it leaves its whole self for the tip."""
    m=gauge(size,bold,head);full=str(text);text=full if wide(full,size,bold,head)<=w+.5 else m.elidedText(full,Qt.ElideRight,max(1,w));n=wide(text,size,bold,head);x+=0 if side=='left' else w-n if side=='right' else (w-n)/2
    if text!=full or whole:cut.append((QRectF(x,y,n,h),whole or full))
    if heard is not None:c=QColor(color);c.setAlphaF(c.alphaF()*p.opacity());heard.append((text,QRectF(x,y+(h-m.height())/2,n,m.height()),c))
    if not mute:p.setFont(face(size,bold,head));p.setPen(QColor(color));p.drawText(QPointF(x,y+(h+m.ascent()-m.descent())/2),text)
    return n
@lru_cache(600)
def broken(text,w,size,bold,head,most):
    """The lines of a text, at most so many. The last one takes what is left. A number stays with its unit."""
    out=[];words=[a.replace('\1',' ') for a in re.sub(r'(?<=\d) (?=(?:min|h)\b)','\1',text).split()]
    while words:
        line=words.pop(0)
        while words and (len(out)==most-1 or wide(line+' '+words[0],size,bold,head)<=w):line+=' '+words.pop(0)
        out.append(line)
    return tuple(out)
def flow(p,x,y,w,text,size,color,bold=False,head=False,most=2,step=0,side='left'):
    """Words over several lines. Gives back where they end."""
    step=step or round(size*1.28+.4)
    for line in broken(str(text),w,size,bold,head,most):say(p,x,y,w,step,line,size,color,bold,side,head,str(text) if wide(line,size,bold,head)>w+.5 else '');y+=step
    return y
MONTH=re.compile(r'\b('+'|'.join(a for a in tasks.months if len(a)>4)+r')\b')
def tight(text,size,room):
    """A long date gets the short name of its month, and 11 days in a row loses its days, before anything is cut. Then the name of the day goes: 25 Dec, in 11 days."""
    if wide(text,size)<=room:return text
    text=MONTH.sub(lambda m:m[1][:3],re.sub(r' (days|times) in a row',' in a row',text))
    return text if wide(text,size)<=room else re.sub(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]* (?=\d)','',text)
# Colours
@lru_cache(1200)
def dyed(c,a):q=QColor(c[:7]);q.setAlphaF((int(c[7:],16)/255 if len(c)>7 else 1)*max(0,min(1,a)));return q
def tone(c,a=1.):
    """#rrggbb, or #rrggbbaa as the pages write it, and how much of it."""
    if isinstance(c,QColor):q=QColor(c);q.setAlphaF(q.alphaF()*a);return q
    return dyed(c,round(a,3))
plain_mix=mix
@lru_cache(4000)
def mixed(a,b,k):return plain_mix(a,b,k)
def mix(a,b,k):
    """Between two colours. The same ones are asked for again and again."""
    return mixed(a,b,round(k,3)) if isinstance(a,str) and isinstance(b,str) else plain_mix(a,b,k)
up=lambda c,k:mix(c,'#ffffff',k)
down=lambda c,k:mix(c,'#000000',k)
Pal=namedtuple('Pal','name ink soft main onmain night stops')
CARDS=dict(water=(('#d9f0f1 #93cfda','#0f2c38','#234a57'),('#12444f #0c2d3d','#e8f8fa','#b5dbe2')),sand=(('#fbebc6 #eec787','#3a2708','#5d4215'),('#5a4118 #352409','#fff3da','#ecd3a0')),
    night=(('#161d4a #43377f','#ffffff','#ced2f2'),)*2,blush=(('#fde3d9 #f5bdae','#43201a','#6b3a30'),('#60302c #3b1c24','#ffe9e2','#f0c0b2')),leaf=(('#e6f1d6 #b4d594','#1f3312','#3c5629'),('#30491f #1b2e14','#eef7e2','#c8dfae')),
    mist=(('#eef3f8 #c4d5e6','#1c2d3d','#3f5468'),('#263a50 #152335','#eaf2fa','#b9cde0')),sky=(('#cfe0f5 #9db9e4 #b7b1e0','#14264a','#2f4470'),('#22335f #262d58 #2b2850','#eef2ff','#bfcbee')),lilac=(('#ece3f6 #cdb9e6','#2c1c45','#523d72'),('#3f2c5c #251a3c','#f5eeff','#d4c3ec')),
    wood=(('#f1e2d0 #d3b08c','#38220f','#5f4025'),('#523821 #2f1e10','#fff0e0','#e6c7a6')),air=(('#cfe2f4 #ecf4fa #fbfcfb','#1b2830','#43525c'),('#22335f #1b2742 #172136','#eef2ff','#bfcbee')),
    paper=(('#fdfefc #f1f4f1','#1b2830','#46555f'),('#1f2b42 #172136','#f0f4f7','#b3c0cc')))
GREEN='#1f7a70'
@lru_cache(300)
def pal(name,night):
    """The colours of a card: its ground, its two inks, its main button. A kite colour (#...) makes the card of a habit, dyed more once it flies."""
    dark=night or name=='night'
    if name[0]!='#':ground,ink,soft_=CARDS[name][night];return Pal(name,ink,soft_,*(('#f0f4f7','#16222b') if dark else ('#1b2830','#ffffff')),dark,ground.split())
    c,_,much=name.partition(' ');ink,soft_=('#f3f7fa','#dfe7ee') if night else ('#1b2830','#34434d');k=float(much or 0);paper='#1a253a' if night else '#fbfcfa';low=mix(paper,c,lerp(.20,.52 if not night else .39,k));return Pal(name,ink,soft_,*(('#f0f4f7','#16222b') if night else ('#1b2830','#ffffff')),night,[mix(low,'#ffffff',.05 if night else .16),low])
def light(c):
    q=QColor(c);return sum(a*((v/12.92) if v<=.04045 else ((v+.055)/1.055)**2.4) for a,v in zip((.2126,.7152,.0722),(q.redF(),q.greenF(),q.blueF())))
def contrast(a,b):a,b=sorted((light(a),light(b)));return (b+.05)/(a+.05)
@lru_cache(60)
def legible(c,on,to,least=5.):
    """A quiet ink that still can be read on its ground."""
    k=0.
    while k<1 and contrast(mix(c,to,k),on)<least:k+=.06
    return mix(c,to,min(1,k))
# Pictures that are kept
store=OrderedDict();MOST=420
def made(key,w,h,z,fn):
    """A picture of w by h points, painted once for this screen. On a screen with large pixels it is painted twice as big and made small, so every edge is clean."""
    key=(*key,z);pm=store.get(key)
    if pm is None:
        n=2 if z<1.75 else 1;a,b=math.ceil(w*z-1e-6),math.ceil(h*z-1e-6);im=QImage(a*n,b*n,QImage.Format_ARGB32_Premultiplied);im.fill(Qt.transparent);g=QPainter(im);g.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform);g.scale(z*n,z*n);g.setPen(Qt.NoPen)
        try:fn(g)
        finally:g.end()
        pm=store[key]=QPixmap.fromImage(im.scaled(a,b,Qt.IgnoreAspectRatio,Qt.SmoothTransformation) if n>1 else im)
        while len(store)>MOST:store.popitem(False)
    else:store.move_to_end(key)
    return pm
def lay(p,pm,x,y):
    """A kept picture with its corner here, on whole pixels of the screen, so it stays as sharp as it was made."""
    at=p.deviceTransform().map(QPointF(x,y));p.save();p.resetTransform();base=p.deviceTransform();pm.setDevicePixelRatio(base.m11());p.drawPixmap(base.inverted()[0].map(QPointF(round(at.x()),round(at.y()))),pm);p.restore()
def turned(p,pm,z,x,y,angle=0.,sx=1.,sy=1.,ax=.5,ay=.5):
    """A kept picture turned and stretched around a point of its own."""
    p.save();p.setRenderHint(QPainter.Antialiasing,False);p.translate(x,y)   # Its edges are clear anyway, and so it takes half the time.
    if angle:p.rotate(angle)
    if sx!=1 or sy!=1:p.scale(sx,sy)
    w,h=pm.width()/z,pm.height()/z;pm.setDevicePixelRatio(1);p.drawPixmap(QRectF(-w*ax,-h*ay,w,h),pm,QRectF(pm.rect()));p.restore()
# Shapes
@lru_cache(300)
def way(d):
    """A shape as the pages write it: M L H V Q C Z, always counted from the corner."""
    q=QPainterPath();do='';n=[]
    for a in re.findall(r'[A-Z]|-?\d*\.?\d+',d)+['']:
        if a and not a.isalpha():
            n.append(float(a));need={'M':2,'L':2,'H':1,'V':1,'Q':4,'C':6}[do]
            if len(n)<need:continue
            if do=='M':q.moveTo(*n);do='L'
            elif do=='L':q.lineTo(*n)
            elif do=='H':q.lineTo(n[0],q.currentPosition().y())
            elif do=='V':q.lineTo(q.currentPosition().x(),n[0])
            elif do=='Q':q.quadTo(*n)
            else:q.cubicTo(*n)
            n=[]
        elif a=='Z':q.closeSubpath()
        else:do=a
    return q
def lin(x0,y0,x1,y1,*c):
    """Colours along a line: evenly, or each with its place."""
    g=QLinearGradient(x0,y0,x1,y1)
    for n,a in enumerate(c):at,b=a if isinstance(a,tuple) else (n/max(1,len(c)-1),a);g.setColorAt(at,tone(b))
    return QBrush(g)
def glow(x,y,r,*c,fx=0.,fy=0.):
    """Colours from a middle outwards. fx, fy: where the light falls on it."""
    g=QRadialGradient(QPointF(x,y),r,QPointF(x+fx*r,y+fy*r))
    for n,a in enumerate(c):at,b=a if isinstance(a,tuple) else (n/max(1,len(c)-1),a);g.setColorAt(at,tone(b))
    return QBrush(g)
def fill(g,path,brush):g.fillPath(path if isinstance(path,QPainterPath) else way(path),brush if isinstance(brush,QBrush) else QBrush(tone(brush)))
def line(g,path,color,w=1.):
    p=QPen(color,w) if isinstance(color,QBrush) else QPen(tone(color),w);p.setCapStyle(Qt.RoundCap);p.setJoinStyle(Qt.RoundJoin);g.strokePath(path if isinstance(path,QPainterPath) else way(path),p)
def oval(g,x,y,rx,ry,brush):g.setPen(Qt.NoPen);g.setBrush(brush if isinstance(brush,QBrush) else tone(brush));g.drawEllipse(QPointF(x,y),rx,ry)
def box(g,x,y,w,h,r,brush):g.setPen(Qt.NoPen);g.setBrush(brush if isinstance(brush,QBrush) else tone(brush));g.drawRoundedRect(QRectF(x,y,w,h),r,r)
def shade(g,x,y,rx,ry,c='#14222c',o=.34):
    """The soft shadow under a thing."""
    g.save();g.translate(x,y);g.scale(1,ry/rx);oval(g,0,0,rx,rx,glow(0,0,rx,(0,tone(c,o)),(.55,tone(c,o*.42)),(1,tone(c,0))));g.restore()
def table(*pts):
    """A soft curve through points."""
    def at(v):
        v=clamp(v);n=1
        while n<len(pts)-1 and v>pts[n][0]:n+=1
        p,a,b,q=pts[max(0,n-2)],pts[n-1],pts[n],pts[min(len(pts)-1,n+1)];t=(v-a[0])/((b[0]-a[0]) or 1);return .5*(2*a[1]+(b[1]-p[1])*t+(2*p[1]-5*a[1]+4*b[1]-q[1])*t*t+(3*a[1]-p[1]-3*b[1]+q[1])*t*t*t)
    return at
def vessel(cx,base,tall,half,n=44,a=0.,b=1.):
    """The outline of something turned on a wheel."""
    q=QPainterPath(QPointF(cx-half(a),base-a*tall));[q.lineTo(cx-half(lerp(a,b,j/n)),base-lerp(a,b,j/n)*tall) for j in range(1,n+1)];[q.lineTo(cx+half(lerp(b,a,j/n)),base-lerp(b,a,j/n)*tall) for j in range(n+1)];q.closeSubpath();return q
# The things. Each stands in a box of 100 by 100 with its foot at 92, in light from the upper left.
KITES=(('#e8553f','#ffd9a0','diamond'),('#f2ab27','#fff1c9','delta'),('#1c9a8e','#c9f0e2','rokkaku'),('#3f7fd0','#d8e9ff','diamond'),('#8a57b8','#f0ddff','delta'),('#5d9e3a','#e8f6c8','drop'),('#e2759b','#ffe3ec','rokkaku'),('#24507c','#ffc65c','drop'))
SAILS=dict(diamond=('M22 2 38 18 22 42 6 18Z','M22 2 38 18H22ZM22 18V42L6 18Z','M22 2V42M6 18H38'),delta=('M22 3 42 36Q32 31 22 36 12 31 2 36Z','M22 3 32 33Q27 32 22 36 17 32 12 33Z','M22 3V36M22 3 2 36M22 3 42 36'),
    rokkaku=('M22 2 38 11V31L22 40 6 31V11Z','M6 16H38V26H6Z','M22 2V40M6 11H38M6 31H38'),drop=('M22 2C34 8 38 16 34 26L22 42 10 26C6 16 10 8 22 2Z','M8.6 14H35.4Q36 19 34.6 24H9.4Q8 19 8.6 14Z','M22 2V42M8.6 14H35.4'))
def sail(g,n):
    """The cloth of a kite in a box of 44 by 44: bent over its spine, so one half looks to the light and the other away."""
    a,b,shape=KITES[n%8];body,second,bones=(way(d) for d in SAILS[shape]);fill(g,body,lin(4,2,38,42,up(a,.24),a,down(a,.16)));fill(g,second,lin(4,2,38,42,up(b,.5),b,down(b,.14)));half=QPainterPath();half.addRect(22,0,30,50);away=body.intersected(half);fill(g,away,lin(22,0,42,0,'#00000030','#00000008'));fill(g,body.subtracted(half),lin(2,0,22,0,'#ffffff00','#ffffff3a'))
    line(g,body,tone(down(a,.42),.55),.9);line(g,bones,tone(down(a,.5),.55),.9)
def unsewn(g,size,c):
    """A kite nobody has yet: the lines along which it will be cut."""
    k=size/44;g.translate(4+22*k,4+22*k);g.rotate(7);g.scale(k,k);g.translate(-22,-22);p=QPen(tone(c,.9),1.5/k);p.setDashPattern([2.6,2.2]);p.setCapStyle(Qt.RoundCap);p.setJoinStyle(Qt.RoundJoin);fill(g,way(SAILS['diamond'][0]),tone(c,.07));g.strokePath(way(SAILS['diamond'][0]),p);p.setColor(tone(c,.45));g.strokePath(way(SAILS['diamond'][2]),p)
def kite(n,s,z):return made(('kite',n%8,s),s,s,z,lambda g:(g.scale(s/44,s/44),sail(g,n)))
SPINE=dict(diamond=19.4,delta=13.2,rokkaku=17.4,drop=19.4)   # How far below its middle the tail is tied.
def tail(p,x,y,s,n,wave,lean=0.,long=1.,flat=0.):
    """The tail of a kite with its three bows. wave: where it is in its swing, lean: how far the wind blows it to the side, flat: how much it streams beside the kite instead of below it."""
    a,b,_=KITES[n%8];pts=[]
    for j in range(13):
        t=j/12;w=math.sin(wave-j*.72);X=lean*t**1.4*26+w*(1.2+3.8*t);Y=long*(23.4*t-abs(lean)*t*t*7);pts.append((x+s*lerp(X,38*t**1.3,flat),y+s*lerp(Y,5.5*(1-(1-t)**2.4)+w*(.3+3.1*t),flat)))
    q=QPainterPath(QPointF(*pts[0]))
    for (u,v),(c,d) in zip(pts[1:],pts[2:]):q.quadTo(u,v,(u+c)/2,(v+d)/2)
    q.lineTo(*pts[-1]);line(p,q,a,1.5*s)
    for j in (4,8,11):
        u,v=pts[j];c,d=pts[j+1];t=math.atan2(d-v,c-u);r=max(3.1*s,2.9)
        for w in (.5,2.64):p.setBrush(tone(b if j==8 else a));p.setPen(QPen(tone(down(a,.35),.5),.4*s));p.drawPolygon([QPointF(u,v),QPointF(u+r*math.cos(t+w),v+r*math.sin(t+w)),QPointF(u+r*math.cos(t-w if w<1 else t-w),v+r*math.sin(t-w if w<1 else t-w))])
flask=table((0,.60),(.05,.70),(.27,.92),(.46,.80),(.66,.43),(.80,.36),(.93,.42),(1,.50))
def lemon(g,n):
    """A slice of lemon in a box of 40."""
    g.translate(20,20);oval(g,0,0,18,18,'#f2c230');oval(g,0,0,15.9,15.9,'#fff6cf')
    for j in range(8):g.save();g.rotate(j*45);fill(g,'M0 -1.3Q6.5 -11.2 3.8 -14 0 -15.5 -3.8 -14 -6.5 -11.2 0 -1.3Z',lin(0,0,0,-14,'#fff0a0','#f6cf3e'));g.restore()
def mint(g):g.translate(20,20);q=way('M-18 0 -12 -4.6 -9 -6.4 -6 -7.6 0 -9.6 6 -7.6 9 -6 12 -4.6 18 0 12 4.6 9 6 6 7.6 0 9.6 -6 7.6 -9 6.4 -12 4.6Z');fill(g,q,lin(0,-9,0,9,'#6fbf5b','#2d7d45'));line(g,'M-16 0H16','#cdeeb0a0',1.3)
def flask_back(g,s):R=.4*s;cx,base=.52*s,1.06*s;shade(g,cx,base+.02*s,R*1.3,R*.2,'#0b4a5c',.34);fill(g,vessel(cx,base,s,lambda q:flask(q)*R),'#ffffff34')
def flask_front(g,s):
    """The glass itself: thick at the foot, bright where the window is mirrored."""
    R=.4*s;cx,base=.52*s,1.06*s;half=lambda q:flask(q)*R;w=max(1.,.0088*s+.35);line(g,vessel(cx,base,s,half),lin(cx-R,0,cx+R,0,(0,'#ffffffe8'),(.18,'#ffffff80'),(.6,'#2b7f9650'),(1,'#ffffffd0')),w);oval(g,cx,base-R*.035,half(0)*.94,R*.05,'#ffffff66');q=QPainterPath(QPointF(cx-half(.12)*.86,base-.12*s))
    for n in range(1,21):v=lerp(.12,.58,n/20);q.lineTo(cx-half(v)*.86,base-v*s)
    for n in range(20,-1,-1):v=lerp(.12,.58,n/20);q.lineTo(cx-half(v)*(.86-.13*math.sin(math.pi*n/20)),base-v*s)
    fill(g,q,'#ffffff9e');q=QPainterPath(QPointF(cx+half(.2)*.83,base-.2*s));[q.lineTo(cx+half(v)*.83,base-v*s) for v in (.24,.28,.32,.36,.4)];line(g,q,'#ffffff8c',w*1.2);g.setBrush(Qt.NoBrush);g.setPen(QPen(tone('#ffffffe6'),w*1.2));g.drawEllipse(QPointF(cx,base-s),half(1),half(1)*.16);g.setPen(QPen(tone('#2b7f9655'),w*.5));g.drawEllipse(QPointF(cx,base-s+w*.6),half(1)*.94,half(1)*.13)
class Carafe:
    """Water in a carafe. It rises when a glass is written down, sloshes, and comes to rest."""
    N=20
    def __init__(s,level=0.):s.level=s.to=clamp(level);s.y=[0.]*s.N;s.v=[0.]*s.N;s.pour=0.;s.t=0.;s.bits=[['l',-.34,.3,.4],['l',.3,2.1,-.3],['m',.02,.8,.2],['m',.6,3.9,.1]];s.rnd=random.Random(7)
    def set(s,level,live=True):
        level=clamp(level)
        if level==s.to:return
        if live and level>s.to:s.pour=min(1.3,s.pour+.95)
        elif live:s.v=[a+(n/(s.N-1)-.5)*2.4 for n,a in enumerate(s.v)]
        s.to=level
        if not live:s.level=level
    @property
    def quiet(s):return s.pour<=0 and abs(s.level-s.to)<.002 and max(map(abs,s.y))<.012 and max(map(abs,s.v))<.12
    def push(s,d):s.v=[a+d*(n/(s.N-1)-.5)*5 for n,a in enumerate(s.v)]
    def step(s,dt):
        N,y,v=s.N,s.y,s.v;s.t+=dt;s.pour=max(0,s.pour-dt);s.level+=(s.to-s.level)*(1-math.exp(-dt*(1.9 if s.pour else 2.6)))
        if s.pour>.08:
            for n in range(N):d=(n/(N-1)-.52)*9;v[n]+=(math.exp(-d*d)*(-34-14*math.sin(s.t*31))+3*(s.rnd.random()-.5)*4)*dt*1.9
        for _ in range(2):
            for n in range(N):v[n]+=((y[max(0,n-1)]+y[min(N-1,n+1)]-2*y[n])*30-y[n]*16)*dt/2
            for n in range(N):v[n]*=math.exp(-dt*(.4 if s.pour else 1.1));y[n]+=v[n]*dt/2
            m=sum(y)/N;y[:]=[clamp(a-m,-.7,.7) for a in y]
        for a in s.bits:
            n=int(clamp((a[1]*.5+.5)*(N-1),1,N-2));a[2]+=(a[3]*.16+v[n]*.3)*dt;a[1]=clamp(a[1]-(y[n+1]-y[n-1])*dt*.5,-.74,.74)
        if s.quiet:s.level=s.to;s.y=[0.]*N;s.v=[0.]*N
    def paint(s,p,z,cx,base,tall):
        """base: where it stands. tall: from the foot to the rim."""
        R=.4*tall;half=lambda q:flask(q)*R-R*.045;fl=.07+s.level*.60;top=base-fl*tall;rx=half(fl);ry=rx*.17;sy=tall*.075;N=s.N;y=s.y;w,h=1.04*tall,1.12*tall;lay(p,made(('flask',tall),w,1.2*tall,z,lambda g:flask_back(g,tall)),cx-.52*tall,base-1.06*tall)
        def wave(u):n=clamp((u*.5+.5)*(N-1),0,N-1.001);i=int(n);return -lerp(y[i],y[i+1],n-i)*sy
        U=[n/14-1 for n in range(29)];W_=[top+wave(u) for u in U];arc=[math.sqrt(max(0,1-u*u)) for u in U];ql,qr=(base-W_[0])/tall,(base-W_[-1])/tall;rl,rr=half(ql),half(qr);X=[cx+u*(rl if u<0 else rr) for u in U];foot=base-R*.045
        q=QPainterPath(QPointF(X[0],W_[0]));[q.lineTo(cx-half(ql*(1-n/12)),base-ql*(1-n/12)*tall) for n in range(1,12)];q.lineTo(cx-half(0),foot);q.quadTo(cx,foot+R*.05,cx+half(0),foot);[q.lineTo(cx+half(qr*n/12),base-qr*n/12*tall) for n in range(1,13)];[q.lineTo(X[n],W_[n]+ry*arc[n]) for n in range(28,-1,-1)];q.closeSubpath()
        fill(p,q,lin(0,top,0,base,'#5cc0d6ee','#2f9dbdf2','#1a7fa6f6'));fill(p,q,lin(cx-rx*1.1,0,cx+rx*1.1,0,(0,'#ffffff4c'),(.22,'#ffffff12'),(.6,'#ffffff00'),(1,'#06425c55')))
        if s.pour>.1:   # Air that the stream takes down with it.
            for n in range(9):a=(s.t*1.5+n*.37)%1;oval(p,cx+R*(.05+.32*math.sin(n*2.4+s.t*3)),top+ry+(1-a)*fl*tall*.62,.010*tall,.010*tall,tone('#ffffff',.6*a))
        q=QPainterPath(QPointF(X[0],W_[0]));[q.lineTo(X[n],W_[n]-ry*arc[n]+(W_[n]-top)*-.2) for n in range(1,29)];[q.lineTo(X[n],W_[n]+ry*arc[n]) for n in range(28,-1,-1)];q.closeSubpath();fill(p,q,lin(cx-rx,0,cx+rx,0,(0,'#8bd9e6'),(.45,'#cff5f8'),(1,'#73cbdd')))
        for n,(kind,u,a,_) in enumerate(s.bits):
            r=(.205 if kind=='l' else .15)*R;pm=made((kind,round(r,1)),2.3*r,2.3*r,z*1.5,lambda g,kind=kind,r=r:(g.scale(2.3*r/40,2.3*r/40),lemon(g,n) if kind=='l' else mint(g)));p.save();p.translate(cx+u*rx*.92,top+wave(u)+(.24,-.18,.42,-.05)[n]*ry);p.scale(1,.42);p.rotate(math.degrees(a));pm.setDevicePixelRatio(1);p.drawPixmap(QRectF(-1.15*r,-1.15*r,2.3*r,2.3*r),pm,QRectF(pm.rect()));p.restore()
        if s.pour>.02:
            k,e=clamp((1.25-s.pour)*5),clamp(s.pour*6);ww=R*.075*e;x=cx+R*.05;y0=base-tall*1.12;y1=lerp(y0,top+ry*.4,k);q=QPainterPath(QPointF(x-ww,y0));[q.lineTo(x-ww*(1+.25*math.sin(s.t*22+n*2)),lerp(y0,y1,n/9)) for n in range(1,10)];[q.lineTo(x+ww*(1+.25*math.sin(s.t*19+n*2.4)),lerp(y0,y1,n/9)) for n in range(9,-1,-1)];fill(p,q,lin(x-ww,0,x+ww,0,'#ffffffd0','#bfe9f2d8','#e9fbffd0'));shade(p,x,top+ry*.4,R*.30*e+.1,R*.07*e+.1,'#ffffff',.85)
        lay(p,made(('flaskfront',tall),w,h,z,lambda g:flask_front(g,tall)),cx-.52*tall,base-1.06*tall)
@lru_cache(1)
def sand():
    """The grains of an hourglass, as a cloth that repeats."""
    r=random.Random(3);im=QImage(64,64,QImage.Format_RGB32);im.fill(QColor('#dd9a3c'));g=QPainter(im)
    for _ in range(1500):k=r.random();g.fillRect(int(r.random()*64),int(r.random()*64),1,1,QColor('#f3c471' if k<.4 else '#c9812b' if k<.72 else '#ffdf9d' if k<.9 else '#9c5c1d'))
    g.end();return im
def hourglass(g,left=1.,run=False):
    """left: how much sand is still above."""
    L=39.;R=22.6;neck=R*.075;half=lambda q:neck+(R-neck)*math.pow(smooth((abs(q)-.03)/.72),.82)*(1-.10*((abs(q)-.9)/.1)**2 if abs(q)>.9 else 1);shade(g,50,93,R*1.6,R*.22,'#6b4410',.36);g.save();g.translate(50,48)
    for x in (-R*1.12,R*1.12):
        b=lin(x-1.7,0,x+1.7,0,(0,'#5d3214'),(.35,'#c98549'),(1,'#532c10'));box(g,x-R*.06,-L-1,R*.12,2*L+2,1,b)
        for y in (-L*.62,0,L*.62):oval(g,x,y,R*.1,R*.065,b)
    bulb=QPainterPath(QPointF(-half(-1),-L));[bulb.lineTo(-half(n/30-1),(n/30-1)*L) for n in range(61)];[bulb.lineTo(half(n/30-1),(n/30-1)*L) for n in range(60,-1,-1)];bulb.closeSubpath();fill(g,bulb,lin(-R,0,R,0,(0,'#ffffff8c'),(.3,'#ffffff2e'),(.75,'#ffffff26'),(1,'#ffffff7a')))
    b=QBrush(sand());b.setTransform(QTransform.fromScale(.42,.42));low=1-left;y0=-L*(.10+.74*left**.62);dip=R*(.20 if run else .06)*clamp(left*6)
    if left>.003:q=way(f'M{-R*1.1:.2f} 0L{-R*1.1:.2f} {y0-R*.03:.2f}C{-R*.5:.2f} {y0-R*.02:.2f} {-R*.2:.2f} {y0:.2f} 0 {y0+dip:.2f}C{R*.2:.2f} {y0:.2f} {R*.5:.2f} {y0-R*.02:.2f} {R*1.1:.2f} {y0-R*.03:.2f}L{R*1.1:.2f} 0Z').intersected(bulb);fill(g,q,b);fill(g,q,lin(-R,0,R,0,(0,'#7a430f66'),(.4,'#fff0c433'),(1,'#7a430f8c')))
    peak=L*(.985-.66*low**.72);edge=min(L*.99,peak+R*.62*clamp(low*4+.15))
    if low>.003:q=way(f'M{-R*1.1:.2f} {L*1.05:.2f}L{-R*1.1:.2f} {edge+R*.08:.2f}Q{-R*.5:.2f} {lerp(peak,edge,.62):.2f} {-R*.07:.2f} {peak+R*.015:.2f}Q0 {peak-R*.02:.2f} {R*.07:.2f} {peak+R*.015:.2f}Q{R*.5:.2f} {lerp(peak,edge,.62):.2f} {R*1.1:.2f} {edge+R*.08:.2f}L{R*1.1:.2f} {L*1.05:.2f}Z').intersected(bulb);fill(g,q,b);fill(g,q,lin(-R*.9,peak,R*.9,L,'#fff0c455','#b56d1f22','#6b390c99'))
    if run and left>0:g.fillRect(QRectF(-neck*.3,-neck,neck*.6,peak+neck),tone('#e8ab50'))
    line(g,bulb,'#ffffffd9',1.1)
    for d in (-1,1):q=QPainterPath();[(q.lineTo if n else q.moveTo)(-half(d*lerp(.28,.86,n/16))*.80,d*lerp(.28,.86,n/16)*L) for n in range(17)];line(g,q,'#ffffffbf',R*.075)
    for d in (-1,1):y=d*(L+R*.06);box(g,-R*1.32,y-R*.1,R*2.64,R*.2,R*.09,lin(-R*1.3,0,R*1.3,0,(0,'#6a3a17'),(.28,'#d8975a'),(.5,'#b06e36'),(1,'#542c10')));box(g,-R*1.26,y-R*.085,R*2.52,R*.04,.4,'#ffe2b84d')
    g.restore()
def clockwork(g,mins=0):
    """A small alarm clock with two brass bells. Its hands stand at the time that is meant."""
    shade(g,50,93,32,5);brass=lambda x,r:lin(x-r,0,x+r,0,(0,'#8a5a1c'),(.3,'#ffe6a6'),(.6,'#d9a441'),(1,'#7a4a14'));line(g,'M30 80 24 91M70 80 76 91',lin(20,0,80,0,'#c98f35','#ffe6a6','#8a5a1c'),4.4);line(g,'M38 13Q50 2 62 13',lin(38,0,62,0,'#d9a441','#8a5a1c'),2.6)
    for x,a in ((30,-34),(70,34)):g.save();g.translate(x,20);g.rotate(a);fill(g,'M-13 4C-13 -9 13 -9 13 4Q0 7.5 -13 4Z',brass(0,13));fill(g,'M-13 4Q0 7.5 13 4 0 1 -13 4Z','#5a340c88');oval(g,0,-7.4,2.2,2.2,'#f3cf7c');g.restore()
    oval(g,50,53,36,36,lin(22,22,78,86,'#8fd0cb','#2f8a8a','#164a50'));oval(g,50,53,32.6,32.6,lin(22,22,78,86,'#164a50','#2f8a8a','#7cc6c1'));oval(g,50,53,30.6,30.6,glow(44,44,40,'#fffef8','#fbf6e8','#e6dcc4'))
    for n in range(12):line(g,ray(50,53,25.2 if n%3 else 23.6,27.8,n*math.tau/12),'#33454f',1.5 if n%3 else 2.5)
    for a,r,w,c in ((mins%720/720*math.tau,15,3.6,'#1b2830'),(mins%60/60*math.tau,23,2.6,'#1b2830')):line(g,ray(51,54.4,-3,r,a),'#00000026',w);line(g,ray(50,53,-3,r,a),c,w)
    oval(g,50,53,3.2,3.2,glow(49,52,4,'#ffe6a6','#b97f28'));q=QPainterPath();q.arcMoveTo(QRectF(15.8,18.8,68.4,68.4),165);q.arcTo(QRectF(15.8,18.8,68.4,68.4),165,-62);line(g,q,'#ffffffb0',1.5);oval(g,38,40,9,6,glow(38,40,9,'#ffffffb0','#ffffff00'))
def ray(x,y,a,b,t):
    """A stroke from a to b away from a middle, t from the top clockwise."""
    q=QPainterPath(QPointF(x+a*math.sin(t),y-a*math.cos(t)));q.lineTo(x+b*math.sin(t),y-b*math.cos(t));return q
def crescent(g,x,y,r):
    a=QPainterPath();a.addEllipse(QPointF(x,y),r,r);b=QPainterPath();b.addEllipse(QPointF(x+r*.62,y-r*.12),r*.87,r*.87);q=a.subtracted(b);fill(g,q,lin(x-r,y-r,x+r*.6,y+r,'#fffbe6','#f2cf74'));line(g,q,'#ffffff70',r*.03)
    for u,v,s in ((-.62,-.1,.13),(-.46,.42,.09),(-.3,-.62,.08)):oval(g,x+u*r,y+v*r,s*r,s*r,'#d9aa4a55')
def moon(g):oval(g,50,50,50,50,glow(50,50,50,(0,'#ffe39c66'),(.5,'#ffe39c2b'),(1,'#ffe39c00')));crescent(g,49,50,31)
def star(g,x=50,y=50,r=40,c1='#e7e3ff',c2='#a9a2ea'):
    """A folded paper star: ten small faces, every second one in the light."""
    for j in range(10):a,b=-math.pi/2+j*math.tau/10,-math.pi/2+(j+1)*math.tau/10;ra,rb=(r*.46,r) if j%2 else (r,r*.46);q=QPainterPath(QPointF(x,y));q.lineTo(x+ra*math.cos(a),y+ra*math.sin(a));q.lineTo(x+rb*math.cos(b),y+rb*math.sin(b));q.closeSubpath();fill(g,q,c1 if j%2==0 else c2)
def sun(g):
    oval(g,50,50,50,50,glow(50,50,50,(0,'#fff3c4e0'),(.5,'#ffe08a70'),(1,'#ffd97000')))
    for n in range(16):a=n*math.tau/16;r=49 if n%2 else 42;q=QPainterPath(QPointF(50+26*math.cos(a-.13),50+26*math.sin(a-.13)));q.lineTo(50+r*math.cos(a),50+r*math.sin(a));q.lineTo(50+26*math.cos(a+.13),50+26*math.sin(a+.13));q.closeSubpath();fill(g,q,glow(50,50,r,(0,'#ffd257'),(.62,'#ffd257e0'),(1,'#ffe08a00')))
    oval(g,50,50,28,28,glow(50,50,34,'#fffbe2','#ffe082','#f3ac35',fx=-.3,fy=-.36));oval(g,41,38,7,4.4,'#ffffff80')
def cloud(g,kind='rain'):
    if kind=='sun':g.save();g.translate(24,-8);g.scale(.72,.72);sun(g);g.restore()
    q=QPainterPath();q.setFillRule(Qt.WindingFill)
    for x,y,r in ((29,52,15),(47,41,20),(68,48,16.5),(79,56,11.5),(20,58,10)):q.addEllipse(QPointF(x,y),r,r)
    q.addRoundedRect(QRectF(11,50,79,18.5),9.2,9.2);q=q.simplified();fill(g,q,lin(30,20,58,72,'#ffffff','#f0f5fa','#b7c9da'));g.save();g.setClipPath(q);shade(g,56,74,46,15,'#6f8ba6',.5);oval(g,41,33,15,9,glow(41,33,15,'#ffffffd0','#ffffff00'));g.restore()
    if kind=='snow':
        for x,y,r in ((28,82,5.4),(50,88,6.4),(72,81,5.2)):[line(g,ray(x,y,-r,r,j*math.pi/3),'#ffffff',1.5) for j in range(3)];oval(g,x,y,1.4,1.4,'#cfe2f2')
    elif kind=='rain':
        for x,y,s in ((28,80,1),(46,86,1.15),(64,80,1),(80,85,.8)):g.save();g.translate(x,y);g.scale(s,s);fill(g,'M0 -8C4 -2 5 0 5 3 5 9 -5 9 -5 3 -5 0 -4 -2 0 -8Z',lin(-4,-6,4,8,'#a9dcf2','#3f9ed0','#1f6f9f'));oval(g,-1.8,2.6,1.1,2,'#ffffffc0');g.restore()
def gift(g):
    shade(g,52,92,40,6);fill(g,'M16 46H84V88Q84 92 80 92H20Q16 92 16 88Z',lin(16,46,84,92,'#f08a72','#dd5f4b','#a83f35'));fill(g,'M16 46H84V52H16Z','#00000022');box(g,11,34,78,15,3.5,lin(11,34,89,49,'#ffab93','#e8705c','#b94a3e'));box(g,11.6,34.6,76.8,3,1.5,'#ffffff45')
    fill(g,'M43 34H57V92H43Z',lin(43,0,57,0,'#fff6e2','#ffe3ad','#d8ac62'));fill(g,'M43 49H57V53H43Z','#7a4a1a33')
    for d in (1,-1):g.save();g.translate(50,33);g.scale(d,1);fill(g,'M0 0C8 -22 34 -30 36 -14 37 -3 14 2 0 0Z',lin(4,-24,30,0,'#fffaf0','#ffdf9f','#d9a95c'));fill(g,'M4 -3C12 -15 26 -20 28 -12 28 -6 14 -3 4 -3Z','#a8702b70');fill(g,'M0 0 22 14 13 17 11 22Z',lin(0,0,20,20,'#ffe9bd','#d9a95c'));g.restore()
    oval(g,50,32,6.4,5.6,glow(48,30,8,'#fffaf0','#e9bd70'))
def flame(g,x,y,s):oval(g,x,y-5*s,17*s,17*s,glow(x,y-5*s,17*s,'#ffd98a90','#ffc65c00'));g.save();g.translate(x,y);g.scale(s,s);fill(g,'M0 0C-6 -3 -5 -9 0 -18 5 -9 6 -3 0 0Z',lin(0,-18,0,0,'#fff2b8','#ffb43c','#f0782a'));fill(g,'M0 -1C-3 -3 -2.4 -6 0 -10 2.4 -6 3 -3 0 -1Z','#fffbe6');g.restore()
def dandelion(g,open_=.75,night=0):
    """Rest: a dandelion whose seeds stand in the light."""
    R=34.;cx,cy=50,42;N=130;L=R*(.66+.36*open_);spread=.80+.20*open_;oval(g,cx,cy,R*1.5,R*1.5,glow(cx,cy,R*1.5,(0,tone('#ffffff',.20 if night else .6)),(.55,tone('#ffffff',.09 if night else .26)),(1,'#ffffff00')));g.save();g.setClipRect(QRectF(0,0,100,100));line(g,'M54 102C57 84 48 70 50 44',lin(46,0,56,0,'#8fbf85','#5a8a55'),2.4);g.restore();rows={}
    for n in range(N):zz=1-2*(n+.5)/N;rows.setdefault(int((zz+1)*3),[]).append((zz,n*2.39996))
    for k in sorted(rows):
        q=QPainterPath();f=.34+.66*(k/5)
        for zz,a in rows[k]:
            s=math.sqrt(1-zz*zz);ax,ay=math.cos(a)*s*spread,math.sin(a)*s*spread;x,y=cx+ax*L,cy+ay*L;d=math.atan2(ay,ax);q.moveTo(cx+ax*R*.09,cy+ay*R*.09);q.lineTo(x,y);r=R*.16*(.6+.4*open_);fs=.35+.65*s
            for m in range(-3,4):e=d+m*.36;q.moveTo(x,y);q.lineTo(x+math.cos(e)*r*fs+(1-fs)*math.cos(m*.9)*r*.8,y+math.sin(e)*r*fs+(1-fs)*math.sin(m*.9)*r*.8)
        line(g,q,tone('#d6e2ff' if night else '#ffffff',(.5 if night else .85)*f),.42)
    oval(g,cx,cy,R*.115,R*.115,glow(cx-1,cy-1,R*.12,'#c99a62','#7a5632'))
def notebook(g,c='#7a4a86'):
    """The journal: a cloth cover, the pages, a rubber band and a ribbon."""
    shade(g,54,92,38,6);line(g,'M58 86 57 98 60 95 63 98 62 86','#d9604f',2);box(g,24,12,58,78,4,lin(24,0,82,0,down(c,.5),down(c,.3)));box(g,26,13.5,54,75,2.5,lin(26,0,80,0,'#fffdf5','#efe7d4'));[line(g,f'M79.{n} 15V87','#c9bda0',.3) for n in (0,4,8)];box(g,19,9,60,79,5,lin(19,9,79,88,up(c,.28),c,down(c,.24)));box(g,19,9,9,79,4,lin(19,0,28,0,down(c,.12),down(c,.34)));line(g,'M28.6 10V87','#00000038',.8);line(g,'M20.5 12Q20.5 10.4 23 10.4H76','#ffffff50',.9);box(g,68,8.6,4,79.8,.6,lin(68,0,72,0,'#2c2030','#57445c','#1d141f'));box(g,36,24,25,14,2,lin(36,24,61,38,'#fffaf0','#ecdfc4'))
def pad(g):
    """Something to write down."""
    shade(g,50,92,40,6);box(g,20,16,58,74,3,'#c9bda0');box(g,18,14,58,74,3,lin(18,14,76,88,'#fffef9','#f4ecd8'));fill(g,'M18 14H76V25H18Z',lin(18,14,76,25,'#e8705c','#c04a3c'));[oval(g,25+n*8.4,19.5,1.6,1.6,'#6e241c') for n in range(6)];[line(g,f'M25 {y}H{x}','#8fb3c9',1.2) for y,x in ((38,68),(48,64),(58,68),(68,52))];g.save();g.translate(71,66);g.rotate(38);box(g,-4.2,-46,8.4,54,.6,lin(-4.2,0,4.2,0,'#ffdf7a','#f2ab27','#b97413'));box(g,-4.2,-52,8.4,6,1.6,'#e2759b');box(g,-4.4,-47.4,8.8,3.4,.4,lin(-4,0,4,0,'#f2f4f5','#9aa6ac'));fill(g,'M-4.2 8H4.2L0 19Z','#f3d9ae');fill(g,'M-1.5 15.2H1.5L0 19Z','#2a1e18');g.restore()
def shoe(g,c='#2f8a8a'):
    """Movement: a running shoe."""
    shade(g,50,91,44,6);fill(g,'M9 78C8 72 12 70 16 71L88 76C94 77 95 83 92 87 91 89 88 90 84 90H18C12 90 9 85 9 78Z',lin(0,70,0,90,'#ffffff','#e6ebee','#b9c6cd'));fill(g,'M12 74C10 58 12 46 17 38 20 33 27 35 28 40 30 47 37 48 42 43L60 56C70 64 84 63 90 70 93 74 93 79 90 80 70 84 30 84 14 80Z',lin(12,36,88,84,up(c,.32),c,down(c,.26)));fill(g,'M17 38C20 33 27 35 28 40 30 47 37 48 42 43L46 46C40 54 26 54 21 45Z',down(c,.45));fill(g,'M72 63C82 64 88 67 90.4 71 93 75 92.6 79 90 80 83 81.6 76 82 70 82.2 68 74 68 68 72 63Z',lin(70,62,92,82,up(c,.5),up(c,.12)))
    line(g,'M22 74C36 76 46 70 52 60M31 77C44 78 54 72 60 62','#fff4d2',3.4);[line(g,f'M{x} {y} {x+9} {y-8.5}','#ffffff',2.2) for x,y in ((41,54.5),(46.5,58.5),(52,62.5))];line(g,'M14 84H90','#9fb0b8',.9);line(g,'M20 40C23 38 25.6 39 26.4 42','#ffffff90',1.4)
def bottle(g,left=2):
    """Vitamins in brown glass. left: how many of today still lie in front of it."""
    shade(g,47,92,34,5.6);fill(g,'M26 40Q26 33 33 33H63Q70 33 70 40V84Q70 91 63 91H33Q26 91 26 84Z',lin(26,0,70,0,(0,'#7a3d0e'),(.22,'#e79a45'),(.5,'#b8661f'),(1,'#5c2a08')));box(g,26,50,44,27,1.5,lin(26,0,70,0,(0,'#d9d2c0'),(.25,'#fffdf4'),(1,'#cfc5ab')));fill(g,'M48 56C55 57 57 64 48 72 39 64 41 57 48 56Z',lin(40,56,56,72,'#8cc46a','#3b8a3b'));line(g,'M48 59V70','#e8f6c8',1);box(g,24,14,48,17,3.4,lin(24,0,72,0,(0,'#c3ccd1'),(.25,'#ffffff'),(1,'#a9b5bb')));[line(g,f'M{x} 17V28.5','#8a979e66',1) for x in range(29,71,5)];box(g,30,30,36,4,1,'#6a350e');line(g,'M31.4 38V85','#ffffff80',2.2)
    for n in range(left):g.save();g.translate((78,86)[n],(85,76)[n]);g.rotate((-24,58)[n]);q=QPainterPath();q.addRoundedRect(QRectF(-10,-4.6,20,9.2),4.6,4.6);fill(g,q,lin(0,-4.6,0,4.6,'#fffef8','#e3d8bd'));h=QPainterPath();h.addRect(0,-6,12,12);fill(g,q.intersected(h),lin(0,-4.6,0,4.6,'#ff9a83','#e8553f','#a8301f'));line(g,'M-6 -2.2H6','#ffffffb0',1.3);g.restore()
def book(g,c='#3f7fd0'):
    """Reading: an open book whose pages stand a little."""
    shade(g,50,90,46,6);fill(g,'M4 38Q28 28 50 40 72 28 96 38V88Q72 79 50 90 28 79 4 88Z',lin(4,30,96,90,up(c,.2),c,down(c,.35)))
    for d in (1,-1):
        g.save();g.translate(50,0);g.scale(d,1);[fill(g,f'M0 {38-n}C12 {25-n} 30 {24-n} 43 {32-n*.6}V{82-n*.8}C30 {74-n} 12 {75-n} 0 {86-n}Z',c_) for n,c_ in ((0,'#d8cdb4'),(1.2,'#efe6d2'),(2.4,'#fffdf5'))];fill(g,'M0 35.6C12 22.6 30 21.6 43 30.6V80C30 71.6 12 72.6 0 83.6Z',lin(0,0,43,0,(0,'#a8987560' if d>0 else '#a8987590'),(.3,'#ffffff00'),(1,'#a8987538')))
        for n in range(5):y=40+n*7.4;line(g,f'M8 {y-1.6}C17 {y-8} 28 {y-8} {37 if n<4 else 24} {y-4.6}','#8b8d9488',1.3)
        g.restore()
    fill(g,'M64 22 71 23V52L67 47.6 63.4 51Z',lin(64,0,71,0,'#f0745f','#c0392b'))
def candle(g,tall=.6):
    """A candle that grows with every day."""
    h=14+42*clamp(tall);y=84-h;shade(g,50,92,36,5.4);oval(g,50,87,33,5.6,lin(17,0,83,0,'#8a5a1c','#ffe6a6','#d9a441','#7a4a14'));oval(g,50,85.6,26,3.8,'#7a4a1455');q=QPainterPath();q.addEllipse(QPointF(85,84),7,6);g.setBrush(Qt.NoBrush);g.setPen(QPen(tone('#b97f28'),2.6));g.drawPath(q);box(g,37.5,y,25,h+2,3,lin(37,0,63,0,(0,'#e3cfa0'),(.3,'#fffaea'),(.65,'#f3e2ba'),(1,'#c4a566')));fill(g,f'M56 {y+1}H61V{y+10}Q61 {y+15} 58.6 {y+15} 56 {y+15} 56 {y+10}Z','#fff6de');oval(g,50,y+1,12.4,3,'#fff8e2');oval(g,50,y+1.2,8,1.8,'#f1d99c');line(g,f'M50 {y+1}Q50.6 {y-2} 50 {y-4}','#3a2a20',1.4);flame(g,50,y-2.6,1.2)
def leaf(g,L,B,c1,c2):
    fill(g,f'M0 0C{-B*1.25:.2f} {-L*.22:.2f} {-B*.95:.2f} {-L*.72:.2f} 0 {-L:.2f} {B*.95:.2f} {-L*.72:.2f} {B*1.25:.2f} {-L*.22:.2f} 0 0Z',lin(-B,0,B,0,(0,c1),(.5,c1),(.52,c2),(1,c2)));q=QPainterPath(QPointF(0,0));q.lineTo(0,-L*.94);[(q.moveTo(0,-L*n*.18),q.lineTo(d*B*.46,-L*n*.18-L*.09)) for n in range(1,5) for d in (-1,1)];line(g,q,'#d9f3c260',.5)
def marble(g,n=0):
    """Something of somebody's own: a glass marble with a coloured band in it."""
    a,b,_=KITES[n%8];shade(g,52,91,30,5);oval(g,56,90,15,2.6,tone(up(a,.4),.5));oval(g,50,58,33,33,glow(50,58,33,'#ffffff','#e3f0f4','#9fc0cc',fx=-.3,fy=-.4));q=QPainterPath();q.addEllipse(QPointF(50,58),30.5,30.5);[fill(g,way(d).intersected(q),lin(24,30,76,86,up(c,.2),c,down(c,.25))) for d,c in (('M14 70C34 34 60 84 88 36L92 48C66 96 40 48 18 84Z',a),('M20 58C38 30 58 70 82 32L86 37C62 78 40 42 22 66Z',b))];oval(g,50,58,33,33,glow(50,58,33,(0,'#ffffff00'),(.72,'#ffffff00'),(1,'#0a3a5060')));oval(g,38,42,9,5.6,'#ffffffd0');oval(g,63,79,10,4.4,'#ffffff55')
# Light that is worked out point by point: once, small, and then laid over the thing it belongs to.
def points(w,h,fn):
    """A small picture from a rule: fn(u, v) says how bright (above 0) or dark (below 0) a place is, or its colour as red, green, blue."""
    out=array('I')
    for y in range(h):
        v=(y+.5)/h
        for x in range(w):
            a=fn((x+.5)/w,v)
            if type(a) is tuple:r,g,b=(255 if c>255 else 0 if c<0 else int(c) for c in a);out.append(0xff000000|r<<16|g<<8|b)
            elif a>=0:out.append(min(255,int(a*255))*0x01010101)
            else:n=min(255,int(-a*255));out.append(n<<24|n*16//255<<16|n*13//255<<8|n*36//255)
    return QImage(out.tobytes(),w,h,4*w,QImage.Format_ARGB32_Premultiplied).copy()
def over(im,x,y,w,h):
    """A picture as what fills this place."""
    b=QBrush(im);b.setTransform(QTransform(w/im.width(),0,0,h/im.height(),x,y));return b
def fnv(text):
    """A number from a name, the same one the planner gets: so a goal has the same cloth here and there, and a task the same shirt."""
    h=2166136261
    for c in str(text):h=(h^ord(c))*16777619&0xffffffff
    return h
@lru_cache(1)
def grain():
    """The skin of leather and clay, hardly seen: without it both look like plastic."""
    r=random.Random(9);a=[[r.random() for _ in range(48)] for _ in range(48)];at=lambda x,y:sum(a[(y+j)%48][(x+i)%48]*k for i,j,k in ((0,0,.4),(1,0,.2),(0,1,.2),(-1,0,.1),(0,-1,.1)));return points(48,48,lambda u,v:(at(int(u*48),int(v*48))-.5)*.36)
def grained(k=.5):b=QBrush(grain());b.setTransform(QTransform.fromScale(k,k));return b
def ball(g,x,y,r):shade(g,x+r*.3,y+r*.9,r*1.3,r*.7,'#2a0a08',.4);oval(g,x,y,r,r,glow(x,y,r*1.05,(0,'#fffbe6'),(.3,'#f6cf6a'),(.7,'#bd8026'),(1,'#653a0a'),fx=-.36,fy=-.40))
# Goals: a balloon sewn from twenty-four strips of cloth, over a wicker basket with bags of sand
CROWN,MOUTH,SKIRT,GORES,TILT=.95,2.26,2.42,24,.15
def waist(s):
    """Half as wide as the balloon is, so far below its crown. All of it in radii."""
    if s<=0:return 0.
    if s<CROWN:a=(CROWN-s)/CROWN;return math.sqrt(1-a*a)
    if s<MOUTH:L=MOUTH-CROWN;t=(s-CROWN)/L;return 2*t**3-3*t*t+1+(3*t*t-2*t**3)*.30-(t**3-t*t)*L*.80
    return lerp(.30,.325,clamp((s-MOUTH)/(SKIRT-MOUTH)))
@lru_cache(1)
def seam():
    """How far down one is after so much of a strip of cloth."""
    at=[0.];[at.append(at[-1]+math.hypot(SKIRT/200,waist(SKIRT*(j+1)/200)-waist(SKIRT*j/200))) for j in range(200)];n=0;out=[]
    for k in range(101):
        while n<199 and at[n+1]<at[-1]*k/100:n+=1
        out.append(SKIRT/200*(n+clamp((at[-1]*k/100-at[n])/(at[n+1]-at[n]))))
    return out
def fell(v):a=clamp(v)*100;n=min(99,int(a));t=seam();return lerp(t[n],t[n+1],a-n)
CHEVRON='M0 {a}L2 {y} 4 {a}V{b}L2 {c} 0 {b}Z'
BANDS=lambda *l:tuple((c,f'M0 {a}H12V{b}H0Z') for c,a,b in l)
CLOTHS=(('#fff0d2',4,(('#e2513a','M0 0H2V1H0Z'),*BANDS(('#f3b33e',0,.13),('#f3b33e',.80,1)))),
    ('#2f74c8',4,(*((c,CHEVRON.format(y=y,a=y+.13,b=y+.23,c=y+.10)) for y,c in ((.27,'#f4f8ff'),(.39,'#ffcf4a'),(.51,'#f4f8ff'))),*BANDS(('#ffcf4a',0,.08)))),
    ('#f0a326',6,(*(('#7a3f98',f'M0 {n*.18:.3f}L6 {n*.18+.18:.3f}V{n*.18+.27:.3f}L0 {n*.18+.09:.3f}Z') for n in range(-1,6)),*(('#ffe9bd',f'M0 {n*.18+.09:.3f}L6 {n*.18+.27:.3f}V{n*.18+.295:.3f}L0 {n*.18+.115:.3f}Z') for n in range(-1,6)))),
    ('#17897f',2,BANDS(('#dff4e8',.24,.35),('#dff4e8',.46,.51),('#dff4e8',.61,.72),('#f4b54a',.51,.61),('#f4b54a',0,.09))),
    ('#ffe6ee',4,(*((c,f'M2 {y-.16:.2f}L4 {y} 2 {y+.16:.2f} 0 {y}Z') for y,c in ((.16,'#dd5f8d'),(.44,'#a52c5e'),(.72,'#dd5f8d'))),*BANDS(('#a52c5e',.88,1)))),
    ('#f2f7d4',4,tuple(('#5b9a3c' if n%4<2 else '#2c6440',f'M{k} {n*.115:.3f}H{k+1}V{min(1,n*.115+.115):.3f}H{k}Z') for n in range(9) for k in range(4) if (n+k)%2)),
    ('#23486f',6,(('#ffc760','M0 .92L1.5 .42 3 .92Z'),('#ffc760','M3 .92L4.5 .42 6 .92Z'),('#f7efdf','M.6 1L1.5 .62 2.4 1Z'),('#f7efdf','M3.6 1L4.5 .62 5.4 1Z'),*BANDS(('#f7efdf',.17,.215),('#f7efdf',.25,.27)))),
    ('#c9472f',3,tuple((c,f'M{1.5-w:.2f} 1C{1.5-w:.2f} {(1+y)*.55:.3f} {1.5-w*.2:.2f} {y+.14:.2f} 1.5 {y}C{1.5+w*.2:.2f} {y+.14:.2f} {1.5+w:.2f} {(1+y)*.55:.3f} {1.5+w:.2f} 1Z') for c,y,w in (('#f6a93b',.20,1.42),('#ffe7a6',.46,.86)))),
    ('#8b6cc4',4,tuple((('#f1e9ff','#f59d7e','#8b6cc4')[n%3],f'M{x} 0V{n*.125}Q{x+1} {n*.125+.17:.3f} {x+2} {n*.125}V0Z') for n in range(7,-1,-1) for x in (n%2,n%2+2))),
    ('#fff4df',8,(('#ef8a4c','M0 0H2V1H0Z'),('#2b8c95','M4 0H6V1H4Z'),*BANDS(('#2b8c95',.34,.37),('#2b8c95',.56,.59),('#fff4df',.37,.56)),*(('#ef8a4c',f'M{k*2+1} .385L{k*2+1.7} .465 {k*2+1} .545 {k*2+.3} .465Z') for k in range(4)))),
    ('#f7fbf0',6,(*(('#38a3a0',f'M0 {y:.2f}C1 {y-.09:.2f} 2 {y-.09:.2f} 3 {y:.2f}C4 {y+.09:.2f} 5 {y+.09:.2f} 6 {y:.2f}V{y+.12:.2f}C5 {y+.21:.2f} 4 {y+.21:.2f} 3 {y+.12:.2f}C2 {y+.03:.2f} 1 {y+.03:.2f} 0 {y+.12:.2f}Z') for y in (.06,.30,.54,.78)),*BANDS(('#e4572e',0,.05),('#e4572e',.90,1)))))
DYE='#e2513a','#2f74c8','#f0a326','#17897f','#dd5f8d','#5b9a3c','#23486f','#c9472f','#8b6cc4','#ef8a4c','#38a3a0'   # The colour one remembers each cloth by.
def cloths(ids):
    """The cloth of every goal: from its id, so it is the same every day, and the next free one when two would look alike."""
    out={};used=[0]*len(CLOTHS)
    for id in ids:
        n=fnv(id)%len(CLOTHS)
        for _ in CLOTHS:
            if used[n]<=len(out)//len(CLOTHS):break
            n=(n+1)%len(CLOTHS)
        used[n]+=1;out[id]=n
    return out
@lru_cache(12)
def sewn(kind):
    """The pattern of a cloth where it lies on the balloon, as shapes for a radius of 1 from its crown."""
    _,p,layers=CLOTHS[kind];ct,st=math.cos(TILT),math.sin(TILT);out=[]
    for c,d in layers:
        q=QPainterPath();q.setFillRule(Qt.WindingFill)
        for poly in way(d).toFillPolygons(QTransform.fromScale(40,400)):
            pts=[(a.x()/40,a.y()/400) for a in poly];us=[a for a,_ in pts];band=max(us)>11;line_=[]
            for (a,b),(e,f) in zip(pts,pts[1:]):m=max(1,math.ceil(max(abs(e-a)/.5,abs(f-b)/.045)));line_+=[(lerp(a,e,j/m),lerp(b,f,j/m)) for j in range(m)]
            for k in (-5,) if band else range(0,GORES,p):   # A band lies around the front once, everything else comes again and again.
                turn=0 if band else -round(((min(us)+max(us))/2+k-1)/GORES);at=[((u+k-1)/GORES+turn)*math.tau for u,_ in line_]
                if min(at)>=math.pi/2 or max(at)<=-math.pi/2:continue
                q.addPolygon(QPolygonF([QPointF((r:=waist(s:=fell(v)))*math.sin(b:=max(-math.pi/2,min(math.pi/2,a))),s*ct-r*math.cos(b)*st) for a,(_,v) in zip(at,line_)]));q.closeSubpath()
        out.append((c,q))
    return out
@lru_cache(1)
def dome():
    """The light on the cloth: every strip is blown out between its seams, the sun stands at the upper left."""
    L=math.sqrt(.60**2+.58**2+.56**2);lx,ly,lz=-.60/L,.58/L,.56/L
    def at(u,v):
        s=v*SKIRT;r=waist(s);x=(u*2-1)/max(r,.02);a=math.asin(max(-1,min(1,x)));t=(a/math.tau*GORES)%1-.5;e=.02;k=(waist(s+e)-waist(max(0,s-e)))/(2*e) if s>e else 4.;k=max(-4,min(4,k));b=a+t*.62;n=1/math.hypot(1,k);d=(math.sin(b)*lx+math.cos(b)*lz)*n+k*n*ly
        m=.16+.12*(.5+.5*k*n)+.80*clamp((d+.28)/1.28)**1.15-.05*(abs(t)>.40);return (m-.70)*.95 if m>.70 else (m-.70)*1.02
    return points(76,92,at)
@lru_cache(1)
def hull():
    """The outline of the cloth and the lines between its strips."""
    ct,st=math.cos(TILT),math.sin(TILT);at=lambda a,s:QPointF(waist(s)*math.sin(a),s*ct-waist(s)*math.cos(a)*st);q=QPainterPath(at(-math.pi/2,0))
    for j in range(1,61):q.lineTo(at(-math.pi/2,SKIRT*j/60))
    for j in range(1,17):q.lineTo(at(math.pi*(j/16-.5),SKIRT))
    for j in range(59,-1,-1):q.lineTo(at(math.pi/2,SKIRT*j/60))
    q.closeSubpath();ribs=QPainterPath();rows=QPainterPath()
    for j in range(-5,6):a=j/GORES*math.tau;ribs.moveTo(at(a,.004));[ribs.lineTo(at(a,SKIRT*n/40)) for n in range(1,41)]
    for j in range(2,18):s=fell(j/18);rows.moveTo(at(-1.5,s));[rows.lineTo(at(-1.5+3*n/16,s)) for n in range(1,17)]
    return q,ribs,rows
def burn(g,x,y,s,k=1.):
    """The burner with its flame."""
    if k<=.02:return
    oval(g,x,y-6*s,12*s,14*s,glow(x,y-6*s,14*s,tone('#ffd98a',.75*k),tone('#ffb43c',0)));g.save();g.translate(x,y);g.scale(s*(.8+.2*k),s*k);fill(g,'M0 0C-3.4 -3 -3 -8 0 -15 3 -8 3.4 -3 0 0Z',lin(0,-15,0,0,'#fff6cc','#ffc04a','#f0782a'));fill(g,'M0 0C-1.6 -1.4 -1.4 -4 0 -7 1.4 -4 1.6 -1.4 0 0Z','#9fd4ff');g.restore()
def sack(g,x,y,s=1.):
    """A bag of sand on its cord."""
    g.save();g.translate(x,y);g.scale(s,s);line(g,'M0 -2V1','#6a4a2a',.5);fill(g,'M-1.1 .8H1.1C2.6 2.6 3 5.4 2.2 7.2 1.6 8.2 -1.6 8.2 -2.2 7.2 -3 5.4 -2.6 2.6 -1.1 .8Z',lin(-2.6,0,2.8,0,'#efdcb2','#cdac74','#8c6936'));line(g,'M-1.2 1.2H1.2','#6a4420',.8);g.restore()
def balloon(g,n=0,bags=3,fire=0.,night=0):
    """n: which cloth. bags: how many hang on the basket, one for every step that is left. fire: how strong the burner is."""
    R=27.;cx=50;top=2.4;n%=len(CLOTHS);body,ribs,rows=hull();mouth=top+R*SKIRT*math.cos(TILT);rim=78.4
    oval(g,cx,mouth,R*.325,R*.05,'#2a1a1c');burn(g,cx,mouth+5.6,.86,fire)
    for a,b in ((-.96,-1),(-.5,-.52),(.5,.52),(.96,1)):line(g,f'M{cx+a*R*.32:.2f} {mouth-.4:.2f}L{cx+b*8.6:.2f} {rim+1}','#5a4630',.55)
    box(g,cx-3.4,mouth+4.4,6.8,3.2,.9,lin(cx-3.4,0,cx+3.4,0,'#8d999f','#f4f7f8','#7a858b'));line(g,f'M{cx-3} {mouth+7.4:.2f}L{cx-7.6} {rim}M{cx+3} {mouth+7.4:.2f}L{cx+7.6} {rim}','#8d999f',.7)
    g.save();g.translate(cx,top);g.scale(R,R);fill(g,body,CLOTHS[n][0]);[fill(g,q,c) for c,q in sewn(n)];line(g,rows,'#1d1a3a22',.010);line(g,ribs,'#1d1a3a50',.013);fill(g,body,over(dome(),-1,-.012,2,SKIRT*math.cos(TILT)+.06));oval(g,-.40,.42,.34,.24,glow(-.40,.42,.34,'#ffffff66','#ffffff00'));fill(g,body,glow(0,2.3,1.5,tone('#ffd27a',.10+.65*fire+.16*night),tone('#ffb84a',0)));g.restore()
    x,y,w,h=cx-10,rim,20,13.4;q=way(f'M{x+.4} {y}H{x+w-.4}L{x+w-2} {y+h-2}Q{x+w-2.2} {y+h} {x+w-4.2} {y+h}H{x+4.2}Q{x+2.2} {y+h} {x+2} {y+h-2}Z');fill(g,q,lin(x,0,x+w,0,(0,'#6b3d1a'),(.30,'#c89255'),(.62,'#a86f38'),(1,'#552f12')))
    for j in range(5):
        yy=y+2.6+j*2.1
        for k in range(8):X=x+1.8+(k+.5*(j%2))*2.2;X<x+w-2.6 and (line(g,f'M{X:.2f} {yy:.2f}H{X+1.2:.2f}','#efca90a8',.75),line(g,f'M{X:.2f} {yy+.8:.2f}H{X+1.2:.2f}','#3f210c70',.5))
    box(g,x+1.5,y+h-2,w-3,2.2,1,lin(x,0,x+w,0,'#5a3216','#9a6233','#472509'));box(g,x-.9,y-1.5,w+1.8,3,1.5,lin(0,y-1.5,0,y+1.5,'#d79a5e','#8a5327','#5a3216'));line(g,f'M{x} {y-.7}H{x+w*.6}','#ffe2b87a',.5)
    for k in range(min(4,bags)):sack(g,cx+(k-(min(4,bags)-1)/2)*7.2,y+5.6,1.02)
# Money: a purse of red leather in a frame of brass, and jars with coins
def coin(g,x,y,r,kind=0,turn=.4,flat=1.):
    """A coin with its two waves. kind: gold, copper, silver. flat: how far it lies on its side."""
    a,b,c=(('#fff0b3','#e9ae37','#a86a12'),('#ffd2ae','#c9774a','#843f1d'),('#fbf8f2','#c4c0ba','#75716c'))[kind];g.save();g.translate(x,y);g.rotate(math.degrees(turn)%180-90);t=r*.24*(1-flat*.8);oval(g,.3,t+r*.12,r,r*flat,'#2a1c0838')
    if t>.12:oval(g,0,t,r,r*flat,lin(-r,0,r,0,down(c,.1),b,down(c,.25)));g.setBrush(QBrush(tone(b)))
    oval(g,0,0,r,r*flat,lin(-r,-r*flat,r,r*flat,a,b,c));g.setBrush(Qt.NoBrush);g.setPen(QPen(lin(r,r*flat,-r,-r*flat,a,b,c),r*.10));g.drawEllipse(QPointF(),r*.78,r*.78*flat);g.scale(r/10,r/10*flat);line(g,'M-4.2 1.8Q-2.1 -.6 0 1.8 2.1 4.2 4.2 1.8M-4.2 -1.8Q-2.1 -4.2 0 -1.8 2.1 .6 4.2 -1.8',tone(down(c,.1),.75),1.4);g.restore()
HEAD=.30
def slack(v):
    """Half as wide as the purse is, from its frame down to its foot."""
    return .80+.32*math.sin(v/.46*math.pi/2) if v<.46 else 1.12*max(0,1-((v-.46)/.54)**2.5)**(1/2.2)
@lru_cache(6)
def leather(f):
    """Pleats that run together at the frame, and folds where it hangs empty."""
    tall=1.16+.30*f;wide_=lerp(.93,1.05,f);n=math.sqrt(.46**2+.60**2+.66**2);lx,ly,lz=-.46/n,-.60/n,.66/n;hz=lz+1;hl=math.sqrt(lx*lx+ly*ly+hz*hz)
    def at(U,V_):
        x=(U-.5)*2.5;y=-HEAD-.06+V_*(tall+HEAD+.06);v=clamp(y/tall);r=(slack(v) if y>=0 else .82)*wide_;u=max(-1,min(1,x/max(.05,r)));k=math.sqrt(1-u*u);dv=(slack(min(1,v+.02))-slack(max(0,v-.02)))/(.04*tall);fan=math.sin((u+.02*math.sin(v*9))*lerp(27,15,v)+1.1);deep=math.exp(-v*4.4)*.62;sag=(1-f)*.34*math.sin(u*4.2+v*4.4+1.4)*smooth(v*3)
        a=u*.92+deep*fan+sag;b=-dv*.42-.10+v*v*.72-(1-f)*.22*math.sin(v*11+u*2.2);c=k+.24;m=math.sqrt(a*a+b*b+c*c);a/=m;b/=m;c/=m;d=max(0,a*lx+b*ly+c*lz);h=max(0,(a*lx+b*ly+c*hz)/hl);s=h**18*.30+h**90*.26;q=(.34+.86*d+.20*smooth((v-.62)/.38)*k+.34*(1-clamp(c))**2.4*(1 if u>0 else .5))*(1-.42*math.exp(-max(0,v)*13)-.12*deep*(1-fan))
        return 165*q+255*s,48*q+214*s,63*q+190*s
    return points(62,50,at)
def arch(x,y,a,b,back=False):
    """The bow of the frame, from left to right or back."""
    q=[];[q.append(QPointF(x-math.copysign(abs(math.cos(t))**(2/3),math.cos(t))*a,y-max(0,math.sin(t))**(2/3)*b)) for t in (math.pi*n/30 for n in range(31))];return q[::-1] if back else q
def brass(g,x,y,a,b,R):
    q=QPainterPath();q.addPolygon(QPolygonF(arch(x,y,a,b)));w=R*.105;line(g,q.translated(0,.02*R),'#4a2a08',w+R*.04);line(g,q,lin(x-a,y-abs(b),x+a,y+R*.1,(0,'#fff0b8'),(.16,'#e9b84c'),(.36,'#fff3c4'),(.52,'#d49a34'),(.74,'#a8701f'),(.88,'#e4b04a'),(1,'#7d4d12')),w);line(g,q.translated(0,-w*.24),'#fffce2c0',w*.20);line(g,q.translated(0,w*.34),'#542e0673',w*.18)
    for d in (-1,1):ball(g,x+d*a,y,R*.075)
def sewnbag(R,f):
    """The outline of the leather with the middle of its frame at the corner."""
    tall=R*(1.16+.30*f);k=R*lerp(.93,1.05,f);q=QPainterPath(QPointF(-.82*k,-R*HEAD));[q.lineTo(-slack(n/40)*k,tall*n/40) for n in range(41)];[q.lineTo(slack(n/40)*k,tall*n/40) for n in range(40,-1,-1)];q.lineTo(.82*k,-R*HEAD);q.closeSubpath();return q,tall,k
def pouch(g,R,f,front):
    """The leather, hung on the front bow of the frame, with its two seams."""
    q,tall,k=sewnbag(R,f);q=q.intersected(front);fill(g,q,over(leather(f),-1.25*R,-R*(HEAD+.06),2.5*R,tall+R*(HEAD+.06)));fill(g,q,grained(R/90))
    for d in (-1,1):s=QPainterPath();[(s.lineTo if n else s.moveTo)(d*slack(.05+.86*n/24)*k*.80,tall*(.05+.86*n/24)) for n in range(25)];line(g,s.translated(.5,.2),'#2a060a66',R*.030);p=QPen(tone('#f2cf98'),R*.022);p.setDashPattern([2.1,1.7]);g.strokePath(s,p)
class Purse:
    """It opens for whoever writes down what was spent, and the coins jump out. The less is left, the slacker it hangs."""
    def __init__(s,f=.6):s.f=f;s.o=s.ov=s.a=s.av=s.q=s.qv=0.;s.out=[];s.queue=0;s.wait=0.;s.held=0.;s.r=random.Random(31)
    @property
    def quiet(s):return not (s.out or s.queue or s.held>0 or s.o or s.ov or abs(s.a)>.004 or abs(s.av)>.03 or abs(s.q)>.003 or abs(s.qv)>.03)
    def spend(s,n=3):s.queue=min(6,s.queue+n);s.wait=.16;s.held=.5
    def push(s,d):s.av+=d;s.qv+=abs(d)*.2
    def rest(s):s.o=s.ov=s.a=s.av=s.q=s.qv=s.held=0.;s.out=[];s.queue=0
    def step(s,dt):
        s.held=max(0,s.held-dt);to=1. if s.queue or s.held>0 else 0.
        for _ in range(2):
            h=dt/2;s.ov+=((to-s.o)*150-s.ov*(17 if to else 20))*h;s.o+=s.ov*h
            if s.o<0:s.qv+=1.1*(s.ov<-1.4);s.o=0.;s.ov*=-.2
            s.av+=(-s.a*70-s.av*4.6)*h;s.a+=s.av*h;s.qv+=(-s.q*190-s.qv*9)*h;s.q+=s.qv*h
        if not to and s.o<.004 and abs(s.ov)<.05:s.o=s.ov=0.
        if s.queue and s.o>.45:
            s.wait-=dt
            if s.wait<=0:d=1 if len(s.out)%2 else -1;s.queue-=1;s.wait=.10;s.held=.25;s.qv-=1.3;s.out.append(dict(x=(s.r.random()-.5)*.5,y=-.12,vx=d*(.9+.9*s.r.random()),vy=-3.5-.6*s.r.random(),a=s.r.random()*3,va=d*(3+5*s.r.random()),t=0.,k=0 if s.r.random()<.7 else 2,floor=1.22+.08*s.r.random(),hop=0))
        for c in s.out:
            c['t']+=dt;c['vy']+=13*dt;c['x']+=c['vx']*dt;c['y']+=c['vy']*dt;c['a']+=c['va']*dt
            if c['y']>c['floor'] and c['vy']>0:c['y']=c['floor'];c['vy']*=-.36;c['vx']*=.6;c['va']*=.5;c['hop']+=1
            if c['hop']>2:c['vy']=0.
        s.out=[c for c in s.out if c['t']<1.7];return not s.quiet
    def frame(s,g,R,f):
        """The brass, as far open as it is, and what one sees in it."""
        a=R*.80*lerp(.93,1.05,f);o=s.o;bb,fb=R*(HEAD+.40*o),R*(HEAD-.46*o)
        if o>.01:
            q=QPainterPath();q.addPolygon(QPolygonF(arch(0,0,a,bb)+arch(0,0,a,fb,True)));q.closeSubpath();fill(g,q,lin(0,-bb,0,-fb+4,'#6d2a35','#3a1219','#1d080c'));g.save();g.setClipPath(q);r=random.Random(8);n=5+round(4*f);[coin(g,((j+.5)/n-.5)*a*1.5+r.uniform(-2,2),-fb-R*(.06 if j%2 else .17)+(1-f)*R*.12,R*.18,2 if j%4==2 else 0,r.uniform(1.2,1.9),.42+.3*r.random()) for j in range(n)];g.restore();brass(g,0,0,a,bb,R);ball(g,R*.055,-bb-R*.07,R*.082)
        return a,fb
    def whole(s,g,R,f):
        """The purse with the middle of its frame at the corner."""
        a,fb=s.frame(g,R,f);q=QPainterPath();q.addPolygon(QPolygonF([QPointF(-1.6*R,0)]+arch(0,0,a+R*.02,fb+R*.02)+[QPointF(1.6*R,0),QPointF(1.6*R,2*R),QPointF(-1.6*R,2*R)]));pouch(g,R,f,q);brass(g,0,0,a,fb,R)
        if s.o<=.01:ball(g,R*.062,-fb-R*.075,R*.082)
        ball(g,-R*.062*(1-s.o),-fb-R*.06*(1-.4*s.o),R*.088)
    size=None
    def bag(s,o):
        """Its picture, so far open."""
        R,f,z=s.size
        def fn(g):k=s.o;s.o=o;g.translate(1.5*R,2.4*R-R*(1.16+.30*f)-4);s.whole(g,R,f);s.o=k
        return made(('purse',R,f,o),3*R,2.4*R,z,fn)
    def paint(s,p,z,x,floor,R,night=False):
        """x: its middle, floor: where it stands."""
        f=round(clamp(s.f)*4)/4;s.z=z;tall=R*(1.16+.30*f);w,h=3*R,2.4*R;shade(p,x+R*.12,floor-R*.02,R*1.2,R*.15,'#000000' if night else '#5a3a08',.5 if night else .36)
        s.size=R,f,z;bag=lambda o:s.bag(o)
        if s.quiet:lay(p,bag(0.),x-w/2,floor-h+4);return
        def coins(front):
            for c in s.out:
                if (c['vy']>0 and c['t']>.12)!=front:continue
                k=clamp((1.7-c['t'])*4);lie=c['hop']>1;y=floor-tall+c['y']*R;p.save();p.setOpacity(p.opacity()*k);front and c['hop'] and shade(p,x+c['x']*R+1,floor-tall+(c['floor']+.12)*R,R*.2,R*.06,'#4a2c06',.4);coin(p,x+c['x']*R,y,R*.17,c['k'],math.pi/2 if lie else c['a'],.36 if lie else max(.24,abs(math.cos(c['t']*11))));p.restore()
        coins(False);turned(p,bag(round(s.o*7)/7),z,x,floor,math.degrees(s.a)*.10,1+s.q*.10,1-s.q*.13,.5,(h-4)/h);coins(True)
JAR='M26 16Q26 22 21 26 18 29 18 35V79Q18 88 27 88H73Q82 88 82 79V35Q82 29 79 26 74 22 74 16Z'
@lru_cache(4)
def heap(n=34,seed=5):
    """Where coins lie in a jar: they fell one after the other and rolled to the lowest free place."""
    r=random.Random(seed);out=[]
    for _ in range(n):
        q=5.7*r.uniform(.88,1.1);best=None
        for _ in range(60):
            x=r.uniform(20.5+q*.8,79.5-q*.8);y=85.6-q*.8-max(0,(abs(x-50)-20))*.30
            for a,b,c in out:
                d=(q+c)*.86
                if abs(x-a)<d:y=min(y,b-math.sqrt(d*d-(x-a)**2))
            if best is None or y>best[1]:best=x,y
        out.append((*best,q))
    return tuple(out)
def jar(g,share=.4,lid=0):
    """Money: coins in a glass. share: how full it is. lid: 1 a cork, 2 a cloth tied over it, for one that is full."""
    shade(g,52,90,42,6,'#2b4a12',.40);fill(g,JAR,'#ffffff38');r=random.Random(3)
    if lid==1:fill(g,'M28 14H72L69.4 24Q50 27 30.6 24Z',lin(28,0,72,0,'#b98a55','#e2b884','#b98a55','#8d6236'))
    [coin(g,x,y,q,(0,0,2,0,1,0,0,2,0)[j%9],r.random()*3.1,.52+.48*r.random()) for j,(x,y,q) in enumerate(heap()[:round(34*clamp(share))])];jarfront(g,lid)
def jarfront(g,lid=0):
    """The glass before the coins: thick at its edges, bright where the window is mirrored, and what closes it."""
    fill(g,JAR,lin(18,0,82,0,(0,'#ffffff96'),(.07,'#d7eef060'),(.18,'#ffffff10'),(.80,'#ffffff00'),(.93,'#cfe8ea48'),(1,'#ffffff86')));fill(g,'M24.6 36Q24.6 33 27 33H35Q36.6 33 36.4 36L35.6 62Q35.4 64 33.6 64H26.6Q24.6 64 24.6 62Z',lin(24,33,36,64,'#ffffff96','#ffffff24'));line(g,'M75.4 38V74','#ffffff8c',1.6);line(g,JAR,'#ffffffe8',1.5);line(g,'M24 86.6Q50 90 76 86.6','#ffffffa0',1.2)
    if lid!=1:g.setBrush(Qt.NoBrush);g.setPen(QPen(tone('#fffffff0'),2.2));g.drawEllipse(QPointF(50,15),24.6,3.5)
    if not lid:line(g,'M22.4 24.6C32 28.6 68 28.6 77.6 24.6','#8a4b2a',1.8);line(g,'M61 27.4 58 34M61 27.4 65.6 33.4','#8a4b2a',1.4);return
    if lid==1:
        fill(g,'M25.6 4H74.4L72.4 15.4Q50 19 27.6 15.4Z',lin(25,0,75,0,(0,'#a87240'),(.28,'#eec492'),(.6,'#cf9a62'),(1,'#8a5a2c')));oval(g,50,4.6,24.4,3.6,lin(26,0,74,0,'#f6d9ae','#e9bf8c','#c9955c'));r=random.Random(6);[oval(g,x,y,r.uniform(.5,1.4),r.uniform(.4,.9),r.choice(('#7a4a2280','#5a321480','#ffe9c890'))) for x,y in ((r.uniform(29,71),r.uniform(3,15)) for _ in range(46))];return
    q=way('M24 10C24 2 76 2 76 10L77 18Q80 24 84 27 79 26.6 77 29 73 25 70 29 66 25.6 62 29.4 58 26 54 29.8 50 26.4 46 29.8 42 26 38 29.4 34 25.6 30 29 27 25 23 29 21 26.6 16 27 20 24 23 18Z');g.save();fill(g,q,lin(20,4,80,28,'#fff8e6','#f6e6c4'));b=QPainterPath();[b.addRect(x,0,5,34) for x in range(16,86,10)];fill(g,b.intersected(q),'#e0a02c9c');b=QPainterPath();[b.addRect(10,y,80,4.4) for y in (4,13,22)];fill(g,b.intersected(q),'#e0a02c86');fill(g,q,lin(20,0,82,0,(0,'#ffffff30'),(.35,'#ffffff20'),(1,'#5a320c5c')));fill(g,q,lin(0,16,0,22,(0,'#5a320c00'),(.5,'#5a320c50'),(1,'#5a320c00')));g.restore();line(g,'M23.4 18.4Q50 23 76.6 18.4','#a8742f',1.7);line(g,'M50 20.6C44 15 40 18.6 43 21 45 22.4 48 21.4 50 20.6 56 15 60 18.6 57 21 55 22.4 52 21.4 50 20.6L46 27M50 20.6 54.4 26.6','#8f5f22',1.3)
def plank(g,w,h,seed=2):
    """A board of oak: light on its upper face, dark on its edge."""
    r=random.Random(seed);e=h*.52;g.fillRect(QRectF(0,0,w,e),lin(0,0,0,e,'#c08e58','#d6a670','#b98550'));g.fillRect(QRectF(0,e,w,h-e),lin(0,e,0,h,'#8e5f34','#a87443','#6a4323'))
    for _ in range(int(w*h/42)):x,y,n=r.uniform(-20,w),r.uniform(.4,h),r.uniform(14,70);line(g,f'M{x:.1f} {y:.1f}Q{x+n/2:.1f} {y+r.uniform(-.9,.9):.1f} {x+n:.1f} {y+r.uniform(-.5,.5):.1f}',r.choice(('#6a40203c','#e9c08a48','#5a341838')),r.uniform(.3,.8))
    g.fillRect(QRectF(0,e-.5,w,.9),tone('#f3cf9c',.75));g.fillRect(QRectF(0,0,w,.8),tone('#f0c993',.5))
# Home: plants of eight kinds in eight pots, as they stand on the sill of the planner
POTS=dict(clay=(1.55,'#d9764f','#8f3f27',((0,.64),(.4,.76),(.775,.90),(.785,1.05),(1,1.03))),bowl=(1.06,'#cf6f49','#873a24',((0,.60),(.3,.80),(.79,.94),(.80,1.05),(1,1.04))),white=(1.48,'#efe9dd','#a39a8a',((0,.74),(.2,.90),(.55,.99),(1,.93))),teal=(1.52,'#2f8b91','#12444c',((0,.70),(.12,.80),(.5,1.0),(.82,.90),(1,.97))),
    blue=(1.44,'#3c65ae','#182f62',((0,.66),(.2,.90),(.55,1.02),(.86,.88),(1,.96))),mustard=(1.48,'#e0a843','#8f5f17',((0,.74),(.3,.86),(.7,.95),(1,1))),sage=(1.40,'#9dbb9f','#516f58',((0,.76),(.3,.89),(.7,.97),(1,1))),basket=(1.44,'#cda066','#6d4620',((0,.88),(.3,.99),(.65,1.01),(1,.92))))
KINDS='broad','fern','blade','herb','tree','aloe','vine','bloom'
MEANS=tuple((k,re.compile(v,re.I)) for k,v in (('fern','fern|palm|asparagus'),('aloe','aloe|agave|cact|succulent|jade|echeveria|haworthia'),('blade','snake|sansevieria|mother.in.law|spider|grass|iris|aspidistra|dracaena|bamboo'),('herb','tulsi|basil|mint|herb|thyme|oregano|sage|coriander|parsley|rosemary|chilli|tomato|lavender'),('tree','curry|ficus|lemon|lime|olive|tree|bonsai|neem|hibiscus|bay'),
    ('vine','jasmine|ivy|pothos|money plant|hoya|vine|string|philodendron|clematis|passion'),('bloom','geranium|orchid|lily|rose|violet|begonia|flower|marigold|anthurium|petunia|tulip|daisy|cyclamen'),('broad','monstera|fig|calathea|rubber|croton|banana|elephant|caladium|dieffenbachia|syngonium')))
LIKES=dict(broad=('clay','mustard','teal'),fern=('white','sage','basket'),blade=('teal','white','clay'),herb=('clay','blue','white'),tree=('basket','clay','sage'),aloe=('bowl',)*3,vine=('blue','teal','mustard'),bloom=('mustard','sage','white'))
def growing(plants):
    """Which kind a plant is and what it stands in: what its name means, else the kind there are fewest of. plants: (id, name) of all there are."""
    kinds={};pots={};out={};rare=lambda have,l:min(l,key=lambda k:have.get(k,0))
    for id,name in sorted(plants):kind=next((k for k,r in MEANS if r.search(name)),None) or rare(kinds,KINDS);kinds[kind]=kinds.get(kind,0)+1;n=fnv(id);pot=rare(pots,[LIKES[kind][(j+n)%3] for j in range(3)]);pots[pot]=pots.get(pot,0)+1;out[id]=kind,pot
    return out
def pot(g,name,R=13.4,x=50.,base=92.):
    """A pot, its soil, and the light along it. Gives back how high it is."""
    k,a,b,out=POTS[name];tall=k*R;w=table(*out);half=(lambda v:lerp(out[2][1],out[0][1],1-v/.785) if v<.78 else out[3][1]) if name in ('clay','bowl') else w;top=base-tall;r=half(1)*R;ry=r*.17
    oval(g,x,top,r,ry,lin(x-r,0,x+r,0,up(a,.35),b));q=vessel(x,base,tall,lambda v:half(v)*R,40);q.setFillRule(Qt.WindingFill);bow=QPainterPath();bow.addEllipse(QPointF(x,base-.4),half(0)*R,half(0)*R*.13);lip=QPainterPath();lip.addEllipse(QPointF(x,top),r,ry);body=q.united(bow).united(lip)
    fill(g,body,lin(x-R*1.05,0,x+R*1.05,0,(0,mix(a,b,.35)),(.24,up(a,.12)),(.50,a),(.82,mix(a,b,.62)),(1,b)));fill(g,body,lin(0,top,0,base,(0,'#ffffff18'),(.5,'#ffffff00'),(1,'#1a0e0a50')))
    if name in ('clay','bowl'):yy=base-tall*.785;fill(g,way(f'M{x-R*.92:.2f} {yy:.2f}H{x+R*.92:.2f}L{x+R*.86:.2f} {yy+2.6:.2f}Q{x} {yy+4.4:.2f} {x-R*.86:.2f} {yy+2.6:.2f}Z').intersected(body),lin(0,yy,0,yy+3.6,'#2a0e0670','#2a0e0600'));fill(g,body,grained(.34))
    elif name=='basket':
        for j in range(8):
            yy=base-1.6-j*tall/8.4;n=half((base-yy)/tall)*R
            for k in range(9):
                u=(k+.5*(j%2)-4.2)/4.4
                if abs(u)<.96:X=x+math.sin(u*1.45)*n;m=max(.6,2.0*math.cos(u*1.4));line(g,f'M{X-m*.6:.2f} {yy:.2f}H{X+m*.6:.2f}','#f3d9a2a0',1.15);line(g,f'M{X-m*.6:.2f} {yy+.95:.2f}H{X+m*.6:.2f}','#4a2b1080',.6)
    else:
        for u,m,o in ((-.52,.17,.62),(-.24,.05,.30)):s=QPainterPath();[(s.lineTo if n else s.moveTo)(x+u*half(.24+.62*n/14)*R,base-tall*(.24+.62*n/14)) for n in range(15)];line(g,s,lin(0,top,0,base,(0,tone('#ffffff',o)),(1,tone('#ffffff',.04))),R*m)
        if name in ('white','sage'):r_=random.Random(4);[oval(g,x+(d:=r_.uniform(-.9,.9))*half(v:=r_.uniform(.06,.92))*R,base-v*tall,.34,.30,'#4a42367a') for _ in range(34)]
    oval(g,x,top+.3,r*.90,ry*.86,lin(x-r,0,x+r,0,'#4a3120','#2c1c12','#1c120b'));r_=random.Random(7);[oval(g,x+math.cos(a_)*q_*r*.8,top+.5+math.sin(a_)*q_*ry*.7,.5,.32,r_.choice(('#6b4a30','#120b06','#8a6a4a'))) for a_,q_ in ((r_.uniform(0,math.tau),r_.random()**.5) for _ in range(26))];g.setBrush(Qt.NoBrush);g.setPen(QPen(lin(x-r,0,x+r,0,'#ffffffa0','#ffffff50','#ffffff14'),.6));g.drawArc(QRectF(x-r*.97,top-ry*.95,r*1.94,ry*1.9),180*16,180*16);return tall
@lru_cache(300)
def split(L,B,shape,bend=0.,cut=0.,n=6,seed=0):
    """A leaf that points up from the corner: its half to the light, its half away from it, and its veins. cut: how deep it is slit between them."""
    halves=[]
    for d in (-1,1):
        q=QPainterPath(QPointF(0,0))
        for j in range(1,41):
            v=j/40;b=B*shape(v);f=(v*n+.18*d+.31*seed)%1
            if cut and .16<v<.86:b*=1-cut*max(0,1-abs(f-.5)/.16)
            q.lineTo(bend*L*v*v+d*b,-L*v+b*.34*(1 if cut else 0)*v)
        q.lineTo(bend*L,-L);[q.lineTo(bend*L*v*v,-L*v) for v in (j/12 for j in range(11,0,-1))];q.closeSubpath();halves.append(q)
    rib=QPainterPath(QPointF(0,0));[rib.lineTo(bend*L*(j/12)**2,-L*j/12*.97) for j in range(1,13)];veins=QPainterPath()
    for j in range(1,n):
        v=j/n;x=bend*L*v*v
        for d in (-1,1):b=B*shape(min(.98,v+.10))*.80;veins.moveTo(x,-L*v);veins.quadTo(x+d*b*.5,-L*v-L*.05,x+d*b,-L*v-L*.10*(1-cut)+b*.2*bool(cut))
    return halves[0],halves[1],rib,veins
HEART=lambda v:(.55+.45*math.sin(math.pi*.5*v/.3)) if v<.3 else max(0,math.cos(math.pi*.5*((v-.3)/.7)**1.35))**.72
OVAL=lambda v:max(0,math.sin(math.pi*v**.76))**.72
SWORD=lambda v:max(0,1-v)**.34*(.62+.38*math.sin(math.pi*min(1,v+.28)))
THICK=lambda v:max(0,1-v)**.72*(1+.12*math.sin(math.pi*v))
def frond(g,x,y,a,L,B,shape,c1,c2,rib,bend=0.,cut=0.,n=6,seed=0,shine=0.,fine=True):
    """One leaf on its place, turned by a. fine: with the light along it and all its veins, for one that is large enough."""
    k=L/100;l,r,m,v=split(100,round(100*B/L),shape,bend,cut,n,seed);g.save();g.translate(x,y);g.rotate(math.degrees(a));g.scale(k,k);lit=math.cos(a+.7);B=100*B/L
    if fine:fill(g,l,lin(0,0,0,-100,down(c1,.10*(1-lit)),up(c1,.10+.10*lit)));fill(g,r,lin(0,0,0,-100,down(c2,.14*(1-lit)),c2));line(g,v,tone(rib,.42),max(.25/k,1.2))
    else:fill(g,l,c1);fill(g,r,c2)
    line(g,m,tone(rib,.85 if fine else .5),max(.32/k,2.2))
    if shine:g.setOpacity(shine);line(g,f'M{-B*.46+bend*10:.2f} -30Q{-B*.62+bend*25:.2f} -52 {-B*.34+bend*50:.2f} -74','#ffffff',B*.13)
    g.restore()
@lru_cache(2)
def feather(pairs=5):
    """A leaf made of small leaves along its rib, 100 long: those to the light, those away from it, the rib."""
    one,two=QPainterPath(),QPainterPath();one.setFillRule(Qt.WindingFill);two.setFillRule(Qt.WindingFill)
    for m in range(pairs+1):
        for d,q in ((-1,one),(1,two)):
            L=46-3*m;b=8.6;at=QTransform();at.translate(0,-92 if m==pairs else -(14+78*m/pairs));at.rotate((d*56) if m<pairs else d*2);q.addPath(at.map(way(f'M0 0C{-b*1.25} {-L*.22} {-b*.95} {-L*.72} 0 {-L} {b*.95} {-L*.72} {b*1.25} {-L*.22} 0 0Z')))
    return one,two,way('M0 0V-96')
def curve(x,y,a,L,turn,n=10):
    """Points along a stalk that begins at x, y towards a and bends by turn on its way: x, y, direction."""
    out=[(x,y,a)]
    for j in range(1,n+1):b=a+turn*(j/n)**1.35;x+=math.sin(b)*L/n;y-=math.cos(b)*L/n;out.append((x,y,b))
    return out
def drawn(pts):q=QPainterPath(QPointF(*pts[0][:2]));[q.lineTo(x,y) for x,y,_ in pts[1:]];return q
def star5(g,x,y,r,a=0.):
    """A flower of jasmine."""
    g.save();g.translate(x,y);g.rotate(math.degrees(a));oval(g,.3,.6,r*.8,r*.8,'#12301e50');[(g.rotate(72),fill(g,f'M0 0C{-r*.44:.2f} {-r*.35:.2f} {-r*.32:.2f} {-r*.8:.2f} 0 {-r:.2f} {r*.32:.2f} {-r*.8:.2f} {r*.44:.2f} {-r*.35:.2f} 0 0Z',lin(0,0,0,-r,'#dfe5bd','#ffffff','#f4f0fb'))) for _ in range(5)];oval(g,0,0,r*.16,r*.16,'#e6c95a');g.restore()
def plant(g,dry=0.,kind='broad',where='clay'):
    """A plant in its pot. dry: it hangs its leaves and turns pale."""
    if type(kind) is int:kind=KINDS[(0,2,1,3,4,5,6,7)[kind%8]];where=LIKES[kind][0]
    dry=clamp(dry);r=random.Random(KINDS.index(kind)*7+3);R=13.4;tall=POTS[where][0]*R;y0=92-tall+.6;U=y0-5;wilt=lambda c,k=1.:mix(c,'#b0984c',dry*.62*k);shade(g,54,92,25,3.8,'#1d3550',.38);side=lambda u:1 if u>=0 else -1;pot(g,where,R)
    if kind=='broad':
        for j,(u,z) in enumerate(sorted(((j/8*2-1,r.random()) for j in range(9)),key=lambda a:a[1])):
            a=u*1.0;L=U*(.60-.17*abs(u)+.14*z);p=curve(50+u*5,y0+1,a*.5,L,a*.62+side(u)*(.12+1.1*dry),9);line(g,drawn(p),lin(0,y0,0,y0-L,wilt('#4c7a3a'),wilt('#8fbf5c')),1.25);x,y,b=p[-1];w=U*(.345+.07*z);t=b+side(u)*(.34+.62*abs(u)+.8*dry)+(.25*(z-.5));frond(g,x,y,t,w,w*.47,HEART,wilt(mix('#2f9257','#22784a',z)),wilt(mix('#1d6b42','#165636',z)),'#c9ecae',.06*side(u),.55 if j%3 else .34,6,j%3,.20*(1-dry))
    elif kind=='fern':
        l=[(j/14*2-1,r.random()) for j in range(15)];l.sort(key=lambda a:.75*a[1]-abs(a[0])*.55)
        for j,(u,z) in enumerate(l):   # From the back to the front: the farther, the darker.
            near=j/14;L=U*(.90-.20*abs(u)+.13*z)*(1-.16*near);p=curve(50+u*6.5,y0+.8,u*.50+(z-.5)*.10,L,side(u)*(.42+1.28*abs(u)+.55*near*abs(u)+.95*dry)+(z-.5)*.35,24);c1,c2=wilt(mix('#3f8534','#93cc5e',.15+.85*near)),wilt(mix('#25602a','#569a3e',.15+.85*near));one,two=QPainterPath(),QPainterPath();one.setFillRule(Qt.WindingFill);two.setFillRule(Qt.WindingFill)
            for n in range(5,25):   # Small leaves in pairs, longest in the middle, each a pointed blade that bends to the tip.
                x,y,b=p[n];v=(n-4)/20;m=U*.150*math.sin(math.pi*(.12+.88*v)**.86)**.85*(1-.22*dry)+.5;wid=L/24*.40
                for q,d in ((one,-1),(two,1)):
                    a=b+d*(1.22-.46*v+.30*dry);sx,cx=math.sin(a),-math.cos(a);tx,ty=x+sx*m+math.sin(b)*m*.20,y+cx*m-math.cos(b)*m*.20+m*.10;kx,ky=x+sx*m*.52,y+cx*m*.52;q.moveTo(x-math.sin(b)*wid,y+math.cos(b)*wid);q.quadTo(kx-math.sin(b)*wid*1.5,ky+math.cos(b)*wid*1.5,tx,ty);q.quadTo(kx+math.sin(b)*wid*1.5,ky-math.cos(b)*wid*1.5,x+math.sin(b)*wid,y-math.cos(b)*wid);q.closeSubpath()
            x1,y1,_=p[4];x2,y2,_=p[-1];near>.25 and (g.save(),g.translate(.5,1.3),fill(g,one,tone('#12331c',.16)),fill(g,two,tone('#12331c',.16)),g.restore());fill(g,two,lin(x1,y1,x2,y2,down(c2,.22),c2));fill(g,one,lin(x1,y1,x2,y2,down(c1,.24),up(c1,.10)));line(g,drawn(p),lin(x1,y1,x2,y2,wilt('#5d7a34'),wilt('#c3dd8c')),.75)
    elif kind=='blade':
        for u,z in sorted(((j/8*2-1,r.random()) for j in range(9)),key=lambda a:a[1]-abs(a[0])):
            L=U*(1.02-.34*abs(u)+.10*z)*(1-.10*dry);a=u*(.40+.78*dry)+(z-.5)*.5*dry;frond(g,50+u*7,y0+2,a,L,4.5,SWORD,wilt('#d9d673'),wilt('#b9b757'),'#ffffff',.05*side(u),0,1,0);frond(g,50+u*7,y0+2,a,L*.955,3.25,SWORD,wilt(mix('#3f8f5c','#2f7a4c',z)),wilt(mix('#256343','#1c5238',z)),'#7fb98a',.05*side(u),0,9,0,.16)
    elif kind=='herb':
        for j in range(9):u=j/8*2-1;line(g,drawn(curve(50+u*5,y0+1,u*.7,U*.5,u*.2+side(u)*.6*dry,6)),wilt('#6d8a46'),.9)
        l=[]
        for _ in range(130):t=r.uniform(0,math.tau);k=r.random()**.5;l.append((50+math.cos(t)*k*U*.50,y0-U*(.47-.10*dry)+math.sin(t)*k*U*.39+dry*abs(math.cos(t)*k)*U*.26,t,r.random(),k))
        for x,y,t,z,k in sorted(l,key=lambda a:a[3]-a[4]*.35):lit=clamp(.55-(x-50)/U*.55-(y-(y0-U*.45))/U*.9+.25*z);a=math.atan2(x-50,(y0-U*.15)-y)*.8+(z-.5)*1.5+side(x-50)*dry*1.0;w=U*(.135+.04*z);frond(g,x,y,a,w,w*.38,OVAL,wilt(mix('#256b33','#8ccb62',lit)),wilt(mix('#1a5228','#5fa748',lit)),'#d9f0b4',0,0,4,0,0,False)
        for n in range(5):x=50+(n-2)*U*.19;h=U*(1.06-.10*abs(n-2)-.16*dry);[oval(g,x+d*1.05*(1-m/11),y0-h+m*2.0,1.25*(1-m*.0)*(.5+m/16),.95,wilt('#9b78a8' if (m+(d>0))%2 else '#7d5a8a')) for m in range(10) for d in (-1,1)]
    elif kind=='tree':
        for d,wid,c in ((0,3.4,'#5d4027'),(-.5,2.0,'#8a6440')):line(g,f'M{50+d} {y0+2}C{49+d} {y0-U*.16} {52+d} {y0-U*.24} {50+d} {y0-U*.44}',c,wid)
        for u in (-1,-.4,.45,1):line(g,f'M50 {y0-U*.40:.1f}Q{50+u*4:.1f} {y0-U*.52:.1f} {50+u*13:.1f} {y0-U*(.62+.10*(1-abs(u))):.1f}','#6d4c2e',1.3)
        l=[]
        for _ in range(34):t=r.uniform(0,math.tau);k=r.random()**.55;l.append((50+math.cos(t)*k*U*.32,y0-U*.64+math.sin(t)*k*U*.24,r.random(),k))
        one,two,rib=feather()
        for x,y,z,k in sorted(l,key=lambda a:a[2]-a[3]*.3):lit=clamp(.50-(x-50)/U*.6-(y-(y0-U*.66))/U*.9+.3*z);a=math.atan2(x-50,(y0-U*.52)-y)*.95+(z-.5)*.7+side(x-50)*dry*1.1;g.save();g.translate(x,y);g.rotate(math.degrees(a));g.scale(U*.0029,U*.0029);fill(g,one,wilt(mix('#24703c','#74c46a',lit)));fill(g,two,wilt(mix('#17522b','#48994c',lit)));line(g,rib,tone(wilt('#b5d07a'),.8),2.6);g.restore()
    elif kind=='aloe':
        for u,z in sorted(((j/12*2-1,r.random()) for j in range(13)),key=lambda a:a[1]*.5-abs(a[0])):
            a=u*(1.22+.30*dry);L=U*(.80-.26*abs(u)+.08*z);b=4.7;c1,c2=wilt(mix('#8cc7a0','#6fb08c',z),.6),wilt(mix('#4f8f70','#3f7a60',z),.6);frond(g,50+u*7,y0+1.5,a,L,b,THICK,c1,c2,'#d3ecd0',.14*side(u),0,1,0);g.save();g.translate(50+u*7,y0+1.5);g.rotate(math.degrees(a))
            for m in range(2,9):v=m/10;X=.14*side(u)*L*v*v;[oval(g,X+d*b*THICK(v),-L*v,.42,.42,'#eaf6dc') for d in (-1,1)]
            oval(g,.14*side(u)*L*.95,-L*.96,.8,1.3,'#c98a66');g.restore()
    elif kind=='vine':
        green=lambda lit:(wilt(mix('#1d6236','#74bd62',lit)),wilt(mix('#144a28','#4a994b',lit)));l=[(50+math.cos(t)*k*U*.36,y0-U*(.30-.08*dry)+math.sin(t)*k*U*.26+dry*k*U*.10,r.random(),k) for t,k in ((r.uniform(0,math.tau),r.random()**.5) for _ in range(70))];shoots=[]
        for u,h,t in ((-.95,.80,.9),(-.42,1.0,-.25),(.10,.86,.30),(.50,1.02,.45),(1.0,.84,.95),(-.70,.62,1.5)):
            p=curve(50+u*5,y0+1,u*.62,U*h,side(u)*(abs(t)+.8*dry)*(1 if t>0 else -1),12);shoots.append(p);line(g,drawn(p),wilt('#5f7f3c'),.8)
            for n,(x,y,b) in enumerate(p[4:],4):lit=clamp(.62-(x-50)/U*.4);w=U*(.150-.05*(n/12));[frond(g,x,y,b+d*(1.05+.5*dry),w,w*.40,OVAL,*green(lit*(1 if d<0 else .7)),'#d3efb0',0,0,4,0,0,False) for d in (-1,1)]
        for x,y,z,k in sorted(l,key=lambda a:a[2]-a[3]*.35):lit=clamp(.52-(x-50)/U*.6-(y-(y0-U*.3))/U*.9+.25*z);a=math.atan2(x-50,(y0-U*.05)-y)*.9+(z-.5)*1.4+side(x-50)*dry;w=U*(.135+.03*z);frond(g,x,y,a,w,w*.40,OVAL,*green(lit),'#d3efb0',0,0,4,0,0,False)
        for x,y,a in ((shoots[0][11][0],shoots[0][11][1],.3),(shoots[1][10][0],shoots[1][10][1],1.),(shoots[3][12][0],shoots[3][12][1],.7),(shoots[4][9][0],shoots[4][9][1],2.),(43,y0-U*.40,.2),(58,y0-U*.28,.9),(50,y0-U*.62,1.6)):star5(g,x,y,U*.085*(1-.2*dry),a)
    else:
        for u,h in ((-.62,.80),(.05,.98),(.66,.74),(-.18,.62)):
            p=curve(50+u*4,y0,u*.55,U*h*.86,u*.2+side(u)*.7*dry,8);line(g,drawn(p),wilt('#6f9a4c'),1.1);x,y,_=p[-1];rr=U*.155;f=[(math.cos(t)*k*rr,math.sin(t)*k*rr*.86,k,r.random()) for t,k in ((r.uniform(0,math.tau),r.random()**.5) for _ in range(20))]
            for X,Y_,k,z in sorted(f,key=lambda a:-a[2]):lit=clamp(.6-X/rr*.3-Y_/rr*.4);c=wilt(mix('#c03034','#ff8a72',lit),.5);[oval(g,x+X+math.cos(t+z*6)*1.35,y+Y_+math.sin(t+z*6)*1.35,1.45,1.45,c) for t in (j*math.tau/5 for j in range(5))];oval(g,x+X,y+Y_,.55,.55,'#ffe0b0')
        l=[(50+math.cos(t)*k*U*.42,y0-U*.17+math.sin(t)*k*U*.20+dry*k*U*.12,r.random(),k) for t,k in ((r.uniform(math.pi*.92,math.tau+.25),r.random()**.6) for _ in range(26))]
        for x,y,z,k in sorted(l,key=lambda a:a[2]-a[3]*.4):lit=clamp(.55-(x-50)/U*.6+.35*z);rr=U*.115;c1,c2=wilt(mix('#2a7038','#8cc862',lit)),wilt(mix('#205c2e','#5fa548',lit));g.save();g.translate(x,y);g.rotate(math.degrees((x-50)/U*1.6));q=QPainterPath();[(q.lineTo if n else q.moveTo)(rr*(1+.07*math.sin(n/40*math.tau*9))*math.sin(n/40*math.tau),-rr*.86*(1+.07*math.sin(n/40*math.tau*9))*math.cos(n/40*math.tau)) for n in range(41)];fill(g,q,lin(-rr,-rr,rr,rr,c1,c2));line(g,q,tone(down(c2,.3),.5),.3);g.setBrush(Qt.NoBrush);g.setPen(QPen(tone('#5a3a28',.34),rr*.16));g.drawEllipse(QPointF(0,0),rr*.56,rr*.46);[line(g,ray(0,rr*.35,0,rr*.95,t),tone('#e4f5c4',.45),.3) for t in (-1.2,-.6,0,.6,1.2)];g.restore()
def can(g):
    """The watering can of copper. Its rose is at the left, where the water comes out."""
    cu=lambda x,r:lin(x-r,0,x+r,0,(0,'#8a3f1c'),(.22,'#ffc79c'),(.42,'#d9824f'),(.75,'#a8552a'),(1,'#6a2c12'));line(g,'M69 44C96 40 98 84 74 82',lin(70,40,96,84,'#ffc79c','#b8622f','#7a3517'),3.6);line(g,'M43 40C46 18 66 18 69 40',lin(42,0,70,0,'#ffc79c','#b8622f','#7a3517'),3.2)
    fill(g,'M38 72C26 66 24 52 13 40L18.6 35.6C30 46 32 54 40 58Z',lin(12,34,40,72,'#ffc79c','#c9713e','#8a3f1c'));g.save();g.translate(15.6,37.6);g.rotate(-40);oval(g,0,0,7.6,3.2,lin(-7,0,7,0,'#ffd6b0','#c9713e','#7a3517'));[oval(g,x,y,.6,.5,'#5a2410') for x,y in ((-4,0),(-1.4,-1),(1.4,-1),(4,0),(0,1),(-2.6,1),(2.6,1))];g.restore()
    fill(g,'M36 44H76L74 86Q74 90 70 90H42Q38 90 38 86Z',cu(56,20));oval(g,56,44,20,4.4,lin(36,0,76,0,'#ffd6b0','#c9713e','#8a3f1c'));oval(g,56,44.4,16.4,3.1,'#4a1f0e');line(g,'M37.4 52Q56 57 74.8 52M38 83Q56 88 74 83','#7a351790',1.1);line(g,'M43 50V80','#fff0e09a',2.2)
def droplet(g,x,y,s):fill(g,f'M{x:.2f} {y-4*s:.2f}C{x+1.8*s:.2f} {y-s:.2f} {x+2.4*s:.2f} {y+.4*s:.2f} {x+2.4*s:.2f} {y+1.6*s:.2f} {x+2.4*s:.2f} {y+4.4*s:.2f} {x-2.4*s:.2f} {y+4.4*s:.2f} {x-2.4*s:.2f} {y+1.6*s:.2f} {x-2.4*s:.2f} {y+.4*s:.2f} {x-1.8*s:.2f} {y-s:.2f} {x:.2f} {y-4*s:.2f}Z',lin(x-2*s,y-4*s,x+2*s,y+4*s,'#d8f2fb','#5fb8e0','#2b84b8'))
# The other things of a house
def bucket(g):
    """Something to do in the house: a bucket with suds, and a broom."""
    shade(g,48,92,40,5.4);g.save();g.translate(79,90);g.rotate(9);box(g,-1.9,-84,3.8,64,1.8,lin(-2,0,2,0,'#f0c68c','#c98f4e','#8a5a2a'));fill(g,'M-9.6 -24H9.6L11.6 -17H-11.6Z',lin(-11,0,11,0,'#e8705c','#c9483a','#8f2f26'));fill(g,'M-11.6 -17H11.6L15 1Q0 3.4 -15 1Z',lin(-15,0,15,0,'#f6d48c','#dba94e','#a8772a'));[line(g,f'M{x*.76:.1f} -16.4L{x} {.4+.6*(j%2)}','#8a5a1c70',.6) for j,x in enumerate((-12.4,-9.4,-6.4,-3.2,0,3.2,6.4,9.4,12.4))];g.restore()
    line(g,'M14 45C15 12 65 12 66 45',lin(14,0,66,0,'#7c8a93','#eef3f5','#66747c'),2.4);fill(g,'M12 43H68L62 86Q61 92 55 92H25Q19 92 18 86Z',lin(12,0,68,0,(0,'#2b7f86'),(.24,'#8fd6d6'),(.48,'#49a5a8'),(.8,'#28757b'),(1,'#174b52')));line(g,'M14.4 57Q40 62 65.6 57','#1b5b6260',1.2);oval(g,40,43,28,5.8,lin(12,0,68,0,'#dcefef','#9ccaca','#5a9699'));oval(g,40,44,24.6,4.4,'#2f8a94')
    for x,y,r in ((24,40,6.4),(33,36,8),(43,38.4,8.6),(53,37.6,7),(59,42,4.8),(20,44,4.2),(38,43,7),(49,43.6,6.2),(29,44,5.4)):oval(g,x,y,r,r,glow(x,y,r,(0,'#ffffff'),(.62,'#f3fafc'),(1,'#bcd9e2'),fx=-.3,fy=-.4))
    [oval(g,x-r*.3,y-r*.35,r*.24,r*.16,'#ffffff') for x,y,r in ((33,36,8),(43,38,8),(53,37,7))];line(g,'M23 52 27.4 84','#ffffff7a',2.8)
def letter(g):
    """Bills: some envelopes with a seal, and a pebble so that none flies away."""
    shade(g,51,91,43,5.6)
    for a,c1,c2,dy in ((-9,'#e8cfa2','#c9a670',-7),(7,'#d7e6f4','#a9c2da',-5)):g.save();g.translate(50,60);g.rotate(a);box(g,-39,-27+dy,78,52,2.2,lin(-39,-27,39,25,c1,c2));dy==-5 and [fill(g,f'M{x} {-27+dy}H{x+5}L{x+3} {-23.4+dy}H{x-2}Z',c) for x,c in ((-34,'#d9604f'),(-22,'#4f7fc0'),(-10,'#d9604f'),(2,'#4f7fc0'),(14,'#d9604f'),(26,'#4f7fc0'))];g.restore()
    g.save();g.translate(50,62);g.rotate(-2);box(g,-41,-26.6,82,55,2.6,'#5a3a1430');box(g,-41,-27.6,82,55,2.6,lin(-41,-27,41,28,'#fffdf2','#f8ecd0','#e6d2a6'));fill(g,'M-41 26 -7 -1H7L41 26Q40 27.4 38.4 27.4H-38.4Q-40 27.4 -41 26Z',lin(0,-1,0,27,'#fbf0d6','#ecdab2'));line(g,'M-40 26 -7 -.6M40 26 7 -.6','#a88a5066',.7);fill(g,'M-41 -25Q-41 -27.6 -38.4 -27.6H38.4Q41 -27.6 41 -25L4 5Q0 8 -4 5Z',lin(0,-27,0,7,'#fffef7','#f3e4c2'));line(g,'M-40.6 -24.4 -4 5Q0 8 4 5L40.6 -24.4','#9a7a4466',1);g.restore()
    oval(g,50.4,67,7.4,7,'#5a120c50');oval(g,50,66,7.4,7,glow(48,64,8.4,'#ff9a84','#d2402f','#8f2016'));g.setBrush(Qt.NoBrush);g.setPen(QPen(tone('#6d140cb0'),1));g.drawEllipse(QPointF(50,66),4.5,4.2);line(g,'M48.4 67.6 50 64 51.6 67.6','#ffc4b0a0',.9)
    oval(g,71,86.4,17,5,'#2a1c0c4c');fill(g,'M55 80C54 72 63 67.6 73 68 84 68.4 88 74 87.4 80 87 86 80 88.4 70 88.4 61 88.4 55.6 86 55 80Z',glow(68,76,20,(0,'#8d9aa2'),(.45,'#55626b'),(1,'#232d35'),fx=-.2,fy=-.4));line(g,'M57 75.6C65 72.6 74 81 86.8 76.6','#e4ebee80',1.3);oval(g,66,72.4,6,1.8,'#ffffff50')
def view(g,n):
    """The picture of a postcard, 74 by 46: a sail at sunset, a city by night, a lighthouse."""
    if n==0:g.fillRect(QRectF(0,0,74,46),lin(0,0,0,30,'#f6a15c','#ffd9a0','#ffe9c4'));oval(g,50,24,5,5,'#fff4cf');g.fillRect(QRectF(0,27,74,19),lin(0,27,0,46,'#a48bb0','#6d6390'));[g.fillRect(QRectF(50-w/2,y,w,.8),tone('#ffe9c4',.8)) for y,w in ((29,9),(31.6,7),(34.4,10),(37.6,5))];fill(g,'M16 30H32L29 34H19Z','#3a2f4a');fill(g,'M24 29V14L32 28Z','#4a3c5c');fill(g,'M23 29V17L17 28Z','#5a4a6c')
    elif n==1:
        g.fillRect(QRectF(0,0,74,46),lin(0,0,0,46,'#1d2a5c','#3f4f8c','#7a7fb4'));[oval(g,x,y,.5,.5,'#ffffff') for x,y in ((8,6),(22,10),(40,5),(58,9),(67,4),(33,13))];oval(g,60,10,4,4,'#fff3cf')
        for j,(x,w,h) in enumerate(((2,9,18),(12,7,25),(20,10,15),(31,8,30),(40,10,21),(51,7,27),(59,12,17))):g.fillRect(QRectF(x,46-h,w,h),tone('#1b2348' if j%2 else '#27305e'));[g.fillRect(QRectF(x+1.4+2.4*u,46-h+2+3.4*v,1.2,1.6),tone('#ffd98a')) for u in range(int((w-2)/2.4)) for v in range(int((h-4)/3.4)) if (u*7+v*5+j)%3]
    else:
        g.fillRect(QRectF(0,0,74,46),lin(0,0,0,28,'#6fb6e6','#d4eefa'));g.fillRect(QRectF(0,26,74,20),lin(0,26,0,46,'#4f9fc4','#2f7a9f'));[line(g,f'M{x} {y}H{x+9}','#ffffff70',.6) for x,y in ((6,31),(24,35),(12,40),(34,30))];oval(g,18,10,8,3,'#ffffffd0');oval(g,24,8,6,3,'#ffffffd0');fill(g,'M40 46C44 36 52 32 74 33V46Z',lin(0,32,0,46,'#8d8272','#5a5148'));fill(g,'M55 34 57 13H63L65 34Z',lin(55,0,65,0,'#ffffff','#e2e6e8'));[fill(g,f'M{57-d*.0952*1.05:.2f} {13+d}H{63+d*.0952*1.05:.2f}L{63+(d+4.4)*.1:.2f} {17.4+d}H{57-(d+4.4)*.1:.2f}Z','#d9483a') for d in (2,10.6)];fill(g,'M56.6 13 60 7.6 63.4 13Z','#a83028');g.fillRect(QRectF(58,9.8,4,3.2),tone('#ffe48a'))
def postcard(g,n=0):
    """Somebody to call: a card from a place both know, leaning at the wall."""
    shade(g,52,92,44,5);g.save();g.translate(50,60.6);g.rotate((-3,2.4,-1.8)[n%3]);box(g,-41,-28.6,86,59,2,'#14263a34');box(g,-43,-31,86,59,1.6,lin(-43,-31,43,28,'#ffffff','#f1ece0'));g.save();g.translate(-39.6,-27.6);g.scale(79.2/74,52.2/46);g.setClipRect(QRectF(0,0,74,46));view(g,n%3);g.restore();fill(g,'M-39.6 -27.6H20L-10 24.6H-39.6Z','#ffffff16');g.restore()
def peg(g,x,y,s=1.):
    """A wooden peg with its spring, over a cord at y."""
    g.save();g.translate(x,y);g.scale(s,s);box(g,-2.4,-5.6,5.6,14.6,1.2,'#14263a2c');[box(g,a,-6,2.5,14.6,.9,lin(a,0,a+2.5,0,*c)) for a,c in ((-2.7,('#f6d9a8','#d6a566','#b98246')),(.2,('#e2b67c','#c08a4c','#8f5f2c')))];box(g,-3.1,-.4,6.2,2.1,.8,lin(0,-.4,0,1.7,'#f4f7f8','#97a3a9','#5f6c73'));g.restore()
def cake(g,n=3):
    """A birthday: cream, berries, and candles with stripes."""
    shade(g,50,92,46,5.4);oval(g,50,88.4,45,5.8,lin(5,0,95,0,'#ffffff','#dfe6ea','#9aa9b2'));oval(g,50,87.4,40,4.4,'#7a8a9430');q='M12 60V82C12 91 88 91 88 82V60Z';fill(g,q,lin(12,0,88,0,(0,'#cf8f4e'),(.24,'#f3cb90'),(.6,'#dca25e'),(1,'#9a5f2c')));fill(g,q,grained(.5));fill(g,'M12 73C12 81 88 81 88 73V76.4C88 84.4 12 84.4 12 76.4Z',lin(12,0,88,0,'#c43a4a','#e8596a','#8f2434'))
    fill(g,'M11 57C11 47 89 47 89 57V66Q83 74 79 67 76 62.6 73 68 69 76 64.6 69 61 63.6 57 70 52 78 47.4 70 43 63.6 39.6 69 35 76 31 68 27.4 62.6 24 68 18 74 11 66Z',lin(11,47,89,72,'#ffffff','#fff3ee','#e6cfc8'));oval(g,50,56.4,38.6,8,lin(12,48,88,64,'#ffffff','#fbeee8'));[oval(g,50+36*math.cos(t),56.6+6.6*math.sin(t),2.5,2.4,glow(50+36*math.cos(t),56+6.6*math.sin(t),2.8,'#ff9aa4',('#c4243c','#5a3f9a')[j%3==2],'#6d1022',fx=-.3,fy=-.4)) for j,t in enumerate(k*math.tau/14 for k in range(14))]
    for x,c in ((33,'#e2759b'),(50,'#3f8fd0'),(67,'#1c9a8e')):
        y=30 if x==50 else 33;box(g,x-2.6,y,5.2,56-y,1.4,lin(x-2.6,0,x+2.6,0,'#ffffff','#fff8ee','#d6cbbd'));[fill(g,f'M{x-2.6} {y+4+k*6.4}L{x+2.6} {y+1.4+k*6.4}V{y+4.4+k*6.4}L{x-2.6} {y+7+k*6.4}Z',lin(x-2.6,0,x+2.6,0,up(c,.3),c,down(c,.25))) for k in range(3)];line(g,f'M{x} {y}V{y-3}','#3a2a20',1);n and flame(g,x,y-2,.80)
def suitcase(g):
    """A trip: an old suitcase of leather with seams of thread and corners of brass."""
    c='#a5562c';shade(g,50,92,45,5.6);line(g,'M38 33V26Q38 20 44 20H56Q62 20 62 26V33',lin(38,0,62,0,'#5a2a12','#b56a3a','#5a2a12'),4.6);line(g,'M39.6 27Q40 21.6 45 21.4H55','#ffd0a060',1);box(g,8,32,84,58,7,lin(8,32,92,90,up(c,.34),c,down(c,.36)));q=QPainterPath();q.addRoundedRect(QRectF(8,32,84,58),7,7);fill(g,q,grained(.42));fill(g,q,glow(34,44,58,'#ffffff30','#ffffff00'))
    p=QPen(tone('#f6d9aa'),.8);p.setDashPattern([2.4,1.9]);d=QPainterPath();d.addRoundedRect(QRectF(11.6,35.6,76.8,50.8),4.6,4.6);g.strokePath(d,p);line(g,'M8.6 58H91.4','#3a180a90',1.4);line(g,'M8.6 59.2H91.4','#ffcf9a40',.7)
    for x in (24,67):box(g,x+1,32,9,58.4,1,'#2a100630');box(g,x,31.4,9,59,1,lin(x,0,x+9,0,down(c,.40),down(c,.14),down(c,.48)));box(g,x-1,52.6,11,9.6,1.8,'#2a100650');box(g,x-1,51.8,11,9.6,1.8,lin(x,52,x+10,62,'#fff0c0','#dba948','#8a5a1c'));box(g,x+2.2,54.4,4.6,4.4,.9,'#5a300f')
    for x,y,a in ((8,32,0),(92,32,90),(92,90,180),(8,90,270)):g.save();g.translate(x,y);g.rotate(a);fill(g,'M0 15V7Q0 0 7 0H15Q13 13 0 15Z',lin(0,0,13,13,'#fff0c0','#dba948','#8f5c1e'));oval(g,5.4,5.4,1,1,'#6a4010');g.restore()
def memo(g,n=0):
    """Something of somebody's own: a note on the wall with a red pin."""
    a=('#ffe27a','#bfe6d4','#ffc9b4')[n%3];g.save();g.translate(50,56);g.rotate((-4,3,-2)[n%3]);fill(g,'M-30 -30H34V26L24 38H-30Z','#14202c30');fill(g,'M-32 -33H32V23L21 34Q-6 32 -32 34Z',lin(-32,-33,32,34,up(a,.35),a,down(a,.14)));fill(g,'M32 23 21 34Q22.6 26 19.4 21.6 26 24.4 32 23Z',lin(20,22,30,34,up(a,.5),down(a,.20)));[line(g,f'M-22 {y}Q{x/2-11} {y-1.4} {x} {y-.4}',tone(down(a,.62),.8),2.2) for y,x in ((-10,18),(1,10),(12,15))];g.restore();oval(g,53,29.6,9,4,'#3a200c4c');line(g,'M50 27 47.4 31','#8d999f',1.6);oval(g,51,23,8.4,8,glow(51,23,9,(0,'#ffb3a4'),(.45,'#e2513a'),(1,'#8f2016'),fx=-.34,fy=-.4));oval(g,48.4,20,2.4,1.6,'#ffffffa0')
# The week: a washing line. The longer something takes, the larger the piece that hangs there; a meeting is a ribbon, a holiday a gold star.
DYES=(('#ee8a70','#fde6dc'),('#f0b84c','#fff4d8'),('#4faea2','#e0f4ee'),('#6d9fd9','#e8f1fd'),('#a78cd2','#f2eafc'),('#8cba60','#f1f8e2'),('#e58ba9','#ffe9f1'),('#f4e7d2','#cf8558'),('#54749f','#e1eaf6'))
PIECE=dict(sock=(40,72,(.45,)),cloth=(62,60,(.09,.91)),shirt=(96,90,(.29,.71)),trousers=(62,114,(.14,.86)),towel=(64,126,(.10,.90)),sheet=(118,138,(.05,.5,.95)),ribbon=(34,60,()),star=(46,64,()),tag=(44,64,(.5,)))
Wear=namedtuple('Wear','shape w h pegs tone print seed')
@lru_cache(400)
def wear(id,kind,mins):
    """The piece for something of a day, the same one as in the planner."""
    h=fnv(id);h=(h^h>>13)*0x5bd1e995&0xffffffff;n=h^h>>15;what='ribbon' if kind=='meeting' else 'star' if kind=='day' else 'tag' if kind=='due' else 'sock' if mins<=10 else 'cloth' if mins<=20 else ('trousers' if n%5==3 else 'shirt') if mins<=45 else 'towel' if mins<=75 else 'sheet';w,tall,pegs=PIECE[what]
    if what=='ribbon':tall=round((50+30*clamp(mins/60)+26*clamp((mins-60)/90))/4)*4
    return Wear(what,w,tall,pegs,0 if kind in ('meeting','day','due') else (n>>5)%9,(n>>11)%4,(n>>17)%3)
def folds(l):
    """How the cloth lies: folds run down, fan out from the pegs and hang in a bow between them."""
    r=random.Random(l.seed*31+len(l.shape)*7+3);a=[r.random()*math.tau for _ in range(4)];f=(2.3,3.9,6.1) if l.w>100 else (1.5+r.random()*.4,2.6+r.random()*.5,4.3) if l.w>50 else (1,1.8,3);tall=l.h/l.w
    def z(u,v):
        s=u+.035*math.sin(v*4.2+a[3]);n=smooth(clamp(v*1.35+.06))*(.50*math.cos(math.tau*f[0]*s+a[0])+.36*math.cos(math.tau*f[1]*s+a[1])+.12*math.cos(math.tau*f[2]*s+a[2]));y=v*tall
        for q in l.pegs:x=u-q;n+=.62*math.cos(math.atan2(x,y+.015)*6.4+a[1]*.2)*math.exp(-3.6*math.hypot(x,y+.015))
        for p,b in zip(l.pegs,l.pegs[1:]):
            k=(u-p)/(b-p)
            if 0<k<1:bow=4*k*(1-k);n+=.40*bow*math.cos((y-.16*bow)*26)*math.exp(-y*5.2)
        return n
    return z
@lru_cache(40)
def creases(shape,seed):
    """The light on those folds."""
    l=Wear(shape,*PIECE[shape],0,0,seed);z=folds(l);k=.35 if shape=='tag' else 1.;e=.02
    def at(u,v):a=z(u,v);b=k*(4.6*(z(u+e,v)-a)/e/l.w+2.4*(z(u,v+e)-a)/e/l.h+.10*a-.03);return max(-.66,min(.52,b*(.62 if b<0 else .50)))
    return points(24,28,at)
def outline(l,z):
    """The edge of a piece, from its upper left corner."""
    w,h=l.w,l.h;q=QPainterPath()
    def s(d):
        """Written in shares of its width and height."""
        return QTransform.fromScale(w/100,h/100).map(way(d))
    if l.shape=='shirt':return s('M37.5 1.5C42 14 58 14 62.5 1.5 69 3 75 5 79 10 88 20 95 33 98.5 45.5 94 50 88 52.5 82.5 53 80 45 77.5 40 75.5 36 76.5 55 76 78 77.2 96Q68 98.5 60 96.4 50 94.6 41 97 32 98.6 22.8 96C24 78 23.5 55 24.5 36 22.5 40 20 45 17.5 53 12 52.5 6 50 1.5 45.5 5 33 12 20 21 10 25 5 31 3 37.5 1.5Z')
    if l.shape=='trousers':return s('M7 1Q50 4.5 93 1C99 22 98 60 94.5 97.5Q76 99.6 57.5 97.6C55.5 72 54 52 50 38 46 52 44.5 72 42.5 97.6Q24 99.6 5.5 97.5C2 60 1 22 7 1Z')
    if l.shape=='sock':return s('M20 1.5Q45 4.5 70 1.5C70 25 66 42 69 54 75 64 99 70 98.5 85 97 98.5 78 100 60 98.5 42 97.5 20 94 15.5 80 12 66 23 52 21.5 36Z')
    if l.shape=='tag':return s('M26 3H74L97 20 95 97 5 98.5 3 20Z')
    def top(u):
        p=l.pegs
        if u<p[0]:return (p[0]-u)*w*.42
        if u>p[-1]:return (u-p[-1])*w*.42
        return next((4*(k:=(u-a)/(b-a))*(1-k)*w*(b-a)*.095 for a,b in zip(p,p[1:]) if a<=u<=b),0.)
    q.moveTo(0,top(0));[q.lineTo(w*n/24,top(n/24)) for n in range(1,25)];[q.lineTo(w-1.6*math.sin(math.pi*n/8),lerp(top(1),h-2.6,n/8)) for n in range(1,9)];[q.lineTo(w*n/24,h-2.6+2.6*z(n/24,1)) for n in range(24,-1,-1)];[q.lineTo(1.6*math.sin(math.pi*n/8),lerp(top(0),h-2.6,n/8)) for n in range(7,0,-1)];q.closeSubpath();return q
def pattern(g,l,a,b,deep):
    """Prints and seams: what makes it a shirt, a towel or a sock."""
    w,h,p=l.w,l.h,l.print;bar=lambda y,t,c:g.fillRect(QRectF(-4,y,w+8,t),tone(c));post=lambda x,t,c:g.fillRect(QRectF(x,-4,t,h+8),tone(c));pick=b;steps=lambda a_,e,d:[a_+d*n for n in range(int((e-a_)/d)+1)]
    def stitch(d,c=None):q=QPen(tone(c or deep,.55),.9);q.setDashPattern([2.4,1.7]);g.strokePath(way(d),q)
    if l.shape=='shirt':
        if p==0:[bar(y,4.6,pick) for y in steps(h*.12,h,10.5)]
        if p==2:[oval(g,x,y,1.5,1.5,pick) for n,y in enumerate(steps(h*.1,h,9)) for x in steps((n%2)*4.5+2,w,9)]
        if p==1:box(g,w*.565,h*.33,w*.125,h*.15,2,mix(a,b,.45))
        if p==3:bar(h*.33,3.4,b);bar(h*.385,3.4,b)
        fill(g,f'M{w*.375} {h*.015}C{w*.42} {h*.14} {w*.58} {h*.14} {w*.625} {h*.015}L{w*.60} {h*-.02}H{w*.40}Z',mix(a,'#26203a',.36));line(g,f'M{w*.365} {h*.012}C{w*.41} {h*.165} {w*.59} {h*.165} {w*.635} {h*.012}',up(b if p in (0,2) else a,.25),2.6);line(g,f'M{w*.79} {h*.10}Q{w*.735} {h*.24} {w*.755} {h*.37}M{w*.21} {h*.10}Q{w*.265} {h*.24} {w*.245} {h*.37}',tone(deep,.40),1.1);stitch(f'M{w*.23} {h*.925}H{w*.77}')
    elif l.shape=='trousers':bar(-1,h*.06,mix(a,b,.18));line(g,f'M0 {h*.06}H{w}M{w*.5} {h*.06}V{h*.38}M{w*.14} {h*.06}Q{w*.17} {h*.15} {w*.02} {h*.19}M{w*.86} {h*.06}Q{w*.83} {h*.15} {w*.98} {h*.19}',tone(deep,.45),1.2);oval(g,w*.5,h*.031,2,2,'#e9c98a');stitch(f'M{w*.04} {h*.935}H{w*.45}M{w*.55} {h*.935}H{w*.96}','#f4d9a0')
    elif l.shape=='sock':
        if p%2==0:[bar(y,4,pick) for y in steps(h*.17,h*.60,8.4)]
        c=mix(a,deep,.35) if p==1 else b;g.save();g.translate(w*.98,h*.86);g.rotate(-17);oval(g,0,0,w*.24,h*.20,c);g.restore();g.save();g.translate(w*.12,h*.84);g.rotate(28);oval(g,0,0,w*.23,h*.14,c);g.restore();bar(-2,h*.145,mix(a,b,.55));[g.fillRect(QRectF(x,0,.8,h*.125),tone(deep,.24)) for x in steps(w*.18,w*.74,2.6)]
    elif l.shape=='cloth':
        if p==0:[post(x,6,tone(b,.62)) for x in steps(5,w,12)];[bar(y,6,tone(b,.62)) for y in steps(4,h,12)]
        if p==1:bar(h*.10,2.8,b);bar(h*.84,2.8,b);post(w*.10,2.8,b);post(w*.86,2.8,b)
        if p==2:[oval(g,x,y,1.8,1.8,b) for n,y in enumerate(steps(7,h,9)) for x in steps((n%2)*5+4,w,10)]
        if p==3:[post(x,3,b) for x in steps(4,w,8.5)]
        stitch(f'M3 {h-6.4}H{w-3}')
    elif l.shape=='towel':
        y=h*.72;p==3 and [post(x,4,b) for x in steps(5,w,10)];bar(y,3,b);bar(y+5.5,8,b);bar(y+16,3,b);p==1 and (bar(h*.13,3,b),bar(h*.18,1.6,b));bar(h-7,9,b);[g.fillRect(QRectF(x,h-6.4,.7,9),tone(deep,.35)) for x in steps(1,w,2.4)]
    elif l.shape=='sheet':
        if p%2==0:[(post(x,6,tone(b,.75)),post(x+8,1.6,tone(b,.75))) for x in steps(7,w,19)]
        else:[([oval(g,x+2.6*math.cos(k*math.tau/5),y+2.6*math.sin(k*math.tau/5),2,2,b) for k in range(5)],oval(g,x,y,1.4,1.4,'#f2c14e')) for n,y in enumerate(steps(13,h,17)) for x in steps((n%2)*10+7,w,20)]
        bar(h-15,1.4,tone(deep,.28))
    elif l.shape=='tag':[line(g,f'M{w*.18} {h*y}H{w*(.6 if y>.6 else .82)}','#8a5a2c80',1.8) for y in (.46,.58,.70)];oval(g,w*.5,h*.29,w*.10,w*.10,'#c8553f')
def ribbon(g,l):
    """A bow of satin with two long ends."""
    w,h=l.w,l.h;x=w/2;a,b,c=('#0d4a45','#1f8478','#7fd6c6')
    for d,n in ((-1,1.),(1,.86)):
        e=h*n;q=way(f'M{x} 9C{x+d*7} {e*.28:.1f} {x+d*1} {e*.46:.1f} {x+d*7} {e*.70:.1f} {x+d*9} {e*.80:.1f} {x+d*8} {e*.92:.1f} {x+d*11} {e:.1f}L{x+d*6} {e-3:.1f} {x+d*2.6} {e+1.4:.1f}C{x+d*1} {e*.88:.1f} {x+d*1.6} {e*.78:.1f} {x-d*.4} {e*.68:.1f} {x-d*5.4} {e*.46:.1f} {x-d*1} {e*.28:.1f} {x-d*2} 9Z');fill(g,q,lin(0,6,0,e,(0,a),(.16,b),(.30,c),(.44,b),(.60,a),(.78,b),(.88,c),(1,b)));line(g,q,'#0a3a3666',.6)
    for d in (-1,1):fill(g,f'M{x} 7C{x+d*4} -3 {x+d*15} -5 {x+d*16} 2 {x+d*17} 11 {x+d*8} 13 {x} 7Z',lin(x,-3,x+d*14,12,(0,a),(.35,b),(.60,c),(1,b)));fill(g,f'M{x+d*3} 6C{x+d*7} 1 {x+d*12} 0 {x+d*12.6} 3 {x+d*12.6} 8 {x+d*7} 8.4 {x+d*3} 6Z',tone(a,.72))
    box(g,x-3.8,2.4,7.6,8.6,3,lin(x-4,2,x+4,11,c,b,a))
def goldstar(g,l):
    """A holiday or a birthday."""
    R=l.w*.46;x=l.w/2;y=l.h-R;line(g,f'M{x} 0V{y-R}','#8a6a3a',1.1);at=lambda j:(lambda r,a:QPointF(x+r*math.cos(a),y+r*math.sin(a)))(R*.47 if j%2 else R,-math.pi/2+j*math.tau/10)
    for j in range(10):q=QPainterPath(QPointF(x,y));q.lineTo(at(j));q.lineTo(at(j+1));q.closeSubpath();fill(g,q,mix('#d99022' if j%2 else '#e9ab38','#fff0b8',(math.cos(-math.pi/2+(j+.5)*math.tau/10+math.pi*.75)*.5+.5)*.85))
def garment(g,l):
    """A piece as it hangs there, without its pegs."""
    if l.shape=='ribbon':ribbon(g,l);return
    if l.shape=='star':goldstar(g,l);return
    a,b=('#e7c793','#fff0d2') if l.shape=='tag' else DYES[l.tone];deep=mix(a,'#1d1a3a',.55);q=outline(l,folds(l));fill(g,q,lin(0,0,l.w*.7,l.h,(0,up(a,.16)),(.6,a),(1,mix(a,'#3a2a5a',.10))));g.save();g.setClipPath(q);pattern(g,l,a,b,deep);g.restore();fill(g,q,over(creases(l.shape,l.seed),0,0,l.w,l.h));line(g,q,tone(deep,.34),1.1)
def hung(l,s,z):
    """A piece on the line with its pegs and its shadow, made small by s. Gives the picture and how far its corner lies from the place on the cord where it begins."""
    m=7
    def fn(g):
        g.translate(m,m);g.scale(s,s);q=outline(l,folds(l)) if l.shape not in ('ribbon','star') else None
        if q:[fill(g,q.translated(3+j*.8,5+j*1.6),'#26476a12') for j in range(5)]
        garment(g,l);[peg(g,l.w*u,2,1.5) for u in l.pegs]
    return made(('hung',l,round(s,3)),l.w*s+2*m,l.h*s+2*m+4,z,fn),m
def robin(g,s=1.):
    """A small bird. It sits where a day is free."""
    line(g,'M-1.6 -.4 -2 1.4M1.4 -.4 1.2 1.4','#6a4a2a',.7);fill(g,'M-6 -4C-10 -3.4 -13 -1.4 -15.4 .6 -12 .4 -8 0 -4 -1.4Z',lin(-15,0,-4,0,'#5a4632','#8a6c4c'));fill(g,'M-7 -4.4C-6.6 -9.4 -2.6 -13.4 2 -13.4 6 -13.4 7.6 -10.6 7 -8 6.6 -3 3.4 0 -.6 0 -4.4 0 -7 -1.4 -7 -4.4Z',lin(-6,-13,4,0,'#a88862','#8a6c4c','#d8c8ae'));fill(g,'M7 -8.6C7.2 -4 4.2 -.4 1 -.6 -1.4 -2.8 -.2 -7 2 -10 4 -12 6.6 -11 7 -8.6Z',lin(2,-11,3,0,'#f0763c','#e2622e','#f4b98a'));fill(g,'M-5.6 -6C-3 -8.6 .4 -7.4 .8 -5.4 -.6 -2.8 -4.8 -2 -7.6 -2.6Z',lin(-6,-8,0,-2,'#7a5e40','#54402a'));fill(g,'M6.8 -10.6 10 -9.4 6.9 -8.5Z','#4a3a2c');oval(g,4.4,-10.2,.95,.95,'#1a120c');oval(g,4.7,-10.5,.32,.32,'#ffffff')
def rope(p,pts):
    """The cord between the posts, twisted from two strands."""
    q=QPainterPath(QPointF(*pts[0]));[q.lineTo(x,y) for x,y in pts[1:]];line(p,q.translated(.6,3),'#26476a26',2);line(p,q,'#8f6335',2.3);line(p,q.translated(0,-.35),'#d9ae72',1.3);k=QPen(tone('#8a5c2c',.75),1.5);k.setDashPattern([.7,1.7]);k.setCapStyle(Qt.FlatCap);p.strokePath(q,k)
def mast(g,h):
    """A wooden post with the wheel the cord runs over."""
    box(g,2.4,1.2,8.6,h,3,'#26476a24');box(g,1,0,8.4,h,3,lin(1,0,9.4,0,(0,'#8a5a30'),(.3,'#cf9860'),(.6,'#b57c46'),(1,'#6f4522')));r=random.Random(5);[line(g,f'M{x:.1f} {y:.1f}V{y+n:.1f}',c,.5) for x,y,n,c in ((r.uniform(2,8.6),r.uniform(2,h-26),r.uniform(8,24),r.choice(('#5a341870','#efc99258'))) for _ in range(int(h/7)))];[(oval(g,x,y,1.5,2.4,'#5a341890'),oval(g,x,y,.7,1.2,'#3a200c')) for x,y in ((4,h*.42),(6.4,h*.78))]
# How they stand and move
def wall(w,x,y,wide_,tall,r=20,board=0):
    """Light from a window on the wall of a card, and a board of oak that comes in from the right, so long, for a thing to stand on."""
    night=w.night
    def fn(g):
        q=QPainterPath();q.addRoundedRect(QRectF(0,0,wide_,tall),r,r);g.setClipPath(q);X=wide_-min(wide_*.60,150)
        for j in range(2):
            for k in range(2):u,v=X+j*58+k*14,44+k*58;fill(g,f'M{u} {v}H{u+52}L{u+65} {v+53}H{u+13}Z',lin(0,v,0,v+53,*(('#a9c2ff16','#a9c2ff08') if night else ('#ffffff66','#ffffff2c'))))
        if board:shade(g,wide_-board*.42,tall-8,board*.62,9,'#000000' if night else '#3a2a18',.34);g.translate(wide_-board,tall-25);b=QPainterPath();b.addRoundedRect(QRectF(0,0,board+9,12),2,2);g.setClipPath(b,Qt.IntersectClip);plank(g,board+9,12);night and g.fillRect(QRectF(0,0,board+9,12),tone('#0c1428',.34))
    lay(w.p,made(('wall',wide_,tall,r,board,night),wide_,tall,w.z,fn),x,y)
class Pour:
    """The can comes, tilts, waters the plant and goes."""
    LONG=2.05
    def __init__(s,dry):s.t=0.;s.states=[a for a in (1.,.75,.5,.25,0.) if a<=dry] or [0.];s.ready=0
    def step(s,dt):s.t+=dt;return s.t<s.LONG
    def plant(s,w,x,floor,size,args,lean=0.):
        """The plant gets up while it drinks. Its pictures are made one after the other, before they are needed."""
        l=s.states;s.ready=min(len(l),s.ready+1);k=smooth((s.t-.85)/.85)*(len(l)-1);n=min(int(k),len(l)-1);f=k-n;o=w.p.opacity()
        if n<len(l)-1:s.ready<len(l) and thing('plant',size,w.z,l[s.ready],*args);w.put('plant',x,floor,size,l[n],*args,lean=lean);w.p.setOpacity(o*smooth(f*1.6));f>.01 and w.put('plant',x,floor,size,l[n+1],*args,lean=lean);w.p.setOpacity(o)
        else:w.put('plant',x,floor,size,l[-1],*args,lean=lean)
    def can(s,w,x,soil,size,out):
        """x, soil: the place that gets the water. out: how far away the can waits."""
        t=s.t;k=soft(t/.42)*(1-smooth((t-1.62)/.40));a=30*smooth((t-.32)/.22)*(1-smooth((t-1.36)/.24));c=size/100;p=w.p;pm,m=thing('can',size,w.z);X=x+31*c*1.55+(1-k)*out;Y_=soil-21-10*(1-smooth((t-.32)/.22)*(1-smooth((t-1.36)/.24)));turned(p,pm,w.z,X,Y_,-a,ax=(m+56*c)/(size+2*m),ay=(m+64*c)/(size+2*m))
        b=math.radians(-a);u,v=-42*c,-28*c;rx,ry=X+u*math.cos(b)-v*math.sin(b),Y_+u*math.sin(b)+v*math.cos(b)
        for n in range(26):
            q=t-.56-n*.031
            if 0<q<.26 and a>20:h=20*q+190*q*q;h<soil-ry+3 and droplet(p,rx-1+((n*7)%9-4)*.9-6*q,ry+h,.42+.06*(n%3))
class Rise:
    """A balloon that climbs with every step that is done: the burner flares, a bag of sand falls."""
    def __init__(s,share):s.u=Spring(share,.002);s.w=Spring(0,.03);s.fire=0.;s.bags=[]
    def set(s,share,live=True):
        if share==s.u.to:return
        if not live:s.u.snap(share);return
        if share>s.u.to:s.fire=1.7;s.bags.append([0.,0.,0.]);s.w.vel+=26
        s.u.to=share
    def step(s,dt):
        s.fire=max(0,s.fire-dt);s.u.step(dt,'soft',.42,'Subtle');s.w.step(dt,'pop',.34,'Subtle')
        for a in s.bags:a[0]+=dt;a[2]+=420*dt;a[1]+=a[2]*dt
        s.bags=[a for a in s.bags if a[0]<1.5];return bool(s.fire or s.bags) or s.u.moving or s.w.moving
    def rest(s):s.fire=0.;s.bags=[];s.u.snap();s.w.snap(0)
    def paint(s,w,x,low,high,size,n,left):
        """low, high: where its basket is with nothing and with everything done. left: how many steps are still to do."""
        p=w.p;y=lerp(low,high,clamp(s.u.v));far=clamp((low-y)/max(1,low-high));night=int(w.night);bags=min(3,left);shade(p,x+far*7,low+1,size*lerp(.17,.25,far),size*lerp(.030,.040,far),'#000000' if night else '#14263c',lerp(.46,.20,far));a=s.w.v*.10;o=p.opacity();go=lambda f:w.put('balloon',x,y,size,n,bags,f,night,angle=a);go(0.)
        if s.fire:p.setOpacity(o*smooth(s.fire/.5)*(.80+.20*math.sin(s.fire*41)));go(1.);p.setOpacity(o)
        c=size/100
        for t,fall,_ in s.bags:Y_=min(y-8*c+fall,low-8*c);p.setOpacity(o*clamp((1.5-t)*3));sack(p,x+(bags-1)*3.6*c+7.2*c,Y_,c)
        p.setOpacity(o)
MOODS=(('#6d86ad','#46608a'),('#9fa6d8','#7078b8'),('#f6cf7c','#dda245'),('#f59a7a','#dc6550'),('#f27394','#c93f6c'))
FEEL='Low','A bit low','Even','Good','Very good'
def blob(g,j=3):
    """A soft body in the colour of a mood, with its face. It fills a box of 100."""
    a,b=MOODS[j];X,Y,R=50,50,44.;m=j/2-1;oval(g,X,Y,R,R,glow(X,Y,R*1.25,(0,up(a,.55)),(.42,a),(1,b),fx=-.27,fy=-.34));q=QPainterPath();q.addEllipse(QPointF(X,Y),R,R);g.save();g.setClipPath(q);shade(g,X+R*.1,Y+R,R*.95,R*.4,'#ffffff',.28);g.restore();g.save();g.translate(X-R*.40,Y-R*.52);g.rotate(-34);oval(g,0,0,R*.19,R*.105,'#ffffffa0');g.restore()
    for s in (-1,1):oval(g,X+s*R*.29,Y-R*.05,R*.082,R*.115,'#2a1820');oval(g,X+s*R*.29+R*.025,Y-R*.09,R*.03,R*.03,'#ffffff');j>2 and oval(g,X+s*R*.52,Y+R*.17,R*.12,R*.075,'#ff787859')
    line(g,f'M{X-R*.21:.2f} {Y+R*(.28-.05*m):.2f}Q{X} {Y+R*(.28+.26*m):.2f} {X+R*.21:.2f} {Y+R*(.28-.05*m):.2f}','#2a1820',R*.066)
def feeling(g,j=3):shade(g,50,91,34,5,'#6b2a1f',.30);g.save();g.translate(9,9);g.scale(.82,.82);blob(g,j);g.restore()
def nightsky(g):
    """Sleep: the moon and two paper stars on their threads."""
    [line(g,d,'#d6dbff8c',1.1) for d in ('M20 2V47','M82 2V26','M54 2V26')];line(g,'M6 4Q50 -2 94 3','#8d7fb8',3);star(g,20,58,12);star(g,82,36,11);oval(g,53,56,38,38,glow(53,56,38,'#ffe39c66','#ffe39c00'));crescent(g,54,55,23)
def reed(g):
    """The year, for a small place: a handful of its stems."""
    for n,(x,h,c) in enumerate(((14,40,'#9fa6d8'),(24,58,'#e6b450'),(34,50,'#ee8263'),(44,74,'#ee8263'),(54,62,'#e0577f'),(64,70,'#e6b450'),(74,46,'#6d86ad'),(84,56,'#9fa6d8'))):b=4*math.sin(n*1.3);line(g,f'M{x} 92Q{x} {92-h*.55:.1f} {x+b:.1f} {92-h}',c,3);oval(g,x+b,92-h-3,2.8,8,c)
THINGS=dict(clock=clockwork,hourglass=hourglass,moon=moon,star=star,sun=sun,cloud=cloud,gift=gift,cake=cake,balloon=balloon,dandelion=dandelion,notebook=notebook,pad=pad,shoe=shoe,bottle=bottle,book=book,candle=candle,jar=jar,plant=plant,letter=letter,postcard=postcard,suitcase=suitcase,bucket=bucket,memo=memo,can=can,marble=marble,feeling=feeling,nightsky=nightsky,reeds=reed)
def thing(name,size,z,*args):
    """The picture of a thing for a box of this size, with a little room around it for its light."""
    m=.12*size
    def fn(g):g.translate(m,m);g.scale(size/100,size/100);THINGS[name](g,*args)
    return made((name,size,*args),size+2*m,size+2*m,z,fn),m
# What a page is made of
def look(k):
    """The colours of the notch as the pages use them: its ground, its ink, its quiet ink, and whether it is dark."""
    bg,fg,mut=(QColor(a).name() for a in (k.bg,k.fg,k.mut));return bg,fg,legible(mut,bg,fg),light(bg)<.18
class Sheet:
    """One picture of the tab: what it is painted on, and the parts every page is made of. x and y are always counted from the corner of the notch."""
    def __init__(s,i,p,k,t,live):
        s.i,s.p,s.k,s.t,s.live=i,p,k,t,live;s.z=round(p.deviceTransform().m11(),4);s.bg,s.fg,s.mut,s.night=look(k);s.hit=k.hit
    def warm(s,key):return k.warm(key) if (k:=s.k) and key else 0.
    def down(s,key):return bool(key) and getattr(s.i,'pressed','')==key
    def card(s,x,y,w,h,name,key='',r=18):
        """A card in its colour. With a key it can be pressed, and answers the pointer."""
        c=pal(name,s.night);z=s.z;m=1 if s.night else 14
        def fn(g):
            a,b=round(w*z)/z,round(h*z)/z;g.translate(m,m)
            if not s.night:   # On a bright notch a card lies a little above its ground.
                for j in range(9):d=j*1.15;box(g,3-d*.55,6-d*.2,a-6+1.1*d,b-6+d*1.05,r+d*.4,'#1c334007')
            dx,dy=.208*(a*.208+b*.978)/2,.978*(a*.208+b*.978)/2;q=QPainterPath();q.addRoundedRect(QRectF(0,0,a,b),r,r);fill(g,q,lin(a/2-dx,b/2-dy,a/2+dx,b/2+dy,*c.stops));e=QPainterPath();e.addRoundedRect(QRectF(.5,.5,a-1,b-1),r-.5,r-.5);line(g,e,lin(0,0,0,b,(0,'#ffffff2e' if c.night else '#ffffffb0'),(.35,'#ffffff12' if c.night else '#ffffff30'),(1,'#ffffff08' if c.night else '#1b283010')),1)
        lay(s.p,made(('card',name,w,h,r,s.night),w+2*m,h+2*m,z,fn),x-m,y-m)
        if key:
            s.hit(key,x,y,w,h);a=s.warm(key)
            if a>.01:g=QPainterPath();g.addRoundedRect(QRectF(x+.75,y+.75,w-1.5,h-1.5),r-.75,r-.75);fill(s.p,g,tone('#ffffff',a*(.06 if c.night else .22)));line(s.p,g,tone(c.ink,.42*a),1.5)
        return c
    def tile(s,x,y,w,h,card,key,name,say='',bold=False):
        """A small card with its name at the foot, on two lines when it needs them, and its state below. Gives back its colours and where the words begin. What does not fit stands in the tip."""
        c=s.card(x,y,w,h,card,key,16);tall=h>120;pad=14 if tall else 10;room=w-2*pad+3;n=len(broken(name,room,TEXT,True,False,2));say=tight(say,SMALL,room);m=0 if not say else min(2,len(broken(say,room,SMALL,bold,False,2))) if tall else int(n<2);top=y+h-(14 if tall else 8)-(17*n+16*m if tall else 34 if n+m>1 else 17);e=s.name(x+pad,top,room,name,c,2)
        if m:s.note(x+pad,e,room,say,c,m,bold=bold)
        elif say:cut.append((QRectF(x,y,w,h),f"{name.rstrip('.')}: {say}"))
        return c,top
    def stand(s,name,x,y,w,top,*args,hop=0.):
        """The thing of a tile, above its words."""
        if top-y>90:size=min(w-20,top-y-12,126);s.put(name,x+w/2,top-8,size,*args,hop=hop)
        else:size=min(52,(top-y-9)/.86)*(.9 if name=='nightsky' else 1);s.put(name,x+8+size/2,top-(3 if name=='nightsky' else 4),size,*args,hop=hop)
    def title(s,x,y,w,text,c,most=1):return flow(s.p,x,y,w,text,BIG,c.ink,head=True,most=most,step=24)
    def name(s,x,y,w,text,c,most=1,side='left'):return flow(s.p,x,y,w,text,TEXT,c.ink,True,most=most,step=17,side=side)
    def note(s,x,y,w,text,c,most=1,side='left',bold=False):return flow(s.p,x,y,w,text,SMALL,c.ink if bold else c.soft,bold,most=most,step=16,side=side)
    def pill(s,key,x,y,text,ground,ink,w=0,h=30,sign=''):
        """What can be pressed: a round ground with a word on it."""
        n=w or max(48,wide(text,SMALL,True)+(30 if h>=30 else 24)+(18 if sign else 0));d=1.2 if s.down(key) else 0;box(s.p,x+d,y+d,n-2*d,h-2*d,h/2-d,ground);at=x+(n-wide(text,SMALL,True)-(18 if sign else 0))/2
        if sign:s.sign(sign,at+6,y+h/2,ink);at+=18
        say(s.p,at,y,n,h,text,SMALL,ink,True);s.hit(key,x,y-(28-h)/2 if h<28 else y,n,max(28,h));return n
    def go(s,key,x,y,text,c,w=0,h=30,right=False,sign=''):
        """The one main button of a page. right: x is where it ends. sign: a tick says that a press marks it as done."""
        n=w or max(48,wide(text,SMALL,True)+30+18*bool(sign));return s.pill(key,x-n if right else x,y,text,mix(c.main,'#7fa0ae',.30*s.warm(key)),c.onmain,n,h,sign)
    def soft(s,key,x,y,text,c,w=0,h=30,right=False,on=False,sign=''):
        """A quiet button. on: it is the one that is chosen."""
        n=w or max(44,wide(text,SMALL,True)+26+18*bool(sign));return s.pill(key,x-n if right else x,y,text,GREEN if on else tone(c.ink,.12+.09*s.warm(key)),'#ffffff' if on else c.ink,n,h,sign)
    def round(s,key,x,y,sign,r=15,c=None):
        """A white round button with a sign: more, less, close. x, y: its middle."""
        d=s.down(key);a=s.warm(key);oval(s.p,x,y+1,r,r,'#0b1a2420');oval(s.p,x,y,r-d,r-d,mix('#eef3f4','#ffffff',a));s.sign(sign,x,y,'#1b2830');n=max(14,r);s.hit(key,x-n,y-n,2*n,2*n)
    def sign(s,what,x,y,c):
        d={'+':'M-4.6 0H4.6M0 -4.6V4.6','-':'M-4.6 0H4.6','x':'M-3.8 -3.8 3.8 3.8M3.8 -3.8 -3.8 3.8','ok':'M-5 .4 -1.6 3.8 5 -3.6','play':'M-2.6 -4.4 4.4 0 -2.6 4.4Z','undo':'M-2.2 -5.4 -5 -2.6 -2.2 .2M-4.8 -2.6H1.4Q4.8 -2.6 4.8 1 4.8 4.4 1.4 4.4H-2.6','pen':'M-4.4 4.4 -3.6 1.4 2.6 -4.8 4.8 -2.6 -1.4 3.6Z','out':'M1 -4.8H4.8V-1M4.8 -4.8 -.6 .6M-1.4 -3.6H-3.4Q-4.6 -3.6 -4.6 -2.4V3.4Q-4.6 4.6 -3.4 4.6H2.4Q3.6 4.6 3.6 3.4V1.4'}[what];s.p.save();s.p.translate(x,y);line(s.p,d,c,1.8);s.p.restore()
    def tick(s,key,x,y,on,c,ring='',r=11,part=1.):
        """A ring to tick. part: how far the sign in it is written."""
        a=s.warm(key);tint=mix(ring or GREEN,c.ink,.30) if ring else GREEN;dark=c.night;tint=mix(tint,'#ffffff',.40) if dark and not on else tint
        if on:oval(s.p,x,y,r,r,tint);s.p.save();s.p.translate(x,y);s.p.scale(r/11,r/11);q=QPainterPath(QPointF(-4.6,.5));k=clamp(part*1.0);q.lineTo(lerp(-4.6,-1.5,clamp(k/.36)),lerp(.5,3.5,clamp(k/.36)));k>.36 and q.lineTo(lerp(-1.5,4.7,(k-.36)/.64),lerp(3.5,-3.5,(k-.36)/.64));line(s.p,q,'#16222b' if dark and ring else '#ffffff',2);s.p.restore()
        else:a and oval(s.p,x,y,r,r,tone(c.ink,.14*a));s.p.setBrush(Qt.NoBrush);s.p.setPen(QPen(tone(mix(tint,c.ink,.25+.5*a)),1.8));s.p.drawEllipse(QPointF(x,y),r-.9,r-.9)
        if key:s.hit(key,x-max(r,15),y-max(r,15),2*max(r,15),2*max(r,15))
    def bar(s,x,y,w,share,c,tint='',h=5):
        """How much of something is there."""
        box(s.p,x,y,w,h,h/2,tone(c.ink,.16))
        if share>0:box(s.p,x,y,max(h,w*clamp(share)),h,h/2,tint or c.ink)
    def strip(s,x,y,w,h,card,key,name,say,thing_,*args,end=0,hop=0.):
        """A small card: its thing at the left and its words beside it, or below it where there is height. end: the room its button takes at the right."""
        if h>120:c,top=s.tile(x,y,w,h,card,key,name,say);s.stand(thing_,x,y,w,top,*args,hop=hop);return c
        c=s.card(x,y,w,h,card,key,16);size=min(74,h-8);left=x+size*.92+13;room=x+w-10-end-left;n=min(2,len(broken(name,room,TEXT,True,False,2)));m=min(2 if h>70 else 3-n,len(broken(say,room,SMALL,False,False,2))) if say else 0;s.put(thing_,x+7+size*.46,y+h/2+size*.44,size,*args,hop=hop);e=s.name(left,y+(h-17*n-16*m)/2-.5,room,name,c,n);m and s.note(left,e,room,say,c,m);return c
    def put(s,name,x,floor,size,*args,hop=0.,angle=0.,lean=0.):
        """A thing with its foot at floor and its middle at x. hop: how far it was pushed, it stretches as it goes. lean: how far the wind bends it, its foot stays."""
        pm,m=thing(name,size,s.z,*args);foot=.92
        if lean:s.p.save();s.p.translate(x,floor);s.p.shear(-lean,0);turned(s.p,pm,s.z,0,0,0,1-.10*hop,1+.12*hop,.5,(m+foot*size)/(size+2*m));s.p.restore()
        elif abs(hop)<.002 and abs(angle)<.05:lay(s.p,pm,x-size/2-m,floor-foot*size-m)
        else:turned(s.p,pm,s.z,x,floor-max(0,hop)*size*.10,angle,1-.10*hop,1+.12*hop,.5,(m+foot*size)/(size+2*m))
class Hop:
    """A thing that was touched: it hops, or swings, and stands still again."""
    def __init__(s):s.a=Spring(0,.012)
    def kick(s,v=9.):s.a.vel+=v
    def step(s,dt):s.a.step(dt,'pop',.72,'Subtle');return s.a.moving
    @property
    def v(s):return s.a.v
class Flight:
    """A kite. It lies in the grass with a slack tail, or stands in the wind and pulls."""
    def __init__(s,n,on):s.n=n;s.u=Spring(float(on),.004);s.w=Spring(0,.05);s.wave=n*1.7;s.busy=0.
    def set(s,on,live=True):
        if s.u.to==float(on):return
        if live:s.u.to=float(on);s.w.vel+=130 if on else -70;s.busy=1.9 if on else .9
        else:s.u.snap(float(on))
    def nudge(s,v):s.w.vel+=v;s.busy=max(s.busy,.8)
    def step(s,dt):
        s.busy=max(0,s.busy-dt);s.u.step(dt,'settle',.62,'Playful');s.w.step(dt,'pop',.42,'Subtle');s.wave+=dt*(9*smooth(s.busy/.9))
        return s.busy>0 or s.u.moving or s.w.moving
    def rest(s):s.busy=0.;s.u.snap();s.w.snap(0)
    def paint(s,w,x,y,size,room=0.,flat=0.):
        """x, y: the middle of its cloth when it flies. room: how far below that it lies. flat: how much more the wind takes the tail to the side, where there is little room below."""
        if not (s.busy or s.u.moving or s.w.moving):   # At rest the whole kite is one picture.
            m=size*1.1;pm=made(('flight',s.n,size,s.u.v,round(s.wave,2),room,flat),2*m,2.5*m,w.z,lambda g:s.fly(g,w.z,m*.9,m*.8,size,room,flat));lay(w.p,pm,x-m*.9,y-m*.8)
        else:s.fly(w.p,w.z,x,y,size,room,flat)
    def fly(s,p,z,x,y,size,room,flat):
        u=s.u.v;k=clamp(u);turn=lerp(-24,7,u)+s.w.v;Y_=y+lerp(room,0,u);a=math.radians(turn);f=size/44;foot=lambda d:(x-math.sin(a)*d*f,Y_+math.cos(a)*d*f);tx,ty=foot(SPINE[KITES[s.n%8][2]])
        tail(p,tx,ty,f*.95,s.n,s.wave,lerp(.25,.62,k)+.012*s.w.v,lerp(.42 if size<60 else .74,.86,k),flat)
        turned(p,kite(s.n,size,z),z,x,Y_,turn)
class Mobile:
    """The last seven nights as paper stars on threads: the longer the thread, the longer the sleep. The last one is the moon."""
    def __init__(s,hours):s.h=[*hours];s.a=[0.]*len(s.h);s.v=[0.]*len(s.h);s.l=[Spring(s.far(a),.006) for a in s.h]
    def far(s,mins):return .16 if mins is None else clamp((mins/60-4)*.2,.13,1)
    def set(s,hours,live=True):
        for j,m in enumerate(hours):
            if s.h[j]!=m:s.h[j]=m;s.l[j].to=s.far(m);s.v[j]+=1.1*(1 if j%2 else -1);live or s.l[j].snap()
    def push(s,u,d):s.v=[v+d*math.exp(-((j+.5)/len(s.h)-u)**2*60) for j,v in enumerate(s.v)]
    def step(s,dt):
        go=False
        for j,l in enumerate(s.l):
            l.step(dt,'soft',.55,'Playful');s.v[j]+=(-26*math.sin(s.a[j])-1.5*s.v[j])*dt;s.a[j]+=s.v[j]*dt
            if abs(s.v[j])<.02 and abs(s.a[j])<.004:s.v[j]=s.a[j]=0.
            go=go or l.moving or s.v[j] or s.a[j]
        return bool(go)
    def rest(s):s.a=[0.]*len(s.h);s.v=[0.]*len(s.h);[l.snap() for l in s.l]
    def paint(s,w,x,y,wide_,most):
        p=w.p;n=len(s.h);step=wide_/n;line(p,f'M{x:.1f} {y+1:.1f}C{x+wide_*.3:.1f} {y-3:.1f} {x+wide_*.65:.1f} {y+4:.1f} {x+wide_:.1f} {y-1:.1f}','#8d7fb8',2.4);line(p,f'M{x+wide_*.18:.1f} {y-.6:.1f}Q{x+wide_*.2:.1f} {y-5:.1f} {x+wide_*.23:.1f} {y-6:.1f}M{x+wide_*.76:.1f} {y+1:.1f}Q{x+wide_*.78:.1f} {y-4:.1f} {x+wide_*.8:.1f} {y-5:.1f}','#8d7fb8',1.4)
        for j in range(n):
            a,L=s.a[j],most*s.l[j].v;x0=x+step*(j+.5);X,Y_=x0+L*math.sin(a),y+L*math.cos(a);last=j==n-1;size=min(40,step*1.2) if last else min(26,step*.8);q=QPainterPath(QPointF(x0,y));q.quadTo(x0+L*.35*math.sin(a*.6),y+L*.55,X,Y_-size*.28);line(p,q,'#d6dbff8c',.8)
            if s.h[j] is None and not last:oval(p,X,Y_,2,2,'#d6dbff90')
            elif last:pm,m=thing('moon',size*1.5,w.z);turned(p,pm,w.z,X,Y_+size*.2,-math.degrees(a)*1.2)
            else:pm,m=thing('star',size,w.z);turned(p,pm,w.z,X,Y_,-math.degrees(a)*1.2)
SWAY=[math.sin(n*12.9898)*.035 for n in range(97)]   # No two stems stand quite alike.
MOODTONE='#6d86ad','#9fa6d8','#e6b450','#ee8263','#e0577f'
class Reeds:
    """The year: one stem for each day, as tall as what was done, in the colour of its mood. The pointer is the wind."""
    def __init__(s):s.days=[];s.today=0;s.a=[];s.v=[]
    def set(s,days,today):
        if len(days)!=len(s.days):s.a=[0.]*len(days);s.v=[0.]*len(days)
        s.days,s.today=days,today
    def blow(s,j,d):
        """The pointer went by here, so fast."""
        for n in range(max(0,j-20),min(len(s.v),j+21)):s.v[n]+=d*math.exp(-((n-j)/8)**2)
    def step(s,dt):
        go=False;a,v=s.a,s.v
        for n in range(len(a)):
            if a[n] or v[n]:
                v[n]+=(-a[n]*46-v[n]*4.2)*dt;a[n]+=v[n]*dt
                if abs(a[n])<.012 and abs(v[n])<.09:a[n]=v[n]=0.
                else:go=True
        return go
    def rest(s):s.a=[0.]*len(s.a);s.v=[0.]*len(s.v)
    def stems(s,p,dark,days,x,base,step,tall,hot=-1,fine=True):
        """These days side by side, blown over as far as the wind took them, each with its bud. fine: round buds, for those that stand still."""
        rows={};first=days[0]
        for n in days:
            done,mood=s.days[n];ahead=n>s.today;big=n in (s.today,hot);h=(.13 if ahead else .16+.84*done)*tall;X=x+(n-first+.5)*step;blown=max(-1.4,min(1.4,s.a[n]));b=(0 if ahead else SWAY[n%97]*h)+blown*.42*h;Y_=base-h*(1-.075*blown*blown);bud=done>.28 and not ahead
            key=(mood,ahead,big);lines,buds=rows.get(key) or rows.setdefault(key,([],[]));u,v=(X+b*.30,base-h*.56) if blown>.12 or blown<-.12 else (X,base)
            if u!=X:lines.append(QLineF(X,base,u,v))
            c,d=X+b-u,Y_-v
            if bud:l=step/math.hypot(c,d);c*=l;d*=l;buds.append(QLineF(X+b-c*1.1,Y_-d*1.1,X+b+c*.7,Y_+d*.7));lines.append(QLineF(u,v,X+b+c*1.5,Y_+d*1.5))
            else:lines.append(QLineF(u,v,X+b,Y_))
        for (mood,ahead,big),(lines,buds) in rows.items():   # All of one colour at a time. Lines with flat ends are by far the quickest.
            c=tone(('#ffffff' if dark else '#1b2830') if big else ('#ffffff3a' if dark else '#1b283030') if ahead else ('#7fae9d' if dark else '#6fa08f') if mood is None else MOODTONE[mood])
            for some,thick in ((lines,.64 if not big else 1.1),(buds,1.22 if not big else 1.7)):
                if some is buds and fine:
                    p.setPen(Qt.NoPen);p.setBrush(c)
                    for a in some:p.save();p.translate(a.center());p.rotate(90-a.angle());p.drawEllipse(QPointF(),step*thick/2,step*1.7);p.restore()
                elif some:q=QPen(c,step*thick);q.setCapStyle(Qt.FlatCap);p.setPen(q);p.drawLines(some)
    def paint(s,w,x,base,step,tall,first,last,hot=-1):
        """The days from first to last. Those that stand still are kept as pictures, a dozen in each."""
        m=3*step
        for f in range(first,last,12):
            days=range(f,min(last,f+12));X=x+(f-first)*step
            go=any(s.a[n] for n in days)
            if go or hot in days:s.stems(w.p,w.night,days,X,base,step,tall,hot,not go)
            else:lay(w.p,made(('days',f,tuple(s.days[f:f+12]),s.today-f if f<=s.today<f+12 else s.today>=f,step,tall,w.night),12*step+2*m,tall+2*m,w.z,lambda g:s.stems(g,w.night,days,m,tall+1.5*m,step,tall)),X-m,base-tall-1.5*m)
# What there is to say
def country():
    """The land this computer is set to, for the holidays of somebody who named no city."""
    try:return QLocale.territoryToCode(QLocale.system().territory())
    except Exception:return ''
def place(h):
    """Where this is, if somebody named a city, and the letters of its country."""
    sky=h.studio.weather or {};return ((sky['lat'],sky['lon']) if 'lat' in sky and 'lon' in sky else None),sky.get('place') or country()
class Memory:
    """What already stood in the tab today. A line that was there all day makes room for others."""
    def __init__(s):s.date=None;s.hours={};s.pauses=[]
    def turn(s,now):
        if s.date!=now.date():s.date=now.date();s.hours={};s.pauses=[]
    def seen(s,now):
        s.turn(now);n=now.timestamp();return {k for k,v in s.hours.items() if len(v)>=4}|({'rest'} if len(s.pauses)>1 and n-s.pauses[-1][1]>600 else set())
    def shown(s,now,lines):
        s.turn(now);n=now.timestamp()
        for a in lines:
            s.hours.setdefault(a.key,set()).add(now.hour)
            if a.kind=='rest':
                if s.pauses and n-s.pauses[-1][1]<1800:s.pauses[-1][1]=n
                else:s.pauses.append([n,n])
def memory(h):
    m=getattr(h,'yearsaid',None)
    if m is None:m=h.yearsaid=Memory()
    return m
def matters(h,now):
    """What matters now and what comes after it, as year.py picks it, and the dates ahead."""
    o=h.o;sky=h.studio.weather or {};where,code=place(h);meet=h.handy.meet;rows=o['tasks'];t=h.timer;clock=lambda a:clocktext(o,a,False);focus=max(0,t.total-t.remaining())/60 if t.until and t.label=='Focus' else 0;days=year.coming(now,code,rows,meet.days);m=memory(h)
    out=year.three(year.lines(now,rows,meet.rows,days,(),trackers.goal_line(h),where,None,focus,(o['start'],o['end']),m.seen(now),clock,sky.get('sky'),trackers.lines(h,now)));m.shown(now,out);return out,days
def print_of(h):
    """Changes whenever something changed that the tab shows."""
    o=h.o;m=h.handy.meet;t=h.timer;s=h.studio;b=h.daybook;a=b.days.get(dt.date.today().isoformat()) or {}
    return hash((dt.datetime.now().strftime('%d%H%M'),repr(o['tasks']),id(m.rows),len(m.rows),id(m.days),id(s.weather),o['start'],o['end'],o['clock24'],o['ampm'],h.opens,bool(t.until),t.total,t.label,s.focusId,repr(b.goals),b.turn,o['water'],o['goal'],o.get('focusgoal'),len(a.get('done') or ()),a.get('rest'),a.get('focus')))
# What the notch uses
yearpages=None   # The pages. Without them the tab still says how much of the year is left.
def draw(island,painter,w,h,k):
    """The whole tab. With motion off everything stands still."""
    painter.save();mark=QColor('#010203');painter.setBackground(mark)   # Nobody uses the background here, so it tells which states of the painter are ours.
    for again in (0,1):
        try:
            if yearpages:yearpages.draw(island,painter,k,time.perf_counter(),bool(island.o['motion']));break
        except Exception as ex:   # A mistake costs one picture of one page, and Now is there again.
            report.caught(ex,'yearpages');yearpages.retreat(island)
            while painter.background().color()==mark:painter.restore()
            painter.save();painter.setBackground(mark)
    else:n=year.left(dt.datetime.now());say(painter,LEFT,120,RIGHT-LEFT,40,n,BIG,look(k)[1],head=True,side='middle')
    painter.restore()
def press(island,key):
    """True when it was done here. What opens another window is left to the notch."""
    return bool(yearpages) and yearpages.press(island,key)
def says(island,key):
    """What a click on a part does."""
    return yearpages.says(island,key) if yearpages else ''
def tip(island,x,y):
    """Words for what lies under the pointer, and whole words where some did not fit. The things feel the pointer here too."""
    return yearpages.tip(island,x,y) if yearpages else ''
def drop(island,id):
    """A task was ticked, here or in the planner. Its row still stands as it was."""
    if yearpages:yearpages.drop(island,id)
def lively(island):
    """Only while something still moves. A page nobody touches is not painted again."""
    return bool(yearpages) and yearpages.lively(island)
def stale(island):
    """Something changed since the last picture, or a clock on it runs."""
    return not yearpages or yearpages.stale(island)
def turn(island,by):
    """The wheel and the keys: one page on or back."""
    return bool(yearpages) and yearpages.turn(island,by)
try:import yearpages
except Exception as ex:yearpages=None;report.caught(ex,'yearpages')
