"""A character rendered as one body: whole pictures, chosen by what he does and tied to the rope, the hat and the hand.
Uses a stand-in with plain shapes, so it checks the behaviour and not the artwork."""
import os,sys;os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,'build');sys.path.insert(0,'app')
from film import *
import shutil,random,cast,kinds,living,real as pictures
random.seed(7)
from PySide6.QtGui import QImage,QPainter,QColor
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,'' if ok else more,flush=True);bad.append(text) if not ok else None

# The stand-in: a green body, a grip on the rope at the same place in every rope picture, the head a little off centre.
CLIPS=dict(hang=(40,11,'rope'),sway=(13,0,'rope'),aim=(10,0,'rope'),greeting=(20,13,'rope'),music=(28,25,'rope'),eat=(28,12,'rope'),nap=(20,6,'rope'),work=(28,12,'rope'),cheer=(20,16,'rope'),worried=(28,14,'rope'),
    climb=(20,0,'rope'),drag=(16,14,'free'),air=(14,18,'free'),idle=(28,8,'floor'),walk=(16,0,'floor'),**{'pose-'+k:(1,0,'floor') for k in ('crouch','reach','punch','wind','offer','sneak')},**{'pose-cheer':(14,14,'floor')})
def standin(folder):
    shutil.copytree('characters/moko',folder,dirs_exist_ok=True);shutil.rmtree(folder/'parts');(folder/'parts').mkdir()
    doc=dict(living=1,upright=True,pace={},cycle=12.3,parts={},motion={});body=QImage(66,96,QImage.Format_ARGB32);body.fill(0)
    p=QPainter(body);p.fillRect(12,24,42,72,QColor('#30c080'));p.fillRect(24,0,18,30,QColor('#30c080'));p.end()
    for k in ('head','head-shut','headphones'):body.scaled(48,40).save(str(folder/'parts'/f'{k}.png'));doc['parts'][k]=dict(box=[-6,-5,12,10])
    for name,(n,pace,kind) in CLIPS.items():
        doc['motion'][name]=[f'{name}-{i:02d}' for i in range(n)];doc['pace'][name]=pace
        for i in range(n):
            k=f'{name}-{i:02d}';body.save(str(folder/'parts'/f'{k}.webp'),'WEBP',80)
            d=dict(box=[-11,-16,22,25.4],**{'head-x':1.,'head-y':-7.,'head-a':10.,'carry-x':6+i*.1,'carry-y':-2.,'shoulder-x':3.,'shoulder-y':-4.})
            if kind=='rope':d.update({'grip-x':-4.6,'grip-y':-16.,'slack':22. if name=='climb' else 3.})
            doc['parts'][k]=d
    # Timed pictures of a scene, as an imported figure has them: other shapes, another hand.
    for n in range(1,200):
        k=f'frame-{n:02d}'
        if n<4:body.save(str(folder/'parts'/f'{k}.png'))
        else:shutil.copy(folder/'parts'/'frame-01.png',folder/'parts'/f'{k}.png')
        doc['parts'][k]=dict(box=[-11,-16,22,25.4],**{'carry-x':-9.,'carry-y':-6.})
    doc['motion']['job']=['frame-01','frame-02','frame-03']
    (folder/'parts'/'parts.json').write_text(json.dumps(doc));return doc
tmp=tempfile.TemporaryDirectory();folder=Path(tmp.name)/'moko';doc=standin(folder)

# ---- the pictures
P=pictures.Parts(folder/'parts')
check('more than 160 pictures and 40 in one move are read',len(P.box)==len(doc['parts']) and len(P.motion['hang'])==40 and len(P.motion)==len(CLIPS)+1,(len(P.box),{k:len(v) for k,v in P.motion.items()}))
check('it says it is one body, and which way up it hangs',P.living and P.upright)
check('WebP pictures are read when they are first needed',not P.raw.frames and not P.raw['hang-03'].isNull() and len(P.raw.frames)==1)
for k in list(P.box)[:140]:P.raw[k]
check('memory stays bounded',len(P.raw.frames)<=96,len(P.raw.frames))
old=json.loads((folder/'parts/parts.json').read_text());old.pop('living');old['motion']={'idle':['hang-00']};other=Path(tmp.name)/'old';shutil.copytree(folder/'parts',other)
for f in other.glob('*.webp'):QImage(str(f)).save(str(f.with_suffix('.png')));f.unlink()
(other/'parts.json').write_text(json.dumps(old));Q=pictures.Parts(other);check('packs that are not one body keep their old limits',len(Q.box)==160 and not Q.living and not Q.upright,len(Q.box))

# ---- in the app
f=Film(size=(900,700),character='None',season='Off',adventure='Never');h=f.h
look=cast.Character(folder,True);h.packs.cast['moko']=look;h.o['character']='moko';h.o['looks']={};h.packs.apply_looks();h.cast.sync();s=h.cast.stage;s.timer.stop();b=s.hero
def go(t):
    for _ in range(round(t*60)):Clock.at+=1/60;s.advance(1/60)
key=lambda:kinds.sprite_frame(b)
def clip():return key().rsplit('-',1)[0]
def gap():
    """How far the fist is from the end of the rope, in pixels."""
    q=b.picture_transform().map(QPointF(*look.parts.point(key(),'grip')));return math.hypot(q.x()-s.gx,q.y()-s.gy)
go(4);check('he hangs upright, by the hand',not s.top and abs(b.turn.v)<1 and clip()=='hang',(s.top,b.turn.v,key()))
seen=[]
for _ in range(240):go(1/60);seen.append(int(key()[-2:]))
steps=sum(a!=c for a,c in zip(seen,seen[1:]));check('the hanging loop plays at its own pace, one picture after the other',40<=steps<=48 and all((c-a)%40 in (0,1) for a,c in zip(seen,seen[1:])),steps)
check('the fist sits on the rope',gap()<.01,gap())
path=s.rope.path();end=path.currentPosition();below=end.y()-s.gy
check('the rope runs on a little below the fist',5<below<14,below)

