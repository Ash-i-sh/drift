"""Films of the characters for the website and the README, with the packs people download.

    python build/record_alive.py originals [name ...]   one film for each original in its realistic look
    python build/record_alive.py crew                   the ten Straw Hats, one after another
    python build/record_alive.py heroes                 what the others do on their rope, and a visit
    python build/record_alive.py look WHO ACTION ...    a sheet of small pictures of any actions, to choose from"""
import os,sys,random
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.append(str(Path(__file__).resolve().parent))
from record import *
import character_library as library
from record_cast import label,LEFT,RIGHT
CAST=A/'cast'
def packs(h,only):
    """Put downloaded characters into the library of this film: the same files, checked the same way, without the network."""
    rows=library.catalog(json.dumps(dict(format=2,characters=json.loads(Path('build/crew-bodies.json').read_text('utf8')))).encode());root=Path('characters')
    keep,library.updates.fetch=library.updates.fetch,lambda url,*a,**k:(root/url[url.index('library/'):]).read_bytes()
    try:
        for key in only:library.install('drift/drift',rows[key],h.packs.actors)
    finally:library.updates.fetch=keep
    h.packs.load_cast()
class Alive(Stunt):
    """A film in which characters hang from the notch and do what they do, each announced in a strip under the picture."""
    title=note=''
    def __init__(self,who,crew=(),bar=0,**k):
        self.bar=bar;super().__init__(**{**dict(size=(480,300),zoom=2,fps=60,character=who,themeSync=False,updates='Off',claude=False,sensors=False),**k});self.h.tops=lambda s:[];self.h.expression=lambda *a:'';self.h.quiet=False
        if crew:packs(self.h,crew)
    def enter(self,who,seed=5,rope=0,wait=.0):
        """Another character comes down on its rope."""
        if self.stage:self.stage.deleteLater();self.stage=None
        self.h.o['character']=who;self.h.packs.apply_looks();self.cast(who,seed,rope);self.stage.timer.stop();self.i.refresh();self.run(wait,False)
    def play(self,action,most=14,keep=True):
        """One action from its first moment until he is done with it."""
        s=self.stage
        if not s.perform(action):raise RuntimeError(f'{s.c.id} cannot do {action} now')
        story=s.script;n=0
        while s.script is story and n<most*self.fps:self.run(1/self.fps,keep);n+=1
        return n/self.fps
    def paint(self,p,z,i,x):
        super().paint(p,z,i,x)
        if self.bar:
            W,H=(v*z for v in self.size);b=self.bar*z;p.save();p.fillRect(QRectF(0,H-b,W,b),QColor('#0b111d'));y=H-b;size=b*.42
            label(p,b*.42,y,W*.5,b,self.title,size,QColor('#f0f6ff'),True,LEFT);label(p,W*.4,y,W*.6-b*.42,b,self.note,size*.86,QColor('#a9bccd'),False,RIGHT);p.restore()
def look(who,actions):
    """Eight moments of each action in small, with the second they are at."""
    crew=json.loads(Path('build/crew-bodies.json').read_text('utf8'));ids=[r['id'] for r in crew];f=Alive(who if who not in ids else 'moko',ids if who in ids else (),zoom=1,fps=30,backdrop=quiet('hills'));rows=[]
    for a in actions:
        f.enter(who);f.frames=[];long=f.play(a);pick=[f.frames[round(j*(len(f.frames)-1)/7)] for j in range(8)];rows.append((a,long,pick));print(who,a,f'{long:.1f}s',flush=True)
    W,H=240,150;im=QImage(W*8,(H+18)*len(rows),QImage.Format_RGB32);im.fill(QColor('#1b1e26'));p=QPainter(im);p.setRenderHint(QPainter.SmoothPixmapTransform);p.setPen(QColor('#ffffff'))
    for r,(a,long,pick) in enumerate(rows):
        for c,shot in enumerate(pick):p.drawImage(QRectF(c*W,r*(H+18),W-2,H),shot);p.drawText(c*W+4,r*(H+18)+H+13,f'{who} {a}' if not c else f'{long*c/7:.1f}')
    p.end();out=Path(os.environ.get('DRIFT_SHEETS','dist'));out.mkdir(parents=True,exist_ok=True);im.save(str(out/f'look-{who}.jpg'),quality=86);f.close()
# What each original does in its film: things of its own first, then one of its adventures.
ORIGINALS=dict(moko=('dunes','act-colour','act-tongue'),snowman=('night','act-ball','nose'),thimble=('hills','act-knit','act-yoyo'),echo=('night','act-peek','moth'),wisp=('night','act-boo','act-lantern'),
    gloop=('dunes','act-swallow','split'),fern=('hills','act-bloom','act-sneeze'),sundae=('dunes','act-cherry','scoop'),pinch=('hills','act-bubbles','act-threat'))
