"""Render chapters directly from four simultaneous Drift stages per actor."""
from pathlib import Path
import sys,os,math,random,subprocess
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engineer_preview import (QApplication,Theatre,Character,ROOT,fonts,Qt,QColor,
     label,QPainter,QImage,QRectF,QRadialGradient,QPointF,portrait)
from suit_fx import tile,line
from stories import SLOTS,profile,PACKS,module
from suit_show import SCENES
from PySide6.QtGui import QPainterPath,QRegion,QBitmap
import json

from engineer_preview import ORDER
TEMP=ROOT/'dist'/'motion-lab'/'cast'
LEFT=Qt.AlignLeft|Qt.AlignVCenter
RIGHT=Qt.AlignRight|Qt.AlignVCenter
RES=(1280,832)
FPS=60
SECS=6


def ff(*args):
    return ['ffmpeg','-v','error','-y',*map(str,args)]


def camera(app,actor,key):
    """Compute one stable camera per clip from its actual painted bounds."""
    trial=Panel(app,actor,key,True)
    bounds=QRegion()
    im=QImage(480,290,QImage.Format_ARGB32_Premultiplied)
    for i in range(SECS*FPS):
        trial.step()
        if i%12:continue
        trial.t.stage.loose.clear()
        im.fill(0)
        with QPainter(im) as p:
            p.setRenderHint(QPainter.Antialiasing)
            trial.t.stage.paint(p)
        bounds+=QRegion(QBitmap.fromImage(im.createAlphaMask()))
    r=bounds.boundingRect()
    cam=min(2.6 if actor.body!='climber' else 2.32,574/max(1,r.width()),274/max(1,267-r.top()))
    mid=r.center().x()
    return max(1.34,cam),mid


