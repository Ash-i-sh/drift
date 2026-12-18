"""Everything the hanging characters can get up to.

do_<name>    tricks that belong to a character, named in its character.json
toy_<name>   the toy of a theme, named in theme.json. Every character can play every toy.

Each one is a generator. It yields seconds to wait, or a condition to wait for, and the engine in cast.py does
the rest. None of them ever moves the real pointer or touches another window."""
from art import *
from motion import *
from kinds import strand,FOOT
from cast_routines import CharacterRoutines
from cast_specials import TRICKS as SPECIAL_TRICKS
import acts,random,time
from PySide6.QtCore import QPoint
from PySide6.QtGui import QCursor,QPainter
wish=lambda a,b:random.uniform(a,b)
TRICKS=('climb','wave','swing','grab','pointer','villain','nose','snowball','laser','bungee','leaf','moth','haunt','split','space','berry','scoop','rattle','dance','scuttle','catch','web_patrol','repulsor','cape_glide','hoverboard','desktop_job','character_bit',*SPECIAL_TRICKS)
SMALL=('climb','wave','swing')
TOYS=('catch','rise','rocket','toss','shoot','stack','bounce','grow','ride','ribbon','flip','glide','pile','build','sparkler','icicles','mirror','unroll','lights','steps','fish','feast','mug','juggle','swarm','dance')
P=dict(a='#ff6b6b',b='#ffc94d',c='#4fd69c',d='#6fb6ff',K='#2a2233',W='#ffffff')
ART=dict(
 bug=dict(rows=['.K...K.','..K.K..','.KRRRK.','RRKRKRR','RKRRRKR','RRRRRRR','.RR.RR.'],colors=dict(K='#2a2233',R='#ff5d5d')),
 leaf=dict(rows=['....G','.GGG.','GGLG.','GLGG.','DGG..'],colors=dict(G='#7cc957',L='#b4e889',D='#4f8f3a')),
 canopy=dict(rows=['.....GGGGG.....','...GGGLLLGGG...','.GGGLLLLLLLGGG.','GGLLLLDLDLLLLGG','GLLGGGGDGGGGLLG','GG....GDG....GG','G......D......G'],colors=dict(G='#5fae45',L='#8fdc6a',D='#3f7f33')),
 note=dict(rows=['..BB.','..B.B','..B..','BBB..','BBB..'],colors=dict(B='#9fb0ff')),
 moth=dict(rows=['.WW.WW.','WWWKWWW','WYWKWYW','.WWKWW.','..WKW..'],colors=dict(W='#f1e6c8',Y='#d9a35c',K='#6b5440')),
 berry=dict(rows=['..GGG..','.RRGRR.','RRWRRRR','RWRRRRR','RRRRRRR','.RRRRR.','..RRR..'],colors=dict(G='#4f9f4a',R='#e8486a',W='#ffc2cf')),
 sprout=dict(rows=['GG.GG','.GGG.','..G..','..G..'],colors=dict(G='#7cc957')),
 flower=dict(rows=['..PPP..','.PPPPP.','PPPYPPP','PPYYYPP','PPPYPPP','.PPPPP.','..PGP..','...G...','.GGG...','...G...'],colors=dict(P='#ff8fb5',Y='#ffd35c',G='#5fae45')),
 bone=dict(rows=['WW....WW','WWWWWWWW','WW....WW'],colors=dict(W='#f3efe2')),
 ball=dict(rows=['..WWRR..','.WWWRRR.','BWWWRRRY','BBWWRRYY','BBBWRYYY','BBBGGYYY','.BBGGGY.','..GGGG..'],colors=dict(W='#ffffff',R='#ff6b6b',B='#58a9ff',Y='#ffd35c',G='#4fd69c')),
 stick=dict(rows=['..W..','.WWW.','..S..','..S..','..S..','..S..','..S..','..S..'],colors=dict(W='#fff6cf',S='#8d8f9c')))
near=lambda a,b:math.hypot(a[0]-b[0],a[1]-b[1])
class Scenery:
    """Something drawn behind the characters for as long as its story runs."""
    def __init__(self,stage,box,paint,**k):self.s=stage;self.box=box;self.paint=paint;self.t=0.;self.k=Spring(0,.004);self.k.to=1.;self.__dict__.update(k);stage.strings.append(self)
    def step(self,dt):
        self.t+=dt;self.k.step(dt,'soft')
        if not self.k.to and self.k.v<.02:self.s.strings.remove(self)
    def rect(self):return self.box() if callable(self.box) else self.box
    def draw(self,p):p.save();p.setRenderHint(QPainter.Antialiasing);self.paint(p,self);p.restore()