SHORTER=dict(snowman=46,sundae=14,fern=8)   # these are tall: less rope, so that they stay in the picture
def original(name):
    """One original in its realistic look, close up, from hanging to hanging."""
    wall,*does=ORIGINALS[name];f=Alive(name,size=(390,234),zoom=40/13,backdrop=quiet(wall));f.enter(name)
    if name in SHORTER:f.enter(name,rope=f.stage.want-SHORTER[name])
    out=CAST/f'{name}.mp4';f.record(out,crf=23,gop=600);f.run(.5)
    for a in does:f.play(a);f.run(.45)
    f.until(lambda:f.stage.hero.mode=='rope' and not f.stage.performing,6);f.run(.4);f.cut();poster(out,1.7);f.close()
def moment(f,who,name,note,action,a,b,hang=.9):
    """He hangs there for a moment, then the best seconds of what he does."""
    f.enter(who);f.title,f.note=name,note;at=f.now;f.run(hang);s=f.stage
    if not s.perform(action):raise RuntimeError(f'{who} cannot do {action} now')
    f.run(a,False);f.run(b-a);print(f'{at:.2f} {name}',flush=True)
CREW=(('luffy','Luffy','Conqueror’s Haki','clip-will',2.2,4.7),('zoro','Zoro','Asura, nine swords','clip-asura',2.4,5.),('sanji','Sanji','Ifrit Jambe','clip-ifrit',2.2,5.),('nami','Nami','Thunderbolt Tempo','clip-thunder',2.2,4.9),
    ('usopp','Usopp','Firebird Star','clip-firebird',3.4,6.5),('chopper','Chopper','Monster Point','clip-monster',3.2,6.),('robin','Robin','Demonio Fleur','clip-demonio',3.1,6.),('franky','Franky','General Franky','clip-general',3.1,6.3),
    ('brook','Brook','Soul King','clip-soulking',3.4,6.2),('jinbe','Jinbe','Ocean Current Shoulder Throw','clip-whirlthrow',2.9,6.4))
def crew():
    """Each Straw Hat on the rope and in a signature move, then all ten at sea."""
    f=Alive('moko',[a[0] for a in CREW],bar=20,size=(400,250),zoom=2.4,backdrop=quiet('night'));walls=[Film.cover(QImage(str(quiet(w))),960,600) for w in ('night','dunes','hills')];out=CAST/'straw-hats.mp4';f.enter('luffy');f.record(out,crf=21,gop=600)
    for n,a in enumerate(CREW):f.wall=walls[n%3];moment(f,*a)
    f.wall=walls[1];moment(f,'jinbe','All ten','Into the squall','clip-fullsail',2.2,7.2,0.);f.cut();still=f.now-2.6
    subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f'{still:.2f}','-i',str(out),'-frames:v','1','-c:v','libwebp','-q:v','88',str(CAST/'straw-hats.webp')],check=True);f.close()
HEROES=(('iron-man','Iron Man','Repulsor test','repulsor',0.,4.9),('batman','Batman','Cape glide','cape_glide',0.,5.5),('spider-man-stark','Spider-Man','Web slingshot','web_sling',0.,5.4),('doctor-doom','Doctor Doom','Cast a force field','iron_ward',.2,4.9),
    ('thanos','Thanos','The six-stone snap','craft',.8,6.2),('lupe','Lupe','Blow marigold petals','act-petals',.3,4.5),('moko','Moko and friends','Gather the cast','cast_ensemble',0.,3.8))
def heroes():
    """What the others do beside the notch, and the originals on a visit."""
    f=Alive('iron-man',bar=25,size=(560,315),zoom=2,backdrop=A/'dusk.jpg');walls=[Film.cover(QImage(str(w)),1120,630) for w in (A/'dusk.jpg',A/'alpine.jpg',quiet('hills'))];out=CAST/'miniatures.mp4';f.enter('iron-man');f.record(out,crf=21,gop=600)
    for n,a in enumerate(HEROES):f.wall=walls[n%3];moment(f,*a,hang=.5)
    f.cut();poster(out,8.);f.close()
if __name__=='__main__':
    todo,*names=sys.argv[1:] or ['']
    if todo=='look':look(names[0],names[1:])
    elif todo=='originals':
        for name in names or ORIGINALS:original(name)
    elif todo in ('crew','heroes'):globals()[todo]()
    else:raise SystemExit(__doc__)
    finish()
