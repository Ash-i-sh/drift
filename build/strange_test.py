"""Doctor Strange's spell sockets, cues, interruptible catch and return to the notch."""
import random, sys
from math import dist
from types import SimpleNamespace
sys.path[:0] = ['app','build']
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QImage, QMouseEvent, QPainter
from cast import Stage
from film import Film, finish
from kinds import sprite_frame
from screen_play import PLAY, menu
from strange import EVENTS, ID, MOVES, Sorcerer, ready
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
seen = set()
for _ in range(300):
    s.advance(1/60)
    seen.add(sprite_frame(s.hero))
assert seen==set(parts.motion['gate-drift']+parts.motion['gate-blink'])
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
    assert not s.performing and 'flight-13' in frames and 'channel-15' in frames,key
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
print('Doctor Strange passed the hover, spell, game, mid-catch grab and interruption checks.')
film.close()
finish()
