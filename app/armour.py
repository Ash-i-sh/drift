"""Articulate the supplied v6 armour in the same coordinate space as Drift's rope.

Angles are measured from down towards screen right. All pivots are in source
pixels until the last transform. No timer, new pack files or external renderer.
"""
from math import acos, atan2, cos, degrees, hypot, radians, sin, pi
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import (QColor, QImage, QLinearGradient, QPainter, QPainterPath,
                          QPen, QPolygonF, QRadialGradient)
from motion import Spring, clamp, lerp, smooth
import suit_hands as hands

UNIT = 32.6938 / 240
ORIGIN = (84, 168)
LEFT, RIGHT = -1, 1
GRIP = (17, 51)
# Keep the bearings inside the edges of the bicep, gauntlet and palm.
ELBOW_RADIUS, WRIST_RADIUS = 8.3, 6.6


def offset(point, length, angle):
    t = radians(angle)
    return point[0] + length*sin(t), point[1] + length*cos(t)


def hinge(root, goal, upper, lower, bend):
    """Two rigid links. Keep the elbow on the chosen side of the reach arc."""
    dx, dy = goal[0]-root[0], goal[1]-root[1]
    d = clamp(hypot(dx, dy), abs(upper-lower)+.001, upper+lower-.001)
    base = atan2(dx, dy)
    def angle(a, b):
        return acos(clamp((a*a+d*d-b*b)/(2*a*d), -1., 1.))
    return degrees(base+bend*angle(upper, lower)), degrees(base-bend*angle(lower, upper))


def local(point):
    return (point[0]-ORIGIN[0])*UNIT, (point[1]-ORIGIN[1])*UNIT


def pin(point, angle):
    x, y = point
    a = radians(angle)
    return 84+(x-84)*cos(a)-(y-144)*sin(a), 144+(x-84)*sin(a)+(y-144)*cos(a)


def interval(t, start, end):
    return smooth((t-start)/(end-start))


# Boundaries follow the actual overlapping armour plates in react.png.
# Each layer uses its original light direction and its own joint as the pivot.
PLATES = {
    'helmet': ((84,84), [(43,0),(125,0),(125,74),(110,80),(95,89),(72,89),(57,80),(43,73)]),
    'chest': ((84,144), [(56,81),(112,81),(113,103),(119,126),(110,130),(120,147),
                         (118,159),(107,150),(99,151),(86,168),(81,168),(70,152),(60,150),
                         (50,159),(49,145),(58,131),(51,124),(55,104)]),
    'cap': ((45,98), [(31,77),(56,82),(56,94),(53,105),(44,103),(34,109),(28,101)]),
    'bicep': ((45,98), [(38,97),(53,100),(53,115),(46,127),(31,120),(32,110)]),
    'gauntlet': ((39,121), [(29,111),(34,118),(42,122),(50,121),(49,135),(34,148),(20,137),(20,116)]),
    'palm': ((27,140), [(0,133),(19,133),(32,138),(36,147),(34,171),(0,171)]),
    'fist': ((17,64), [(0,35),(34,35),(34,58),(25,64),(13,70),(0,68)]),
    'thigh': ((67,155), [(52,141),(80,151),(82,177),(75,186),(49,183),(48,156)]),
    'shin': ((65,185), [(50,174),(62,175),(69,185),(80,185),(84,214),(56,214),(48,191)]),
    'boot': ((69,210), [(53,207),(70,206),(81,206),(83,238),(52,238)]),
    'thigh-r': ((101,155), [(89,150),(115,144),(118,181),(92,188),(86,169)]),
    'shin-r': ((100,185), [(87,184),(95,184),(101,179),(109,179),(112,186),(114,213),(85,214)]),
    'boot-r': ((99,210), [(85,208),(102,206),(114,208),(114,240),(85,240)]),
}


