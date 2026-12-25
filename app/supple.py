"""Physics for a character painted as whole pictures. The picture itself bends, in one piece: below the fist it trails
behind the rope, on the floor it leans over planted feet, in the air the legs follow the chest. It breathes, and a pose
that comes after a rest starts nearer to the one before and settles into place. Nothing is cut out and nothing is pinned
on: what holds him (the fist or the soles) stays where it is, the head keeps its shape, and a point asked for by name
moves with the picture. A body with "living" pictures (living.py) has all this painted in already, and comes here only for the pictures of a timed scene."""
import math
from PySide6.QtCore import QPointF,QRectF
from PySide6.QtGui import QImage,QPainter,QTransform
from motion import Spring,clamp,smooth
SLICES=12               # enough for a smooth curve at the size a companion has
BREATH=3.6              # seconds
TALL=21.                # a painted figure from the soles to the crown, in body units
NECK,WAIST=.36,.62      # how far down the head and the chest end
REST=.2                 # seconds a pose has to stand before the next one comes as a new one, and not as the next step
STEP=.04                # seconds for each picture painted for the way from one pose to the next
FADE=.1                 # seconds in which one picture turns into the next, where they do not come quicker than that and he does not walk
def whole(b):
    """Whether this body is painted whole: not an intruder, not a suit of plates."""
    parts=b.c.parts;return bool(getattr(b,'give',None) and not b.foe and not b.armour and parts and (parts.motion or b.kind=='sprite'))
def on(b):
    """Whether the picture he is in is bent here. A living body has it painted in, but for the pictures of a timed scene."""
    if not whole(b):return False
    if not b.c.parts.living:return True
    from living import timed
    return timed(b) in b.c.parts.box
class Give:
    """What a body still has to absorb. It watches where the body really goes, so it works on the rope, in the hand, in flight and in a scene alike."""
    def __init__(self):
        self.lean=Spring(0,.01);self.down=Spring(0,.004);self.side=Spring(0,.004);self.stand=Spring(0,.004)
        self.paint=Spring(0,.004)    # 1 where the breath is painted in
        self.steady=Spring(0,.004)   # 1 in a timed scene: its flames and props are at fixed places
        self.hold=Spring(0,.004)     # 1 in a pose that is held by one who `lives` in it: his props hang on him, so he breathes and sways there too
        self.key=self.before='';self.road=();self.held=self.t=0.;self.at=None;self.now=();self.of=None;self.ran=False;self.mixed=-1.
    def step(self,b,dt):
        if dt<=0:return
        self.t+=dt;self.held+=dt;self.of=None;x=b.x
        going=(x-self.at)/dt if self.at is not None else 0.;self.at=x
        if abs(going)<2600:self.lean.to=clamp(-going*.02,-9.,9.)     # faster than that he was put somewhere else
        self.lean.step(dt,'trail');self.stand.to=float(planted(b));self.stand.step(dt,'settle');self.steady.to=float(bool(b.clip_frame or (alive:=getattr(b.hoverer,'breathes',None)) and alive(b)));self.steady.step(dt,'settle')
        self.down.step(dt,'settle');self.side.step(dt,'settle')
        if key:=showing(b):self.turn(b,key);lives=getattr(b.hoverer,'lives',False);self.paint.to=float(lives and key in b.c.parts.painted_in);self.hold.to=float(lives and self.held>.12 and key not in b.c.parts.breathing)
        self.paint.step(dt,'settle');self.hold.step(dt,'settle')
    def turn(self,b,key):
        """Another picture. One that comes after a rest starts nearer to where the last one was."""
        if key==self.key:return
        parts=b.c.parts;lives=getattr(b.hoverer,'lives',False);ran,self.ran=self.ran,b.running
        if lives and (parts.home.get(key) and parts.home.get(key)==parts.home.get(self.key) or {self.key,key}<=parts.breathing):   # the rest or the walk goes on, and so does a way that led into it
            if key in parts.slow:self.before=self.key;self.road=();self.mixed=self.t
            self.key=key;return
        if not lives and self.held<len(self.road)*STEP:self.road=way(b,self.before,key) or self.road;self.key=key;return   # still under way when the next picture comes: he goes on, to where he is wanted now
        box=b.c.parts.box
        if self.key in box and key in box and self.held>REST:
            a,c=box[self.key],box[key];much=1-.6*clamp(self.steady.v);self.of=None
            self.down.v=clamp(self.down.v+((c.top()-a.top()) if self.stand.v>.5 else (c.bottom()-a.bottom()))*-.34*much,-1.5,1.5)
            self.side.v=clamp(self.side.v+(a.center().x()-c.center().x())*.3*much,-1.3,1.3);self.down.to=self.side.to=0.
        road=way(b,self.key,key)
        if lives:   # neighbours need no fade, it would show what he holds twice; into one of the single poses he always goes by the way painted for it
            rested=self.held>FADE*.8 and (self.key,key) not in parts.neighbours or key in parts.motion.get('collectible',())
            self.before=self.key if rested and not b.running or road and (rested or ran!=b.running) else ''
        else:self.before=self.key if self.held>FADE*.8 and (not b.running or road) or known(b,self.key,key) else ''
        self.road=road if self.before else ();self.key=key;self.held=0.
