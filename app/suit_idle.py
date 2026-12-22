"""What Iron Man does between adventures: hover beside the notch and, now and then, read out something useful.

He still hangs from Drift's rope as far as the physics goes, so he sways with the notch and can be dragged.
The line only becomes visible, and he only takes hold of it, when an activity needs it."""
from math import sin
import time
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen
from armour import interval, plume
from motion import lerp

GESTURES = dict(time_check='Time check', load_check='Processor check', song_check='Song check')
DURATIONS = dict.fromkeys(GESTURES,3.8)
GROUND = HOVER = frozenset()
# These need only the right arm, so he stays in the air for them.
HANDS_FREE = {*GESTURES, 'wave', 'character_bit', 'meteor'}
THRUST = .34
ICE = '#88efff'


def hands_free(trick):
    """Whether he can go on hovering during a trick, or has to take hold of the line."""
    if not trick or trick in HANDS_FREE:
        return True
    from suit_show import SCENES, module_for
    if trick not in SCENES or trick in ('portal','transfer'):
        return False
    module = module_for(trick)
    return trick in module.GROUND or trick in getattr(module,'HOVER',())


def flames(p, body):
    """The boot jets that carry him while no scene draws its own."""
    rig = body.armour
    power = THRUST*rig.float.v
    if power < .03:
        return
    t = body.s.clock
    p.save()
    tr = body.picture_transform()
    tr.scale(1/body.u,1/body.u)
    p.setWorldTransform(tr,True)
    points = rig.pose().points
    for side,name in ((-1,'boot-left'),(1,'boot-right')):
        x,y = (v*body.u for v in points[name])
        tx,ty = (v*body.u for v in points[name+'-tip'])
        plume(p,QPointF(x,y),(tx-x,ty-y),(40+6*sin(t*39+side))*power,4.4*power,t,side+1)
    p.restore()


def window(t, a, b, c, d):
    return interval(t,a,b)*interval(t,d,c)


def blend(rest, pose, k):
    return tuple(lerp(a,b,k) for a,b in zip(rest,pose))


def readable(hub):
    """The readouts that have something to say right now."""
    o = getattr(hub,'o',{})
    found = ['time_check']
    if o.get('system') and (getattr(hub,'load',None) or (0,0))[1]:
        found.append('load_check')
    studio = getattr(hub,'studio',None)
    song = studio.song() if studio and o.get('media') else {}
    if song.get('playing') and song.get('title'):
        found.append('song_check')
    return found


def words(key, hub):
    from core import clocktext
    if key == 'load_check':
        load = getattr(hub,'load',None) or (0,0)
        return 'Processor',f'{load[0]:.0f}%' if load[1] else 'Not measured'
    if key == 'song_check':
        studio = getattr(hub,'studio',None)
        song = studio.song() if studio else {}
        return 'Now playing',str(song.get('title') or 'Nothing') if song.get('playing') else 'Nothing'
    return time.strftime('%a %d %b'),clocktext(hub.o)


def animate(s, t):
    s.thrust = THRUST
    k = window(t,.05,.55,3.2,3.7)
    s.right = blend(s.right,(48,104+3*sin(t*2.4),92),k)
    s.yaw = .34*k
    s.nod = 7*k


def paint(p, s, t):
    k = window(t,.45,.85,3.05,3.4)
    if not k:
        return
    from art import font
    name,value = words(s.key,s.stage.h)
    p.save()
    p.setOpacity(p.opacity()*k)
    x,y = s.hand()
    # The scene is mirrored with the body. Text must not be.
    p.translate(x,y)
    p.scale(s.body.face,1)
    f = font(15,True)
    p.setFont(f)
    value = p.fontMetrics().elidedText(value,Qt.ElideRight,130)
    w = max(66,p.fontMetrics().horizontalAdvance(value)+22)
    left = -14 if s.body.face > 0 else 14-w
    box = QRectF(left,-62-3*(1-k),w,40)
    light = QLinearGradient(0,-22,0,0)
    light.setColorAt(0,QColor(136,239,255,90))
    light.setColorAt(1,QColor(136,239,255,20))
    beam = QPainterPath(QPointF(0,0))
    beam.lineTo(box.left()+8,box.bottom())
    beam.lineTo(box.right()-8,box.bottom())
    p.setPen(Qt.NoPen)
    p.setBrush(light)
    p.drawPath(beam)
    p.setPen(QPen(QColor(136,239,255,170),1))
    p.setBrush(QColor(4,18,31,225))
    p.drawRoundedRect(box,7,7)
    p.setFont(font(9,True))
    p.setPen(QColor(ICE))
    p.drawText(box.adjusted(11,5,0,0),Qt.AlignLeft|Qt.AlignTop,name)
    p.setFont(f)
    p.setPen(QColor('#f2feff'))
    p.drawText(box.adjusted(11,0,0,-5),Qt.AlignLeft|Qt.AlignBottom,value)
    p.restore()
