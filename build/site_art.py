"""Draws the small pictures of the website with the app's own code and writes website/looks.js.

    python build/site_art.py [cast] [trim] [themes]        (no names: everything)"""
import sys;sys.path.insert(0,'app');sys.path.insert(0,'build')
from record import *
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
    moko=('villain','Moko is a gecko. He changes colour when he feels like it and catches flies with his tongue.','Moko the gecko turns blue, then orange and green again. Then he catches a fly with his tongue.'),
    snowman=('nose','The snowman rolls himself a snowball, then loses his carrot and cuts his rope to fetch it. You can pick the carrot up and hide it from him.','The snowman throws a snowball in the air, loses his carrot nose, fetches it from the ground and hangs from his rope again.'),
    thimble=('bungee','Thimble is a round, furry spider. It knits a scarf and plays with a yo-yo.','Thimble the spider knits a striped scarf, holds it up and then plays with a yo-yo.'),
    echo=('moth','Echo is a bat that sleeps in its wings until a moth flies past.','Echo the bat peeks out of its wings, flies after a glowing moth and hangs upside down again.'),
    wisp=('haunt','Wisp is a shy ghost. It practises its boo, laughs about it and looks after a small light.','Wisp the ghost spreads its cloth and shouts, then lights up from the inside and lifts a small light.'),
    gloop=('split','Gloop is a slime. It swallows a star, glows for a moment and lets a small Gloop go for a walk.','Gloop the slime swallows a star, then drips a small slime that hops around and jumps back in.'),
    fern=('berry','Fern is a sprout on a vine. It opens a flower and sneezes pollen.','Fern the sprout opens a pink flower on its head, closes it again and sneezes a cloud of pollen.'),
    sundae=('scoop','Sundae is a melting ice cream. It juggles its cherry and keeps losing its scoop.','Sundae the ice cream throws its cherry up and catches it, then its scoop falls out, hops around and jumps back into the cone.'),
    pinch=('nap','Pinch is a crab. It blows bubbles and lifts its claws at whatever comes too close.','Pinch the crab blows bubbles on its rope, drops down and lifts both claws.'))
def look_at(h,name):return h.packs.cast[name]
EYES=dict(moko=(15,18),snowman=(15,17),thimble=(15,17),echo=(9,10),wisp=(18,20),gloop=(22,24),fern=(17,19),sundae=(12,15),pinch=(22,24))   # two pictures of their rest a moment apart: eyes open, eyes shut
def cast():
    """Each character at rest, hanging from the point (80,60), with and without open eyes, and its face for the picker."""
    f=Film(size=(400,400),zoom=1);rows=[]
    for name,(_,text,alt) in CAST.items():   # their realistic looks, which lie in this folder
        import random
        from cast import Stage
        random.seed(3);look=look_at(f.h,name);s=Stage(f.h,f.i,look)
        for _ in range(400):s.begin(iter([1e9]));s.advance(1/60)
        hero=s.hero;hero.look.snap(0);hero.tilt.snap(0);row=look.parts.motion['hang'];pair=[row[k] for k in EYES[name]]
        for k,shut in (('',0),('-blink',1)):
            hero.clip_frame=pair[shut];hero.kinds=();im=blank(320,340);p=QPainter(im);p.scale(2,2);p.translate(80-s.gx,60-s.gy);hero.draw(p);p.end();webp(A/f'cast/{name}{k}.webp',[im])
        im=blank(96,96);p=QPainter(im);portrait(p,look,48,86,5.4);p.end();webp(A/f'cast/{name}-face.webp',[im]);s.deleteLater()
        rows.append(dict(id=name,name=look.name.split(' the ')[0],line=look.line,rope=look.style,length=round(look.length),text=text,alt=alt))
    f.close();return rows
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
    """A close look at every theme: the notch with its trim, and a character in its outfit."""
    import random
    names=list(CAST);Hub.expression=lambda *a:'';f=Stunt(size=(420,240),zoom=10/3,backdrop=A/'dusk.jpg',focus=176);k=f.h.packs;walls=[Film.cover(QImage(str(A/w)),1400,800) for w in ('dusk.jpg','alpine.jpg')];shot=f.shot
    for n,a in enumerate(order(f.h)):
        who=a.guest if a.guests else names[n%len(names)];random.seed(n);k.trial=a;k.trialend=1e12;k.refresh(True);f.wall=walls[n%2 and a.id!='island'];day=k.days(a,dt.date(2027,6,1))[0] or dt.date(2027,5,12);f.h.o['clock24']=True;freeze(datetime.datetime(day.year,day.month,day.day,10,9,12).timestamp()-Clock.at);k.trial=a;k.trialend=1e12;k.refresh(True);f.shot=lambda back=None:None
        f.stage and f.stage.deleteLater();f.h.o['character']=who;f.cast(who,n,62);f.run(1.3,False);f.i.deco.shake(1.2);f.shot=shot;f.run(.5,False);webp(A/f'themes/{a.id}.webp',[f.shot()],quality=91)
if __name__=='__main__':
    keep=S/'looks.js';old=json.loads(keep.read_text('utf8').split('=',1)[1]) if keep.exists() else {}
    if do('cast'):old['cast']=cast()
    if do('trim'):trim()
    if do('themes'):old['themes']=themes()
    if do('stills'):stills()
    keep.write_text('// Written by build/site_art.py from the packs in themes/ and characters/.\nconst looks='+json.dumps(old,ensure_ascii=False,separators=(',',':'))+'\n','utf8',newline='\n')
    finish()
