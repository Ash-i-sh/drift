"""A character rendered as one body. Every move is a row of whole pictures ("living": 1 in parts.json), so nothing is
pinned on and nothing moves on its own. Drift's own physics picks the picture: the length of the rope drives the climb,
its pull makes him trail behind it, and the angle he aims at turns the arm. Every picture says where the fist holds the
rope (grip), where the free hand is (carry) and how the head sits (head-x, head-y, head-a), so the rope, the things he
throws, hats and the signs of an activity stay on him. The scripts in build/real/rig make the pictures."""
import math
from PySide6.QtCore import QPointF,QRectF,Qt
from PySide6.QtGui import QColor,QImage,QPainter,QPainterPath,QPen,QRadialGradient,QTransform
import supple
from art import icon
from motion import clamp,smooth
HEAD=.94        # the size of the head in the pictures against the head the hats are drawn for
FADE=.13        # seconds in which one move becomes another
QUICK=.03       # and for a landing: the falling body must not shine through the one that has landed. Two poses far apart are nearly as quick, or he is seen twice
# What the companion is busy with, and the move that shows it. Anything else he does hanging about.
DOING=dict(music='music',calls='music',eat='eat',water='eat',nap='nap',yawn='nap',tasks='work',writing='work',files='work',game='work',video='work',clip='work',code='work',design='work',calendar='work',focus='work',
    happy='cheer',cheer='cheer',play='cheer',alert='greeting',worried='worried',battery='worried',snow='worried',rain='worried')
ROPE=dict(cheer='cheer',flail='worried',up='aim',reach='aim',punch='aim',pour='aim')
FLOOR=dict(crouch='pose-crouch',ride='pose-crouch',reach='pose-reach',punch='pose-punch',wind='pose-wind',pour='pose-offer',sneak='pose-sneak',cheer='pose-cheer',up='pose-cheer',flail='pose-cheer')
def on(b):
    """Whether this body is drawn this way: not an intruder, and not in the Pixel look."""
    return not b.foe and whole(b.c)
# What floats up beside him meanwhile, as the icons Drift uses everywhere. What he holds or wears is in the pictures.
SIGNS=dict(music=(('note','#8ea0ff'),('note','#ff9db8'),('note','#5fdcb0')),calls=(('Mic','#5fdcb0'),),focus=(('Timer','#ff8a7a'),),code=(('code','#85e6ca'),),writing=(('Edit','#ffd27a'),),design=(('Palette','#ff9db8'),),tasks=(('Check','#5fdc9a'),),
    calendar=(('Calendar','#ff8a7a'),),files=(('Folder','#93a0ff'),),clip=(('Clipboard','#c9d2ff'),),video=(('Video','#ff8a7a'),),game=(('Play pad','#93a0ff'),),play=(('Liked','#ff7d9c'),),eat=(),happy=(('Liked','#ff7d9c'),),cheer=(('Check','#5fdc9a'),('Liked','#ff7d9c')),
    alert=(('Alerts','#ffc46b'),),nap=(('zed','#b9c6ff'),),yawn=(('zed','#b9c6ff'),),night=(('Moon','#ffe39a'),),water=(('Water','#6cc4ff'),),rest=(('Wellbeing','#ffb98a'),),charge=(('Charge','#ffd35c'),),battery=(('Battery','#ff8a7a'),),worried=(('Water','#8fd3ff'),),
    rain=(('Rain','#8fd3ff'),),snow=(('Snow','#e6f3ff'),),sun=(('Sun','#ffd35c'),))
LINES=dict(zed=((-.5,-.55,.5,-.55,-.5,.55,.5,.55),),code=((-.45,-.5,-.95,0,-.45,.5),(.45,-.5,.95,0,.45,.5),(.16,-.62,-.16,.62)),note=((-.38,.6,-.38,-.55,.72,-.8,.72,.35),))   # three signs that have no icon
DOTS=dict(note=((-.64,.6),(.46,.35)))
def whole(look):return bool(look.parts and look.parts.living)
class Moves:
    """Which move a body is in, since when, and the picture it came from."""
    def __init__(self):self.name='';self.since=0.;self.before=None;self.key='';self.calm=0.;self.fade=FADE
