"""How each kind of hanging character is drawn, and the lines they hang from.

Heads, torsos and colours come from the character's pack. Legs, wings, jelly and cloth are worked out here from
the springs of the body, so they bend with every move."""
from art import *
from PySide6.QtCore import QLineF
from motion import *
import time,cloth,living,supple
# Distance from the middle of a body to the ground, and the point that holds the line.
FOOT=dict(sprite=10.,climber=9.4,snowman=7.,spider=5.8,bat=6.,ghost=8.5,slime=5.2,cone=9.,scoop=5.2,bud=6.6,crab=5.2)
GRIP=dict(sprite=(0,-14),snowman=(0,-22.5),spider=(0,-4.6),ghost=(0,-8.4),slime=(0,-5.4),cone=(0,-13.5),scoop=(0,-5),bud=(0,-4.8),crab=(0,-4))
HOPS=('snowman','slime','scoop','cone','bud')
def limb(p,x,y,a,b,l1,l2,c1,c2,wide):
    a,b=math.radians(a),math.radians(b);ex,ey=x+l1*math.sin(a),y+l1*math.cos(a);hx,hy=ex+l2*math.sin(b),ey+l2*math.cos(b)
    p.setPen(QPen(QColor(c1),wide,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.drawPolyline(QPolygonF([QPointF(x,y),QPointF(ex,ey),QPointF(hx,hy)]))
    p.setPen(Qt.NoPen);p.setBrush(QColor(c2));p.drawEllipse(QPointF(hx,hy),wide*.78,wide*.78)
def tail(b,p,real=None):
    """Straight up the rope while hanging, a lazy curl on the ground."""
    up=smooth((b.turn.v-60)/100) if b.mode=='rope' else 0;sway=b.lag.v/b.u+math.sin(time.perf_counter()*2.1)*.8*(1-up)
    a=[(-1,1),(lerp(-7,-2.4,up),lerp(5,4,up)),(lerp(-10+sway,1.8,up),lerp(3,7,up)),(lerp(-9+sway*1.4,0,up),lerp(-4,b.foot+1.6,up))]
    path=QPainterPath(QPointF(*a[0]));path.cubicTo(*(QPointF(*v) for v in a[1:]));p.setBrush(Qt.NoBrush)
    if real and real.can('tail'):real.tail(p,path);return
    for k,wide in ((1.,1.5),(.72,2.2),(.4,2.9)):
        part=QPainterPath(QPointF(*a[0]))
        for n in range(1,13):part.lineTo(path.pointAtPercent(n/12*k))
        p.setPen(QPen(QColor(b.limbs['tail']),wide,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.drawPath(part)
    p.setPen(Qt.NoPen)
def climber(b,p):
    j=[s.v for s in b.joints];l=b.limbs;dark=lambda k:QColor(l[k]).darker(120);r=b.reach;real=None if b.foe else b.c.parts
    if real and not real.can('torso','arm','leg'):real=None
    if b.c.cape and not b.foe:
        # The heavy hem trails the body and drifts closed as it comes to rest.
        bend=clamp(b.lag.v*.37,-4.8,4.8)
        spread=1.8*math.sin(b.phase*.44)+abs(b.lag.v)*.12
        cape=QPainterPath(QPointF(-4.5,-6.4))
        cape.cubicTo(-6.2,-2,-7.0+bend,6,-8.8+bend-spread,11.3)
        cape.quadTo(bend*.75,14,7.4+bend+spread*.3,10.2)
        cape.cubicTo(5.1+bend,5,4.7,-1.2,4,-6.4)
        cape.closeSubpath()
        p.setBrush(QColor(b.c.cape))
        p.setPen(QPen(QColor(b.c.cape).lighter(134),.48))
        p.drawPath(cape)
        p.setPen(Qt.NoPen)
    if b.jet>.02:
        for x in (-4.2,-2.2):
            z=b.jet*(5+1.8*math.sin(time.perf_counter()*60+x));f=QPainterPath(QPointF(x-1,-1));f.quadTo(QPointF(x-1.2,z*.6),QPointF(x,z));f.quadTo(QPointF(x+1.2,z*.6),QPointF(x+1,-1));p.setBrush(QColor('#ff9a3d'));p.drawPath(f);p.setBrush(QColor('#fff1b8'));p.drawEllipse(QPointF(x,0),.8,1.6*b.jet)
    if real:p.setRenderHint(QPainter.SmoothPixmapTransform)
    if b.pack and real and real.can('pack'):real.draw(p,'pack')
    elif b.pack:p.setBrush(QColor(b.pack));p.drawRoundedRect(QRectF(-5.6,-7,4,7),1.2,1.2)
    if not b.foe and l.get('tail'):tail(b,p,real)
    if real:
        real.limb(p,-2.6,-5.6,j[2],j[3],4.2*r,'arm',True);real.limb(p,-1.5,.2,j[6],j[7],4.4,'leg',True)
        front=lambda:real.limb(p,1.5,.2,j[4],j[5],4.4,'leg');real.cast(p,front);front();real.draw(p,'torso')
        p.save();p.translate(b.look.v*.5,-11.6);real.cast(p,lambda:real.draw(p,'head'));p.restore()
    else:
        limb(p,-2.6,-5.6,j[2],j[3],4.2*r,4.6*r,dark('arm'),dark('hand'),1.9);limb(p,-1.5,.2,j[6],j[7],4.4,4.6,dark('leg'),dark('foot'),2.2);limb(p,1.5,.2,j[4],j[5],4.4,4.6,l['leg'],l['foot'],2.2)
        if b.torso:b.torso.draw(p)
        else:p.setBrush(QColor(l['arm']));p.drawRoundedRect(QRectF(-3.8,-7,7.6,8),2.6,2.6)
    p.save();p.translate(b.look.v*.5,-11.6);b.skull(p);p.restore()
    if real:
        front=lambda:real.limb(p,2.7,-5.6,j[0],j[1],4.2*r,'arm');real.cast(p,front);front()
    else:limb(p,2.7,-5.6,j[0],j[1],4.2*r,4.6*r,l['arm'],l['hand'],1.9)
def heap(r):
    """A ball of snow as pixel rows, at half the usual pixel size."""
    out=[];w=math.ceil(r)*2
    for y in range(-math.ceil(r),math.ceil(r)):
        half=r*r-(y+.5)**2;n=round(math.sqrt(half)*2) if half>0 else 0;q=round(max(1,n*.34));out+=['.'*(w-n)+('s' if y<r*.4 else 'S')*q+'w'*(2*n-q)+'.'*(w-n)]*2
    return out
HEAPS={r:(heap(r),{}) for r in (7,5.5)}
def snowman(b,p):
    bend=b.lag.v/b.u;j=[s.v for s in b.joints];real=None if b.foe else b.c.parts
    if real and not real.can('base','middle','twig'):real=None
    if real:p.setRenderHint(QPainter.SmoothPixmapTransform)
    def ball(cy,r):
        if real:real.draw(p,'base' if r==7 else 'middle');return
        rows,store=HEAPS[r];p.save();p.translate(0,cy);p.scale(.5,.5);acts.stamp(p,rows,dict(w='#f7fbff',s='#d5e4f2',S='#c2d5e8').get,-len(rows[0])/2,-len(rows)/2,store);p.restore()
    def twig(x,a):
        if real:real.bone(p,x,-9,a,7.5,'twig');return
        r=math.radians(a);ex,ey=x+7.5*math.sin(r),-9+7.5*math.cos(r);p.setPen(QPen(QColor('#7a5136'),1.1,Qt.SolidLine,Qt.SquareCap));p.drawLine(QPointF(x,-9),QPointF(ex,ey))
        for t in (-.6,.6):p.drawLine(QPointF(ex,ey),QPointF(ex+2*math.sin(r+t),ey+2*math.cos(r+t)))
        p.setPen(Qt.NoPen)
    p.save();p.translate(bend*.5,0);twig(-4.5,j[2]);p.restore();ball(0,7);p.translate(bend*.5,0);ball(-9,5.5)
    if not real:
        for y in (-11,-8,-5):p.fillRect(QRectF(.6,y,1.2,1.2),QColor('#2c3240'))
    p.save();p.translate(bend*.6,-16.6);b.skull(p)
    if b.nose and b.c.nose:p.translate(1.4+b.look.v*.6,.6);(b.c.picture('nose') if not b.foe else b.c.nose).draw(p)
    p.restore();twig(4.5,j[0])
def knee(a,c,bend,l):
    """Middle joint of a leg of two equal parts between two points."""
    dx,dy=c[0]-a[0],c[1]-a[1];d=min(2*l-.01,math.hypot(dx,dy)) or 1e-6;h=math.sqrt(max(0,l*l-d*d/4));return (a[0]+c[0])/2+bend*dy/d*h,(a[1]+c[1])/2-bend*dx/d*h
def spider(b,p):
    t=time.perf_counter();air=b.mode in ('rope','air');feet=[]
    for side in (-1,1):
        for k in range(4):
            hip=(side*(1.6+k*.5),-.6+k*.7);ph=b.phase*1.6+k*1.7+(side>0)*2.2
            if b.mode=='rope' and k<2:end=(side*(1.2+k*2.4),-9.4+k*2.6+.4*math.sin(t*2+k))
            elif air:end=(side*(6.4+k*1.2+.6*math.sin(t*3.1+k)),-2.5+k*3.2+.7*math.sin(t*2.3+k*2))
            else:step=math.sin(ph)*b.running;end=(side*(5.2+k*1.9)+1.5*step,b.foot-max(0,math.cos(ph))*1.8*b.running)
            feet.append((hip,knee(hip,end,side,5.2),end,k))
    real=None if b.foe else b.c.parts
    if real and real.can('leg-upper','leg-lower'):
        # Every other pair a shade darker, so the legs behind read as further back.
        for a,m,e,k in feet:real.segment(p,a,m,'leg-upper',k%2==1);real.segment(p,m,e,'leg-lower',k%2==1)
        b.skull(p);return
    p.setBrush(Qt.NoBrush)
    for c,w in ((QColor(b.limbs['leg']).darker(135),1.7),(QColor(b.limbs['leg']),1.1)):
        p.setPen(QPen(c,w,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        for a,m,e,_ in feet:p.drawPolyline(QPolygonF([QPointF(*a),QPointF(*m),QPointF(*e)]))
    p.setPen(Qt.NoPen);p.setBrush(QColor(b.limbs['foot']))
    for _,_,e,_ in feet:p.drawEllipse(QPointF(*e),.8,.8)
    b.skull(p)
def crab(b,p):
    t=time.perf_counter();j=[s.v for s in b.joints];p.setBrush(Qt.NoBrush);real=None if b.foe else b.c.parts
    if real and not real.can('leg-upper','leg-lower','arm','claw','finger'):real=None
    for side in (-1,1):
        for k in range(3):
            ph=b.phase*2.1+k*2.1+(side>0)*1.2;hip=(side*(3.4+k*.6),1.6);end=(side*(6.6+k*1.5)+1.1*math.sin(ph)*b.running,b.foot-max(0,math.cos(ph))*1.6*b.running) if b.mode=='floor' else (side*(6+k*1.4),4+k*.9+.6*math.sin(t*4+k))
            if real:m=knee(hip,end,side,3.4);real.segment(p,hip,m,'leg-upper',k==1);real.segment(p,m,end,'leg-lower',k==1);continue
            p.setPen(QPen(QColor(b.limbs['leg']),1.3,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.drawPolyline(QPolygonF([QPointF(*hip),QPointF(*knee(hip,end,side,3.4)),QPointF(*end)]))
    for n,side in ((0,1),(2,-1)):
        a=math.radians(j[n]);x,y=side*5.4,-.4;ex,ey=x+side*4.6*abs(math.sin(a)),y-4.4*max(-.3,-math.cos(a));gap=18+16*max(0,math.sin(t*9+n)) if b.snap else 20
        if real:
            # The claw's finger turns on its hinge as it opens and snaps.
            real.segment(p,(x,y),(ex,ey),'arm');p.save();p.translate(ex,ey-1.2);p.scale(side,1);real.draw(p,'claw');h=real.extra.get('finger',{});hx,hy=h.get('hx',0),h.get('hy',0)
            p.translate(hx,hy);p.rotate(gap-20);p.translate(-hx,-hy);real.draw(p,'finger');p.restore();continue
        p.setPen(QPen(QColor(b.limbs['arm']),1.7,Qt.SolidLine,Qt.RoundCap));p.drawLine(QPointF(x,y),QPointF(ex,ey));p.setPen(Qt.NoPen)
        p.setBrush(QColor(b.limbs['hand']));p.drawPie(QRectF(ex-2.7,ey-3.9,5.4,5.4),round((90+gap)*16),round((360-2*gap)*16))
    p.setPen(Qt.NoPen);b.skull(p)
WING=((2,-2.4),(4.6,-4.2),(8,-5.4),(16,-3.5),(12,2.6),(7.6,4.4),(1.2,4.6));WING_TRIS=((2,0,1),(2,3,4),(2,4,5),(2,5,6),(2,6,0))
def bat(b,p):
    """Wrapped in its wings while it hangs, wide open in the air."""
    k=clamp(b.open.v);beat=math.sin(b.phase)*k;arm,skin=QColor(b.limbs['arm']),QColor(b.limbs['hand']);real=None if b.foe else b.c.parts
    if real and real.can('wing','foot'):
        # The rendered open wing, stretched onto the same seven points the drawn wing uses, so it folds round the body
        # as it closes and beats in the air.
        now=[QPointF(*q) for q in ((2,-2.4),(lerp(4,4.6,k),-4.2-1.6*beat*k),(lerp(5.4,8,k),lerp(-1.4,-5.4-3.4*beat,k)),(lerp(2.6,16,k),lerp(5,-3.5-7*beat,k)),
            (lerp(3.6,12,k),lerp(5.6,2.6-3.2*beat,k)),(lerp(2.2,7.6,k),lerp(6,4.4-1.2*beat,k)),(1.2,lerp(5.2,4.6,k)))]
        for side in (-1,1):
            if side>0 and k<.5:b.skull(p)
            p.save();p.scale(side,1);real.warp(p,'wing',WING,now,WING_TRIS,side<0 and k<=.5);p.restore()
        for x in (-1.4,1.4):p.save();p.translate(x,b.foot-.6);real.draw(p,'foot');p.restore()
        if k>=.5:b.skull(p)
        return
    for side in (-1,1):
        if side>0 and k<.5:b.skull(p)
        tip=(side*lerp(2.6,16,k),lerp(5,-3.5-7*beat,k));el=(side*lerp(5.4,8,k),lerp(-1.4,-5.4-3.4*beat,k));low=[(side*lerp(3.6,12,k),lerp(5.6,2.6-3.2*beat,k)),(side*lerp(2.2,7.6,k),lerp(6,4.4-1.2*beat,k)),(side*1.2,lerp(5.2,4.6,k))]
        f=QPainterPath(QPointF(side*2,-2.4));f.quadTo(QPointF(side*lerp(4,4.6,k),-4.2-1.6*beat*k),QPointF(*el));f.lineTo(QPointF(*tip));last=tip
        for q in low:f.quadTo(QPointF((last[0]+q[0])/2,(last[1]+q[1])/2-1.7*k),QPointF(*q));last=q
        f.closeSubpath();p.setPen(Qt.NoPen);p.setBrush(skin if k>.5 or side>0 else skin.darker(112));p.drawPath(f);p.setBrush(Qt.NoBrush);p.setPen(QPen(arm,1,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.drawPolyline(QPolygonF([QPointF(side*2,-2.4),QPointF(*el),QPointF(*tip)]))
        for q in low[:2]:p.drawLine(QPointF(*el),QPointF(*q))
        p.setPen(Qt.NoPen)
    for x in (-1.4,1.4):p.setBrush(arm);p.drawEllipse(QPointF(x,b.foot-.6),.8,1.3)
    if k>=.5:b.skull(p)
def ghost(b,p):
    t=time.perf_counter();lag=b.lag.v/b.u;w,h=7.4,8.;real=None if b.foe else b.c.parts
    if real and real.can('sheet','hand'):
        # The sheet sways from its top: the hem trails the way it moves and ripples a little.
        s=real.box['sheet'];n=12;pts=[QPointF(lag*.85*(j/n)**1.6+.35*math.sin(t*3.2+j*.8)*(j/n)**2,s.top()+s.height()*j/n) for j in range(n+1)]
        p.setOpacity(p.opacity()*(.97-.5*clamp(b.shy.v)));real.bend(p,'sheet',pts);b.skull(p)
        for n,side in ((0,1),(2,-1)):
            a=math.radians(b.joints[n].v);p.save();p.translate(side*(6.6+2.2*abs(math.sin(a))),1.4+2.2*math.cos(a));p.scale(side,1);real.draw(p,'hand');p.restore()
        return
    f=QPainterPath(QPointF(-w,1.));f.cubicTo(-w,-h*1.28,w,-h*1.28,w,1.);hem=b.foot
    xs=[w-2*w*n/6 for n in range(7)];f.lineTo(xs[0]+lag*.8,hem-1.4+.8*math.sin(t*3.2))
    for n in range(1,7):f.quadTo(QPointF((xs[n]+xs[n-1])/2+lag,hem+(1.9 if n%2 else -2.4)+.7*math.sin(t*3.2+n)),QPointF(xs[n]+lag*.8,hem-.8+.8*math.sin(t*3.2+n*.9)))
    f.closeSubpath();c=QColor(b.limbs['arm']);g=QLinearGradient(-w,-h,w,hem);g.setColorAt(0,c);g.setColorAt(1,QColor(b.limbs['leg']));p.setPen(QPen(col('#20304a',.22),.7));p.setBrush(QBrush(g));p.setOpacity(p.opacity()*(.95-.5*clamp(b.shy.v)));p.drawPath(f);p.setPen(Qt.NoPen)
    # A patched old bedsheet: two sewn-on squares with their stitches.
    for x,y,r,q in ((4.2,2.8,12,b.limbs['hand']),(-4.6,4.,-9,b.limbs['foot'])):
        p.save();p.translate(x+lag*.5,y);p.rotate(r);p.fillRect(QRectF(-1.5,-1.4,3,2.8),QColor(q))
        for n in (-1,0,1):p.fillRect(QRectF(n*1.1-.15,-1.8,.3,.8),col('#4a4463',.8));p.fillRect(QRectF(n*1.1-.15,1.,.3,.8),col('#4a4463',.8))
        p.restore()
    b.skull(p)
    for n,side in ((0,1),(2,-1)):
        a=math.radians(b.joints[n].v);x,y=side*(6.6+2.2*abs(math.sin(a))),1.4+2.2*math.cos(a);p.setPen(QPen(col('#20304a',.2),.5));p.setBrush(c);p.drawEllipse(QPointF(x,y),1.7,1.9);p.setPen(Qt.NoPen)
def slime(b,p):
    """Elastic drop. The stretch comes from the squash spring, the wobble from the way it moves."""
    t=time.perf_counter();lag=b.lag.v/b.u;w,h,d=7.2,5.4,b.foot;wob=.35*math.sin(t*3.1);real=None if b.foe else b.c.parts
    if real and real.can('jelly'):
        # The rendered drop leans the way it moves: its top swings out, its bottom stays put, and it wobbles.
        s=real.box['jelly'];n=12;pts=[QPointF(lerp(lag*.9,-lag*.3,j/n)+wob*.6*math.sin(math.pi*j/n),s.top()+s.height()*j/n) for j in range(n+1)]
        p.setOpacity(p.opacity()*.97);real.bend(p,'jelly',pts);p.save();p.translate(lag*.5,0);b.skull(p);p.restore();return
    f=QPainterPath(QPointF(-w*.98-lag*.3,d-1.6));f.cubicTo(-w*1.16-lag*.5,-h*.5,-w*.66+lag,-h-1.2+wob,lag*.9,-h-1.1-wob);f.cubicTo(w*.66+lag,-h-1.2+wob,w*1.16-lag*.5,-h*.5,w*.98-lag*.3,d-1.6);f.cubicTo(w*.9,d+.5,-w*.9,d+.5,-w*.98-lag*.3,d-1.6)
    c=QColor(b.limbs['arm']);g=QLinearGradient(0,-h,0,d);g.setColorAt(0,QColor(b.limbs['hand']));g.setColorAt(1,c);p.setPen(QPen(QColor(b.limbs['foot']),.7));p.setBrush(QBrush(g));p.setOpacity(p.opacity()*.94);p.drawPath(f);p.setPen(Qt.NoPen)
    p.setBrush(col('#ffffff',.55));p.drawEllipse(QPointF(-3.4+lag*.6,-3.5+wob),1.5,.9);p.setBrush(col('#ffffff',.22))
    for x,y,r in ((4.2,1.6,.9),(-4.6,2.2,.6),(2.6,-3.4,.55)):p.drawEllipse(QPointF(x+lag*.4,y+.5*math.sin(t*1.7+x)),r,r)
    p.save();p.translate(lag*.5,0);b.skull(p);p.restore()
class Still:
    """Stands in for a body where only a portrait is drawn."""
    class At:
        def __init__(self,v=0.):self.v=v
    def __init__(self,look):self.c=look;self.foe=False;self.limbs=look.limbs;self.foot=FOOT[look.body];self.u=1;self.lag=self.shy=self.At();self.joints=[self.At(a) for a in (30,0,-30,0)]
    def skull(self,p):pass
# Bodies that are all face: what a portrait has to show around it.
ROUND=dict(ghost=(-8.2,-7.,16.4,15.8),slime=(-7.6,-6.4,15.2,12.))
def scoop(b,p):p.save();p.translate(b.lag.v/b.u*.4,0);b.skull(p);p.restore()
def cone(b,p):
    """A waffle cone on two strings, with the scoop sitting in it."""
    p.setPen(QPen(QColor(b.c.line),.7));top=QPointF(*GRIP['cone'])
    for x in (-5,5):p.drawLine(top,QPointF(x,-1))
    p.setPen(Qt.NoPen)
    if b.full:p.save();p.translate(b.lag.v/b.u*.35,-4.6);b.skull(p);p.restore()
    real=None if b.foe else b.c.parts
    if real and real.can('torso'):p.setRenderHint(QPainter.SmoothPixmapTransform);real.draw(p,'torso')
    elif b.torso:b.torso.draw(p)
def bud(b,p):
    """A sprout at the end of its vine. Two leaves work as hands."""
    for n,side in ((2,-1),(0,1)):
        p.save();p.translate(side*3.6,1.4);a=b.joints[n].v;p.rotate(-side*a if n==0 else a);real=None if b.foe else b.c.parts
        if real and real.can('leaf'):p.setRenderHint(QPainter.SmoothPixmapTransform);real.bone(p,0,0,0,7.6,'leaf',n==2);p.restore();continue
        f=QPainterPath(QPointF(0,0));f.cubicTo(-2.6,2.4,-1.8,6,0,7.6);f.cubicTo(1.8,6,2.6,2.4,0,0);c=QColor(b.limbs['leg' if n else 'arm']);p.setBrush(c);p.drawPath(f);p.setPen(QPen(c.darker(125),.5));p.drawLine(QPointF(0,.6),QPointF(0,6.4));p.setPen(Qt.NoPen);p.restore()
    b.skull(p)
SPRITE_FRAMES=dict(idle=(1,),hang=(4,),climb=(12,13,12,14),drag=(4,5,4,6),
                   air=(9,),walk=(1,2,1,3),sit=(11,))
LANDING=.34     # seconds to catch a fall and get up
def sprite_frame(b):
    """The sprite he is seen in now. A hero with a "glide" goes to another pose over the pictures between, and never cuts."""
    key=chosen(b);glide=getattr(getattr(b,'hoverer',None),'glide',None);return glide(b,key) if glide and key else key
def chosen(b):
    """Pick the sprite for the same movement and clock as the rope and props."""
    parts=b.c.parts
    if parts is None:return
    if parts.living:return living.frame(b)
    if key:=living.timed(b):return key
    if floats:=getattr(b,'hoverer',None):
        if b.mode in ('rope','fly') or (b.mode=='air' or getattr(b.s,'grab',None) is b) and getattr(floats,'aloft',lambda b:False)(b):return floats.rest_frame(b)
    # An ankle grip must stay on the same ankle while reeling in or being dragged.
    if b.mode=='rope' and b.stance=='invert' and (frames:=parts.motion.get('web-invert')):
        if parts.can('invert-flex-00') and b.c.id=='spider-man-stark':
            from spider import hanging
            return hanging(b)
        return frames[0]
    if b.mode=='air' and parts.can('tuck-09') and b.c.id=='spider-man-stark' and b.s.grab is not b:
        from spider import sample,TUCK
        return sample(parts,TUCK,1-clamp(abs(b.vy)/690),'act')
    if b.mode=='floor' and b.c.id=='spider-man-stark' and parts.can('land-00'):
        if b.stance in ('flail','invert','air'):return 'land-00'
        if b.running:
            from spider import STRIDE
            key=STRIDE[round(b.phase*5.2*7.36/108*len(STRIDE))%len(STRIDE)]
            if parts.can(key):return key
    if getattr(b.s,'grab',None) is b:action,step='drag',b.s.clock*8
    elif b.mode=='rope':
        moving=getattr(getattr(b.s,'len',None),'moving',False)
        action,step=('climb' if moving else 'hang'),b.s.clock*10
    elif b.mode in ('air','drift','fly'):
        action,step=('flight' if b.mode=='fly' and 'flight' in parts.motion else 'air'),0
    elif b.mode=='floor' and b.running:action,step='walk',b.phase*3
    elif b.mode=='floor' and b.low:action,step='sit',0
    else:action,step='idle',0
    imported=bool(getattr(b.c,'clips',None))
    if imported:
        # Authored grip points keep the fist pinned through every change of pose.
        if action=='idle' and getattr(b,'stance','') in ('reach','crouch'):
            if pose:=parts.motion.get(b.stance):return pose[0]
        if action=='idle' and (frames:=parts.motion.get('land')) and 0<=(at:=(b.s.clock-getattr(b,'landed',-9.))/LANDING)<1:return frames[int(at*len(frames))]   # down into the knees, and up
        if action=='hang':step=b.s.clock*2.6
        elif action=='climb':step=b.s.clock*6
        elif action=='drag':step=b.s.clock*3
        elif action in ('idle','sit','air'):step=b.s.clock*5
    if action=='air' and (loose:=getattr(getattr(b,'hoverer',None),'falling',None)):return loose(b)
    if parts.motion:
        if 'collectible' in parts.motion:
            # Grounded figures use their own planted feet. A raised fist is
            # reserved for the rope, including when it is being winched.
            stance=getattr(b,'stance','stand')
            if action=='idle':
                if stance=='crouch' and 'pose-crouch' in parts.motion:
                    return parts.motion['pose-crouch'][0]
                if stance in ('reach','pour','punch') and 'ground-offer' in parts.motion:
                    return parts.motion['ground-offer'][0]
                if still:=getattr(b.hoverer,'standing',None):return still(b)   # one who breathes on his feet too
                return parts.motion['idle'][0]
            if action=='climb' and stance in ('reach','pour','punch'):
                action='hang'
        if (action in ('hang','idle') or b.mode=='fly' and getattr(b,'stance','')=='ride') and (frames:=parts.motion.get('pose-'+getattr(b,'stance','stand'))):
            return frames[int(b.s.clock*8)%len(frames)]
        if frames:=parts.motion.get(action):
            if action=='walk':step=b.phase*len(frames)/4.65
            if action=='climb' and living.hands(b):step=-b.s.len.v/(parts.cycle*b.u*max(.01,b.scale.v))%1*len(frames)   # hand over hand, as far as the rope goes
            return frames[int(step)%len(frames)]
        if not imported and (idle:=parts.motion.get('idle')):return idle[0]
    frames=SPRITE_FRAMES[action]
    key=f'frame-{frames[int(step)%len(frames)]:02}'
    if parts.can(key):return key
    if parts.can('frame-01'):return 'frame-01'

def sprite_character(b,p):
    """Display the authored or imported art for the current Drift movement."""
    if key:=sprite_frame(b):
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        supple.draw(b,p,key) if supple.on(b) else b.c.parts.draw(p,key)
    else:b.skull(p)

DRAW=dict(sprite=sprite_character,climber=climber,snowman=snowman,spider=spider,crab=crab,bat=bat,ghost=ghost,slime=slime,scoop=scoop,cone=cone,bud=bud)
# Lines
def along(path,s,step):
    """Places on a length, every so far: x, y and the way it goes there. It is walked once, which is quicker than asking the path each time."""
    out=[];pts=[q for l in path.toSubpathPolygons() for q in l]
    for a,b in zip(pts,pts[1:]):
        x,y=a.x(),a.y();dx,dy=b.x()-x,b.y()-y;long=math.hypot(dx,dy)
        if not long:continue
        dx/=long;dy/=long
        while s<long:out.append((x+dx*s,y+dy*s,dx,dy));s+=step
        s-=long
    return out
def mist(p, path, color, seed=0., t=None):
    """Ribbons of mist that wind round each other and drift down, soft to the side, over a darker breath so they show on light too."""
    t = time.perf_counter() if t is None else t; n = 18; tau = math.tau; p.setPen(Qt.NoPen); at = []
    for j in range(n + 1): k = j / n; q = path.pointAtPercent(k); g = math.radians(-path.angleAtPercent(k)); at.append((k, q.x(), q.y(), -math.sin(g), math.cos(g)))
    deep = mix(color, '#4f8a86', .8)
    for turn, wide, tone, dense in ((0., 1.5, deep, .11), (0., 1., color, .19), (2.1, .55, color, .28), (4.2, .42, '#ffffff', .30)):
        mid = [((.5 + 1.5 * math.sin(math.pi * min(1., k * 1.02))) * (math.sin(tau * (1.5 * k - .16 * t) + turn + seed) + .5 * math.sin(tau * (3.1 * k - .27 * t) + 2 * turn)) * (1.15 if turn else .35), wide * (1.9 + 3.6 * k * k) * (1 + .34 * math.sin(tau * (2.3 * k - .35 * t) + turn * 3)) * min(1., (1.03 - k) * 4.5)) for k, *_ in at]
        for size in ((1., .72, .42) if turn == 0. else (1., .5)):      # softer to the side: one shape in the other
            l = [QPointF(x + nx * (o - r * size), y + ny * (o - r * size)) for (_, x, y, nx, ny), (o, r) in zip(at, mid)]; m = [QPointF(x + nx * (o + r * size), y + ny * (o + r * size)) for (_, x, y, nx, ny), (o, r) in zip(at, mid)]
            p.setBrush(col(tone, dense)); p.drawPolygon(QPolygonF(l + m[::-1]), Qt.WindingFill)
def strand(p,path,style,color,alpha=1.,seed=0.):
    """A length of cord, ice, silk, vine, jelly and so on, readable on light and dark backgrounds."""
    p.save();p.setOpacity(p.opacity()*alpha);p.setBrush(Qt.NoBrush);pen=lambda c,w:p.setPen(QPen(c,w,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));long=path.length();s=5.;k=0
    def at(s):
        t=path.percentAtLength(s);pt=path.pointAtPercent(t);g=math.radians(-path.angleAtPercent(t));return pt.x(),pt.y(),math.cos(g),math.sin(g)
    def taper(a,z,c,n=14):
        """One length that changes its width on the way down."""
        pts=[path.pointAtPercent(j/n) for j in range(n+1)]
        for j in range(n):pen(c(j/n),lerp(a,z,j/n) if not callable(a) else a(j/n));p.drawLine(pts[j],pts[j+1])
    if style=='silk':
        for c,w in ((col('#0b1020',.22),2.2),(col(color,.95),1.1)):pen(c,w);p.drawPath(path)
        p.setPen(Qt.NoPen);p.setBrush(col('#ffffff',.9));s=14
        while s<long:x,y,_,_=at(s);p.drawEllipse(QPointF(x,y),1.1,1.1);s+=26
    elif style=='tail':
        taper(5.4,8.2,lambda _:col(mix(color,'#ffffff',.22)));taper(3.4,6.,lambda _:col(color))
    elif style=='goo':
        # One smooth thread of jelly in the colours of his neck: a shaded edge, a lighter core and a gleam on the side of the light.
        n=30;pts=[path.pointAtPercent(j/n) for j in range(n+1)];wide=[3.2+7.4*abs(2*j/n-1)**2.6 for j in range(n+1)];nor=[]
        for j in range(n+1):u,v=pts[max(0,j-1)],pts[min(n,j+1)];d=math.hypot(v.x()-u.x(),v.y()-u.y()) or 1.;nor.append(((v.y()-u.y())/d,-(v.x()-u.x())/d))
        p.setPen(Qt.NoPen)
        for size,off,c in ((1.,0.,col(mix(color,'#7fa7a8',.35))),(.86,0.,col(mix(color,'#ffffff',.10))),(.68,.03,col(mix(color,'#ffffff',.18))),(.34,-.17,col('#ffffff',.17)),(.16,-.17,col('#ffffff',.17))):
            row=[];cap=[]
            for k in (-1,1):row.append([QPointF(o.x()+a*z*(off+k*size/2),o.y()+b*z*(off+k*size/2)) for o,(a,b),z in zip(pts,nor,wide)])
            for i,way in ((-1,1),(0,-1)):
                (a,b),z,o=nor[i],wide[i],pts[i];r=z*size/2;q=o.x()+a*z*off,o.y()+b*z*off;cap.append([QPointF(q[0]-way*a*r*math.cos(g)-way*b*r*math.sin(g),q[1]-way*b*r*math.cos(g)+way*a*r*math.sin(g)) for g in (math.pi*j/8 for j in range(1,8))])
            p.setBrush(c);p.drawPolygon(QPolygonF(row[0]+cap[0]+row[1][::-1]+cap[1]),Qt.WindingFill)
    elif style=='mist':mist(p,path,color,seed)
    elif style=='tether':
        for c,w in ((col('#0b1020',.26),4.4),(col(color,.98),2.8)):pen(c,w);p.drawPath(path)
        pen(col('#ff8a4c'),2.8);s=12
        while s<long:x,y,cx,cy=at(s);p.drawLine(QPointF(x-cx*1.6,y-cy*1.6),QPointF(x+cx*1.6,y+cy*1.6));s+=24
    elif style=='vine':
        for c,w,d in ((col(mix(color,'#12301a',.55),.55),4.,0),(col(mix(color,'#1d5a24',.45)),3.,0),(col(color),2.1,-.35),(col(mix(color,'#d9ffa0',.55),.8),.8,-.75)):pen(c,w);p.drawPath(path.translated(d,0))   # a round stem, lit from the left
        for k,(x,y,cx,cy) in enumerate(along(path,10.,14.)):
            if 10+14*k>long-4:break
            side=1 if k%2 else -1;z=7.5+1.8*math.sin(seed+k*1.9);nx,ny=-cy*side,cx*side;P=lambda a,b:QPointF(x+nx*z*a+cx*z*b,y+ny*z*a+cy*z*b);tip=P(1.05,.62);base=P(.12,.02);lit=nx<0
            for a,light in ((P(.18,.95),lit),(P(.98,-.22),not lit)):   # the two halves of a leaf
                f=QPainterPath(base);f.quadTo(a,tip);f.quadTo(P(.55,.33),base);p.setPen(Qt.NoPen);p.setBrush(col(mix(color,'#c4f58a' if light else '#2f7d33',(.50 if light else .22)-.08*(k%3))));p.drawPath(f)
            p.setBrush(Qt.NoBrush);pen(col(mix(color,'#e4ffc0',.7),.85),.55);p.drawLine(base,P(.88,.52))
    else:
        if style=='ice':
            for c,a,w,d in (('#3f7fae',.5,5.4,0),('#a9d8f5',.96,4.2,0),('#e4f6ff',.95,2.2,-.7),('#ffffff',.9,.8,-1.1)):pen(col(c,a),w);p.drawPath(path.translated(d,0))   # a rod of ice, lit from the left
            p.setPen(QPen(col('#6fb0db',.8),.6))
            for k,(x,y,cx,cy) in enumerate(along(path,5.,9.5)):
                side=1 if k%2 else -1;size=4.5+2.5*math.sin(seed+k*2.3);nx,ny=-cy*side,cx*side;a,b,c=QPointF(x-cx*2.6,y-cy*2.6),QPointF(x+nx*size+cx*1.8,y+ny*size+cy*1.8),QPointF(x+cx*2.8,y+cy*2.8)
                p.setBrush(col('#d9f1ff',.95));p.drawPolygon(QPolygonF([a,b,c]));p.setPen(Qt.NoPen);p.setBrush(col('#8cc6ea',.75));p.drawPolygon(QPolygonF([QPointF(x,y),b,c]));p.setPen(QPen(col('#6fb0db',.8),.6))
        else:
            # A laid rope: a round length of cord, and the strands that wind around it.
            for c,a,w,d in ((mix(color,'#3a1d0c',.72),.62,4.1,0),(mix(color,'#5a2c12',.34),1.,3.1,0),(color,1.,2.1,-.35),(mix(color,'#fff3d6',.45),.75,.8,-.75)):pen(col(c,a),w);p.drawPath(path.translated(d,0))
            twist=[QLineF(x-cx*1.6+cy*1.5,y-cy*1.6-cx*1.5,x+cx*1.6-cy*1.5,y+cy*1.6+cx*1.5) for x,y,cx,cy in along(path,1.5,3.4)]
            p.setPen(QPen(col(mix(color,'#4a2210',.62),.92),.8));p.drawLines(twist);p.translate(.12,.8);p.setPen(QPen(col(mix(color,'#fff0cf',.55),.55),.45));p.drawLines(twist)
    p.restore()
LINES=('cord','ice','silk','tail','goo','mist','tether','vine')
# Clothes. Every piece is pixel rows on a grid 20 wide and is moved to the head that wears it.
PARTS=('back','neck','face','hat')
def wear(p,outfit,face,dark=None,soft=False):
    """Draw an outfit over a head. face is an acts.Face of the wearer. soft is for a living body: cloth instead of squares."""
    if not outfit:return
    for k in PARTS:
        a=outfit.get(k)
        if not a:continue
        dy={'hat':face.top-3,'face':face.eye-8}.get(k,face.base-13)
        if soft:cloth.lay(p,a,a['x']+face.l-2,a['y']+dy,k=='face');continue
        if p.testRenderHint(QPainter.Antialiasing):acts.stamp(p,a['rows'],a['colors'].get,a['x']+face.l-2,a['y']+dy,a.setdefault('store',{}));continue
        for y,row in enumerate(a['rows']):
            x=0
            while x<len(row):
                c=a['colors'].get(row[x]);n=x
                while n<len(row) and row[n]==row[x]:n+=1
                if c:p.fillRect(QRectF(a['x']+x+face.l-2-.02,a['y']+y+dy-.02,n-x+.04,1.04),QColor(c))
                x=n
