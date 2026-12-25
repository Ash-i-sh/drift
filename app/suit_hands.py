"""Iron Man's articulated gloves, in the same model coordinates as the armour.

Turn rolls the forearm from palm out (0) through edge on (90) to knuckles out
(180). Flex hinges the fingers back at the wrist. At 90 degrees the emitter
faces along the wrist axis, with the fingers clear of the jet.
"""
from functools import lru_cache
from math import atan2, cos, degrees, hypot, radians, sin
from typing import NamedTuple

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QTransform
from motion import clamp, lerp, smooth
from suit_flight import shortest


class Hand(NamedTuple):
    turn: float
    flex: float
    curl: float

    def length(self):
        # Bending the fingers back shortens the projected hand. Keep the
        # heel of the palm seated in the red cuff through the whole turn.
        return 9.-3.8*smooth((self.flex-12)/78)

    def towards(self, other, amount):
        if not amount:
            return self
        return Hand(*(lerp(a,b,clamp(amount)) for a,b in zip(self,other)))


REST = Hand(141,4,.36)
WAVE = Hand(9,8,.04)
CUP = Hand(254,5,.24)
PUSH = Hand(120,90,.04)
FIST = Hand(158,0,1.)


def steer(body, lower, hand, power, direction):
    """Keep the cuff on the forearm and steer the emitter around the palm."""
    dx,dy = direction
    bearing = degrees(atan2(dx,dy))+body.turn.v+body.tilt.v
    axis = shortest(bearing*body.face,hand)
    # Throttle down while the arm swings into line. Don't turn the wrist
    # backwards through the forearm, even during a sudden change of course.
    bend = shortest(axis,lower)-lower
    power *= 1-smooth((abs(bend)-54)/34)
    k = smooth(power/.18)
    cuff = shortest(lower+clamp(bend,-24,24),hand)
    return lerp(hand,cuff,k),lerp(hand,axis,k),power


def gesture(scene, side, power):
    """Give props and gestures priority over the resting hand."""
    pose = REST
    if side == scene.work:
        pose = pose.towards(WAVE,scene.wave).towards(CUP,scene.cup)
        pose = pose.towards(PUSH,scene.push)
        pose = pose.towards(FIST,scene.fold)
    if scene.key == 'terminal' and scene.t>=0:
        pose = Hand(116,18,.35)
    if scene.key == 'dance_music' and scene.t>=0 and side < 0:
        pose = Hand(97,0,.78)
    if scene.fingers is not None and side == scene.work and scene.key != 'terminal':
        pose = pose.towards(WAVE,scene.light*1.6)
    if scene.key == 'battle' and side != scene.work:
        pose = pose.towards(FIST,scene.fold).towards(PUSH,scene.push)
    return pose.towards(PUSH,smooth(power/.16))


CHANGE = .07   # seconds in which one painted view of a hand goes over into the next


def view(hand, fingers):
    """Which picture shows this hand."""
    if fingers is None and 122 <= hand.turn <= 188 and (hand.flex < 21 or hand.curl > .52):
        return 'fist' if hand.curl > .6 else 'relaxed'
    if fingers is None and hand.flex >= 21:
        return 'push'
    if fingers is None and hand.turn < 28:
        return 'palm'
    return 'glove'


def draw(p, rig, at, angle, side, fingers=None):
    hand = rig.hands[side]
    life,now = rig.life,rig.body.s.clock
    if hand == REST and life.squeeze[side].at > .02:
        hand = hand.towards(FIST,life.squeeze[side].at)
    kind = view(hand,fingers)
    # The view it had before stays below until the new one is there.
    last = life.grips.get(side)
    if last is None or now < last['since'] or now-last['seen'] > .3:
        last = life.grips[side] = dict(kind=kind,since=-9.,old=None,seen=now)
    elif kind != last['kind']:
        last.update(kind=kind,since=now,old=(last['hand'],last['fingers']))
    last.update(hand=hand,fingers=fingers,seen=now)
    p.save()
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.translate(*at)
    p.rotate(-angle)
    p.scale(rig.near[side],rig.near[side])
    p.translate(0,hand.length())
    p.rotate(rig.arms[side][-2]-rig.axes[side])
    p.scale(side,1)
    p.translate(0,-9)
    age = (now-last['since'])/CHANGE
    base = p.opacity()
    if age < 1 and last['old']:
        p.setOpacity(base*(1-smooth(2*age-1)))
        paint(p,rig,*last['old'],side)
        p.setOpacity(base*smooth(2*age))
    paint(p,rig,hand,fingers,side)
    p.restore()


