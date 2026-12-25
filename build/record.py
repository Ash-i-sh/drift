"""Records every clip the website and the README use. python build/record.py [names]"""
import os,sys
from pathlib import Path
if sys.platform=='win32':os.environ.setdefault('QT_QPA_FONTDIR',str(Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'))   # The letters of the year tab, also offscreen.
sys.path.append(str(Path(__file__).resolve().parent))
from film import *
import controls
from motion import smooth
from PySide6.QtCore import QEvent
from PySide6.QtGui import QMouseEvent
A=Path('website/assets');want=sys.argv[1:] if __name__=='__main__' else ['nothing']
def music(f,at=9):
    f.h.studio.forced=True;f.h.studio.ambient.offset=at;f.h.studio.ambient.start=time.monotonic();f.h.studio.ambient.playing=True;f.i.refresh()
def week(f):
    """Example focus minutes for the past days."""
    today=dt.date(2026,12,14);f.h.o['daily']=2
    for n,m in enumerate((35,50,75,25,90,40,50)):f.h.o['focuslog'][(today-dt.timedelta(6-n)).isoformat()]=m*60
def scene(fn):
    name=fn.__name__.rstrip('_')   # the ones with an underscore at the end would hide a word of Python or a file of the app
    if not want or name in want or name.replace('_','-') in want:fn()
def poster(path,at):
    """A frame of a clip, shown until it plays."""
    subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f'{at:.2f}','-i',str(path),'-frames:v','1','-q:v','4',str(Path(path).with_suffix('.jpg'))],check=True)
