"""Superman's flight poses and sockets, cues, interruptible catch and return to the notch."""
import copy, random, sys
from math import dist
from types import SimpleNamespace
sys.path[:0] = ['app','build']
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QImage, QMouseEvent, QPainter
import super_cape, supple
from cast import Stage
from film import Film, finish
from kinds import sprite_frame
from screen_play import PLAY, menu
from superman import EVENTS, ID, MOVES, Kryptonian, ready
from super_ball import palm
from super_games import GAMES, POINTS

film = Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look = film.h.packs.cast[ID]
parts = look.parts
assert ready(look) and set(MOVES)<=set(look.tricks)
assert not ready(SimpleNamespace(id=ID,parts=SimpleNamespace(point=parts.point,motion={})))
for key,image in parts.raw.items():
    if key in ('head','head-shut') or key.startswith('cape-'):continue
    box = parts.box[key]
    for name in ('carry','other','eye','eye2','mouth','shield'):
        x,y = parts.point(key,name)
        u = round((x-box.x())*image.width()/box.width())
        v = round((y-box.y())*image.height()/box.height())
        assert image.pixelColor(u,v).alpha()>220,(key,name)
for seq in ('hang','climb','greeting'):
    for key in parts.motion[seq]:
        assert parts.point(key,'other')==parts.point('hang','grip')==parts.point(key,'grip')


def stage():
    random.seed(6)
    s = Stage(film.h,film.i,look)
    s.resize(960,540)
    s.left,s.right,s.floor = 0,960,538
    s.anchor = lambda:(480.,30.)
    s.gx,s.gy = 480.,30+s.want
    s.len.snap(s.want)
    s.join()
    s.hang()
    s.next = 1e9
    s.pointer = lambda:(745.,255.)
    return s


def reset(s):
    assert s.hero.mode=='rope' and s.rope and not s.hero.clip_frame
    assert s.hero.aperture is None and not s.hero.hidden
    assert not (s.strings or s.things or s.spectacle or s.grab or s.wings or s.ground_rows)
    s.deleteLater()


s = stage()
assert s.hoverer is Kryptonian
popup = menu(s)
assert [a.text() for a in popup.actions() if a.text()]==[*PLAY.values(),*MOVES.values(),'Companion settings…']
s.begin(iter([1e9]))     # only his rest, none of his own small actions
seen = set()
for _ in range(300):
    s.advance(1/60)
    seen.add(sprite_frame(s.hero))
rest = parts.motion['sky-rest']
assert set(rest)-seen<=set(rest)-set(parts.motion['sky-rest-blink']) and seen<=set(rest+parts.motion['sky-rest-blink']),seen
assert len(rest)>=32 and any(k.startswith('rest-blink') for k in seen)
film.h.o.update(displayActions='Often',calm=False)
for trigger,move in EVENTS.items():assert s.director._scene(trigger)==move
film.h.o['displayActions'] = 'Off'
for trigger in EVENTS:assert s.director._scene(trigger) is None
reset(s)

for key in (*MOVES,*GAMES):
    s = stage()
    if key in MOVES:
        popup = menu(s)
        action, = [a for a in popup.actions() if a.text()==MOVES[key]]
        action.trigger()
        assert s.lasttrick==key or s.pending_trick==key
    else:
        assert s.perform(key)
    frames = set()
    for i in range(1500):
        s.advance(1/30)
        if not i and key in GAMES:
            game = s.spectacle
            assert type(game)==GAMES[key]
        if not s.performing:break
        if s.hero.clip_frame:frames.add(s.hero.clip_frame)
    assert not s.performing and len(frames)>9 and 'hang' not in frames,(key,frames)
    if key=='sonic_clap':assert 'ward-12' in frames
    if key=='solar_charge':assert 'ward-05' in frames
    if key=='sky_rescue':assert 'channel-15' in frames
    if key=='stars':assert len(game.picture.points)==len(POINTS) and all(game.picture.sent)
    if key=='bubbles':
        assert game.count==len(game.rows) and game.shots
        assert 'sweep-12' in frames
    if key=='planes':
        assert 'bolt-09' in frames
        for row in game.rows:
            assert row['sent'] and dist(game.course(row,row['born']),row['sent'])<.01
    if key=='ribbon':assert game.tip and game.path and {'flight-13','rise-13'}<=frames,frames
    print(key,len(frames),'poses')
    reset(s)


