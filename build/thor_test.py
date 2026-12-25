"""Thor's flight poses and sockets, cues, interruptible catch and return to the notch."""
import random, re, sys
from math import dist
from types import SimpleNamespace
sys.path[:0] = ['app','build']
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QImage, QMouseEvent, QPainter
import supple
from cast import Stage
from film import Film, finish
from kinds import sprite_frame
from screen_play import PLAY, menu
from thor import EVENTS, ID, MOVES, Asgardian, HammerPull, calm, ready
from thor_ball import palm
from thor_games import GAMES, POINTS

film = Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
look = film.h.packs.cast[ID]
parts = look.parts


def poses(seen):
    """The poses alone. bolt-b-04 is a picture on the way from bolt-04 to the next pose."""
    out = []
    for key in seen:
        if not re.search(r'-[bcd]-\d\d$',key) and (not out or out[-1]!=key):out.append(key)
    return out


def near(seen,*keys):
    """A quick round has more pictures than the display has frames, so the ways next to a pose count for it."""
    for key in keys:
        name,i = key.rsplit('-',1)
        ways = {key} | {f'{name}-{c}-{j:02}' for c in 'bcd' for j in (int(i)-1,int(i))}
        if not ways&set(seen):return False
    return True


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
for key in ['idle',*parts.motion['rest'],*parts.motion['storm-blink']]:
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
# The rest goes round in one slow loop, no picture is held and none is left out for long.
often,film.h.o['adventure'] = film.h.o['adventure'],'Never'   # nothing of his own in between
rest = parts.motion['rest']
seen = []
for _ in range(480):
    s.advance(1/60)
    key = sprite_frame(s.hero)
    if not seen or seen[-1]!=key:seen.append(key)
assert set(seen)==set(rest),set(rest)-set(seen)
steps = [(rest.index(b)-rest.index(a))%len(rest) for a,b in zip(seen,seen[1:])]
assert max(steps)<=2,steps
# His chest rises, his weight goes over, the cape and the hammer swing.
def spread(name,axis):return max(parts.point(k,name)[axis] for k in rest)-min(parts.point(k,name)[axis] for k in rest)
assert spread('eye',0)>.4 and spread('eye',1)>.2 and spread('hammer',0)>.6,(spread('eye',0),spread('eye',1),spread('hammer',0))
# Both boots stay where they are.
assert max(spread(f,a) for f in ('left','right') for a in (0,1))<.2
# Every greeting, power and action of his own starts in the first picture, whatever he was in.
for wait in (.4,1.3,2.6,4.1):
    s.advance(wait)
    for _ in range(20):s.advance(1/60)
    assert s.perform('wave')
    last = sprite_frame(s.hero)
    for _ in range(40):
        s.advance(1/60)
        key = sprite_frame(s.hero)
        if key not in rest:break
        last = key
    assert min(rest.index(last),len(rest)-rest.index(last))<=5,(wait,last,key)
    for _ in range(200):s.advance(1/60)
    assert not s.performing and sprite_frame(s.hero) in rest
for key,act in look.own.items():
    row = parts.motion[key]
    assert row[0]==rest[0] and len(row)>=30
    assert s.perform(key)
    got = []
    for _ in range(int(60*(act['times']*len(row)/parts.pace[key]+1.5))):
        s.advance(1/60)
        if s.hero.sprite_action and s.hero.sprite_action[0]==key:got.append(sprite_frame(s.hero))
    assert set(got)==set(row),(key,set(row)-set(got))
    assert s.hero.mode=='rope' and not s.hero.sprite_action
assert set(look.own)=={'act-toss','act-spark','act-cape'}
film.h.o['adventure'] = often
# Without the new row an older pack rests as it always did.
Plain=SimpleNamespace
old=Plain(motion={'storm-drift':[f'drift-{i:02}' for i in range(16)],'storm-blink':['blink-00','blink-01']},between={})
for tick in range(480):
    key = Asgardian.rest_frame(Plain(s=Plain(clock=(tick+.5)/9),c=Plain(parts=old)))
    assert key==(f'blink-{tick%48:02}' if tick%48<2 else f'drift-{tick%16:02}'),(tick,key)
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
    assert len(set(spins))>25,'the ways between the poses are shown'
    assert tuple(poses(spins))==2*parts.motion['storm-bolt'][1:-1] and flying>55
    direction = 'east' if dest[0]>480 else 'west'
    assert set(poses(cruise))=={f'{direction}-{i:02}' for i in range(8,24)},cruise
    assert len({parts.point(k,'blade') for k in cruise})>=16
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
    if key=='sky_strike':assert near(frames,'ward-09','ward-14')
    if key=='cyclone':assert not released and near(frames,'bolt-08','east-12','west-12')
    if key=='bifrost':assert not released and 'ward-09' in frames
    if key=='hammer_recall':assert released and open_hand and 'flight-13' in frames
    if key=='stars':assert len(game.picture.points)==len(POINTS) and all(game.picture.sent)
    if key=='bubbles':
        assert game.count==len(game.rows) and game.shots
        assert near(frames,'sweep-12')
    if key=='planes':
        assert near(frames,'bolt-09')
        for row in game.rows:
            assert row['sent'] and dist(game.course(row,row['born']),row['sent'])<.01
    if key=='ribbon':assert game.tip and game.path and not released and any(f.startswith(('east-','west-')) for f in frames),frames
    print(key,len(frames),'pictures')
    reset(s)


