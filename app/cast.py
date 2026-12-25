"""Characters that hang from the notch on a real rope.

A character is a pack: drawings as pixel rows, a rope style and a list of tricks. The tricks live here, so a
new pack can mix them without bringing any code. The rope is a chain of points, the body is a weight on its
end and every limb is a spring, so no two moves are quite the same."""
from art import *
from motion import *
from core import *
from kinds import *
from plays import Plays,TRICKS,SMALL
from performer import hoverer
from suit_idle import GESTURES,flames,readable
import random,re,time,acts,cloth,real,living,supple,armour,stories,report,native,screen_play,spider,doom,scarlet,strange,superman,thor
from PySide6.QtCore import QTimer,QRect,QPoint
from PySide6.QtGui import QRegion,QCursor,QTransform
from PySide6.QtWidgets import QWidget
G=1900.                       # gravity, pixels per second squared
CREW_CLIPS=frozenset(('clip-trio','clip-squall','clip-kabuto','clip-monster','clip-seis','clip-superpose','clip-soulking','clip-karate'))
wish=lambda a,b:random.uniform(a,b)
# Eight angles in degrees: front arm, back arm, front leg, back leg, each as upper and lower part.
# 0 points to the feet, 90 points forward, 180 points to the head.
poses=dict(
 hang=(150,168,18,-8,64,-30,-64,30),cling=(150,168,18,-8,13,-17,-13,17),stand=(16,30,-16,4,9,-3,-9,-5),crouch=(60,92,-42,10,72,-42,-28,-88),air=(128,152,-128,-150,48,-34,-26,-74),
 reach=(176,180,-18,6,16,-18,-12,-22),punch=(92,90,-46,48,52,8,-48,-66),wind=(-70,28,60,96,44,-16,-34,-60),cheer=(150,178,-150,-178,14,-4,-14,-8),
 flail=(120,60,-95,-150,60,-10,-60,-30),drift=(62,96,-54,-84,24,-12,-30,-48),up=(172,178,-172,-178,16,-18,-12,-22),sneak=(96,104,88,98,30,-30,-20,-50),pour=(84,70,-20,10,10,-4,-10,-8),ride=(100,96,-100,-96,44,-30,-40,-74))
poses['invert']=(22,45,-35,-57,11,2,-31,-3)

class Chain:
    """Verlet rope. Pinned at the top, and at the bottom while somebody holds it."""
    def __init__(self,a,b,length,style,color):
        self.n=max(6,min(22,round(length/11)));self.length=length;self.style=style;self.color=color;self.age=0.;self.free=False;self.grow=1.;self.after=();self.seed=random.random()*9
        self.p=[[lerp(a[0],b[0],k/self.n),lerp(a[1],b[1],k/self.n)] for k in range(self.n+1)];self.q=[v[:] for v in self.p]
    def step(self,dt,top=None,end=None):
        self.age+=dt;drag=math.exp(-dt*1.6)
        for v,o in zip(self.p,self.q):
            x,y=v;v[0]+=(x-o[0])*drag;v[1]+=(y-o[1])*drag+G*dt*dt*.8;o[0],o[1]=x,y
        part=self.length/self.n
        for _ in range(10):
            if top:self.p[0][:]=top
            if end:self.p[-1][:]=end
            for a,b in zip(self.p,self.p[1:]):
                dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy) or 1e-6
                if l>part:k=(l-part)/l/2;a[0]+=dx*k;a[1]+=dy*k;b[0]-=dx*k;b[1]-=dy*k
        if top:self.p[0][:]=top
        if end:self.p[-1][:]=end
    def path(self):
        pts=[*self.p[:max(2,round(1+self.n*self.grow))],*self.after];path=QPainterPath(QPointF(*pts[0]))
        for a,b in zip(pts[1:],pts[2:]):path.quadTo(QPointF(*a),QPointF((a[0]+b[0])/2,(a[1]+b[1])/2))
        path.lineTo(QPointF(*pts[-1]));return path
    def rect(self):
        xs,ys=[v[0] for v in (*self.p,*self.after)],[v[1] for v in (*self.p,*self.after)];return QRectF(min(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys)).adjusted(-12,-12,12,12)
    def draw(self,p):
        a=1-smooth((self.age-.5)/.7) if self.free else 1
        if a>0:strand(p,self.path(),self.style,self.color,a,self.seed)
class Sprite:
    """Pixel rows drawn as small squares, so they stay crisp at any angle."""
    def __init__(self,d,colors):
        self.rows=[str(r)[:40] for r in (d.get('rows') or [])[:40]];self.w=max(map(len,self.rows),default=0);self.h=len(self.rows)
        self.x=float(d.get('x',-self.w/2));self.y=float(d.get('y',-self.h/2));self.colors=colors;self.store={};self.cells=any(k in colors for row in self.rows for k in row)
    def draw(self,p,swap=None):acts.stamp(p,self.rows,lambda k:(swap or {}).get(k) or self.colors.get(k),self.x,self.y,self.store,id(swap) if swap else 0)