def throw(s,ball,vx):
    pt = QPointF(ball.x,ball.y)
    s.mousePressEvent(QMouseEvent(QEvent.MouseButtonPress,pt,pt,Qt.LeftButton,Qt.LeftButton,Qt.NoModifier))
    for _ in range(26):s.advance(1/60)
    assert s.grab is ball and not ball.fixed and not ball.front
    s.throw = vx,-580.
    s.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease,pt,pt,Qt.LeftButton,Qt.NoButton,Qt.NoModifier))


s = stage()
assert s.perform('fetch')
for _ in range(145):s.advance(1/60)
ball, = s.things
g, = s.strings
for vx in (-930.,820.):
    # Grab the first throw during the catch, then wait for the second delivery.
    throw(s,ball,vx)
    for i in range(320):
        s.advance(1/60)
        if ball.fixed:break
    assert ball.fixed and ball.front and i>20
    for _ in range(22):
        before = ball.x,ball.y
        s.advance(1/60)
        assert ball.fixed and dist(before,(ball.x,ball.y))<32
    assert s.hero.clip_frame.startswith('channel-')
for _ in range(212):s.advance(1/60)
assert s.hero.clip_frame=='channel-15'
assert dist((ball.x,ball.y),palm(g,ball))<.1 and dist(palm(g,ball),s.pointer())<34
throw(s,ball,935.)
s.clear()
s.begin(s.life())
reset(s)
for key in (*GAMES,*MOVES):
    s = stage()
    assert s.perform(key)
    for _ in range(137):s.advance(1/60)
    s.clear()
    s.begin(s.life())
    reset(s)


# His rest, his own small actions, the loose cape and the ways between the pictures.
def drawn(s,z=1.):
    paper = QImage(round(960*z),round(540*z),QImage.Format_ARGB32_Premultiplied)
    paper.fill(0)
    p = QPainter(paper)
    p.scale(z,z)
    s.paint(p)
    p.end()
    return paper


def red(image,left,right,top,bottom):
    # Pixels of the cape in one part of the display.
    data,step = bytes(image.constBits()),image.bytesPerLine()
    n = 0
    for y in range(round(top),round(bottom)):
        for x in range(round(left),round(right)):
            blue,green,strong,cover = data[y*step+4*x:y*step+4*x+4]
            n += cover>200 and strong>30 and green<strong*.3
    return n


for name in ('sky-rise','sky-flight','sky-channel','sky-ward','sky-bolt','sky-sweep','sky-drift'):
    row = parts.motion[name]
    steps = [(a,c) for a,c in zip(row,row[1:]) if a!=c and max(dist(parts.point(a,n),parts.point(c,n)) for n in ('carry','other','eye','mouth'))>.35]
    painted = [q for q in steps if q in parts.between or q[::-1] in parts.between]
    assert len(painted)>=len(steps)*.8,(name,set(steps)-set(painted))
assert all((k,'drift-00') in parts.between and (k,'idle') in parts.between for k in rest)
assert len(parts.motion['walk'])>=24

def veil(image,b):
    # How much of the cape round him can be seen through, against what covers.
    data,step = bytes(image.constBits()),image.bytesPerLine()
    thin = full = 0
    for y in range(round(b.y-30),round(b.y+48),2):
        for x in range(round(b.x-72),round(b.x+72),2):
            blue,green,strong,cover = data[y*step+4*x:y*step+4*x+4]
            if strong*255>30*max(1,cover) and green<strong*.3:
                thin += 24<cover<=190
                full += cover>190
    return thin/max(1,full)


# His eyes stay as blue as they are painted: saving small pictures had turned them grey.
def blue(key):
    image,box,got = parts.raw[key],parts.box[key],[]
    for eye in ('eye','eye2'):
        x,y = parts.point(key,eye)
        u,v = round((x-box.x())*image.width()/box.width()),round((y-box.y())*image.height()/box.height())
        near = [image.pixelColor(u+i,v+j) for i in range(-13,14) for j in range(-8,9) if image.valid(u+i,v+j)]
        got += sorted((c.blue()-c.red() for c in near if c.alpha()>250),reverse=True)[:12]
    return sum(got)/len(got)


