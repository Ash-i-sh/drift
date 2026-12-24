"""Moving suit fittings, articulated glove inserts, and the pilot who shows while plates are away."""
import suit_hands
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor
from armour import joint, shoulder, ELBOW_RADIUS, WRIST_RADIUS, glow, interval, offset, pin
from suit_views import views, disk, metal
from motion import clamp
import suit_pilot as pilot

STEEL = ('#e6fcff','#526780','#20283b','#0a101c')


def render(p,rig,s):
    p.setOpacity(p.opacity()*clamp(s.alpha))
    building = s.assembly is not None
    def closed(index):
        return building and s.assembly>=index*.057+.255
    exposed = s.helmet<1 or building and not closed(13)
    if exposed:
        pilot.neck(p,rig)
    if building:
        pilot.body(p,rig,closed)
    def plate(name,at,angle,flip=False,index=0):
        if building:
            delay = index*.057
            u = 1-interval(s.assembly,delay,delay+.255)
            sign = -1 if at[0]<84 else 1
            far = hasattr(s,'plate_at')
            at = s.plate_at(index,at,u) if far else (at[0]+sign*(141+index%3*44)*u,at[1]+(-1 if index%2 else 1)*106*u)
            angle += sign*u*(300 if far else 90)
            p.save()
            p.setOpacity(p.opacity()*clamp((8 if far else 1.4)*(1-u)))
            if .035<u<.14:glow(p,at,31,.76)
        if name=='palm':
            side = 1 if flip else -1
            curls = s.fingers if side == s.work else None
            suit_hands.draw(p,rig,at,-angle,side,curls)
        else:
            rig.plates.place(p,name,at,angle,flip)
        if building:p.restore()

    def bearing(at,radius,index):
        # Bare arms and legs have no bearings. They arrive with the plate that hides them.
        if not building or closed(index):joint(p,at,radius)
    def leg(side):
        hip,thigh,knee,shin,ankle,toe = rig.legs[side]
        suffix = '-r' if side==1 else ''
        n = int(side==1)
        bearing(hip,13-3*min(1.,abs(s.turn)),4+n)
        plate('thigh'+suffix,hip,(-2 if n else -4)-thigh,index=4+n)
        bearing(knee,11,2+n)
        plate('shin'+suffix,knee,(-2 if n else 9)-shin,index=2+n)
        bearing(ankle,9,n)
        if abs(s.turn) < .25:
            plate('boot'+suffix,ankle,-toe,index=n)
        else:
            facing = 1 if s.turn > 0 else -1
            p.save()
            p.translate(*ankle)
            p.rotate(-toe+24*facing)
            p.scale(facing,1)
            p.drawImage(QRectF(-13,-6,40,26),views(rig.parts).boot)
            p.restore()
        jet = s.jets[side] if s.jets else s.thrust
        if jet>.02:glow(p,offset(ankle,14,toe),20,jet*(.66-.4*min(1.,abs(s.turn))))
    def arm(side):
        root,upper,elbow,lower,wrist,hand,palm = rig.arms[side]
        right = side>0
        n = int(right)
        if not building or closed(7+n):
            shoulder(p,root,side,rig.lean)
        bearing(elbow,ELBOW_RADIUS,9+n)
        plate('bicep',root,side*15-upper,right,7+n)
        plate('cap',root,rig.lean*.6-upper*.21,right,7+n)
        p.save()
        if right:
            if s.glove < 1:
                pilot.forearm(p,rig.arms[side],side)
            p.setOpacity(p.opacity()*clamp(s.glove))
        bearing(wrist,WRIST_RADIUS,9+n)
        plate('gauntlet',elbow,side*31-lower,right,9+n)
        if rig.seal and not right:
            plate('fist',wrist,-165-hand)
        elif s.fist == side:
            p.save()
            p.translate(*wrist)
            p.rotate(-hand)
            p.scale(1 if s.turn > 0 else -1,1)
            p.drawImage(QRectF(-14,-4,29,26),views(rig.parts).fist)
            p.restore()
        else:
            plate('palm',wrist,-hand,right,9+n)
        p.restore()
    if abs(s.turn) < .19:
        leg(-1)
        leg(1)
        plate('chest',(84,144),rig.lean,index=6)
        if exposed:
            pilot.head(p,rig)
        arm(-1)
        arm(1)
    else:
        # From the side: the far limbs, the body, the near ones.
        from suit_walk import trunk
        far = 1 if s.turn > 0 else -1
        arm(far)
        leg(far)
        trunk(p,views(rig.parts),rig.plates,84,144,rig.lean,s.turn)
        if exposed:
            pilot.head(p,rig)
        leg(-far)
        arm(-far)
    p.save()
    p.setOpacity(p.opacity()*clamp(s.helmet))
    if building:
        plate('helmet',rig.neck,rig.head,index=13)
    else:
        p.translate(*rig.neck)
        p.rotate(rig.head)
        views(rig.parts).face(p,rig.visor,s.eyes_closed)
    p.restore()
    if s.dim>0:
        p.save()
        p.setOpacity(p.opacity()*clamp(s.dim))
        disk(p,pin((84,107),rig.lean),9,9,metal((83,104),11,STEEL))
        p.translate(*rig.neck)
        p.rotate(rig.head)
        for side in (-1,1):
            disk(p,(side*16,-36),10,4,QColor('#201c26'))
        p.restore()
    if rig.charge:
        glow(p,rig.arms[s.work][-1],26,clamp(rig.charge))
