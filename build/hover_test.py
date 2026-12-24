"""Inspect the rendered hover and the two ends of a return trip, with the stage clock stopped."""
import sys
sys.path[:0] = ['app','build']
from PySide6.QtGui import QImage, QPainter
from cast import Stage
from film import Film, finish
from kinds import sprite_frame
from performer import performer

film = Film(size=(960,540),themeSync=False,season='Off',updates='Off',claude=False,codex=False)
image = QImage(960,540,QImage.Format_ARGB32_Premultiplied)


def draw(paint):
    image.fill(0)
    with QPainter(image) as p:paint(p)


def empty(x,y,w,h):
    crop = image.copy(x,y,w,h)
    return not any(crop.constBits())


def stage(name):
    s = Stage(film.h,film.i,film.h.packs.cast[name])
    s.resize(960,540)
    s.left,s.right,s.floor = 0,960,538
    s.anchor = lambda:(480.,30.)
    s.gx,s.gy = 480.,30+s.want
    s.len.snap(s.want)
    s.join()
    s.hang()
    s.next = 1e9
    return s


def hover(s):
    b = s.hero
    poses,heights = set(),[]
    for key in (None,'wave','climb','swing'):
        if key:assert s.perform(key)
        for n in range(360):
            s.advance(1/60)
            poses.add(sprite_frame(b))
            if n%9==0:
                draw(s.paint)
                if key is None:
                    heights.append(b.y)
                    assert empty(474,32,12,20),(s.c.id,'visible rope')
                    # All hover effects extend below the toes.
                    assert not empty(455,int(b.y+10*b.u)+3,50,8),(s.c.id,'missing support')
            if not s.performing and n>=90:break
        assert not s.performing
    assert max(heights)-min(heights)>2
    assert poses.isdisjoint(s.c.parts.motion['hang']) and len(poses)>4,poses
    print(s.c.id,'hover and gestures passed')


def casting(s):
    return {'thanos':'snap-09','doctor-strange':'channel-15'}.get(s.c.id,'ward-09')


def home(s):
    g = performer(s)
    g.pose('idle',(158.,355.))
    poses = set()
    vanished = 0
    for _ in g.home():
        s.clock += 1/60
        g.step(1/60)
        poses.add(s.hero.clip_frame)
        if 265<s.hero.x<375:
            draw(s.hero.draw)
            assert empty(0,0,960,540),(s.c.id,'visible between gates')
            draw(s.paint)
            assert not empty(0,240,253,268) and not empty(390,12,370,230),(s.c.id,'missing gate')
            assert empty(260,0,108,540),(s.c.id,'support or trail leaked between gates')
            vanished += 1
    assert vanished>=3 and casting(s) in poses,poses
    g.done()
    draw(s.paint)
    assert empty(0,0,360,540) and not empty(448,72,64,96)
    assert not s.strings and not s.hero.hidden
    print(s.c.id,'passed through both gates')


def drop(s):
    s.release((-145.,-46.))
    poses = set()
    for _ in range(600):
        s.advance(1/60)
        assert not s.loose and not s.shots
        poses.add(s.hero.clip_frame)
        if s.hero.mode=='rope':break
    if s.c.id=='thor':assert any(key and key.startswith(('east-','west-')) for key in poses),poses
    elif s.c.id=='superman':assert {'flight-13','rise-13'} & poses,poses
    else:assert casting(s) in poses
    assert s.hero.mode=='rope' and not s.strings
    print(s.c.id,'drop and recovery passed')


def cursor(s):
    assert s.perform('cursor')
    for _ in range(86):s.advance(1/60)
    draw(s.paint)
    b = s.hero
    assert empty(474,32,12,20)
    assert not empty(int(b.x)-34,int(b.y+10*b.u)+3,68,9),(s.c.id,'lost support following cursor')
    for _ in range(360):
        s.advance(1/60)
        if not s.performing:break
    assert not s.performing and s.hero.mode=='rope'


def visit(s):
    guest = 'doctor-doom' if s.c.id=='thanos' else 'thanos'
    s.begin(s.cast_scene([film.h.packs.cast[guest]]))
    for _ in range(80):s.advance(1/60)
    (b,line), = s.visitors
    draw(s.paint)
    assert empty(int(b.x)-14,32,28,48),(guest,'visitor rope')
    assert sprite_frame(b) not in b.c.parts.motion['hang']
    assert not empty(int(b.x)-36,int(b.y+10*b.u)+3,72,10)
    for _ in range(120):s.advance(1/60)
    assert not s.visitors


def free_flight(s):
    # Both travel directions keep the shield upright in the texture and the actor on screen.
    for x,lead in ((158.,'flight-13'),(790.,'rise-13')):
        if s.c.id=='thor':lead='east-08' if x<480 else 'west-08'
        g = performer(s)
        g.pose('idle',(x,355.))
        frames = set()
        for _ in g.home():
            s.clock += 1/60
            frames.add(s.hero.clip_frame)
            assert not s.hero.hidden and s.hero.face==1
            if s.hero.clip_frame==lead:
                draw(s.hero.draw)
                assert not empty(0,0,960,540)
        assert lead in frames
        g.done()
        assert not s.strings and s.hero.mode=='rope'
    print(s.c.id,'returns in both flight directions')


for name in ('superman','thor'):
    for check in (hover,free_flight,drop,cursor,visit):
        s = stage(name)
        check(s)
        s.deleteLater()


for name in ('thanos','doctor-doom','scarlet-witch','doctor-strange'):
    for check in (hover,home,drop,cursor,visit):
        s = stage(name)
        check(s)
        s.deleteLater()
film.close()
finish()
