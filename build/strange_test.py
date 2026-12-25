"""Doctor Strange's spell sockets, cues, interruptible catch and return to the notch."""
import random, sys
from math import dist
from types import SimpleNamespace
sys.path[:0] = ['app','build']
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QImage, QMouseEvent, QPainter
import supple
from cast import Stage
from film import Film, finish
from kinds import sprite_frame
from screen_play import PLAY, menu
from strange import EVENTS, ID, MOVES, PREFIX, Sorcerer, painted, ready, route, sample
from strange_ball import palm
from strange_games import GAMES, WINDOW

film = Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look = film.h.packs.cast[ID]
parts = look.parts
assert ready(look) and set(MOVES)<=set(look.tricks)
assert not ready(SimpleNamespace(id=ID,parts=SimpleNamespace(point=parts.point,motion={})))
for key,image in parts.raw.items():
    if key in ('head','head-shut'):continue
    box = parts.box[key]
    for name in ('carry','other'):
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
assert s.hoverer is Sorcerer
popup = menu(s)
assert [a.text() for a in popup.actions() if a.text()]==[*PLAY.values(),*MOVES.values(),'Companion settings…']
# At rest he floats through a painted round of his own, and shuts his eyes once in it.
rest,wink = parts.motion['gate-rest'],parts.motion['gate-wink']
seen,held,mood = [],0,film.h.o['adventure']
film.h.o['adventure'] = 'Never'
for _ in range(700):
    s.advance(1/60)
    key = sprite_frame(s.hero)
    assert not s.hero.give.before,'he blinks without a ghost'
    held = held+1 if seen and key==seen[-1] else 1
    seen.append(key)
    assert held<10,'frozen'
turn = [rest[0],*wink,*rest[1+len(wink):]]
fine = {key for a,b in zip(turn,turn[1:]+turn[:1]) for key in painted(parts,a,b)}
assert set(seen)==set(turn)|fine and len(fine)==len(turn),'after every picture comes one for the way, with his eyes shut too'
film.h.o['adventure'] = mood
film.h.o.update(displayActions='Often',calm=False)
for trigger,move in EVENTS.items():assert s.director._scene(trigger)==move
film.h.o['displayActions'] = 'Off'
for trigger in EVENTS:assert s.director._scene(trigger) is None
reset(s)

def rows(names):
    """Every step of a row has its pictures, so nothing in it is a cut."""
    for name in names:
        row = parts.motion[PREFIX+name]
        for a,b in zip(row,row[1:]):
            assert a==b or painted(parts,a,b),(name,a,b)


rows(('channel','ward','bolt','sweep','flight'))
tug = parts.motion['gate-tug']
for a,b in zip(tug[1:-1],tug[2:-1]):assert painted(parts,a,b),(a,b)
for key in ('rise-13','offer','react','cheer','walk-02','stride-b'):
    # Arms that hang do not jump up: they swing there, and back the same way.
    assert route(parts,'idle',key)==(*(f'idle-to-{key}-{i}' for i in range(1,5)),key),key
    assert route(parts,key,'idle')[:-1]==route(parts,'idle',key)[-2::-1],key
assert sample(parts,'bolt',3)=='bolt-03' and sample(parts,'bolt',3.4) in painted(parts,'bolt-03','bolt-04')
assert painted(parts,'bolt-04','bolt-03')==painted(parts,'bolt-03','bolt-04')[::-1]
for key in ('idle','act','react','offer','cheer','hang','walk-04','sweep-18','flight-13'):
    assert route(parts,key,rest[7])[-1]==rest[7],key


class Watch:
    """What is seen, one picture after another: from each to the next there is a short painted way, and none stays long."""
    def __init__(self,s,dt,most=0):
        self.stage,self.dt,self.last,self.seen,self.still = s,dt,None,[],0
        self.most = most or max(1,330*dt+1)

    def look(self):
        key = supple.showing(self.stage.hero)
        if self.last and key!=self.last:
            way = route(parts,self.last,key)
            assert way,('cut',self.last,key)
            assert len(way)<=self.most,('cut',self.last,key,len(way))
        assert self.most>4 or not self.stage.hero.give.before,('two pictures at once, a ghost',key)
        self.still = self.still+self.dt if key==self.last else 0
        assert self.still<1,('frozen',key)
        self.last = key
        self.seen.append(key)