lost = [blue(k)-blue(super_cape.skin(parts,k)) for k in dict.fromkeys(parts.motion['sky-bolt']+parts.motion['sky-drift'])]
assert sum(lost)/len(lost)<10,('his eyes lost their colour',sum(lost)/len(lost))

# Every pose he is seen in has its picture without the cape, and there is cloth for every strength of the wind.
seen = {k for n in parts.motion if n.startswith('sky-') and not n.startswith('sky-rest') for k in parts.motion[n]}|{'idle','act','react','offer','hang',*(k for k in parts.motion['walk'] if not k.startswith('way-'))}
assert all(parts.point(super_cape.skin(parts,k),'cape') for k in seen),[k for k in seen if not parts.point(super_cape.skin(parts,k),'cape')]
assert all(parts.point(k,'cape') for row in parts.between.values() for k in row if k!='drift-00')
winds = [parts.extra[k]['hem'] for k in parts.motion[super_cape.CAPE]]
assert len(winds)>=16 and winds==sorted(winds) and winds[0]<.5 and winds[-1]>=super_cape.FAR and max(c-a for a,c in zip(winds,winds[1:]))<1.5
s = stage()
s.begin(iter([1e9]))
high,thin = [],[]
for i in range(240):
    s.advance(1/60)
    image = drawn(s)
    high.append(s.hero.y)
    if i%8==0:thin.append(veil(image,s.hero))
assert 5<max(high)-min(high)<16 and max(abs(a-c) for a,c in zip(high,high[1:]))<.5,'he rises and sinks with his breath'
f = super_cape.flight(s.hero)
assert abs(f.hem)<9,'and the cape hangs while the air is still'
assert max(thin)<.24 and sum(thin)/len(thin)<.17,('the cape is never seen through',max(thin),sum(thin)/len(thin))
home = s.anchor
place = [480.]
s.anchor = lambda:(place[0],30.)
hems = []
for i in range(200):
    if i<28:place[0] += 7
    s.advance(1/60)
    image = drawn(s)
    hems.append(f.hem)
    if i%4==0:thin.append(veil(image,s.hero))
    if i==40:
        b = s.hero
        behind,before = red(image,b.x-62,b.x-16,b.y-8,b.y+44),red(image,b.x+16,b.x+62,b.y-8,b.y+44)
        assert behind>150 and behind>3*before,(behind,before)
assert min(hems[:40])<-8 and max(hems[30:120])>1.5,'it streams back, and folds over after the stop'
assert abs(hems[-1])<10
assert max(thin)<.30 and sum(thin)/len(thin)<.18,('nor when he is pulled',max(thin),sum(thin)/len(thin))
s.anchor = home
reset(s)

# In a fall the cape is blown up behind his head, upside down it hangs towards the floor, on foot it trails behind him.
def where(image,b):
    # The middle of the red away from him, on the display.
    data,step = bytes(image.constBits()),image.bytesPerLine()
    xs = ys = n = 0
    for y in range(max(0,round(b.y-100)),min(540,round(b.y+100)),2):
        for x in range(max(0,round(b.x-100)),min(960,round(b.x+100)),2):
            blue,green,strong,cover = data[y*step+4*x:y*step+4*x+4]
            if cover>200 and strong>30 and green<strong*.3:
                xs += x
                ys += y
                n += 1
    return xs/max(1,n)-b.x,ys/max(1,n)-b.y


s = stage()
b = s.hero
for _ in range(20):
    s.advance(1/60)
    calm = where(drawn(s),b)[1]
f = super_cape.flight(b)
b.running = True
top = b.y
for i in range(24):
    # He is let fall, by hand: nothing but his place changes.
    s.clock += 1/60
    b.y = top+i*i*.7
    image = drawn(s)
assert f.fall>.8 and where(image,b)[1]<calm-14,(f.fall,where(image,b)[1],calm)
b.running = False
s.deleteLater()

