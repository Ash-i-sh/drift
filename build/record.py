"""Records every clip the website and the README use. python build/record.py [names]"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent))
from film import *
A=Path('website/assets');want=sys.argv[1:] if __name__=='__main__' else ['nothing']
def music(f,at=9):
    f.h.studio.forced=True;f.h.studio.ambient.offset=at;f.h.studio.ambient.start=time.monotonic();f.h.studio.ambient.playing=True;f.i.refresh()
def week(f):
    """Example focus minutes for the past days."""
    today=dt.date(2026,12,14);f.h.o['daily']=2
    for n,m in enumerate((35,50,75,25,90,40,50)):f.h.o['focuslog'][(today-dt.timedelta(6-n)).isoformat()]=m*60
def scene(fn):
    if not want or fn.__name__ in want:fn()
def poster(path,at):
    """A frame of a clip, shown until it plays."""
    subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f'{at:.2f}','-i',str(path),'-frames:v','1','-q:v','4',str(Path(path).with_suffix('.jpg'))],check=True)
def alert_frame(f):
    """Qt's offscreen display can be narrower than the recording canvas."""
    i=f.i
    i.signal_geometry=lambda:(QRect(0,0,*f.size),QRectF(f.focus-i.w/2,0,i.w,i.ht).toAlignedRect(),1.)
@scene
def notch():
    """The README introduction, recorded against the desktop wallpaper."""
    f=Film(size=(1060,410),zoom=2,fps=30,focus=423,backdrop=A/'dusk.jpg',
           season='Off',updates='Off',themeSync=False,claude=False)
    alert_frame(f)
    S=f.h.Signal;music(f);f.run(.9,False)
    f.record(Path('media')/'notch.webp')
    f.run(2.4)
    f.open('Home');f.run(.9);f.run(4)
    f.open('');f.run(.8)
    f.h.relay.push(S('done','Claude Code','Finished','Login page is live and all 41 tests pass.','Storefront',seconds=3))
    f.run(4.6)
    f.cut();f.h.studio.ambient.playing=False;f.close()
def signal_clip(output, *, matte=False):
    backdrop=None if matte else A/'alpine.jpg'
    f=Film(size=(840,250),zoom=2,fps=60 if matte else 30,focus=200,
           backdrop=backdrop,signalFold='Stay open',season='Off',updates='Off',themeSync=False,claude=False)
    alert_frame(f)
    S=f.h.Signal;f.run(.6,False)
    f.record(output,alpha=matte,gop=1 if matte else None,crf=17)
    f.run(.15);f.h.relay.push(S('ask','Claude Code','Run a command',code='npm run deploy -- --prod',project='Storefront',seconds=90));f.run(1.5)
    rect=f.i.sigrect().translated(f.focus-f.i.w/2,0)
    assert rect.left()>f.focus+f.i.w/2+16 and rect.right()<f.size[0]-14,rect
    assert rect.bottom()<f.size[1] and rect.contains(QPointF(*f.spot(':allow')))
    f.at=[700,240];f.seen=1;f.glide(':allow',.7);f.run(.12);f.tap(':allow',lambda:f.h.relay.answer(f.h.relay.items[0],'allow'));f.seen=0;f.run(.9);f.cut();f.close()

@scene
def split():
    """The website canvas reads the stacked matte and seeks frame by frame."""
    signal_clip(A/'split.mp4',matte=True)

@scene
def second_notch():
    """An opaque recording of the same alert for the README."""
    signal_clip(Path('media')/'second-notch.webp')

@scene
def player():
    f=Film(size=(700,400),backdrop=A/'alpine.jpg');music(f,14);f.run(.8,False);f.at=[560,330];f.record(A/'player.mp4')
    f.seen=1;f.run(.35);f.glide((365,16),.65);f.run(.22);f.open('Home');f.run(.55);f.glide('Favorite',.5);f.run(.1);f.tap('Favorite');f.run(.75)
    f.glide('Scrub',.45);f.run(.1);f.tap('Scrub');f.run(.5);f.glide('play',.4);f.run(.08);f.tap('play',lambda:setattr(f.h.studio.ambient,'playing',False) or f.i.refresh());f.run(.55)
    f.tap('play',lambda:(setattr(f.h.studio.ambient,'offset',21),music(f,21)));f.run(.5);f.glide((590,340),.6);f.open('');f.seen=0;f.run(1.1);f.cut();poster(A/'player.mp4',2.9);f.h.studio.ambient.playing=False;f.close()
