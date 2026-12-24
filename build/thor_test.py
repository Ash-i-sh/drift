"""Thor's flight poses and sockets, cues, interruptible catch and return to the notch."""
import random, sys
from math import dist
from types import SimpleNamespace
sys.path[:0] = ['app','build']
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from cast import Stage
from film import Film, finish
from kinds import sprite_frame
from screen_play import PLAY, menu
from thor import EVENTS, ID, MOVES, Asgardian, HammerPull, ready
from thor_ball import palm
from thor_games import GAMES, POINTS

film = Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look = film.h.packs.cast[ID]
parts = look.parts
assert ready(look) and set(MOVES)<=set(look.tricks)
assert not ready(SimpleNamespace(id=ID,parts=SimpleNamespace(point=parts.point,motion={})))
for key,image in parts.raw.items():
    if key in ('head','head-shut','mjolnir'):continue
    box = parts.box[key]
    for name in ('carry','other','eye','eye2','mouth','haft','axe','l0','r0','l1','r1','l2','r2'):
        x,y = parts.point(key,name)
        u = round((x-box.x())*image.width()/box.width())
        v = round((y-box.y())*image.height()/box.height())
        assert image.pixelColor(u,v).alpha()>220,(key,name)
# Stormbreaker has a long two-handed haft. Its blade socket must follow the enlarged head.
def reach(key,grip,tip):
    return dist(parts.point(key,grip),parts.point(key,tip))


# He grips near the bindings at rest, then slides back for the strike.
# Compare the weapons at full reach and check the tail behind his fist.
assert reach('ward-09','axe','blade')>2.5*reach('ward-09','haft','hammer')
assert parts.point('idle','axe')[0]-parts.box['idle'].left()>5.5
# The hands hang near the same height. Stormbreaker angles down and
# inward beside the knee while both boots remain visible.
for key in ['idle',*parts.motion['storm-drift'],*parts.motion['storm-blink']]:
    hand_x,hand_y = parts.point(key,'axe')
    blade_x,blade_y = parts.point(key,'blade')
    assert abs(hand_y-parts.point(key,'haft')[1])<1, key
    assert 3<blade_x-hand_x<3.7 and 4<blade_y-hand_y<4.7, key
    left_x,left_y = parts.point(key,'left')
    right_x,right_y = parts.point(key,'right')
    assert blade_x<left_x<0<right_x and left_y-blade_y>6, key
    assert abs(left_y-right_y)<.35, (key,left_y,right_y)
# Return to the same grip from either flight direction and on a blink.
for key in ('east-31','west-31',*parts.motion['storm-blink']):
    for socket in ('axe','blade'):
        assert dist(parts.point(key,socket),parts.point('drift-00',socket))<.05, (key,socket)
# Stormbreaker crosses above the crown from the raised fist toward
# the centre. Mjolnir points outward from the other arm.
for key in ('ward-08','ward-09','ward-10'):
    x,y = parts.point(key,'axe')
    end,top = parts.point(key,'blade')
    eye_x,eye_y = parts.point(key,'eye')
    assert x<eye_x<end and top<y<eye_y-4, key
    assert .58<(y-top)/(end-x)<.9, key
x,y = parts.point('rise-13','haft')
end,top = parts.point('rise-13','hammer')
assert top<y<parts.point('rise-13','eye')[1] and end-x>y-top
# No part of the orbit passes over the eyes in the compact proportions.
for key in parts.motion['storm-bolt'][1:-1]:
    assert reach(key,'eye2','hammer')>5.,key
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
    assert getattr(s.hero,'thunder',None) is None
    s.deleteLater()


s = stage()
assert s.hoverer is Asgardian
popup = menu(s)
assert [a.text() for a in popup.actions() if a.text()]==[*PLAY.values(),*MOVES.values(),'Companion settings…']
seen = set()
for _ in range(300):
    s.advance(1/60)
    seen.add(sprite_frame(s.hero))
