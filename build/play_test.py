"""Playing with a companion: every effect ends, repaints what it draws and reacts to the pointer, the ball can be
thrown and comes back, a stroke gives hearts, and every kind of companion returns to its place."""
import math,os,random,sys
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from PySide6.QtCore import QEvent,QPointF,Qt
from PySide6.QtGui import QColor,QImage,QMouseEvent,QPainter
from cast import Stage
from film import Film,finish
import armour,screen_play
from screen_play import KINDS,PLAY,Stroke
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,'' if ok else more,flush=True);bad.append(text) if not ok else None
f=Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
W,H=960,540
# The shows with a stand-in that has a hand but no body.
class Hand:
    scale=.68;glow='#ffffff';start=(480.,120.);at=start
    def take(self,pose,t,dt):self.at=pose.x+40*pose.side,pose.y-20;self.pose=pose
    def hand(self):return self.at
def show(key,seed=4,screens=None):return KINDS[key](W,H,seed,Hand(),screens)
# A second display on the left, with the Dock below it: its floor is higher.
LEFT=(-960.,0.,960.,480.);BOTH=[(0.,0.,960.,538.),LEFT]
within=lambda p,q,m=0:q[0]-m<=p[0]<=q[0]+q[2]+m and q[1]-m<=p[1]<=q[1]+q[3]+m
def image(show):
    a=QImage(W,H,QImage.Format_RGB32);a.fill(QColor('#7a8494'))
    with QPainter(a) as p:p.setRenderHint(QPainter.Antialiasing);show.paint(p);show.front(p)
    return a
def grey(a):a=a.convertToFormat(QImage.Format_Grayscale8);return bytes(a.constBits())
blank=grey(image(type('Nothing',(),{'paint':lambda self,p:None,'front':lambda self,p:None})()))
off=lambda a,b:0 if a==b else max(abs(x-y) for x,y in zip(a,b))
still=lambda t:(-500.,-500.)
circle=lambda t:(W/2+260*math.cos(t*2),H/2+150*math.sin(t*3))
for key in KINDS:
    for seed in (1,2,3):
        z=show(key,seed);outside=drawn=0
        for n in range(int(z.life*30)):
            z.step(1/30,circle(n/30))
            if n%15:continue
            now=grey(image(z));drawn+=now!=blank
            if now!=blank:
                a=image(z)
                with QPainter(a) as p:p.setClipRegion(z.region());p.fillRect(a.rect(),QColor('#7a8494'))
                outside=max(outside,off(grey(a),blank))
        check(f'{key} {seed} is visible',drawn>12,drawn);check(f'{key} {seed} reports everything it paints',outside<=2,outside)
        last=off(grey(image(z)),blank);check(f'{key} {seed} fades out completely',last<14,last)
def play(key,where,seed=4):
    z=show(key,seed)
    for n in range(int(z.life*60)-60):z.step(1/60,where(n/60))
    return z
z=play('bubbles',still);check('the beam pops every bubble',z.count==len(z.rows)==len(z.shots),(z.count,len(z.rows),len(z.shots)))
z=play('bubbles',circle);check('bubbles pop at the pointer too',len(z.rows)==z.count>len(z.shots)+3,(z.count,len(z.shots)))
check('bubbles appear all over the display',all(sum(a<b['spot'][0]<a+W/3 and c<b['spot'][1]<c+H/2 for b in z.rows)>1 for a in (0,W/3,W*2/3) for c in (0,H/2)))
# The complete picture stays on the host even when the pointer is on a neighbour.
for key in KINDS:
    z=show(key,3,BOTH);been=[0,0];thrown=[0,0];crossed=both=0;last=None
    while z.t<z.life:
        z.step(1/60,still(0))
        for i,q in enumerate(BOTH):
            been[i]+=within((z.actor.pose.x,z.actor.pose.y),q)
            thrown[i]+=any(within((r.center().x(),r.center().y()),q) for r in z.rects())
        now=z.actor.pose.x<0;crossed+=last is not None and now!=last;last=now
        if key=='bubbles' and z.READY<z.t<z.sweep:both+=min(sum(b['popped'] is None and b['born']<z.t and within(b['spot'],q) for b in z.rows) for q in BOTH)>1
    if key=='stars':
        v=z.picture
        check('all stars and dust stay together',z.screens==BOTH[:1] and all(v.sent) and
              all(within(p,BOTH[0],-5) for p in [*v.points,*v.sent,*v.dust]) and not crossed and not thrown[1],(been,thrown))
        check('the picture fades away',off(grey(image(z)),blank)<14)
        continue
    check(f'{key} visits both displays',min(been)>240 and sum(been)>.9*z.life*60-90,(been,z.life))
    check(f'{key} fills both displays',min(thrown)>240,thrown)
    check(f'{key} goes to and fro between them',crossed>=2,crossed)
    if key=='bubbles':
        check('there are bubbles on both displays all the time',both>.95*60*(z.sweep-z.READY)-5,both)
        check('bubbles appear on both and all are popped',min(sum(within(b['spot'],q) for b in z.rows) for q in BOTH)>14 and z.count==len(z.rows),(z.count,len(z.rows)))
    check(f'{key} fades out on both displays',off(grey(image(z)),blank)<14)
