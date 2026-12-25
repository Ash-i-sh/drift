"""Scarlet Witch's spell sockets, cues, interruptible catch and return to the notch."""
import random, sys
from math import dist
from types import SimpleNamespace
sys.path[:0] = ['app','build']
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from cast import Stage
from film import Film, finish
from kinds import sprite_frame
from scarlet import EVENTS, ID, MOVES, PREFIX, Witch, ready
from scarlet_ball import palm
from scarlet_games import GAMES, CROWN

film = Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look = film.h.packs.cast[ID]
parts = look.parts
assert ready(look) and set(MOVES)<=set(look.tricks)
assert not ready(SimpleNamespace(id=ID,parts=SimpleNamespace(point=parts.point,motion={})))
for key,image in parts.raw.items():
    if key in ('head','head-shut'):continue
    box = parts.box[key]
    sockets = ['carry','other']
    if key.startswith(('channel-','ward-','bolt-')):sockets += ['iris','iris2']
    for name in sockets:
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
assert s.hoverer is Witch
# The rest never stands still, and shows every picture it has, the blink too.
rest = parts.motion['hex-rest']
seen,held,now = set(),0,None
for _ in range(2400):
    s.advance(1/60)
    key = sprite_frame(s.hero)
    held = held+1 if key==now else 0
    now = key
    seen.add(key)
    assert held<9,key
own = {k for k in seen if k.startswith('act-')}     # now and then she does something of her own, unasked
assert own and seen-own==set(rest+parts.motion['hex-rest-blink'])


def shown(n):
    row = []
    for _ in range(n):
        s.advance(1/60)
        row.append(sprite_frame(s.hero))
    return row


often = film.h.o.get('adventure')
film.h.o['adventure'] = 'Never'     # from here only what the test asks for
while s.hero.sprite_action:shown(1)
# Pushed aside, hair and coat stream after her, go too far and swing back. Then she rests again, from the first picture on.
sway,lift,wink = (parts.motion[k] for k in ('hex-sway','hex-lift','hex-rest-blink'))


def flows(row):
    """No cut: in a row the next picture is a neighbour, and from one row to the other the way goes through the middle."""
    where = {k:(name,i-(len(seq)-1)/2) for name,seq in (('sway',sway),('lift',lift)) for i,k in enumerate(seq)}
    where.update({k:('rest',i if i<len(rest)/2 else i-len(rest)) for i,k in enumerate(rest)})
    where.update({k:('rest',i) for i,k in enumerate(wink)})
    for a,b in zip(row,row[1:]):
        (n1,i),(n2,j) = where[a],where[b]
        step = min(abs(i-j),len(rest)-abs(i-j)) if n1==n2=='rest' else abs(i-j) if n1==n2 else abs(i)+abs(j)
        assert step<=6,(a,b)


s.gvx = 620.
row = shown(200)
flows(row)
reach = [sway.index(k) for k in row if k in sway]
assert min(reach)<2 and max(reach)>9
calm = max(i for i,k in enumerate(row) if k in sway)+1
assert row[calm] in (rest[0],wink[0]) and set(row[calm:])<=set(rest+wink)
s.len.to = s.want*.5
row = shown(50)
s.len.to = s.want
row += shown(120)
flows(row)
assert set(row)&set(lift[:3]) and set(row)&set(lift[-3:])
# After a spell she hovers on in her rest at once: no other picture comes between.
assert s.perform('weave_hex')
while s.performing:shown(1)
assert set(shown(40))<=set(rest+wink)
# A wave begins without a cut, whatever she looks at just then, and takes no longer than before.
shown(40)
assert sprite_frame(s.hero) not in rest[:4]
t0 = s.clock
assert s.perform('wave')
row = []
while s.performing:row += shown(1)
assert abs(s.clock-t0-1.78)<.04
home = parts.motion['hex-home']
assert row.index(home[0])<row.index(home[1])<row.index(parts.motion['hex-greet'][0])
flows([k for k in row[:row.index(home[0])]])
shown(30)


def mouse(kind,x,y,held=Qt.LeftButton):
    pt = QPointF(x,y)
    s.pointer = lambda:(x,y)
    what = {QEvent.MouseButtonPress:s.mousePressEvent,QEvent.MouseMove:s.mouseMoveEvent,QEvent.MouseButtonRelease:s.mouseReleaseEvent}[kind]
    what(QMouseEvent(kind,pt,pt,Qt.NoButton if kind==QEvent.MouseMove else Qt.LeftButton,held,Qt.NoModifier))


# Pulled off her place and thrown she floats too. Nobody holds on to a rope that is not there.
x,y = s.hero.x,s.hero.y
mouse(QEvent.MouseButtonPress,x,y)
row = []
for n in range(1,61):
    mouse(QEvent.MouseMove,x-300*(n/60)**2,y+330*n/60)
    row += shown(1)