class Plates:
    """Cache the rigid texture regions on the pack. Keep the original images intact."""
    def __init__(self, parts):
        self.layers = {}
        for name, (pivot, vertices) in PLATES.items():
            source = parts.raw['hang' if name == 'fist' else 'react']
            shape = QPolygonF([QPointF(x,y) for x,y in vertices])
            rect = shape.boundingRect().toAlignedRect().adjusted(-1,-1,1,1)
            image = QImage(rect.size(), QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            with QPainter(image) as p:
                p.translate(-rect.x(),-rect.y())
                p.setRenderHint(QPainter.Antialiasing)
                p.setPen(Qt.NoPen)
                p.setBrush(Qt.white)
                p.drawPolygon(shape)
                p.setCompositionMode(QPainter.CompositionMode_SourceIn)
                p.drawImage(0,0,source)
            self.layers[name] = (rect.x()-pivot[0], rect.y()-pivot[1], image)

    def place(self, p, name, pivot, angle, mirror=False):
        x,y,image = self.layers[name]
        p.save()
        p.translate(*pivot)
        p.rotate(angle)
        if mirror:
            p.scale(-1,1)
        p.drawImage(x,y,image)
        p.restore()


def layers(c):
    if c.id != 'iron-man' or c.version != 6 or not c.parts:
        return
    # A locally imported namesake or a future re-export needs its own pivots.
    parts = c.parts
    if not hasattr(parts,'armour_layers'):
        from hashlib import sha256
        try:
            matches = 'jet-start' in parts.motion and all(
                k in parts.raw and sha256((c.folder/'parts'/f'{k}.png').read_bytes()).hexdigest().startswith(prefix)
                for k,prefix in [('hang','2e7ffc70a1041ce7'),('react','a3571df595013067'),
                                 ('idle','09ba52fc22adee08')])
        except OSError:
            matches = False
        parts.armour_layers = Plates(parts) if matches else None
    return parts.armour_layers


def for_body(body):
    if not body.foe and (plates := layers(body.c)):
        return Armour(body, plates)



class Armour:
    """One pose is shared by the rope, held props, the suit and all four jets."""
    def __init__(self, body, plates):
        from suit_walk import Walk
        from suit_life import Life
        self.body = body
        self.walk = Walk(self)
        self.life = Life(self)
        self.charge = self.holo = self.aim = self.air = self.visor = self.turn = self.rise = self.hips = 0.
        self.scene = None
        self.recovery = -10.
        # 1 while the boots carry him, 0 while he holds the line.
        self.float = Spring(0,.002)
        self.parts = body.c.parts
        self.plates = plates
        self.stamp = None
        self.side = 1
        self.target = None

    def active(self):
        b = self.body
        action = b.sprite_action[0] if b.sprite_action else ''
        return (b.c.parts is self.parts and (self.scene is not None or
            (b.mode == 'rope' and action in ('','wave','scan','meteor')) or
            (b.mode == 'air' and not action) or
            (b.mode == 'floor' and action == 'catch') or
            (b.mode == 'fly' and action.startswith('jet-'))))

    def step(self,dt):
        b = self.body
        stage = b.s
        trick = getattr(stage,'playing',None)
        if getattr(stage,'hovers',False):
            from suit_idle import hands_free
            self.float.to = float(hands_free(trick))
        # Letting go of the line, or reaching for it, is an unhurried movement of the whole arm.
        self.float.step(dt,'soft',.55,'None')
        self.life.step(dt)

    def bob(self):
        # Two slow waves that never line up, so the drift does not read as a loop.
        t = self.body.s.clock
        return self.float.v*(2.3*sin(t*1.45)+.9*sin(t*2.31+.8)+self.life.y)

    def drift(self):
        """How far his small corrections have taken him to the side."""
        return self.float.v*self.life.x

    def pose(self):
        b = self.body
        stamp = (b.s.clock, b.mode, b.sprite_action, b.face, b.turn.v, b.vx, b.vy, b.lag.v, b.tilt.v,
                 b.look.v, b.s.gvy, self.side, self.float.v, self.target, self.life.lean.at)
        if stamp == self.stamp:
            return self
        self.stamp = stamp
        t = b.s.clock
        action, f = b.sprite_action or ('',0.)
        free = clamp(self.float.v)
        # On the line he works with his whole body. In the air everything follows the slow drift, a beat late.
        breath = lerp(sin(2.7*t),.8*sin(1.45*t-.5),free)
        after = lerp(sin(2.7*t-.65),.8*sin(1.45*t-1.1),free)
        scene = self.scene
        life = self.life
        sway = clamp(b.lag.v*b.face/4,-1.,1.)
        wave = interval(f,0,.23)*interval(f,1,.76) if action == 'wave' else 0.
        scan = interval(f,0,.20)*interval(f,1,.81) if action == 'scan' else 0.
        self.holo = interval(f,.19,.33)*interval(f,.82,.68) if scan else 0.
        # All flight transitions share their boundary poses, including the catch.
        air = float(b.mode == 'fly')
        tuck = cruise = aim = 0.
        if action == 'jet-start':
            air = interval(f,0,.85)
            tuck = interval(f,.28,1)
        elif action == 'jet-lift':
            tuck = interval(f,.58,0)
            cruise = interval(f,.45,1)
        elif action == 'jet-cruise':
            cruise = 1
        elif action == 'jet-brake':
            cruise = interval(f,.64,0)
            tuck = .7*sin(pi*clamp(f))**2
            aim = interval(f,.45,1)
        elif action == 'jet-home':
            aim = interval(f,.28,0)
            cruise = -interval(f,0,.41)*interval(f,.97,.41)
            air = interval(f,1,.68)
        self.air = air
        self.aim = aim
        tracking = interval(f,.25,.88)*interval(f,5.12,4.72) if action=='meteor' else 0.
        brace = interval(f,.56,1.25)*interval(f,2.75,2.12) if tracking else 0.
        catch = interval(f,2.1,2.85)*interval(f,5,4.57) if tracking else 0.
        recoil = interval(f,1.69,1.84)*interval(f,2.21,1.84) if tracking else 0.
        self.visor = tracking*(.78-.45*catch)
        self.charge = interval(f,1.04,1.55)*interval(f,2.14,1.79) if tracking else 0.
        self.seal = max(air,free) < .16
        # The helmet leads the wave, then settles while the forearm is still moving.
        hello = interval(f,0,.12)*interval(f,.85,.60) if wave else 0.
        bank = self.side*cruise
        self.lean = 2*breath - sway*(4+5*free) - 5*wave + 6*scan + 20*bank - self.side*8*aim
        self.lean += -5*brace-9*recoil+7*catch
        self.head = (self.lean*.38 + 2.5*after + 3*b.look.v + 9*hello
                     + 12*scan + 4*sin(f*6*pi)*self.holo - b.tilt.v*b.face*.24)
        self.head += -14*brace + (11+4*sin(f*7))*catch
        if not scene and b.mode=='rope':
            # He looks where the pointer is, and turns his shoulders a little after his head.
            self.visor += life.yaw()*(1-tracking)*(1-.6*max(wave,scan))
            self.head += 5*life.pitch.at*b.face*(1 if life.yaw()*b.face>=0 else -1)*free
        # He leans into a correction before it moves him, and his head stays level.
        slope = free*life.lean.at*b.face*(1. if b.mode=='rope' else .35)
        self.lean += slope
        self.head -= .45*slope
        pulling = b.s.grab is b and b.mode=='rope'
        falling = b.mode=='air' and b.stance=='flail'
        if falling:
            self.seal=False
            self.head=clamp(b.vx*.03,-13,13)*b.face+5*sin(t*12)
        dropping = b.mode=='air' and not falling and not scene
        if dropping:
            # He falls with his arms up and his knees drawn in, and brakes with palms and boots just above the ground.
            self.seal = False
            drop,brake,burn = life.drop()
            tuck = .62*abs(drop)*(1-brake)
            self.lean += clamp(b.vx*.022,-12,12)*b.face
            self.head += 5*drop*sin(t*6)-.4*self.lean
        if scene:
            self.lean = scene.lean + 1.35*breath
            self.head = scene.nod + self.lean*.27 + 1.8*after
            self.visor = scene.yaw
            self.charge = scene.light
            self.seal = scene.hold*(1-free)>.62
        if pulling:
            self.lean += clamp(b.s.gvx*.026,-11,11)*b.face
            self.head -= 14+6*sin(t*12)
        self.lean = life.blend('lean',self.lean)
        self.head = life.blend('head',self.head)
        self.visor = life.blend('yaw',self.visor)
        # The breath lifts chest, shoulders and head. The hips stay with the legs, and the belly bends in between.
        inhale = .5+.5*lerp(sin(2.7*t-.3),sin(1.45*t-.35),free)
        self.rise = 2.6*inhale-life.lift.at if not self.seal else 0.
        self.hips = self.lean*(.34 if scene and scene.kneel else .22)
        self.neck = self.up(pin((84+2*b.look.v+scan*3+5*self.visor,84+2*breath+5*tuck+3*scan-.8*self.rise),self.lean))
        self.points = {}
        self.arms, self.legs, self.hands, self.near = {}, {}, {}, {}
        self.axes, self.power = {}, {}
        # The short repulsor run is spring driven. A strong horizontal push
        # brings one fist forward. The free palm and boots carry the load.
        dash = smooth((abs(b.vx)-85)/255)*air if not scene else 0.
        if action in ('jet-cruise','jet-home'):
            dash *= interval(f,0,.24)
        elif action == 'jet-lift':
            dash *= interval(f,0,.6)
        lead = RIGHT if b.face*b.vx>0 else LEFT
        jet = -b.vx*dash,lerp(150,-b.vy,dash)
        climb = clamp(-b.s.gvy/155,-1.,1.)*(1-air)
        # Seen from the side, shoulders and hips lie behind each other.
        self.turn = life.blend('turn',scene.turn if scene else 0.)
        depth = abs(self.turn)
        # Tony's jacket sits inside the shoulder caps. Move the whole arm
        # into its socket as the breastplate arrives, before either cap locks.
        jacket = 1-interval(scene.assembly,.38,.60) if scene and scene.assembly is not None else 0.
        self.shoulder_offset = 39-33*depth-6.5*jacket
        for side, name in ((LEFT,'left'),(RIGHT,'right')):
            root = self.up(pin((84+side*self.shoulder_offset,98+1.2*jacket),self.lean))
            upper = side*(14+breath*3) + 12*sway
            lower = side*(21+3*after) + 19*sway
            hand = lower+4*side
            if side == LEFT:
                # Solve to the wrist, leaving 13 px from the cuff to the fist.
                # A shortening line pulls the chest up, keeping the knuckles fixed.
                knuckles = (GRIP[0],GRIP[1]+max(-5,climb*15)+2*breath)
                hand = -165
                wrist = offset(knuckles,-13,hand)
                upper,lower = hinge(root,wrist,24,25,1)
                if upper > 0:
                    upper -= 360
                if lower > 0:
                    lower -= 360
                # Without the line this arm rests beside the body like the other one.
                upper = lerp(upper,-16-3*breath-12*sway,free)
                lower = lerp(lower,-25-4*after-19*sway,free)
                hand = lerp(hand,-29,free)
                if action == 'catch':
                    grip = smooth(f)
                    upper = lerp(-14,upper,grip)
                    lower = lerp(-23,lower,grip)
                    hand = lerp(-22,hand,grip)
            else:
                cycle = f*5*pi
                upper = lerp(upper,104+5*sin(cycle),wave)
                lower = lerp(lower,157+26*sin(cycle-.35),wave)
                hand = lerp(hand,166+38*sin(cycle-.73),wave)
                upper = lerp(upper,46+2*breath,scan)
                lower = lerp(lower,107+5*sin(t*3),scan)
                hand = lerp(hand,80+4*breath,scan)
                counter = max(0,climb)*(1-scan)*(1-wave)
                upper += counter*24
                lower += counter*49
                hand += counter*55
                upper = lerp(upper,100-38*recoil,brace)
                lower = lerp(lower,128-10*f+22*recoil,brace)
                hand = lerp(hand,125-10*f,brace)
                upper = lerp(upper,40+3*breath,catch)
                lower = lerp(lower,113+6*sin(f*5),catch)
                hand = lerp(hand,75+5*breath,catch)
            # Rear arm trails the torso. The forward palm tracks the pulse.
            reach = aim if side == self.side else 0
            upper = lerp(upper,side*(29+27*tuck+4*breath)-25*bank,air)
            lower = lerp(lower,side*(38+17*tuck-4*breath)-33*bank,air)
            hand = lerp(hand,side*(31+16*tuck)-27*bank,air)
            forward = dash if side == lead else 0.
            if dash:
                upper = lerp(upper,side*(105 if forward else 59),dash)
                lower = lerp(lower,side*(110 if forward else 68),dash)
                hand = lerp(hand,side*(112 if forward else 69),dash)
            if reach:
                shot = side*73
                if self.target and action in ('jet-brake','jet-home'):
                    target = b.picture_transform().inverted()[0].map(QPointF(*self.target))
                    dx,dy = target.x()/UNIT+ORIGIN[0]-root[0],target.y()/UNIT+ORIGIN[1]-root[1]
                    shot = degrees(atan2(dx,dy))
                upper = lerp(upper,shot-side*6,reach)
                lower = lerp(lower,shot+side*5,reach)
                hand = lerp(hand,shot,reach)
            if scene:
                goal = scene.right if side==RIGHT else scene.left
                k = 1-scene.hold*(1-free) if side==LEFT else 1.
                upper,lower,hand = (lerp(a,d,k) for a,d in zip((upper,lower,hand),goal))
            elif falling:
                upper=side*(85+21*sin(t*12+side))
                lower=side*(116+28*sin(t*12+side-.49))
                hand=lower+9*side
            elif dropping:
                high = max(0.,drop)*(1-brake)
                flutter = 5*high*sin(t*17+2*side)
                upper = side*(18+62*high+14*brake)+flutter
                lower = side*(24+104*high+22*brake)+1.6*flutter
                hand = lower+side*(5+14*high)
            elif pulling and side==RIGHT:
                upper,lower,hand = 84+30*sin(t*16),141+29*sin(t*16-.5),152+20*sin(t*14)
            held = self.seal and side==LEFT
            behind = 0. if held else life.swing(side)
            steady = 0. if held or scene else life.steady[side].at*free
            if steady:
                # A palm that helps the boots: the arm goes out a little and the hand turns to the ground.
                upper += side*17*steady
                lower += side*30*steady
                hand = lerp(hand,side*58,clamp(steady))
            upper = life.blend('upper',upper+.8*behind,side,held)
            lower = life.blend('lower',lower+1.25*behind,side,held)
            hand = life.blend('hand',hand+1.6*behind,side,held)
            if scene:
                power = (scene.palms or {}).get(side,0.)
                direction = scene.exhaust_direction
            else:
                glove = hands.REST
                if side == RIGHT:
                    glove = glove.towards(hands.WAVE,wave)
                    glove = glove.towards(hands.CUP,max(scan,catch))
                    glove = glove.towards(hands.PUSH,brace)
                glove = glove.towards(hands.PUSH,smooth(air/.8))
                glove = glove.towards(hands.FIST,forward*(1-reach))
                power = smooth((air-.72)/.28)*(1-smooth(forward/.4))*(1-smooth(reach/.5))
                direction = jet
                if steady > .02:
                    glove = glove.towards(hands.PUSH,smooth(steady*1.4))
                    power = max(power,.42*smooth((steady-.5)/.35))
                    direction = side*b.face*55.,130.
                if dropping:
                    glove = glove.towards(hands.PUSH,brake)
                    power = .6*burn
                    direction = side*b.face*30.,150.
            if self.seal and side == LEFT:
                power = 0.
            axis = hand
            if power:
                hand,axis,power = hands.steer(b,lower,hand,power,direction)
            if scene:
                glove = hands.gesture(scene,side,power)
            glove = life.clasp(side,glove,held)
            self.hands[side],self.axes[side],self.power[side] = glove,axis,power
            # An arm that he holds towards us is larger from the elbow on.
            self.near[side] = size = 1+getattr(scene,'near',0.)*(side==scene.work) if scene else 1.
            elbow = offset(root,24,upper)
            wrist = offset(elbow,25*size,lower)
            palm = offset(wrist,13 if side == LEFT and self.seal else glove.length()*size,hand)
            self.arms[side] = root,upper,elbow,lower,wrist,hand,palm
            self.points['palm-'+name] = local(palm)
            self.points['palm-'+name+'-tip'] = local(offset(palm,10,axis))
            self.points['grip' if side == LEFT else 'carry'] = local(palm)

            # Knees lead the boots, with the raised knee changing on the return.
            hip = (84+side*(17-13*depth),155)
            # In the air the legs hang close together and trail the drift, one knee a little higher.
            hang = 1.45*t-1.2+side*.4
            step = lerp(sin(3.6*t+side*pi/2),.4*sin(hang)+(.55 if side==RIGHT else -.5),free)
            kick = lerp(sin(3.6*t+side*pi/2-.7),.5*sin(hang-.6)+(.9 if side==RIGHT else -.1),free)
            flex = lerp(sin(3.6*t+side*pi/2-1.1),.6*sin(hang-1.),free)
            knee_up = max(0,side*bank)
            thigh = side*(6+4*step+32*tuck+22*knee_up+12*abs(climb)) + 13*sway-14*bank
            shin = side*(2-7*kick-12*tuck)-26*bank+22*sway-6*climb
            toe = .55*shin + 3*side + 5*flex
            if scene:
                if scene.ground:
                    thigh,shin,toe = 9*side,-6*side,0.
                if scene.legs is not None:
                    thigh,shin,toe = scene.legs[side]
                if scene.stride is not None:
                    beat = pi*scene.stride
                    thigh = 12+side*38*cos(beat)
                    shin = -16+side*31*cos(beat-.58)-22*(1+side*sin(beat))
                    toe = .55*shin
                if scene.kneel:
                    crouch = (83,-11,0) if side==RIGHT else (-29,-86,-45)
                    thigh,shin,toe = (lerp(a,d,scene.kneel) for a,d in zip((thigh,shin,toe),crouch))
                thigh = lerp(thigh,side*60,scene.duck)
                shin = lerp(shin,-side*42,scene.duck)
                if scene.sit:
                    thigh = lerp(thigh,side*84,scene.sit)
                    # Rest the thighs on the edge, with a delayed boot swing below each knee.
                    shin = lerp(shin,-side*17+13*sin(t*3+side),scene.sit)
                    toe = lerp(toe,side*8+12*sin(t*3+side-.65),scene.sit)
            elif pulling:
                thigh += side*22*sin(t*13)
                shin += side*28*sin(t*13-.8)
            behind = life.legs()
            thigh = life.blend('thigh',thigh+.55*behind-.35*slope,side)
            shin = life.blend('shin',shin+1.05*behind-.75*slope,side)
            toe = life.blend('toe',toe+1.3*behind-.5*slope,side)
            knee = offset(hip,30,thigh)
            ankle = offset(knee,25,shin)
            # The toe of the left boot ends four pixels above the right one.
            # Start inside each nozzle so no background leaks through at an angle.
            sole = offset(ankle,20 if side == LEFT else 23,toe)
            self.legs[side] = hip,thigh,knee,shin,ankle,toe
            self.points['boot-'+name] = local(sole)
            self.points['boot-'+name+'-tip'] = local(offset(sole,10,toe))
        if free:
            # The invisible line stays attached to one point of the picture while the arm moves.
            self.points['grip'] = tuple(lerp(a,b,free) for a,b in zip(self.points['grip'],local(GRIP)))
        if aim:
            self.points['carry'] = self.points['palm-left' if self.side < 0 else 'palm-right']
        if scene and scene.key=='invert_suit':
            catch = scene.extra.get('invert',0.)
            self.points['grip'] = tuple(lerp(a,b,catch) for a,b in
                                        zip(self.points['grip'],self.points['boot-left']))
        return self


    def up(self,point):
        """A point of the chest while he breathes in."""
        t = radians(self.lean)
        return point[0]+self.rise*sin(t),point[1]-self.rise*cos(t)

    def core(self):
        """The middle of the light in his chest."""
        return self.up(pin((84,107),self.lean))

    def torso(self,p,at,yaw=0.,lean=None,hips=None,rise=None):
        """The body from the shoulders to the hips, bent at the waist, with the light in the chest."""
        from suit_life import bent,reactor
        from suit_views import views
        lean,hips,rise = (own if v is None else v for v,own in ((lean,self.lean),(hips,self.hips),(rise,self.rise)))
        image,left,top,middle = views(self.parts).trunk(yaw,self.plates)
        p.save()
        if yaw<0:
            # The view is mirrored, the angles are not.
            p.translate(2*at[0],0)
            p.scale(-1,1)
            lean,hips = -lean,-hips
        bent(p,image,left,top,at,lean,hips,rise)
        t = radians(lean)
        x,y = middle,-37-rise
        reactor(p,at[0]+x*cos(t)-y*sin(t),at[1]+x*sin(t)+y*cos(t),self.life.core,1-.45*abs(yaw))
        p.restore()

    def draw(self,p):
        self.pose()
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.scale(UNIT,UNIT)
        p.translate(-ORIGIN[0],-ORIGIN[1])
        if self.scene:
            from suit_detail import render
            render(p,self,self.scene)
            return
        place = self.plates.place
        for side,(hip,thigh,knee,shin,ankle,toe) in self.legs.items():
            right = side == RIGHT
            suffix = '-r' if right else ''
            joint(p,hip,13)
            place(p,'thigh'+suffix,hip,(-2 if right else -4)-thigh)
            joint(p,knee,11)
            place(p,'shin'+suffix,knee,(-2 if right else 9)-shin)
            joint(p,ankle,9)
            place(p,'boot'+suffix,ankle,-toe)
            jet = self.life.flame(side)[0]
            if jet > .02:glow(p,offset(ankle,14,toe),20,min(1.,jet*.66))
        self.torso(p,(84,144))
        for side,(root,upper,elbow,lower,wrist,hand,palm) in self.arms.items():
            right = side == RIGHT
            shoulder(p,root,side,self.lean)
            joint(p,elbow,ELBOW_RADIUS)
            joint(p,wrist,WRIST_RADIUS)
            place(p,'bicep',root,side*15-upper,right)
            place(p,'cap',root,self.life.bearing(side),right)
            place(p,'gauntlet',elbow,side*31-lower,right)
            if self.seal and not right:
                place(p,'fist',wrist,-165-hand)
            else:
                hands.draw(p,self,wrist,hand,side)
        from suit_views import views
        p.save()
        p.translate(*self.neck)
        p.rotate(self.head)
        views(self.parts).face(p,self.visor,0.,self.life.eyes)
        p.restore()
        if self.charge:
            glow(p,self.arms[RIGHT][-1],27,self.charge)
        if self.holo:
            hologram(p,self.arms[RIGHT][-1],self.holo,self.body.s.clock)
        if self.aim:
            glow(p,self.arms[self.side][-1],21,self.aim*(.88+.12*sin(self.body.s.clock*29)))

    def catch_goal(self):
        b = self.body
        x,y = b.s.anchor()
        dx,dy = local(GRIP)
        return x-dx*b.face*b.u+self.drift(), y+b.s.want-dy*b.u+self.bob()


def shoulder(p,root,side,lean):
    # The cap turns with the arm. A recessed socket on the chest side
    # stays under its inner edge, including when the bicep is raised.
    p.save()
    p.translate(*root)
    p.rotate(lean)
    p.scale(-side,1)
    socket = QPainterPath(QPointF(-7,-3))
    socket.cubicTo(-6,-12,5,-14,11.5,-13.5)
    socket.cubicTo(14,-7,14,2,12,9)
    socket.cubicTo(10,5,5,10,0,10)
    socket.quadTo(-8,8,-7,-3)
    metal = QLinearGradient(0,0,13,0)
    for at,colour in ((0,'#240c0f'),(.58,'#3b1219'),(.77,'#53141c'),(1,'#0053141c')):
        metal.setColorAt(at,QColor(colour))
    p.fillPath(socket,metal)
    p.restore()


def joint(p,point,radius):
    # Recessed bearings cover the slivers exposed when a plate turns. They are shaded like the plates around them.
    x,y = point
    ball = QRadialGradient(QPointF(x-radius*.3,y-radius*.4),radius*1.35)
    for at,colour in ((0,'#a32228'),(.45,'#7c171c'),(.8,'#4d1015'),(1,'#2b0a0f')):
        ball.setColorAt(at,QColor(colour))
    # A caller's pen must not outline the bearing through the plate seam.
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(ball)
    p.drawEllipse(QPointF(*point),radius,radius)
    p.restore()


def hologram(p,palm,power,t):
    """A rotating instrument projected from the gauntlet during diagnostics."""
    p.save()
    p.translate(*palm)
    p.setOpacity(p.opacity()*power)
    light = QRadialGradient(0,-38,45)
    light.setColorAt(0,QColor(68,225,255,130))
    light.setColorAt(1,QColor(38,151,255,0))
    p.setBrush(light)
    p.drawEllipse(QPointF(0,-38),45,45)
    p.setBrush(QColor(67,210,255,42))
    p.drawPolygon(QPolygonF([QPointF(0,0),QPointF(-20,-36),QPointF(20,-36)]))
    p.translate(0,-43+sin(t*5)*2)
    p.scale(power,power)
    p.rotate(20)
    p.setPen(QPen(QColor(126,238,255),1.8))
    p.drawEllipse(QPointF(),19,19)
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(),19,6)
    for i in (0,1):
        p.drawEllipse(QPointF(),19*abs(sin(t*3+i*pi/2)),19)
    p.rotate(-t*110)
    p.setPen(QPen(QColor('#daffff'),2.5))
    p.drawArc(QRectF(-25,-25,50,50),0,115*16)
    p.drawArc(QRectF(-25,-25,50,50),180*16,115*16)
    p.restore()