# Climbing follows the rope: one turn of the loop for each 12.3 units, up or down.
s.len.to=60;up=[];gaps=[];lens=[]
for _ in range(70):go(1/60);up.append(key());gaps.append(gap());lens.append(s.len.v)
on=[k for k in up if k.startswith('climb')];check('shortening the rope plays the climb',len(on)>15,up[:12])
idx=[int(k[-2:]) for k in on];turns=sum(((c-a+10)%20-10) for a,c in zip(idx,idx[1:]));first,last=(up.index(on[0]),len(up)-1-up[::-1].index(on[-1]));want=(lens[first]-lens[last])/(12.3*b.u*b.scale.v)*20
check('and no faster than hands can go',abs(turns)/20/(len(on)/60)<2.6,abs(turns)/20/(len(on)/60));check('hand over hand keeps pace with the rope',turns>4 and abs(turns-want)<=1.5,(turns,want));check('the fist never leaves the rope while he climbs',max(gaps)<.01,max(gaps))
go(.1);long=s.rope.path().currentPosition().y()
s.len.to=105;down=[]
for _ in range(60):go(1/60);down.append(key())
idx=[int(k[-2:]) for k in down if k.startswith('climb')];check('going down plays it backwards',sum(((c-a+10)%20-10) for a,c in zip(idx,idx[1:]))<-4,idx[:20])
go(3);check('and then he hangs again',clip()=='hang',key())

# Flung about, he trails behind the rope, on the right side whichever way he faces.
for face in (1,-1):
    b.face=face;s.gvx=420;got=[]
    for _ in range(14):go(1/60);got.append((key(),b.lag.v))
    k,lag=min(got,key=lambda a:a[1]);n=int(k[-2:]);check(f'a pull to the right leaves him trailing, facing {face}',k.startswith('sway') and (n<5 if face>0 else n>7),(k,lag));go(5)
b.face=1;s.gvx=420;names=[]
for _ in range(150):go(1/60);names.append(clip())
swaps=sum(a!=c for a,c in zip(names,names[1:]));check('it does not flicker between moves while he swings',swaps<=3,(swaps,names[::10]));go(5)

# Activities last as long as they last.
expression=h.expression
for word,want in dict(music='music',eat='eat',nap='nap',tasks='work',writing='work',code='work',focus='work',game='work',happy='cheer',alert='greeting',worried='worried',battery='worried').items():
    h.expression=lambda view='',word=word:word
    go(.4);ran=[]
    for _ in range(40):go(.1);ran.append(clip())
    if set(ran)!={want}:check(f'{word} is shown by {want} for as long as it lasts',False,ran[:8])
check('every activity has its move and keeps it',not any('is shown by' in t for t in bad))
h.expression=lambda view='':'focus music';go(.5);check('the first of two activities leads',clip()=='work',key());h.expression=lambda view='':'';go(1)

# Pointing, waving and letting go.
s.begin(iter(()));s.until=1e9   # nothing of his own idea meanwhile
target=(b.x+200,b.y+10);b.aim(target);go(.6);k=key();low=int(k[-2:]);b.aim((b.x+150,b.y-120));go(.6);high=int(key()[-2:])
check('the free arm points where he aims',k.startswith('aim') and key().startswith('aim') and high>low,(k,key()));x,y=b.hand();q=b.picture_transform().map(QPointF(*look.parts.point(key(),'carry')))
check('and what he throws leaves from that hand',math.hypot(x-q.x(),y-q.y())<.01);s.idle();go(.5);check('then he hangs on',clip()=='hang',key())
s.perform('wave');ran=[]
for _ in range(180):go(1/60);ran.append(key())
wave=[k for k in ran if k.startswith('greeting')];check('a wave plays whole and smooth',len(set(wave))==20,len(set(wave)));check('and ends',clip()=='hang',key())
s.release((60,-80));go(.1);check('falling',clip()=='air',key())
for _ in range(200):
    go(1/60)
    if b.mode=='floor':break
s.begin(iter(()));s.until=1e9
b.running=False;b.stand('stand');b.vx=0;go(.4);check('standing on the floor',clip()=='idle',key());foot=b.picture_transform().map(QPointF(0,b.foot)).y();check('with his feet on it',abs(foot-s.floor)<1.5,(foot,s.floor))
b.running=True;b.vx=200;ran=[]
for _ in range(20):b.vx=200;go(1/60);ran.append(key())
check('running',all(k.startswith('walk') for k in ran) and len(set(ran))>4,ran);b.running=False;b.vx=0;go(.5)
for stance,want in dict(crouch='pose-crouch',reach='pose-reach',punch='pose-punch',wind='pose-wind',pour='pose-offer',sneak='pose-sneak',cheer='pose-cheer',up='pose-cheer').items():
    b.stand(stance);go(.05)
    if clip()!=want and key()!=want+'-00':check(f'{stance} has its pose',False,key())
check('every pose of the stories has a picture',not any('has its pose' in t for t in bad))

# ---- what a review found
s=h.cast.stage;b=s.hero
def onrope():
    """A fresh stage, hanging still, with no idea of his own."""
    global s,b
    h.cast.stop_host() if h.cast.stage else None;h.cast.sync();s=h.cast.stage;s.timer.stop();b=s.hero;go(2.5);s.begin(iter(()));s.until=1e9;go(.1);return s
