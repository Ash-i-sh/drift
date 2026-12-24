"""Asgardian feats and reactions for Drift's short character routines."""
from math import cos, pi, sin, tau
from stories_screen_art import ease, gate, place, sparkle, thunderbolt
from suit_fx import flare, ring
from screen_play import ink
from thor import glide, sample
from thunder import GOLD, HOT, ICE, SKY, bridge, flash, lightning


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
        s.bob += 13*gate(t,2,3,.48)
    elif s.slot==2:
        name,index = 'ward',9*ease(t,.3,1.8)+5*ease(t,2.4,3.11)+4*ease(t,3.51,4.9)
        s.bob += 33*gate(t,2.8,3.72,.26)
    else:
        # Four banking passes. Let the legs drop as horizontal speed falls
        # to zero, then turn the shoulders into the next reach.
        u = 4*min(1.,max(0.,(t-.12)/5.81))
        side = 1 if int(u)%2==0 else -1
        f = u%1
        lift = min(1.,min(f,1-f)/.28)*k
        s.pose = glide(s.body.c.parts,side,lift,(f-.28)*16/.44,f>.5)
        s.bob -= k*(26+18*sin(pi*f)**2)
        s.dx = -81*k*cos(pi*u)
        s.lean = side*lift*(71+9*sin(tau*f))
        return
    s.pose = sample(s.body.c.parts,name,index*k)


def react(s,t):
    if s.key in ('patrol','ledge'):return
    k = gate(t,0,s.duration,.53)
    if s.key=='perch_edge':
        s.bob = -(15+4*sin(t*4))*k
        s.pose = sample(s.body.c.parts,'drift',int(t*9)%16)
        return
    # Drop clear of the notch before swinging the long haft overhead.
    if s.key in ('cursor','boundary'):s.bob += 5*s.body.u*k
    if s.key=='cursor':
        name,index = 'sweep',s.extra['cursor'][1]*24
    elif s.key=='boundary':
        name,index = 'ward',9+2*sin(t*5)
    elif s.key=='dance_music':
        name,index = 'bolt',8+7*sin(s.phase*.8)
    else:
        name,index = 'ward',5+4*gate(t,.71,s.duration-.5,.37)
    s.pose = sample(s.body.c.parts,name,index*k)


def paint(p,t,k,hand,back):
    power = gate(t,.48,5.38,.52)
    if not power:return
    if k==3:
        if back:bridge(p,(0,-70),t,power,87)
    elif k==2:
        if not back:return
        for j in (-1,1):
            f = ease(t,2.64,3.84)
            end = j*(29+105*f),-36
            lightning(p,(j*124,-202),end,t,power,1.2)
            flash(p,end,47,t,power)
    elif back:return
    elif k==0:
        at = 101,-121
        place(p,*at,10*sin(5*t),power)
        thunderbolt(p,t)
        for j in range(3):
            ring(p,0,0,19+j*5,ink(GOLD,power),2,t*89+j*120,94)
        p.restore()
        lightning(p,hand,at,t,power,.74)
    else:
        f = ease(t,.66,2.17)
        x = 143*(1-f)+hand[0]*f
        y = -196*(1-f)+(hand[1]-12)*f
        flare(p,x,y,34,SKY,power)
        sparkle(p,x,y,15*power,HOT)
        for j in range(7):
            a = t*2+j*tau/7
            sparkle(p,x+24*cos(a),y+17*sin(a),4*power,ICE)