class Plays(CharacterRoutines):
    # Helpers
    @property
    def toy(self):a=self.h.packs.now;return a.toy if a and a.toy and not self.guest else None
    @property
    def ready(self):return self.clock>self.next
    def art(self,name):
        """A picture of the theme, or one of the few that are always there."""
        from cast import Sprite
        k=self.__dict__.setdefault('drawn',{});a=self.h.packs.now;key=(a.id if a else '',name)
        if key not in k:d=a and a.art.get(name) or ART.get(name) or ART['ball'];k[key]=Sprite(dict(rows=d['rows']),d['colors'])
        return k[key]
    def new(self,what,x,y,z=.8,**k):
        from cast import Thing
        t=Thing(self,self.art(what) if isinstance(what,str) else what,x,y,self.hero.u*z,k.pop('grab',False),k.pop('bounce',.46))
        for a,v in k.items():setattr(t,a,v)
        self.things.append(t);return t
    def notice(self,dt):
        """Look around now and then: the pointer, the activity, the outfit. Splash what has landed."""
        self.mousestill+=dt;self.checked-=dt;h=self.hero
        if self.checked<0:
            self.checked=.12;q=self.mapFromGlobal(QCursor.pos());m=(float(q.x()),float(q.y()))
            if near(m,self.mouse)>3:self.mousestill=0.
            self.mouse=m;act=self.h.expression();h.kinds=tuple(k for k in act.split() if k!='rain' or h.turn.v<90) if h.mode=='rope' and not (self.things or self.foes or self.shots) else ()
            o=self.h.packs.outfit;h.outfit={**(o or {}),**self.extra} if self.extra else o
        h.now=time.time()
        for a in self.things:
            c=getattr(a,'splat',None)
            if c and a.landed:a.gone=True;self.splash(a.x,self.floor-3,c)
    def cue(self,k):
        """The world around it gave a reason to do something."""
        want={'sound':'moth'}.get(k);h=self.hero
        if want in self.c.tricks and h.mode=='rope' and not self.things and not self.h.calm() and self.clock>8:self.perform(want)
    def splash(self,x,y,c,n=10):
        c=c if isinstance(c,(list,tuple)) else [c]
        for _ in range(n):self.marks.append([x+wish(-26,26),y-abs(random.gauss(0,5)),wish(2.5,8),random.choice(c),wish(-.1,0),wish(1.8,3.2)])
        self.spark(x,y-4,14,list(c),230)
    def firework(self,x,y,c,n=34):
        for j in range(n):a=j/n*6.283+wish(-.05,.05);v=wish(150,210)*(1 if j%2 else .62);self.bits.append([x,y,math.cos(a)*v,math.sin(a)*v,wish(2.5,4.5),random.choice(c),0.,wish(.7,1.15),170])
    def backdrop(self,p):
        p.setPen(Qt.NoPen)
        for x,y,r,c,t,life in self.marks:
            a=(1-smooth((t/life-.45)/.55))*smooth((t+.1)/.1)*.85;q=max(2,round(r/2))
            for j in range(-q,q):w=math.sqrt(max(0,q*q-(j+.5)**2));p.fillRect(QRectF(x-w*2,y+j*1.2,w*4,1.25),col(c,a))
        for a in self.strings:a.draw(p)
    def land(self,push=(0,-60)):
        """Let go and come down on the dock."""
        h=self.hero
        if h.mode=='rope':
            h.stand('air')
            if h.kind in ('bat','ghost'):h.slow=260;h.open.to=1.
            self.release(push);yield lambda:h.mode=='floor'
        h.slow=0.;h.open.to=0.;h.turn.snap(0);h.stand('stand')
        if getattr(self.c,'clips',None) and (frames:=self.c.parts.motion.get('land')):
            for i in range(len(frames)):
                h.sprite_action=('land',i/len(frames))
                yield .26/len(frames)
            h.sprite_action=None
        else:yield .18
    def head(self,x,speed=320):
        """One step of a run that is steered while it goes on."""
        h=self.hero;d=x-h.x;speed*=h.tempo
        if abs(d)<10:h.running=False;return True
        h.running=True;h.face=1 if d>0 else -1;h.vx+=(math.copysign(min(speed,60+abs(d)*4),d)-h.vx)*.18;return False
    def jump(self,x,y):
        """Leap so that the highest point is at x, y."""
        h=self.hero;up=clamp(h.y-y,20,620);v=math.sqrt(2*1900*up);t=v/1900;h.running=False;h.stand('up');h.squash.vel-=4;h.vx=clamp((x-h.x)/t,-900,900);h.vy=-v;h.mode='air'
    def fetch(self,t,long=.2,to=None):
        """Bring something to the hand in a small arc."""
        a=(t.x,t.y);t.fixed=True;t.flow=None;t.landed=False;t0=self.clock
        while (k:=(self.clock-t0)/long)<1:b=to() if to else self.hero.hand();e=smooth(k);t.x,t.y=lerp(a[0],b[0],e),lerp(a[1],b[1],e)-30*math.sin(math.pi*e);yield 0
    def pocket(self,t,c=('#ffffff','#ffd35c')):t.gone=True;self.spark(t.x,t.y,9,list(c),150)
    def joy(self,n=3,hop=3.6):
        self.hero.stand('cheer')
        for _ in range(n):self.hero.squash.vel+=hop;yield .24
    def tall(self):return clamp(self.hero.x,160,self.right-160)
    def perch(self):
        """Fly home and take hold of the line again."""
        h=self.hero;h.running=False;h.mode='fly';h.spin=0.;h.pull=30.;h.turn.snap((h.turn.v+180)%360-180);h.turn.to=0.;home=lambda:(self.anchor()[0],self.anchor()[1]+self.want*.8+10);h.goal=home
        if h.armour and h.sprite_action == ('jet-home',0):
            h.goal = home = h.armour.catch_goal
            start = self.clock
            while self.clock-start < 7:
                progress = clamp((self.clock-start)/.94)
                h.sprite_action = ('jet-home',progress)
                h.jet = .62*(1-smooth((progress-.66)/.34))
                if progress == 1 and near((h.x,h.y),home())<16:
                    break
                yield 0
        else:
            yield lambda:near((h.x,h.y),home())<16
        if self.top:h.turn.to=180.;yield .3
        a=self.anchor();self.gx,self.gy=h.spot(*self.grip());self.gvx,self.gvy=h.vx*.4,h.vy*.4;self.len.snap(max(12,near(a,(self.gx,self.gy))));h.goal=None;h.tilt.to=0;self.join();self.len.to=self.want;h.open.to=h.shy.to=0.;h.jet=0.;self.idle();yield .7
    def finish(self):
        yield from self.comeback()
        for a in self.strings:a.k.to=0.
    # A guest comes and goes.
    def appear(self):
        yield 1.1;big=[t for t in (*self.c.tricks,*self.stories) if t not in SMALL and t not in ('portal','transfer')] or ['dance']
        yield from self.play_trick(self.director.choose(big) if self.director else random.choice(big));yield .8
        if random.random()<.5:yield from self.do_wave()
        yield from self.leave()
    def leave(self):self.len.to=6.;yield 1.1;self.hero.scale.to=0.;yield .5;self.over='left';yield 99
    # Tricks of the characters
    def do_theme(self):
        t=self.toy
        if not t:yield from self.do_swing();return
        yield from getattr(self,'toy_'+t['do'])(t);yield from self.finish();self.extra={}
    def do_catch(self):yield from self.toy_catch(self.toy if self.toy and self.toy['do']=='catch' else dict(item=self.c.treat if self.c.treat in ART or self.h.packs.now and self.c.treat in self.h.packs.now.art else 'leaf',count=3));yield from self.finish()
    def do_dance(self):
        if self.c.parts and 'collectible' in self.c.parts.motion:
            yield from self.miniature_moment()
            return
        yield from self.toy_dance(dict(count=8));yield from self.finish()
    def do_laser(self):
        """A red dot runs along the window tops. It has to be caught."""
        h=self.hero;p=lambda q,s:[q.setPen(Qt.NoPen),[(q.setBrush(col('#ff2d3a',a*s.k.v)),q.drawEllipse(QPointF(*s.at),r,r)) for r,a in ((15,.12),(9,.25),(4.5,1.))],q.setBrush(col('#ffffff',.9*s.k.v)),q.drawEllipse(QPointF(*s.at),1.8,1.8)]
        tops=[w for w in self.h.tops(self) if 120<w[1]<self.floor-140 and w[2]>220][:5];spots=[]
        for x,y,w in tops:spots+=[(clamp(x+w*.2,60,self.right-60),y),(clamp(x+w*.8,60,self.right-60),y)]
        while len(spots)<6:spots.append((clamp(h.x+wish(-420,420),60,self.right-60),wish(260,self.floor-120)))
        dot=Scenery(self,None,p,at=spots[0]);dot.box=lambda:QRectF(dot.at[0]-20,dot.at[1]-20,40,40)
        def run(to,long):
            a=dot.at;t0=self.clock
            while (k:=(self.clock-t0)/long)<1:e=smooth(k);dot.at=(lerp(a[0],to[0],e),lerp(a[1],to[1],e)+5*math.sin(k*40)*(1-k));h.look.to=clamp((dot.at[0]-h.x)/200,-1.6,1.6)*(-1 if h.turn.v>90 else 1);yield 0
        for s in spots[1:6]:yield from run(s,.34);yield wish(.12,.5)
        yield from run((clamp(h.x+random.choice((-1,1))*200,80,self.right-80),self.floor-6),.4)
        h.squash.vel+=3;yield .12;h.squash.vel+=3;yield .2;side=1 if dot.at[0]>h.x else -1;h.stand('air');self.release((side*260,-160));yield lambda:h.mode=='floor';h.turn.snap(0)
        for n in range(3):
            far=clamp(h.x+(-1)**n*side*wish(160,300),80,self.right-80);yield from run((far,self.floor-6),.26);h.stand('crouch');h.face=1 if far>h.x else -1
            for _ in range(3):h.squash.vel+=2.2;yield .11
            self.jump(far,h.y-70);yield lambda:h.mode=='floor';h.stand('crouch');yield .1
        h.face=side;dot.at=(h.x+side*26,self.floor-8);h.stand('wind');yield .16;h.stand('punch');h.squash.vel+=3;self.spark(*dot.at,14,['#ff2d3a','#ffb3b8'],240);yield from run((h.x+side*900,self.floor-420),.42);dot.k.to=0.;yield from self.joy();yield from self.finish()
    def do_bungee(self):
        """Bunch up the thread, drop, wrap a wandering bug, reel in."""
        h=self.hero;ax=self.anchor()[0];side=random.choice((-1,1));bug=self.new('bug',clamp(ax+side*230,40,self.right-40),self.floor-9,.75,fixed=True);t0=self.clock
        while abs(bug.x-ax)>70:bug.x-=side*64*self.dt;bug.y=self.floor-9-2.4*abs(math.sin(self.clock*11));yield 0
        h.look.to=side;self.len.to=20.;yield .5
        for _ in range(3):h.squash.vel-=2.6;yield .16
        a=self.anchor();deep=self.floor-a[1]-h.u*13;self.len.to=deep;self.steer=bug.x;self.gvy=500;yield lambda:self.len.v>deep*.97;self.len.vel+=260;yield .12;h.squash.vel+=5;yield .2;self.steer=bug.x;bug.wrapped=0.;self.spark(bug.x,bug.y-10,10,['#ffffff'],150)
        def web(p,s):
            p.translate(bug.x,bug.y);p.scale(h.u,h.u);p.setPen(QPen(col('#ffffff',.95),.8))
            for n in range(round(6*s.full)):p.drawLine(QPointF(-3.1,-2.4+n),QPointF(3.1,-2.8+n))
        cover=Scenery(self,lambda:QRectF(bug.x-30,bug.y-30,60,60),lambda p,s:None,full=0.);t0=self.clock
        while cover.full<1:cover.full=clamp((self.clock-t0)/.5);h.look.to=math.sin(self.clock*30);yield 0
        bug.front=True;old=bug.draw;bug.draw=lambda p:(old(p),p.save(),web(p,cover),p.restore());self.steer=None;self.len.to=self.want
        while abs(self.len.v-self.want)>3 or self.len.moving:bug.x,bug.y=h.spot(0,h.foot+3);yield 0
        for _ in range(3):h.squash.vel+=2.4;bug.x,bug.y=h.spot(0,h.foot+3);yield .16
        self.pocket(bug,('#ffffff','#ff5d5d'));cover.k.to=0.;yield from self.do_wave()
    def do_leaf(self):
        """A small leaf falls. A slow hero follows on a large one."""
        h=self.hero;small=self.new('leaf',h.x+wish(20,50),h.y+20,.8,flow=(0,74),sway=34);h.look.to=1;yield 1.1;h.joints[0].to=150;yield .5;h.stand('up');self.release((20,-30));big=self.new('canopy',h.x,h.y-40,1.05,fixed=True);h.slow=150.;t0=self.clock
        while h.mode=='air':
            h.stand('up');h.vx+=((small.x-h.x)*1.6-h.vx)*.04;big.x=h.x;big.y=h.y-h.u*17.5;big.turn=-h.vx*.12+5*math.sin(self.clock*2.4);h.tilt.to=-big.turn*.5
            if small.y-h.y<46 and near((small.x,small.y),(h.x,h.y))<70 and not small.fixed:small.fixed=True;small.held=True
            if small.held:small.x,small.y=h.hand(0);small.turn=20
            yield 0
        h.slow=0.;h.turn.snap(0);big.fixed=False;big.flow=(30,60);big.sway=40;small.held=False;small.fixed=True;h.stand('cheer');t0=self.clock
        while self.clock-t0<1.3:small.x,small.y=h.hand(0);yield 0
        self.pocket(small,('#7cc957','#b4e889'));yield from self.finish()
    def do_moth(self):
        """Off the perch, one loop through the air, catch what flies there, back upside down."""
        h=self.hero;a=self.anchor();side=random.choice((-1,1));cx,cy=clamp(a[0]+side*260,200,self.right-200),a[1]+260;r=120;t=self.new(random.choice(('moth','note')),cx,cy,.9,fixed=True);t0=self.clock;spot=lambda lag=0.:(cx+r*1.5*math.sin((self.clock-t0-lag)*1.9),cy+r*math.sin((self.clock-t0-lag)*3.8)*.6)
        def fly():
            t.x,t.y=spot();t.turn=14*math.sin(self.clock*9)
        while self.clock-t0<.9:fly();h.look.to=-side;yield 0
        h.open.to=1.;yield .2;self.release((side*60,60));h.mode='fly';h.pull=22.;h.goal=lambda:spot(.3);h.turn.to=360.
        while self.clock-t0<4.6 and (self.clock-t0<2.8 or near((h.x,h.y),(t.x,t.y))>34):
            fly()
            if h.turn.v>357:h.turn.snap(0)
            h.face=1 if h.vx>0 else -1;h.tilt.to=clamp(h.vx*.05,-30,30);yield 0
        h.goal=lambda:(t.x,t.y);yield .2;h.squash.vel+=4;self.pocket(t,('#f1e6c8','#9fb0ff'));yield .25;yield from self.perch();h.squash.vel+=3;yield .3
    def do_haunt(self):
        """Creep up behind a pointer that stands still. Flee as soon as it moves."""
        h=self.hero;t0=self.clock
        while self.mousestill<1.1 and self.clock-t0<9:yield .1
        if self.mousestill<1 or not self.rect().contains(QPoint(int(self.mouse[0]),int(self.mouse[1]))):yield from self.do_swing();return
        self.release((0,40));h.mode='fly';h.pull=5.;m=self.mouse;side=1 if h.x>m[0] else -1;h.face=-side;h.stand('sneak');h.goal=lambda:(self.mouse[0]+side*h.u*15,min(self.floor-30,self.mouse[1]+12+5*math.sin(self.clock*3)));t0=self.clock;caught=False;n=0
        while self.clock-t0<9:
            if self.mousestill<.12:caught=True;break
            h.face=-side;h.squash.vel+=.12*math.sin(self.clock*9)
            if near((h.x,h.y),h.goal())<26:
                n+=1;h.stand('reach' if n%30<15 else 'sneak')
                if n>70:break
            yield 0
        if caught:h.shy.to=1.;h.squash.vel-=9;self.spark(h.x,h.y-40,8,['#ffffff','#cfe0ff'],200);h.pull=60.;h.vx+=side*420;h.vy-=160;yield .2
        else:self.spark(*self.mouse,8,['#ffffff','#ff9db8'],130);yield from self.joy(3)
        yield from self.perch();h.shy.to=0.;yield .4
    def do_split(self):
        """Stretch until a small one drops off, let it bounce about, take it back in."""
        from cast import Body
        h=self.hero;self.len.to=self.want*2;h.squash.to=-.45
        for _ in range(8):h.squash.vel-=2;yield .12
        m=Body(self,self.c,self.c.limbs,h.u,self.c.body,self.c.head);m.scale.snap(.2);m.scale.to=.52;m.x,m.y=h.spot(0,h.foot+2);m.vx=random.choice((-1,1))*wish(170,260);m.bounce=.82;self.foes.append(m);h.squash.to=0.;h.squash.vel+=9;self.len.to=self.want;self.spark(m.x,m.y,10,[self.c.line,'#ffffff'],150);t0=self.clock
        while self.clock-t0<4.6:
            m.lag.to=clamp(-m.vx*.02,-8,8);h.look.to=clamp((m.x-h.x)/160,-1.5,1.5)
            if m.mode=='floor':m.mode='air';m.vy=-wish(420,760);m.vx=math.copysign(wish(140,260),(h.x-m.x) if abs(m.x-h.x)>260 else m.vx or 1)
            if not 70<m.x<self.right-70:m.vx=-m.vx;m.x=clamp(m.x,71,self.right-71)
            yield 0
        m.mode='fly';m.pull=34.;m.goal=lambda:(h.x,h.y+10);m.squash.vel-=8;yield lambda:near((m.x,m.y),(h.x,h.y))<26;self.foes=[];h.squash.vel+=9;h.scale.vel+=2.2;self.spark(h.x,h.y,14,[self.c.line,'#ffffff'],190);yield .8
    def do_space(self):
        """The tether comes off. Tumble, bump into the edges, steer home on the jetpack."""
        h=self.hero;self.spark(self.gx,self.gy,8,['#ffffff','#ff8a4c'],140);self.release();h.mode='drift';a=wish(.4,1.1);h.vx=random.choice((-1,1))*210*math.cos(a);h.vy=190*math.sin(a);h.spin=random.choice((-1,1))*wish(70,120);t0=self.clock;n=0
        duration=wish(6.4,6.8)
        while self.clock-t0<duration:
            n+=1
            if n%40==0:h.stand(random.choice(('flail','drift','air','reach')))
            yield 0
        h.stand('sneak');h.turn.snap((h.turn.v+180)%360-180);h.mode='fly';h.pull=7.;h.goal=(h.x,h.y);h.turn.to=0.;yield .5;h.jet=.3;yield .2
        h.jet=1.;h.pull=14.;h.goal=lambda:(self.anchor()[0],self.anchor()[1]+self.want*.8+10);t0=self.clock
        while near((h.x,h.y),h.goal())>24 and self.clock-t0<6:self.spark(*h.spot(-3.4,5),1,['#ffb15c','#fff1b8','#c9ced8'],70);yield 0
        yield from self.perch()
    def do_berry(self):
        """A heavy berry grows, falls and turns into a flower. The vine reaches down for it."""
        h=self.hero;b=self.new('berry',*h.spot(0,8),1.,fixed=True);b.scale.snap(.1);t0=self.clock
        while (k:=(self.clock-t0)/2.6)<1:b.scale.snap(.1+1.1*smooth(k));b.x,b.y=h.spot(0,h.foot+4*b.scale.v);self.len.to=self.want*(1+.35*k);b.turn=h.tilt.v;yield 0
        h.squash.vel+=5;b.fixed=False;b.vx=wish(-90,90);self.len.to=self.want*.9;h.look.to=1;yield lambda:b.landed;yield 1.1;x=b.x;self.pocket(b,('#e8486a','#ffc2cf'));s=self.new('sprout',x,self.floor-6,1.,fixed=True);yield .8;s.gone=True;f=self.new('flower',x,self.floor-5*h.u,1.,fixed=True);self.spark(x,f.y,12,['#ff8fb5','#ffd35c','#ffffff'],150);yield .6
        a=self.anchor();self.steer=x;self.len.to=near(a,(x,self.floor-h.u*13));yield lambda:self.len.v>self.len.to-8 and abs(self.gx-x)<26;h.stand('reach');yield .3;h.stand('punch');self.steer=None;self.len.to=self.want;f.front=True
        while self.len.moving and self.len.v>self.want+3:f.x,f.y=h.spot(3.5,h.foot+1.5);f.turn=h.tilt.v+16;yield 0
        t0=self.clock
        while self.clock-t0<2.6:f.x,f.y=h.spot(3.5,h.foot+1.5);h.look.to=1;f.turn=h.tilt.v+16+8*math.sin(self.clock*3);yield 0
        self.pocket(f,('#ff8fb5','#ffd35c'));self.idle();yield .4
    def do_scoop(self):
        """The scoop hops out, dodges the pointer on the dock and jumps back into its cone."""
        from cast import Body
        h=self.hero;h.squash.vel+=4;yield .3;h.full=False;s=Body(self,self.c,self.c.limbs,h.u,'scoop',self.c.head);s.outfit=h.outfit;s.x,s.y=h.spot(0,-5);s.vx=random.choice((-1,1))*wish(90,170);s.vy=-260;s.bounce=.55;self.foes.append(s);yield lambda:s.mode=='floor';t0=self.clock
        while self.clock-t0<6.5:
            m=self.mouse;d=s.x-m[0]
            if s.mode=='floor':
                s.bounce=.42
                if abs(d)<150 and m[1]>self.floor-240:away=1 if d>0 else -1;away=-away if not 110<s.x<self.right-110 else away;s.mode='air';s.vy=-560;s.vx=away*330;s.look.to=away;self.dust(s.x,self.floor,4)
                elif random.random()<.03:s.mode='air';s.vy=-wish(240,430);s.vx=wish(-120,120)
            yield 0
        while abs(s.x-h.x)>26 and self.clock-t0<14:
            if s.mode=='floor':s.mode='air';s.bounce=0.;s.vy=-360;s.vx=clamp((h.x-s.x)*2.4,-330,330)
            yield 0
        yield lambda:s.mode=='floor';s.squash.vel+=6;yield .2;up=s.y-(h.y-h.u*9);v=math.sqrt(2*1900*max(60,up));s.mode='air';s.vy=-v;s.vx=(h.x-s.x)/(v/1900);yield lambda:s.vy>=0;yield lambda:s.y>=h.spot(0,-6)[1];self.foes=[];h.full=True;h.squash.vel+=7;self.gvy+=260;self.spark(h.x,h.y-20,12,[self.c.limbs['hand'],'#ffffff'],170);yield .7
    def do_rattle(self):
        """Drop, fall to pieces, pull yourself together."""
        yield from self.land();h=self.hero;h.squash.vel+=6;yield .06;h.hidden=True;x,y=h.x,h.y;parts=[self.new(self.c.picture('head'),x,y-11*h.u,1.,grab=True,bounce=.6)]+[self.new('bone',x+wish(-16,16),y+wish(-20,16),.9,grab=True,bounce=.5) for _ in range(6)]
        for a in parts:a.scale.snap(1);a.vx=wish(-230,230);a.vy=wish(-420,-120);a.spin=wish(-500,500)
        self.spark(x,y,16,['#f3efe2','#cfc8b4'],220);yield 1.9;skull=parts[0]
        for _ in range(3):
            if not skull.held:skull.vy=-330;skull.vx=clamp((x-skull.x)*1.2,-200,200)
            yield .5
        here=[(a.x,a.y,a.turn) for a in parts];t0=self.clock
        for a in parts:a.fixed=True
        while (k:=(self.clock-t0)/.5)<1:
            for a,(ax,ay,r) in zip(parts,here):e=smooth(k);a.x,a.y=lerp(ax,x,e),lerp(ay,y-(11*h.u if a is skull else 2*h.u),e)-70*math.sin(math.pi*e);a.turn=lerp(r,0 if a is skull else 360,e)
            yield 0
        for a in parts:a.gone=True
        h.x=x;h.hidden=False;h.squash.vel+=7;self.spark(x,y-10,14,['#ffffff','#f3efe2'],200);yield from self.joy();yield from self.finish()
    def do_scuttle(self):
        """Sideways along the dock, claws up, with a ball on the way."""
        yield from self.land();h=self.hero;h.snap=True;h.stand('cheer');side=random.choice((-1,1));ball=self.new('ball',clamp(h.x+side*240,90,self.right-90),self.floor-330,1.,grab=True,bounce=.74)
        t0=self.clock
        while self.clock-t0<6:
            self.head(ball.x,300)
            if near((h.x,h.y),(ball.x,ball.y))<h.u*12 and ball.vy>-60 and not ball.held:ball.vy=-wish(520,760);ball.vx=wish(-230,230);h.squash.vel+=4;self.spark(ball.x,ball.y+12,5,['#ffffff'],120)
            yield 0
        ball.life=.3;h.snap=False;yield from self.finish()
    # Toys of the themes. t holds do, item, with, count, colors and a few switches.
    def toy_catch(self,t):
        """Things drift down, catch them before they touch the ground."""
        yield from self.land();h=self.hero;got=0
        for _ in range(int(t.get('count',4))):
            a=self.new(t['item'],clamp(h.x+random.choice((-1,1))*wish(90,300),70,self.right-70),self.floor-wish(440,560),t.get('size',.9),flow=(0,wish(130,165)),sway=wish(26,52));slip=random.random()<.16
            while not a.landed and not a.gone:
                if h.mode=='floor':
                    self.head(a.x,360)
                    if a.y>self.floor-230 and abs(a.x-h.x)<90 and not slip:self.jump(a.x,a.y+10)
                elif near(h.hand(),(a.x,a.y))<44 or near((h.x,h.y-30),(a.x,a.y))<40:break
                yield 0
            if a.landed:h.running=False;h.look.to=0;yield .35;continue
            yield from self.fetch(a,.12);got+=1
            if t.get('wear'):self.extra={'face':dict(x=3,y=5,rows=self.art(t['item']).rows,colors=self.art(t['item']).colors)};self.checked=0
            self.pocket(a,t.get('colors') or ('#ffffff','#ffd35c'));yield lambda:h.mode=='floor'
        if got:yield from self.joy()
    def toy_rise(self,t):
        """Things float up from the dock. A line brings one or two over for a closer look."""
        h=self.hero;n=int(t.get('count',6));rows=[]
        for k in range(n):
            rows.append(self.new(t['item'],clamp(h.x+(k-n/2+.5)*120+wish(-30,30),60,self.right-60),self.floor-8,t.get('size',1.),flow=(0,-wish(90,150)),sway=wish(14,34)));yield .28
        for _ in range(2):
            a=None;t0=self.clock
            while not a and self.clock-t0<6:a=next((r for r in rows if not r.gone and h.y-40<r.y<h.y+230 and 70<abs(r.x-h.x)<420),None);yield 0
            if not a:break
            rows.remove(a);side=1 if a.x>h.x else -1;self.towards(side);h.aim((a.x,a.y));yield .16;s=self.shoot(lambda a=a:(a.x,a.y),1900);yield lambda:s.hit;s.tug=1.;self.gvx+=side*150;yield from self.fetch(a,.45,lambda:h.spot(6,-2));s.done=True;h.squash.vel+=3;self.spark(a.x,a.y,10,t.get('colors') or ['#ffffff'],120);t1=self.clock
            while self.clock-t1<.9:a.x,a.y=h.spot(6,-2);yield 0
            a.fixed=False;a.flow=(wish(-20,20),-130);self.idle();yield .5
        yield 2.2
    def toy_rocket(self,t):
        yield from self.land();h=self.hero;c=t.get('colors') or ['#ffd35c','#ffffff','#ff7d8e']
        for n in range(int(t.get('count',3))):
            side=(-1)**n;x=clamp(h.x+side*60,80,self.right-80);r=self.new(t['item'],x,self.floor-12,1.,fixed=True);h.face=side;h.stand('sneak');yield .4
            for _ in range(4):self.spark(x,self.floor-4,3,['#ffd35c','#ffffff'],90);yield .09
            yield from self.run(lambda x=x,side=side:clamp(x-side*130,60,self.right-60),380);h.face=side;h.look.to=1;r.trail=['#ffd35c','#ff9a3d','#ffffff'];v=0.;top=self.anchor()[1]+wish(120,230);go=wish(-.6,.6)
            while r.y>top:v=min(900,v+1500*self.dt);r.y-=v*self.dt;r.x+=go;r.turn=go*6;yield 0
            r.gone=True;self.firework(r.x,r.y,c);self.firework(r.x,r.y,['#ffffff',c[0]],12);h.squash.vel+=4;h.stand('cheer');yield .35
        yield 1.
    def toy_toss(self,t):
        """Throw things from the line. They burst on the dock and leave a blot that fades."""
        h=self.hero;c=t.get('colors') or ['#ffffff']
        for k in range(int(t.get('count',6))):
            side=random.choice((-1,1));x=clamp(h.x+side*wish(80,420),50,self.right-50);self.towards(side);h.joints[0].to=-60.;yield .18;h.aim((x,h.y+60));a=self.new(t['item'],*h.hand(),.75,splat=[c[k%len(c)],c[k%len(c)],'#ffffff'] if t.get('mix') else [c[k%len(c)]]);a.scale.snap(1);fall=math.sqrt(2*max(60,self.floor-a.y+18)/1900)+.14;a.vx=(x-a.x)/fall;a.vy=-140;a.spin=side*300;self.gvx-=side*90;h.squash.vel+=2;yield wish(.3,.5)
        yield 1.2;self.idle();yield .6
    def toy_shoot(self,t):
        """Targets float about, small darts go after them."""
        h=self.hero;n=int(t.get('count',4));goals=[];c=t.get('colors') or ['#ff7d9c','#ffffff'];low=t.get('low')
        if low:yield from self.land()
        for k in range(n):
            side=1 if k%2 else -1;a=self.new(t['item'],clamp(h.x+side*wish(170,400),60,self.right-60),self.floor-22 if low else h.y+wish(-20,260),t.get('size',1.),fixed=True);goals.append(a);yield .14
        for a in goals:
            side=1 if a.x>h.x else -1;self.towards(side);h.aim((a.x,a.y));yield .24;d=self.new(t.get('with','stick'),*h.hand(),.8,fixed=True);d.scale.snap(1);s=h.hand();miss=random.random()<.15;end=(a.x+(side*260 if miss else 0),a.y+(-40 if miss else 0));d.turn=math.degrees(math.atan2(end[1]-s[1],end[0]-s[0]));d.trail=t.get('trail');t0=self.clock;long=near(s,end)/1100;h.squash.vel+=2
            while (k:=(self.clock-t0)/long)<1:d.x,d.y=lerp(s[0],end[0],k),lerp(s[1],end[1],k)-26*math.sin(math.pi*k);yield 0
            d.gone=True
            if miss:yield .1;a.life=.5;continue
            self.pocket(a,c);self.firework(a.x,a.y,c,14);yield .2
        self.idle();yield .5
    def toy_stack(self,t):
        yield from self.land();h=self.hero;n=int(t.get('count',4));x=clamp(h.x+random.choice((-1,1))*120,120,self.right-120);rows=[]
        for k in range(n):a=self.new(t['item'],self.anchor()[0]+wish(-40,40),self.anchor()[1]+20,t.get('size',1.1));a.vx=wish(-220,220);a.spin=wish(-200,200);rows.append(a);yield .2
        yield 1.1;top=self.floor
        for a in rows:
            yield from self.run(lambda a=a:a.x-(14 if a.x>h.x else -14),380);h.stand('crouch');yield .1;size=a.p.h*a.u*.86;top-=size;goal=(x,top+size/2);h.stand('up');h.squash.vel-=3;b=a.turn%360;b=b-360 if b>180 else b;s=(a.x,a.y);a.fixed=True;t0=self.clock
            while (k:=(self.clock-t0)/.42)<1:e=smooth(k);a.x,a.y,a.turn=lerp(s[0],goal[0],e),lerp(s[1],goal[1],e)-120*math.sin(math.pi*e),lerp(b,0,e);yield 0
            a.x,a.y=goal;a.turn=0;self.dust(x,top+size,3);yield .08
        yield from self.joy();t0=self.clock
        while self.clock-t0<1.1:
            for k,a in enumerate(rows):a.turn=(self.clock-t0)*5*math.sin(self.clock*9);a.x=x+k*(self.clock-t0)*4*math.sin(self.clock*9)
            yield 0
        for a in rows:a.fixed=False;a.vx=wish(-190,190);a.vy=-wish(60,260);a.spin=wish(-300,300);a.life=1.9
        h.stand('flail');yield 1.5
    def toy_bounce(self,t):
        """A handful of springy things. Chase them, or join in with the pointer."""
        yield from self.land();h=self.hero;rows=[]
        for k in range(int(t.get('count',7))):a=self.new(t['item'] if k%2 or not t.get('with') else t['with'],self.anchor()[0]+wish(-30,30),self.anchor()[1]+10,t.get('size',.9),grab=True,bounce=.8,life=7.2);a.vx=wish(-380,380);a.vy=wish(-60,160);a.spin=wish(-300,300);rows.append(a);yield .13
        t0=self.clock
        while self.clock-t0<5.4:
            rows=[a for a in rows if not a.gone]
            if not rows:break
            a=min(rows,key=lambda a:abs(a.x-h.x)+(300 if a.y<self.floor-190 else 0))
            if h.mode=='floor':
                self.head(a.x,340)
                if abs(a.x-h.x)<34 and not a.held:a.vy=-wish(480,820);a.vx=wish(-260,260);h.squash.vel+=4;self.spark(a.x,a.y,5,['#ffffff'],120);h.stand('cheer')
            yield 0
        h.running=False;yield from self.joy()
    def toy_grow(self,t):
        yield from self.land();h=self.hero;side=1 if h.x<self.right/2 else -1;n=int(t.get('count',4));rows=[]
        for k in range(n):
            x=h.x+side*(54 if k else 40);yield from self.run(lambda x=x:x-side*26,300);h.face=side;h.stand('pour');yield .12
            for _ in range(7):a=h.hand();self.bits.append([a[0]+wish(-3,3),a[1],side*40,30,3.4,t.get('water','#6cc4ff'),0.,.45,900]);yield .05
            b=self.new('sprout',x,self.floor-2*h.u*.9,.9,fixed=True);yield .22;b.gone=True;kind=t['item'] if k%2 or not t.get('with') else t['with'];s=self.art(kind);f=self.new(kind,x,self.floor-s.h*h.u*.5,1.,fixed=True);rows.append(f);self.spark(x,f.y,7,t.get('colors') or ['#ffffff'],120);h.stand('stand')
        t0=self.clock;yield from self.joy(2)
        while self.clock-t0<2.4:
            for k,f in enumerate(rows):f.turn=7*math.sin(self.clock*3+k)
            yield 0
        for f in rows:f.life=.9
    def toy_ride(self,t):
        """Something comes by that can be ridden."""
        h=self.hero;side=1 if h.x<self.right/2 else -1;way=t.get('way','dock');x0=h.x-side*460;high={'sky':lambda x:h0+70*math.sin((x-x0)/260),'dock':lambda x:self.floor-13*h.u*.5-4*abs(math.sin(x/34)),'wave':lambda x:self.floor-74-16*math.sin(x/90)}[way];h0=h.y+150;v=self.new(t['item'],x0,high(x0),t.get('size',1.3),fixed=True);sea=None
        if way=='wave':
            c=t.get('colors') or ['#39b7d9','#8fe3f2']
            def water(p,s):
                for j,(deep,a) in enumerate(((0,.55),(16,.8))):
                    f=QPainterPath(QPointF(0,self.floor+4));x=0
                    while x<=self.right+20:lift=58*math.exp(-((x-v.x)/150)**2)+10+6*math.sin(x/46+s.t*4+j*2);f.lineTo(x,self.floor+2-(lift-deep*.5)*s.k.v);x+=16
                    f.lineTo(self.right+20,self.floor+4);f.closeSubpath();p.setPen(Qt.NoPen);p.setBrush(col(c[j%len(c)],a));p.drawPath(f)
            sea=Scenery(self,lambda:QRectF(0,self.floor-100,self.right,104),water)
        if h.mode!='rope':return
        self.towards(side);t0=self.clock;on=False;speed=330;foot=h.foot*h.u
        while v.x*side<(self.right+90 if side>0 else 90) and self.clock-t0<9:
            v.x+=side*speed*self.dt;v.y=high(v.x);slope=math.degrees(math.atan2(high(v.x+8)-high(v.x-8),16));v.turn=slope if side>0 else -slope
            if not on and (v.x-h.x)*side>-150 and h.mode=='rope':h.stand('air');self.release((side*200,-120))
            if h.mode in ('air','floor') and not on and (h.mode=='floor' or h.y>v.y-foot-12) and abs(v.x-h.x)<130:on=True;h.mode='held';h.turn.snap(0);h.stand('ride');h.squash.vel+=5;self.spark(v.x,v.y,10,t.get('colors') or ['#ffffff'],150)
            if on:
                h.x+=(v.x-h.x)*.3;h.y=v.y-foot-v.p.h*v.u*.3;h.face=side;h.turn.snap(slope*.6)
                if t.get('trail'):self.spark(v.x-side*30,v.y,1,t['trail'],50)
                if (v.x-h.x)*side<6 and v.x*side>(self.right-260 if side>0 else -260):break
            yield 0
        if on:h.mode='air';h.vx=-side*120;h.vy=-420;h.turn.to=0.;h.stand('cheer')
        v.fixed=False;v.flow=(side*speed,-20 if way=='sky' else 0);v.sway=0.;v.life=1.6
        if sea:yield .8;sea.k.to=0.
        yield lambda:h.mode in ('floor','rope')
    def toy_ribbon(self,t):
        """A band of colour comes out of the notch and makes a slide."""
        h=self.hero;c=t.get('colors') or ['#ff6b6b','#ffa94d','#ffd35c','#69db7c','#5fb3ff','#b197fc'];side=1 if h.x<self.right/2 else -1;a=self.anchor();end=(clamp(a[0]+side*560,120,self.right-120),self.floor-4);w=5.5 if not t.get('aurora') else 13;f=QPainterPath(QPointF(a[0],a[1]-4));f.cubicTo(QPointF(a[0]+side*20,a[1]+330),QPointF(lerp(a[0],end[0],.35),end[1]-30),QPointF(*end))
        def band(p,s):
            p.setBrush(Qt.NoBrush);long=f.length();k=smooth(s.t/.9);n=40
            for j,q in enumerate(c):
                g=QPainterPath()
                for m in range(round(n*k)+1):
                    u=f.percentAtLength(long*m/n);o=f.pointAtPercent(u);r=math.radians(-f.angleAtPercent(u));d=(j-len(c)/2)*w*.94+(9*math.sin(m*.5+s.t*2.2+j*.4) if t.get('aurora') else 0);pt=QPointF(o.x()-math.sin(r)*d*side,o.y()+math.cos(r)*d*side);g.lineTo(pt) if m else g.moveTo(pt)
                p.setPen(QPen(col(q,(.34 if t.get('aurora') else .9)*s.k.v),w*(1.5 if t.get('aurora') else 1),Qt.SolidLine,Qt.FlatCap,Qt.RoundJoin));p.drawPath(g)
        b=Scenery(self,f.boundingRect().adjusted(-60,-20,60,60),band);yield 1.;h.stand('air');self.release((side*60,-200));yield .22;h.mode='held';h.turn.snap(0);h.stand('ride');h.face=side;k=0.;v=.12
        while k<1:
            v=min(1.15,v+.66*self.dt);k=min(1,k+v*self.dt);o=f.pointAtPercent(k);r=-f.angleAtPercent(k);r=math.radians(r);lift=h.foot*h.u+len(c)*w*.45;h.x,h.y=h.x+(o.x()+math.sin(r)*lift*side-h.x)*.4,h.y+(min(self.floor-h.foot*h.u,o.y()-math.cos(r)*lift*side*(1 if side>0 else -1))-h.y)*.4;h.turn.snap(clamp(math.degrees(r) if side>0 else math.degrees(r)+180,-60,60) if side>0 else clamp((math.degrees(r)+360)%360-180,-60,60));self.spark(h.x,h.y+lift*.8,1,c,60);yield 0
        h.mode='air';h.vx=side*260;h.vy=-300;h.turn.to=0.;yield lambda:h.mode=='floor'
        if t.get('item'):
            rows=[self.new(t['item'],end[0],end[1]-30,.9,grab=True,bounce=.74,life=4.4) for _ in range(6)]
            for a in rows:a.vx=wish(-300,300);a.vy=-wish(300,700)
            t0=self.clock
            while self.clock-t0<3:self.head(min(rows,key=lambda a:abs(a.x-h.x)).x,360);yield 0
            h.running=False
        yield from self.joy();b.k.to=0.
    def toy_flip(self,t):
        """Gravity gives up for a moment."""
        yield from self.land();h=self.hero;yield .5;c=t.get('colors') or ['#ff4fd8','#39f3ff','#ffffff'];rows=[self.new(t['item'],clamp(h.x+(k-2.5)*70,40,self.right-40),self.floor-12,.9,grab=True) for k in range(6)];yield .9
        for _ in range(7):
            for _ in range(5):self.bits.append([h.x+wish(-150,150),self.floor-wish(0,170),0,0,wish(5,16),random.choice(c),0.,.09,0])
            h.x+=wish(-5,5);yield .06
        for a in rows:a.flow=(wish(-14,14),-wish(260,420));a.sway=10;a.spin=wish(-90,90)
        h.grav=-1;h.mode='air';h.vy=-120;h.stand('flail');h.turn.to=180.;top=self.anchor()[1]+self.want+20
        while h.y>top:h.vy=max(h.vy,-620);h.vx+=(self.anchor()[0]-h.x)*.02;yield 0
        h.grav=1;yield from self.perch()
    def toy_glide(self,t):
        """Down slowly under something wide, or with a stick spinning in each hand."""
        h=self.hero;h.stand('up');yield .2;self.release((random.choice((-1,1))*90,-60));spin=t.get('spin');rows=[self.new(t['item'],h.x,h.y-40,t.get('size',1.1),fixed=True,front=bool(spin)) for _ in range(2 if spin else 1)];h.slow=170.;side=1 if h.x<self.right/2 else -1;t0=self.clock
        while h.mode=='air':
            s=self.clock-t0;h.vx=side*(60+70*math.sin(s*1.9));h.stand('cheer' if spin else 'up')
            for n,a in enumerate(rows):
                if spin:a.x,a.y=h.hand(n);a.turn=self.clock*(620 if n else -620);(self.spark(a.x,a.y,1,t.get('colors') or ['#ffffff'],70) if random.random()<.5 else 0)
                else:a.x=h.x;a.y=h.y-h.u*18.5;a.turn=-h.vx*.1
            yield 0
        h.slow=0.;h.turn.snap(0)
        for a in rows:
            if not spin:a.fixed=False;a.flow=(side*40,40);a.sway=30;a.life=2.
        t0=self.clock
        while spin and self.clock-t0<2:
            h.stand('cheer' if int(self.clock*4)%2 else 'up')
            for n,a in enumerate(rows):a.x,a.y=h.hand(n);a.turn+=12
            if int((self.clock-t0)*4)!=int((self.clock-t0-.02)*4):h.squash.vel+=3.4
            yield 0
        for a in rows:a.life=min(a.life,.4) if spin else a.life
        yield .4
    def toy_pile(self,t):
        """A heap of leaves, and a dive into it."""
        h=self.hero;side=random.choice((-1,1));x=clamp(h.x+side*150,140,self.right-140);rows=[];names=[t['item'],t.get('with') or t['item']]
        for k in range(26):
            d=random.gauss(0,42);a=self.new(names[k%2],x+d+wish(-60,60),self.anchor()[1]+wish(0,120),wish(.7,1.),sway=30);a.goal=(x+d,self.floor-6-max(0,46-abs(d)*.6)*wish(.1,1));a.flow=(0,wish(300,420));rows.append(a);yield .05
        t0=self.clock
        while self.clock-t0<2.2:
            for a in rows:
                if a.flow:
                    a.x+=(a.goal[0]-a.x)*.05
                    if a.y>a.goal[1]:a.flow=None;a.fixed=True;a.y=a.goal[1];a.landed=False;a.life=20.
            yield 0
        self.towards(side);h.squash.vel+=3;yield .2;h.stand('up');fall=math.sqrt(2*max(60,self.floor-h.y)/1900);self.release((0,-160));h.vx=(x-h.x)/(fall+.2);yield lambda:h.mode=='floor';h.turn.snap(0);h.x=x
        for a in rows:a.fixed=False;a.flow=None;a.vx=(a.x-x)*wish(3,7)+wish(-90,90);a.vy=-wish(220,620);a.spin=wish(-400,400);a.sway=20;a.life=wish(2,3.2)
        yield .3
        for a in rows:a.flow=(a.vx*.25,wish(90,150))
        yield from self.joy()
    def toy_build(self,t):
        """Chip by chip, or petal by petal, something takes shape on the dock."""
        yield from self.land();h=self.hero;side=1 if h.x<self.right/2 else -1;s=self.art(t['item']);z=t.get('size',1.5);x=clamp(h.x+side*(40+s.w*h.u*z/2),90,self.right-90);flat=.42 if t.get('flat') else 1;b=self.new(t['item'],x,self.floor-s.h*h.u*z*flat/2,z,fixed=True,show=0.,flat=flat);b.scale.snap(1);h.face=side;c=t.get('colors') or ['#ffffff'];n=7
        for k in range(1,n+1):
            h.stand('wind');yield .13;h.stand('punch');h.squash.vel+=2.4;t0=self.clock;self.spark(x-side*s.w*h.u*z*.3,self.floor-s.h*h.u*z*flat*k/n,9,c,150)
            while self.clock-t0<.2:b.show=min(1,(k-1+(self.clock-t0)/.2)/n);yield 0
            if k%3==0:goal=x+(s.w*h.u*z*.5+34)*(1 if h.x<x else -1);yield from self.run(lambda:goal,340);h.face=1 if x>h.x else -1;side=h.face
        b.show=1.;self.firework(x,b.y,c,20);yield from self.joy();yield 1.6;b.life=.9;yield .5
    def toy_sparkler(self,t):
        """A sparkler in the hand, swinging on the line."""
        h=self.hero;c=t.get('colors') or ['#ffe08a','#ffb13d','#fff8df'];s=self.new(t.get('item','stick'),*h.hand(),.8,fixed=True,front=True);s.scale.snap(1);h.joints[0].to=h.joints[1].to=100.;yield .3;t0=self.clock;n=0
        while self.clock-t0<6:
            x,y=h.hand();out=1 if x>h.x else -1;s.x,s.y=x+out*6,y-6;s.turn=out*30;tip=(x+out*16,y-20);n+=1;h.joints[0].to=100+38*math.sin(self.clock*4);self.gvx+=2.4*math.sin(self.clock*3.2)
            for _ in range(2):a=wish(0,6.28);v=wish(40,210);self.bits.append([*tip,math.cos(a)*v,math.sin(a)*v-30,wish(1.6,3.6),random.choice(c),0.,wish(.25,.85),560])
            yield 0
        s.life=.2;self.idle();yield .8
    def toy_icicles(self,t):
        """They grow under the notch, then let go one after the other."""
        g=self.geometry();me=self.i.island();x0,y0=me.left()-g.x(),me.bottom()-g.y();rows=[];n=7;s=self.art(t['item'])
        for k in range(n):z=wish(.7,1.25);a=self.new(t['item'],x0+me.width()*(k+1)/(n+1),y0+s.h*self.hero.u*z*.45,z,fixed=True);rows.append(a);yield .16
        yield 1.;random.shuffle(rows)
        for a in rows:
            t0=self.clock
            while self.clock-t0<.2:a.turn=6*math.sin(self.clock*60);yield 0
            a.turn=0.;a.fixed=False;a.splat=t.get('colors') or ['#e4f5ff','#bfe3ff'];self.spark(a.x,y0,4,['#ffffff'],80);self.gvx+=wish(-120,120);yield wish(.16,.36)
        yield 1.2
    def toy_mirror(self,t):
        """A small mirror ball, and spots of light all over the place."""
        a=self.i.island();g=self.geometry();x,y=a.center().x()-g.x(),a.bottom()-g.y();b=self.new(t['item'],x,y,1.3,fixed=True);c=t.get('colors') or ['#ffd35c','#ff7d8e','#6fb6ff','#ffffff'];h=self.hero;t0=self.clock;deep=130
        line=Scenery(self,lambda:QRectF(x-6,y-6,12,deep+20),lambda p,s:(p.setPen(QPen(col('#c9ced8',s.k.v),1.4)),p.drawLine(QPointF(x,y-4),QPointF(b.x,b.y))))
        while (s:=self.clock-t0)<8:
            b.y=y+deep*(smooth(s/1.1)-smooth((s-7)/.9));b.turn=4*math.sin(s*2);self.marks=[[x+math.cos(q:=s*.8+j*.52)*(150+j%5*95),y+150+math.sin(q*1.3+j)*(90+j%4*60),9+3*math.sin(s*3+j),c[j%len(c)],.2,.9] for j in range(24)] if .9<s<7 else []
            if int(s*4)!=int((s-.02)*4):h.squash.vel+=3;self.gvx+=80*(-1)**int(s*2)
            if h.kind=='climber' or h.kind=='crab':h.joints[0].to=150+30*math.sin(s*8);h.joints[2].to=-150+30*math.sin(s*8)
            yield 0
        b.gone=True;line.k.to=0.;self.marks=[];self.idle();yield .3
    def toy_unroll(self,t):
        """A ball of yarn rolls off and leaves its thread behind."""
        h=self.hero;a=self.anchor();side=1 if h.x<self.right/2 else -1;c=(t.get('colors') or ['#ff8fab'])[0];b=self.new(t['item'],a[0]-side*30,a[1]+10,1.2,bounce=.6);b.vx=side*90;pts=[(b.x,a[1])]
        def thread(p,s):
            f=QPainterPath(QPointF(*pts[0]))
            for u,v in zip(pts[1:],pts[2:]):f.quadTo(QPointF(*u),QPointF((u[0]+v[0])/2,(u[1]+v[1])/2))
            for q,w in ((col('#0b1020',.2*s.k.v),4),(col(c,s.k.v),2.4)):p.setBrush(Qt.NoBrush);p.setPen(QPen(q,w,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.drawPath(f)
        line=Scenery(self,lambda:QRectF(min(u[0] for u in pts)-12,a[1]-12,max(u[0] for u in pts)-min(u[0] for u in pts)+24,self.floor-a[1]+24),thread);jumped=False;t0=self.clock
        while self.clock-t0<5.5 and 60<b.x<self.right-60:
            if near(pts[-1],(b.x,b.y))>14:pts.append((b.x,b.y+(8 if b.y>self.floor-40 else 0)))
            if b.y>self.floor-60:b.vx+=(side*310-b.vx)*.05
            b.turn+=b.vx*.07
            if not jumped and self.clock-t0>1:jumped=True;h.stand('air');self.release((side*200,-60))
            if jumped and h.mode=='floor':h.turn.v>180 and h.turn.snap(0);self.head(b.x-side*40,330)
            yield 0
        yield lambda:h.mode in ('floor','rope')
        if h.mode=='floor':h.turn.snap(0);self.jump(b.x,h.y-60);yield lambda:h.mode=='floor'
        b.vx=side*700;b.vy=-260;self.spark(b.x,b.y,12,[c,'#ffffff'],170);b.life=1.;yield from self.joy(2);line.k.to=0.;yield .4
    def toy_lights(self,t):
        """A tangled string. Every tug frees a bit more of it."""
        from cast import Chain
        h=self.hero;c=t.get('colors') or ['#ff5d5d','#ffc94d','#4fd69c','#6fb6ff'];me=self.i.island();g=self.geometry();a=(me.left()-g.x()+me.width()*.16,me.bottom()-g.y()-3);r=Chain(a,(a[0]+30,a[1]+120),330,'cord','#3f5a4c');lit=[0.];beads=t.get('beads')
        def bulbs(p,s):
            f=r.path();p.setBrush(Qt.NoBrush);p.setOpacity(s.k.v);p.setPen(QPen(col(c[0] if beads else '#2f5443'),2.2 if beads else 1.8));p.drawPath(f);p.setPen(Qt.NoPen);n=16
            for j in range(1,n):
                o=f.pointAtPercent(j/n);q=c[j%len(c)];on=j/n<lit[0] and (beads or (j*7+int(s.t*3))%4)
                if on and not beads:p.setBrush(col(q,.28));p.drawEllipse(o,11,11)
                p.setBrush(col(q if on else mix(q,'#22252b',.6)));p.drawEllipse(o,4.4,4.4 if beads else 5.6)
                if on:p.setBrush(col('#ffffff',.7));p.drawEllipse(QPointF(o.x()-1.3,o.y()-1.6),1.2,1.2)
        s=Scenery(self,lambda:r.rect().adjusted(-14,-14,14,14),bulbs);old=s.step;s.step=lambda dt:(old(dt),r.step(dt,a,h.hand()))
        yield 1.1
        for k in range(3):self.towards(-1);h.joints[0].to=h.joints[1].to=60.;yield .16;self.gvx+=260;h.squash.vel+=3;r.length-=34;lit[0]=(k+1)/3;self.spark(*r.p[len(r.p)//2],7,c,130);yield .55
        t0=self.clock
        while self.clock-t0<4.5:self.gvx+=2.*math.sin(self.clock*2.6);yield 0
        s.k.to=0.;self.idle();yield .6
    def toy_steps(self,t):
        """Bounce down over the window tops, from one glowing step to the next."""
        h=self.hero;c=t.get('colors') or ['#39f3ff','#ff4fd8','#ffe14d'];side=1 if h.x<self.right/2 else -1;tops=self.h.tops(self);rows=[];x,y=h.x,h.y+110
        while y<self.floor-110 and len(rows)<5:
            x=clamp(x+side*wish(120,210),90,self.right-90);near_=min((w[1] for w in tops if w[0]<x<w[0]+w[2] and abs(w[1]-y)<90),default=y);rows.append([x,max(near_,y-60),0.]);y=rows[-1][1]+wish(120,170);side=-side if random.random()<.35 else side
        gems=[self.new(t['item'],x,y-34,.8,fixed=True) for x,y,_ in rows]
        def neon(p,s):
            p.setPen(Qt.NoPen)
            for n,(x,y,hit) in enumerate(rows):
                q=c[n%len(c)];w=46*s.k.v;dip=7*math.sin(min(1,hit)*math.pi);p.fillRect(QRectF(x-w,y+dip-3,2*w,12),col(q,.16));p.fillRect(QRectF(x-w,y+dip,2*w,6),col(q,.95))
                for m in range(-3,4):p.fillRect(QRectF(x+m*13*s.k.v-1,y+dip,2,6),col('#0b0d14',.55))
        b=Scenery(self,lambda:QRectF(min(r[0] for r in rows)-60,min(r[1] for r in rows)-20,max(r[0] for r in rows)-min(r[0] for r in rows)+120,max(r[1] for r in rows)-min(r[1] for r in rows)+60) if rows else QRectF(),neon);yield .9
        if rows:h.stand('air');self.release((clamp((rows[0][0]-h.x)*1.6,-420,420),-180))
        for n,r in enumerate(rows):
            while h.y<r[1]-h.foot*h.u or h.vy<0:
                h.vx+=((r[0]-h.x)*3.2-h.vx)*.12
                if h.mode!='air':break
                yield 0
            r[2]=.01;h.y=r[1]-h.foot*h.u;h.mode='air';h.squash.vel+=7;self.pocket(gems[n],c);self.firework(r[0],r[1],c,9);to=rows[n+1] if n+1<len(rows) else [h.x,self.floor,0];h.vy=-430;h.vx=clamp((to[0]-h.x)*1.5,-420,420);h.stand('cheer');t0=self.clock
            while self.clock-t0<.16:r[2]=min(1,(self.clock-t0)/.16);yield 0
        yield lambda:h.mode in ('floor','rope');b.k.to=0.
        if h.mode=='floor':h.turn.snap(0);yield from self.joy()
    def toy_fish(self,t):
        """A pond on the dock and a bit of fishing. Everybody goes back in."""
        h=self.hero;x=clamp(h.x,220,self.right-220);w,d=170,64;c=t.get('colors') or ['#2f8fd0','#7fd0f2']
        def pond(p,s):
            e=s.k.v;f=QPainterPath(QPointF(x-w,self.floor+3));n=24
            for j in range(n+1):f.lineTo(x-w+2*w*j/n,self.floor+3-(d+3*math.sin(j*.9+s.t*3))*e*min(1,min(j,n-j)/2.+.3))
            f.lineTo(x+w,self.floor+3);f.closeSubpath();g=QLinearGradient(0,self.floor-d,0,self.floor);g.setColorAt(0,col(c[-1],.62));g.setColorAt(1,col(c[0],.8));p.setPen(Qt.NoPen);p.setBrush(QBrush(g));p.drawPath(f)
        pool=Scenery(self,QRectF(x-w-10,self.floor-d-16,2*w+20,d+22),pond);fish=[self.new(t['item'],x+wish(-100,100),self.floor-30,.9,fixed=True) for _ in range(4)];free=set(fish)
        def swim():
            for k,a in enumerate(fish):
                if a in free:a.x=x+(w-40)*math.sin(self.clock*(.7+k*.13)+k*2);a.y=self.floor-16-k*9+3*math.sin(self.clock*2+k);a.turn=0
        t0=self.clock;self.steer=x;self.len.to=near(self.anchor(),(x,self.floor-d-h.u*26))
        while self.clock-t0<1.6:swim();yield 0
        for _ in range(3):
            a=min(free,key=lambda a:abs(a.x-h.x));h.aim((a.x,a.y));s=self.shoot(lambda a=a:(a.x,a.y),900)
            while not s.hit:swim();yield 0
            free.discard(a);self.spark(a.x,self.floor-d,12,['#ffffff',c[-1]],190);b=(a.x,a.y);t1=self.clock
            while (k:=(self.clock-t1)/.5)<1:q=h.hand();e=smooth(k);a.x,a.y=lerp(b[0],q[0],e),lerp(b[1],q[1]+16,e)-40*math.sin(math.pi*e);a.turn=30*math.sin(self.clock*30);swim();yield 0
            s.done=True;h.squash.vel+=3;t1=self.clock
            while self.clock-t1<.8:q=h.hand();a.x,a.y=q[0],q[1]+16;a.turn=24*math.sin(self.clock*22);swim();yield 0
            a.fixed=False;a.vx=wish(-60,60);a.vy=-60
            while a.y<self.floor-d*.5 and not a.landed:swim();yield 0
            self.spark(a.x,self.floor-d,14,['#ffffff',c[-1]],210);a.fixed=True;free.add(a)
        self.steer=None;self.len.to=self.want;pool.k.to=0.
        for a in fish:a.life=.4
        self.idle();yield 1.
    def toy_feast(self,t):
        """Something smells good on the dock."""
        h=self.hero;side=random.choice((-1,1));x=clamp(h.x+side*200,110,self.right-110);s=self.art(t['item']);z=t.get('size',1.4);b=self.new(t['item'],x,self.floor-s.h*h.u*z/2,z,fixed=True);t0=self.clock;self.towards(side)
        while self.clock-t0<1.6:(self.bits.append([x+wish(-14,14),b.y-14,wish(-8,8),-46,wish(3,5),'#ffffff',0.,1.1,-12]) if random.random()<.12 else 0);yield 0
        yield from self.land((side*80,-60));h.stand('sneak');yield from self.run(lambda:x-side*(s.w*h.u*z/2+22),120);h.face=side;h.look.to=-1.4;yield .6;h.look.to=1
        for n in range(1,6):h.stand('punch');yield .12;b.bite=n/5 if side<0 else 0.;b.eaten=n/5;h.squash.vel+=2.6;self.spark(x-side*s.w*h.u*z*(.5-n/5),b.y,6,t.get('colors') or ['#e0a15c','#ffffff'],110);h.stand('sneak');yield .34
        b.gone=True;yield from self.joy()
    def toy_mug(self,t):
        """One bounce on the dock, then straight into the mug."""
        yield from self.land();h=self.hero;side=1 if h.x<self.right/2 else -1;x=clamp(h.x+side*170,110,self.right-110);s=self.art(t['with']);z=1.6;m=self.new(t['with'],x,self.floor-s.h*h.u*z/2,z,fixed=True,front=True);h.face=side;yield .5
        for _ in range(int(t.get('count',5))):
            a=self.new(t['item'],x-side*wish(150,240),self.floor-420,.9);a.vy=200;yield lambda a=a:a.y>self.floor-30;a.y=self.floor-12;a.landed=False;up=720;a.vy=-up;fall=(up+math.sqrt(max(0,up*up-2*1900*(s.h*h.u*z))))/1900;a.vx=(x-a.x)/fall;a.spin=side*260;h.squash.vel+=2.4;h.look.to=1;yield fall-.02;a.gone=True;m.scale.vel+=2.4;self.spark(x,self.floor-s.h*h.u*z,9,t.get('colors') or ['#ffffff','#b9825a'],150);yield .12
        yield from self.joy();m.life=.4
    def toy_juggle(self,t):
        yield from self.land();h=self.hero;rows=[self.new(t['item'] if k%2 or not t.get('with') else t['with'],h.x,h.y-40,.85,fixed=True,front=True) for k in range(3)];t0=self.clock
        while (s:=self.clock-t0)<5.5:
            for k,a in enumerate(rows):
                q=(s/1.15+k/3)%1
                if q<.72:e=q/.72;a.x=h.x+lerp(-26,26,e);a.y=h.y-18-118*4*e*(1-e)
                else:e=(q-.72)/.28;a.x=h.x+lerp(26,-26,e);a.y=h.y-18+8*math.sin(math.pi*e)
                a.turn=s*200+k*60
            h.joints[0].to=90+36*math.sin(s*11);h.joints[1].to=110;h.joints[2].to=-90-36*math.sin(s*11);h.joints[3].to=-110;yield 0
        for a in rows:yield from self.fetch(a,.2,lambda:h.spot(0,-12));self.pocket(a,t.get('colors') or ('#ffffff','#ffd35c'));h.squash.vel+=3;yield .12
        yield from self.joy()
    def toy_swarm(self,t):
        """Light things drift over the whole screen. A poke sends them spinning."""
        h=self.hero;way=t.get('way','down');rows=[]
        for k in range(int(t.get('count',14))):
            if way=='across':x,y,f=(-30,wish(120,self.floor-200),(wish(120,210),wish(-14,34)))
            else:x=clamp(h.x+wish(-560,560),40,self.right-40);y,f=(self.floor-10,(0,-wish(80,150))) if way=='up' else (self.anchor()[1]+wish(10,60),(0,wish(70,130)))
            rows.append(self.new(t['item'] if k%2 or not t.get('with') else t['with'],x,y,t.get('size',.9)*wish(.8,1.2),flow=f,sway=wish(16,50),spin=wish(-40,40) if t.get('spin') else 0.,grab=True));yield .16
        t0=self.clock
        while self.clock-t0<7:
            for a in rows:
                d=near((a.x,a.y),(h.x,h.y))
                if d<150 and a.flow and not getattr(a,'poked',False):a.poked=True;side=1 if a.x>h.x else -1;self.towards(side);h.aim((a.x,a.y));h.squash.vel+=2.4;self.gvx+=side*110;self.spark(a.x,a.y,6,t.get('colors') or ['#ffffff'],110);a.flow=(a.flow[0]+side*60,a.flow[1]-30);yield .3;break
            m=self.mouse
            for a in rows:
                if a.flow and near((a.x,a.y),m)<60:a.x+=(a.x-m[0])*.06;a.y+=(a.y-m[1])*.06
            yield 0
        for a in rows:a.life=min(a.life,1.)
        self.idle();yield .6
    def toy_dance(self,t):
        """Eight beats on the dock."""
        yield from self.land();h=self.hero;c=t.get('colors') or ['#ff7d8e','#ffd35c','#6fb6ff','#5fdcb0'];held=[self.new(t['item'],*h.hand(n),.8,fixed=True,front=True) for n in (0,1)] if t.get('item') else [];n=int(t.get('count',10));t0=self.clock;beat=-1
        while (s:=self.clock-t0)<n*.3:
            if int(s/.3)!=beat:beat=int(s/.3);h.squash.vel+=4.4;h.face=1 if beat//2%2 else -1;h.stand(('cheer','up','punch','cheer')[beat%4]);h.vx=h.face*170;self.firework(h.x,h.y-40,c,7)
            for k,a in enumerate(held):a.x,a.y=h.hand(k);a.turn=40*math.sin(self.clock*16+k*2)
            yield 0
        for a in held:a.life=.2
        yield from self.joy(2)