onrope();s.perform('wave');go(.4);waving=clip();s.begin(s.do_grab() if hasattr(s,'do_grab') else iter(()));s.begin(iter(()));s.until=1e9;go(.6);check('a wave that is cut short ends',waving=='greeting' and clip()!='greeting',(waving,key()))
b.aim((b.x-60,b.y-200));go(.6);check('aiming up and behind him still points up',int(key()[-2:])>6 and clip()=='aim',key());s.idle();go(.5)
friend=cast.Body(s,look,look.limbs,look.unit,look.body,look.head,look.torso);friend.mode='rope';friend.scale.snap(0.);s.len.to=s.len.v+40
try:kept=kinds.sprite_frame(friend).rsplit('-',1)[0];go(.2);friend.scale.snap(1.);kept2=kinds.sprite_frame(friend).rsplit('-',1)[0]
except ZeroDivisionError as ex:kept=kept2=repr(ex)
check('a visitor does not climb when the rope of his host moves',kept==kept2=='hang',(kept,kept2))
onrope();s.len.to=60;go(.35);s.gvx=300;go(.1);rope=s.rope;s.release((60,-80));check('the rope he lets go of has no end left hanging in the air',not rope.after,len(rope.after))
onrope();ticks=[0.];wall=time.perf_counter;time.perf_counter=lambda:ticks[0];s.last=0.;c0=s.clock;t=0.
while t<4:t+=max(s.timer.interval(),8)/1000;ticks[0]=t;Clock.at+=max(s.timer.interval(),8)/1000;s.frame();s.timer.stop()
time.perf_counter=wall;check('his time runs as fast as yours while he hangs still',.93<(s.clock-c0)/4<1.02,round((s.clock-c0)/4,2))
from plays import TRICKS
def tricks(label):
    lost=[]
    for name in ('catch','moth','berry','bungee','yoyo','juggle'):
        if not hasattr(s,'do_'+name) and not hasattr(s,'play_'+name) and name not in TRICKS:continue
        onrope()
        try:
            if not s.perform(name):s.begin(getattr(s,'do_'+name)())
            for _ in range(90):go(1/30);shot(b.draw,60,60)
        except Exception as ex:lost.append((name,repr(ex)[:90]))
    check('toys and tricks work, '+label,not lost,lost)

# ---- drawing: the change of moves, the hat and the props
def shot(draw,w=360,h_=360):
    out=QImage(w,h_,QImage.Format_ARGB32_Premultiplied);out.fill(0);p=QPainter(out);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform);p.translate(w/2-b.x,h_/2-b.y);draw(p);p.end();return out
tricks('as one body')
onrope();s.release((60,-80))
for _ in range(200):
    go(1/60)
    if b.mode=='floor':break
s.begin(iter(()));s.until=1e9;b.running=False;b.vx=0;b.stand('stand');go(1);full=shot(b.draw).pixelColor(180,186).alpha();b.stand('cheer');dips=[]
for _ in range(12):go(1/60);dips.append(shot(b.draw).pixelColor(180,186).alpha())
check('a change of move fades over without a hole',full>250 and min(dips)>245,(full,dips))
# Where only one of the two pictures is, the other must not be see-through too: one whole body all the time, never two ghosts.
class Poses:                 # a body that reaches up on the left and one that reaches down on the right
    extra={}
    box=dict(up=QRectF(-14,-24,28,40),down=QRectF(-14,-16,28,40))
    def draw(self,p,k,dark=False):
        p.setPen(Qt.NoPen);p.setBrush(QColor('#5fd3a6'));p.drawRect(QRectF(-6,-6,12,12));p.drawRect(QRectF(-14,-24,9,22) if k=='up' else QRectF(5,2,9,22))
def solid(draw):
    i=QImage(240,240,QImage.Format_ARGB32_Premultiplied);i.fill(0);p=QPainter(i);p.translate(120,120);p.scale(4,4);draw(p);p.end();return sum(i.pixelColor(x,y).alpha()>250 for x in range(0,240,3) for y in range(0,240,3))
two=Poses();least=min(solid(lambda p,k=k:two.draw(p,k)) for k in ('up','down'));during=[solid(lambda p,k=k/10:living.blend(p,two,'up','down',k)) for k in range(11)]
check('and there is one whole body all the time',least>300 and min(during)>=least*.97,(least,during))
class Heads(Poses):          # the same with a head, which sits and leans in another way in each picture
    extra=dict(up={'head-x':-6.,'head-y':-12.,'head-a':-20.},down={'head-x':7.,'head-y':2.,'head-a':25.})
    def draw(self,p,k,dark=False):
        e=self.extra[k];p.save();p.translate(e['head-x'],e['head-y']);p.rotate(e['head-a']);p.setPen(Qt.NoPen);p.setBrush(QColor('#ff0000'));p.drawRect(QRectF(-4,-4,8,8));p.restore()
def heads(k):
    i=QImage(240,240,QImage.Format_ARGB32_Premultiplied);i.fill(0);p=QPainter(i);p.translate(120,120);p.scale(4,4);living.blend(p,Heads(),'up','down',k);p.end()
    seen=[(x,y) for x in range(0,240,2) for y in range(0,240,2) if i.pixelColor(x,y).alpha()>60];return max(x for x,_ in seen)-min(x for x,_ in seen),max(y for _,y in seen)-min(y for _,y in seen),sum(x for x,_ in seen)/len(seen)
way=[heads(k/8) for k in range(9)];places=[round(x) for *_,x in way]
check('there is one head, which goes over from one place to the other',max(max(w,h_) for w,h_,_ in way)<=48 and places==sorted(places) and places[0]<100 and places[-1]>140,way)
class Fists(Poses):          # both on the rope: a blue fist in one place, a red head that hangs left of it in one and right of it, a little further down, in the other
    extra=dict(up={'grip-x':-3.,'grip-y':-24.,'head-x':-7.,'head-y':-12.,'head-a':-4.},down={'grip-x':-3.,'grip-y':-24.,'head-x':3.,'head-y':-10.,'head-a':6.})
    def draw(self,p,k,dark=False):
        e=self.extra[k];p.setPen(Qt.NoPen)
        for n,c,r in (('grip','#0000ff',1.5),('head','#ff0000',4)):p.setBrush(QColor(c));p.drawEllipse(QPointF(e[n+'-x'],e[n+'-y']),r,r)
def spots(k):
    i=QImage(240,240,QImage.Format_ARGB32_Premultiplied);i.fill(0);p=QPainter(i);p.translate(120,120);p.scale(4,4);living.blend(p,Fists(),'up','down',k);p.end();out=[]
    for blue in (True,False):
        at=[(x,y) for x in range(240) for y in range(240) if (c:=i.pixelColor(x,y)).alpha()>60 and (c.blue()>c.red())==blue];out.append((max(x for x,_ in at)-min(x for x,_ in at),max(y for _,y in at)-min(y for _,y in at),sum(x for x,_ in at)/len(at),sum(y for _,y in at)/len(at)))
    return out
