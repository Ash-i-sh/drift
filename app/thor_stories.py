"""Asgardian feats and reactions for Drift's short character routines."""
from math import cos, pi, sin, tau
from stories_screen_art import ease, gate, place, sparkle, thunderbolt
from suit_fx import flare, line, ring
from screen_play import ink
from thor import calm, glide, held, raised, sample
from thunder import GOLD, HOT, ICE, SKY, aurora, bolt, bridge, flash, lightning, sky, storm


def animate(s,t):
    k = gate(t,.12,5.93,.68)
    s.dx = (-37,-52,-31,0)[s.slot]*k
    s.bob = -k*(22+5*sin(4*t))
    s.lean = 4*k*sin(3*t)
    s.pose = ('react','offer','act','cheer')[s.slot] if k else 'idle'
    if not s.asgardian or not k:return
    if s.slot==0:
        name,index = 'bolt',8+3*sin(t*3)
    elif s.slot==1:
        name,index = 'channel',15*ease(t,.32,2.24)-5*ease(t,2.64,4.24)
    elif s.slot==2:
        name,index = 'ward',9*ease(t,.3,1.8)+5*ease(t,2.4,3.11)+4*ease(t,3.51,4.9)
    else:
        # Four banking passes. Let the legs drop as horizontal speed falls
        # to zero, then turn the shoulders into the next reach.
        u = 4*min(1.,max(0.,(t-.12)/5.81))
        side = 1 if int(u)%2==0 else -1
        f = u%1
        lift = min(1.,min(f,1-f)/.28)*k
        s.pose = held(s.body,glide(s.body.c.parts,side,lift,(f-.28)*16/.44,f>.5))
        s.bob -= k*(26+min(74,s.surface*.13)*sin(pi*f)**2)
        x = s.base[0]
        reach = min(x-s.stage.left,s.stage.right-x)*.72
        s.dx = -reach*k*cos(pi*u)
        s.lean = side*lift*(71+9*sin(tau*f))
        return
    # Shift weight over the supporting boot while the weapon moves.
    s.dx = -3*k*sin(3*t)
    s.bob = 0.
    s.pose = held(s.body,sample(s.body.c.parts,name,index*k))


def react(s,t):
    if s.key in ('patrol','ledge'):return
    k = gate(t,0,s.duration,.53)
    if s.key=='perch_edge':
        s.bob = -(15+4*sin(t*4))*k
        s.pose = calm(s.body)
        return
    # Drop clear of the notch before swinging the long haft overhead.
    if s.key in ('cursor','boundary'):s.bob += 5*s.body.u*k
    if s.key=='cursor':
        s.pose = held(s.body,raised(s.body.c.parts,s.extra['cursor'][1]*24,k))
        return
    elif s.key=='boundary':
        name,index = 'ward',9+2*sin(t*5)
    elif s.key=='dance_music':
        name,index = 'bolt',8+7*sin(s.phase*.8)
    else:
        name,index = 'ward',5+4*gate(t,.71,s.duration-.5,.37)
    s.pose = held(s.body,sample(s.body.c.parts,name,index*k))


def backdrop(p,s):
    """Project the four stories in display coordinates behind the character."""
    t,w,h = s.t,s.stage.right,s.stage.floor
    power = gate(t,.48,5.38,.52)
    if not power:return
    sky(p,w,h,t,power)
    if s.slot==3:
        at = s.base[0],h-72
        aurora(p,w,h,at,t,power)
        bridge(p,at,t,power,87)
    elif s.slot==2:
        point = s.rig and s.rig.parts.point(s.rig.key,'blade')
        at = s.body.spot(*point) if point else (s.body.x,s.body.y-42)
        storm(p,w,h,at,t,power)
        # Split the discharge outwards as the axe comes down.
        f = ease(t,2.64,3.84)
        for side,edge in enumerate((0,w)):
            target = at[0]+(edge-at[0])*(.09+.91*f),s.surface
            bolt(p,at,target,t+side,power*(.38+.62*f),1.05)
            flash(p,target,47,t,power)
    elif s.slot==1:
        star = s.base[0]+s.body.face*143,s.surface-196
        f = ease(t,.5,1.89)
        a,b = w*.06+(star[0]-w*.06)*f,star[1]*f*f
        if f<1:
            line(p,a,b,a-42,b-42*f,ink(ICE,power),2.1)
            flare(p,a,b,44,ICE,power)
            sparkle(p,a,b,14*power,HOT)
    else:
        storm(p,w,h,(s.base[0]+101*s.body.face,s.surface-121),t,power*.72)


def paint(p,t,k,hand,back):
    power = gate(t,.48,5.38,.52)
    if not power:return
    if back or k>=2:return
    if k==0:
        at = 101,-121
        place(p,*at,10*sin(5*t),power)
        thunderbolt(p,t)
        for j in range(3):
            ring(p,0,0,19+j*5,ink(GOLD,power),2,t*89+j*120,94)
        p.restore()
        lightning(p,hand,at,t,power,.74)
    else:
        if t<1.89:return
        f = ease(t,1.89,2.61)
        x = 143*(1-f)+hand[0]*f
        y = -196*(1-f)+(hand[1]-12)*f
        flare(p,x,y,34,SKY,power)
        sparkle(p,x,y,15*power,HOT)
        for j in range(7):
            a = t*2+j*tau/7
            sparkle(p,x+24*cos(a),y+17*sin(a),4*power,ICE)