a,b=show('planes'),show('planes');close=[1e9,1e9]
while b.rows[3]['sent'] is None:a.step(1/60,still(0));b.step(1/60,still(0))
row=b.rows[3];spot=b.course(row,row['born']+row['long']*.75)
for n in range(300):
    a.step(1/60,spot);b.step(1/60,still(0))
    for i,z in enumerate((a,b)):q=z.rows[3];close[i]=min(close[i],math.dist([u+v for u,v in zip(z.course(q,z.t),q['dodge'])],spot))
check('planes swerve around the pointer',close[1]<12 and close[0]>close[1]+12,close)
r=show('ribbon')
for n in range(120):r.step(1/60,(200+n*3,300))
check('the ribbon follows the pointer',math.dist(r.tip,(200+119*3,300))<130,r.tip)
check('the same seed plays the same show',grey(image(play('stars',still,7)))==grey(image(play('stars',still,7))))
s=Stroke();hits=[s.move(100+30*math.sin(n*.5),True,n/30) for n in range(60)];check('a stroke is noticed once',sum(hits)==1,sum(hits))
s=Stroke();check('passing over is not a stroke',not any(s.move(n*4.,True,n/30) for n in range(60)))
# With companions of every kind.
def stage(look,two=False):
    s=Stage(f.h,f.i,look);s.resize(W,H);s.left,s.right,s.floor=0,W,H-2;s.anchor=lambda:(480.,31.);s.gx,s.gy=480.,31+s.want;s.len.snap(s.want);s.join();s.hang();s.next=1e9;s.pointer=lambda:circle(s.clock)
    if two:
        s.displays=lambda:[(s.i,BOTH[0]),('left',LEFT)];s.shares=lambda i:True;s.dock=lambda i:(-420.,31.)
    for _ in range(30):s.advance(1/60)
    return s
def settled(s):return s.hero.mode=='rope' and not s.performing and not s.things and s.spectacle is None and math.dist((s.gx,s.gy),(480,31+s.want))<45

# Let a player take one of the final targets on the second display. No new
# ordinary shots should be needed, and a scheduled hit must never score twice.
def finale(key):
    random.seed(40)
    s=stage(f.h.packs.cast[key],True)
    s.pointer=lambda:still(0)
    assert s.perform('bubbles')
    s.advance(1/30)
    game=s.spectacle
    while s.spectacle and game.t<game.sweep+.25:s.advance(1/30)
    shots=len(game.shots)
    target=next(b for b in game.last if b['screen']==LEFT)
    s.pointer=lambda:game.place(target)[:2]
    s.advance(1/30)
    taken=game.t
    s.pointer=lambda:still(0)
    while s.spectacle and game.t<game.sweep+1.8:s.advance(1/30)
    region=game.region()
    check(f'{key}: finale paints across both displays',all(region.contains(QPointF(x+w/2,y+h/2).toPoint()) for x,y,w,h in BOTH))
    check(f'{key}: drawing the finale twice gives the same picture',grey(image(game))==grey(image(game))!=blank)
    for _ in range(30*12):
        if not s.performing:break
        s.advance(1/30)
    check(f'{key}: the pointer wins the race',target['popped']==taken)
    check(f'{key}: the final wave needs no beam',shots==len(game.shots)>0 and not game.power)
    check(f'{key}: every target scores once',game.count==len(game.rows) and all(b['popped'] for b in game.rows))
    check(f'{key}: the last effect fades and the companion returns',settled(s) and grey(image(game))==blank)
    s.deleteLater()
    return type(game)