def aiming(b):
    """The angle of the free arm once somebody has aimed it, 0 down and 180 up, or nothing."""
    from cast import poses
    a=b.joints[0].to
    if abs(a-poses[b.stance][0])>1:return abs((a+180)%360-180)   # behind him he points as high, on his free side
def catches(b):
    """Whether his knees take a fall: he has pictures for it, and no scene shows a picture of its own just now."""
    return on(b) and 'land' in b.c.parts.motion and not b.clip_frame and getattr(b,'guard_start',None) is None
def choose(b,t):
    """The move for this moment and, for the ones the physics drives, how far along it is from 0 to 1."""
    s=b.s;parts=b.c.parts;m=parts.motion;now=b.moves.name
    if b.kind=='scoop' and 'scoop' in m:return ('scoop-air' if b.mode=='air' and 'scoop-air' in m else 'scoop'),None   # and this is that part
    if b.mode=='rope':
        if not b.full and 'empty' in m:return 'empty',None   # part of him is somewhere else
        # Pulled along, he trails behind the rope. It takes a moment of calm to end, or he would twitch at every turn of a swing.
        pull=b.lag.v*b.face/9
        if abs(pull)>.16:b.moves.calm=t
        if getattr(s,'grab',None) is b or abs(pull)>.3 or now=='sway' and t-b.moves.calm<.35:
            if b.doing in parts.own:b.doing=''   # his own action is over then: later it would start from the beginning and be cut off
            return 'sway',clamp(.5+.5*pull)
        if b.doing:return b.doing,None
        long=s.len if getattr(s,'hero',None) is b else None   # a visitor hangs on a rope of his own
        if long and abs(long.to-long.v)>(1.5 if now=='climb' else 6):return 'climb',(-long.v/(parts.cycle*b.u*max(.01,b.scale.v)))%1
        angle=aiming(b)
        if angle is not None or ROPE.get(b.stance)=='aim':
            from cast import poses
            return 'aim',clamp(((poses[b.stance][0] if angle is None else angle)-parts.span[0])/(parts.span[1]-parts.span[0]))
        if move:=ROPE.get(b.stance):return move,None
        return next((k if k in m else DOING[k] for k in b.kinds if k in m or DOING.get(k) in m),'hang'),None   # a row with the very name of the activity comes first
    if getattr(s,'grab',None) is b:return 'drag',None
    if b.running and b.mode in ('floor','show'):return 'walk',b.phase/4.6%1
    if b.mode in ('show','floor') and b.act in m and b.act not in DOING.values():return b.act,None   # a story asks for it by its own word, or it is one of his own actions. What he does on the rope looks wrong down here
    if b.mode in ('air','drift','fly') and b.stance!='ride':return ('flight' if b.mode=='fly' and 'flight' in m else 'air'),None
    if b.mode=='floor' and 'land' in m and (at:=(t-b.landed)*parts.pace.get('land',16.)/len(m['land']))<1:return 'land',at
    angle=aiming(b)
    if b.mode=='floor' and angle is not None and angle>45:return ('pose-reach' if angle>125 else 'pose-offer'),None
    return FLOOR.get(b.stance,'idle'),None
def timed(b):
    """The picture somebody chose for this very moment: a scene that was timed by hand, a guard in a fall, a move that goes with a tool. It comes before anything he would do by himself."""
    if key:=getattr(b,'clip_frame',None):return key
    motion=b.c.parts.motion
    if b.mode=='air' and getattr(b,'guard_start',None) is not None and b.s.grab is not b:
        if b.s.clock-b.guard_start<.075:return 'frame-74'
        return 'frame-76' if b.y+b.u*b.foot>b.s.floor-6 and b.vy<0 else 'frame-75'
    if motion and getattr(b,'sprite_action',None):
        action,progress=b.sprite_action
        if row:=motion.get(action+'-fine') or motion.get(action):return row[min(len(row)-1,int(clamp(progress)*len(row)))]
