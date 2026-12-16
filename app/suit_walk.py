"""Ground locomotion for the miniature. Contact distances use the same units as its plates."""
from math import sin, cos, pi, atan2, degrees, hypot, exp
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QRadialGradient, QPainter
from motion import clamp, lerp, smooth
from armour import UNIT, hinge, offset, joint
from suit_views import views, metal, panel, disk, RUBY

STEP = 40.  # distance between consecutive contacts, in model pixels


def feet(steps,direction):
    """Two contact arcs. The supporting sole moves exactly opposite the root."""
    cycle = steps % 2
    for side in (-1,1):
        u = (cycle + (1 if side == -direction else 0))%2
        if u < 1:
            yield side, direction*STEP*(.5-u), 0., 0.
        else:
            swing = u-1
            lift = sin(pi*swing)**2
            yield side,direction*STEP*(smooth(swing)-.5),lift*10,direction*lift*(13+18*cos(pi*swing))


def trunk(p,atlas,plates,x,y,angle,yaw):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    if yaw < 0:
        p.scale(-1,1)
    a = abs(yaw)
    if a < .19:
        plates.place(p,'chest',(0,0),0)
    elif a < .54:
        p.drawImage(QRectF(-30,-64,64,86),atlas.torso)
    else:
        # Convex chest, overlapping ribs and reactor seen edge-on.
        panel(p,metal((17,-44),51,RUBY),(-21,-52),(-9,-68,9,-66,22,-52),
              (31,-41,22,-20),(18,5),(22,15),(5,21),(-20,13),(-17,-16),(-26,-36))
        for j in range(3):
            v = -27+j*10
            panel(p,metal((15,v),39,RUBY),(-19,v),(0,v+6,23,v-4),(20,v+7),
                  (8,v+15,-17,v+10))
        panel(p,metal((17,-50),48,RUBY),(-20,-53),(2,-67,18,-56,25,-47),
              (31,-37,22,-27),(6,-25),(-16,-34))
        disk(p,(lerp(15,26,a),-38),lerp(7,2,a),8,QColor('#bdeefe'),'#803335')
        disk(p,(lerp(15,26,a),-38),lerp(6,1.6,a),6,QColor('#e5ffff'))
    p.restore()


class Walk:
    def __init__(self,rig):
        self.rig = rig
        self.control = False
        self.yaw = self.gaze = self.steps = 0.
        self.direction = 1
        self.strength = 0.
        self.soles = {}

    def active(self):
        b = self.rig.body
        return (b.mode=='floor' and b.c.parts is self.rig.parts and
                not b.sprite_action and (self.control or b.running or b.stance=='stand'))

    def follow(self,dx,dt):
        # Unscripted walking and recovery after a drag use the measured displacement.
        if self.control:
            return
        b = self.rig.body
        self.strength = clamp(abs(b.vx)/60) if b.running else 0.
        self.direction = 1
        if self.strength:
            self.steps += abs(dx)/(STEP*b.u*UNIT)
        else:
            self.steps = 0.
        self.yaw += (self.strength-self.yaw)*min(1,dt*10)
        self.gaze = self.yaw

    def draw(self,p):
        b = self.rig.body
        atlas = views(self.rig.parts)
        plates = self.rig.plates
        speed = self.strength
        # The ground stays fixed through landing compression and torso rotation.
        scale = b.u*b.scale.v
        p.translate(b.x,b.y+b.foot*scale)
        p.scale(b.face*UNIT*scale,UNIT*scale)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setPen(Qt.NoPen)
        shadow = QRadialGradient(0,0,53)
        shadow.setColorAt(0,QColor(7,10,22,115))
        shadow.setColorAt(1,QColor(8,14,26,0))
        p.save()
        p.scale(1,.11)
        disk(p,(0,-2),54,47,shadow)
        p.restore()
        yaw = self.yaw
        facing = 1 if yaw>=0 else -1
        depth = abs(yaw)
        cycle = self.steps*pi
        arc = sin(cycle)**2
        hip_y = -74.5 + 1.5*depth - 2.0*arc*speed + 42*clamp(b.squash.v,0,.28)
        lean = (5+1.8*cos(cycle*2))*speed*facing + 1.1*sin(b.s.clock*3)
        age = b.s.clock-self.rig.recovery
        settle = exp(-age*4) if 0<=age<1.5 else 0.
        lean += 25*sin(age*13)*settle
        hip_y += 9*settle
        targets = {side:(x,lift,roll) for side,x,lift,roll in feet(self.steps,self.direction)}
        def leg(side):
            x, lift, roll = targets[side]
            root = (side*(17-13*depth),hip_y)
            ankle = (x,-20-lift)
            upper,lower = hinge(root,ankle,30,26,facing)
            knee = offset(root,30,upper)
            self.soles[side] = (b.x+b.face*x*UNIT*scale,b.y+b.foot*scale-lift*UNIT*scale,lift)
            # A straight-on knee bends in depth. Keep the cap centred on the thigh.
            if depth<.55:
                knee = (lerp((x+root[0])/2,knee[0],smooth(depth/.55)),knee[1])
                upper = degrees(atan2(knee[0]-root[0],knee[1]-root[1]))
                lower = degrees(atan2(x-knee[0],ankle[1]-knee[1]))
            suffix = '-r' if side>0 else ''
            joint(p,root,13)
            plates.place(p,'thigh'+suffix,root,(-2 if side>0 else -4)-upper)
            joint(p,knee,11)
            plates.place(p,'shin'+suffix,knee,(-2 if side>0 else 9)-lower)
            joint(p,ankle,9)
            if depth<.25:
                plates.place(p,'boot'+suffix,(x,-26-lift),roll)
            else:
                p.save()
                p.translate(*ankle)
                p.rotate(roll)
                p.scale(facing,1)
                p.drawImage(QRectF(-13,-6,40,26),atlas.boot)
                p.restore()

        # Arms pass behind and in front of the torso on opposite beats.
        def arm(side):
            sx = side*(39-32*depth)+lean*.9
            root = (sx,hip_y-56+side*lean*.65)
            upper = side*(11*(1-depth)-32*cos(cycle)*speed)
            upper += side*74*settle
            lower = upper + facing*(8+14*speed+8*sin(cycle)*speed*side)
            elbow = offset(root,24,upper)
            wrist = offset(elbow,25,lower)
            joint(p,root,12)
            plates.place(p,'bicep',root,15*side-upper,side>0)
            plates.place(p,'cap',root,-upper*.32,side>0)
            joint(p,elbow,9)
            plates.place(p,'gauntlet',elbow,31*side-lower,side>0)
            joint(p,wrist,8)
            p.save()
            p.translate(*wrist)
            p.rotate(-lower)
            p.scale(facing,1)
            p.drawImage(QRectF(-12,-4,29,26),atlas.fist)
            p.restore()

        arm(facing)
        leg(facing)
        trunk(p,atlas,plates,0,hip_y-10,lean,yaw)
        leg(-facing)
        arm(-facing)
        p.save()
        p.translate(lean*1.2+2*self.gaze,hip_y-70+1.3*sin(2*cycle)*speed)
        p.rotate(lean*.5-2.5*speed*self.direction)
        atlas.face(p,self.gaze)
        p.restore()



