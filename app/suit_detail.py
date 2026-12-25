"""Moving suit fittings, articulated glove inserts, and the pilot who shows while plates are away."""
from math import hypot
import suit_hands
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor
from armour import joint, shoulder, ELBOW_RADIUS, WRIST_RADIUS, glow, interval, offset
from suit_views import views, disk, metal, opened
from suit_walk import boot
from motion import clamp, lerp
import suit_pilot as pilot

STEEL = ('#e6fcff','#526780','#20283b','#0a101c')


def render(p,rig,s):
    p.setOpacity(p.opacity()*clamp(s.alpha))
    building = s.assembly is not None
    split = getattr(s,'split',None)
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
        elif split and split[index]>.01:
            # Every plate stands off a little from the middle of the body, with light behind it.
            k = split[index]
            dx,dy = at[0]-84,at[1]-128
            far = hypot(dx,dy) or 1.
            glow(p,at,23,min(1.,k))
            # The helmet only just comes loose. He keeps his head.
            wide = 7 if index==13 else 15
            at = at[0]+wide*k*dx/far,at[1]+(wide if dy<0 else 5)*k*dy/far
            angle += .85*wide*k*(1 if dx>0 else -1)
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
        bearing(hip,13-3*min(1.,abs(rig.turn)),4+n)
        plate('thigh'+suffix,hip,(-2 if n else -4)-thigh,index=4+n)
        bearing(knee,11,2+n)
        plate('shin'+suffix,knee,(-2 if n else 9)-shin,index=2+n)
        bearing(ankle,9,n)
        if building:
            plate('boot'+suffix,ankle,-toe,index=n)
        else:
            boot(p,rig,side,ankle,ankle,-toe,rig.turn,24)
        jet = rig.life.flame(side)[0]
        if jet>.02:glow(p,offset(ankle,14,toe),20,jet*(.66-.4*min(1.,abs(rig.turn))))
    def arm(side):
        root,upper,elbow,lower,wrist,hand,palm = rig.arms[side]
        right = side>0
        n = int(right)
        if not building or closed(7+n):
            shoulder(p,root,side,rig.lean)
        bearing(elbow,ELBOW_RADIUS,9+n)
        plate('bicep',root,side*15-upper,right,7+n)
        plate('cap',root,rig.life.bearing(side),right,7+n)
        p.save()
        if right:
            if s.glove < 1:
                pilot.forearm(p,rig.arms[side],side)
            p.setOpacity(p.opacity()*clamp(s.glove))
        size = rig.near[side]
        bearing(wrist,WRIST_RADIUS*size,9+n)
        if size>1.:
            joint(p,elbow,ELBOW_RADIUS*lerp(1.,size,.6))
            p.save()
            p.translate(*elbow)
            p.scale(size,size)
            rig.plates.place(p,'gauntlet',(0,0),side*31-lower,right)
            p.restore()
        else:
            plate('gauntlet',elbow,side*31-lower,right,9+n)
        if rig.seal and not right:
            plate('fist',wrist,-165-hand)
        elif s.fist == side:
            p.save()
            p.translate(*wrist)
            p.rotate(-hand)
            p.scale(1 if rig.turn > 0 else -1,1)
            p.drawImage(QRectF(-14,-4,29,26),views(rig.parts).fist)
            p.restore()
        else:
            plate('palm',wrist,-hand,right,9+n)
        p.restore()
    if abs(rig.turn) < .19:
        leg(-1)
        leg(1)
        if building:
            plate('chest',(84,rig.up((84,144))[1]),rig.lean,index=6)
        else:
            # Checking his plates, the breastplate comes towards us, with the light of the machine round its edge.
            k = split[6] if split else 0.
            p.save()
            if k>.01:
                x,y = rig.core()
                glow(p,(x,y+8),58,min(1.,1.1*k))
                p.translate(x,y+8)
                p.scale(1+.13*k,1+.13*k)
                p.translate(-x,-y-8)
            rig.torso(p,(84,144),rig.turn)
            p.restore()
        if exposed:
            pilot.head(p,rig)
        arm(-1)
        arm(1)
    else:
        # From the side: the far limbs, the body, the near ones.
        far = 1 if rig.turn > 0 else -1
        arm(far)
        leg(far)
        rig.torso(p,(84,144),rig.turn)
        if exposed:
            pilot.head(p,rig)
        leg(-far)
        arm(-far)
    p.save()
    p.setOpacity(p.opacity()*clamp(s.helmet))
    if building or split and split[13]>.01:
        plate('helmet',rig.neck,rig.head,index=13)
    else:
        p.translate(*rig.neck)
        p.rotate(rig.head)
        atlas = views(rig.parts)
        atlas.face(p,rig.visor,float(s.eyes_closed),rig.life.eyes)
        if mask := getattr(s,'mask',0.):
            p.translate(-41,-84)
            opened(p,atlas,mask,s.t)
    p.restore()
    if s.dim>0:
        p.save()
        p.setOpacity(p.opacity()*clamp(s.dim))
        disk(p,rig.core(),9,9,metal((83,104),11,STEEL))
        p.translate(*rig.neck)
        p.rotate(rig.head)
        for side in (-1,1):
            disk(p,(side*16,-36),10,4,QColor('#201c26'))
        p.restore()
    if rig.charge:
        glow(p,rig.arms[s.work][-1],26,clamp(rig.charge))