heroes=('iron-man','batman','spider-man-stark','doctor-doom','scarlet-witch','doctor-strange','superman','thanos')
check('each superhero has a different finale',len(set(map(finale,heroes)))==len(heroes))

kinds={}
for k,look in f.h.packs.cast.items():
    # Web and gauntlet games each have their own performer.
    special=k if k in ('spider-man-stark','thanos','doctor-doom','scarlet-witch','doctor-strange','superman','thor') else None
    kinds.setdefault((look.body,bool(look.upright),len(look.clips)>0,bool(armour.layers(look)),special),look)

def position(s):
    h=s.hero
    return (h.x,h.y) if h.armour or s.c.id in ('spider-man-stark','thanos','doctor-doom','scarlet-witch','doctor-strange','superman','thor') else (s.gx,s.gy)
for look in kinds.values():
    for key in PLAY:
        random.seed(6);s=stage(look);start=s.perform(key);t=0;ball=None;throws=caught=loose=flown=0;low=0;was=False
        if key=='fetch':s.pointer=lambda:(520.,300.)
        while s.performing and t<75:
            if key=='fetch':
                ball=ball or next((a for a in s.things if a.grab),None)
                offered=ball and ball.fixed and (math.dist((ball.x,ball.y),s.pointer()) if s.hero.mode=='show' else abs(ball.x-520))<130
                if ball and throws<2 and not ball.held and (offered if throws else ball.landed and t>2.5):
                    # Pick it up and throw it, as the mouse does.
                    ball.held=True;s.grab=ball;ball.y-=160;ball.vx,ball.vy=(420 if throws else -420),-260
                    for _ in range(6):s.advance(1/60)
                    ball.held=False;s.grab=None;throws+=1;was=False
                if ball and throws and not ball.gone:
                    # Once caught it stays in the hand.
                    if ball.fixed and not was:caught+=1;flown+=s.hero.mode=='show'
                    loose+=was and not ball.fixed;was=ball.fixed
            s.advance(1/60);t+=1/60
            assert math.isfinite(s.hero.x+s.hero.y),(look.id,key)
        for _ in range(150):s.advance(1/60)
        check(f'{look.id}: {PLAY[key]} ends at its place',bool(start) and settled(s),(start,round(t,1),s.hero.mode,s.performing,len(s.things),(round(s.gx),round(s.gy),s.want)))
        if key=='fetch':
            check(f'{look.id}: the ball is brought back, and never thrown',throws==caught==2 and not loose,(throws,caught,loose))
            if s.hovers:check('he flies to catch it',flown>=1,flown)
        s.deleteLater()
# The companion does all of it: it leaves the notch, everything starts at its hand, it never jumps, and each frame
# repaints exactly what changed.
class Screen:
    """Keeps what is on the screen and repaints only the area a frame asks for, as Qt does."""
    def __init__(self,s):s.redraw();self.s=s;self.old=s.dirty;self.image=self.fresh()
    def fresh(self):
        a=QImage(W,H,QImage.Format_RGB32);a.fill(QColor('#808080'))
        with QPainter(a) as p:self.s.paint(p)
        return a
    def frame(self):
        self.s.redraw();area=self.s.dirty.united(self.old);self.old=self.s.dirty
        with QPainter(self.image) as p:p.setClipRegion(area);p.fillRect(self.image.rect(),QColor('#808080'));self.s.paint(p)
    def wrong(self):return off(grey(self.fresh()),grey(self.image))
def starts(key,z):
    """Where everything the companion throws or shoots left its hand."""
    if key=='bubbles':return [a for a,_ in z.shots]
    if key=='planes':return [q['sent'] for q in z.rows]
    return z.picture.sent if key=='stars' else []