def paint(p, rig, hand, fingers, side):
    from suit_views import views
    atlas = views(rig.parts)
    kind = view(hand,fingers)
    p.save()
    if kind == 'fist':
        # These views come from the same painted shell as the forearm.
        p.scale(-1,1)
        p.drawImage(QRectF(-15,-4,29,26),atlas.fist)
    elif kind == 'relaxed':
        p.rotate(7+19*(hand.curl-.36)-.45*hand.flex)
        p.drawImage(QRectF(-12,-4,23,31),atlas.relaxed)
    elif kind == 'push':
        # Keep the centre of the nozzle stationary as the fingers fold
        # back and the thumb swings clear of the plume.
        p.translate(0,9)
        p.save()
        p.rotate(69-hand.flex)
        p.scale(-.86,.82)
        # The ring and little fingers sit behind the index and middle.
        p.save()
        p.translate(-7,6)
        p.rotate(67)
        p.scale(.8,.78)
        p.drawImage(-4,-1,atlas.thumb)
        p.restore()
        p.drawImage(-24,-11,atlas.hand)
        p.translate(6,6)
        p.rotate(32+.49*hand.flex)
        p.drawImage(-4,-1,atlas.thumb)
        p.restore()
        power = rig.life.blast(side)
        if power > .05:
            from armour import glow
            p.setOpacity(p.opacity()*smooth(power/.4))
            glow(p,(0,8),11,.72)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor('#c1eeff'))
            p.drawEllipse(QRectF(-4,7,8,1.45))
    elif kind == 'palm':
        rig.plates.place(p,'palm',(0,0),27,True)
    else:
        # Intermediate rolls, cupping, and individually animated fingertips.
        curls = fingers if fingers is not None else (hand.curl,)*5
        image = glove(atlas,round(hand.turn/5)*5,round(hand.flex/5)*5,tuple(round(clamp(c)*16) for c in curls))
        p.drawImage(QRectF(-24,-15,48,48),image)
    p.restore()


@lru_cache(maxsize=256)
def glove(atlas, turn, flex, curls):
    """Shade and project the plates and three links of each finger about the palm."""
    from suit_views import RUBY, EDGE, disk, metal
    ct,st = cos(radians(turn)),sin(radians(turn))
    cf,sf = cos(radians(flex)),sin(radians(flex))
    def project(x,y,z):
        depth = z*cf-y*sf
        return x*ct-depth*st,y*cf+z*sf,x*st+depth*ct

    # The four fingers spread as they straighten. The thumb crosses the
    # index finger last as the other fingertips close into the palm.
    bones = []
    def link(a,b,r):
        start,end = project(*a),project(*b)
        bones.append(((start[2]+end[2])*.5,start,end,r))
        return b
    for j,length in enumerate((4.6,5.,4.65,3.8)):
        curl = curls[j+1]/16
        spread = (1.5-j)*(.61-.49*curl)
        point = (1.5-j)*4.45,5.6,0
        for i,angle in enumerate((64,149,210)):
            x,y,z = point
            bend = radians(angle*curl)
            size = length-i*.65
            point = link(point,(x+spread,y+size*cos(bend),z+size*sin(bend)),2.45-i*.17-j*.07)
    thumb = curls[0]/16
    point = link((6,-3,1),(10.8,-1,2+thumb*3),3.)
    point = link(point,(14-6*thumb,2,3+thumb*4),2.68)
    link(point,(16-15*thumb,6+thumb,4+thumb*4),2.27)

    def segment(a,b,r):
        x,y,_ = a
        dx,dy = b[0]-x,b[1]-y
        length = hypot(dx,dy)
        p.save()
        p.translate(x,y)
        p.rotate(degrees(atan2(dy,dx)))
        p.setPen(QPen(QColor(71,11,19,170),.4))
        p.setBrush(metal((.25*length,-.68*r),r*2.48,RUBY))
        p.drawRoundedRect(QRectF(-r*.64,-r,length+1.28*r,2*r),r*.56,r*.56)
        p.restore()

    def palm():
        # A rounded palm with a recessed emitter on one face and a reinforced
        # knuckle plate on the other. The edge is visible when the hand tilts.
        width = 5.3+4.8*hypot(ct,st*sf)
        height = 4.1+4.7*abs(cf)
        disk(p,(0,0),width,height,metal((-width*.38,-height*.68),width*1.62,RUBY),EDGE)
        facing = ct*cf
        if abs(facing)<.08:
            return
        p.save()
        x,y,_ = project(0,0,3.3 if facing>0 else -3.3)
        p.setTransform(QTransform(ct,0,st*sf,cf,x,y),True)
        plate = atlas.emitter if facing>0 else atlas.back
        p.drawImage(QRectF(-9,-7,18,14),plate)
        p.restore()

    image = QImage(144,144,QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(3,3)
        p.translate(24,24)
        disk(p,(0,-5),6.4,7.8,metal((-3,-9),13,RUBY),EDGE)
        behind = True
        for depth,a,b,r in sorted(bones):
            if behind and depth>=0:
                palm()
                behind = False
            segment(a,b,r)
        if behind:
            palm()
    return image.scaled(54,54,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
