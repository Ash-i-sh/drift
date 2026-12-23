"""Iron Man between and during his display actions: he hovers, every action ends at the notch, nothing is drawn outside
the area that is repainted, and the Display actions setting decides how often they happen."""
import glob,math,os,random,sys,tempfile,zipfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from collections import Counter
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QImage,QPainter
from cast import Character,Stage
from film import Film,finish
from suit_show import DISPLAY,SCENES
from suit_idle import GESTURES
import suit_battle,suit_director
from suit_foes import KINDS,ORIGINALS,roster
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,'' if ok else more,flush=True);bad.append(text) if not ok else None
f=Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look=f.h.packs.cast['iron-man']
class Battery:percent=64;power_plugged=False
f.h.battery=Battery();f.h.load=(23.,91.)
def stage(size=(960,540),x=None,face=1):
    s=Stage(f.h,f.i,look);s.resize(*size);w,h=size;x=w/2 if x is None else x
    s.left,s.right,s.floor=0,w,h-2;s.anchor=lambda:(x,31.);s.gx,s.gy=x,31+s.want;s.len.snap(s.want);s.hero.face=face;s.join();s.hang();s.next=1e9
    return s
GREY=QColor('#808080')
class Screen:
    """Keeps what is on the screen and repaints only the area a frame asks for, as Qt does."""
    def __init__(self,s):self.s=s;self.old=s.dirty;self.image=self.fresh()
    def fresh(self):
        image=QImage(self.s.size(),QImage.Format_RGB32);image.fill(GREY)
        with QPainter(image) as p:self.s.paint(p)
        return image
    def frame(self):
        self.s.redraw();area=self.s.dirty.united(self.old);self.old=self.s.dirty
        with QPainter(self.image) as p:p.setClipRegion(area);p.fillRect(self.s.rect(),GREY);self.s.paint(p)
    def wrong(self):
        """The strongest difference from a complete repaint: a smear, or something cut off."""
        # The copies stay in variables: their memory is gone as soon as nothing refers to them.
        now,kept=(image.convertToFormat(QImage.Format_Grayscale8) for image in (self.fresh(),self.image));a,b=bytes(now.constBits()),bytes(kept.constBits())
        return 0 if a==b else max(abs(x-y) for x,y in zip(a,b))
# At rest he hovers: no line in sight, and he stays where the line would hold him.
s=stage();h=s.hero;places=[]
for _ in range(240):s.advance(1/60);places.append((h.x,h.y))
check('he hovers at rest',h.mode=='rope' and h.armour.float.v==1)
check('he hangs still in the air',max(math.dist(a,b) for a,b in zip(places,places[1:]))<1,places[-1])
s.hero.hidden=True;blank=QImage(s.size(),QImage.Format_ARGB32_Premultiplied);blank.fill(0)
with QPainter(blank) as p:s.paint(p)
check('the line is invisible',max(bytes(blank.constBits()))==0);s.hero.hidden=False
def line(s):
    """Whether any of the line shows."""
    return s.hero.armour.float.v<.99 and bool(s.rope) or bool(s.loose)
s.grab=h;seen=0
for _ in range(40):s.advance(1/60);seen+=line(s)
s.grab=None;check('no line while he is dragged',not seen)
check('an activity beside the notch starts',s.perform('tools'));seen=0
for _ in range(400):s.advance(1/60);seen+=line(s)
check('no line during the activity',not seen)
# Dropped far away, thrown, or on foot: he comes back on his jets.
def trip(begin,limit=20):
    s=stage();h=s.hero;begin(s,h);seen=t=0;jump=0.;before=h.x,h.y;low=0.
    for n in range(limit*60):
        s.advance(1/60);seen+=line(s);jump=max(jump,math.dist(before,(h.x,h.y)));before=h.x,h.y;low=max(low,h.y)
        if h.mode=='rope' and not s.suit_scene and not s.performing and n>30:break
    s.advance(1/60);return h.mode=='rope' and math.dist((h.x,h.y),h.armour.catch_goal())<9,seen,jump,low
def drop(vx=0,vy=0):
    def begin(s,h):s.release();s.begin(s.life());h.x,h.y,h.vx,h.vy=200,260,vx,vy
    return begin
for name,begin in (('after a drop',drop()),('after a throw',drop(700,-500)),('after a walk',lambda s,h:s.perform('patrol'))):
    back,seen,jump,low=trip(begin);check(name+' he reaches the ground',low>450,low);check(name+' he flies back to his place',back);check(name+' no line shows',not seen,seen);check(name+' he never jumps',jump<40,round(jump,1))