class Panel:
    def __init__(self,app,actor,key,trial=False):
        self.t=t=Theatre(app.primaryScreen())
        t.actor=actor
        t.hub.o['character']=actor.id
        t.start(key)
        self.key=key
        self.iron=actor.id=='iron-man'
        self.title=SCENES[key] if self.iron else profile(actor.id)[2][SLOTS.index(key)]
        self.name=actor.name
        self.colour='#fcb283' if self.iron else profile(actor.id)[1]
        if not self.iron:
            for _ in range(110):
                t.tick(1/FPS)
                if t.stage.suit_scene and t.stage.suit_scene.t>=0:break
            t.stage.loose.clear()
            self.cx=t.stage.suit_scene.base[0]
        else:
            self.cx=285 if key=='heist' else 252
        self.cam=1.61
        self.cy=267-9 if not self.iron or key=='heist' else 144
        if not self.iron and not trial:
            self.cam,self.cx=camera(app,actor,key)
            self.cy=267
        self.time=0.
        self.bg=QImage(619,318,QImage.Format_RGB32)
        with QPainter(self.bg) as p:
            p.fillRect(self.bg.rect(),QColor('#141f31'))
            bg=QRadialGradient(309,230,392)
            highlight=QColor(self.colour);highlight.setAlpha(34)
            bg.setColorAt(0,highlight)
            bg.setColorAt(.74,QColor(26,42,67,210))
            bg.setColorAt(1,QColor('#121c2c'))
            p.fillRect(self.bg.rect(),bg)
            r=random.Random(11)
            for _ in range(42):
                p.fillRect(QRectF(r.randint(2,617),r.randint(1,303),1.1,1.1),
                           QColor(191,223,255,r.randint(20,115)))

    def step(self):
        self.t.tick(1/FPS)
        self.time+=1/FPS

    def draw(self,p,j,by_name=False):
        s=self.t.stage
        p.save()
        p.translate(15+631*(j%2),83+370*(j//2))
        p.save()
        clip=QPainterPath()
        clip.addRoundedRect(QRectF(0,0,619,318),15,15)
        p.setClipPath(clip,Qt.IntersectClip)
        p.drawImage(0,0,self.bg)
        p.translate(309.5,284 if self.cy>190 else 175)
        p.scale(self.cam,self.cam)
        p.translate(-self.cx,-self.cy)
        line(p,-80,s.floor,590,s.floor,'#4b6889',.7)
        s.paint(p)
        p.restore()
        title=(self.name+'   /   ' if by_name else '')+self.title
        label(p,9,319,573,43,title,19,'#f0f6ff',True,LEFT)
        label(p,546,319,58,43,('01','02','03','04')[j],16,self.colour,True,RIGHT)
        p.restore()


class Board:
    def __init__(self,app,idx):
        self.idx=idx
        self.key=key=ORDER[idx]
        random.seed(187+idx)
        self.actor=actor=Character(ROOT/'characters'/key)
        self.role=profile(key)[0] if key!='iron-man' else 'Flight systems engineer'
        self.clips=[Panel(app,actor,k) for k in
                   (SLOTS if key!='iron-man' else ('workshop','heist','foam','orrery'))]
        self.fill=self.clips[0].colour

    def step(self):
        for c in self.clips:c.step()

    def draw(self,p):
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.fillRect(QRectF(0,0,*RES),QColor('#0c1321'))
        t=self.clips[0].time+.2
        name=self.actor.name
        label(p,26,0,184,78,'DRIFT     /     CAST',17,self.fill,True,LEFT)
        portrait(p,self.actor,224,61,3.25,t*4,math.sin(t*2),[],t,1,None,{'suit_pitch':.5})
        label(p,269,0,445,78,name,28,'#f3f9ff',True,LEFT)
        label(p,704,0,417,78,self.role,20,'#b9c9dc',False,RIGHT)
        label(p,1123,0,129,78,f'{self.idx+1:02}  /  28',18,self.fill,True,RIGHT)
        for j,c in enumerate(self.clips):c.draw(p,j)
        p.fillRect(QRectF(0,828,1280*((t-.2)/SECS),4),QColor(self.fill))


def chapter(app,idx,proof=False):
    b=Board(app,idx)
    canvas=QImage(*RES,QImage.Format_RGB32)
    if proof:
        for _ in range(198):b.step()
        with QPainter(canvas) as p:b.draw(p)
        canvas.save(str(TEMP/(b.key+'.png')))
        return
    proc=subprocess.Popen(ff('-f','rawvideo','-pix_fmt','bgr0','-s','1280x832','-r',FPS,'-i','-',
                        '-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
                        '-c:v','libx264','-crf',15,'-g',60,'-preset','veryfast','-threads',4,
                        '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
                        TEMP/(b.key+'.mp4')),stdin=subprocess.PIPE)
    try:
        for n in range(SECS*FPS):
            b.step()
            with QPainter(canvas) as p:b.draw(p)
            proc.stdin.write(canvas.constBits())
    finally:
        proc.stdin.close()
        if proc.wait():raise RuntimeError(b.key)


def join(dest):
    meta=[';FFMETADATA1']
    clips=[]
    for i,k in enumerate(ORDER):
        name=json.loads((ROOT/'characters'/k/'character.json').read_text('utf-8-sig'))['name']
        meta+=['[CHAPTER]','TIMEBASE=1/60',f'START={i*360}',f'END={(i+1)*360}',f'title={name}']
        clips.append(f"file '{k}.mp4'")
    (TEMP/'reel.ffmeta').write_text('\n'.join(meta)+'\n','utf8')
    (TEMP/'reel.txt').write_text('\n'.join(clips)+'\n','utf8')
    subprocess.run(ff('-f','concat','-safe',0,'-i',TEMP/'reel.txt','-i',TEMP/'reel.ffmeta',
                      '-map','0:v','-map_metadata',1,'-map_chapters',1,'-c','copy','-movflags','+faststart',
                      dest/'Meet-the-cast.mp4'),check=True)


if __name__=='__main__':
    app=QApplication([])
    fonts(app)
    TEMP.mkdir(parents=True,exist_ok=True)
    dest=Path(sys.argv[1])
    dest.mkdir(parents=True,exist_ok=True)
    for idx,k in enumerate(ORDER):
        if len(sys.argv)>2 and k not in sys.argv[2:] and 'all' not in sys.argv:continue
        chapter(app,idx,'proof' in sys.argv)
        app.processEvents()
        print(k,flush=True)
    if len(sys.argv)==2 or 'join' in sys.argv:join(dest)