def readme(film,name,width,fps=20,quality=80):
    """The same film for the README, where a page cannot play a video: a moving picture that starts by itself."""
    subprocess.run(['ffmpeg','-y','-loglevel','error','-threads','4','-i',str(film),'-vf',f'fps={fps},scale={width}:-2:flags=lanczos','-c:v','libwebp_anim','-q:v',str(quality),'-compression_level','4','-loop','0','-an',str(Path('media')/f'{name}.webp')],check=True)
    print(name+'.webp',(Path('media')/f'{name}.webp').stat().st_size//1024,'KB',flush=True)
QUIET=dict(   # sky from top to bottom, ridges from far to near, the mist between them, the sun or moon: x, y, radius, colour
    hills=(('#4f93b8','#8cc3cf','#cfe6dc','#f3ecd2'),('#a9cfcd','#7fb4b4','#569597','#357577','#1f5458'),'#e2efe4',(.74,.47,.03,'#fff6dc')),
    dunes=(('#d9785f','#ee9f77','#f8c795','#fde6bf'),('#eab88d','#dd9a72','#c97b5c','#a95d4d','#7f4244'),'#fbdcb4',(.2,.42,.05,'#fff3d6')),
    night=(('#26346f','#3b4a8c','#6a62a6','#a884b4'),('#5f5794','#474680','#33386c','#222a55','#141b3a'),'#8d7fb4',(.945,.17,.02,'#f3ecd8')))
def quiet(kind,w=1960,h=1120):
    """A calm wallpaper drawn here, so that not every film lies on the same two pictures: a sky, a low sun and ridges in the mist. The same one every time."""
    import random,tempfile
    sky,ridges,mist,(sx,sy,sr,sun)=QUIET[kind];r=random.Random(kind);im=QImage(w,h,QImage.Format_RGB32);p=QPainter(im);p.setRenderHint(QPainter.Antialiasing);p.setPen(Qt.NoPen);g=QLinearGradient(0,0,0,h*.62)
    for n,c in enumerate(sky):g.setColorAt(n/(len(sky)-1),QColor(c))
    p.fillRect(0,0,w,h,g)
    for k,a in ((9,60),(4.5,70),(2,60)):g=QRadialGradient(sx*w,sy*h,sr*w*k);c=QColor(sun);c.setAlpha(a);g.setColorAt(0,c);c.setAlpha(0);g.setColorAt(1,c);p.fillRect(0,0,w,h,g)
    p.setBrush(QColor(sun));p.drawEllipse(QPointF(sx*w,sy*h),sr*w,sr*w)
    for n,c in enumerate(ridges):
        k=n/(len(ridges)-1);base=h*(.51+.4*k**1.15);tall=h*.035*(1.1+.8*k);waves=[(r.uniform(.6,1.4)*(1.6+j*1.9),r.uniform(0,7),1/(1+j)**1.35) for j in range(9)];path=QPainterPath(QPointF(0,h))
        for x in range(0,w+4,4):path.lineTo(x,base-tall*sum(a*math.sin(f*x/w*math.tau+q) for f,q,a in waves))
        path.lineTo(w+4,h);path.closeSubpath();g=QLinearGradient(0,base-tall*1.6,0,base+h*.2);g.setColorAt(0,QColor(c));g.setColorAt(1,QColor(mist) if k<1 else QColor(c).darker(135));p.fillPath(path,g)
    p.end();out=Path(tempfile.gettempdir())/f'drift-wall-{kind}-{os.getpid()}.png';im.save(str(out));return out
def alert_frame(f):
    """Qt's offscreen display can be narrower than the recording canvas."""
    i=f.i
    i.signal_geometry=lambda:(QRect(0,0,*f.size),QRectF(f.focus-i.w/2,0,i.w,i.ht).toAlignedRect(),1.)
@scene
def notch():
    """The README introduction, recorded against the desktop wallpaper."""
    f=Film(size=(1060,410),zoom=2,fps=30,focus=423,backdrop=A/'dusk.jpg',
           character='moko',season='Off',updates='Off',themeSync=False,claude=False)
    alert_frame(f)
    S=f.h.Signal;music(f);f.run(.9,False)
    f.record(Path('media')/'notch.webp')
    f.run(2.4)
    f.open('Home');f.run(.9);f.run(4)
    f.open('');f.run(.8)
    f.h.relay.push(S('done','Claude Code','Finished','Login page is live and all 41 tests pass.','Storefront',seconds=3))
    f.run(4.6)
    f.cut();f.h.studio.ambient.playing=False;f.close()
def signal_clip(output,size=(840,250),focus=200,fps=30,at=(700,240),zoom=2):
    f=Film(size=size,zoom=zoom,fps=fps,focus=focus,
           backdrop=A/'alpine.jpg',character='moko',signalFold='Stay open',season='Off',updates='Off',themeSync=False,claude=False)
    alert_frame(f)
    S=f.h.Signal;f.run(.6,False)
    f.record(output,crf=17 if fps==30 else 20)
    f.run(.15);f.h.relay.push(S('ask','Claude Code','Run a command',code='npm run deploy -- --prod',project='Storefront',seconds=90));f.run(1.5)
    rect=f.i.sigrect().translated(f.focus-f.i.w/2,0)
    assert rect.left()>f.focus+f.i.w/2+16 and rect.right()<f.size[0]-14,rect
    assert rect.bottom()<f.size[1] and rect.contains(QPointF(*f.spot(':allow')))
    f.at=list(at);f.seen=1;f.glide(':allow',.7);f.run(.12);f.tap(':allow',lambda:f.h.relay.answer(f.h.relay.items[0],'allow'));f.seen=0;f.run(.9);f.cut();f.close()

@scene
def second_notch():
    """An opaque recording of the same alert for the README."""
    signal_clip(Path('media')/'second-notch.webp')

@scene
def alert():
    """The same alert for the website."""
    signal_clip(A/'alert.mp4',(800,550),170,60,(660,300),1.75);poster(A/'alert.mp4',1.6)

@scene
def characters_page():
    """Settings, Characters as someone sees it who has just installed Drift. The catalogue comes from this folder."""
    import json,shutil,character_library as library,packs
    from tempfile import TemporaryDirectory
    from PySide6.QtTest import QTest
    here=Path('characters').resolve()
    with TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        root=Path(temp)/'app';root.mkdir();first=json.loads(Path('build/starter-characters.json').read_bytes());keep=packs.CAST,library.updates.fetch
        for key in first:shutil.copytree(here/key,root/key,ignore=shutil.ignore_patterns('parts'))
        shutil.copy2(here/'catalogue.json',root/'catalogue.json');shutil.copytree(here/'library/previews',root/'library/previews');(root/'starter.json').write_text(json.dumps(first),'utf8')
        packs.CAST=root;library.updates.fetch=lambda url,*a,**k:(here/url[url.index('/characters/')+12:]).read_bytes();f=Film(character='moko',season='Off',themeSync=False,updates='Off',claude=False)
        f.h.settings('Characters');f.h.pref.resize(980,982);QTest.qWait(900);f.h.pref.grab().save(str(A/'characters-page.webp'),quality=90);f.h.pref.close();f.close();packs.CAST,library.updates.fetch=keep
    print('characters-page.webp',flush=True)

@scene
def player():
    f=Film(size=(700,400),backdrop=A/'alpine.jpg',character='moko');music(f,14);f.run(.8,False);f.at=[560,330];f.record(A/'player.mp4')
    f.seen=1;f.run(.35);f.glide((365,16),.65);f.run(.22);f.open('Home');f.run(.55);f.glide('Favorite',.5);f.run(.1);f.tap('Favorite');f.run(.75)
    f.glide('Scrub',.45);f.run(.1);f.tap('Scrub');f.run(.5);f.glide('play',.4);f.run(.08);f.tap('play',lambda:setattr(f.h.studio.ambient,'playing',False) or f.i.refresh());f.run(.55)
    f.tap('play',lambda:(setattr(f.h.studio.ambient,'offset',21),music(f,21)));f.run(.5);f.glide((590,340),.6);f.open('');f.seen=0;f.run(1.1);f.cut();poster(A/'player.mp4',2.9);f.h.studio.ambient.playing=False;f.close()
class Stunt(Film):
    """A film with a hanging character in it."""
    def cast(self,name,seed,rope=0):
        import random
        from cast import Stage
        film=self;W,H=self.size;H-=self.bar
        class Set(Stage):
            def anchor(self):return film.focus+min(film.i.w*.27,120),film.i.ht-3.
        random.seed(seed);self.stage=s=Set(self.h,self.i,self.h.packs.cast[name]);s.left,s.right,s.floor=0,W,H-4;s.gx,s.gy=s.anchor();s.gx+=2;s.gy+=s.want;s.want=rope or s.want;s.len.snap(s.want);s.join();s.hang();s.next=1e9;self.load=None
        s.begin(iter([1e9]));self.run(2.5,False)
    stage=None;bar=0   # a strip of this height stays free under the stage, for a caption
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
def pull(f,ways):
    """Drag what hangs there with the pointer: [((x,y),seconds),...]. It lets go in full flight at the end."""
    s=f.stage;ev=lambda kind,b=Qt.LeftButton:QMouseEvent(kind,QPointF(*f.at),QPointF(*f.at),Qt.LeftButton,b,Qt.NoModifier)
    s.mousePressEvent(ev(QEvent.MouseButtonPress));f.dip.to=1.;f.run(.12)
    for to,seconds in ways:
        a=f.at[:];n=round(seconds*f.fps)
        for j in range(1,n+1):e=smooth(j/n) if to is not ways[-1][0] else (j/n)**1.6;f.at=[lerp(a[0],to[0],e),lerp(a[1],to[1],e)];s.drag_to(QPointF(*f.at),time.perf_counter());f.run(1/f.fps)
    f.dip.to=0.;s.mouseReleaseEvent(ev(QEvent.MouseButtonRelease,Qt.NoButton));s.begin(iter([1e9]));s.next=1e9
@scene
def moko_real():
    """The rendered Moko: down the rope hand over hand, pulled and let go, then he does what you do."""
    f=Stunt(size=(390,234),zoom=40/13,fps=60,backdrop=quiet('dunes'),character='moko',looks={'moko':'real'});h=f.h;h.tops=lambda s:[];doing=[''];h.expression=lambda view='':doing[0];f.cast('moko',5);s=f.stage;s.len.snap(12);f.run(.6,False);s.len.to=s.want;f.run(.3,False);f.at=[340,205];out=A/'cast/moko-real.mp4';f.record(out,crf=23,gop=600)
    f.run(1.);f.seen=1;b=s.hero;f.glide((b.x,b.y),.5);f.run(.06)
    pull(f,[((150,165),.55),((320,150),.5),((300,160),.2)]);f.run(.12);f.seen=0;f.run(1.4)
    doing[0]='music';music(f,14);f.run(2.2);h.studio.ambient.playing=False;doing[0]='focus';h.timer.start(25*60);h.refresh();f.run(1.75);h.timer.stop();h.refresh();doing[0]='eat';f.run(1.8)
    doing[0]='';s.len.to=12;f.run(1.05);f.cut();poster(out,5.9);readme(out,'gecko',720);f.close()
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
    """Six themes in a row. Moko changes clothes with the notch. The times it prints belong into data-cues in website/index.html."""
    f=Stunt(size=(700,400),backdrop=quiet('night'),character='moko');f.h.tops=lambda s:[];music(f,11);k=f.h.packs
    def wear(name):k.trial=k.all[name];k.trialend=1e12;k.refresh(True)
    cues=[];wear('lunar-new-year');f.cast('moko',3);out=A/'year.mp4';f.record(out,crf=28);f.run(.5)
    for n,name in enumerate(('lunar-new-year','blossom','holi','halloween','diwali','christmas')):
        cues.append(f'{name}:{f.now if n else 0:.2f}')
        if n:wear(name);f.i.deco.shake(2.4);f.run(.35)
        f.open('Home');f.run(.75);f.i.deco.celebrate();f.stage.gvx+=150*(-1)**n;f.run(1.55);f.open('');f.run(.65)
    f.run(.4);f.cut();poster(out,2.2);print(' '.join(cues));f.h.studio.ambient.playing=False;f.close()
class Desk(Film):
    """A film with more than the main notch on the desktop: widgets in their own notch, the lyrics and a window. The pages of the year feel the pointer here too."""
    def __init__(self,**k):
        super().__init__(**k);self.card=None;self.age=0.;self.next=None;self.turn=0.;self.told=0.
        # The main notch really is where the film shows it, so what hangs or flies from it starts at the right place.
        self.h.place(self.i,'Top',self.focus/self.i.scr.availableGeometry().width(),0);self.i.locate()
    def step(self):
        super().step();h=self.h
        for a in h.pops.on.values():
            a.last=time.perf_counter()-1/self.fps;r=a.island();q=QPointF(*self.at)-QPointF(r.topLeft());a.inside=self.seen>.5 and (a.dragging or QRectF(0,0,a.w,a.ht).contains(q))
            a.hot=next((k for b,k in reversed(a.items) if b.contains(q)),'base') if a.inside else '';a.animate();a.frame.stop()
        if h.track:h.words.sync()
        for a in h.words.on.values():
            if a.isVisible():a.inside=self.seen>.5 and a.body().contains(QPoint(*map(round,self.at)));a.last=time.perf_counter()-1/self.fps;a.frame();a.timer.stop()
        if self.card:
            self.age+=1/self.fps
            for a in self.card.findChildren(controls.Moving):
                if a.clock.isActive():a.last=time.perf_counter()-1/self.fps;a.frame()
            app.processEvents()
        if Clock.at-self.told>=1:self.told=Clock.at;h.idle=0;h.reminders.tick()   # As the app does every second.
        if self.next:
            self.turn+=1/self.fps/.7;k=smooth(self.turn);q=QImage(self.next[0]);p=QPainter(q);p.drawImage(0,0,self.next[1]);p.setOpacity(k);p.drawImage(0,0,self.next[2]);p.end();self.wall=q
            if self.turn>=.5 and self.next[3]:self.next[3]();self.next[3]=None
            if self.turn>=1:self.next=None
    def point(self):
        super().point();i=self.i
        if self.seen<.5 or not i.inside:i.pointer=None
        elif i.view=='Year':i.pointer=QPointF(self.at[0]-self.focus+i.w/2,self.at[1]);i.ask('tip',i.pointer.x(),i.pointer.y())
    def later(self,wall,act):
        """Another time of the day: one wallpaper turns into the next, and the clock with it."""
        new=self.cover(QImage(str(wall)),self.size[0]*self.zoom,self.size[1]*self.zoom);self.next=[QImage(new),self.wall,new,act];self.turn=0.
    def paint(self,p,z,i,x):
        h=self.h;p.save();p.scale(z,z)
        for a in h.words.on.values():
            if a.isVisible():p.save();p.translate(a.x()+a.BOX[0]/2-a.wide.v/2,a.y()+12);p.setOpacity(clamp(a.out.v*1.4));a.draw(p,a.wide.v,a.TALL);p.restore()
        if self.card:self.window(p,z)
        p.restore();super().paint(p,z,i,x);p.save();p.scale(z,z)   # A widget that has just left the notch lies over it, as on a real desktop.
        for a in h.pops.on.values():
            if a.isVisible():p.save();p.translate(a.island().x(),a.island().y());a.shell(p);p.restore()
        p.restore()
    def show_window(self,w,x,y):self.card=w;self.age=0.;self.corner=x,y;app.setCursorFlashTime(0);w.move(x,y);w.show();w.activateWindow();app.processEvents()
    def window(self,p,z):
        """A window of Drift with the frame Windows puts around it."""
        w=self.card;x,y=self.corner;W,H=w.width(),w.height();im=QImage(round(W*z),round(H*z),QImage.Format_ARGB32_Premultiplied);im.setDevicePixelRatio(z);im.fill(QColor(controls.PAGE));w.render(im)
        k=smooth(self.age/.16);p.save();p.setOpacity(k);p.translate(x+W/2,y+H/2);p.scale(.95+.05*k,.95+.05*k);p.translate(-W/2,-H/2);p.setPen(Qt.NoPen)
        for n in range(1,15):p.setBrush(QColor(0,0,0,8));p.drawRoundedRect(QRectF(-n*1.5,8-n*1.5,W+3*n,H+3*n),8+1.5*n,8+1.5*n)
        edge=QPainterPath();edge.addRoundedRect(QRectF(0,0,W,H+32),8,8);p.setClipPath(edge,Qt.IntersectClip);p.fillRect(QRectF(0,0,W,32),QColor('#202020'));p.drawImage(QRectF(0,32,W,H),im);p.setClipping(False)
        self.h.icon.paint(p,QRect(10,8,16,16));label(p,34,0,300,32,w.windowTitle(),12,QColor('#ffffff'));icon(p,W-23,16,'Close',QColor('#ffffff'),11);p.setBrush(Qt.NoBrush);p.setPen(QPen(QColor(255,255,255,38),1));p.drawPath(edge);p.restore()
    def type(self,text,pace=.062):
        """Letter by letter, a little uneven like a hand."""
        for n,c in enumerate(text):self.card.text.insert(c);self.run(pace*(1.7 if c==' ' else .8+.4*((n*7)%5)/4))
    def carry(self,a,to,seconds=.8,bow=26):
        """Take a widget by its head and drag it, with the presses and moves a mouse sends."""
        def send(kind,held):q=QPointF(*self.at);app.sendEvent(a,QMouseEvent(kind,q-QPointF(a.pos()),q,Qt.NoButton if kind==QEvent.MouseMove else Qt.LeftButton,Qt.LeftButton if held else Qt.NoButton,Qt.NoModifier))
        b=self.at[:];self.dip.to=1.;send(QEvent.MouseButtonPress,True);self.run(.1);n=round(seconds*self.fps)
        for j in range(1,n+1):e=smooth(j/n);self.at=[lerp(b[0],to[0],e),lerp(b[1],to[1],e)+bow*math.sin(math.pi*e)];send(QEvent.MouseMove,True);self.run(1/self.fps)
        self.dip.to=0.;send(QEvent.MouseButtonRelease,False)
EVE=datetime.datetime(2026,12,24,10,9,12).timestamp()
def life(f):
    """An invented year: habits, health, things at home, money, a week and a few goals."""
    import tasks,trackers,random,home as house
    h=f.h;b=h.daybook;o=h.o;now=dt.datetime.now();today=now.date();r=random.Random(4);iso=lambda n=0:(today+dt.timedelta(n)).isoformat();h.next.clear();h.job=lambda *a:None;h.opens=True
    def new(text,mins=30,**plan):a=tasks.make(dict(text=text,**plan),now);a[3]['mins']=mins;return a
    day=lambda n,hour,minute=0:dict(date=iso(n),at=60*hour+minute)
    habits=[new(a,20,repeat='daily',at=1260) for a in ('Read 20 minutes','Morning walk','Water the plants','Stretch before bed')];tasks.mark_ids(habits)
    for n in range((today-dt.date(today.year,1,1)).days,0,-1):
        noon=dt.datetime.combine(today-dt.timedelta(n),dt.time(12)).timestamp()
        b.days[iso(-n)]=dict(done=[[tasks.ident(a),a[0],int(noon+60*j),20] for j,a in enumerate(habits) if r.random()<.35+.5*abs(math.sin(n/19)) or n<(12,6,9,3)[j]],focus=1500*(1+n%3),water=5+n%4,rest=60*(1+n%4),line='',track=dict(sleep=[-40+n*37%90,400+n*23%70],mood=1+(n*7+n//5)%5,energy=1+n%4))
    b.turn+=1;o['tasks'][:]=habits+[new('Send the draft',45,**day(0,16)),new('Buy bread',15,**day(0,18,30)),new('Bake a cake',60,**day(1,15)),new('Long walk by the river',90,**day(2,10,30)),new('Pick up the parcel',20,**day(4,17)),new('Paint the shelf',120,**day(5,17)),new('Book the train',20,**day(6,11)),new('Pay the rent',10,**day(6,12)),new('Sort the photos')];tasks.mark_ids(o['tasks'])
    trackers.put(h,'sleep',iso(),[-30,410]);trackers.put(h,'mood',iso(),4);o.update(date=iso(),water=4);b.count(iso(),water=4,focus=3000,rest=240)
    for name,steps,done in (('Fix the balcony',5,1),('Learn to swim',6,4),('Read twelve books',12,9)):
        id=trackers.set_goal(h,dict(name=name,date=iso(47),steps=[dict(text=f'Step {n+1}') for n in range(steps)]))
        for s in trackers.steps(trackers.goal(h,id))[:done]:trackers.step(h,id,s['id'],True)
    at=lambda n,hour,minute=0:dt.datetime.combine(today+dt.timedelta(n),dt.time(hour,minute)).timestamp()
    h.handy.meet.rows=[dict(start=at(0,14),end=at(0,15),title='Weekly planning',room='',link=''),dict(start=at(4,11),end=at(4,11,45),title='Dentist',room='',link='')]
    w=house.Work(h);often=lambda n:dict(type='every',n=n,unit='days');back=lambda n:iso(-n)
    for row,last in ((dict(kind='plant',name='Fern by the window',rhythm=often(4)),back(5)),(dict(kind='chore',name='Change the bed linen',rhythm=often(14)),back(15)),(dict(kind='person',name='Grandmother',rhythm=often(14)),back(12))):house.act(w,'home.change',dict(id=house.act(w,'home.new',row)['id'],last=last))
    house.act(w,'money.set',dict(on=True,hide=False,budget=900,unit='$'));h.tick(tasks.ident(habits[0]),True);h.refresh();f.i.yearbook=None;return habits
@scene
def tab():
    """The year in the notch: what is next, a kite for a habit, a glass of water, the week on its line and every day of the year."""
    import tasks
    f=Desk(size=(700,400),stamp=EVE,backdrop=quiet('hills'),character='moko',sensors=False);habits=life(f);walk='habit:'+tasks.ident(habits[1]);f.h.o['last']='Year';f.run(.6,False);f.at=[560,350];out=A/'tab.mp4';f.record(out,crf=23,gop=600)
    def page(name,seconds=.36):f.glide('page:'+name,seconds);f.run(.05);f.tap('page:'+name)
    f.seen=1;f.run(.1);f.glide((372,18),.45);f.open(f.i.default());f.run(1.15)
    page('habits');f.run(.4);f.glide(walk,.36);f.run(.08);f.tap(walk);f.run(1.2)
    page('health');f.run(.35);f.glide('thing:water',.36);f.run(.06);f.tap('thing:water');f.run(.95)
    page('week');f.run(.2);f.glide((190,152),.3);f.glide((520,160),.7);f.run(.25)
    page('year',.3);f.run(.2);f.glide((150,186),.3);f.glide((560,190),.75);f.glide((640,340),.4);f.open('');f.seen=0;f.run(.55);f.cut();poster(out,4.3);readme(out,'tab',820);f.close()
@scene
def tasks_():
    """A sentence becomes a task that repeats. When it is time a second notch says so, until somebody answers."""
    import tasks as t
    from task_window import TaskWindow
    f=Desk(size=(700,400),stamp=datetime.datetime(2026,12,20,21,40,5).timestamp(),backdrop=A/'dusk.jpg',character='moko',sensors=False);h=f.h;h.job=lambda *a:None;now=dt.datetime.now();day=now.date();new=lambda text,**k:t.make(dict(text=text,**k),now)
    h.o['tasks'][:]=[new('Send the draft',date='2026-12-21',at=960),new('Pay the rent',repeat='monthly',day=1,at=540),new('Buy milk')];t.mark_ids(h.o['tasks']);h.refresh();f.run(.6,False);f.at=[560,330];out=A/'tasks.mp4';f.record(out,crf=23,gop=600)
    f.seen=1;f.glide((372,18),.5);f.open('Tasks');f.run(.75);f.glide('New',.4);f.run(.06);f.tap('New',lambda:f.show_window(TaskWindow(h),70,56));f.open('');f.glide((640,250),.35)
    f.seen=0;f.type('Gym every monday at 7am');f.run(1.1);f.card.accept();f.card=None;f.run(.25)
    f.later(A/'alpine.jpg',lambda:setattr(Clock,'at',datetime.datetime(2026,12,21,6,59,59).timestamp()-Clock.base));f.run(2.6)
    f.at=[610,330];f.seen=1;f.glide(':done',.7);f.run(.15);f.tap(':done',lambda:(h.relay.answer(h.relay.items[0],'done'),h.refresh()));f.run(.25);f.seen=0;f.run(1.3);f.cut();poster(out,4.2);f.close()
@scene
def float_():
    """The arrow next to the pin gives the player a notch of its own. It is dragged away and stays, and the main notch is free for something else."""
    import popout
    f=Desk(size=(980,560),zoom=10/7,backdrop=quiet('hills'),character='moko',sensors=False);h=f.h;popout.Popout.area=lambda self:QRect(0,0,*f.size);music(f,9);week(f);h.studio.focusTask='Launch notes';h.refresh();f.run(.8,False);f.at=[700,470];out=A/'float.mp4';f.record(out,crf=23,gop=600)
    f.seen=1;f.run(.1);f.glide((512,18),.5);f.open('Home');f.run(.75);f.glide('pop:Home',.45);f.run(.12);f.tap('pop:Home');f.run(.75)
    a=h.pops.on['Home'];b=a.island();f.glide((b.x()+190,b.y()+24),.5);f.run(.1);f.carry(a,(236,300),.95);f.run(.35)
    f.glide((512,18),.5);f.open('Timer');f.run(.6);f.glide('Start',.4);f.run(.06);f.tap('Start');f.run(.7);f.glide((800,380),.45);f.open('');f.seen=0;f.run(1.3);f.cut();poster(out,6.2);h.timer.stop();h.studio.ambient.playing=False;f.close()
# A few lines written for this film. They are no song.
WORDS="""[00:36.2] Blue hour on the river bridge
[00:39.4] I count the windows going by
[00:42.6] Somebody kept a light for me
[00:45.8] And the rails hum the tune all night
[00:49.4] Slow down, slow down, we are nearly there
[00:53.2] My coat still smells of summer rain
[00:56.8] One more station and I am home"""
@scene
def lyrics_():
    """The line that is being sung has a notch of its own under the main one. A click on it shows all the words."""
    import lyrics as sung,studio
    f=Desk(size=(700,400),backdrop=A/'dusk.jpg',character='moko',sensors=False);h=f.h;s=h.studio;studio.lyrics=lambda song:sung.parse(WORDS);h.job=lambda k,fn:h.receive(k,fn(),None) if k=='lyrics' else None
    h.o.update(media=True,lyrics=True,lyricsNotch=False);s.forced=False;h.art=QPixmap(str(A/'cover-train.jpg'));h.track=dict(title='Last Train Home',artist='Drift',playing=True,pos=36.1,duration=215,app='Player',seek=True,players=[],received=time.monotonic());h.refresh();f.run(1.2,False);f.at=[600,330];out=A/'lyrics.mp4';f.record(out,crf=23,gop=600)
    f.run(.35);h.o['lyricsNotch']=True;f.run(4.5);f.seen=1;f.glide((390,74),.6);f.run(.15);f.dip.to=1.;f.run(.09);f.dip.to=0.;n=h.words.on[f.i.name];n.press('open');f.i.leaveAt=0;f.run(.25);f.glide((640,236),.5);f.run(2.4)
    f.i.showpanel('');f.seen=0;f.run(1.7);f.cut();poster(out,3.4);h.track={};f.close()
@scene
def stills():
    """Picture for link previews."""
    f=Film(size=(1200,630),zoom=1,backdrop=A/'dusk.jpg',character='moko');music(f);f.open('Home');f.run(1.4,False);f.still(A/'share.jpg',88);f.h.studio.ambient.playing=False;f.close()

if __name__=='__main__':
    finish()
