"""Draws the small pictures of the website with the app's own code and writes website/looks.js.

    python build/site_art.py [cast] [pets] [trim] [themes]        (no names: everything)"""
import sys;sys.path.insert(0,'app');sys.path.insert(0,'build')
from record import *
import acts,art
from cast import portrait
S=Path('website');A=S/'assets';want=set(sys.argv[1:]);do=lambda k:not want or k in want
def raw(f):im=f.convertToFormat(QImage.Format_ARGB32);return bytes(im.constBits())
def webp(path,frames,fps=15,quality=None):
    """Still or looping picture with transparency."""
    w,h=frames[0].width(),frames[0].height();path.parent.mkdir(parents=True,exist_ok=True);how=['-c:v','libwebp_anim','-loop','0'] if len(frames)>1 else ['-c:v','libwebp']
    how+=['-q:v',str(quality),'-preset','photo'] if quality else ['-lossless','1','-compression_level','6']
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgra','-s',f'{w}x{h}','-r',str(fps),'-i','-',*how,str(path)],input=b''.join(map(raw,frames)),check=True)
def blank(w,h):im=QImage(w,h,QImage.Format_ARGB32_Premultiplied);im.fill(0);return im
# What each character does in its clip, for the page and for screen readers.
CAST=dict(
    moko=('villain','Moko is a gecko with a climbing line. It grabs at things, sometimes misses, and deals with intruders.','Moko the gecko ties up an intruder, drops down, knocks it out and climbs back.'),
    snowman=('nose','The snowman drops his carrot and cuts his rope to fetch it. You can pick the carrot up and hide it from him.','The snowman loses his carrot nose, chases it across the screen and freezes a new rope back up.'),
    nyx=('laser','Nyx is a void cat. A red dot on the screen is all it takes to make it jump.','Nyx the black cat leaps off its rope and chases a red light dot along the ground.'),
    thimble=('bungee','Thimble is a round spider that uses its thread as a bungee cord.','Thimble the spider drops on its thread, bounces and climbs back up.'),
    mosso=('leaf','Mosso is a sloth. It reaches for a leaf, takes its time and may fall asleep on the way.','Mosso the sloth slowly reaches for a floating leaf and eats it.'),
    echo=('moth','Echo is a bat that sleeps in its wings until a moth flies past.','Echo the bat opens its wings and flies after a glowing moth.'),
    wisp=('haunt','Wisp is a shy ghost. It sneaks up behind things and hides when you look at it.','Wisp the ghost fades away, floats around and covers its face when the pointer comes near.'),
    gloop=('split','Gloop is a slime. It drips, splits into small ones and pulls itself together.','Gloop the slime drops to the ground, splits into three and merges again.'),
    orbit=('space','Orbit is an astronaut on a tether, steering through your desktop with a tiny jet.','Orbit the astronaut floats off on a jet of air and returns to the tether.'),
    fern=('berry','Fern is a sprout on a vine. Water it and it grows a berry.','Fern the sprout grows a berry on its vine, which falls and bounces.'),
    sundae=('scoop','Sundae is a melting ice cream that keeps losing its scoop.','Sundae the ice cream loses its scoop, hops after it and puts it back on.'))
def look_at(h,name):return h.packs.cast[name]
def cast():
    """Each character at rest, hanging from the point (80,60), with and without open eyes, and its face for the picker."""
    f=Film(size=(400,400),zoom=1);rows=[]
    for name,(_,text,alt) in CAST.items():
        import random
        from cast import Stage
        random.seed(3);look=look_at(f.h,name);s=Stage(f.h,f.i,look)
        for _ in range(400):s.begin(iter([1e9]));s.advance(1/60)
        hero=s.hero;hero.look.snap(0);hero.tilt.snap(0)
        for k,shut in (('',0),('-blink',1)):
            hero.blink=shut;hero.kinds=();im=blank(320,340);p=QPainter(im);p.scale(2,2);p.translate(80-s.gx,60-s.gy);hero.draw(p);p.end();webp(A/f'cast/{name}{k}.webp',[im])
        im=blank(96,96);p=QPainter(im);portrait(p,look,48,86,5.4);p.end();webp(A/f'cast/{name}-face.webp',[im]);s.deleteLater()
        rows.append(dict(id=name,name=look.name.split(' the ')[0],line=look.line,rope=look.style,length=round(look.length),text=text,alt=alt))
    f.close();return rows
