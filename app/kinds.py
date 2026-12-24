"""How each kind of hanging character is drawn, and the lines they hang from.

Heads, torsos and colours come from the character's pack. Legs, wings, jelly and cloth are worked out here from
the springs of the body, so they bend with every move."""
from art import *
from motion import *
import time
# Distance from the middle of a body to the ground, and the point that holds the line.
FOOT=dict(sprite=10.,astromech=7.8,climber=9.4,snowman=7.,spider=5.8,bat=6.,ghost=8.5,slime=5.2,cone=9.,scoop=5.2,bud=6.6,crab=5.2)
GRIP=dict(sprite=(0,-14),astromech=(0,-15),snowman=(0,-22.5),spider=(0,-4.6),ghost=(0,-8.4),slime=(0,-5.4),cone=(0,-13.5),scoop=(0,-5),bud=(0,-4.8),crab=(0,-4))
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
def astromech(b,p):
    """A barrel-shaped droid on three rollers, with a swivelling camera dome."""
    real=b.c.parts
    if real and real.can('wheel','torso'):
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        for x,y in ((-5.7,4.3),(0,5.25),(5.7,4.3)):
            p.save();p.translate(x,y);p.rotate(math.degrees(b.phase));real.draw(p,'wheel');p.restore()
        real.draw(p,'torso')
        p.save();p.translate(b.look.v*.78,-9.3);b.skull(p);p.restore()
        return
    p.setPen(Qt.NoPen)
    for x,y in ((-5.7,4.3),(0,5.25),(5.7,4.3)):
        p.setBrush(QColor('#25324a'))
        p.drawEllipse(QPointF(x,y),2.3,2.35)
        p.setPen(QPen(QColor('#93abc5'),.48))
        for i in range(3):
            theta=b.phase+i*math.tau/3
            p.drawLine(QPointF(x,y),QPointF(x+1.75*math.cos(theta),y+1.75*math.sin(theta)))
        p.setPen(Qt.NoPen)
    for x in (-7.0,4.8):
        p.setBrush(QColor(b.limbs['leg']))
        p.drawRoundedRect(QRectF(x,-2.8,2.3,7.2),.65,.65)
    if b.torso:
        b.torso.draw(p)
    p.save()
    p.translate(b.look.v*.78,-9.3)
    b.skull(p)
    p.restore()

SPRITE_FRAMES=dict(idle=(1,),hang=(4,),climb=(12,13,12,14),drag=(4,5,4,6),
                   air=(9,),walk=(1,2,1,3),sit=(11,))
def sprite_frame(b):
    """Pick the sprite for the same movement and clock as the rope and props."""
    parts=b.c.parts
    if parts is None:return
    if key:=getattr(b,'clip_frame',None):return key
    if b.mode=='air' and getattr(b,'guard_start',None) is not None and b.s.grab is not b:
        if b.s.clock-b.guard_start<.075:
            return 'frame-74'
        return 'frame-76' if b.y+b.u*b.foot > b.s.floor-6 and b.vy<0 else 'frame-75'
    if parts.motion and getattr(b,'sprite_action',None):
        action,progress=b.sprite_action
        if frames:=parts.motion.get(action):
            return frames[min(len(frames)-1,int(clamp(progress)*len(frames)))]
    if b.mode in ('rope','fly') and getattr(b,'hoverer',None):
        return b.hoverer.rest_frame(b)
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
        if action=='hang':step=b.s.clock*2.6
        elif action=='climb':step=b.s.clock*6
        elif action=='drag':step=b.s.clock*3
        elif action in ('idle','sit','air'):step=b.s.clock*5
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
                return parts.motion['idle'][0]
            if action=='climb' and stance in ('reach','pour','punch'):
                action='hang'
        if (action in ('hang','idle') or b.mode=='fly' and getattr(b,'stance','')=='ride') and (frames:=parts.motion.get('pose-'+getattr(b,'stance','stand'))):
            return frames[int(b.s.clock*8)%len(frames)]
        if frames:=parts.motion.get(action):
            if action=='walk':step=b.phase*len(frames)/4.65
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
        b.c.parts.draw(p,key)
    else:b.skull(p)