for look in kinds.values():
    for key in KINDS:
        random.seed(8);s=stage(look);h=s.hero;s.perform(key);screen=Screen(s);home=before=position(s);far=jump=worst=wide=late=high=0;sent=set();n=0;count=None
        compare=look.id in ('iron-man','moko','spider-man-stark','thanos','doctor-doom','scarlet-witch','doctor-strange','superman','thor')
        while s.performing and n<60*40:
            s.advance(1/60);n+=1;z=s.spectacle;jump=max(jump,math.dist(before,position(s)));before=position(s);far=max(far,math.dist(home,before));high=min(high,h.y)
            assert not h.hidden and h.scale.v>.5,(look.id,key)
            if z:
                hand=z.hand;wide=max(wide,math.dist(hand,h.hand()) if not h.armour else min(math.dist(hand,s.suit_scene.world(s.suit_scene.hand(k))) for k in (-1,1)) if abs(z.actor.side)>.95 else 0)
                if look.id in ('superman','thor') and key=='bubbles':hand=z.beam_origin()
                rows=starts(key,z)
                for i,at in enumerate(rows):
                    if at and i not in sent:sent.add(i);late=max(late,math.dist(at,hand)-24*z.k)
                count=len(rows)
                if key=='stars' and any(a+.1<z.t<b for a,b in z.picture.draws):far=max(far,far if math.dist(hand,z.picture.pen(z.t))<150 else 1e9)
            if compare:
                screen.frame()
                if n%20==0:worst=max(worst,screen.wrong())
        origin='axe' if look.id=='thor' and key=='bubbles' else 'eyes' if look.id=='superman' and key=='bubbles' else 'hand'
        check(f'{look.id}: {key} is performed away from the notch',100<far<1e9,round(far));check(f'{look.id}: {key} starts at the {origin}',wide<4 and late<14 and len(sent)==count,(round(wide,1),round(late,1),len(sent),count))
        check(f'{look.id}: {key} moves without jumps',jump<34 and high>=0,(round(jump,1),high))
        if compare:check(f'{look.id}: {key} repaints what it paints',worst<=5,worst)  # a clip alone changes some pixels by up to 4
        s.deleteLater()
# Check every character-specific show with a second display and a pointer on it.
for look in kinds.values():
    for key in PLAY:
        random.seed(5);s=stage(look,True);h=s.hero;s.pointer=lambda:(-500.,900.);s.perform(key);ball=None;there=t=jump=0;before=position(s);below=0;dropped=False
        airborne=look.id in ('spider-man-stark','thanos','doctor-doom','scarlet-witch','doctor-strange','superman','thor')
        while s.performing and t<110:
            if key=='fetch':
                ball=ball or next((a for a in s.things if a.grab),None)
                if ball and (h.mode=='floor' or airborne) and ball.landed and not dropped and not ball.held and not ball.fixed and t>2.5:
                    # Carried over to the other display and dropped there.
                    dropped=True
                    ball.held=True;s.grab=ball;ball.x,ball.y=-600,200;ball.vx=ball.vy=0.
                    for _ in range(6):s.advance(1/60)
                    ball.held=False;s.grab=None
                if h.mode=='floor' and -900<h.x<-60:below=max(below,h.y+h.foot*h.u*h.scale.v-480)
            s.advance(1/60);t+=1/60;there+=h.x<-100;jump=max(jump,math.dist(before,position(s)));before=position(s)
        for _ in range(150):s.advance(1/60)
        if key=='stars':check(f'{look.id}: draws on the home display only',there==0,there)
        else:check(f'{look.id}: {PLAY[key]} uses the other display',there>90,there)
        check(f'{look.id}: {PLAY[key]} ends at its own notch',settled(s) and s.pivot is None and (s.left,s.right)==(0,W) and s.ground(-500)==H-2,(round(t),h.mode,s.gx,s.gy,s.pivot))
        # A fall and the reeling in after it are physics, and as fast as on one display.
        if key=='fetch' and not airborne:check(f'{look.id}: {PLAY[key]} stands on the floor of that display',below<34,below)
        else:check(f'{look.id}: {PLAY[key]} crosses without jumps',jump<48,round(jump))
        s.deleteLater()
