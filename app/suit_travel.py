"""Transport an actor between separate logical displays without moving a user's windows."""
import sys
from math import pi, sin, cos
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QColor,QPen
from motion import smooth,clamp,lerp
from armour import interval
from suit_show import Scene,attach,take_off
from suit_fx import flare,ring
from suit_views import disk

DURATIONS={'portal':4.1,'transfer':3.7}
GROUND=set()
HOVER=set(DURATIONS)


def gate(p,s,front):
    if s.key!='portal' or s.t<0:return
    c='#85f5ff' if not s.extra['enter'] else '#dc9fff'
    x,y=s.to_local(*s.extra['gate'])
    age=s.extra['age']
    f=interval(age,0,.26)*interval(age,1.,.74)
    if f<=.01:return
    p.save()
    p.translate(x,y)
    p.scale(f*.47/max(.01,s.size),f/max(.01,s.size))
    if not front:
        flare(p,0,0,96,c,.64)
        disk(p,(0,0),61,61,QColor('#131134'))
        for j in range(5):
            ring(p,0,0,25+j*8,'#6359b9',1.45,age*360+j*42,130)
    ring(p,0,0,62,c,3.4,90 if front else -90,180)
    for i in range(23):
        a=i*2.4+age*8
        if (cos(a)<0)!=front:continue
        r=65+8*sin(i+age*26)
        disk(p,(r*cos(a),r*sin(a)),2.,1.45,QColor('#ffffff' if i%3==0 else c))
    p.restore()


def behind(p,s,t):gate(p,s,False)
def paint(p,s,t):gate(p,s,True)


def path(scene,enter,start,end,sign,progress):
    scene.reset()
    scene.t=progress*scene.duration/2
    # Previewing both halves on one stage teleports it to the other edge.
    # Never feed that discontinuity to the flight velocity estimator.
    if enter and scene.extra.get('enter') is False and scene.body.armour:
        scene.wings = None
        scene.flown = 0.
    scene.extra.update(enter=enter,age=progress,gate=start if enter else end)
    portal=scene.key=='portal'
    f=interval(progress,0 if enter else .12,.9 if enter else 1.)
    scene.hold=interval(f,.68,1) if enter else interval(f,.4,0)
    scene.lean=26*sin(pi*f)
    scene.yaw=.84*sin(pi*f)
    scene.thrust=sin(pi*f)
    scene.right=(25+61*sin(pi*f),34+56*sin(pi*f),32)
    scene.left=(-42,-53,-36)
    scene.base=lerp(start[0],end[0],f),lerp(start[1],end[1],f)-34*sin(f*pi)
    if portal:
        scene.alpha=interval(progress,.22,.52) if enter else interval(progress,.79,.51)
        scene.thrust*=scene.alpha
        scene.size=.42+.58*scene.alpha
        scene.base=lerp(start[0],end[0],interval(progress,.32,.93) if enter else interval(progress,.11,.67)),scene.base[1]
    if scene.body.armour:
        # Use the same bank, trailing arms and directional jets between displays.
        scene.fly(sin(pi*f))
        scene.lean *= 1-scene.wings.k
    else:
        if scene.stage.top:
            scene.turn=180*(interval(progress,.65,.97) if enter else interval(progress,.29,0))
        scene.pose='offer' if enter else 'react'
        scene.phase=scene.stage.clock*15
        scene.lean*=.6
        scene.trail.append((scene.stage.clock,*scene.base))
        scene.trail[:]=scene.trail[-22:]
    scene.set_pose()


def travel(scene):
    s=scene.stage
    b=s.hero
    director=s.director
    target=director.destination()
    demo=getattr(s,'suit_preview',False) and hasattr(s,'preview_peer')
    peer=s.preview_peer() if demo else director.handoff(target,scene.key,b)
    if demo:s.suit_peer=peer
    other=peer or s
    second=(scene.peer(other) if hasattr(scene,'peer') else Scene(other,scene.key,sys.modules[__name__])) if peer else scene
    scene.module=sys.modules[__name__]
    sign=1
    vertical=False
    if peer and not demo:
        a=s.i.scr.geometry().center()
        d=peer.i.scr.geometry().center()-a
        vertical=abs(d.y())>abs(d.x())
        sign=1 if (d.y() if vertical else d.x())>=0 else -1
    portal=scene.key=='portal'
    sign=sign if peer else b.face
    if not b.armour:
        if s.hoverer:
            from air_travel import cross
            return (yield from cross(scene,second,peer,demo,sign,vertical))
        import spider
        if spider.available(s.c):
            from spider_travel import cross
            return (yield from cross(scene,second,peer,demo,sign,vertical))
    if portal:
        # Gate mouths always have room for the full helmet.
        sign=1 if b.x<(s.right+s.left)/2 else -1
        if demo:sign=1
        if b.x+sign*125>s.right-40:sign=-1
    start=b.x,b.y
    end=(s.right+90 if sign>0 else s.left-90,b.y)
    if vertical:end=(b.x,s.floor+90 if sign>0 else -90)
    if portal:end=(clamp(b.x+sign*145,s.left+45,s.right-45),max(111,b.y-13))
    for unit in (scene,second) if peer else (scene,):
        take_off(unit.stage)
        attach(unit.stage,unit)
        unit.body.face=sign
        unit.t=-1.
    if second.body.armour:dest=second.body.armour.catch_goal()
    else:
        from stories import catch
        dest=catch(other)
    src=(other.left-90 if sign>0 else other.right+90,dest[1])
    if vertical:src=(dest[0],-90 if sign>0 else other.floor+90)
    if portal:src=(clamp(dest[0]-sign*152,other.left+43,other.right-43),max(111,dest[1]-5))
    if peer:peer.hero.hidden=True
    then=s.clock
    cancelled=False
    try:
        while (u:=(s.clock-then)/scene.duration)<1:
            if peer:
                if not demo and (director._peer is not peer or not peer.isVisible()):
                    cancelled=True
                    if director._peer is peer:director.close()
                    break
                peer.clock=s.clock
            if u<.5:
                path(scene,False,start,end,sign,2*u)
            else:
                if peer:
                    b.hidden=True
                    scene.t=-1.
                    scene.thrust=0.
                    scene.trail.clear()
                    peer.hero.hidden=False
                path(second,True,src,dest,sign,2*u-1)
            if peer:peer.redraw()
            yield 0
    finally:
        if peer:
            attach(peer,None)
            if demo:
                s.suit_peer=None
                peer.deleteLater()
        attach(s,None)
        b.hidden=False
        b.scale.snap(1)
        b.turn.snap(0)
    # A generator may be finalized after Qt has destroyed the source window.
    # Only an active stage can reattach its rope in display coordinates.
    s.gx,s.gy=s.anchor()
    s.gy+=s.want
    s.gvx=s.gvy=0.
    s.len.snap(s.want)
    if not b.armour:
        from stories import rope_pose
        rope_pose(s)
    else:
        s.join()
        s.idle()
        s.hang()
    if cancelled:return False
    if peer and not demo:
        return director.finish_handoff(peer)
    return True