s = stage()
assert s.perform('invert_suit')
low = []
for _ in range(330):
    s.advance(1/60)
    if not s.performing:break
    if abs(abs((s.hero.turn.v+s.hero.tilt.v+180)%360-180)-180)<4:low.append(where(drawn(s),s.hero)[1])
assert len(low)>30 and sum(low[8:])/len(low[8:])>18,('it hangs down past his head',len(low),low[8:12])
s.deleteLater()

s = stage()
assert s.perform('patrol')
trail = []
for i in range(330):
    s.advance(1/60)
    if not s.performing:break
    image = drawn(s,1. if i%6==0 else .2)
    f = super_cape.flight(s.hero)
    assert f.ahead in (1,-1)
    if f.key in parts.motion['walk'] and i>75:trail.append(f.hem*f.ahead)
assert len(trail)>100 and sum(q<-2 for q in trail)>len(trail)*.6,(len(trail),sum(q<-2 for q in trail))
s.deleteLater()

real,shown = supple.bent,[]
supple.bent = lambda b,p,key,fresh=True:(shown.append(key),real(b,p,key,fresh))[1]
assert {k:v['big'] for k,v in look.own.items()}=={'act-breath':False,'act-fists':False,'act-listen':False}
for key in look.own:
    s = stage()
    for _ in range(30):
        s.advance(1/60)
        drawn(s)
    assert s.perform(key) and s.lasttrick==key
    got = []
    for _ in range(600):
        s.advance(1/60)
        drawn(s,.5)
        assert s.hero.mode=='rope'
        if s.hero.sprite_action:
            got.append(sprite_frame(s.hero))
            assert not super_cape.flight(s.hero).before,'two turns of his head are never mixed'
        if not s.performing:break
    assert not s.performing and list(dict.fromkeys(got))==list(parts.motion[key]),key
    first,last = (parts.point(parts.motion[key][n],'shield') for n in (0,-1))
    assert max(dist(p,parts.point(rest[0],'shield')) for p in (first,last))<.4,key
    reset(s)

# In a story too, on the way down and back up, he is never without his cape.
hung,sheet = [],super_cape.cloth
super_cape.cloth = lambda *a:(hung.append(True),sheet(*a))[1]
s = stage()
assert s.perform('patrol')
loose = 0
for i in range(600):
    s.advance(1/60)
    if not s.performing:break
    hung.clear()
    drawn(s,.3)
    if parts.point(supple.showing(s.hero),'cape'):
        loose += 1
        assert hung,(i,supple.showing(s.hero))
assert loose>30
super_cape.cloth = sheet
reset(s)

# The wave changes its picture every 76 ms: too quick for the usual ways, and he has them all the same.
s = stage()
for _ in range(30):
    s.advance(1/60)
    drawn(s,.5)
shown.clear()
assert s.perform('wave')
for _ in range(86):
    s.advance(1/60)
    drawn(s,.5)
ways = {k for k in shown if k.startswith('way-')}
ward = {super_cape.skin(parts,k) for k in parts.motion['sky-ward']}
assert len(ways)>=12 and ward<=set(shown),(len(ways),ward-set(shown))
assert {k for k in shown if k.startswith('ease-')},'the raised knee comes down first'
for _ in range(120):s.advance(1/60)
reset(s)
supple.bent = real

# A download from before has none of these pictures and floats as it did.
plain = copy.copy(parts)
plain.motion = {k:v for k,v in parts.motion.items() if not k.startswith(('sky-rest','cape','act-'))}
plain.box = {k:v for k,v in parts.box.items() if not k.startswith('bare-')}
plain.between = {}
plain.own = {}
look.parts = plain
s = stage()
s.hero.c = look
seen = set()
for _ in range(330):
    s.advance(1/60)
    drawn(s,.3)
    seen.add(sprite_frame(s.hero))
assert seen==set(parts.motion['sky-drift']+parts.motion['sky-blink'])
reset(s)
look.parts = parts
print('Superman passed the hover, power, game, mid-catch grab, interruption, rest, cape, own action and painted way checks.')
film.close()
finish()
