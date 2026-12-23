"""Spider-Man's two wrist anchors, web travel, and user-controlled throws on one or two displays."""
import math,random,sys
sys.path[:0]=['app','build']
from film import Film,finish,QPainter,QColor,QImage
from cast import Stage
from kinds import sprite_frame
import spider
from spider_web import Webs

random.seed(374)
film=Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
hub=film.h
look=hub.packs.cast[spider.ID]
assert spider.available(look)
assert set(spider.MOVES)<=set(look.tricks)


def stage(other=None):
    s=Stage(hub,film.i,look)
    s.setGeometry(0,0,960,540)
    s.left,s.right,s.floor=0,960,538
    s.anchor=lambda:(480.,30.)
    s.gx,s.gy=480.,30+s.want
    s.len.snap(s.want)
    s.join()
    s.hang()
    s.next=1e9
    s.pointer=lambda:(702.,280.)
    if other:
        s.displays=lambda:[(s.i,(0.,0.,960.,538.)),('other',other)]
        s.shares=lambda i:True
    return s


def home(s):
    b=s.hero
    assert b.mode=='rope' and b.stance=='invert' and abs(b.turn.v-180)<.1
    assert sprite_frame(b)=='invert'
    assert math.dist(s.grip(),look.parts.point('invert','ankle'))<1e-5
    assert not (s.things or s.strings or s.pivot or s.ground_rows or s.wings or s.theatre or s.grab)
    assert (s.left,s.right)==(0,960)


def repaint(web):
    image=QImage(960,540,QImage.Format_RGB32)
    image.fill(QColor('#425778'))
    blank=image.copy()
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        web.draw(p)
        p.fillRect(web.rect().toAlignedRect(),QColor('#425778'))
    assert image==blank,web.rect()


def check_crawl():
    parts=look.parts
    cycle=parts.motion['wall-crawl']
    assert len(set(cycle))==32
    # Include the seam into the next cycle. At least one palm and one boot
    # must hold exactly the same spot on the surface between adjacent poses.
    last={}
    moving=set()
    for i in range(len(cycle)+1):
        key,rise=spider.wall_pose(parts,i/len(cycle))
        assert abs(parts.box[key].right()-parts.box['wall-a'].right())<.001
        points={}
        for limb in ('carry','grip','ankle','foot'):
            x,y=parts.point(key,limb)
            points[limb]=x,y-rise
        if last:
            planted={k for k,pos in points.items() if math.dist(pos,last[k])<.001}
            assert planted & {'carry','grip'} and planted & {'ankle','foot'},(i,planted)
            assert all(abs(parts.box[key].right()-points[k][0])<.35 for k in planted)
            moving.update(points.keys()-planted)
        last=points
    assert moving==set(last)
    for side in (-1,1):
        for action in ('wall_run','playtime'):
            s=stage()
            s.anchor=lambda:(480.-20*side,30.)
            s.hero.face=side
            s.gx=s.anchor()[0]
            s.hang()
            assert s.perform(action)
            positions=[]
            for _ in range(980):
                s.advance(1/60)
                scene=s.suit_scene
                frame=scene.rig.key if scene and scene.rig else sprite_frame(s.hero)
                if frame in cycle:
                    edge=scene.base[0]+side*76 if scene else s.right if side>0 else s.left
                    box=s.hero.picture_transform().mapRect(parts.box[frame])
                    assert abs((box.right() if side>0 else box.left())-edge)<.01
                    assert 0<box.top()<box.bottom()<s.floor
                    assert not scene or scene.rig.whole
                    positions.append(s.hero.y)
                if not s.performing:break
            assert len(positions)>60 and positions[0]-positions[-1]>60,(side,action)
            home(s)
            s.deleteLater()


check_crawl()
s=stage()
home(s)
grip=look.parts.point('invert','grip')
greeting=look.parts.motion['invert-greeting']
release=look.parts.motion['invert-release']
assert greeting[:2]==('invert','invert-open') and greeting[-2:]==('invert-open','invert')
for key in ('invert','invert-cast',*greeting,*release):
    # The supporting hand stays between the boots while the other hand moves.
    assert look.parts.point(key,'grip')==look.parts.point(key,'ankle')==grip,key
assert s.perform('invert_suit')
folded=0
for _ in range(480):
    s.advance(1/60)
    scene=s.suit_scene
    if scene and scene.rig and abs(s.hero.turn.v)>=90:
        assert scene.rig.key=='invert' and scene.rig.whole
        folded+=1
    if not s.performing:break
assert folded>60
home(s)
mark=[]
s.release((360,0))
s.begin(s.life())
for _ in range(360):
    s.advance(1/60)
    mark.append(sprite_frame(s.hero))
    if s.hero.mode=='rope':break