assert seen==set(parts.motion['storm-drift']+parts.motion['storm-blink'])
film.h.o.update(displayActions='Often',calm=False)
for trigger,move in EVENTS.items():assert s.director._scene(trigger)==move
film.h.o['displayActions'] = 'Off'
for trigger in EVENTS:assert s.director._scene(trigger) is None
reset(s)

# The load trails the moving target. Sampling at a different display rate
# must preserve the arc, acceleration, and landing.
def path(rate):
    pull = HammerPull((0.,0.),(540.,0.),1.)
    return [pull.advance(j/rate) for j in range(rate+1)]


at30,at120 = path(30),path(120)
assert max(dist(a,b) for a,b in zip(at30,at120[::4]))<.1
assert 0<at30[6][0]<54 and at30[15][1]<-35
assert at30[-1]==(540.,0.)

# With the arm fully extended the hammer leads along the path, in either direction.
for dest in [(835.,225.),(122.,328.)]:
    s = stage()
    g = Asgardian(s)
    spins = []
    flying = 0
    cruise = set()
    last = g.center
    for _ in g.fly(dest,1.2):
        frame = g.body.clip_frame
        assert g.loose is None
        if frame.startswith('bolt-') and (not spins or spins[-1]!=frame):spins.append(frame)
        if g.drive==1:
            flying += 1
            cruise.add(frame)
            cx,cy = g.center
            vx,vy = cx-last[0],cy-last[1]
            hx,hy = g.head()
            assert (hx-cx)*vx+(hy-cy)*vy>.99*dist(last,g.center)*dist(g.head(),g.center)
        last = g.center
        s.clock += 1/120
    assert tuple(spins)==2*parts.motion['storm-bolt'][1:-1] and flying>55
    direction = 'east' if dest[0]>480 else 'west'
    assert cruise=={f'{direction}-{i:02}' for i in range(8,24)},cruise
    assert len({parts.point(k,'blade') for k in cruise})==16
    assert len({parts.point(k,'left') for k in cruise})>6
    assert dist(g.center,dest)<.01
    g.done()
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
    released = False
    open_hand = False
    for i in range(1500):
        s.advance(1/30)
        if not i and key in GAMES:
            game = s.spectacle
            assert type(game)==GAMES[key]
        if not s.performing:break
        if s.hero.clip_frame:
            frames.add(s.hero.clip_frame)
            actor = s.hero.thunder
            if actor and key in ('bifrost','sky_strike') and s.hero.clip_frame.startswith('ward-'):
                pose = s.hero.clip_frame
                assert actor.point(0,parts.box[pose].top())[1]>s.anchor()[1]+8, (key,pose)
            if actor and key=='hammer_recall' and s.hero.clip_frame.startswith('flight-'):
                fingers_open = int(s.hero.clip_frame[-2:])>=7
                assert fingers_open==(actor.loose is not None)
                open_hand |= fingers_open
            if actor and actor.loose:
                released |= dist(actor.head(),actor.held())>76
            if actor and key=='bubbles':
                assert dist(game.beam_origin(),actor.blade())<.01
    assert not s.performing and len(frames)>9 and 'hang' not in frames,(key,frames)
    if key=='sky_strike':assert {'ward-09','ward-14'}<=frames
    if key=='cyclone':assert not released and {'bolt-08','east-12','west-12'}<=frames
    if key=='bifrost':assert not released and 'ward-09' in frames
    if key=='hammer_recall':assert released and open_hand and 'flight-13' in frames
    if key=='stars':assert len(game.picture.points)==len(POINTS) and all(game.picture.sent)
    if key=='bubbles':
        assert game.count==len(game.rows) and game.shots
        assert 'sweep-12' in frames
    if key=='planes':
        assert 'bolt-09' in frames
        for row in game.rows:
            assert row['sent'] and dist(game.course(row,row['born']),row['sent'])<.01
    if key=='ribbon':assert game.tip and game.path and not released and any(f.startswith(('east-','west-')) for f in frames),frames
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
    assert ball.fixed and ball.front and i>20 and g.loose
    assert dist((ball.x,ball.y),g.head())<ball.r+11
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
print('Thor passed the hover, power, game, mid-catch grab and interruption checks.')
film.close()
finish()
