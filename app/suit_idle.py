"""What Iron Man does between adventures: hover beside the notch and, now and then, read out something useful.

He still hangs from Drift's rope as far as the physics goes, so he sways with the notch and can be dragged.
The line stays invisible, except for a stunt that hangs from it."""
from math import pi, sin
import time
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen
from armour import interval, plume
from motion import lerp, settle, smooth

GESTURES = dict(time_check='Time check', load_check='Processor check', song_check='Song check')
DURATIONS = dict.fromkeys((*GESTURES,'homeward'),3.8)
GROUND = HOVER = frozenset()
ON_THE_LINE = {'invert_suit', 'climb', 'swing'}
THRUST = .34
HEIGHT = .7  # how much of the line's length is left between him and the notch
ICE = '#88efff'


def hands_free(trick):
    """Whether his boots carry him during a trick. Only a stunt that hangs from the line shows it."""
    return trick not in ON_THE_LINE


def flames(p, body):
    """The boot jets that carry him while no scene draws its own, and whatever is still burning after one."""
    life = body.armour.life
    if max(*(life.flame(side)[0] for side in (-1,1)),*(life.blast(side) for side in (-1,1))) < .03:
        return
    p.save()
    tr = body.picture_transform()
    tr.scale(1/body.u,1/body.u)
    p.setWorldTransform(tr,True)
    jets(p,body)
    p.restore()


def jets(p, body):
    """All four flames, in the coordinates of the body. How strong they are is up to `suit_life`."""
    rig,u = body.armour.pose(),body.u
    t = body.s.clock
    def fire(name, long, wide, index):
        (x,y),(tx,ty) = ((a*u for a in rig.points[k]) for k in (name,name+'-tip'))
        plume(p,QPointF(x,y),(tx-x,ty-y),long,wide,t,index)
    for side,name in ((-1,'left'),(1,'right')):
        long,wide = rig.life.flame(side)
        if long >= .025:
            fire('boot-'+name,(40+6*sin(t*39+side))*long,4.4*wide,side+1)
    for side,name in ((-1,'left'),(1,'right')):
        strength = rig.life.blast(side)
        if strength >= .05:
            # At desktop size the first few pixels are behind the glove.
            # Give the core enough length to clear the wrist even in a glide.
            k = smooth(strength/.18)
            fire('palm-'+name,k*(7+(33+4*sin(t*43+side))*strength),k*(.7+2.45*strength),side+4)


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


def swing(t, delay):
    """One joint of the arm on its way up and back. It arrives with a small overshoot and leaves gently."""
    return settle((t-.12-delay)/.85)*interval(t,3.72,3.06+delay)


def animate(s, t):
    # The head turns first. Shoulder, forearm and hand follow one after the other.
    look = window(t,0,.42,3.12,3.66)
    upper,lower,hand = (swing(t,delay) for delay in (0,.09,.17))
    s.cup = hand
    drift = sin(t*1.7)
    s.thrust = THRUST*(1+.22*window(t,.1,.4,.5,.95))
    s.right = (lerp(s.right[0],48+1.5*drift,upper),lerp(s.right[1],104+2.5*sin(t*1.7-.4),lower),
               lerp(s.right[2],92+3*sin(t*1.7-.8),hand))
    # The other arm and the body give way to the weight.
    s.left = tuple(a-d*upper for a,d in zip(s.left,(5,9,7)))
    s.lean = -2.4*upper
    # He reads the panel, then looks at you.
    you = window(t,1.75,2.15,2.75,3.1)
    s.yaw = .36*look*(1-.75*you)
    s.nod = (8-5*you)*look
    if s.key=='song_check':
        s.nod += 4*sin(t*2*pi*1.9)*window(t,.9,1.2,2.8,3.1)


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