assert s.hero.mode=='air'
s.throw = 420.,-560.
mouse(QEvent.MouseButtonRelease,x-300,y+330,Qt.NoButton)
assert s.hero.mode=='air' and not s.grab
while s.hero.mode=='air':row += shown(1)
assert row.pop()=='idle' and s.hero.mode=='floor'
assert all(len(parts.between[k,'idle'])==2 for k in lift[-3:])     # the way on to her feet
assert set(row)<=set(rest+wink+sway+lift)
assert set(row)&set(lift[:3]) and set(row)&set(lift[-3:])
flows(row[1:])
for _ in range(900):     # and she comes back by herself
    shown(1)
    if s.hero.mode=='rope' and s.rope and not s.hero.clip_frame:break
s.clear()
s.begin(s.life())
shown(60)
# Between any two poses of a spell there are two more pictures, and the light in her eyes knows where they belong.
from scarlet import place, sample
for name in ('rise','channel','ward','bolt','sweep','flight'):
    seq = parts.motion[PREFIX+name]
    for i,(a,b) in enumerate(zip(seq,seq[1:])):
        way = parts.between[a,b]
        assert len(way)==2 and [sample(parts,name,i+k/3) for k in range(4)]==[a,*way,b]
        assert parts.between[b,a]==way[::-1]
        if name in ('channel','ward','bolt'):
            assert abs(place(parts,name,way[0])-i-1/3)<1e-6
            if i and i<len(seq)-2:assert parts.point(way[0],'iris')
# Her own actions begin in the first picture of the rest, and end in it.
assert set(look.own)=={'act-threads','act-levitate','act-hair'}
for key,act in look.own.items():
    assert 1<=act['times']<=8 and not act['big'] and 12<=parts.pace[key]<=18
    assert s.perform(key)
    row = []
    while s.performing:row += shown(1)
    seq = parts.motion[key]
    first = row.index(seq[0])
    assert first<60 and row[first-1]==rest[0] and set(seq)<=set(row[first:])
    assert row[-1] in rest[:12] and not s.hero.clip_frame and not s.hero.sprite_action
    s.perform(key)
    shown(12)
    s.clear()
    s.begin(s.life())
    assert not s.hero.clip_frame
    shown(30)
assert s.perform('wave')
assert len(set(shown(90))&set(parts.motion['hex-greet']))>45
shown(60)
film.h.o['adventure'] = often
film.h.o.update(displayActions='Often',calm=False)
for trigger,move in EVENTS.items():assert s.director._scene(trigger)==move
film.h.o['displayActions'] = 'Off'
for trigger in EVENTS:assert s.director._scene(trigger) is None
reset(s)

for key in (*MOVES,*GAMES):
    s = stage()
    assert s.perform(key)
    frames = set()
    held,now = 0,None
    for i in range(1500):
        s.advance(1/30)
        held = held+1 if s.hero.clip_frame==now else 0
        now = s.hero.clip_frame
        assert held<15 or now in (None,'flight-13'),(key,now,'stands still')     # that one is behind the gate
        if not i and key in GAMES:
            game = s.spectacle
            assert type(game)==GAMES[key]
        if not s.performing:break
        if s.hero.clip_frame:frames.add(s.hero.clip_frame)
    assert not s.performing and 'flight-13' in frames and 'ward-09' in frames
    if key=='stars':assert len(game.picture.points)==len(CROWN) and all(game.picture.sent)
    if key=='bubbles':assert game.count==len(game.rows)
    if key=='planes':assert all(row['sent'] for row in game.rows)
    if key=='ribbon':assert game.tip and game.path
    print(key,len(frames),'poses')
    reset(s)


def throw(s,ball,vx):
    pt = QPointF(ball.x,ball.y)
    s.mousePressEvent(QMouseEvent(QEvent.MouseButtonPress,pt,pt,Qt.LeftButton,Qt.LeftButton,Qt.NoModifier))
    for _ in range(26):s.advance(1/60)
    assert s.grab is ball and not ball.fixed and not s.strings[0].field
    s.throw = vx,-580.
    s.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease,pt,pt,Qt.LeftButton,Qt.NoButton,Qt.NoModifier))


s = stage()
assert s.perform('fetch')
for _ in range(145):s.advance(1/60)
ball, = s.things
g, = s.strings
for vx in (-930.,820.):
    # Grab the first throw out of its orbit, then wait for the second delivery.
    throw(s,ball,vx)
    for i in range(320):
        s.advance(1/60)
        if ball.fixed:break
    assert ball.fixed and ball.front and i>20
    for _ in range(18):
        s.advance(1/60)
        assert g.field[0]==(ball.x,ball.y)
for _ in range(212):s.advance(1/60)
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
print('Scarlet Witch passed the hover, spell, game, mid-catch grab and interruption checks.')
film.close()
finish()