@scene
def focus():
    f=Film(size=(700,400),backdrop=A/'dusk.jpg');f.h.studio.focusTask='Launch notes';week(f);f.run(.6,False);f.at=[480,330];f.record(A/'focus.mp4')
    f.run(.3);f.open('Timer');f.seen=1;f.run(.8);f.glide('50 min',.5);f.run(.08);f.tap('50 min');f.run(.5);f.glide('Start',.45);f.run(.08);f.tap('Start');f.run(.9);f.glide((500,320),.5);f.seen=0;f.run(1.9);f.open('Timer');f.run(1.4);f.open('');f.run(1.1);f.cut();poster(A/'focus.mp4',2.2);f.h.timer.stop();f.close()
class Stunt(Film):
    """A film with a hanging character in it."""
    def cast(self,name,seed,rope=0):
        import random
        from cast import Stage
        film=self;W,H=self.size
        class Set(Stage):
            def anchor(self):return film.focus+min(film.i.w*.27,120),film.i.ht-3.
        random.seed(seed);self.stage=s=Set(self.h,self.i,self.h.packs.cast[name]);s.left,s.right,s.floor=0,W,H-4;s.gx,s.gy=s.anchor();s.gx+=2;s.gy+=s.want;s.want=rope or s.want;s.len.snap(s.want);s.join();s.hang();s.next=1e9;self.load=None
        s.begin(iter([1e9]));self.run(2.5,False)
    stage=None
    def step(self):
        super().step()
        if self.stage:
            if self.load:self.load.x,self.load.y=self.at;self.load.vx=self.load.vy=0
            self.stage.advance(1/self.fps)
    def paint(self,p,z,i,x):
        if self.stage:p.save();p.scale(z,z);self.stage.paint(p);p.restore()
        super().paint(p,z,i,x)
    def until(self,test,most=12):
        n=0
        while not test() and n<most*self.fps:self.run(1/self.fps);n+=1
def actor(name,trick,seed,wall,at=.45):
    """One adventure of one character, from hanging to hanging."""
    f=Stunt(size=(900,540),zoom=1,fps=36,backdrop=A/wall,character=name);f.h.tops=lambda s:[];f.cast(name,seed);s=f.stage;out=A/f'cast/{name}.mp4';f.record(out,crf=23);f.run(.5);s.perform(trick);story=s.script
    f.until(lambda:s.script is not story,16);f.run(.9);f.cut();poster(out,f.now*at);f.close()
@scene
def moko():actor('moko','villain',5,'dusk.jpg',.5)
@scene
def thimble():actor('thimble','bungee',5,'alpine.jpg')
@scene
def echo():actor('echo','moth',5,'dusk.jpg')
@scene
def wisp():actor('wisp','haunt',5,'dusk.jpg')
@scene
def gloop():actor('gloop','split',5,'alpine.jpg')
@scene
def fern():actor('fern','berry',5,'dusk.jpg')
@scene
def sundae():actor('sundae','scoop',5,'alpine.jpg')
@scene
def snowman():
    f=Stunt(size=(900,540),zoom=1,fps=36,backdrop=A/'alpine.jpg',character='snowman');f.h.tops=lambda s:[];f.cast('snowman',4);s=f.stage;f.at=[700,300];out=A/'cast/snowman.mp4';f.record(out,crf=23);f.run(.4);s.perform('nose');story=s.script
    f.until(lambda:s.things);f.until(lambda:s.hero.mode=='floor');n=s.things[0];f.seen=1;f.glide((n.x,n.y-2),.4);n.held=True;f.load=n;f.glide((430,250),.6);f.glide((330,270),.5);f.run(.5);f.glide((190,320),.45);f.load=None;n.held=False;n.vx=-60;f.run(.4);f.seen=0
    f.until(lambda:s.script is not story,18);f.run(.9);f.cut();poster(out,f.now*.4);f.close()
@scene
def year():
    """Six themes in a row. Moko changes clothes with the notch."""
    f=Stunt(size=(700,400),backdrop=A/'alpine.jpg',character='moko');f.h.tops=lambda s:[];music(f,11);k=f.h.packs
    def wear(name):k.trial=k.all[name];k.trialend=1e12;k.refresh(True)
    wear('lunar-new-year');f.cast('moko',3);out=A/'year.mp4';f.record(out,crf=28);f.run(.5)
    for n,name in enumerate(('lunar-new-year','blossom','holi','halloween','diwali','christmas')):
        if n:wear(name);f.i.deco.shake(2.4);f.run(.35)
        f.open('Home');f.run(.75);f.i.deco.celebrate();f.stage.gvx+=150*(-1)**n;f.run(1.55);f.open('');f.run(.65)
    f.run(.4);f.cut();poster(out,2.2);f.h.studio.ambient.playing=False;f.close()
@scene
def stills():
    """Picture for link previews."""
    f=Film(size=(1200,630),zoom=1,backdrop=A/'dusk.jpg');music(f);f.open('Home');f.run(1.4,False);f.still(A/'share.jpg',88);f.h.studio.ambient.playing=False;f.close()

if __name__=='__main__':
    finish()