# The storm occupies the display while the character stays on its floor.
# A repaint must give the same image until the stage clock advances.
def check_storm(s):
    def draw():
        image = QImage(s.size(),QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        with QPainter(image) as p:s.paint(p)
        return image
    image = draw()
    assert image==draw()
    s.redraw()
    for x in (8,s.width()-9):
        for y in (8,s.height()-9):
            assert image.pixelColor(x,y).alpha()>0 and s.dirty.contains(QPoint(x,y))


# Stormbreaker starts several branches. A pointer can beat the lightning to
# a bubble, including one that was about to set off the next branch.
for fps,dual in ((30,False),(60,True)):
    s = stage()
    if dual:s.displays = lambda:[(s.i,(0,0,960,538)),('left',(-960,0,960,478))]
    s.pointer = lambda:(-2000.,-2000.)
    assert s.perform('bubbles')
    s.advance(1/fps)
    game = s.spectacle
    checked = False
    stolen = None
    while game.t<game.life and not game.over:
        s.advance(1/fps)
        if game.t<game.sweep:continue
        assert game.shot is None and not game.power
        if game.t>game.sweep+1.4:
            actor = s.hero.thunder
            assert abs(max(actor.socket(f)[1] for f in ('left','right'))-s.floor+6)<.1
        if game.arcs and not checked:
            check_storm(s)
            roots = [b for source,b,_,_ in game.arcs if source is None]
            assert len(roots)==3 and any(source in roots for source,_,_,_ in game.arcs)
            assert len({id(b) for _,b,_,_ in game.arcs})==len(game.arcs)
            assert len({b['screen'] for _,b,_,_ in game.arcs})==game.many
            if dual:
                stolen = roots[0]
                s.pointer = lambda:game.place(stolen)[:2]
            checked = True
        elif stolen:s.pointer = lambda:(-2000.,-2000.)
    assert checked and game.over and game.count==len(game.rows)
    for source,b,start,hit in game.arcs:
        if source:assert source['popped']<=start
        if b is stolen:assert b['popped']<hit
        else:assert hit<=b['popped']<=hit+1/fps
    for _ in range(8*fps):
        s.advance(1/fps)
        if not s.performing:break
    reset(s)


for width,height in ((960,540),(1440,900)):
    for key in ('sky_strike','hammer_recall','bifrost'):
        s = stage()
        s.resize(width,height)
        s.right,s.floor = width,height-2
        s.anchor = lambda:(width/2,30.)
        s.gx = width/2
        s.hang()
        assert s.perform(key)
        planted = lit = False
        for _ in range(330):
            s.advance(1/30)
            g = getattr(s.hero,'thunder',None)
            if not g:break
            if g.strike or (g.gate and g.ground is not None):
                soles = max(g.socket(foot)[1] for foot in ('left','right'))
                assert s.floor-8<soles<=s.floor,(key,soles,s.floor)
                planted = True
                if not lit and (g.rainbow>.72 or g.strike and g.charge>.9):
                    check_storm(s)
                    lit = True
        assert planted and lit and not s.performing,key
        s.redraw()
        assert not s.dirty.contains(QPoint(8,height-9))
        reset(s)

# Each grounded story must wind up, lift off, change flight poses and brake.
# Inspect the visible frame after the story rig has handed back the body.
film.h.tops = lambda _:[]  # Exercise the shelf above the Dock regardless of open windows.
for key in ('craft','encounter','playtime','festival','patrol','ledge','perch_edge','delivery'):
    s = stage()
    assert s.perform(key)
    wind,climb,brake = set(),set(),set()
    lit = False
    low = 0
    for _ in range(900):
        s.advance(1/60)
        if not s.performing:break
        b = s.hero
        low = max(low,b.y)
        story = s.suit_scene
        if story and story.storm and story.t>=0:
            if story.slot!=3:
                transform = b.picture_transform()
                soles = [transform.map(QPointF(*parts.point(story.rig.key,foot))).y() for foot in ('left','right')]
                assert abs(max(soles)-story.surface)<.1,(key,soles,story.surface)
            if not lit and story.t>2:
                check_storm(s)
                lit = True
        if not getattr(b,'thunder',None):continue
        assert not s.suit_scene and not s.rope
        frame = sprite_frame(b)
        if frame.startswith('bolt-'):wind.add(frame)
        if frame.startswith(('east-','west-')):
            if b.thunder.drive>.95:climb.add(frame)
            if int(frame[-2:])>=24:brake.add(frame)
    assert low>s.floor*.74 and not s.performing,(key,low,s.floor,s.performing)
    if key in ('craft','encounter','playtime','festival'):assert lit,key
    assert len(wind)>=12 and len(climb)>=12 and len(brake)>=6,(key,wind,climb,brake)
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
assert s.hero.clip_frame in parts.motion['held-channel']
assert dist((ball.x,ball.y),palm(g,ball))<.1 and dist(palm(g,ball),s.pointer())<34
throw(s,ball,935.)
s.clear()
s.begin(s.life())
reset(s)
# A pose he holds is never a still. His cape goes on, his chest fills and his head moves with it in one piece.
def outline(s):
    """The first of the pictures, and where the eyes and the soles are now."""
    b = s.hero
    key = supple.showing(b)
    return key,tuple(supple.moved(b,key,parts.point(key,name)) for name in ('eye','eye2','mouth','left'))


for key,first,row in (('charging',2.3,'held-ward'),('sky_strike',2.3,'held-ward'),('cursor',1.2,None)):
    s = stage()
    assert s.perform(key)
    got = []
    while s.clock<first+1.8:
        s.advance(1/60)
        if first<=s.clock<first+(1.5 if key!='sky_strike' else .5):got.append(outline(s))
    keys = {k for k,_ in got}
    if row:assert keys<=set(parts.motion[row]) and len(keys)>=3,(key,keys)
    eyes = [at[0][1] for _,at in got]
    if key!='sky_strike':assert max(eyes)-min(eyes)>.15,(key,max(eyes)-min(eyes))
    for k,at in got:   # the face is as stiff as it was painted
        for a,b in ((0,1),(0,2)):
            names = 'eye','eye2','mouth'
            assert abs(dist(at[a],at[b])-dist(parts.point(k,names[a]),parts.point(k,names[b])))<.01,(key,k)
    for _ in range(900):
        s.advance(1/60)
        if not s.performing:break
    reset(s)
for row,pose in (('held-ward','ward-09'),('held-channel','channel-15')):
    assert parts.motion[row][0]==pose
    for key in parts.motion[row]:   # only the cape and the hammer move in these pictures
        for name in ('axe','blade','eye','eye2','mouth','carry','haft','left','right'):
            assert parts.point(key,name)==parts.point(pose,name),(key,name)
# From above his head the axe falls over the shoulder into the sweep, and it never skips a part of the way.
s = stage()
assert s.perform('bubbles')
road = []
while s.clock<2.6:
    s.advance(1/60)
    key = s.hero.clip_frame
    if key and (not road or road[-1]!=key):road.append(key)
start = max(i for i,key in enumerate(road) if key in parts.motion['held-ward'])
road = road[start:]
assert road[-1].startswith('sweep-')
reaches = [dist(parts.point(a,'blade'),parts.point(b,'blade')) for a,b in zip(road,road[1:])]
assert max(reaches)<8.5,(max(reaches),road)
s.clear()
s.begin(s.life())
reset(s)
# Thrown, his arm answers the fall. It hangs behind on the way up and is above him on the way down.
s = stage()
s.release((260,-420))
s.begin(s.life())
air = []
while s.hero.mode=='air' or not air:
    s.advance(1/60)
    if s.hero.mode=='air':air.append((s.hero.vy,sprite_frame(s.hero)))
assert len({key for _,key in air})>=8,air
up = [parts.point(key,'hammer')[1] for vy,key in air if vy<-100]
down = [parts.point(key,'hammer')[1] for vy,key in air if vy>700]
assert min(up)>max(down)+8,(up,down)
s.clear()
s.deleteLater()
# A gentle pull does not take his breath away, a strong one takes the cape along.
s = stage()
b = s.hero
for _ in range(60):s.advance(1/60)
for lean,trailing in ((2.,False),(6.,True)):
    seen = set()
    for _ in range(45):
        s.advance(1/60)
        b.give.lean.v = lean
        seen.add(calm(b))
    assert (len(seen&set(parts.motion['sway']))>1)==trailing,(lean,seen)
    if not trailing:assert len(seen)>4,seen
s.deleteLater()
# The hammer never shrinks into the fist: between the single poses stand his own paintings.
for a in ('drift-00','act','react','offer'):
    for b in ('drift-00','act','react','offer'):
        if a==b:continue
        ways = parts.way(a,b)
        assert ways and not [key for key in ways if key.startswith('pose-')],(a,b,ways)
for key in (*GAMES,*MOVES,'craft','festival'):
    s = stage()
    assert s.perform(key)
    for _ in range(137):s.advance(1/60)
    s.clear()
    s.begin(s.life())
    reset(s)
print('Thor passed the hover, power, game, mid-catch grab and interruption checks.')
film.close()
finish()
