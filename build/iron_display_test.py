"""Iron Man between and during his display actions: he hovers, every action ends at the notch, nothing is drawn outside
the area that is repainted, and the Display actions setting decides how often they happen."""
import math,os,random,sys
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from collections import Counter
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QImage,QPainter
from cast import Stage
from film import Film,finish
from suit_show import DISPLAY,SCENES
from suit_idle import GESTURES
import suit_director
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
for key in (*DISPLAY,*GESTURES):
    for size,x,face,hz in (((960,540),480,1,30),((1280,720),300,-1,30),((316,560),158,1,30)):
        random.seed(3);s=stage(size,x,face);h=s.hero;started=s.perform(key);story=s.script;t=0.;worst=(0,0.);s.redraw();screen=Screen(s);jump=0.;n=0;big=1.;before=(h.x,h.y)
        while started and s.script is story and t<14:
            s.advance(1/hz);t+=1/hz;n+=1
            assert math.isfinite(h.x+h.y+h.scale.v),key
            jump=max(jump,math.dist(before,(h.x,h.y))*hz);before=(h.x,h.y);big=max(big,h.scale.v)
            screen.frame()
            if n%6==0:worst=max(worst,(screen.wrong(),round(t,2)))
        name=f'{key} at {size[0]}x{size[1]}'
        check(name+' ends at the notch',started and h.mode=='rope' and not s.performing and not s.suit_scene and h.scale.v==1 and abs(h.turn.v)<.01 and math.dist((h.x,h.y),h.armour.catch_goal())<9,(started,t,h.mode,h.scale.v,h.turn.v,(h.x,h.y),h.armour.catch_goal()))
        check(name+' repaints everything it draws',worst[0]<=6,'off by %s at %s s'%worst)
        check(name+' has no jumps',jump<(size[0]*4+1500 if key in DISPLAY else 900),round(jump))
        if key in DISPLAY and size[1]>=540 and size[0]>400:check(name+' takes six to nine seconds',6<=t<=9,round(t,2))
        s.deleteLater()
# The setting and the choice of the next adventure.
s=stage();d=s.director;pool=[k for k in look.tricks if k not in ('climb','wave','swing')]
def share(level,style='Playful'):
    f.h.o.update(displayActions=level,suitBehaviour=style,suitMemory={});random.seed(5);got=Counter()
    for _ in range(600):
        k=d.choose(pool);got[k in DISPLAY]+=1
        state=suit_director.memory(f.h.o);state['recent']=(state['recent']+[k])[-8:];f.h.o['suitMemory']=state
    return got[True]/600
off,events,often=share('Off'),share('On events'),share('Often')
check('without a reason they play only on Often',off==events==0 and often>.2,(off,events,often))
check('a calm personality keeps to quiet scenes',share('Often','Calm')==0)
# Each real event starts its own action, once.
import time
from types import SimpleNamespace
def after(change,**options):
    f.h.o.update(dict(displayActions='On events',suitBehaviour='Playful',suitMemory={},react=True,chill='Automatic'),**options)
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
check('a finished timer: the beam',after((lambda:timer(time.time()+.01),lambda:(time.sleep(.05),timer(0))))==['flyby'])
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
s.deleteLater();f.close();print('Iron Man display actions pass' if not bad else f'{len(bad)} failed');finish(bool(bad))