# Iron Man and a throw: it gets its time, and he moves without a jolt from the throw to his place. Only the landing hits the floor.
import suit_ball
for name,throw in (('short',(-300,-500)),('far',(-1300,-900)),('high',(500,-1300))):
    for trick in suit_ball.TRICKS:
        random.seed(3);s=stage(f.h.packs.cast['iron-man'],True);h=s.hero;s.pointer=lambda:(600.,300.);tricks=suit_ball.TRICKS;suit_ball.TRICKS={trick:tricks[trick]};s.perform('fetch');rows=[];ball=None;thrown=caught=None;n=0
        while s.performing and n<6000:
            s.advance(1/100);n+=1;ball=ball or next((a for a in s.things if a.grab),None)
            if thrown is None and ball and ball.landed and n>250:
                ball.held=True;s.grab=ball;ball.x,ball.y=600.,250.
                for _ in range(6):s.advance(1/100)
                ball.held=False;s.grab=None;ball.vx,ball.vy=throw;thrown=s.clock
            if thrown and caught is None and ball.fixed:caught=s.clock-thrown
            rows.append((h.mode,h.x,h.y,h.turn.v))
        suit_ball.TRICKS=tricks
        turn=lambda a,b:abs((b-a+180)%360-180)*100
        fly=[(a,b,c) for a,b,c in zip(rows,rows[1:],rows[2:]) if a[0]==b[0]==c[0]=='show']
        jolt=max(math.dist((2*b[1]-a[1],2*b[2]-a[2]),c[1:3])*100 for a,b,c in fly);spin=max(turn(b[3],c[3]) for a,b,c in fly)
        check(f'a {name} throw is watched first, then caught ({trick})',caught and 1.2<caught<6,caught)
        check(f'he flies smoothly after a {name} throw ({trick})',jolt<(350 if trick=='landing' else 150) and spin<1100,(round(jolt),round(spin)));s.deleteLater()
# On foot he gathers speed, stops and turns round without a jolt: nothing drawn changes its speed at once.
s=stage(f.h.packs.cast['iron-man']);h=s.hero;walk=h.armour.walk
def there_and_back():
    yield from s.land();yield .3
    for x in (850,250,600):yield from s.run(lambda:x,340)
    yield .5
    over.append(1)
over=[];s.script=there_and_back();rows=[]
for _ in range(1800):
    s.advance(1/100)
    if over:break
    if h.mode!='floor':continue
    hip,lean,xl,ul,rl,xr,ur,rr,al,ar,bl,br=walk.pose();k=h.u*armour.UNIT
    # In display pixels and degrees. A mirrored picture shows the other limb in the same place.
    if h.face<0:lean,xl,ul,rl,xr,ur,rr,al,ar,bl,br=-lean,-xr,ur,-rr,-xl,ul,-rl,-ar,-al,-br,-bl
    rows.append((h.vx,(h.x+k*xl,k*ul,h.x+k*xr,k*ur,k*hip),(lean,al,ar,bl,br)))