def way(b,a,key):
    """The pictures painted for the way from one pose to another. A hero may know more of them than that (Gauntlet.way)."""
    parts=b.c.parts;return (parts.way(a,key) if getattr(b.hoverer,'lives',False) else parts.between.get((a,key))) or known(b,a,key)
def known(b,a,key):
    own=getattr(b.hoverer,'way',None)
    return own(b.c.parts,a,key) if own and a else ()
def showing(b):
    """The picture he is seen in: a story has its own, everything else goes by what he does."""
    from kinds import sprite_frame
    story=getattr(b.s,'suit_scene',None);rig=getattr(story,'rig',None) if story and story.body is b else None
    return rig.key if rig else sprite_frame(b)
def planted(b):
    """Whether his soles carry him."""
    if b.mode=='floor' or getattr(b.hoverer,'stands',False):return True
    return b.mode=='show' and abs(b.y+b.foot*b.u*b.scale.v-b.s.ground(b.x))<b.u
def shape(b,key,fresh=True):
    """How the picture is bent right now: rows of (height in the picture, sideways, down, width), from the top. What is not `fresh` is on its way out and gets no push."""
    g=b.give;parts=b.c.parts;rope=b.mode=='rope' and not b.hoverer;of=(key,rope,b.face,g.t,fresh)
    if g.of==of:return g.now
    if own:=getattr(b.hoverer,'shape',None):
        if rows:=own(b,key,fresh):g.of=of;g.now=rows;return rows
    box=parts.box[key];top,foot=box.top(),box.bottom();high=max(top,foot-TALL*(1-NECK));waist=foot-TALL*(1-WAIST);t=g.t
    hold=clamp(g.hold.v)*(1-clamp(g.paint.v));still=1-.75*(s:=clamp(g.steady.v));base=still*(1+(getattr(b.hoverer,'deep',1.)-1)*(1-s))*(1-clamp(g.paint.v));calm=max(base,hold)   # a heavy one breathes deeper
    wave=.5-.5*math.cos(t*math.tau/BREATH);air=calm*wave;trail=g.lean.v*b.face*still;side,push=(g.side.v,g.down.v) if fresh else (0.,0.);stand=0. if rope else clamp(g.stand.v);grip=parts.point(key,'grip') if rope else None;pin=min(grip[1],foot-6) if grip else high
    heel=parts.point(key,'ankle') if rope and b.stance=='invert' else None   # head down on a thread
    span=max(6.,foot-pin);idle=calm*((.5*math.sin(t*1.45)+.18*math.sin(t*2.3+1)) if rope else .5*math.sin(t*1.6));step=(foot-top)/SLICES if grip or heel else 0.;rows=[]   # the slice the fist is in stays as it is
    if hold:   # where his own chest is: his head may be larger than that of a figure of TALL
        slice_=(foot-top)/SLICES;eye,mouth=parts.point(key,'eye') or (0.,high-4.),parts.point(key,'mouth') or (0.,high-2.);neck=mouth[1]+2.4+slice_;crown=2.2*eye[1]-1.2*mouth[1]-4.-slice_
    for j in range(SLICES+1):
        y=top+(foot-top)*j/SLICES;wide=1+.022*base*wave*smooth(1-abs(y-(high+waist)/2)/5)
        if heel:
            # Held at one ankle: the head is the far end, and keeps its shape there.
            k=clamp((heel[1]-max(y,high)-step)/max(6.,heel[1]-high));rows.append((y,-(trail*.34+idle+side)*k*k,-.34*air*smooth((waist-y)/(waist-high))-push*k,wide));continue
        # Held above: what hangs below follows.
        k=clamp((y-pin-step)/span);x=(trail*.44+idle+side)*k*k;down=.42*base*wave*smooth((y-high)/(waist-high))+push*k
        if stand:
            # Held below: the soles are planted, the head rides on top.
            k=smooth((foot-y)/max(6.,foot-high));x2=(trail*.15+.36*calm*math.sin(t*1.1)+side)*k;down2=-.42*air*smooth((waist-y)/(waist-high))+push*k
            x+=(x2-x)*stand;down+=(down2-down)*stand
        if hold:
            # The chest fills, it rises and leans over the hips with the head as one piece, and what he holds above his head comes after them.
            up=smooth((neck+6-y)/6);x+=hold*(.6*math.sin(t*1.9)*up+.09*math.sin(t*1.9-.9)*max(0.,crown-y));down-=.45*hold*wave*up;wide+=.035*hold*wave*smooth(1-abs(y-neck-1)/4.5)
        rows.append((y,x,down,wide))
    g.of=of;g.now=rows;return rows