def frame(b):
    """The picture for this moment."""
    t=b.s.clock;now=b.moves;parts=b.c.parts
    if (key:=timed(b)) and key in parts.box:now.name='';now.key=key;return key   # his own moves go on from here
    name,at=choose(b,t)
    if name not in parts.motion:name,at='hang' if b.mode=='rope' else 'idle',None
    if not b.nose:   # his nose is off: the same move without it, or the nearest one there is
        for k in (name,'hang' if b.mode=='rope' else 'idle'):
            if 'bare-'+k in parts.motion:at=at if k==name else None;name='bare-'+k;break
    new=name!=now.name
    if new:now.before=now.key or None;now.name=name;now.since=t;now.calm=t
    row=parts.motion[name];n=len(row)
    if at is None:k=int((t-now.since)*parts.pace.get(name,10.)+1e-6)%n
    elif name.removeprefix('bare-') in ('sway','aim'):k=round(at*(n-1))   # from one end to the other
    else:k=int(at*n)%n                               # round and round
    now.key=row[k]
    if new:now.fade=QUICK if name=='land' else fading(parts,now.before,now.key)
    return now.key
def hands(b):
    """Whether his hands go with the rope: one body, or a painted one with enough pictures of a climb. In a scene that was timed by hand the rope keeps its own time."""
    return b.mode=='rope' and not b.clip_frame and (on(b) or not b.foe and not b.hoverer and bool(b.c.parts) and len(b.c.parts.motion.get('climb',()))>=8)
def climb(b,rope,before,dt):
    """He takes the rope hand over hand, so it gets no shorter or longer than his hands can manage. A long way goes quicker."""
    most=dt*max(26*b.u*b.scale.v,1.2*abs(rope.to-before))
    if abs(rope.v-before)>most:rope.v=before+math.copysign(most,rope.v-before);rope.vel=math.copysign(most/dt,rope.v-before) if dt else 0.
def slack(b):
    """How far the rope runs on below the fist, in body units."""
    return b.c.parts.extra.get(frame(b),{}).get('slack',0.) if b.mode=='rope' else 0.
def head(b):
    """Where the head is in the picture: x, y and how far it leans."""
    e=b.c.parts.extra.get(frame(b),{});return e.get('head-x',0.),e.get('head-y',-11.6),e.get('head-a',0.)
def draw(b,p):
    parts=b.c.parts;key=frame(b);now=b.moves;p.setRenderHint(QPainter.SmoothPixmapTransform);k=(b.s.clock-now.since)/now.fade
    if supple.on(b):
        supple.draw(b,p,key)   # a timed picture is one painting, held for a while: it bends and breathes
        if 'head-x' not in parts.extra[key]:return
    elif now.before in parts.box and 0<=k<1:blend(p,parts,now.before,key,k)
    else:parts.draw(p,key)
    if not (b.outfit or b.kinds):return
    x,y,a=head(b)
    if b.outfit:p.save();p.translate(x,y);p.rotate(a);p.scale(HEAD,HEAD);b.c.clothed(p,{k:a for k,a in b.outfit.items() if k!='hat'} if b.c.ownhat else b.outfit,True);p.restore()   # his own hat stays on
    signs(p,[k for k in b.kinds if k not in parts.signed],b.now,x+8.6,y-1.5)
def puffs(p,bits):
    """The dust of a step or a landing: soft, growing and fading, drawn behind him."""
    p.save();p.setPen(Qt.NoPen)
    for x,y,_,_,s,c,t,life,_ in bits:
        k=clamp(t/life);r=min(7.5,s*(1.1+.8*k));g=QRadialGradient(QPointF(x,y),r)
        for at,a in ((0,.62),(.5,.4),(1,0)):q=QColor(c);q.setAlphaF(a*(1-k));g.setColorAt(at,q)
        p.setBrush(g);p.drawEllipse(QPointF(x,y),r,r)
    p.restore()