DRAW=dict(sprite=sprite_character,astromech=astromech,climber=climber,snowman=snowman,spider=spider,crab=crab,bat=bat,ghost=ghost,slime=slime,scoop=scoop,cone=cone,bud=bud)
# Lines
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
        w=lambda k:3.2+7.5*abs(2*k-1)**2.6;taper(lambda k:w(k)+1.6,0,lambda _:col(mix(color,'#0b3020',.45),.9),18);taper(w,0,lambda _:col(color),18)
    elif style=='mist':
        for n,wide in ((0,9),(1,5)):taper(wide*.3,wide,lambda k:col(color,(.16 if n==0 else .5)*(.25+.75*k)))
    elif style=='tether':
        for c,w in ((col('#0b1020',.26),4.4),(col(color,.98),2.8)):pen(c,w);p.drawPath(path)
        pen(col('#ff8a4c'),2.8);s=12
        while s<long:x,y,cx,cy=at(s);p.drawLine(QPointF(x-cx*1.6,y-cy*1.6),QPointF(x+cx*1.6,y+cy*1.6));s+=24
    elif style=='vine':
        for c,w in ((col('#0b1020',.22),4.6),(col(color),2.8)):pen(c,w);p.drawPath(path)
        p.setPen(Qt.NoPen);s=10
        while s<long-4:
            x,y,cx,cy=at(s);side=1 if k%2 else -1;z=6.5+1.5*math.sin(seed+k*1.9);nx,ny=-cy*side,cx*side;p.setBrush(col(mix(color,'#b7f07a',.35 if k%3 else .1)));f=QPainterPath(QPointF(x,y));f.quadTo(QPointF(x+nx*z*.2+cx*z*.9,y+ny*z*.2+cy*z*.9),QPointF(x+nx*z+cx*z*.55,y+ny*z+cy*z*.55));f.quadTo(QPointF(x+nx*z*.9-cx*z*.25,y+ny*z*.9-cy*z*.25),QPointF(x,y));p.drawPath(f);s+=13;k+=1
    else:
        wide=4.2 if style=='ice' else 3.
        for c,a,w in (('#0b1020',.26,wide+2),(color,.97,wide)):pen(col(c,a),w);p.drawPath(path)
        if style=='ice':
            p.setPen(QPen(col('#ffffff',.85),1.2));p.drawPath(path.translated(-.9,0));p.setPen(QPen(col('#8fc4e8',.7),.7))
            while s<long:
                x,y,cx,cy=at(s);side=1 if k%2 else -1;size=4.5+2.5*math.sin(seed+k*2.3);nx,ny=-cy*side,cx*side;p.setBrush(col('#d9f1ff',.95))
                p.drawPolygon(QPolygonF([QPointF(x-cx*2.6,y-cy*2.6),QPointF(x+nx*size+cx*1.8,y+ny*size+cy*1.8),QPointF(x+cx*2.8,y+cy*2.8)]));s+=9.5;k+=1
        else:
            # The twist of a climbing rope.
            p.setPen(QPen(col(mix(color,'#b0552a',.55),.9),1.1))
            while s<long:x,y,cx,cy=at(s);p.drawLine(QPointF(x-cx*1.6+cy*1.3,y-cy*1.6-cx*1.3),QPointF(x+cx*1.6-cy*1.3,y+cy*1.6+cx*1.3));s+=6
    p.restore()
LINES=('cord','ice','silk','tail','goo','mist','tether','vine')
# Clothes. Every piece is pixel rows on the 20 wide grid of the pets and is moved to the head that wears it.
PARTS=('back','neck','face','hat')
def wear(p,outfit,face,dark=None):
    """Draw an outfit over a head. face is an acts.Face of the wearer."""
    if not outfit:return
    for k in PARTS:
        a=outfit.get(k)
        if not a:continue
        dy={'hat':face.top-3,'face':face.eye-8}.get(k,face.base-13)
        if p.testRenderHint(QPainter.Antialiasing):acts.stamp(p,a['rows'],a['colors'].get,a['x']+face.l-2,a['y']+dy,a.setdefault('store',{}));continue
        for y,row in enumerate(a['rows']):
            x=0
            while x<len(row):
                c=a['colors'].get(row[x]);n=x
                while n<len(row) and row[n]==row[x]:n+=1
                if c:p.fillRect(QRectF(a['x']+x+face.l-2-.02,a['y']+y+dy-.02,n-x+.04,1.04),QColor(c))
                x=n