BODY=('rest','music','focus','happy','eat','play','nap');HEAD=BODY+('writing','tasks','calendar','files','clip','sun','alert','code')
def pets():
    """The cat busy with every activity, as small looping pictures."""
    art.outfit=None;opt=dict(animal='Cat',fur=0,hat='None',scene='Plain')
    for head,kinds,w,h,u,x,y in ((False,BODY,300,330,10,150,322),(True,HEAD,144,132,4,72,124)):
        for k in kinds:
            frames=[]
            for n in range(45):
                t=1.2+n/15;im=blank(w,h);p=QPainter(im);art.pet(p,x,y,u if head else 9,opt,t*4,'' if k=='rest' else k,head,t=t);p.end();frames.append(im)
            webp(A/f"pet/{'head' if head else 'body'}-{k}.webp",frames);webp(A/f"pet/{'head' if head else 'body'}-{k}-still.webp",frames[17:18])
def plans(h):
    """When each theme is on, for the coming years."""
    out={}
    for y in (2026,2027,2028,2029):
        day=dt.date(y,1,1)
        while day.year==y:
            l,r,a=h.packs.week(day);l=max(l,dt.date(y,1,1));out.setdefault(a.id,[]).append([l.isoformat(),r.isoformat()]);day=r+dt.timedelta(1)
    return out
def order(h):
    rows=[a for a in h.packs.all.values() if a.colors];return sorted(rows,key=lambda a:h.packs.days(a,dt.date(2027,6,1))[0] or dt.date(2027,12,31))
def trim():
    """What hangs under the closed notch, as one picture per theme."""
    f=Film(size=(300,90));h=f.h;i=f.i
    for a in order(h):
        h.packs.trial=a;h.packs.trialend=1e12;h.packs.refresh(True);i.sw_.snap(176);i.sh_.snap(36);d=i.deco;[l.__setitem__(slice(None),[.05*(1 if n%2 else -1),0]) for n,l in enumerate(d.lights)]
        if not a.hang:continue
        im=blank(400,76);p=QPainter(im);p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform);p.scale(2,2);p.translate(100-i.w/2,4-i.ht);d.behind(p);p.end();webp(A/f'themes/{a.id}-trim.webp',[im])
    f.close()
def themes():
    """The wall of tiles and a picture of each theme in use."""
    f=Film(size=(300,90));rows=order(f.h);f.h.o['region']='US';f.h.packs.plans.clear();when=plans(f.h);im=blank(len(rows)*48,48);p=QPainter(im);p.setRenderHint(QPainter.SmoothPixmapTransform);data=[]
    for n,a in enumerate(rows):
        if a.cover:p.drawPixmap(QRectF(n*48,0,48,48),a.cover,QRectF(0,0,96,96))
        data.append(dict(id=a.id,name=a.name,text=a.about,back=a.colors[0],glow=a.glow or a.colors[3],trim=bool(a.hang),on=when.get(a.id,[])))
    p.end();webp(A/'themes/tiles.webp',[im]);f.close();return data
def stills():
    """A close look at every theme: the notch with its trim, the cat and one character in their outfits."""
    import random
    names=list(CAST);Hub.expression=lambda *a:'';f=Stunt(size=(420,240),zoom=10/3,backdrop=A/'dusk.jpg',focus=176);k=f.h.packs;walls=[Film.cover(QImage(str(A/w)),1400,800) for w in ('dusk.jpg','alpine.jpg')];shot=f.shot
    for n,a in enumerate(order(f.h)):
        who=a.guest if a.guests else names[n%len(names)];random.seed(n);k.trial=a;k.trialend=1e12;k.refresh(True);f.wall=walls[n%2 and a.id!='island'];day=k.days(a,dt.date(2027,6,1))[0] or dt.date(2027,5,12);f.h.o['clock24']=True;freeze(datetime.datetime(day.year,day.month,day.day,10,9,12).timestamp()-Clock.at);k.trial=a;k.trialend=1e12;k.refresh(True);f.shot=lambda back=None:None
        f.stage and f.stage.deleteLater();f.cast(who,n,62);f.run(1.3,False);f.i.deco.shake(1.2);f.shot=shot;f.run(.5,False);webp(A/f'themes/{a.id}.webp',[f.shot()],quality=91)
if __name__=='__main__':
    keep=S/'looks.js';old=json.loads(keep.read_text('utf8').split('=',1)[1]) if keep.exists() else {}
    if do('cast'):old['cast']=cast()
    if do('pets'):pets()
    if do('trim'):trim()
    if do('themes'):old['themes']=themes()
    if do('stills'):stills()
    keep.write_text('// Written by build/site_art.py from the packs in themes/ and characters/.\nconst looks='+json.dumps(old,ensure_ascii=False,separators=(',',':'))+'\n','utf8',newline='\n')
    finish()