# What only he does: it begins and ends in the first picture of his rest, and the cloak is a part of it.
assert set(look.own)=={'act-cloak','act-mandala','act-relic','act-wipe'} and not any(a['big'] for a in look.own.values())
for key in look.own:
    row = parts.motion[key]
    assert row[0]==row[-1]==rest[0] and len(set(row))>=40
    s = stage()
    w = Watch(s,1/60,3)
    assert s.perform(key)
    for i in range(500):
        s.advance(1/60)
        w.look()
        if not s.performing:break
    assert not s.performing and len(set(row)&set(w.seen))>.9*len(set(row)),key
    fine = {k for a,b in zip(row,row[1:]) for k in painted(parts,a,b)}
    assert fine and len(fine&set(w.seen))>.7*len(fine),(key,'where it goes fast there is one more picture between two')
    print(key,round(i/60,2),'seconds')
    reset(s)

# Pulled along, the cape stays behind, whichever way it goes.
s = stage()
w = Watch(s,1/60,4)
for speed,row in ((380,'flight'),(-380,'pull')):
    for _ in range(40):
        s.gvx = speed
        s.advance(1/60)
        w.look()
    fine = {k for a,b in zip(parts.motion[PREFIX+row],parts.motion[PREFIX+row][1:]) for k in (a,*painted(parts,a,b),b)}
    assert w.last in fine,(row,w.last)
reset(s)

# How long everything takes is as before: only what is seen on the way is new.
LASTS = dict(sling_ring=8.45,time_loop=8.45,mirror_shields=8.45)
for key in (*MOVES,*GAMES):
    s = stage()
    watch = Watch(s,1/30)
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
        watch.look()
        if not i and key in GAMES:
            game = s.spectacle
            assert type(game)==GAMES[key]
        if not s.performing:break
        if s.hero.clip_frame:frames.add(s.hero.clip_frame)
    assert not s.performing and 'flight-13' in frames and 'channel-15' in frames,key
    if key in LASTS:assert abs(i/30-LASTS[key])<.2,(key,i/30)
    assert set(parts.motion['gate-tug'])&set(watch.seen),'the cloak goes first'
    if key=='stars':assert len(game.picture.points)==len(WINDOW) and all(game.picture.sent)
    if key=='bubbles':assert game.count==len(game.rows)
    if key=='planes':
        for row in game.rows:
            when,entry,exit = game.passage(row)
            assert dist(game.course(row,when-.0001),entry)<1
            assert dist(game.course(row,when),exit)<.01
            assert dist(entry,exit)>20
    if key=='ribbon':assert game.tip and game.path
    print(key,len(frames),'poses')
    reset(s)


def throw(s,ball,vx):
    pt = QPointF(ball.x,ball.y)
    s.mousePressEvent(QMouseEvent(QEvent.MouseButtonPress,pt,pt,Qt.LeftButton,Qt.LeftButton,Qt.NoModifier))
    for _ in range(26):s.advance(1/60)
    assert s.grab is ball and not ball.fixed and s.strings[0].catch is None and ball.passage is None
    s.throw = vx,-580.
    s.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease,pt,pt,Qt.LeftButton,Qt.NoButton,Qt.NoModifier))


s = stage()
assert s.perform('fetch')
for _ in range(145):s.advance(1/60)
ball, = s.things
g, = s.strings
for vx in (-930.,820.):
    # Grab the first throw mid-transfer, then wait for the second delivery.
    throw(s,ball,vx)
    for i in range(320):
        s.advance(1/60)
        if ball.fixed:break
    assert ball.fixed and ball.front and i>20
    depths = []
    for _ in range(15):
        s.advance(1/60)
        assert g.catch is ball.passage and g.catch.open>0
        depths.append(g.catch.depth)
        # At the midpoint the upper half is above the entrance, the lower below the exit.
        if abs(g.catch.depth)<.1*ball.r:
            scene = QImage(960,540,QImage.Format_ARGB32_Premultiplied)
            scene.fill(0)
            with QPainter(scene) as p:ball.draw(p)
            for side,(x,y) in ((-1,g.catch.entry),(1,g.catch.exit)):
                for direction in (-1,1):
                    at = round(x),round(y+.46*direction*ball.r)
                    if scene.valid(*at):
                        assert bool(scene.pixelColor(*at).alpha())==(side==direction),at
        x,y = g.catch.entry if g.catch.depth<0 else g.catch.exit
        assert (ball.x,ball.y)==(x,y+g.catch.depth)
    assert min(depths)<0<max(depths) and sorted(depths)==depths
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
print('Doctor Strange passed the hover, own actions, spell, game, mid-catch grab and interruption checks, without a cut.')
film.close()
finish()