way=[spots(k/8) for k in range(9)];fists=[w for w,_ in way];hats=[h_ for _,h_ in way]
check('on the rope there is one fist, and it stays where it is',max(max(w,h_) for w,h_,_,_ in fists)<=14 and max(math.dist(f_[2:],(108,24)) for f_ in fists)<1.2,fists)
check('and one head',max(max(w,h_) for w,h_,_,_ in hats)<=37 and hats[0][2]<95 and hats[-1][2]>130,hats)
b.stand('stand');go(1);plain=shot(b.draw);b.outfit=dict(hat=dict(x=6,y=0,rows=['HHHHHH','HHHHHH'],colors={'H':'#ff0000'}));hat=shot(b.draw);b.outfit=None
red=[(x,y) for x in range(360) for y in range(360) if hat.pixelColor(x,y).red()>200 and hat.pixelColor(x,y).green()<60];mx=sum(x for x,_ in red)/max(1,len(red));my=sum(y for _,y in red)/max(1,len(red));u=b.u*b.scale.v
check('a hat sits on the head of the picture',len(red)>50 and abs(mx-(180+u*1))<u*6 and my<180-7*u+2*u,(len(red),mx,my))
import acts
every=[n[3:] for n in dir(acts.Props) if n.startswith('do_')];missing=[k for k in every if k not in living.SIGNS];check('every activity has a sign',not missing,missing)
hx,hy=180+u*1,180-7*u;over={};empty=[]
for k in every:
    seen=0
    for _ in range(5):
        go(.37);clean=shot(b.draw);b.kinds=(k,);busy=shot(b.draw);b.kinds=()
        for x in range(0,360,3):
            for y in range(0,360,3):
                if busy.pixelColor(x,y)!=clean.pixelColor(x,y):seen+=1;over[k]=over.get(k,0)+(abs(x-hx)<5.2*u and abs(y-hy)<4*u)
    if living.SIGNS[k] and not seen:empty.append(k)
check('it shows next to him',not empty,empty);check('and never covers his face',not any(over.values()),{k:v for k,v in over.items() if v})

# ---- the notch, the stories and the Pixel look
small=QImage(120,60,QImage.Format_ARGB32_Premultiplied);small.fill(0);calls=[];draw=look.parts.draw;look.parts.draw=lambda p,k,dark=False:(calls.append(k),draw(p,k,dark))[1]
p=QPainter(small);cast.portrait(p,look,60,50,2.,.5,0,(),1.);p.end();check('the notch shows his face, not his whole body',set(calls)=={'head'},calls)
calls.clear();p=QPainter(small);cast.portrait(p,look,60,50,2.,.5,0,('music',),1.);p.end();look.parts.draw=draw;check('and his own headphones on it when a song plays',any(k.startswith('head') and k!='headphones' for k in calls) and calls[-1]=='headphones',calls)
def meal(t,kinds=('eat',)):
    im=QImage(240,240,QImage.Format_ARGB32_Premultiplied);im.fill(0);q=QPainter(im);cast.portrait(q,look,120,190,8.,.5,0,kinds,t);q.end();return im
def cookie(im):   # the places of the brown of its dough, which nothing else on him has
    at=[(x,y) for x in range(0,240,2) for y in range(0,240,2) if (c:=im.pixelColor(x,y)).alpha()>200 and 25<=c.hue()<=40 and c.saturation()>90 and 120<c.value()<235];return at