class Character:
    """Checked contents of character.json."""
    @property
    def unit(self):
        """How many pixels one unit of his body is. A living body may say it for itself, so the pixel look keeps its size."""
        return self.parts.size if self.parts and self.parts.living and self.parts.size else self.size
    def __init__(self,folder,built=False):
        d=json.loads((folder/'character.json').read_text('utf-8-sig'));self.folder=folder;self.built=built;self.id=str(d['id']);self.version=int(d['version']);self.name=str(d.get('name') or self.id)[:40]
        if not re.fullmatch(r'[a-z0-9-]{1,40}',self.id):raise ValueError('Bad id')
        good=lambda c:isinstance(c,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',c)
        tones=lambda v:{str(k)[:1]:c for k,c in dict(v or {}).items() if good(c)}
        self.colors=tones(d.get('colors'));self.blink=tones(d.get('blink'));self.body=d.get('body') if d.get('body') in DRAW and d.get('body')!='scoop' else 'climber';self.guest=bool(d.get('guest'));self.treat=str(d.get('treat') or 'leaf')[:40]
        part=lambda k:Sprite(d[k],self.colors) if isinstance(d.get(k),dict) else None
        self.head,self.torso,self.villain,self.prize,self.nose=map(part,('head','torso','villain','prize','nose'))
        l=d.get('limbs') or {};self.limbs={k:l[k] if good(l.get(k)) else '' if k=='tail' else '#5fd3a6' for k in ('arm','hand','leg','foot','tail')}
        l=d.get('villainLimbs') or {};self.foe={k:l[k] if good(l.get(k)) else '#6b5a8e' for k in ('arm','hand','leg','foot')}
        r=d.get('rope') or {};self.style=r.get('style') if r.get('style') in LINES else 'cord';self.line=r.get('color') if good(r.get('color')) else '#ffffff'
        self.length=clamp(float(r.get('length',110)),14,240);self.size=clamp(float(d.get('scale',3)),1.5,5);self.tricks=[t for t in d.get('tricks') or [] if t in TRICKS];num=lambda k,low,high,v:clamp(float(d[k]),low,high) if isinstance(d.get(k),(int,float)) else v
        self.steady=self.body not in ('climber','bat') or bool(d.get('upright'));self.pack=d['pack'] if good(d.get('pack')) else '';self.reach=num('reach',.6,2,1.);self.tempo=num('tempo',.3,1.5,1.);self.ownhat=int(num('hatRows',0,20,0));self.small=Sprite(dict(rows=self.head.rows[self.ownhat:],x=self.head.x,y=self.head.y+self.ownhat),self.colors) if self.ownhat and self.head else None
        e=d.get('face') or {};self.anchors={k:clamp(float(e[k]),-8,40) for k in ('eye','mouth','x','top') if isinstance(e.get(k),(int,float))};self.box=[float(v) for v in e['box']][:4] if isinstance(e.get('box'),list) and len(e['box'])==4 else None
        if not self.head or not self.head.cells:raise ValueError('A character needs a head')
        self.parts=None
        if isinstance(d.get('parts'),str) and re.fullmatch(r'[a-z0-9-]{1,40}',d['parts']):
            # Rendered pictures for each body part. If any is missing or broken, the pixel drawing stays.
            try:self.parts=real.Parts(folder/d['parts'])
            except (OSError,ValueError,KeyError,TypeError):self.parts=None
        self.rendered=self.parts
        self.clips=self.parts.clips if self.body=='sprite' and self.parts else {}
        self.tricks[:0]=self.clips
        self.collection=str(d.get('collection') or 'Drift originals')[:40]
        self.role=str(d.get('role') or '')[:65]
        self.routine=str(d.get('routine') or '')[:70]
        self.partner=str(d.get('partner') or '')[:40]
        self.cape=d['cape'] if good(d.get('cape')) else ''
        physics=d.get('physics') if isinstance(d.get('physics'),dict) else {}
        def limit(key,default,minimum,maximum):
            value=physics.get(key)
            return clamp(float(value),minimum,maximum) if isinstance(value,(float,int)) and math.isfinite(value) else default
        self.gravity=limit('gravity',1.,.6,1.6)
        self.tension=limit('tension',1.,.65,1.65)
        self.damping=limit('damping',1.,.6,2.)
        self.swing_force=limit('swing',1.,.6,1.6)
        self.rebound=limit('bounce',0.,0.,.35)
        self.helmsman=self.clips.get('clip-karate',{}).get('effect')=='karate'
        if self.helmsman:
            # His weight adds roughly twice as much stretch to the resting rope.
            self.gravity,self.tension,self.damping=1.42,.70,1.16
            self.rebound=.24
        if armour.layers(self):
            from suit_show import SCENES
            self.tricks.extend(('patrol','meteor',*SCENES))
        if thor.ready(self):
            self.tricks[0:0]=thor.MOVES
        if superman.ready(self):
            self.tricks[0:0]=superman.MOVES
        if strange.ready(self):
            self.tricks[0:0]=strange.MOVES
        if scarlet.ready(self):
            self.tricks[0:0]=scarlet.MOVES
        if doom.ready(self):
            self.tricks[0:0]=doom.MOVES
        if spider.available(self):
            self.tricks.extend(key for key in spider.MOVES if key not in self.tricks)
    @property
    def own(self):
        """The actions only this character has. The Pixel look has no pictures of them."""
        if armour.layers(self):
            from suit_own import OWN
            return {**self.parts.own,**OWN}   # his are scenes of the rig, not rows of pictures
        return self.parts.own if self.parts else {}
    @property
    def upright(self):
        """Whether he hangs by a hand. The Pixel look of a climber may still hang by its tail."""
        return self.steady or bool(self.parts and self.parts.upright)
    @property
    def face(self):
        """Where the props of an activity go, in units of the pixel grid they are drawn on."""
        h=self.head;bx,by,bw,bh=self.box or (h.x,h.y,h.w,h.h);z=bw/16;l=bx/z;e=self.anchors;eye=e.get('eye',h.h*.38);mouth=e.get('mouth',h.h*.78)
        return acts.Face(l,l+16,(by+e.get('top',0))/z,(h.y+eye)/z,(h.x+e.get('x',h.w/2))/z,(h.y+mouth)/z,(by+bh)/z),z
    def picture(self,k):
        """The rendered picture of a part when there is one, else its pixel drawing: for a part that comes off and flies."""
        s=getattr(self,k)
        return real.Picture(self.parts,k,s) if s and self.parts and self.parts.can(k) else s
    def dressed(self,p,outfit,shut=False):
        """The head with an outfit on. A hat of its own comes off for another one."""
        if self.parts:
            k='head-bare' if self.small and outfit and outfit.get('hat') and self.parts.can('head-bare','head-bare-shut') else 'head'
            self.parts.draw(p,k+'-shut' if shut else k)
        else:(self.small if self.small and outfit and outfit.get('hat') else self.head).draw(p,self.blink if shut else None)
        self.clothed(p,outfit)
    def clothed(self,p,outfit,soft=False):
        """The outfit alone, over a head that is already there."""
        if outfit:
            f,z=self.face
            if self.small and outfit.get('hat'):f.top+=self.ownhat/z
            if soft and self.parts:f.eye+=self.parts.eyes/z
            p.save();p.scale(z,z);wear(p,outfit,f,soft=soft);p.restore()
    def act(self,p,kinds,t,side=1,flip=False):
        f,z=self.face;p.save();p.scale(z,z);acts.Props(p,f,t,toy='#ff8fab',side=side,flip=flip).draw(kinds);p.restore()
class Body:
    """Anyone who stands, falls, runs or hangs."""
    def __init__(self,stage,look,limbs,unit,kind,head,torso=None,foe=False):
        self.s=stage;self.c=look;self.limbs=limbs;self.u=unit;self.kind=kind;self.head=head;self.torso=torso;self.foe=foe
        self.x=self.y=self.vx=self.vy=0.;self.mode='air';self.face=1;self.turn=Spring(0,.3);self.squash=Spring(0,.004);self.tilt=Spring(0,.2);self.lag=Spring(0,.05)
        self.joints=[Spring(a,.4) for a in poses['stand']];self.phase=0.;self.running=False;self.blink=0.;self.look=Spring(0,.02);self.nose=True;self.scale=Spring(1,.004);self.wrap=0.;self.dazed=0.;self.hop=0.;self.low=False
        self.foot=FOOT[kind];self.reach=1. if foe else look.reach;self.pack='' if foe else look.pack;self.tempo=1. if foe else look.tempo;self.jet=0.;self.open=Spring(0,.01);self.shy=Spring(0,.01);self.snap=False;self.full=True
        self.stance='stand';self.sprite_action=None;self.clip_frame=None;self.aperture=None
        self.moves=living.Moves();self.give=supple.Give();self.doing=self.act='';self.landed=-9.;self.was=None   # for a body drawn whole: the move it is in, one it was asked for, the word of a story, when it came down and where it was
        self.armour=armour.for_body(self)
        self.hoverer=None if foe else hoverer(look)
        self.bounce=0. if foe else look.rebound;self.grav=1. if foe else look.gravity;self.hidden=False;self.guard_start=None;self.goal=None;self.pull=26.;self.kinds=();self.outfit=None;self.spin=0.;self.slow=0.;self.now=0.
    def stand(self,k,now=False):
        self.stance=k;self.sprite_action=None
        for s,a in zip(self.joints,poses[k]):
            s.to=float(a)
            if now:s.snap()
    def aim(self,to,n=0):
        """Point an arm at a place on the screen."""
        x,y=self.spot(*(living.on(self) and self.art_point('shoulder') or (3,-6)));dx,dy=to[0]-x,to[1]-y;t=math.radians(self.turn.v+self.tilt.v)
        a=math.degrees(math.atan2((dx*math.cos(t)+dy*math.sin(t))*self.face,-dx*math.sin(t)+dy*math.cos(t)));j=self.joints[2*n]
        self.joints[2*n].to=self.joints[2*n+1].to=j.v+(a-j.v+180)%360-180
    def spot(self,lx,ly):
        """Point of the body in screen coordinates."""
        t=math.radians(self.turn.v+self.tilt.v);lx*=self.face*self.u*self.scale.v;ly*=self.u*self.scale.v
        return self.x+lx*math.cos(t)-ly*math.sin(t),self.y+lx*math.sin(t)+ly*math.cos(t)
    def art_point(self,name):
        """An anchor on the current authored frame, in local coordinates."""
        if self.armour and self.armour.active():
            return self.armour.pose().points.get(name)
        parts=self.c.parts
        if not self.foe and parts and (parts.motion or self.kind=='sprite'):
            key=sprite_frame(self);at=parts.point(key,name);return supple.moved(self,key,at) if supple.on(self) else at
    def hand(self,n=0):
        if n==0 and (hand:=self.art_point('carry')):
            point=self.picture_transform().map(QPointF(*hand))
            return point.x(),point.y()
        a,b=(math.radians(self.joints[2*n+k].v) for k in (0,1))
        if self.kind=='snowman':return self.spot(4.5+7.5*math.sin(a),-9+7.5*math.cos(a))
        return self.spot((3 if n==0 else -3)+4.2*math.sin(a)+4.6*math.sin(b),-6+4.2*math.cos(a)+4.6*math.cos(b))
    def step(self,dt):
        dt*=self.tempo if self.mode=='floor' else 1;ground=self.s.ground(self.x);floor=ground-self.foot*self.u*self.scale.v
        if self.mode=='show':
            self.common(dt)
            return
        if self.mode=='fly':
            # Steering flight for wings, sheets and jetpacks.
            x,y=self.goal() if callable(self.goal) else self.goal or (self.x,self.y);k=self.pull;d=1.7*math.sqrt(k);self.vx+=((x-self.x)*k-self.vx*d)*dt;self.vy+=((y-self.y)*k-self.vy*d)*dt;v=math.hypot(self.vx,self.vy)
            if v>900:self.vx*=900/v;self.vy*=900/v
            self.x+=self.vx*dt;self.y=min(floor,self.y+self.vy*dt);self.phase+=dt*(17-min(6,max(0,self.vy*.02)))
        elif self.mode=='drift':
            self.x+=self.vx*dt;self.y+=self.vy*dt;self.turn.snap(self.turn.v+self.spin*dt);r=self.u*9
            for n,(low,high) in enumerate(((self.s.left+r,self.s.right-r),(r+46,self.s.floor-r))):
                v=(self.x,self.y)[n]
                if not low<v<high:
                    self.s.spark(self.x+(0 if n else math.copysign(r,v-low)),self.y+(math.copysign(r,v-low) if n else 0),5,['#ffffff','#bfe3ff'],90);self.squash.vel+=3;self.spin*=-.8
                    if n:self.y=clamp(v,low,high);self.vy=abs(self.vy) if v<low else -abs(self.vy)
                    else:self.x=clamp(v,low,high);self.vx=abs(self.vx) if v<low else -abs(self.vx)
        elif self.mode=='air':
            self.vy+=G*dt*self.grav
            if self.slow and self.vy>self.slow:self.vy+=(self.slow-self.vy)*min(1,dt*7)
            self.vx*=math.exp(-dt*.5);self.x+=self.vx*dt;self.y+=self.vy*dt
            if self.y>=floor and self.vy>225 and not self.foe and getattr(self.c,'helmsman',False) and not self.s.sea_landing:
                self.s.sea_landing=(self.s.clock,self.x,self.u/3.1,min(1.,self.vy/950))
            if self.y>=floor and self.vy>160 and self.bounce and not living.catches(self):self.y=floor;self.squash.vel+=2+6*min(1,self.vy/900);self.s.dust(self.x,ground,2);self.vy*=-self.bounce
            elif self.y>=floor and self.vy>0:
                if self.guard_start is not None:
                    self.guard_start=None
                    self.bounce=self.c.rebound
                hard=min(1,self.vy/1200);self.y=floor;self.mode='floor';self.landed=self.s.clock if self.vy>150 else -9.;self.squash.vel+=7*hard+2;self.vy=0;self.vx*=.25;self.s.dust(self.x,ground,int(4+8*hard))
                if self.armour and self.stance=='flail':
                    self.armour.recovery=self.s.clock
                    self.stand('stand')
        elif self.mode=='floor':
            self.y+=(floor-self.y)*min(1,dt*20);self.x+=self.vx*dt
            if self.armour:self.armour.walk.follow(self.vx*dt,dt)
            if self.running:
                self.phase+=dt*abs(self.vx)/(self.u*5.2)
                if self.kind=='climber':
                    k=self.phase;amp=min(1,abs(self.vx)/200)
                    for n,sign in ((4,1),(6,-1)):h=48*math.sin(k)*sign;self.joints[n].to=h*amp+6;self.joints[n+1].to=(h-46*(1+math.cos(k)*sign)*.8)*amp
                    for n,sign in ((0,-1),(2,1)):h=46*math.sin(k)*sign;self.joints[n].to=h*amp+10;self.joints[n+1].to=h*amp+64
                elif self.kind in HOPS and not living.on(self):   # a living body hops in its pictures
                    self.hop=abs(math.sin(self.phase*.55));low=self.hop<.16
                    if low and not self.low:self.squash.vel+=3.2;self.s.dust(self.x,ground,2)
                    self.low=low
            else:self.vx*=math.exp(-dt*9);self.hop*=math.exp(-dt*14)
        self.x=clamp(self.x,self.s.left+24,self.s.right-24);self.tilt.to=clamp(self.vx*.035,-13,13) if self.mode in ('floor','fly') else 0;self.lag.to=clamp(-self.vx*.018,-9,9)
        for s in self.joints:s.step(dt,'lead' if self.running else 'settle')
        if self.mode!='drift':self.turn.step(dt,'soft')
        self.squash.step(dt,'pop',1.2);self.tilt.step(dt,'settle');self.lag.step(dt,'trail');self.common(dt)
    def carried(self,dt):
        """Somebody else moves him along, on a rope of his own: he trails behind, as on Drift's own rope."""
        if self.was is not None and dt>0:
            self.lag.to=clamp(-(self.x-self.was)/dt*.02,-9,9);self.lag.step(dt,'settle')
        self.was=self.x
    def common(self,dt):
        if supple.whole(self):self.give.step(self,dt)
        self.look.step(dt,'settle');self.scale.step(dt,'pop');self.open.step(dt,'soft');self.shy.step(dt,'settle');self.blink=max(0,self.blink-dt);self.dazed=max(0,self.dazed-dt)
        if not self.blink and random.random()<dt/3.3:self.blink=.14
    def rect(self):
        r=(35 if self.hoverer is thor.Asgardian else 30)*self.u*max(.4,self.scale.v)
        bounds=QRectF(self.x-r,self.y-r,2*r,2*r)
        if self.kind=='sprite' and self.c.clips:
            key=sprite_frame(self)
            if key:
                art=self.picture_transform().mapRect(self.c.parts.box[key])
                return bounds.united(art.adjusted(-2,-2,2,2))
        if living.on(self):return bounds.united(self.picture_transform().mapRect(self.c.parts.box[sprite_frame(self)]).adjusted(-2,-2,2,2))
        return bounds
    def picture_transform(self):
        """Map sprite coordinates through the current squash, rotation and scale."""
        transform=QTransform()
        squash=clamp(self.squash.v*.5,-.3,.34)
        unit=self.u*self.scale.v
        transform.translate(self.x,self.y-self.hop*15)
        if self.mode=='floor' and math.cos(math.radians(self.turn.v))>.5:
            foot=self.foot*unit
            transform.translate(0,foot)
            transform.scale(1+squash,1-squash)
            transform.translate(0,-foot)
        else:
            transform.scale(1-squash*.5,1+squash*.5)
        transform.rotate(self.turn.v+self.tilt.v)
        transform.scale(unit*self.face,unit)
        return transform
    def draw(self,p):
        if self.scale.v<=.02 or self.hidden:return
        p.save();p.setRenderHint(QPainter.Antialiasing)
        if self.armour and (self.armour.walk.active() or self.armour.scene and self.armour.scene.edge_walk):
            self.armour.walk.draw(p)
            p.restore()
            return
        if self.hoverer and self.mode in ('rope','fly'):self.hoverer.support(p,self)
        if self.aperture is not None:p.setClipPath(self.aperture,Qt.IntersectClip)
        if self.hoverer is thor.Asgardian and (actor:=getattr(self,'thunder',None)):
            p.setOpacity(p.opacity()*actor.visibility())
        p.setWorldTransform(self.picture_transform(),True)
        p.setPen(Qt.NoPen)
        story=getattr(self.s,'suit_scene',None)
        if story and story.body is self and not self.armour:
            p.setOpacity(p.opacity()*clamp(story.alpha))
            p.scale(story.direction,1.)
        if story and story.body is self and getattr(story,'rig',None):
            story.rig.draw(p)
        elif self.armour and self.armour.active():
            self.armour.draw(p)
        else:
            draw=living.draw if living.on(self) else sprite_character if not self.foe and self.c.parts and self.c.parts.motion.get('idle') else DRAW[self.kind]
            draw(self,p)
        if self.hoverer is scarlet.Witch:
            scarlet.enchant(p,self,story)
        if self.hoverer is thor.Asgardian:
            thor.equip(p,self,story)
        if self.wrap>0:self.bound(p)
        p.restore()
    def skull(self,p):
        """The head with its clothes and whatever the character is busy with."""
        t=self.now;busy=self.kinds and not self.foe;dx,dy,a=acts.bob(self.kinds,t) if busy else (0,0,0);p.save();p.translate(dx*.6,dy*.6);p.rotate(self.look.v*(4 if self.kind in ('climber','snowman') else 2)+a+(5*math.sin(time.perf_counter()*9) if self.dazed else 0))
        shut=self.blink or self.dazed or busy and acts.closed(self.kinds,t)
        if self.foe or self.kind=='scoop' and self.foe:self.head.draw(p)
        else:
            self.c.dressed(p,self.outfit,shut)
            if busy:self.c.act(p,self.kinds,t,flip=90<self.turn.v%360<270)
        p.restore()
    def bound(self,p):
        """Tied up in rope."""
        p.save();p.setBrush(Qt.NoBrush)
        for n in range(round(6*self.wrap)):
            y=-7+n*2.2
            for c,w in ((QColor(0,0,0,70),2.3),(QColor(self.c.line),1.5)):p.setPen(QPen(c,w,Qt.SolidLine,Qt.RoundCap));p.drawLine(QPointF(-4.8,y+.7),QPointF(4.8,y-.5))
        p.restore()
class Thing:
    """Loose object with weight. Some can be picked up with the pointer."""
    def __init__(self,stage,sprite,x,y,unit,grab=False,bounce=.46):
        self.s=stage;self.p=sprite;self.x,self.y=x,y;self.vx=self.vy=0.;self.u=unit;self.turn=self.spin=0.;self.grab=grab;self.bounce=bounce;self.fixed=self.gone=self.held=False;self.scale=Spring(0,.004);self.scale.to=1.;self.r=max(sprite.w,sprite.h)*unit/2;self.life=1e9;self.bite=0.;self.flow=None;self.sway=0.;self.t=wish(0,9);self.landed=False;self.trail=None;self.front=False;self.splat=None;self.show=self.flat=1.;self.eaten=0.
    def step(self,dt):
        self.scale.step(dt,'pop');self.life-=dt
        if self.life<.25:self.scale.to=0.
        if self.life<0:self.gone=True
        self.t+=dt
        if self.trail and self.s.clock%.04<dt:self.s.spark(self.x,self.y,1,self.trail,30)
        if self.fixed or self.held:return
        if self.flow is not None:
            # Light things drift. They stop for good once they touch the ground.
            fx,fy=self.flow;self.x+=(fx+self.sway*math.cos(self.t*1.7))*dt;self.y+=fy*dt;self.turn=.35*self.sway*math.sin(self.t*1.7)+self.spin*self.t
            if fy>0 and self.y>self.s.floor-self.r*.8:self.y=self.s.floor-self.r*.8;self.flow=None;self.fixed=self.landed=True;self.life=min(self.life,2.2)
            elif self.y<-60 or not -90<self.x<self.s.right+90:self.gone=True
            return
        half=min(self.p.w,self.p.h)*self.u/2;before=self.x;self.vy+=G*dt;self.x+=self.vx*dt;self.y+=self.vy*dt;self.turn+=self.spin*dt;low=self.s.ground(self.x)-half
        if self.y>low+90 and self.s.ground(before)-half>low+90:
            # The floor of the next display is much higher, so its side is a wall.
            self.x=before;self.vx*=-.6;low=self.s.ground(before)-half
        if self.y>low:
            self.y=low
            self.landed=True
            if self.vy>90:self.vy*=-self.bounce;self.vx*=.72;self.spin=self.vx*1.5+wish(-60,60);self.s.dust(self.x,low+half,2)
            else:self.vy=0;self.vx*=math.exp(-dt*5);self.spin*=math.exp(-dt*8)
        if not self.s.left+self.r<self.x<self.s.right-self.r:self.x=clamp(self.x,self.s.left+self.r,self.s.right-self.r);self.vx*=-.6
    def follow(self,body):
        self.x,self.y=body.hand()
        self.art_flip=body.face<0
    def art_point(self,name):
        if not isinstance(self.p,real.PropPicture):return
        if point:=self.p.point(name):
            z=self.u*max(0,self.scale.v)
            a=math.radians(self.turn)
            x=(point[0]-self.p.anchor[0])*z*(-1 if getattr(self,'art_flip',False) else 1)
            y=(point[1]-self.p.anchor[1])*z
            return self.x+x*math.cos(a)-y*math.sin(a),self.y+x*math.sin(a)+y*math.cos(a)
    def rect(self):r=self.r*1.6+8;return QRectF(self.x-r,self.y-r,2*r,2*r)
    def draw(self,p):
        z=self.u*max(0,self.scale.v);p.save();p.setRenderHint(QPainter.Antialiasing);p.translate(self.x,self.y);p.rotate(self.turn)
        if isinstance(self.p,real.PropPicture):
            p.scale(-z if getattr(self,'art_flip',False) else z,z)
            p.translate(-self.p.anchor[0],-self.p.anchor[1])
        else:
            p.scale(z,z);p.translate(-self.p.x-self.p.w/2,-self.p.y-self.p.h/2)
        if self.flat!=1:p.translate(0,self.p.y+self.p.h/2);p.scale(1,self.flat);p.translate(0,-self.p.y-self.p.h/2)
        if self.show<1:p.setClipRect(QRectF(self.p.x,self.p.y+self.p.h*(1-self.show),self.p.w,self.p.h*self.show),Qt.IntersectClip)
        if self.eaten:p.setClipRect(QRectF(self.p.x+self.p.w*self.eaten,self.p.y,self.p.w*(1-self.eaten),self.p.h),Qt.IntersectClip)
        if self.bite:p.setClipRect(QRectF(self.p.x,self.p.y,self.p.w*(1-self.bite),self.p.h),Qt.IntersectClip)
        if type(self.p) is Sprite and living.whole(self.s.c):cloth.toy(p,self.p)   # beside a living body squares look out of place
        else:self.p.draw(p)
        p.restore()
class Shot:
    """A thrown line with a suction cup, or a shard of ice on its way."""
    def __init__(self,stage,who,to,speed=1500,line=True):
        self.s=stage;self.who=who;self.to=to;self.line=line;self.start=who.hand();b=self.goal();self.time=max(.09,math.hypot(b[0]-self.start[0],b[1]-self.start[1])/speed);self.t=0.;self.hit=self.done=False;self.loose=self.tug=0.;self.seed=random.random()*9
    def goal(self):return self.to() if callable(self.to) else self.to
    def tip(self):
        b=self.goal();k=1 if self.hit else clamp(self.t/self.time);return lerp(self.start[0],b[0],k),lerp(self.start[1],b[1],k)
    def step(self,dt):
        self.t+=dt;self.tug*=math.exp(-dt*9)
        if self.t>=self.time and not self.hit:
            self.hit=True;self.s.spark(*self.goal(),6,['#ffffff',self.who.c.line])
            if not self.line:self.done=True
        if self.loose:
            self.loose+=dt
            if self.loose>.45:self.done=True
    def rect(self):return QRectF(QPointF(*self.who.hand()),QPointF(*self.tip())).normalized().adjusted(-40,-40,40,130)
    def draw(self,p):
        a,b=self.who.hand(),self.tip();p.setRenderHint(QPainter.Antialiasing);turn=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        if not self.line and self.who.armour and self.who.armour.active() and self.who.armour.pose().aim:
            armour.pulse(p,a,b)
            return
        if not self.line:
            p.save();p.translate(*b);p.rotate(turn);p.setPen(QPen(col('#7fb8de'),.8));p.setBrush(col('#e4f5ff'));p.drawPolygon(QPolygonF([QPointF(11,0),QPointF(-5,4),QPointF(-9,0),QPointF(-5,-4)]));p.restore();return
        path=QPainterPath(QPointF(*a));l=math.hypot(b[0]-a[0],b[1]-a[1]) or 1;nx,ny=-(b[1]-a[1])/l,(b[0]-a[0])/l;alpha=1.
        if self.loose:
            k=self.loose/.45;alpha=1-k;b=(lerp(b[0],a[0],k*.7),lerp(b[1],a[1],k*.4)+70*k*k);path.quadTo(QPointF((a[0]+b[0])/2,(a[1]+b[1])/2+90*k),QPointF(*b))
        else:
            wave=(1-clamp(self.t/self.time))*9+self.tug*4
            for n in range(1,13):k=n/12;s=math.sin(k*math.pi*4+self.t*60)*wave*math.sin(k*math.pi);path.lineTo(QPointF(lerp(a[0],b[0],k)+nx*s,lerp(a[1],b[1],k)+ny*s))
        style=self.who.c.style;strand(p,path,'silk' if style in ('tail','mist','goo') else style,self.who.c.line,alpha,self.seed)
        if style not in ('cord','tether'):return
        p.save();p.setOpacity(p.opacity()*alpha);p.translate(*b);p.rotate(turn);p.setPen(QPen(col('#0b1020',.3),1));p.setBrush(QColor('#ff8a4c'));p.drawChord(QRectF(-7,-7,12,14),90*16,180*16);p.restore()
DUST=120   # how fast dust falls, and how it is told from sparks
class Stage(QWidget,Plays):
    """Clear window over one display. Only drawn pixels react to the mouse, everything else passes through."""
    cond=None;limit=0.;dt=1/60;playing=theatre=leaving=None;wings=ground_rows=();hovers=False;lasttrick=lastown='';steer=None;over=False;failed=False;extra={}
    crossed=lost=False  # while held: moved to another display, over a display without a notch
    def __init__(self,hub,island,look,guest=False):
        super().__init__(None,Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.Tool|Qt.WindowDoesNotAcceptFocus|Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground);self.setAttribute(Qt.WA_ShowWithoutActivating);self.setWindowTitle('Drift character');self.setMouseTracking(True)
        self.h=hub;self.i=island;self.c=look;self.setScreen(island.scr);native.overlay(self);g=self.area=native.area(island.scr);self.setGeometry(g);self.left,self.right,self.floor=0,g.width(),g.height()-2
        self.pivot=None;self.visitors=[];self.speech=None;self.performing=False;self.pending_trick=None
        self.clip_effect = self.suit_scene = self.director = self.spectacle = None
        self.stroke=screen_play.Stroke()
        self.guest=guest;self.marks=[];self.strings=[];self.mouse=(0.,0.);self.mousestill=0.;self.checked=0.
        self.things=[];self.shots=[];self.loose=[];self.bits=[];self.foes=[];self.dirty=QRegion();self.grab=None;self.at=self.throw=self.grab_offset=(0.,0.);self.pressed=(0,0,0);self.moved=0;self.still=0.
        self.whole=living.whole(look);self.top=not look.upright;self.hero=h=Body(self,look,look.limbs,look.unit,look.body,look.head,look.torso);self.want=look.length;self.len=Spring(12,.2);self.spare=Spring(0,.1);self.gx,self.gy=self.anchor();self.gx+=3;self.gvx=self.gvy=0.;self.rope=None
        self.hoverer=h.hoverer
        if self.hoverer:
            self.want=look.length*.8
            self.len.snap(self.want)
            self.gy+=self.want
        self.script=self.life();self.until=self.clock=0.;self.next=wish(9,16);self.last=0.;h.turn.snap(180 if self.top else 0);h.stand(self.rest,True);self.join();self.hang();self.len.to=self.want
        self.timer=QTimer(self,timerType=Qt.PreciseTimer);self.timer.timeout.connect(self.frame);self.pace=max(8,int(1000/max(60,island.scr.refreshRate())))
        self.crossing = self.sea_landing = None
        if (not guest and look.body=='sprite' and hasattr(hub,'windows')
                and any(clip.get('effect') in ('lost','grapple','petaljump','skybridge','ghostvisit','deepdive') for clip in look.clips.values())):
            from sprite_crossing import Crossing
            self.crossing = Crossing(island,stage=self)
        self.sprite_cues = None
        if not guest and hasattr(hub,'windows') and look.body=='sprite':
            if look.clips.get('clip-superpose',{}).get('effect')=='superpose':
                from cyborg_cues import CyborgCues
                self.sprite_cues=CyborgCues(self)
            elif look.clips.get('clip-soulking',{}).get('effect')=='soulking':
                from cyborg_cues import BrookCues
                self.sprite_cues=BrookCues(self)
            elif look.helmsman:
                from cyborg_cues import JinbeCues
                self.sprite_cues=JinbeCues(self)
        self.stories=stories.ALL if stories.available(look) else ()
        if h.armour:
            # The boots hold him closer to the notch than the line would.
            from suit_idle import HEIGHT
            self.hovers=True;self.want=look.length*HEIGHT;self.len.to=self.want;h.armour.float.snap(1.);self.hang()
        if h.armour or self.stories:
            from suit_director import Director
            self.director = Director(self)
    def anchor(self):
        """Under the notch, towards its right end, or under the lyrics that hang there. It follows while the notch opens."""
        g=self.geometry();me=self.i.island();words=getattr(self.h,'words',None);low=words.drop(self.i) if words else 0
        return float(me.center().x()-g.x()+min(me.width()*.27,120)*(-1 if self.guest else 1)),float(me.bottom()-g.y()-3+low)
    def shares(self,island):
        """Whether another display takes part in what fills the displays: its notch is there and visible."""
        return (not self.guest and getattr(getattr(self.h,'cast',None),'stage',None) is self and
                any(i is island for i in self.h.windows.values()) and island.isVisible())
    def displays(self):
        """The displays a show may use and their areas (x, y, width, height) in the coordinates of this stage, its own first."""
        rows=[(self.i,(0.,0.,float(self.right),float(self.floor)))]
        for i in getattr(self.h,'windows',{}).values():
            if i is self.i or not self.shares(i):continue
            g=native.area(i.scr).translated(-self.area.topLeft())
            rows.append((i,(float(g.x()),float(g.y()),float(g.width()),float(g.height()-2))))
        return rows
    def dock(self,island):
        """Where a line would hang on another display: at its notch, or at the top edge when the notch is elsewhere."""
        g=self.area;me=island.island();a=native.area(island.scr)
        return float(me.center().x()-g.x()+min(me.width()*.27,120)),float((me.bottom() if island.placement()[0]=='Top' else a.top())-g.y()-3)
    def ground(self,x):
        """The floor at a place. Another display that takes part in a game may have it at another height."""
        return next((y for a,b,y in self.ground_rows if a<=x<b),self.floor)
    def rope_anchor(self):return self.pivot or self.anchor()
    def pointer(self):q=self.mapFromGlobal(QCursor.pos());return float(q.x()),float(q.y())
    @property
    def rest(self):
        if self.top and spider.available(self.c):return 'invert'
        if self.top:return 'hang' if self.hero.limbs.get('tail') or self.c.body!='climber' else 'cling'
        return 'drift' if self.c.body=='climber' else 'stand'
    def grip(self):
        """Where the body holds the rope: the tail when upside down, a hand otherwise, the hat for a snowman."""
        if self.hoverer:return 0.,-6.-(self.hoverer.bob(self.hero) if hasattr(self.hoverer,'bob') else 1.24*math.sin(self.clock*2.45))
        if self.hero.stance=='invert':
            hero=self.hero
            hands=hero.art_point('grip') or (-2,-8)
            ankle=hero.art_point('ankle') or (.8,hero.foot-.5)
            roll=smooth((hero.turn.v-30)/122)
            return tuple(lerp(a,b,roll) for a,b in zip(hands,ankle))
        if grip:=self.hero.art_point('grip'):return grip
        if self.c.body in GRIP:return GRIP[self.c.body]
        if not self.top:return -2,-8
        k=smooth((self.hero.turn.v-60)/100);return lerp(3,0,k),lerp(-15.5,self.hero.foot+(1.6 if self.rest=='hang' else -.6),k)
    def idle(self):self.hero.stand(self.rest)
    def join(self):a=self.anchor();self.rope=Chain(a,(self.gx,self.gy),max(12,self.len.v),self.c.style,self.c.line);self.hero.mode='rope'
    def showEvent(self,e):super().showEvent(e);self.dirty=QRegion(self.rect());self.last=time.perf_counter();self.timer.start(self.pace);native.lift(self.i)
    def hideEvent(self,e):
        super().hideEvent(e)
        self.timer.stop()
        for window in (self.theatre,self.leaving,*self.wings):
            if window:window.done()
        self.theatre=self.leaving=None;self.wings=()
        if self.crossing:self.crossing.close()
        if self.director:self.director.close()
        if self.grab and self.grab is not self.hero:
            self.grab.held=False
        self.grab=None
    def dust(self,x,y,n):
        for _ in range(n):self.bits.append([x+wish(-9,9),y-2,wish(-70,70),wish(-60,-8),wish(2,4.5),'#ffffff' if self.c.style in ('ice','mist') else '#c9ced8',0.,wish(.3,.55),DUST])
    def spark(self,x,y,n,colors,force=170):
        for _ in range(n):a=wish(0,6.28);v=wish(.3,1)*force;self.bits.append([x,y,math.cos(a)*v,math.sin(a)*v-40,wish(2,4.5),random.choice(colors),0.,wish(.35,.7),500])
    def frame(self):
        if self.failed:return
        now=time.perf_counter();dt=clamp(now-self.last,0,.034);self.last=now
        try:self.advance(dt);self.redraw()
        except Exception as ex:self.fail(ex);return
        # Hanging still needs only a slow heartbeat for the blinking, a gentle sway half the frames.
        rest=self.hero.mode=='rope' and not (self.performing or self.hero.doing or self.visitors or self.shots or self.things or self.foes or self.loose or self.bits or self.grab or self.marks or self.strings) and not self.len.moving and not any(s.moving for s in self.hero.joints);speed=math.hypot(self.gvx,self.gvy);calm=rest and speed<5
        self.still=self.still+dt if calm else 0.;pace=66 if self.still>.6 and not self.hero.kinds and not self.whole and not self.hovers and not self.hoverer else 33 if rest and speed<45 else self.pace
        if self.timer.interval()!=pace:self.timer.setInterval(pace)
    def advance(self,dt):
        self.clock+=dt;self.dt=dt;h=self.hero;self.notice(dt)
        if self.director:self.director.step(dt)
        if self.pending_trick and self.perform(self.pending_trick):
            self.pending_trick=None
        if self.crossing and (self.clip_effect or self.crossing.guest):self.crossing.sync()
        if not self.grab or self.grab is not h:self.think()
        if h.armour:h.armour.step(dt)
        long=self.len.v;self.len.step(dt,'soft',.8*h.tempo)
        if living.hands(h):living.climb(h,self.len,long,dt)
        for _ in range(4):self.swing(dt/4)
        if h.mode!='rope':
            if self.grab is h:
                # The hand owns the position until release, even below the floor.
                for joint in h.joints:joint.step(dt,'settle')
                h.common(dt)
            else:h.step(dt)
        else:
            for s in (*h.joints,h.squash,h.lag):s.step(dt*h.tempo,'settle')
            h.turn.step(dt,'soft',.8);h.lag.to=clamp(-self.gvx*.02,-9,9);h.common(dt);self.hang()
        if self.spectacle:self.spectacle.settle()
        if self.rope:
            self.rope.length=max(10,self.len.v);self.rope.step(dt,self.rope_anchor(),(self.gx,self.gy))
            if living.on(h) and h.mode=='rope':
                # The rope runs on through his fist, along his body.
                self.spare.to=living.slack(h)*h.u*h.scale.v;self.spare.step(dt,'soft');a=math.radians(h.tilt.v);x,y=-math.sin(a),math.cos(a);q=self.spare.v
                self.rope.after=[[self.gx+x*q*k+h.lag.v*k*k*.5,self.gy+y*q*k] for k in (.34,.67,1.)] if q>.5 else ()
            else:self.rope.after=()
        for group in (self.foes,self.things,self.shots):
            for a in group[:]:a.step(dt)
        for m in self.marks:m[4]+=dt
        self.marks=[m for m in self.marks if m[4]<m[5]]
        for r in self.strings[:]:r.step(dt)
        self.things=[a for a in self.things if not a.gone];self.shots=[a for a in self.shots if not a.done]
        for r in self.loose:r.step(dt,self.anchor() if r.free else None)
        self.loose=[r for r in self.loose if r.age<1.25]
        for b in self.bits:b[6]+=dt;b[3]+=b[8]*dt;b[0]+=b[2]*dt;b[1]+=b[3]*dt
        self.bits=[b for b in self.bits if b[6]<b[7]]
        if self.sea_landing and self.clock-self.sea_landing[0]>.67:
            self.sea_landing=None
    def swing(self,dt):
        """The body is a weight on a slightly stretchy rope."""
        if self.hero.mode!='rope':return
        ax,ay=self.rope_anchor()
        if self.grab is self.hero:
            x,y=self.gx,self.gy
            tx,ty=(point+offset for point,offset in zip(self.at,self.grab_offset))
            l=math.hypot(tx-ax,ty-ay) or 1;most=self.len.v+120*(1-math.exp(-max(0,l-self.len.v)/170));k=1-math.exp(-dt*22)
            if l>most:tx,ty=ax+(tx-ax)/l*most,ay+(ty-ay)/l*most
            self.gx+=(tx-x)*k;self.gy+=(ty-y)*k
            if dt:self.gvx,self.gvy=(self.gx-x)/dt*.6,(self.gy-y)/dt*.6
            return
        if self.hoverer:
            # Keep altitude independently of lateral pushes and pointer drags.
            self.gvx+=((ax-self.gx)*32-4.6*self.gvx)*dt
            self.gvy+=((ay+self.len.v-self.gy)*92-16*self.gvy)*dt
            self.gx+=self.gvx*dt
            self.gy+=self.gvy*dt
            return
        dx,dy=self.gx-ax,self.gy-ay;l=math.hypot(dx,dy) or 1e-6;fx,fy=0.,G*self.c.gravity
        if self.steer is not None:fx=(self.steer-self.gx)*34-self.gvx*5
        if l>self.len.v:
            nx,ny=dx/l,dy/l;pull=420*self.c.tension*(l-self.len.v)+26*self.c.damping*(self.gvx*nx+self.gvy*ny)
            if pull>0:fx-=nx*pull;fy-=ny*pull
        drag=math.exp(-dt*.75*self.c.damping);self.gvx=(self.gvx+fx*dt)*drag;self.gvy=(self.gvy+fy*dt)*drag;self.gx+=self.gvx*dt;self.gy+=self.gvy*dt
    def hang(self):
        """Place the body at the end of the rope, turned along it."""
        h=self.hero;ax,ay=self.rope_anchor()
        tilt_limit=9 if self.hoverer else 24 if h.stance=='invert' else 70
        h.tilt.snap(clamp(math.degrees(math.atan2(ax-self.gx,max(8,self.gy-ay)))*.8,-tilt_limit,tilt_limit))
        h.x=h.y=0.
        if self.hoverer or h.stance=='invert' or h.art_point('grip') is not None:
            point=h.picture_transform().map(QPointF(*self.grip()))
            x,y=point.x(),point.y()
        else:
            x,y=h.spot(*self.grip())
        h.x,h.y=self.gx-x,self.gy-y
        if h.armour:h.x+=h.armour.drift();h.y+=h.armour.bob()
    # Stories. Each yields seconds to wait, or a condition to wait for.
    def think(self):
        if self.clock<self.until or self.cond and not self.cond() and self.clock<self.limit:return
        self.cond=None
        try:v=next(self.script)
        except StopIteration:self.begin(self.life());return
        if callable(v):self.cond=v;self.limit=self.clock+7
        else:self.until=self.clock+(v or 0)
    def begin(self,story):
        self.hero.clip_frame=None;self.hero.doing=self.hero.act=''
        self.clip_effect=None
        self.script=story
        self.until=0.
        self.cond=None
        self.performing=False
    def clear(self):
        self.pivot=None;self.visitors.clear();self.speech=None
        self.hero.guard_start=None
        self.foes=[];self.shots=[];self.things=[];h=self.hero;h.nose=h.full=True;h.running=h.hidden=h.snap=False;h.jet=h.slow=0.;h.bounce=self.c.rebound;h.grav=self.c.gravity;h.shy.to=h.open.to=0.;self.steer=None;self.strings=[];self.over=False
    def towards(self,side):self.hero.face=side*(-1 if self.hero.turn.v>90 else 1);self.hero.look.to=1.
    def shoot(self,to,speed=1500,line=True):
        h=self.hero;s=Shot(self,h,to,speed,line);self.shots.append(s)
        if h.mode=='rope':x,y=s.goal();l=math.hypot(x-h.x,y-h.y) or 1;self.gvx-=(x-h.x)/l*70;self.gvy-=(y-h.y)/l*40
        return s
    def release(self,push=(0,0)):
        """Let go of the rope. The rest of it curls away."""
        h=self.hero
        if h.mode!='rope':return
        self.pivot=None;self.rope.after=();self.rope.free=True;self.rope.age=0.
        if not self.hoverer and not (h.armour and h.armour.float.v>.5):self.loose.append(self.rope)
        self.rope=None;h.mode='air';h.vx,h.vy=self.gvx+push[0],self.gvy+push[1];h.tilt.to=0;h.turn.to=360. if h.turn.v>90 else 0.
    def run(self,x,speed=300):
        """Run or hop to a place. The place may move."""
        h=self.hero;h.running=True
        for _ in range(900):
            d=x()-h.x
            if abs(d)<9:break
            self.stride(d,speed);yield 0
        h.running=False;h.stand('stand');yield .12
    def stride(self,d,speed):
        """One frame of a run towards something that is `d` away."""
        h=self.hero
        if not h.armour:h.face=1 if d>0 else -1;h.vx+=(math.copysign(min(speed,60+abs(d)*4),d)-h.vx)*.18;return
        # The suit has weight: it gathers speed, brakes in time and turns round once it has stopped.
        to=math.copysign(min(speed,235,math.sqrt(1300*abs(d)),24+6*abs(d)),d);most=(1500 if h.vx*d<0 or abs(to)<abs(h.vx) else 700)*self.dt
        h.vx+=clamp(to-h.vx,-most,most)
        if h.vx*d>0 or abs(h.vx)<15:h.face=1 if d>0 else -1
    def life(self):
        while True:
            h=self.hero
            if h.mode!='rope':yield from self.comeback();continue
            if self.top:h.turn.to=180.
            self.idle();h.look.to=wish(-1,1);yield wish(4,9)
            little=[t for t,a in self.c.own.items() if not a['big'] and a['place']!='floor']   # what he does for himself, now and then. He leaves his rope only when a trick is due.
            small=readable(self.h) if self.hovers else [t for t in self.c.tricks if t in SMALL]
            big=[t for t in (*(t for t in self.c.own if t not in little),*self.c.tricks,*self.stories) if t not in SMALL]
            if self.h.o.get('calm') and not self.director:big=[]   # Nobody knows which of these are gentle.
            alone=self.guest or self.h.o['adventure']!='Never'   # Never: only what somebody picks. A visitor came to show something.
            if self.ready and big and alone and not self.h.calm():
                if self.c.partner and self.h.o.get('castVisits'):big.append('cast_visit')
                big+=['theme']*(len(big) if self.toy and not self.hovers else 0)
                own=[t for t in self.c.own if t not in little and t!=self.lasttrick]
                trick=random.choice(own) if own and random.random()<.33 else self.director.choose(big) if self.director else random.choice([t for t in big if t!=self.lasttrick or t=='theme'] or big)
                if trick!='battle' and not self.guest and self.h.o.get('screenPlay')=='Sometimes' and random.random()<.2:trick=random.choice([k for k in screen_play.SHOWS if k!=self.lasttrick])
                self.lasttrick=trick
                self.performing=True
                yield from self.play_trick(trick)
                self.performing=False
                self.next=self.clock+wish(*{'Calm':(240,480),'Lively':(12,28)}.get(self.h.o['adventure'],(45,110)))
            elif self.guest:yield from self.leave();return
            elif little and alone and random.random()<(.6 if len(little)>1 else .25):
                self.lastown=random.choice([t for t in little if t!=self.lastown] or little)
                yield from self.play_trick(self.lastown)
            elif small and alone and random.random()<(.1 if self.hovers else .34):
                yield from self.play_trick(self.director.choose(small,small=True) if self.director else random.choice(small))
    def play_trick(self,trick):
        from suit_show import SCENES,play
        self.playing=trick
        try:
            if trick in self.c.own:yield from self.own_action(trick)
            elif trick in self.c.clips:
                from sprite_stage import perform
                yield from perform(self,self.c.clips[trick])
            elif trick in screen_play.PLAY:
                yield from screen_play.perform(self,trick)
                return
            elif trick in thor.MOVES:
                if thor.ready(self.c):yield from thor.perform(self,trick)
                else:yield from self.do_wave()
            elif trick in superman.MOVES:
                if superman.ready(self.c):yield from superman.perform(self,trick)
                else:yield from self.do_wave()
            elif trick in strange.MOVES:
                if strange.ready(self.c):yield from strange.perform(self,trick)
                else:yield from self.do_wave()
            elif trick in scarlet.MOVES:
                if scarlet.ready(self.c):yield from scarlet.perform(self,trick)
                else:yield from self.do_wave()
            elif trick in doom.MOVES:
                if doom.ready(self.c):yield from doom.perform(self,trick)
                else:yield from self.do_wave()
            elif trick in spider.MOVES and spider.available(self.c):
                yield from spider.perform(self,trick)
            elif trick in self.stories:
                completed=yield from stories.play(self,trick)
                if completed is False:return
            elif trick in SCENES or trick in GESTURES:
                completed=yield from play(self,trick)
                if completed is False:return
            else:
                yield from getattr(self,'do_'+trick)()
        finally:self.playing=None
        if self.director:self.director.complete(trick)
    def own_action(self,key):
        """Something only this character does: its own row of pictures, on the rope or down on the dock."""
        if key not in self.hero.c.parts.motion:
            from suit_show import play
            yield from play(self,key);return
        h=self.hero;act=self.c.own[key];once=len(h.c.parts.motion[key])/h.c.parts.pace[key];long=act['times']*once
        if not living.on(h):   # a hero who hovers does it where he is
            if steady:=getattr(self.hoverer,'steady',None):yield from steady(h)
            if settle:=getattr(self.hoverer,'settle',None):yield from settle(self)
            start=self.clock
            while (at:=self.clock-start)<long:h.sprite_action=(key,at/once%1);yield 0
            self.idle();h.sprite_action=None;yield .3;return
        if act['place']=='floor':yield from self.land();yield self.getting_up();h.act=key
        else:h.doing=key
        yield long;h.act=h.doing='';yield .2
    def perform(self,trick):
        """Play one trick now."""
        if self.hero.mode!='rope' or self.grab or self.performing or self.foes or self.things:return False
        if trick not in (*self.c.own,*self.c.tricks,*self.stories,'wave','swing','theme','cast_visit','cast_ensemble',*screen_play.PLAY) and not (self.hovers and trick in GESTURES):return False
        def story():
            yield from self.play_trick(trick)
            self.next=self.clock+20
        self.begin(story())
        self.performing=True
        self.lasttrick=trick
        return True
    def request_trick(self,trick):
        """Play a settings action or keep the most recent request until the stage is free."""
        if self.isVisible() and self.perform(trick):
            self.pending_trick=None
            return True
        self.pending_trick=trick
        return False
    def do_climb(self):
        if self.c.body=='sprite' and not CREW_CLIPS.isdisjoint(self.c.clips):
            from rope_race import crew, race
            if guests:=crew(self):
                yield from race(self,*guests)
                return
        if 'clip-relay' in self.c.clips and self.c.body=='sprite':
            from sword_stage import _guest
            if companion:=_guest(self):
                from rope_race import race
                yield from race(self,companion)
                return
        self.len.to=self.want*wish(.55,.75);yield .8
        self.hero.look.to=1;yield .7;self.len.to=self.want*wish(1.15,1.45);yield 1.;self.len.to=self.want;yield .5
    def do_swing(self):
        for _ in range(4):self.gvx+=math.copysign(150*self.c.swing_force,self.gvx or wish(-1,1));yield .38
    def do_wave(self):
        h=self.hero
        if h.armour and h.armour.active():
            yield from self.suit_action('wave',1.62)
            return
        if living.on(h) and h.mode=='rope':
            row=h.c.parts.motion.get('greeting');h.doing='greeting' if row else '';yield len(row or ())/max(1.,h.c.parts.pace.get('greeting',10.));h.doing='';return
        if self.c.clips and 'greet' in h.c.parts.motion:
            frames=h.c.parts.motion['greet'];held=[n for n,k in enumerate(frames) if (at:=h.c.parts.point(k,'grip')) and at[1]<0]   # with a hand up on the rope; the others stand on both feet
            for n in held if held and h.mode=='rope' else range(len(frames)):
                h.sprite_action=('greet',n/len(frames))
                yield .16
            self.idle()
            return
        if spider.available(self.c):
            start=self.clock
            while self.clock-start<spider.GREETING_TIME:
                h.sprite_action=('invert-greeting',(self.clock-start)/spider.GREETING_TIME)
                yield 0
            self.idle()
            yield .3
            return
        if self.hoverer:
            start=self.clock
            if steady:=getattr(self.hoverer,'steady',None):yield from steady(h)
            if gather:=getattr(self.hoverer,'gather',None):yield from gather(self)
            long=1.44-(self.clock-start);start=self.clock   # what goes before is part of the same 1.44 seconds
            while self.clock-start<long:
                u=(self.clock-start)/long
                h.sprite_action=('greet',u) if h.c.parts and 'greet' in h.c.parts.motion else self.hoverer.greeting(u)   # a pack may bring a greeting with more pictures
                yield 0
            self.idle()
            yield .3
            return
        if h.c.parts and 'greeting' in h.c.parts.motion:
            for fraction in (0.,.25,.5,.75):
                h.sprite_action=('greeting',fraction)
                yield .23
            self.idle()
            yield .3
            return
        if h.c.parts and 'collectible' in h.c.parts.motion:
            # Single-grip sheets keep both feet and the supporting fist intact.
            self.gvx+=h.face*94
            yield .39
            self.gvx-=h.face*65
            yield .55
            return
        for _ in range(3):h.joints[0].to=150.;h.joints[1].to=168.;yield .17;h.joints[0].to=114.;h.joints[1].to=98.;yield .17
        self.idle();yield .3
    def do_grab(self):
        """Aim at a treat. Sometimes it comes loose, sometimes the line does."""
        h=self.hero;side=random.choice((-1,1))
        if not self.c.prize:yield from self.do_swing();return
        x=clamp(h.x+side*wish(190,330),60,self.right-60);y=h.y+wish(-30,120);prize=Thing(self,self.c.prize,x,y,h.u*.9);prize.fixed=True;self.things.append(prize)
        yield .45;self.towards(side);yield .25;h.aim((x,y));yield .22;s=self.shoot(lambda:(prize.x,prize.y));yield lambda:s.hit
        for _ in range(random.choice((2,3))):h.aim((x,y));s.tug=1.;self.gvx+=side*wish(170,240);h.squash.vel+=1.5;prize.turn=wish(-16,16);yield .34
        if random.random()<.55:
            t0=self.clock
            while (k:=(self.clock-t0)/.42)<1:b=h.hand();e=smooth(k);prize.x,prize.y=lerp(x,b[0],e),lerp(y,b[1],e)-46*math.sin(math.pi*e);prize.turn+=14;yield 0
            s.done=True;h.joints[0].to=h.joints[1].to=150.
            for n in range(1,5):
                t0=self.clock
                while self.clock-t0<.24:prize.x,prize.y=h.hand();prize.turn=0;yield 0
                prize.bite=n/4;h.squash.vel+=2.2;self.spark(prize.x,prize.y,4,['#e8506a','#ffffff'],80)
            prize.gone=True;self.idle();yield .2;yield from self.do_wave()
        else:
            s.to=(x,y);s.loose=.001;self.gvx-=side*460;self.gvy-=60;h.stand('flail');h.dazed=1.1;prize.fixed=False;prize.vx=-side*40;prize.vy=-120;prize.spin=side*200;prize.life=1.7;yield 1.2;h.look.to=0;yield .5
    def do_pointer(self):
        """Hook the mouse pointer for a moment. The pointer itself is never moved."""
        h=self.hero
        def tip():q=self.mapFromGlobal(QCursor.pos());return float(q.x()),float(q.y())
        x,y=tip()
        if not 60<math.hypot(x-h.x,y-h.y)<620 or not self.rect().contains(QPoint(int(x),int(y))):yield from self.do_grab();return
        self.towards(1 if x>h.x else -1);h.aim((x,y));yield .25;s=self.shoot(tip);yield lambda:s.hit;t0=self.clock;long=wish(1.8,2.6)
        while self.clock-t0<long:
            x,y=tip();l=math.hypot(x-h.x,y-h.y) or 1;h.aim((x,y));pull=min(26,l*.05);self.gvx+=(x-h.x)/l*pull;self.gvy+=(y-h.y)/l*pull*.5
            if l>760:break
            yield 0
        s.to=(x,y);s.loose=.001;self.gvx*=1.3;h.stand('flail');yield .6
    def do_snowball(self):
        h=self.hero;x=clamp(h.x+random.choice((-1,1))*wish(160,360),60,self.right-60);y=self.floor-6;h.face=1 if x>h.x else -1;h.joints[0].to=170.;yield .35;h.joints[0].to=70.
        s=self.shoot((x,y),900,False);yield lambda:s.done;self.spark(x,y,16,['#ffffff','#dff0ff','#bfe0fa'],220);yield .5
    def do_villain(self):
        """An intruder turns up. Tie it up, drop down, send it off, climb home."""
        if not self.c.villain:yield from self.do_swing();return
        h=self.hero;side=random.choice((-1,1));far=min(420,self.right*.28)
        if not 90<h.x+side*far<self.right-90:side=-side
        x=clamp(h.x+side*far,90,self.right-90);f=Body(self,self.c,self.c.foe,h.u*.95,'climber',self.c.villain,None,True);f.face=-side;f.x,f.y=x,self.floor-f.foot*f.u;f.mode='floor';f.scale.snap(0);f.scale.to=1.;self.foes.append(f)
        self.spark(x,self.floor-30,12,['#b9a3e8','#7c5cc4','#ffffff'],200);f.stand('cheer');yield .5
        for _ in range(2):f.squash.vel+=3.4;yield .24
        f.running=True;t0=self.clock
        while self.clock-t0<1.1:f.face=1 if math.sin((self.clock-t0)*5)>0 else -1;f.vx=f.face*130;yield 0
        f.running=False;f.vx=0;f.face=-side;f.stand('cheer');self.towards(side);yield .35
        to=lambda:(f.x,f.y-5*f.u);h.aim(to());yield .2;s=self.shoot(to,1700);yield lambda:s.hit;f.stand('flail');f.squash.vel+=4;t0=self.clock
        while f.wrap<1:f.wrap=clamp((self.clock-t0)/.45);yield 0
        f.stand('stand');s.to=to();s.loose=.001;yield .3;self.spark(self.gx,self.gy,5,['#ffffff'],90);h.stand('air');self.release((side*120,-260));yield lambda:h.mode=='floor'
        h.turn.snap(0);h.stand('crouch');yield .22;yield from self.run(lambda:f.x-side*9*h.u,390);h.face=side
        for n in range(3):
            h.stand('wind');yield .1;h.stand('punch');h.vx=side*120;h.squash.vel+=1.5;yield .07;f.squash.vel+=7;f.vx=side*(60+90*(n==2));f.dazed=1;f.tilt.vel+=side*260;self.spark(f.x-side*8,f.y-9*f.u,9,['#ffe07a','#ffffff','#ff9d5c'],260);yield .17
        f.mode='air';f.vx,f.vy=side*250,-620;f.turn.to=side*400.;h.stand('cheer');yield .42;self.spark(f.x,f.y-10,22,['#b9a3e8','#7c5cc4','#ffffff'],300);self.foes=[];yield .3
        for _ in range(2):h.squash.vel+=4;yield .26
        yield from self.comeback()
    def do_nose(self):
        """The carrot falls off. It has to be fetched, wherever somebody has put it."""
        h=self.hero
        if not self.c.nose:yield from self.do_climb();return
        h.squash.vel+=3;yield .1;h.nose=False;n=Thing(self,self.c.picture('nose'),*h.spot(4,-16),h.u,True,.55);n.scale.snap(1);n.vx=wish(-130,130);n.vy=-120;n.spin=wish(-300,300);self.things.append(n);h.look.to=1 if n.vx>0 else -1
        yield .9;h.stand('cheer');yield .3;h.stand('flail');yield .6;a=self.anchor();cut=(lerp(a[0],self.gx,.3),lerp(a[1],self.gy,.3));h.joints[0].to=178.;yield .3
        s=self.shoot(cut,700,False);yield lambda:s.done;self.spark(*cut,14,['#ffffff','#dff0ff','#9fd2f5'],200);h.stand('air');self.release((0,-40));yield lambda:h.mode=='floor';yield .4
        for _ in range(60):
            yield from self.run(lambda:n.x,250)
            if n.held or n.y<self.floor-70:h.look.to=0;h.joints[0].to=165.;h.squash.vel+=3.4;yield .5;continue
            if abs(n.x-h.x)<14:break
        h.stand('crouch');h.squash.vel+=4;yield .2;n.fixed=True;n.grab=n.held=False
        if self.grab is n:self.grab=None
        a=(n.x,n.y);t0=self.clock;turn=(n.turn+180)%360-180
        while (k:=(self.clock-t0)/.4)<1:b=h.spot(4,-16);e=smooth(k);n.x,n.y=lerp(a[0],b[0],e),lerp(a[1],b[1],e)-34*math.sin(math.pi*e);n.turn=lerp(turn,0,e);yield 0
        n.gone=True;h.nose=True;self.spark(*h.spot(4,-16),8,['#ffb067','#ffffff'],120);h.stand('cheer')
        for _ in range(3):h.squash.vel+=3.8;yield .24
        yield from self.comeback()
    def getting_up(self):
        """Seconds until he has caught his fall and stands again."""
        h=self.hero;parts=h.c.parts;row=parts.motion.get('land') if parts and parts.motion else None
        if not row:return .1
        return max(.1,h.landed+(len(row)/parts.pace.get('land',16.) if living.on(h) else LANDING)-self.clock)
    def comeback(self):
        """Back under the notch, a new line up, and home."""
        h=self.hero;h.jet=0.;h.grav=self.c.gravity
        if h.mode in ('fly','drift'):yield from self.perch();return
        if h.mode=='air':yield lambda:h.mode=='floor'
        if h.mode=='floor' and spider.available(self.c):
            yield from spider.recover(self)
            return
        if self.hoverer is thor.Asgardian and h.mode=='floor':
            h.slow=0.;h.bounce=self.c.rebound;h.running=False
            yield from thor.take_off(self,self.ground(h.x)-6)
            return
        if self.hoverer:
            from airborne import recover
            yield from recover(self)
            return
        if h.armour and self.clock-h.armour.recovery<.66:yield .68
        if self.hovers:
            # He takes off where he is. No line.
            from suit_show import return_home
            h.slow=0.;h.bounce=self.c.rebound;h.turn.snap(0);h.running=False;yield lambda:abs(h.vx)<12;h.vx=0.;yield .3;yield from return_home(self);return
        h.slow=0.;h.bounce=self.c.rebound;h.turn.snap(0);yield self.getting_up();yield from self.run(lambda:self.anchor()[0],340);h.look.to=0;h.stand('crouch');h.squash.vel+=3;yield .2;h.stand('reach')
        if self.c.style=='ice':
            # The line freezes its way up from the hat.
            b=h.spot(*self.grip());ice=Chain(b,self.anchor(),99,'ice',self.c.line);self.loose.append(ice);t0=self.clock
            while (k:=(self.clock-t0)/.75)<1:
                a=self.anchor();b=h.spot(*self.grip());ice.age=0.;ice.grow=smooth(k);ice.p=[[lerp(b[0],a[0],j/ice.n),lerp(b[1],a[1],j/ice.n)] for j in range(ice.n+1)];ice.q=[v[:] for v in ice.p]
                if random.random()<.5:self.spark(*ice.p[round(ice.n*ice.grow)],1,['#ffffff','#cfeaff'],60)
                yield 0
            self.loose.remove(ice);self.spark(*self.anchor(),12,['#ffffff','#cfeaff'],150)
        else:
            h.aim(self.anchor());yield .16;s=self.shoot(self.anchor,2300);yield lambda:s.hit;s.done=True
        a=self.anchor()
        if self.c.clips and h.art_point('grip') is not None:
            grip=h.picture_transform().map(QPointF(*self.grip()))
            self.gx,self.gy=grip.x(),grip.y()
        else:self.gx,self.gy=h.spot(*self.grip())
        self.gvx=0.;self.gvy=-260.;self.len.snap(max(12,math.hypot(a[0]-self.gx,a[1]-self.gy)));self.join();yield .1;self.len.to=self.want
        yield lambda:self.len.v<self.want*1.9
        if self.top:h.turn.to=180.
        self.idle();yield .9
    # Drawing and the mouse.
    def redraw(self):
        region=QRegion()
        if self.clip_effect:region+=self.clip_effect.bounds().toAlignedRect()
        if self.sea_landing:
            _,x,k,_=self.sea_landing
            region+=QRectF(x-84*k,self.floor-69*k,168*k,72*k).toAlignedRect()
        if self.suit_scene:region+=self.suit_scene.region() if hasattr(self.suit_scene,'region') else self.suit_scene.bounds().toAlignedRect()
        for a in [self.hero,*self.foes,*self.things,*self.shots,*self.loose,*self.strings,*([self.rope] if self.rope else [])]:region+=a.rect().toAlignedRect()
        for friend,line in self.visitors:
            region+=friend.rect().toAlignedRect()
            region+=line.rect().toAlignedRect()
        for b in self.bits:region+=QRect(int(b[0])-8,int(b[1])-8,16,16)
        for m in self.marks:region+=QRect(int(m[0]-m[2]-6),int(m[1]-m[2]-6),int(2*m[2]+12),int(2*m[2]+12))
        if self.over:region+=self.rect()
        if self.spectacle:region+=self.spectacle.region()
        if self.speech and self.h.o['sceneDialogue']:
            region+=self.speech.dirty()
        area=region.united(self.dirty);self.dirty=region
        for window in (self.theatre,*self.wings):
            if window:window.refresh(area)
        if not self.theatre or not self.theatre.ready:self.update(area)
    def paintEvent(self,e):
        p=QPainter(self)
        try:
            # A display action is drawn by its own window, which lets every click through.
            if not self.failed and not (self.theatre and self.theatre.ready):self.paint(p)
        except Exception as ex:self.fail(ex)
        finally:p.end()
        if self.leaving:QTimer.singleShot(0,self.leaving.done);self.leaving=None
    def fail(self,ex):
        """Something on this stage cannot be drawn or moved. It closes instead of failing on every frame."""
        if self.failed:return
        self.failed=True;self.timer.stop();self.h.cast.unfit(self.c,ex,self)
    def paint(self,p):
        p.setRenderHint(QPainter.Antialiasing)
        self.backdrop(p)
        if self.spectacle:p.save();self.spectacle.paint(p);p.restore()
        if self.clip_effect:self.clip_effect.draw(p,True)
        if self.suit_scene and not self.hero.hidden:self.suit_scene.effects(p,False)
        for friend,line in self.visitors:
            if not friend.hoverer:line.draw(p)
            friend.draw(p)
        rig=self.hero.armour;held=1-clamp(rig.float.v) if rig and self.hovers else 1.
        if rig and self.hovers and self.hero.mode!='floor' and not self.suit_scene and not self.hero.hidden:flames(p,self.hero)
        if self.rope and not self.hoverer and held>.01:p.save();p.setOpacity(p.opacity()*held);self.rope.draw(p);p.restore()
        dust=[b for b in self.bits if b[8]==DUST] if living.on(self.hero) else []
        if dust:living.puffs(p,dust)
        for a in (*self.loose,*self.foes,*(t for t in self.things if not t.bite and not t.front),self.hero,*(t for t in self.things if t.bite or t.front),*self.shots):a.draw(p)
        if self.spectacle:p.save();self.spectacle.front(p);p.restore()
        p.setPen(Qt.NoPen)
        for x,y,_,_,s,c,t,life,g in self.bits:
            if dust and g==DUST:continue
            k=s*(1-t/life)**.6;p.fillRect(QRectF(x-k/2,y-k/2,k,k),QColor(c))
        if self.sea_landing:
            from jinbe_crossing import landing
            at,x,k,strength=self.sea_landing
            landing(p,x,self.floor,k,strength,self.clock-at)
        if self.clip_effect:self.clip_effect.draw(p)
        if self.suit_scene and not self.hero.hidden:self.suit_scene.effects(p,True)
        if self.speech and self.h.o['sceneDialogue']:
            self.speech.paint(p)
    def mousePressEvent(self,e):
        if e.button()==Qt.RightButton:
            screen_play.menu(self).popup(e.globalPosition().toPoint())
            return
        if e.button()!=Qt.LeftButton or self.grab:
            return
        q=e.position()
        h=self.hero
        self.moved=time.perf_counter()
        self.at=(q.x(),q.y())
        self.pressed=(*self.at,self.moved)
        self.throw=(0.,0.)
        prop=next((a for a in self.things if a.grab and math.hypot(a.x-q.x(),a.y-q.y())<a.r+16),None)
        if prop:
            self.grab=prop
            prop.held=True
            self.grab_offset=(prop.x-q.x(),prop.y-q.y())
        elif not h.hidden and (h.aperture is None or h.aperture.contains(q)) and math.hypot(h.x-q.x(),h.y-q.y())<24*h.u:
            if h.mode=='rope':
                # Pause the story and discard its props. The pointer now controls the tether.
                self.clear()
                self.begin(self.life())
                self.len.to=self.want
                self.grab_offset=(self.gx-q.x(),self.gy-q.y())
            elif h.clip_frame:
                # Keep the point under the pointer even when catching an airborne sprite.
                h.mode='air'
                h.tilt.snap(0.)
                self.begin(self.life())
                self.grab_offset=(h.x-q.x(),h.y-q.y())
            else:
                if self.performing or self.foes:
                    # A hand always wins, also in the middle of a story on the floor.
                    self.clear()
                    self.begin(self.life())
                    h.mode='air'
                self.grab_offset=(h.x-q.x(),h.y-q.y())
            self.grab=h
            h.stand('invert' if h.mode=='rope' and spider.available(self.c) else 'flail')
            h.look.to=0.
        if self.grab and self.timer.isActive():
            self.timer.setInterval(self.pace)

    def under(self,e):
        """The pointer in this window. A held character first moves to the display below the pointer."""
        at=e.globalPosition()
        if self.grab is self.hero:self.cross(at)
        # Events that were already on their way still count from where the window was before it moved.
        return at-QPointF(self.geometry().topLeft()) if self.crossed else e.position()

    def cross(self,at):
        cast=getattr(self.h,'cast',None);self.lost=False
        if self.guest or not cast or cast.stage is not self:return
        screen=self.h.app.screenAt(at.toPoint())
        if not screen or screen==self.i.scr:return
        there=lambda:next((i for i in cast.notches() if i.scr==screen),None)
        if not there() and self.h.o['mode']=='Follow pointer':self.h.visibility()
        island=there()
        if island:self.settle(island)
        else:self.lost=True

    def settle(self,island):
        """Live on another display from here on. The window itself moves, so the drag goes on without a break."""
        if self.hero.mode=='rope':self.untie()
        if self.crossing:self.crossing.close();self.crossing.window=island
        old=self.geometry().topLeft();self.crossed=True
        self.things=[];self.shots=[];self.loose=[];self.bits=[];self.marks=[];self.strings=[];self.sea_landing=None
        self.i=island;self.setScreen(island.scr);g=self.area=native.area(island.scr);self.setGeometry(g)
        self.left,self.right,self.floor=0,g.width(),g.height()-2;self.pace=max(8,int(1000/max(60,island.scr.refreshRate())))
        d=QPointF(old-g.topLeft());self.at=(self.at[0]+d.x(),self.at[1]+d.y());self.hero.x+=d.x();self.hero.y+=d.y()
        self.dirty=QRegion(self.rect());self.update();self.i.raise_()

    def untie(self):
        """The hand takes the body off its line and holds it by the same spot."""
        a=self.hero
        self.grab_offset=(self.grab_offset[0]+a.x-self.gx,self.grab_offset[1]+a.y-self.gy)
        self.release()
        self.begin(self.life())
        a.mode='air'

    def mouseDoubleClickEvent(self,e):
        q=e.position();h=self.hero
        if e.button()!=Qt.LeftButton or h.mode!='rope' or math.hypot(h.x-q.x(),h.y-q.y())>=24*h.u:return self.mousePressEvent(e)
        # The first click made him wave. The second one asks for the ball.
        self.clear();self.begin(self.life());self.perform('fetch')

    def drag_to(self,q,now):
        a=self.grab
        pos=(q.x(),q.y())
        if pos!=self.at:
            dt=max(.004,now-self.moved)
            self.throw=tuple(lerp(v,(n-o)/dt,.45) for v,n,o in zip(self.throw,pos,self.at))
            self.moved=now
            self.at=pos
        if a is self.hero and a.mode=='rope':
            anchor=self.anchor()
            grip=(pos[0]+self.grab_offset[0],pos[1]+self.grab_offset[1])
            if math.dist(grip,anchor)<=self.want+330:
                return
            self.untie()
        a.x,a.y=(point+offset for point,offset in zip(pos,self.grab_offset))
        if a is self.hero and self.lost:
            # There is no notch to hang from over there, so it stops at the edge.
            a.x,a.y=clamp(a.x,self.left,self.right),clamp(a.y,0,self.floor)
        a.vx=a.vy=0.
        if a is self.hero:
            a.mode='air'

    def mouseMoveEvent(self,e):
        if not self.grab:
            self.setCursor(Qt.OpenHandCursor)
            q=e.position();h=self.hero
            if self.stroke.move(q.x(),math.hypot(h.x-q.x(),h.y-q.y())<24*h.u,self.clock) and h.mode=='rope' and not self.performing:screen_play.hearts(self);self.h.care('Pet')
            return
        self.drag_to(self.under(e),time.perf_counter())
        self.setCursor(Qt.ClosedHandCursor)

    def mouseReleaseEvent(self,e):
        if e.button()!=Qt.LeftButton or not self.grab:
            return
        a=self.grab
        now=time.perf_counter()
        self.drag_to(self.under(e),now)
        self.grab=None
        crossed,lost,self.crossed,self.lost=self.crossed,self.lost,False,False
        if crossed:self.h.cast.keep(self.i)
        if lost:
            screen=self.h.app.screenAt(e.globalPosition().toPoint());there=[i for i in self.h.windows.values() if i.scr==screen]
            if any(i.isVisible() for i in there):self.i.card('The notch there is not at the top','Characters hang from a notch at the top of a display.',symbol='Screen')
            elif any(k in self.h.full for k,i in self.h.windows.items() if i in there):self.i.card('A full-screen app is on that display','Its notch comes back when that app closes.',symbol='Screen')
            else:self.i.card('No notch on that display','Turn it on in Settings, Displays, and drag again.',symbol='Screen')
        self.setCursor(Qt.ArrowCursor)
        fresh=now-self.moved<.10
        vx,vy=(clamp(v,-1500,1500) if fresh else 0. for v in self.throw)
        if a is not self.hero:
            a.vx,a.vy=vx,vy
            a.held=False
            return
        if a.mode!='rope':
            a.vx,a.vy=vx,vy
            if a.mode=='air' and 'clip-guardpoint' in self.c.clips:
                # A deliberate throw puffs up the guard. Ordinary drops use the normal landing.
                if math.hypot(vx,vy)>380 and a.c.parts and a.c.parts.can('frame-74','frame-75','frame-76'):
                    a.guard_start=self.clock
                    a.bounce=.49
                else:
                    a.guard_start=None
                    a.bounce=self.c.rebound
            return
        tap=now-self.pressed[2]<.25 and math.dist(self.at,self.pressed[:2])<5
        self.idle()
        if tap:
            self.perform('wave')
        elif fresh:
            # The final move may arrive between ticks, so carry its velocity to the rope.
            self.gvx=clamp(self.gvx*.75+vx*.35,-1500,1500)
            self.gvy=clamp(self.gvy*.75+vy*.35,-1500,1500)

class Cast:
    """Keeps the chosen character on the main display, and lets a guest of the season drop by next to it."""
    def __init__(self,hub):
        self.h=hub
        self.stage=self.guest=None
        self.away={};self.strikes={};self.eased={};self.trying=False
        self.told=set();self.news=None
        self.visit=time.time()+wish(60,150)
        self.song=False
    @property
    def look(self):
        look=self.h.packs.cast.get(self.h.o['character'])
        return None if look and self.resting(look) else look
    @staticmethod
    def pack(look):
        """The same pack stays the same when all packs are read again. A newer version is another one."""
        return look.id,look.version,str(look.folder)
    def resting(self,look):
        return time.time()<self.away.get(self.pack(look),(0,0))[1]
    PAUSES=(0,1500,6000)   # How long to wait before each new try, in milliseconds.
    def write(self,look,ex,stage=None):
        """The failure, and what was going on when it came. None of that names anybody or anything of the user."""
        if report.caught(ex,'character '+(look.id if look.built else 'download'))!=1:return
        try:
            h=self.h;s=stage or self.stage;say=lambda v,k:getattr(v,k,None) or 'none'
            report.note(f"  while: trick {say(s,'trick')}, activity {h.expression('') or 'none'}, theme {say(h.packs.now,'id')}, outfit {h.o['outfit']}, music {bool(h.track.get('playing'))}, {len(h.windows)} displays, {report.memory()}")
        except Exception:report.note('  while: unknown, '+report.memory())
    def unfit(self,look,ex,stage=None):
        """This character failed. Most of the time that is a hiccup of the moment, so it is made anew at once and nobody hears of it.
        When that does not help after a few tries, it stays away for a minute, or for the rest of the run when it fails again soon."""
        self.write(look,ex,stage)
        if stage is not None and stage is self.guest:QTimer.singleShot(0,self.drop);return
        if self.resting(look) or self.trying:   # The face in the notch and the one on the rope often fail together. That counts once.
            if self.ease(look)<2:self.eased[self.pack(look)]=(2,time.time()+1.5)   # Another one is being made anew at this moment, so this one waits for its turn.
            return
        self.trying=True;k=self.pack(look);now=time.time();tries=[a for a in self.strikes.get(k,()) if 0<=now-a<60]
        tries.append(now);self.strikes[k]=tries
        if len(tries)<=len(self.PAUSES):
            wait=self.PAUSES[len(tries)-1];self.eased[k]=(2,now+max(250,wait)/1000);QTimer.singleShot(wait,self.settle)
            if wait<250:QTimer.singleShot(270,self.h.refresh)   # The face follows a moment later.
            return
        del self.strikes[k];self.eased.pop(k,None);out=now-self.away.get(k,(0,0))[0]<600
        self.away[k]=(now,math.inf if out else now+60)
        if out and k not in self.told:self.news=look   # Only what does not go away by itself is worth a word.
        QTimer.singleShot(0,self.settle)
    def ease(self,look):
        """How the face in the notch is drawn: 0 as always, 1 plainly, without activity and outfit, 2 somebody stands in, until the next try."""
        n,end=self.eased.get(self.pack(look),(0,0));return n if time.time()<end else 0
    def stumble(self,look,ex):
        """The face could not be drawn. Try it plainly for a minute. When that fails too, it is the character itself."""
        if self.ease(look):self.unfit(look,ex)
        else:self.write(look,ex);self.eased[self.pack(look)]=(1,time.time()+60)
    def settle(self):
        self.trying=False
        if self.stage and self.stage.failed:self.stop_host()
        self.sync();self.h.refresh()
    def tell(self,look):
        """Say it once, when the character stays away. Waits while notices are held back."""
        if self.h.quiet:return
        self.news=None;self.told.add(self.pack(look))
        s=self.h.Signal('note','Drift',look.name+' could not be drawn','Pick it again in Settings, Characters to give it another try, or copy a report in Settings, About.',seconds=15,session='drift-character')
        s.icon='Pet';self.h.relay.push(s)
    def forgive(self,key):
        """Picked again in Settings, so give it another try."""
        for a in (self.away,self.strikes,self.eased):
            for k in [k for k in a if k[0]==key]:del a[k]
        self.told={k for k in self.told if k[0]!=key}
        self.news=None
    def notches(self):return [i for i in self.h.windows.values() if i.isVisible() and i.placement()[0]=='Top']
    def keep(self,island):
        """The display it was dropped on is its home, also after a restart. The main display is the default."""
        h=self.h;h.suit_home=None;h.o['characterScreen']='' if island.scr==h.app.primaryScreen() else island.name;h.save();self.drop();self.sync()
    move=keep
    def place(self):
        if not self.h.o['motion']:
            return None
        primary=self.h.app.primaryScreen();home=self.h.o['characterScreen']
        visible=self.notches()
        from suit_director import preferred
        pinned=preferred(self.h,visible)
        if pinned is not None:return pinned
        if home and (chosen:=next((i for i in visible if i.name==home),None)):return chosen
        return next((i for i in visible if i.scr==primary),visible[0] if visible else None)
    def sync(self):
        if self.news:self.tell(self.news)
        h=self.h;look=self.look;i=self.place();s=self.stage;ok=bool(look and i)
        # While it is held, the hand decides which display it is on.
        held=ok and s and s.grab is s.hero and s.c is look and s.i in h.windows.values()
        if s and not held and (not ok or s.c is not look or s.whole!=living.whole(look) or s.i is not i or s.area!=native.area(i.scr) or native.misplaced(s)):self.stop_host();s=None
        if ok and not s:
            try:self.stage=Stage(h,i,look);self.stage.show()
            except Exception as ex:self.stage=None;self.unfit(look,ex)
        if self.guest and (not i or self.guest.over=='left'):self.drop()
        if self.stage:
            on=bool(h.studio.song().get('playing'));fresh=on and not self.song;self.song=on
            try:
                if fresh:self.stage.cue('sound')
                if self.stage.sprite_cues:self.stage.sprite_cues.sync(on)
            except Exception as ex:self.stage.fail(ex)
        name=h.packs.now.guest if h.packs.now and h.packs.now.guests and time.time()>self.visit else ''
        if i and self.stage and name and h.o['guests'] and not h.calm():self.invite(name)
    def invite(self,name):
        """Somebody of the season comes down on the other side, shows something and leaves."""
        look=self.h.packs.cast.get(name);i=self.place();self.visit=time.time()+wish(*{'Calm':(900,1800),'Lively':(90,180)}.get(self.h.o['adventure'],(300,700)))
        if not look or not i or self.guest or look is self.look:return
        try:self.guest=g=Stage(self.h,i,look,True);g.next=0.;g.until=0.;g.begin(g.appear());g.show()
        except Exception as ex:report.caught(ex,'guest');self.drop()
    def drop(self):
        if self.guest:self.guest.timer.stop();self.guest.hide();self.guest.deleteLater();self.guest=None
    def stop_host(self):
        self.drop()
        if self.stage:self.stage.timer.stop();self.stage.hide();self.stage.deleteLater();self.stage=None
    stop=stop_host
def portrait(p,look,x,base,unit,phase=0.,turn=0,kinds=(),t=0.,side=1,outfit=None,options=None):
    """The character's face inside the notch."""
    if (look.body=='sprite' and look.parts and look.parts.clips
            and look.parts.extra['head'].get('dedicated')==1):
        import story_portrait
        story_portrait.imported(p,look.parts,x,base,unit,phase,turn,kinds,t,side,outfit,options)
        return
    if armour.layers(look):
        import suit_views
        suit_views.portrait(p,look.parts,x,base,unit,phase,turn,kinds,t,side,outfit,options)
        return
    if stories.available(look):
        import story_portrait
        if look.parts and look.parts.motion.get('idle') and (look.parts.painted or not look.parts.living):
            story_portrait.miniature(p,look,x,base,unit,phase,turn,kinds,t,side,outfit,options)
            return
        outfit=story_portrait.costume(outfit,kinds,options or {})
        gaze,pitch,tilt=story_portrait.expression(turn,phase,t,kinds,options or {})
        base+=pitch*unit*.7
        turn=tilt/4
        p.save()
        p.translate(x,base-6*unit)
        p.scale(unit,unit)
        story_portrait.badge(p,look,kinds,t,side)
        p.restore()
    if look.parts and not look.parts.living and (look.body=='sprite' or look.parts.motion.get('idle')):
        box=look.parts.box['head']
        scale=unit*min(13/box.height(),15/box.width())
        p.save()
        p.translate(x,base-box.height()*scale)
        p.scale(scale,scale)
        look.parts.draw(p,'head')
        p.restore()
        return
    h=look.head;whole=ROUND.get(look.body);hx,hy,hw,hh=whole or (h.x,h.y,h.w,h.h);k=unit*min(13/hh,(17 if whole else 15)/hw);t=t if phase else 1.4;p.save();p.setRenderHint(QPainter.Antialiasing);p.translate(x,base-hh*k/2);dx,dy,a=acts.bob(kinds,t) if phase and kinds else (0,0,0)
    p.translate(dx*unit,dy*unit);p.rotate(turn*4+a);p.scale(k,k);p.translate(-hx-hw/2,-hy-hh/2);shut=bool(phase and (acts.closed(kinds,t) if kinds else t%6<.22)) or 'nap' in kinds
    if whole:DRAW[look.body](Still(look),p)
    look.dressed(p,outfit,shut)
    if look.nose:p.save();p.translate(1.4,.6);look.picture('nose').draw(p);p.restore()
    if look.parts and look.parts.living:living.worn(p,look.parts,kinds,t)
    elif kinds:look.act(p,kinds,t,side)
    p.restore()