kick=lambda i:max(abs(c[i][n]-2*b[i][n]+a[i][n]) for a,b,c in zip(rows,rows[1:],rows[2:]) for n in range(5))
check('he runs, and to both sides',max(r[0] for r in rows)>150 and min(r[0] for r in rows)<-150)
check('his pace changes gradually',max(abs(b[0]-a[0]) for a,b in zip(rows[30:],rows[31:]))<40,max(abs(b[0]-a[0]) for a,b in zip(rows[30:],rows[31:])))
check('feet and hips never jump on foot',kick(1)<4,kick(1));check('arms and body never snap on foot',kick(2)<9,kick(2))
check('he ends on both feet',rows[-1][1][1]==rows[-1][1][3]==0 and abs(walk.yaw)<.1,(rows[-1][1],walk.yaw));s.deleteLater()
from suit_walk import route
gait=route(900,.62)
speeds=[gait.travelled(n/50+.02)-gait.travelled(n/50) for n in range(gait.count*50)]
check('his steps lead evenly into each other',abs(gait.travelled(gait.count)-900)<.01 and max(abs(b-a) for a,b in zip(speeds,speeds[1:]))<.05,max(abs(b-a) for a,b in zip(speeds,speeds[1:])))
# The new ball: on the floor it rolls, it flattens when it lands, and it reports everything it paints.
from play_ball import Ball
s=stage(f.h.packs.cast['moko']);ball=Ball(s,300,200);ball.scale.snap(1.);ball.vx,ball.vy=500.,-300.;worst=flat=0;s.clock=5.
for n in range(500):
    s.clock+=1/100;ball.step(1/100);flat=max(flat,1-ball.shape()[2])
    if n%9==0:
        a=QImage(W,H,QImage.Format_RGB32);a.fill(QColor('#7a8494'))
        with QPainter(a) as p:ball.draw(p);p.setClipRect(ball.rect());p.fillRect(a.rect(),QColor('#7a8494'))
        worst=max(worst,off(grey(a),blank))
    if ball.landed and abs(ball.vx)>20 and ball.y>=H-2-ball.r-1 and n>300:check('the ball rolls without sliding',abs(math.radians(ball.spin)*ball.r-ball.vx)<30,(ball.spin,ball.vx)) if n==301 else None
check('the ball flattens when it lands',.1<flat<.4,flat);check('the ball reports everything it paints',worst<=2,worst);s.deleteLater()
# Interrupted in the middle, the companion is itself again.
for look in (f.h.packs.cast['iron-man'],f.h.packs.cast['moko']):
    for key,two in (('planes',False),('planes',True),('fetch',True)):
        s=stage(look,two);h=s.hero;s.perform(key);n=0
        while n<240 or two and h.x>-300 and n<1500:
            s.advance(1/60);n+=1
            if key=='fetch':
                for a in s.things:
                    if a.grab and n>150:a.x,a.y,a.vx=-600.,400.,0.
        s.clear();s.begin(s.life());where=f'{look.id}: {key} interrupted'+(' on the other display' if two else '')
        check(f'{where} is cleared away',(h.x<-300 or not two) and s.spectacle is None and s.suit_scene is None and s.theatre is None and s.pivot is None and s.left==0 and not s.ground_rows,(h.x,s.left))
        low=0
        for _ in range(900):s.advance(1/60);low=max(low,h.y)
        check(f'{where}: it returns to its place',settled(s) and abs(h.scale.v-1)<.02 and low<H+40,(h.mode,s.gx,s.gy,h.scale.v,low))
def mouse(s,kind,x,y,button=Qt.LeftButton):
    return QMouseEvent(kind,QPointF(x,y),QPointF(x,y),button,button if kind!=QEvent.MouseMove else Qt.NoButton,Qt.NoModifier)
# Which displays take part, and the windows on them.
from PySide6.QtCore import QRect
import suit_display
class Screens:
    """An island on a made-up display."""
    def __init__(self,name,x,y,w,h,dock=0,seen=True):self.name=name;self.g=QRect(x,y,w,h);self.free=QRect(x,y,w,h-dock);self.seen=seen;self.scr=self
    def geometry(self):return QRect(self.g)
    def availableGeometry(self):return QRect(self.free)
    def isVisible(self):return self.seen
    def placement(self):return ['Top',.5,0]
    def island(self):return QRect(self.g.center().x()-100,self.g.top(),200,30)