bare=len(cookie(meal(1.,())));eaten=[len(cookie(meal(j*.1)))-bare for j in range(19)]
check('fed, he has a cookie in the notch',max(eaten)>60,eaten);check('and it gets smaller, bite by bite',min(eaten)<max(eaten)*.6 and len({n//12 for n in eaten})>3,eaten)
import stories
s2=stories.Story(s,'craft') if stories.available(look) else None
if s2:
    s2.pose='give';s2.set_pose();check('a story moves him as one body, not in cut pieces',s2.rig is None and clip()=='pose-punch' or key()=='pose-punch-00',(s2.rig,key()));x,y=s2.hand();gx,gy=look.parts.point(key(),'carry');check('and knows where his hand is',abs(x/b.u-gx)<.6 and abs(y/b.u-gy)<.6,(x/b.u,y/b.u,gx,gy))
h.o['looks']={'moko':'pixel'};h.packs.apply_looks();h.cast.sync();s3=h.cast.stage;s3.timer.stop();check('the Pixel look still hangs by his tail',s3 is not s and s3.top and look.parts is None,(s3 is s,s3.top));tricks('in the Pixel look')
h.o['looks']={};h.packs.apply_looks();h.cast.sync();check('and the realistic one hangs by his hand again',not h.cast.stage.top and h.cast.stage.c.parts.living)
import zipfile
was=Path(tempfile.mkdtemp())/'pinch';zipfile.ZipFile(next(Path('characters/library').glob('pinch-1-*.zip'))).extractall(was)   # as he was before he became one body
old=cast.Character(was,True);assert old.parts and not old.parts.living;h.packs.cast['pinch']=old;h.o['character']='pinch';h.packs.apply_looks();h.cast.sync();s=h.cast.stage;s.timer.stop();b=s.hero;tricks('for characters made of parts')
onrope();h.o['looks']={'pinch':'pixel'};h.packs.apply_looks();h.cast.sync();check('and those keep their stage when only their look changes',h.cast.stage is s)
# ---- a living body keeps the scenes that were timed by hand
f2=Film(size=(900,700),character='None',season='Off',adventure='Never');h=f2.h;look=cast.Character(folder,True);h.packs.cast['moko']=look;h.o['character']='moko';h.packs.apply_looks();h.cast.sync();s=h.cast.stage;s.timer.stop();b=s.hero;go(2)
check('a living body may have more than 480 pictures',len(look.parts.box)==len(json.loads((folder/'parts/parts.json').read_text())['parts'])>480,len(look.parts.box))
b.clip_frame='frame-02';go(.05);check('a timed picture comes at once',key()=='frame-02',key());hand=b.art_point('carry');check('with its own hand',math.dist(hand,(-9,-6))<.6,hand)
import supple
b.mode='show';b.x,b.y=450.,300.;low=[]
for _ in range(10):go(.3);low.append(supple.moved(b,'frame-02',(0.,8.))[1])
check('and breathes while it is held',max(low)-min(low)>.02,low)
still=[k for k in ('frame-02',) for _ in (0,) if key()!=k];check('and stays until the scene moves on',not still)
import supple
drawn=[];real_=supple.bent;supple.bent=lambda b_,p,k,fresh=True:(drawn.append((k,fresh)),real_(b_,p,k,fresh))[1]
paper=QImage(900,700,QImage.Format_ARGB32_Premultiplied);p=QPainter(paper);b.draw(p);b.clip_frame='frame-03';go(1/60);b.draw(p);p.end();check('the next one comes over the one before',('frame-02',False) in drawn and ('frame-03',True) in drawn,drawn);supple.bent=real_
b.clip_frame=None;b.mode='rope';go(.02);check('and then he is his own self again',clip() in ('hang','sway','climb'),key())
b.sprite_action=('job',.5);check('a move that goes with a tool is picked by how far the tool is',key()=='frame-02',key());b.sprite_action=None;go(.2);check('and ends with it',clip() in ('hang','sway','climb'),key());f2.close()
# ---- a painted figure as a living body: its own face in the notch, its own cape, its own word in a story
painted=Path(tmp.name)/'painted';shutil.copytree(folder,painted);d=json.loads((painted/'parts/parts.json').read_text());d['face']='painted';d['reach']=[20,180]
for name,n,pace in (('flight',2,8),('speak',4,12),('land',5,16),('offer',3,8),('give',3,8)):
    d['motion'][name]=[f'{name}-{i:02d}' for i in range(n)];d['pace'][name]=pace
    for k in d['motion'][name]:shutil.copy(painted/'parts/idle-00.webp',painted/f'parts/{k}.webp');d['parts'][k]=dict(d['parts']['idle-00'])
(painted/'parts/parts.json').write_text(json.dumps(d))
f3=Film(size=(900,700),character='None',season='Off',adventure='Never');h=f3.h;look=cast.Character(painted,True);h.packs.cast['moko']=look;h.o['character']='moko';h.packs.apply_looks();h.cast.sync();s=h.cast.stage;s.timer.stop();b=s.hero;go(2)
import story_portrait
small.fill(0);asked=[];real_=story_portrait.miniature;story_portrait.miniature=lambda p,l,*a,**k:(asked.append(l),real_(p,l,*a,**k))[1]
p=QPainter(small);cast.portrait(p,look,60,50,2.,.5,0,('music',),1.);p.end();story_portrait.miniature=real_
if stories.available(look):check('a painted figure keeps the face it has in the notch',asked==[look],asked)
s.release((60,-40));b.mode='fly';b.goal=(450.,300.);b.stand('stand');go(.1);check('with a picture of its own it flies in it',clip()=='flight',key())
b.mode='air';b.goal=None;b.vx=b.vy=0.;seen=[]
for _ in range(200):
    go(1/60);seen.append(key())
    if b.mode=='floor' and len(seen)>5 and seen[-1].startswith('idle'):break
row=[k for k in seen if k.startswith('land')];check('it lands once, from the first picture to the last',row and row==sorted(row) and row[0]=='land-00' and row[-1]=='land-04' and seen[-1].startswith('idle'),seen[-12:])
# A landing is there at once: the falling body does not shine through it. And the dust comes up behind him, in soft puffs.
mixed=[];real_=living.blend;living.blend=lambda p,parts,a,b_,k:(mixed.append((a,b_,round(k,2))),real_(p,parts,a,b_,k))[1];sheet=QImage(900,700,QImage.Format_ARGB32_Premultiplied)
def draw_now():sheet.fill(0);p=QPainter(sheet);s.paint(p);p.end();return sheet.copy()
b.y-=130;b.mode='air';b.vx=b.vy=0.
for _ in range(120):
    go(1/60);draw_now()
    if b.mode=='floor':break
mixed.clear();go(3/60);draw_now();check('it has landed after three pictures of the screen',clip()=='land' and not mixed,(key(),mixed));living.blend=real_
go(1.5);bare=draw_now();s.bits=[[b.x,b.y+b.foot*b.u-30,0.,0.,4.,'#ff00ff',.2,.5,120]];dusty=draw_now();x,y=round(b.x),round(b.y+b.foot*b.u-30)
check('dust does not cover him',bare.pixelColor(x,y).alpha()>250 and dusty.pixelColor(x,y)==bare.pixelColor(x,y),(bare.pixelColor(x,y).getRgb(),dusty.pixelColor(x,y).getRgb()))
s.bits=[[120.,300.,0.,0.,4.,'#ff00ff',.2,.5,120]];im=draw_now();edge=[im.pixelColor(120+d,300).alpha() for d in range(0,9)];check('it is soft at its edge',edge[0]>40 and len({a for a in edge if 0<a<edge[0]})>=3 and edge[-1]==0,edge)
s.bits=[[120.,300.,0.,0.,4.,'#ff00ff',.2,.5,500]];im=draw_now();check('sparks stay as they are',im.pixelColor(120,300).alpha()==255,im.pixelColor(120,300).getRgb());s.bits=[]
b.running=True;b.vx=90.;go(.05);check('who runs on does not stop to land',clip()=='walk',key());b.running=False;b.vx=0.;go(.3)
b.aim((b.x+4,b.y-300));b.joints[0].snap();b.mode='rope';go(0);check('the arm goes as far as its pictures do',key()=='aim-09' or clip()=='sway',key());b.stand('stand',True)
# Somebody heavy who bounces a little: with pictures for landing his knees take the fall, he is no ball. A scene timed by hand still bounces.
for scene in (None,'idle-00'):
    b.bounce=.24;b.mode='air';b.goal=None;b.x,b.y=560.,200.;b.vx=b.vy=0.;b.landed=-9.;b.clip_frame=scene;up=[];seen=[]
    for _ in range(150):
        go(1/60);up.append(b.vy<-1);seen.append(clip())
        if b.mode=='floor':break
    if scene:check('a scene timed by hand still bounces',any(up),up[-5:])
    else:go(.05);check('he catches his fall with his knees and does not bounce',not any(up) and clip()=='land',(any(up),key()))
b.bounce=0.;b.clip_frame=None;go(1.)
# Thrown, he comes down, catches his fall to the end and only then runs home.
b.mode='air';b.goal=None;b.x,b.y=560.,380.;b.vx,b.vy=60.,-40.;b.landed=-9.;s.begin(s.life());seen=[]
for _ in range(400):
    go(1/60);seen.append(key())
    if seen[-1].startswith('walk') or b.mode=='rope':break
row=[k for k in seen if k.startswith('land')];check('a thrown one finishes his landing before he runs home',row and row[-1]=='land-04' and seen[-1].startswith('walk'),seen[-14:])
for _ in range(900):
    go(1/60)
    if b.mode=='rope':break
check('and is back on his rope',b.mode=='rope' and s.rope is not None,b.mode);s.begin(iter([1000]));go(1.5);s.release()
s4=stories.Story(s,'craft') if stories.available(look) else None
if s4:
    b.mode='show';got={}
    for pose in ('offer','give','act'):s4.pose=pose;s4.set_pose();got[pose]=clip()
    check('a story takes the picture with its own word when there is one',got['offer']=='offer' and got['give']=='give' and got['act'] not in ('offer','give'),got)
    s4.pose='cheer';s4.set_pose();check('a cheer on the floor is not the one from the rope',clip()=='pose-cheer',key())
    stories.rope_pose(s);check('and lets go of it afterwards',b.act=='',b.act)
b.mode='show';b.x,b.y=450.,300.;b.scale.snap(1.);r=b.rect();box=b.picture_transform().mapRect(look.parts.box[key()]);check('the place kept for it holds the whole picture',r.contains(box),(r,box))
# Moved along by somebody else, on a rope of a scene, it trails as it does on its own.
guest=cast.Body(s,look,look.limbs,look.unit,look.body,look.head,look.torso);guest.mode='rope';guest.stand('drift',True);guest.x,guest.y=300.,200.;lags=[]
for n in range(40):guest.x+=5.;guest.carried(1/60);guest.common(1/60);lags.append(guest.lag.v)
check('a guest that is moved to the right trails to the left',lags[-1]<-2,lags[-1]);k=kinds.sprite_frame(guest);check('and shows it',k.startswith('sway') and int(k[-2:])<5,k)
for n in range(120):guest.carried(1/60);guest.common(1/60)
check('and hangs still again when nobody moves it',abs(guest.lag.v)<.3,guest.lag.v);f3.close()
# ---- one that hops has the hop in its pictures: the app adds none of its own
hop=cast.Body(s,look,look.limbs,look.unit,'slime',look.head,look.torso);hop.mode='floor';hop.running=True;hop.x,hop.y=300.,s.floor;rises=[]
for n in range(150):
    hop.vx=120.;hop.step(1/60)
    if n>60:rises.append(hop.picture_transform().dy())   # once he has come to the floor
check('a living body that hops has its hop in the pictures only',max(rises)-min(rises)<1.5,max(rises)-min(rises))
# ---- a thread of jelly is one soft shape: no dark line round it, and light on one side
from PySide6.QtGui import QPainterPath,QColor
jelly=QImage(80,240,QImage.Format_ARGB32_Premultiplied);jelly.fill(0);p=QPainter(jelly);p.setRenderHint(QPainter.Antialiasing);p.scale(2,2);line=QPainterPath(QPointF(20,10));line.lineTo(20,110);kinds.strand(p,line,'goo','#5fd3a0');p.end()
def light(c):return .3*c.red()+.6*c.green()+.1*c.blue()
across=[light(c) for x in range(80) if (c:=jelly.pixelColor(x,120)).alpha()>250];middle=light(QColor('#5fd3a0'))
check('a thread of jelly has no dark border',len(across)>3 and min(across)>.78*middle,[round(v) for v in across]);check('and shines',max(across)>1.08*middle and across.index(max(across))<=len(across)//2,[round(v) for v in across])
wide=[sum(jelly.pixelColor(x,y).alpha()>127 for x in range(80)) for y in range(24,217)];check('and is thick at both ends and thin in the middle',min(wide[0],wide[-1])>1.6*wide[len(wide)//2],(wide[0],wide[len(wide)//2],wide[-1]))
# ---- what only this character does: his own actions, with a name
own=Path(tmp.name)/'own';shutil.copytree(folder,own);d=json.loads((own/'parts/parts.json').read_text())
for name,n in (('act-violin',12),('act-bow',10),('act-big',8),('act-nod',6),('land',8)):
    d['motion'][name]=[f'{name}-{i:02d}' for i in range(n)];d['pace'][name]=12
    for k in d['motion'][name]:shutil.copy(own/'parts/hang-00.webp',own/f'parts/{k}.webp');d['parts'][k]=dict(d['parts']['idle-00' if name in ('act-bow','land') else 'hang-00'])
d['acts']={'act-violin':dict(title='Play the violin',place='rope',times=2),'act-bow':dict(title='Take a bow',place='floor'),'act-big':dict(title='A big one',place='rope',big=True),'act-nod':dict(title='Nod',place='rope'),
    'act-gone':dict(title='No pictures',place='rope'),'hang':dict(title='Not an action',place='rope'),'act-bad':'text'}
(own/'parts/parts.json').write_text(json.dumps(d))
f4=Film(size=(900,700),character='None',season='Off',adventure='Never');h=f4.h;look=cast.Character(own,True);h.packs.cast['moko']=look;h.o['character']='moko';h.packs.apply_looks();h.cast.sync();s=h.cast.stage;s.timer.stop();b=s.hero;go(2)
check('only actions that have pictures count',list(look.own)==['act-violin','act-bow','act-big','act-nod'],list(look.own))
import companion_page
names=dict(companion_page.tricks(look));check('they are in the list of tricks by name',[names.get(k) for k in look.own]==['Play the violin','Take a bow','A big one','Nod'],names);check('and come first',list(names)[:4]==list(look.own),list(names)[:5])
check('one can be asked for',s.perform('act-violin'));go(.1);seen=[]
for _ in range(300):
    go(1/60);seen.append(clip())
    if not s.performing and seen[-1]!='act-violin':break
long=seen.count('act-violin')/60;check('on the rope it plays as often as it says, then he hangs on',1.8<long<2.2 and seen[-1]=='hang' and b.doing=='',(long,seen[-1],b.doing))
check('one for the floor',s.perform('act-bow'));seen=[]
for _ in range(900):
    go(1/60);seen.append((b.mode,clip()));down=key() if clip()=='land' and b.act=='' else down if seen[1:] else ''
    if b.mode=='rope' and len(seen)>60:break
check('he has caught his fall before he begins',down=='land-07',down)
bow=[m for m,k in seen if k=='act-bow'];check('he comes down for it and goes home again',.7<len(bow)/60<1. and set(bow)=={'floor'} and b.mode=='rope' and b.act=='',(len(bow)/60,set(bow),b.mode,b.act))
go(3);s.perform('act-bow')
for _ in range(400):
    go(1/60)
    if clip()=='act-bow':break
s.begin(s.life());go(.05);check('stopped half way it is over',b.act=='' and clip()!='act-bow',(b.act,key()))
f4.close();f5=Film(size=(900,700),character='None',season='Off',adventure='Calm');h=f5.h;h.packs.cast['moko']=look;h.o['character']='moko';h.packs.apply_looks();h.cast.sync();s=h.cast.stage;s.timer.stop();b=s.hero;seen=set();told=[];real_=s.play_trick
def heard(k):told.append(k);return real_(k)
s.play_trick=heard;s.next=9e9;left=set()
for _ in range(90*20):Clock.at+=1/20;s.advance(1/20);left.add(b.mode)
mine=[k for k in told if k in look.own];check('he does them by himself, several a minute',4<=len(mine)<=20 and 'act-big' not in mine,told);check('but he stays on his rope until a trick is due, however often that is set',left=={'rope'} and 'act-bow' not in mine,(left,mine))
check('and not the same one twice in a row',all(a!=c for a,c in zip(mine,mine[1:])),mine)
s.next=0.;told.clear();s.stories={};look.tricks=['wave']
for _ in range(60*20):
    Clock.at+=1/20;s.advance(1/20);s.next=min(s.next,s.clock+5)
check('a big one waits for its turn with the big tricks','act-big' in told,told);check('and so does one that is done on the floor','act-bow' in told,told)
told.clear();s.play_trick=lambda k:(told.append(k),iter([.05]))[1];look.tricks=[f'story-{i}' for i in range(60)]
for _ in range(400*20):
    Clock.at+=1/20;s.advance(1/20);s.next=0.
due=[k for k in told if k[:5]=='story' or k in ('act-big','act-bow')];part=sum(k[:3]=='act' for k in due)/max(1,len(due));check('among many stories his own come up one time in three',len(due)>40 and .15<part<.55,(len(due),part));f5.close()
# ---- rows for a missing part, for the weather, and signs that are already in the pictures
odd=Path(tmp.name)/'odd';shutil.copytree(folder,odd);d=json.loads((odd/'parts/parts.json').read_text());flat=QImage(120,40,QImage.Format_ARGB32);flat.fill(QColor('#30c080'))
for name in ('bare-hang','bare-idle','bare-aim','empty','scoop','scoop-air','sun','act-wide'):
    d['motion'][name]=[f'{name}-{i:02d}' for i in range(10)];d['pace'][name]=12
    for k in d['motion'][name]:
        like='idle-00' if name in ('bare-idle','scoop','scoop-air') else 'hang-00';d['parts'][k]=dict(d['parts'][like]);shutil.copy(odd/f'parts/{like}.webp',odd/f'parts/{k}.webp')
        if name=='act-wide':flat.save(str(odd/f'parts/{k}.webp'),'WEBP',80);d['parts'][k]['box']=[-26,4,52,12]
d['acts']={'act-wide':dict(title='Lie flat',place='rope',times=6)};d['signed']=['music','No such!',7];d['scale']=4.4;(odd/'parts/parts.json').write_text(json.dumps(d))
f6=Film(size=(900,700),character='None',season='Off',adventure='Never');h=f6.h;look=cast.Character(odd,True);h.packs.cast['moko']=look;h.o['character']='moko';h.packs.apply_looks();h.cast.sync();s=h.cast.stage;s.timer.stop();b=s.hero;go(2)
b.nose=False;go(.5);check('without his nose he hangs in the pictures without it',clip()=='bare-hang',key())
h.expression=lambda view='':'eat';go(.5);check('and in the nearest ones when this move has none',clip()=='bare-hang',key());h.expression=lambda view='':''
s.begin(iter(()));s.until=1e9;b.aim((b.x+200,b.y+10));go(.6);low=int(key()[-2:]);b.aim((b.x+150,b.y-120));go(.6);check('his arm still points without the nose',clip()=='bare-aim' and int(key()[-2:])>low,(low,key()));s.idle();b.nose=True;go(1)
check('with it he is himself again',clip()=='hang',key())
b.full=False;go(.2);check('with his scoop out only what is left hangs there',clip()=='empty',key());b.full=True;go(.2)
ball=cast.Body(s,look,b.limbs,b.u,'scoop',b.head);ball.mode='air';first=kinds.sprite_frame(ball);ball.mode='floor';check('the scoop has pictures of its own',first.startswith('scoop-air-') and kinds.sprite_frame(ball).startswith('scoop-0'),first)
h.expression=lambda view='':'sun';go(.5);check('a row with the name of the activity comes first',clip()=='sun',key());h.expression=lambda view='':'';go(.5)
check('two pictures alike melt into each other',abs(living.fading(look.parts,'hang-00','sun-00')-living.FADE)<.02,living.fading(look.parts,'hang-00','sun-00'))
check('two shapes far apart change quickly, or he is seen twice',living.fading(look.parts,'hang-00','act-wide-00')<=.06,living.fading(look.parts,'hang-00','act-wide-00'))
from packs import clothes
wear_={k:clothes(json.loads(Path('themes',k,'theme.json').read_text('utf-8'))['outfit']) for k in ('christmas','diwali')};hats=clothes(next(a for a in json.loads(Path('app/wardrobe.json').read_text('utf-8')) if a['id']=='graduate')['outfit'])
def sheet(outfit):b.outfit=outfit;im=QImage(900,700,QImage.Format_ARGB32_Premultiplied);im.fill(0);p=QPainter(im);b.draw(p);p.end();b.outfit=None;return im
bare=sheet(None);dressed=sheet(wear_['diwali']);check('a living body wears cloth, not squares',all('cloth' in a.get('store',{}) for a in wear_['diwali'].values()) and dressed!=bare,[list(a.get('store',{})) for a in wear_['diwali'].values()])
import cloth
slope=cloth.sew(['...xx...','..xxxx..','.xxxxxx.','xxxxxxxx'],{'x':'#cc3344'});edge=[next((x for x in range(slope.width()) if slope.pixelColor(x,y).alpha()>127),-1) for y in range(cloth.Z*(cloth.PAD+1),cloth.Z*(cloth.PAD+3))]
check('a slanted edge is a slope and not a stair',len(set(edge))>=12,edge)
lens=cloth.sew(hats['face']['rows'],hats['face']['colors'],True);seen=[lens.pixelColor(x,y).alpha() for y in range(0,lens.height(),3) for x in range(0,lens.width(),3)]
check('eyes are seen through clear glasses',sum(40<a<140 for a in seen)>20 and max(seen)==255,sum(40<a<140 for a in seen))
look.ownhat=4;hat=dict(hat=wear_['christmas']['hat']);check('who has a hat of his own keeps it on',sheet(hat)==bare and sheet(wear_['diwali'])!=bare);look.ownhat=0;check('and anybody else puts it on',sheet(hat)!=bare)
from cast import Sprite,Thing
def toy():t=Thing(s,Sprite(dict(rows=['.xxx.','xxoxx','xoxxx','xxxxx','.xxx.']),{'x':'#d9534f','o':'#ffd35c'}),200.,200.,3.);t.scale.snap(1.);return t
def shown(t):im=QImage(400,400,QImage.Format_ARGB32_Premultiplied);im.fill(0);p=QPainter(im);t.draw(p);p.end();return im
round_=toy();im=shown(round_);check('a toy beside a living body is round too','cloth' in round_.p.store and len({im.pixelColor(x,y).rgba() for x in range(190,210) for y in range(190,210)})>60,(list(round_.p.store),))
big=cloth.sew(['x'*40]*40,{'x':'#3355aa'},z=cloth.dots(40,40));check('and a large one is not sewn too finely, or Drift would halt',big.width()<=44*3,big.width())
look.parts.eyes=0.;level=sheet(dict(face=wear_['christmas'].get('face') or hats['face']));look.parts.eyes=2.;low=sheet(dict(face=hats['face']));top=lambda im:next(y for y in range(700) for x in range(0,900,2) if im.pixelColor(x,y)!=bare.pixelColor(x,y))
check('glasses sit where the pack says the eyes are',2.<top(low)-top(level)<2.6*b.u,top(low)-top(level));look.parts.eyes=0.
kept=look.parts;look.parts=None;square=toy();shown(square);check('the pixel look keeps its pixel toys','cloth' not in square.p.store);look.parts=kept
worn=look.parts,look.unit;look.parts=None;check('a living body may be larger than its pixel look',worn[1]==b.u==4.4 and look.unit==float(json.loads((odd/'character.json').read_text('utf-8-sig')).get('scale',3)),(worn[1],b.u,look.unit));look.parts=worn[0]
check('signs that are in his pictures are not drawn twice',look.parts.signed=={'music'},getattr(look.parts,'signed',None))
drawn=[];real_=living.signs;living.signs=lambda p,kinds,*a,**k:drawn.append(tuple(kinds));h.expression=lambda view='':'music eat';go(.5);paper=QImage(900,700,QImage.Format_ARGB32_Premultiplied);p=QPainter(paper);s.paint(p);p.end();living.signs=real_
check('and the others still are',bool(drawn) and all(k==('eat',) for k in drawn),drawn[:3]);h.expression=lambda view='':'';go(1)
s.until=0.;check('an own action on the rope',s.perform('act-wide'));go(.5);first=clip()
for _ in range(14):b.lag.v=b.lag.to=9*b.face;b.lag.vel=0.;go(1/60)
go(1.);check('pulled hard he lets it be, and does not start it again from the beginning',first=='act-wide' and clip()=='hang' and b.doing=='',(first,key(),b.doing));f6.close()
# ---- on a visit
f7=Film(size=(900,700),character='None',season='Off',adventure='Never');h=f7.h;h.packs.cast['moko']=cast.Character(folder,True);h.o['character']='moko';h.packs.apply_looks();h.cast.sync();s=h.cast.stage;s.timer.stop()
for who,place in (('echo',Path('characters/echo')),('moko',folder)):
    s.begin(s.cast_scene([cast.Character(place,True)]))
    for _ in range(90):s.advance(1/60)
    (v,line),=s.visitors;end=v.spot(*v.art_point('grip'));head=v.spot(*living.head(v)[:2])
    check(f'{who} hangs below the rope on a visit, and the rope never runs through the body',end[1]<v.y and end[1]<head[1],(v.turn.v,end,head,v.y))
    for _ in range(240):s.advance(1/60)
f7.close()
print('Moko as one body behaves' if not bad else f'{len(bad)} FAILED');finish(bool(bad))