def signs(p,kinds,t,x,y,size=4.4,rise=8.):
    """Two signs of what he is doing on their way up beside him, upright however he hangs."""
    row=[a for k in kinds for a in SIGNS.get(k,())]
    if not row:return
    m=p.transform();z=math.sqrt(abs(m.determinant()));p.save();p.setRenderHint(QPainter.Antialiasing);full=p.opacity()
    for j in range(2):
        n=t/3.2+j/2;k=n%1;turn=2*int(n)+j;name,tint=row[turn%len(row)];show=smooth(k/.16)*(1-smooth((k-.7)/.3))
        if show<.02:continue
        q=m.map(QPointF(x+.7*math.sin(k*7+turn),y-rise*k));p.setTransform(QTransform.fromTranslate(q.x(),q.y()).scale(z,z));p.rotate(9*math.sin(k*6+turn));s=size*(.7+.3*smooth(k*3))
        for color,low,strength in (('#0a0e18',.28,.5),(tint,0,1.)):   # a soft shadow keeps it readable on any desktop
            p.setOpacity(full*show*strength);sign(p,name,low,QColor(color),s)
    p.restore()
def sign(p,name,y,color,s):
    if name not in LINES:icon(p,0,y,name,color,s);return
    p.setPen(QPen(color,s*.13,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.setBrush(Qt.NoBrush)
    for line in LINES[name]:
        way=QPainterPath(QPointF(line[0]*s*.5,y+line[1]*s*.5))
        for i in range(2,len(line),2):way.lineTo(line[i]*s*.5,y+line[i+1]*s*.5)
        p.drawPath(way)
    p.setPen(Qt.NoPen);p.setBrush(color)
    for u,v in DOTS.get(name,()):p.drawEllipse(QPointF(u*s*.5,y+v*s*.5),s*.16,s*.13)
def worn(p,parts,kinds,t):
    """The same for the face in the notch, in the units of its head."""
    if {'music','calls'}&set(kinds) and 'headphones' in parts.box:parts.draw(p,'headphones')
    if 'eat' in kinds:nibble(p,parts.box['head'],t)
    signs(p,kinds,t,8.4,-1.,4.6,7.)
def nibble(p,head,t):
    """The big face has no hands, so the treat comes to his mouth by itself: three bites with crumbs, then the next one."""
    k=t/1.8%1;bites=min(3,int(k*4));since=k*4-int(k*4);show=smooth(k/.08)*(1-smooth((k-.86)/.1));r=head.height()*.17
    if show<.02:return
    near=1-smooth(since/.3) if bites else 0.   # it jumps to his mouth at a bite and sinks back
    x=head.center().x()+head.width()*(.17-.05*near);y=head.top()+head.height()*(.84-.05*near)
    p.save();p.setPen(Qt.NoPen);p.translate(x,y);p.rotate(8*math.sin(t*3));p.scale(show,show)
    dough=QPainterPath();dough.addEllipse(QPointF(0,0),r,r)
    for u,v in ((-.75,-.62),(.12,-.9),(-.95,.3))[:bites]:gone=QPainterPath();gone.addEllipse(QPointF(u*r,v*r),r*.62,r*.62);dough=dough.subtracted(gone)
    p.setBrush(QColor(40,20,10,70));p.drawPath(dough.translated(0,r*.12));p.setBrush(QColor('#d99a4e'));p.drawPath(dough);p.setClipPath(dough);p.setBrush(QColor('#e9b36b'));p.drawEllipse(QPointF(-r*.12,-r*.16),r*.8,r*.78)
    p.setBrush(QColor('#5b3420'))
    for u,v in ((.42,-.2),(.05,.42),(.5,.45),(-.3,.02),(-.42,.62)):p.drawEllipse(QPointF(u*r,v*r),r*.15,r*.13)
    p.restore()
    if bites and since<.8:
        p.save();p.setPen(Qt.NoPen);p.setBrush(QColor('#d99a4e'));p.setOpacity(p.opacity()*(1-since/.8))
        for j in range(4):p.drawEllipse(QPointF(x+r*((j-1.5)*.5+(j-1.5)*since),y+r*(-.3+2.6*since*since+.25*(j%2))),r*.1,r*.09)
        p.restore()
def held(ends,m):
    """Both hold the rope: turned and sized a little round the fist, so that fist and head of the two meet all the time."""
    lines=[(e['head-x']-e['grip-x'],e['head-y']-e['grip-y']) for e in ends];far=[math.hypot(*v) for v in lines]
    if min(far)<4 or max(far)>1.35*min(far):return None
    turn=[math.degrees(math.atan2(y,x)) for x,y in lines];apart=(turn[1]-turn[0]+180)%360-180
    gx,gy=[ends[0][k]+(ends[1][k]-ends[0][k])*m for k in ('grip-x','grip-y')];length=far[0]+(far[1]-far[0])*m;out=[]
    for e,r,way in ((ends[0],far[0],apart*m),(ends[1],far[1],-apart*(1-m))):s=length/r;out.append(QTransform().translate(gx,gy).rotate(way).scale(s,s).translate(-e['grip-x'],-e['grip-y']))
    return out
def meet(parts,a,b,k):
    """How the two pictures lie on each other, k of the way from one to the other."""
    heads=[parts.extra.get(key,{}) for key in (a,b)]
    if all('head-x' in e and 'grip-x' in e for e in heads) and (moved:=held(heads,smooth(k))):pass
    elif all('head-x' in e for e in heads):     # Both go the way his head goes, so there is one frog who moves and not two.
        (x,y,r),(x2,y2,r2)=[(e['head-x'],e['head-y'],e.get('head-a',0.)) for e in heads];m=smooth(k);hx,hy,hr=x+(x2-x)*m,y+(y2-y)*m,r+(r2-r)*m
        moved=[QTransform().translate(hx,hy).rotate(hr-e.get('head-a',0.)).translate(-e['head-x'],-e['head-y']) for e in heads]
    else:moved=[QTransform(),QTransform()]
    return moved
def fading(parts,a,b):
    """How long one picture takes to become the other: the usual time when the two shapes are alike, a moment when they are far apart."""
    if a not in parts.box or b not in parts.box:return FADE
    moved=meet(parts,a,b,.5);box=moved[0].mapRect(parts.box[a]).united(moved[1].mapRect(parts.box[b]));z=28/max(1.,box.width(),box.height());w,h=max(1,math.ceil(box.width()*z)),max(1,math.ceil(box.height()*z));seen=[]
    for key,way in zip((a,b),moved):
        out=QImage(w,h,QImage.Format_ARGB32_Premultiplied);out.fill(0);q=QPainter(out);q.setRenderHint(QPainter.SmoothPixmapTransform);q.scale(z,z);q.translate(-box.x(),-box.y());q.setTransform(way,True);parts.draw(q,key);q.end()
        seen.append(out.convertToFormat(QImage.Format_Alpha8));
    one,two=[bytes(i.constBits()) for i in seen];both=sum(min(x,y) for x,y in zip(one,two));all_=sum(max(x,y) for x,y in zip(one,two))
    return QUICK+(FADE-QUICK)*smooth((both/max(1,all_)-.5)/.3)
def blend(p,parts,a,b,k):
    """One picture turning into the other. Mixed on their own first, so the body never lets the desktop through."""
    k=max(0.,min(1.,k));moved=meet(parts,a,b,k)
    box=moved[0].mapRect(parts.box[a]).united(moved[1].mapRect(parts.box[b])).adjusted(-.5,-.5,.5,.5);t=p.transform();d=p.device();z=math.hypot(t.m11(),t.m12())*(d.devicePixelRatioF() if d else 1.)
    def layer(key,way,strength):
        out=QImage(max(1,math.ceil(box.width()*z)),max(1,math.ceil(box.height()*z)),QImage.Format_ARGB32_Premultiplied);out.fill(0);q=QPainter(out);q.setRenderHint(QPainter.SmoothPixmapTransform)
        q.scale(z,z);q.translate(-box.x(),-box.y());q.setTransform(way,True);q.setOpacity(strength);parts.draw(q,key);q.end();return out
    # The new one comes in over the whole old one, and then the old one goes behind it: one of them is always solid.
    out=layer(a,moved[0],min(1.,2-2*k));q=QPainter(out);q.drawImage(0,0,layer(b,moved[1],min(1.,2*k)));q.end()
    p.drawImage(QRectF(box.x(),box.y(),out.width()/z,out.height()/z),out)
