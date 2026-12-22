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
# The effects on their own.
def image(show):
    a=QImage(W,H,QImage.Format_RGB32);a.fill(QColor('#7a8494'))
    with QPainter(a) as p:p.setRenderHint(QPainter.Antialiasing);show.paint(p)
    return a
def grey(a):a=a.convertToFormat(QImage.Format_Grayscale8);return bytes(a.constBits())
blank=grey(image(type('Nothing',(),{'paint':lambda self,p:None})()))
still=lambda t:(-500.,-500.)
circle=lambda t:(W/2+260*math.cos(t*2),H/2+150*math.sin(t*3))
for key,kind in KINDS.items():
    for seed in (1,2,3):
        show=kind(W,H,seed);outside=drawn=0
        for n in range(int(show.life*30)):
            show.step(1/30,circle(n/30))
            if n%15:continue
            now=grey(image(show));area=show.region();drawn+=now!=blank
            if now!=blank:
                a=image(show)
                with QPainter(a) as p:p.setClipRegion(area);p.fillRect(a.rect(),QColor('#7a8494'))
                outside=max(outside,max(abs(x-y) for x,y in zip(grey(a),blank)))
        check(f'{key} {seed} is visible',drawn>12,drawn);check(f'{key} {seed} reports everything it paints',outside<=2,outside)
        last=grey(image(show));check(f'{key} {seed} fades out completely',max(abs(x-y) for x,y in zip(last,blank))<14,max(abs(x-y) for x,y in zip(last,blank)))
def play(key,where,seed=4):
    show=KINDS[key](W,H,seed)
    for n in range(int(show.life*60)-60):show.step(1/60,where(n/60))
    return show
check('bubbles pop at the pointer',play('bubbles',circle).count>3 and play('bubbles',still).count==0)
a,b=KINDS['planes'](W,H,4),KINDS['planes'](W,H,4);close=[1e9,1e9]
for n in range(600):
    a.step(1/60,(W/2,H/2));b.step(1/60,still(0))
    for i,s in enumerate((a,b)):close[i]=min([close[i],*(math.dist((x,y),(W/2,H/2)) for _,x,y,_,_ in s.flying())])
check('planes swerve around the pointer',close[0]>close[1]+12,close)
r=KINDS['ribbon'](W,H,1)
for n in range(90):r.step(1/60,(200+n*4,300))
check('the ribbon follows the pointer',math.dist(r.tip,(200+89*4,300))<60,r.tip)
check('the same seed plays the same show',grey(image(play('stars',still,7)))==grey(image(play('stars',still,7))))
s=Stroke();hits=[s.move(100+30*math.sin(n*.5),True,n/30) for n in range(60)];check('a stroke is noticed once',sum(hits)==1,sum(hits))
s=Stroke();check('passing over is not a stroke',not any(s.move(n*4.,True,n/30) for n in range(60)))
# With companions of every kind.
def stage(look):
    s=Stage(f.h,f.i,look);s.resize(W,H);s.left,s.right,s.floor=0,W,H-2;s.anchor=lambda:(480.,31.);s.gx,s.gy=480.,31+s.want;s.len.snap(s.want);s.join();s.hang();s.next=1e9;s.pointer=lambda:circle(s.clock)
    for _ in range(30):s.advance(1/60)
    return s
def settled(s):return s.hero.mode=='rope' and not s.performing and not s.things and s.spectacle is None and math.dist((s.gx,s.gy),(480,31+s.want))<45
kinds={}
for k,look in f.h.packs.cast.items():kinds.setdefault((look.body,bool(look.upright),len(look.clips)>0,bool(armour.layers(look))),look)
for look in kinds.values():
    for key in PLAY:
        random.seed(6);s=stage(look);start=s.perform(key);t=0;ball=None;throws=0;back=0;low=0
        while s.performing and t<75:
            if key=='fetch':
                ball=ball or next((a for a in s.things if a.grab),None)
                if ball and s.hero.mode=='floor' and throws<2 and not ball.held and ball.landed and t>2.5+throws*9:
                    # Pick it up and throw it, as the mouse does.
                    ball.held=True;s.grab=ball;ball.y-=160;ball.vx,ball.vy=(420 if throws else -420),-260
                    for _ in range(6):s.advance(1/60)
                    ball.held=False;s.grab=None;throws+=1;before=ball.vy
                if ball and throws and ball.vy<-600:back+=1
            s.advance(1/60);t+=1/60
            assert math.isfinite(s.hero.x+s.hero.y),(look.id,key)
        for _ in range(150):s.advance(1/60)
        check(f'{look.id}: {PLAY[key]} ends at its place',bool(start) and settled(s),(start,round(t,1),s.hero.mode,s.performing,len(s.things),(round(s.gx),round(s.gy),s.want)))
        if key=='fetch':check(f'{look.id}: the ball comes back',throws==2 and back>0,(throws,back))
        s.deleteLater()
# The mouse.
def mouse(s,kind,x,y,button=Qt.LeftButton):
    return QMouseEvent(kind,QPointF(x,y),QPointF(x,y),button,button if kind!=QEvent.MouseMove else Qt.NoButton,Qt.NoModifier)
look=next(iter(kinds.values()));s=stage(look);h=s.hero
for n in range(40):s.mouseMoveEvent(mouse(s,QEvent.MouseMove,h.x+24*math.sin(n*.6),h.y,Qt.NoButton));s.advance(1/30)
check('stroking with the mouse gives hearts',len(s.things)==5,len(s.things))
for _ in range(180):s.advance(1/60)
check('the hearts go away',not s.things)
s.mousePressEvent(mouse(s,QEvent.MouseButtonPress,h.x,h.y));s.mouseReleaseEvent(mouse(s,QEvent.MouseButtonRelease,h.x,h.y));check('one click waves',s.playing=='wave' or s.lasttrick=='wave')
s.mouseDoubleClickEvent(mouse(s,QEvent.MouseButtonDblClick,h.x,h.y));s.advance(1/60);check('two clicks bring the ball',s.lasttrick=='fetch' and any(a.grab for a in s.things))
m=screen_play.menu(s);check('the menu offers everything and the settings',[a.text() for a in m.actions() if a.text()]==[*PLAY.values(),'Companion settings…'])
f.h.o['screenPlay']='When asked';check('the setting has a default',__import__('core').defaults['screenPlay']=='Sometimes')
f.close();print('FAILED: %d'%len(bad) if bad else 'Playing with a companion works');finish(bool(bad))