def moved(b,key,at):
    """Where a point of the picture is while it is bent."""
    if at is None or key not in b.c.parts.box:return at
    rows=shape(b,key);top,end=rows[0][0],rows[-1][0];k=clamp((at[1]-top)/((end-top) or 1.))*SLICES;j=min(SLICES-1,int(k));k-=j
    a,c=rows[j],rows[j+1];return at[0]*(a[3]+(c[3]-a[3])*k)+a[1]+(c[1]-a[1])*k,at[1]+a[2]+(c[2]-a[2])*k
def draw(b,p,key):
    """The picture as it is bent now. The one before stays behind it until it is all there, so one of them is always solid."""
    if own:=getattr(b.hoverer,'paint',None):own(b,p,key);return     # a hero with loose cloth draws himself
    g=b.give;g.turn(b,key);parts=b.c.parts
    if key==g.key and (row:=g.road):
        if (n:=int(g.held/STEP))<len(row):bent(b,p,row[n]);return
        bent(b,p,key);return
    k=((g.t-g.mixed)/.13 if {g.before,key}<=parts.slow else g.held/FADE) if g.before in parts.box and key==g.key else 1.
    if k>=1:bent(b,p,key);return
    full=p.opacity();p.setOpacity(full*min(1.,2-2*k));bent(b,p,g.before,False);p.setOpacity(full*min(1.,2*k));bent(b,p,key);p.setOpacity(full)
def bent(b,p,key,fresh=True):
    """One picture in slices, each slanted as a whole, so there is no seam and no gap."""
    parts=b.c.parts;p.setRenderHint(QPainter.SmoothPixmapTransform);rows=shape(b,key,fresh)
    if p.opacity()<.999 and p.device():
        # The slices lie a hair over each other. Seen through, that would be a stripe, so they are put together first.
        t=p.transform();at=t.mapRect(parts.box[key].adjusted(-10,-4,10,4)).toAlignedRect();ratio=p.device().devicePixelRatioF();layer=QImage(max(1,round(at.width()*ratio)),max(1,round(at.height()*ratio)),QImage.Format_ARGB32_Premultiplied)
        if layer.width()*layer.height()<4e6 and not layer.isNull():
            layer.setDevicePixelRatio(ratio);layer.fill(0);q=QPainter(layer);q.setTransform(t*QTransform.fromTranslate(-at.x(),-at.y()));bent(b,q,key,fresh);q.end();p.setTransform(QTransform());p.drawImage(QPointF(at.topLeft()),layer);p.setTransform(t);return
    if max(abs(r[1])+abs(r[2]) for r in rows)<.04:parts.draw(p,key);return
    box=parts.box[key];t=p.transform();d=p.device();ratio=d.devicePixelRatioF() if d else 1.;i=parts.image(key,box.width()*math.hypot(t.m11(),t.m12())*ratio,False)
    W,H=i.width(),i.height();s=box.width()/W;h=H/SLICES;aa=p.testRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.Antialiasing,False)
    for j in range(SLICES):
        (y0,x0,d0,w0),(y1,x1,d1,w1)=rows[j],rows[j+1];w=(w0+w1)/2;a,c=y0+d0,y1+d1
        # From the pixels of the picture to body units: the width along it, the slant down it.
        p.setTransform(QTransform(s*w,0,(x1-x0)/h,(c-a)/h,box.x()*w+x0-(x1-x0)*j,a-(c-a)*j)*t);r=QRectF(0,max(0.,j*h-1.2),W,h+min(j*h,1.2));p.drawImage(r,i,r)   # a hair over the one before, or a pixel between them stays empty
    p.setTransform(t);p.setRenderHint(QPainter.Antialiasing,aa)