s=stage(f.h.packs.cast['moko']);kept=f.h.windows,f.h.cast.stage;o=s.area.topLeft()
s.area=QRect(o.x(),o.y(),W,H);left=Screens('left',o.x()-960,o.y(),960,540,58);above=Screens('above',o.x(),o.y()-540,960,540);off_=Screens('off',o.x()+960,o.y(),960,540,0,False);lower=Screens('lower',o.x()+960,o.y()+300,960,540)
f.h.windows={'own':s.i,'left':left,'above':above,'off':off_};f.h.cast.stage=s;rows=s.displays()
check('every visible display takes part, its own first',[i for i,_ in rows]==[s.i,left,above] and rows[1][1]==(-960.,0.,960.,480.) and rows[2][1]==(0.,-540.,960.,538.),rows)
check('the ball rolls over the displays next to each other',[i for i,_ in screen_play.field(s)]==[s.i,left])
f.h.windows={'own':s.i,'lower':lower,'left':left};check('also when one is lower',{i for i,_ in screen_play.field(s)}=={s.i,lower,left})
check('the line hangs from the notch of the other display',0<s.dock(left)[0]+480<130 and s.dock(left)[1]<40,s.dock(left))
f.h.cast.stage=None;check('a guest stays on its own display',len(s.displays())==1);f.h.cast.stage=s
def window(kind):
    w=kind.__new__(kind);ask=kind.setScreen;kind.setScreen=lambda *_:None
    try:w.__init__(s,left)
    finally:kind.setScreen=ask
    return w
from unittest.mock import patch
with patch.object(suit_display,'open_window') as opened:
    s.perform('stars');s.advance(1/60)
    opened.assert_called_once_with(s,False)
    check('star drawing ignores displays beside and above',s.spectacle.screens==[rows[0][1]])
    s.clear();s.begin(s.life())
random.seed(3);s.displays=lambda:[(s.i,BOTH[0]),(left,LEFT)];s.perform('bubbles')
for _ in range(700):s.advance(1/60)
w=window(suit_display.Theatre);a=QImage(960,480,QImage.Format_RGB32);a.fill(QColor('#7a8494'));w.setGeometry(0,0,960,480);w.render(a)
b=QImage(960,480,QImage.Format_RGB32);b.fill(QColor('#7a8494'))
with QPainter(b) as p:p.translate(960,0);s.paint(p)
empty=QImage(960,480,QImage.Format_RGB32);empty.fill(QColor('#7a8494'))
check('the other window shows its part of the show',off(grey(a),grey(b))<6 and grey(a)!=grey(empty),off(grey(a),grey(b)));check('and lets clicks through',bool(w.windowFlags()&Qt.WindowTransparentForInput));w.done()
s.clear();s.begin(s.life());s.performing=False
w=window(suit_display.Field);check('the ball can be touched there',not w.windowFlags()&Qt.WindowTransparentForInput)
got=[];s.mousePressEvent=lambda e:got.append((e.position().x(),e.position().y(),e.button()));w.mousePressEvent(mouse(s,QEvent.MouseButtonPress,100,200));check('a click there counts at the right place',got==[(-860.,200.,Qt.LeftButton)],got)
left.seen=False;s.wings=[w];w.refresh(s.dirty);check('a display that goes away shows nothing',not w.isVisible());suit_display.close_window(s);check('the windows are closed',s.wings==() and w.stage is None)
f.h.windows,f.h.cast.stage=kept
# The mouse.
# Use a companion with the standard menu. Some companions add their own moves.
look=f.h.packs.cast['moko'];s=stage(look);h=s.hero
for n in range(40):s.mouseMoveEvent(mouse(s,QEvent.MouseMove,h.x+24*math.sin(n*.6),h.y,Qt.NoButton));s.advance(1/30)
check('stroking with the mouse gives hearts',len(s.things)==5,len(s.things))
for _ in range(180):s.advance(1/60)
check('the hearts go away',not s.things)
s.mousePressEvent(mouse(s,QEvent.MouseButtonPress,h.x,h.y));s.mouseReleaseEvent(mouse(s,QEvent.MouseButtonRelease,h.x,h.y));check('one click waves',s.playing=='wave' or s.lasttrick=='wave')
s.mouseDoubleClickEvent(mouse(s,QEvent.MouseButtonDblClick,h.x,h.y));s.advance(1/60);check('two clicks bring the ball',s.lasttrick=='fetch' and any(a.grab for a in s.things))
m=screen_play.menu(s);check('the menu offers everything and the settings',[a.text() for a in m.actions() if a.text()]==[*PLAY.values(),'Companion settings…'])
f.h.o['screenPlay']='When asked';check('the setting has a default',__import__('core').defaults['screenPlay']=='Sometimes')
f.close();print('FAILED: %d'%len(bad) if bad else 'Playing with a companion works');finish(bool(bad))