assert 'crouch' in mark and 'web-cast' in mark and 'stride-a' not in mark
home(s)
for key in ('wave','swing','climb'):
    assert s.perform(key)
    poses=[]
    for _ in range(400):
        s.advance(1/60)
        frame=sprite_frame(s.hero)
        if not poses or poses[-1]!=frame:poses.append(frame)
        assert math.dist(s.grip(),look.parts.point('invert','ankle'))<1e-5
        if not s.performing:break
    if key=='wave':assert tuple(poses)==greeting,poses
    home(s)
for key in spider.MOVES:
    assert s.perform(key)
    seen=set()
    for n in range(950):
        s.advance(1/60)
        seen.add(sprite_frame(s.hero))
        for web in s.strings:
            if isinstance(web,Webs) and n%9==0:repaint(web)
        if not s.performing:break
    assert n<949 and len(seen)>1,(key,n,seen)
    if key=='web_greeting':assert set(greeting)<=seen
    if key=='web_patrol':assert {*release,'invert-cast'}<=seen
    home(s)
    print(key,round(n/60,2),'seconds',flush=True)
for mode in ('On events','Off','Often'):
    hub.o['displayActions']=mode
    for reason,key in spider.EVENTS.items():
        assert s.director._scene(reason)==(None if mode=='Off' else key)
    if mode!='Often':
        assert all(s.director.choose(look.tricks) not in spider.EVENTS.values() for _ in range(20))
s.deleteLater()


def throw(s,ball,x,y,vx,vy):
    ball.held=True
    s.grab=ball
    for _ in range(7):
        ball.x,ball.y=x,y
        s.advance(1/60)
        assert not ball.fixed and (ball.x,ball.y)==(x,y)
    ball.held=False
    s.grab=None
    ball.vx,ball.vy=vx,vy


def game(other=None):
    s=stage(other)
    assert s.perform('fetch')
    for _ in range(128):s.advance(1/60)
    ball,=s.things
    assert not ball.fixed and ball.grab
    return s,ball


left=(-960.,40.,960.,360.)
right=(960.,-130.,1200.,630.)
for other,attempts in (
        (None,[(672.,340.,-880.,-660.),(500.,385.,140.,-80.)]),
        (left,[(-787.,190.,-160.,-230.)]),
        (right,[(1800.,70.,200.,-390.)])):
    s,ball=game(other)
    for trial in attempts:
        throw(s,ball,*trial)
        frames=set()
        net=held=0
        far=0
        catch=None
        prev=s.hero.x,s.hero.y
        jump=0
        for n in range(1050):
            s.advance(1/60)
            b=s.hero
            now=b.x,b.y
            jump=max(jump,math.dist(prev,now))
            prev=now
            far=max(far,abs(b.x-480))
            frames.add(sprite_frame(b))
            assert b.y<=s.ground(b.x)+1,now
            if ball.fixed:
                if catch is None:catch=n
                net+=any(w.net is not None for w in s.strings)
                if b.clip_frame in ('web-carry','web-zip') and n>catch+40:
                    assert math.dist((ball.x,ball.y),b.hand())<ball.r+1
                    held+=1
                    if held>15 and math.dist((ball.x,ball.y),s.pointer())<115:break
            else:assert catch is None,'The actor must not throw the ball'
        assert catch is not None and catch>20 and held>15 and net>0 and n<1049,(frames,n,held)
        assert {'web-snag','web-carry'}<=frames
        if other:assert far>950 and 'web-zip' in frames,(other,far,frames)
        assert jump<50,(jump,other)
        print('caught',trial,'at',round(catch/60,2),'s, offered at',round(n/60,2),'s, max step',round(jump,2))
    for _ in range(1200):
        s.advance(1/60)
        if not s.performing:break
    home(s)
    s.deleteLater()

# Re-grab before and after web contact, then disconnect a display mid-swing.
for moment in ('web-snag','web-carry','web-zip'):
    s,ball=game(left)
    throw(s,ball,-700,205,30,-60)
    for _ in range(600):
        s.advance(1/60)
        if s.hero.clip_frame==moment:break
    assert s.hero.clip_frame==moment
    throw(s,ball,600,295,-300,-90)
    assert not ball.fixed and not any(w.net for w in s.strings)
    s.shares=lambda i:False
    for _ in range(500):
        s.advance(1/60)
        if not s.performing:break
    home(s)
    s.deleteLater()

for key in ('fetch','web_sling','spider_sense'):
    s=stage(left)
    assert s.perform(key)
    for _ in range(94):s.advance(1/60)
    s.clear()
    s.begin(s.life())
    s.advance(1/60)
    home(s)
    s.deleteLater()
print('Spider-Man wrist shots, ankle grip, screen edges, throws, handoff and interruptions passed.',flush=True)
film.close()
finish()
