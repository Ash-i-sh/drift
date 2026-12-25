"""A finished character folder in the app's own stage, with the app's own physics.

    python show.py film  ME/characters/me [ME/show.mp4]          light and dark desktop, real size and three times
    python show.py film  ME/characters/me ME/look still 3 9.5    only these moments, as pictures in ME/look
    python show.py sheet ME/characters/me [ME/sheet.png]         every row, and at the size it has on the desktop

It copies the app into ME/app-now first (every time, the files that have changed), so nothing of a running Drift is touched.
It starts itself again with Drift's own Python, or with this one if there is no toolchain folder (then PySide6 must be installed)."""
import os,sys,subprocess,shutil
from pathlib import Path
sys.path.insert(1,str(Path(__file__).resolve().parents[1]))
import where
DRIFT=where.ROOT;PY=DRIFT/'toolchain/py/python.exe'
if not PY.is_file():PY=Path(sys.executable)
def outside():
    a=sys.argv[1:]
    if len(a)<2 or a[0] not in ('film','sheet') or not (Path(a[1])/'character.json').is_file():sys.exit(__doc__)
    who=Path(a[1]).resolve();me=who.parent.parent;copy=me/'app-now';copy.mkdir(exist_ok=True)
    for f in (DRIFT/'app').rglob('*'):
        if '__pycache__' in f.parts or not f.is_file():continue
        g=copy/f.relative_to(DRIFT/'app');s=f.stat()
        if g.is_file() and g.stat().st_size==s.st_size and abs(g.stat().st_mtime-s.st_mtime)<2:continue
        g.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,g)
    out=a[2] if len(a)>2 else str(me/('show.mp4' if a[0]=='film' else 'sheet.png'))
    where.fonts();env={**os.environ,'QT_QPA_PLATFORM':'offscreen','PYTHONDONTWRITEBYTECODE':'1','DRIFT_SHOW':str(copy)}
    sys.exit(subprocess.call([str(PY),str(Path(__file__).resolve()),a[0],str(who),str(Path(out).resolve()),*a[3:]],env=env))
if 'DRIFT_SHOW' not in os.environ:outside()
import collections,json,math,random,time,types
sys.path.insert(0,os.environ['DRIFT_SHOW']);sys.dont_write_bytecode=True
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF,QRect,QRectF,Qt
from PySide6.QtGui import QColor,QFont,QImage,QPainter,QPainterPath
app=QApplication([]);mode,who,out,*rest=sys.argv[1:];WIDE,HIGH,FPS=3600,298,30
import native
native.overlay=lambda w:None;native.lift=lambda w:None;native.area=lambda s:QRect(0,0,WIDE,HIGH+2);native.tops=lambda *a:[];native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False)
import cast,living,plays,real
class Pointer:      # nobody's mouse
    @staticmethod
    def pos():return QPointF(-9000,-9000).toPoint()