def glow(p,point,radius,strength):
    p.save()
    p.setOpacity(p.opacity()*strength)
    halo = QRadialGradient(QPointF(*point),radius)
    halo.setColorAt(0,QColor(238,255,255,255))
    halo.setColorAt(.28,QColor(110,228,255,185))
    halo.setColorAt(1,QColor(65,162,255,0))
    p.setBrush(halo)
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPointF(*point),radius,radius)
    p.restore()


def pulse(p,start,end):
    """A short luminous trail stretching from the charging palm."""
    p.save()
    x,y = start
    dx,dy = end[0]-x,end[1]-y
    length = hypot(dx,dy)
    if length > .1:
        p.translate(*end)
        p.rotate(degrees(atan2(dy,dx)))
        trail = QLinearGradient(-length,0,0,0)
        trail.setColorAt(0,QColor(44,179,255,0))
        trail.setColorAt(.84,QColor(108,221,255))
        trail.setColorAt(1,QColor('#ffffff'))
        p.setPen(Qt.NoPen)
        p.setBrush(trail)
        p.drawPolygon(QPolygonF([QPointF(-length,0),QPointF(0,-2.5),QPointF(0,2.5)]))
        glow(p,(0,0),12,1)
    p.restore()


def plume(p,point,direction,length,width,t,index):
    """Socket-local flame, with a pulsing blue core and a turbulent outer edge."""
    p.save()
    p.translate(point)
    p.rotate(degrees(atan2(-direction[0],direction[1])))
    p.setPen(Qt.NoPen)
    glow(p,(0,width),width*4,.94)
    phase = t*31+index*1.9
    p.scale(width,length)
    for j in range(3):
        path = QPainterPath(QPointF(-1,0))
        drift = .61*sin(phase+j*2)
        tip = (.86+.13*sin(phase*1.35+j*3))*(1-j*.18)
        path.cubicTo(-1.22,.18,-.49+drift,.32,drift,tip)
        path.cubicTo(.43+drift,.34,1.19,.18,1,0)
        path.closeSubpath()
        colour = QLinearGradient(0,0,0,tip)
        colour.setColorAt(0,QColor('#ecffff'))
        colour.setColorAt(.2,QColor('#a0efff') if j == 2 else QColor('#fffaca'))
        colour.setColorAt(.55,QColor('#ffffff') if j == 2 else QColor(255,151,54,167))
        colour.setColorAt(1,QColor(255,93,24,0))
        p.fillPath(path,colour)
        p.scale(.69,1)
    p.restore()