def patrol(stage):
    """Step away, glance over the shoulder, turn through front and walk back."""
    b = stage.hero
    walk = b.armour.walk
    walk.control = True
    walk.steps = walk.gaze = walk.yaw = walk.strength = 0
    try:
        # Correct drift in the air, before the first foot comes down.
        home = clamp(b.armour.catch_goal()[0],stage.left+46,stage.right-46)
        b.stand('air')
        stage.release()
        b.vx = 0.
        x,y = b.x,b.y
        ground = stage.floor-b.foot*b.u
        while b.mode == 'air':
            b.x = lerp(x,home,smooth((b.y-y)/max(1,(ground-y)*.75)))
            yield 0
        b.x = home
        b.vx = b.slow = 0.
        b.turn.snap(0)
        b.stand('stand')
        yield .52
        side = 1 if home < (stage.left+stage.right)/2 else -1
        pitch = STEP*b.u*UNIT
        room = stage.right-46-home if side>0 else home-stage.left-46
        steps = max(2,min(6,2*int(room/(pitch*2))))
        for direction in (side*b.face,-side*b.face):
            before = walk.yaw
            start = stage.clock
            length = .70 if before==0 else 1.21
            while (f:=(stage.clock-start)/length)<1:
                # Lead with the eyes and let the three-quarter silhouette read
                # for a beat before the first step.
                walk.gaze = lerp(before,.38*direction,smooth(f/.45))
                walk.yaw = lerp(before,.38*direction,smooth((f-.12)/.45))
                walk.gaze = lerp(walk.gaze,direction,smooth((f-.66)/.27))
                walk.yaw = lerp(walk.yaw,direction,smooth((f-.74)/.26))
                yield 0
            walk.yaw = walk.gaze = direction
            walk.direction = direction
            walk.steps = 0
            start = stage.clock
            x = b.x
            duration = steps*.315
            while (f:=(stage.clock-start)/duration)<1:
                # Constant pace with a short acceleration and deceleration.
                ease = .115
                k = min(f,1-f)
                walk.strength = smooth(k/ease)
                d = k*k/(2*ease) if k<ease else k-ease*.5
                walk.steps = steps*(d/(1-ease) if f<.5 else 1-d/(1-ease))
                b.x = x+b.face*direction*walk.steps*pitch
                yield 0
            walk.steps = steps
            walk.strength = 0
            b.x = x+b.face*direction*steps*pitch
            yield .22
        start = stage.clock
        while (f:=(stage.clock-start)/.45)<1:
            walk.yaw = -side*b.face*(1-smooth(f))
            walk.gaze = -side*b.face*(1-smooth(f*1.6))
            yield 0
        walk.yaw = walk.gaze = 0
        start = stage.clock
        while (f:=(stage.clock-start)/.32)<1:
            b.sprite_action = ('catch',f)
            yield 0
        b.sprite_action = ('catch',1.)
        hand = b.picture_transform().map(QPointF(*stage.grip()))
        stage.gx,stage.gy = hand.x(),hand.y()
        stage.gvx = stage.gvy = 0.
        x,y = stage.anchor()
        distance = max(12,hypot(stage.gx-x,stage.gy-y))
        stage.len.snap(distance)
        stage.join()
        stage.idle()
        start = stage.clock
        while (f:=(stage.clock-start)/.92)<1:
            stage.len.snap(lerp(distance,stage.want,smooth(f)))
            yield 0
        stage.len.to = stage.want
        yield .48
    finally:
        walk.control = False
        walk.steps = walk.strength = walk.yaw = walk.gaze = 0