cast.QCursor=plays.QCursor=Pointer;clock=[1000.];base=time.time();time.perf_counter=lambda:clock[0];time.time=lambda:base+clock[0];random.seed(5)
try:raw=json.loads((Path(who)/'parts/parts.json').read_text('utf-8'));real.checked(raw,Path(who)/'parts') if hasattr(real,'checked') else None
except Exception as e:print('the app refuses parts.json:',e)
look=cast.Character(Path(who))
if not look.parts or not look.parts.living:print('the app does not take these pictures as a living body');sys.stdout.flush();os._exit(1)
class Island:
    name='show';zoom=1
    def __init__(self):self.scr=app.primaryScreen()
    def island(self):return QRect(WIDE//2-100,0,200,32)
    def placement(self):return ('Top',)
    def isVisible(self):return True
    def card(self,*a,**k):pass
def hub():
    packs=types.SimpleNamespace(now=None,outfit=None,cast={look.id:look});packs.castmates=lambda l:[];h=types.SimpleNamespace(o=dict(adventure='Never',sceneDialogue=True,react=True,motion=True),packs=packs,words=None,windows={},quiet=False,idle=0,word='');h.expression=lambda view='':h.word;h.calm=lambda:False;h.tops=lambda s:[];h.refresh=lambda:None;h.save=lambda:None
    def bad(l,ex,stage=None):raise ex
    h.cast=types.SimpleNamespace(stage=None,unfit=bad,scenes=types.SimpleNamespace(window=None));return h
def quiet():
    while True:yield 1.
def long(row,most=4.2,least=1.):
    m=look.parts.motion.get(row,());return max(least,min(most,len(m)/look.parts.pace.get(row,10.))) if m else 0.
class Take:
    """What happens, one thing after the other: (seconds, name, what happens at the start, what happens every step)."""
    def __init__(self):
        self.s=s=cast.Stage(hub(),Island(),look);s.timer.stop();s.begin(quiet());s.think=lambda:None;s.len.to=s.want=max(look.length,84.);self.seen=collections.Counter();self.x=WIDE/2
        for _ in range(420):self.step()
        h=s.hero;m=look.parts.motion;self.plan=[]
        def add(sec,name,begin=None,each=None):self.plan.append((sec,name,begin,each))
        def to(v):s.len.to=v
        def doing(n):h.doing=n
        def word(w):h.doing='';s.h.word=w
        def push(v):s.gvx+=v
        def aim(t):
            a=math.radians(65-55*math.cos(t/1.5*math.tau));h.aim((h.x+200*math.sin(a),h.y+200*math.cos(a)))
        add(min(3.,long('hang')),'hanging')
        add(1.3,'up the rope',lambda:to(s.want*.5));add(1.7,'down again',lambda:to(s.want*1.1));add(.5,'',lambda:to(s.want))
        for n,title in (('greeting','waving'),('cheer','glad')):
            if n in m:add(long(n),title,lambda n=n:doing(n))
        for n,title,w in (('music','music','music'),('eat','eating','eat'),('work','working','tasks'),('worried','worried','rain'),('nap','nap','nap')):
            if n in m:add(long(n,3.2),title,lambda w=w:word(w))
        for n,a in look.own.items():
            if a['place']!='floor':add(long(n,4.6)*min(2,a['times']),a['title'],lambda n=n:(word(''),doing(n)));add(.4,'',lambda:doing(''))
        add(1.5,'aiming',lambda:word(''),lambda t:aim(t))
        add(1.2,'pulled aside',lambda:(h.stand('stand'),push(560.)));add(1.4,'',lambda:push(300.))
        add(1.2,'letting go',lambda:s.release((90,-140)));add(min(2.4,long('idle')),'standing')
        def go(v):
            h.running=True;h.face=1;h.act=''
            self.fast=v
        def run(t):h.running=True;h.vx+=(self.fast-h.vx)*.1
        def stop():h.running=False;h.act=''
        add(1.5,'walking',lambda:go(95),run);add(1.6,'running',lambda:go(185),run)
        for n,a in look.own.items():
            if a['place']=='floor':
                def act(n=n):stop();h.act=n
                add(.35,'',stop);add(long(n,4.6)*min(2,a['times']),a['title'],act)
        def pose(n):stop();h.stand(n)
        add(.9,'offering',lambda:pose('pour'));add(1.1,'glad',lambda:pose('cheer'));add(.8,'striking',lambda:pose('punch'));add(.8,'',lambda:pose('stand'));self.end=sum(p[0] for p in self.plan)
    def step(self):
        s=self.s;clock[0]+=1/60;s.advance(1/60);h=s.hero;self.x+=(h.x+h.vx*.02-self.x)*.13
        if h.mode!='x':living.frame(h)
        self.seen[h.moves.name]+=1
    def run(self):
        """Every moment of the film: (second, what is going on)."""
        t=0.
        for sec,name,begin,each in self.plan:
            if begin:begin()
            a=0.
            while a<sec-1e-6:
                for _ in range(2):
                    if each:each(a)
                    self.step();a+=1/60
                yield t,name;t+=1/FPS
    def paint(self,p,w,h,z,dark):
        """A piece of the desktop, w by h pixels, z times as big, the character in its middle."""
        s=self.s;p.save();p.setClipRect(QRectF(0,0,w,h));p.fillRect(QRectF(0,0,w,h),QColor('#14161c' if dark else '#eef0f4'));p.scale(z,z);off=self.x-w/z/2;p.setPen(Qt.NoPen);p.setBrush(QColor(255,255,255,16) if dark else QColor(20,30,60,20))
        for i in range(int(off//24),int((off+w/z)//24)+2):
            for j in range(1,13):p.drawEllipse(QPointF(i*24-off,j*24),.9,.9)
        p.fillRect(QRectF(0,HIGH,w/z,6),QColor('#262a35' if dark else '#d4d8e2'));p.translate(-off,0);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform);s.paint(p);n=QPainterPath();r=s.i.island();n.addRoundedRect(QRectF(r).adjusted(0,-20,0,0),12,12);p.fillPath(n,QColor('#000000'));p.restore()
    def picture(self,label):
        W,H=1680,912;im=QImage(W,H,QImage.Format_RGB32);im.fill(QColor('#000000'));p=QPainter(im)
        for k,dark in enumerate((False,True)):
            p.save();p.translate(k*W/2,0);self.paint(p,220,304,1,dark);p.fillRect(QRectF(0,304,220,H-304),QColor('#14161c' if dark else '#eef0f4'));p.setPen(QColor('#8a90a0'));p.setFont(QFont('Segoe UI',11));p.drawText(QRectF(14,318,200,22),'real size');p.setPen(QColor('#c9ced8' if dark else '#40465a'));p.setFont(QFont('Segoe UI',13));p.drawText(QRectF(14,344,200,60),Qt.TextWordWrap,label);p.translate(221,0);self.paint(p,W/2-221,912,3,dark);p.restore()
        p.end();return im
def film(stills):
    k=Take();pipe=None
    if stills:Path(out).mkdir(parents=True,exist_ok=True)
    else:pipe=subprocess.Popen([where.ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','1680x912','-r',str(FPS),'-i','-','-threads','4','-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
    order=[];want=[float(v) for v in stills]
    for t,label in k.run():
        name=k.s.hero.moves.name
        if not order or order[-1][1]!=name:order.append((round(t,2),name))
        if pipe:shot=k.picture(label);pipe.stdin.write(bytes(shot.constBits()))   # shot must live until it is written
        elif any(abs(t-v)<.51/FPS for v in want):k.picture(label).save(f'{out}/{t:05.2f}.png')
    if pipe:pipe.stdin.close();pipe.wait();print(out,os.path.getsize(out)//1024,'KB')
    print(f'{k.end:.1f} seconds; rows as the app picked them:',' '.join(f'{a}:{b}' for a,b in order));print('rows not in the film:',' '.join(sorted(set(look.parts.motion)-set(k.seen))))
def sheet():
    doc=json.loads((Path(who)/'parts/parts.json').read_text('utf-8'));m=look.parts.motion;names=[n for n in m if n in doc['pace']];u=look.unit;z=1.2*3/u*(.85 if look.unit*30>100 else 1);cols=12;cw,ch=27*u*z,33*u*z;left=120;im=QImage(round(left+cols*cw),round(56+len(names)*ch+2*190),QImage.Format_RGB32);im.fill(QColor('#dfe3ea'));p=QPainter(im);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform);p.setFont(QFont('Segoe UI',13));p.setPen(QColor('#20242e'));p.drawText(QRectF(12,10,1200,34),f'{look.name}: every row, twelve moments each; at the bottom at real size')
    for r,name in enumerate(names):
        row=m[name];y=56+r*ch;p.setPen(QColor('#20242e'));p.setFont(QFont('Segoe UI',9));title=look.own.get(name,{}).get('title','');p.drawText(QRectF(8,y+ch/2-30,left-12,70),Qt.TextWordWrap,f'{name}\n{title}\n{len(row)} at {look.parts.pace.get(name,10):.0f}')
        for c in range(cols):
            key=row[round(c*(len(row)-1)/(cols-1))];p.save();p.translate(left+(c+.5)*cw,y+ch*.60);p.scale(u*z,u*z);look.parts.draw(p,key);p.restore()
    y=56+len(names)*ch;W=im.width();real_=[]
    for name in names:row=m[name];real_+=[row[len(row)//4],row[len(row)*3//5]] if len(names)<14 else [row[len(row)*2//5]]
    for k,dark in enumerate((False,True)):
        p.fillRect(QRectF(0,y+k*190,W,190),QColor('#14161c' if dark else '#ffffff'));many=max(1,int(W//(26*u)));show=(real_[k*many:(k+1)*many] or real_[:many]) if len(real_)>many else real_
        for i,key in enumerate(show):p.save();p.translate((i+.5)*W/max(1,len(show)),y+k*190+112);p.scale(u,u);look.parts.draw(p,key);p.restore()
    p.end();im.save(out);print(out,im.width(),im.height())
if mode=='film':film(rest[1:] if rest[:1]==['still'] else [])
else:sheet()
sys.stdout.flush();os._exit(0)