check('the upside-down stunt still has its line',(lambda s:(s.perform('invert_suit'),[s.advance(1/60) for _ in range(120)],line(s))[-1])(stage()))
# Every action, on several displays and in both directions.
# Each fight is one of several: every ending is played, against a villain and against an installed character.
# Imported characters fight with their own frames, which reach further than anybody's arms.
crew=tempfile.TemporaryDirectory()
for name in ('luffy','zoro','usopp'):
    zipfile.ZipFile(sorted(glob.glob(f'characters/library/{name}-*.zip'))[-1]).extractall(folder:=os.path.join(crew.name,name));f.h.packs.cast[name]=Character(Path(folder),False)
choose=suit_battle.choose;others=[k for k in f.h.packs.cast if k!='iron-man'];cast=[*ORIGINALS,*others];number=0
FIGHTS=[('battle',move) for move in suit_battle.MOVES]
for key,move in (*((k,None) for k in (*DISPLAY,*GESTURES) if k!='battle'),*FIGHTS):
    for size,x,face,hz in (((960,540),480,1,30),((1280,720),300,-1,30),((316,560),158,1,30)):
        random.seed(3+number);number+=1;s=stage(size,x,face);h=s.hero
        if move:
            plan=(move,cast[number*5%len(cast)],KINDS[number%3],suit_battle.CHEERS[number//4%4]);suit_battle.choose=lambda *_:plan
        started=s.perform(key);met=gone=False;early=0.;near=1e9;seen=False;story=s.script;t=0.;worst=(0,0.);s.redraw();screen=Screen(s);jump=0.;n=0;big=1.;before=(h.x,h.y)
        while started and s.script is story and t<20:
            s.advance(1/hz);t+=1/hz;n+=1
            assert math.isfinite(h.x+h.y+h.scale.v),key
            jump=max(jump,math.dist(before,(h.x,h.y))*hz);before=(h.x,h.y);big=max(big,h.scale.v)
            if move and s.suit_scene and 'fight' in s.suit_scene.extra:
                story_t=s.suit_scene.t;foe=s.suit_scene.extra['fight'].enemy(story_t);met|=bool(foe) and s.left<foe[0]<s.right and 0<foe[1]<size[1];gone=foe is None if story_t>0 else gone
                fight=s.suit_scene.extra['fight']
                if 0<=story_t<fight.leave:early=max(early,math.dist(fight.start,(h.x,h.y)));seen|=bool(foe)
                elif foe and story_t<fight.met:near=min(near,math.dist(foe[:2],(h.x,h.y))/fight.U)
            screen.frame()
            if n%(3 if move else 6)==0:worst=max(worst,(screen.wrong(),round(t,2)))
        name=f'{key} at {size[0]}x{size[1]}'
        if move:
            name=f'{" ".join(plan)} at {size[0]}x{size[1]}';check(name+' finds him at the notch until he has seen it',seen and early<30,(seen,round(early)));check(name+' does not lead him through the opponent',near>(60 if size[0]>400 else 20),round(near))
            check(name+' brings an opponent and defeats it',met and gone,(met,gone))
        check(name+' ends at the notch',started and h.mode=='rope' and not s.performing and not s.suit_scene and h.scale.v==1 and abs(h.turn.v)<.01 and math.dist((h.x,h.y),h.armour.catch_goal())<9,(started,t,h.mode,h.scale.v,h.turn.v,(h.x,h.y),h.armour.catch_goal()))
        check(name+' repaints everything it draws',worst[0]<=6,'off by %s at %s s'%worst)
        check(name+' has no jumps',jump<(size[0]*4+1500 if key in DISPLAY else 900),round(jump))
        if key in DISPLAY and size[1]>=540 and size[0]>400:check(name+(' takes nine to fourteen seconds' if move else ' takes six to nine seconds'),(9<=t<=14) if move else 6<=t<=9,round(t,2))
        s.deleteLater()
# Fights differ: the place, the opponent, how it attacks and the way it ends.
suit_battle.choose=choose;f.h.fights=[];rng=random.Random(4);fights=[choose(f.h,'iron-man',rng) for _ in range(400)]
for part,name,span in ((0,'ending',4),(1,'opponent',2),(2,'attack',1),(3,'gesture',2)):
    check(f'the same {name} does not come back at once',all(a[part] not in [b[part] for b in fights[max(0,n-span):n]] for n,a in enumerate(fights)))
check('every ending is used',{a[0] for a in fights}==set(suit_battle.MOVES))
check('everyone gets a turn, but never he himself',{a[1] for a in fights}=={*ORIGINALS,*others},{*ORIGINALS,*others}-{a[1] for a in fights})
places=[]
for n in range(40):
    random.seed(n);s=stage();s.perform('battle')
    while 'fight' not in (s.suit_scene.extra if s.suit_scene else {}):s.advance(1/30)
    places.append(s.suit_scene.extra['fight'].gate);s.clear();s.deleteLater()
xs,ys=zip(*places);check('the portal opens anywhere on the display',min(xs)<260 and max(xs)>700 and max(ys)-min(ys)>200 and all(0<a<960 and 0<b<540 for a,b in places),(min(xs),max(xs),min(ys),max(ys)))
# With several displays they take turns. He flies over, fights inside that display and comes home to his notch.
from types import SimpleNamespace
OWN,LEFT,ABOVE=(0.,0.,960.,538.),(-960.,0.,960.,480.),(0.,-540.,960.,538.)
def wide(n,move=None):
    random.seed(n);s=stage();rows=[(SimpleNamespace(name='own'),OWN),(SimpleNamespace(name='left'),LEFT),(SimpleNamespace(name='above'),ABOVE)];s.displays=lambda:rows
    if move:suit_battle.choose=lambda *_:(move,cast[n*5%len(cast)],KINDS[n%3],suit_battle.CHEERS[n%4])
    s.perform('battle')
    while 'fight' not in (s.suit_scene.extra if s.suit_scene else {}):s.advance(1/60)
    suit_battle.choose=choose
    return s,s.suit_scene.extra['fight']
f.h.arenas=[];used=[]
for n in range(9):
    s,fight=wide(n);used.append(f.h.arenas[-1]);s.clear();s.deleteLater()
check('the displays take turns',all(len(set(used[k:k+3]))==3 for k in (0,3,6)),used)
def picture_of(s,area,clip=None,onto=None):
    im=onto or QImage(int(area[2]),int(area[3]),QImage.Format_RGB32)
    with QPainter(im) as p:
        p.translate(-area[0],-area[1])
        if clip is not None:p.setClipRegion(clip)
        p.fillRect(int(area[0]),int(area[1]),int(area[2]),int(area[3]),GREY);s.paint(p)
    return im
for number,move in enumerate(suit_battle.MOVES):
    name,area=(('left',LEFT),('above',ABOVE))[number%2];f.h.arenas=[k for k in ('left','above') if k!=name]+['own'];s,fight=wide(20+number,move);h=s.hero
    inside=lambda q,m:area[0]-m<=q[0]<=area[0]+area[2]+m and area[1]-m<=q[1]<=area[1]+area[3]+m
    t=jump=worst=0;out=[];before=(h.x,h.y);s.redraw();old=s.dirty;kept=picture_of(s,area);story=s.script;n=0
    while s.script is story and t<20:
        s.advance(1/60);t+=1/60;n+=1;jump=max(jump,math.dist(before,(h.x,h.y)));before=(h.x,h.y);s.redraw();picture_of(s,area,s.dirty.united(old),kept);old=s.dirty
        z=s.suit_scene
        if z and fight.met<z.t<fight.gone and not inside((h.x,h.y),4):out.append((round(z.t,1),round(h.x),round(h.y)))
        if n%20==0:
            now,then=(im.convertToFormat(QImage.Format_Grayscale8) for im in (picture_of(s,area),kept));a,b=bytes(now.constBits()),bytes(then.constBits());worst=max(worst,0 if a==b else max(abs(x-y) for x,y in zip(a,b)))
    check(f'{move} on another display stays on it',f.h.arenas[-1]==name and inside(fight.gate,0) and not out,(f.h.arenas[-1],fight.gate,out[:2]))
    check(f'{move} there repaints everything',worst<=6,worst);check(f'{move} there has no jumps',jump<90,round(jump))
    check(f'{move} there ends at the notch',h.mode=='rope' and not s.suit_scene and h.scale.v==1 and math.dist((h.x,h.y),h.armour.catch_goal())<9 and t<17,(h.mode,h.x,h.y,round(t,1)))
    s.deleteLater()
# Artwork that cannot be drawn costs that character its turn, not Iron Man his place.
import suit_foes
broken=suit_foes.Foe.measure;suit_foes.Foe.measure=lambda *_:1/0;suit_battle.choose=lambda *_:('punch','batman','strike','fist');s=stage();s.perform('battle')
for _ in range(60):s.advance(1/30)
check('a broken opponent is replaced',s.suit_scene and s.suit_scene.extra['fight'].foe.key in ORIGINALS);suit_foes.Foe.measure=broken;suit_battle.choose=choose
# The setting and the choice of the next adventure.
s=stage();d=s.director;pool=[k for k in look.tricks if k not in ('climb','wave','swing')]
def share(level,style='Playful'):
    f.h.o.update(portalFights='Off',displayActions=level,suitBehaviour=style,suitMemory={});random.seed(5);got=Counter()
    for _ in range(600):
        k=d.choose(pool);got[k in DISPLAY]+=1
        state=suit_director.memory(f.h.o);state['recent']=(state['recent']+[k])[-8:];f.h.o['suitMemory']=state
    return got[True]/600
off,events,often=share('Off'),share('On events'),share('Often')
check('without a reason they play only on Often',off==events==0 and often>.2,(off,events,often))
check('a calm personality keeps to quiet scenes',share('Often','Calm')==0)
# Fights have their own setting: they take turns with everything else, whatever Display actions says.
def fights(level,count=60,**options):
    f.h.o.update(dict(portalFights=level,displayActions='Off',suitBehaviour='Playful',suitMemory={},battleFoes={}),**options);f.h.__dict__.pop('since_fight',None);random.seed(6)
    return ''.join('F' if d.choose(pool)=='battle' else '.' for _ in range(count))
check('Sometimes: a fight after every two adventures',fights('Sometimes')=='.F'+'..F'*19+'.',fights('Sometimes'))
check('Often: every other adventure is a fight',fights('Often')=='F.'*30 or fights('Often')=='.F'*30,fights('Often'))
check('it does not matter how often the other display actions play',fights('Sometimes',displayActions='Often')==fights('Sometimes'))
check('Off and On events: none in between','F' not in fights('Off')+fights('On events')+fights('Off',displayActions='Often'))
check('a calm personality does not fight','F' not in fights('Often',suitBehaviour='Calm'))
nobody={k:False for k,_ in roster(f.h,'iron-man')}
check('without an opponent there is no fight','F' not in fights('Often',battleFoes=nobody))
fights('Often',4);d.complete('battle');check('a fight for another reason counts too',d.choose(pool)!='battle')
# Who may come out: everyone with full artwork unless switched off, the pixel drawings only when switched on.
def faces(rows):
    f.h.o['battleFoes']=rows;f.h.fights=[];rng=random.Random(8);return {choose(f.h,'iron-man',rng)[1] for _ in range(300)}
check('only those who are selected come out',faces({**nobody,'luffy':True,'imp':True})=={'luffy','imp'})
check('a single one is enough',faces({**nobody,'zoro':True})=={'zoro'})
parts=f.h.packs.cast['fern'].parts;f.h.packs.cast['fern'].parts=None
check('pixel drawings stay out until they are switched on','fern' not in faces({}) and 'fern' in faces({'fern':True}));f.h.packs.cast['fern'].parts=parts
check('a damaged choice is ignored',faces('x')==faces({'imp':'x'})==faces({}));f.h.o['battleFoes']={}
# The picker in the settings: one row, however many characters there are, and a list that scrolls when it is opened.
from foe_picker import FoePicker
import copy
def picker(more):
    for n in range(more):
        k=copy.copy(f.h.packs.cast['moko']);k.id=f'copy{n}';k.name=f'Copy {n}';f.h.packs.cast[k.id]=k
    w=FoePicker(f.h);w.changed.connect(lambda rows:f.h.o.update(battleFoes=rows));w.show();return w
few=picker(0);small=few.sizeHint().height();few.unfold(True);full=few.sizeHint().height();few.close()
w=picker(80);check('the closed picker is one small row for any number',w.sizeHint().height()==small<60,(small,w.sizeHint().height()))
w.unfold(True);check('the open list does not grow with the collection',w.sizeHint().height()==full<480,(full,w.sizeHint().height()));check('it scrolls',w.scroll.widget().height()>w.scroll.height())
w.find.setText('copy 7');check('the search narrows it',{w.tiles.names[k] for k in w.tiles.keys}=={'Copy 7',*(f'Copy {n}' for n in range(70,80))},w.tiles.keys)
w.nobody.clicked.emit();check('select none switches off only those shown',f.h.o['battleFoes']=={k:False for k in w.tiles.keys} and 'imp' in w.on,f.h.o['battleFoes'])
w.find.setText('nobody here');w.tiles.all(True);check('a search without a match changes nothing',len(f.h.o['battleFoes'])==11)
w.unfold(False);check('closing clears the search',len(w.tiles.keys)==len(w.tiles.every));w.close()
for n in range(80):del f.h.packs.cast[f'copy{n}']
f.h.o['battleFoes']={}
# What an opponent does: it comes, taunts, attacks twice and takes a hit before the end, and it looks different each time.
from suit_foes import Foe
def picture(foe,act,u,clip):
    image=QImage(500,500,QImage.Format_ARGB32_Premultiplied);image.fill(0)
    with QPainter(image) as p:p.translate(250,250);foe.draw(p,1.,act,u,clip)
    return bytes(image.constBits())
s=stage()
for key in cast:
    foe=Foe(s,key);kind=next(iter(foe.moves));clip=foe.moves[kind][0]
    check(f'{key} moves in every part of a fight',len({picture(foe,*a) for a in (('walk',.5,None),('taunt',.5,foe.taunt()),('guard',.5,None),(kind,.2,clip),(kind,.55,clip),('hurt',.3,None))})==6)
for n in range(12):
    s=stage();random.seed(40+n);s.perform('battle')
    while 'fight' not in (s.suit_scene.extra if s.suit_scene else {}):s.advance(1/30)
    fight=s.suit_scene.extra['fight'];acts=[a[2] for a in fight.acts]
    if not (acts[0]=='look' and 'walk' in acts[:acts.index('taunt')] and acts.index('taunt')<min(acts.index(a) for a in acts if a in KINDS) and sum(a in KINDS for a in acts)>=2 and 'hurt' in acts and fight.fall>fight.T):bad.append('acts');print('FAIL acts',acts)
    s.clear();s.deleteLater()
s=stage();d=s.director
# Each real event starts its own action, once.
import time
from types import SimpleNamespace
def after(change,**options):
    f.h.o.update(dict(displayActions='On events',portalFights='On events',suitBehaviour='Playful',suitMemory={},react=True,chill='Automatic'),**options)
    f.h.idle=0;f.h.timer.until=0;f.h.relay.items=[];s=stage();s.hovers=True;d=s.director;kept=f.h.cast.stage,f.h.o['character'];f.h.cast.stage=s;f.h.o['character']='iron-man'
    played=[];s.perform=lambda k:played.append(k) or True;s.isVisible=lambda:True
    try:
        for step in (lambda:None,*change):
            step();s.clock+=8;d.step(.1);s.clock+=.3;d.step(.1)
    finally:f.h.cast.stage,f.h.o['character']=kept
    # Starting a timer has its own small scene.
    return [k for k in played if k!='focus_mode']
def timer(v):f.h.timer.until=v
def idle(v):f.h.idle=v
ask=SimpleNamespace(kind='ask',source='Claude Code')
check('a finished timer: a fight',after((lambda:timer(time.time()+.01),lambda:(time.sleep(.05),timer(0))))==['battle'])
check('a finished timer with fights off: nothing',after((lambda:timer(time.time()+.01),lambda:(time.sleep(.05),timer(0))),portalFights='Off')==[])
check('a finished timer with only fights on: a fight',after((lambda:timer(time.time()+.01),lambda:(time.sleep(.05),timer(0))),displayActions='Off')==['battle'])
check('a timer stopped early: nothing',after((lambda:timer(time.time()+900),lambda:timer(0)))==[])
check('Claude Code needs you: the HUD',after((lambda:f.h.relay.items.append(ask),lambda:None))==['hud'])
check('a meeting is near: the HUD',after((lambda:f.h.handy.meet.told.add((1,'x')),))==['hud'])
check('back after a long absence: the suit-up',after((lambda:idle(1000),lambda:idle(0)))==['suit_up'])
check('back after a short one: a greeting',after((lambda:idle(200),lambda:idle(0)))==['wake_up'])
check('Off keeps the small scenes only',after((lambda:idle(1000),lambda:idle(0)),displayActions='Off')==['wake_up'])
f.h.timer.until=0;f.h.idle=0;f.h.relay.items=[ask]
from suit_display import readings
check('the HUD says who needs you',('Claude Code','Needs you',None) in readings(f.h));f.h.relay.items=[]
f.h.o.update(displayActions='On events',suitBehaviour='Playful',suitMemory={'energy':50});d.complete('time_check');check('a gesture costs no energy',suit_director.memory(f.h.o)['energy']==50)
f.h.o.update(system=True,power=True);names=[r[0] for r in readings(f.h)];check('the HUD shows measured values',{'Processor','Memory','Battery'}<=set(names),names)
f.h.o.update(system=False,power=False);names=[r[0] for r in readings(f.h)];check('it leaves out what is switched off',not {'Processor','Memory','Battery'}&set(names),names)
f.h.load=(0,0);f.h.o['system']=True;check('and what has not been measured yet','Processor' not in [r[0] for r in readings(f.h)])
s.deleteLater();f.close();crew.cleanup();print('Iron Man display actions pass' if not bad else f'{len(bad)} failed');finish(bool(bad))
