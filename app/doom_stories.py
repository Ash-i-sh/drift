"""Castle Doom, a Doombot, the armour’s shield and the time platform."""
from math import sin, cos, pi
from airborne import mix
from doom import sample
from doom_fx import JADE, GOLD, ICE, DARK, lightning, seal, jets, shield
from motion import smooth, clamp
from stories_screen_art import (arc, ball, dot, ease, gate, gradient, oval, path, place, sparkle)
from suit_fx import burst, flare, line, ring, tile


def animate(s,t):
    k = gate(t,.08,5.92,.83)
    a = gate(t,.56,5.46,.89)
    s.bob = -k*(12+3*sin(t*4))
    s.dx = (-48,-53,-20,0)[s.slot]*k
    s.look = .74*k
    s.lean = -3*sin(4*t)*k
    s.pose = ('offer','reach','cheer','act')[s.slot] if a else 'idle'
    if s.slot==0:
        name,index = 'channel',a*(6+sin(4*t))+9*gate(t,2.23,5.,.97)
    elif s.slot==1:
        name,index = 'bolt',a*(8+2*sin(4*t))
    elif s.slot==2:
        name,index = 'ward',a*(10+1.9*cos((t-1.6)*2*pi/.85))
    else:
        s.bob -= 69*a
        s.dx = 62*a*sin(2*t)
        name,index = 'ward',a*(9+4*cos(4*t))
    if s.monarch and k:
        s.pose = sample(s.body.c.parts,name,index) if a else sample(s.body.c.parts,'drift',int(t*9)%16)


def castle(p,x,y,t):
    """Towers rise in order from a common foundation."""
    place(p,x,y)
    for i in (0,-2,2,-1,1):
        h = (94-abs(i)*21)*gate(t,1.1+abs(i)*.34,5.26-abs(i)*.14,.78)
        if h<1:continue
        u = i*19
        tile(p,u-11,-h,22,h,2,'#18463f','#77c9a8')
        tile(p,u-10,-h+2,7,h-2,1,'#246454')
        path(p,[(u-14,-h),(u,-1.25*h),(u+14,-h)],gradient(-1.25*h,-h,JADE,DARK),GOLD)
        for j in range(int(h/16)):
            for dx in (-4,4):tile(p,u+dx-1,-h+6+j*16,2.5,6,1,GOLD)
        if i==0:
            line(p,0,-1.25*h,0,-1.4*h,GOLD,1.5)
            path(p,[(0,-1.4*h),(17,-1.37*h+3*sin(t*7)),(0,-1.3*h)],JADE)
    p.restore()


def bot(p,pt,t,k):
    """A small armoured drone with hinged arms, a steel face and a reactor."""
    if k<.01:return
    place(p,*pt,6*sin(t*4),k)
    jets(p,[(-7,23),(7,23)],t,1.)
    metal = gradient(-22,21,'#f2fff8','#779699','#27353a','#b1d9c8')
    for j in (-1,1):
        line(p,j*12,1,j*23,-3+12*sin(t*5+j),DARK,8)
        ball(p,j*23,-3+12*sin(t*5+j),5,'#9cbeaf')
    path(p,[(-17,-1),(17,-1),(10,24),(-10,24)],metal,DARK)
    path(p,[(-20,-9),(-14,-29),(0,-37),(14,-29),(20,-9),(13,1),(-13,1)],'#195842',JADE)
    path(p,[(-12,-23),(0,-29),(12,-23),(10,-8),(6,-4),(-6,-4),(-10,-8)],metal,ICE)
    for j in (-1,1):line(p,j*9,-18,j*3,-16,JADE,2.5)
    line(p,-5,-9,5,-9,DARK,2)
    dot(p,0,10,6,DARK,GOLD)
    flare(p,0,10,9,JADE)
    p.restore()


def paint(p,t,slot,hand,back):
    k = gate(t,.74,5.42,.6)
    if slot==0:
        if back:
            seal(p,(63,-71),60*k,t*.53,k)
            castle(p,63,-8,t)
        else:
            oval(p,63,-8,58*k,6*k,DARK,JADE)
            lightning(p,hand,(63,-22-83*gate(t,1.21,5.1,.88)),t,k*.88)
            for j in range(10):
                u = (j*.61+t*.67)%1
                sparkle(p,65+52*cos(j*5+t),-10-117*u,3*k*(1-u),GOLD)
    elif slot==1:
        at = 65+35*cos(t*3),-76+22*sin(t*4)
        if back:
            x,y = at
            for j in range(3):
                oval(p,x,y+25+7*j,(40-j*7)*k,6*k,None,JADE if j!=1 else GOLD,1.3)
            flare(p,x,y,59,JADE,.44*k)
        else:
            lightning(p,hand,at,t,k*.76)
            bot(p,at,t,gate(t,1.26,5.24,.6))
    elif slot==2:
        if back:
            shield(p,(-20,-72),64*k,t,k)
            return
        for j in range(4):
            age = t-1.6-j*.85
            if not -.69<age<.74:continue
            hit = (39,-71-23*cos(j*2))
            if age<0:pt = mix((181,-189+j*18),hit,smooth(1+age/.69))
            else:pt = arc(hit,(178,-166+j*10),age/.74,29)
            x,y = pt
            line(p,x,y,x+14,y-9,GOLD,3)
            ball(p,x,y,8,'#d97741')
            burst(p,*hit,age,GOLD,38,14,.55)
            lightning(p,hand,hit,t,1-clamp(abs(age)*3))
        ring(p,-20,-72,64,JADE,2.4*k+.1,-52,104*k)
    else:
        at = 62*gate(t,.56,5.46,.89)*sin(2*t)
        y = -12-69*gate(t,.56,5.46,.89)
        if back:
            seal(p,(at,y-45),78*k,-t,k)
            for j in range(12):
                a = j*pi/6
                line(p,at+58*k*cos(a),y-45+58*k*sin(a),at+64*k*cos(a),y-45+64*k*sin(a),GOLD,k+.1)
            for speed,r in ((-4,45),(-1.6,26)):
                line(p,at,y-45,at+r*k*cos(speed*t),y-45+r*k*sin(speed*t),GOLD,2*k+.1)
        elif k>0:
            oval(p,at,y+6,44*k,8*k,DARK,GOLD)
            oval(p,at,y+2,44*k,8*k,'#266d68',JADE)
            for j in range(4):
                x = at+36*k*cos(j*pi/2+t*5)
                flare(p,x,y+7,7,JADE,k)


def flight(s,progress,enter):
    """Lean into the crossing, with the same extended fist on each side of the handoff."""
    u = 1-progress if enter else progress
    parts = s.body.c.parts
    s.pose = sample(parts,'rise',13*u/.37) if u<.37 else sample(parts,'flight',13*smooth((u-.37)/.56))
    s.lean = 23*smooth((u-.27)/.68)
    s.turn = 0.


def crossing(p,s,front):
    if front:return
    if s.key=='portal':
        x,y = s.to_local(*s.extra['gate'])
        k = gate(s.extra['age'],0,1,.23)
        seal(p,(x,y-18),74*k,s.stage.clock,k)
    if s.rig:jets(p,feet(s),s.stage.clock,s.thrust,16*s.thrust)


def feet(s):
    from stories import screen_point
    for name in ('left','right'):
        if point:=s.rig.parts.point(s.rig.key,name):
            x,y = point
            yield screen_point(s.body,x*s.direction,y)


def react(s,t):
    """Keep the standard event and its props, but use the gauntlets, gaze and cape to perform it."""
    if s.key in ('patrol','ledge'):return
    k = gate(t,0,s.duration,.49)
    parts = s.body.c.parts
    name = 'channel'
    if s.key=='cursor':
        _,reach = s.extra['cursor']
        index = 6*reach+1.6*sin(t*5)
    elif s.key=='boundary':
        name = 'bolt'
        index = (9.5+sin(15*t))*gate(t,.57,3.57,.76)
    elif s.key=='invert_suit':
        name,index = 'ward',5+6*smooth(s.turn/180)+1.4*sin(t*6)
    elif s.key=='charging':
        index = 6+1.6*sin(t*7)+10*ease(t,2.56,3.48)
    elif s.key=='delivery':
        index = 6+4*ease(t,1,1.6)+5*ease(t,2,2.8)
    elif s.key=='dance_music':
        name,index = 'ward',9+4.6*sin(s.phase*.76)
    elif s.key=='cooling':
        index = 5+10*ease(t,1.1,2.3)+1.4*sin(8*t)
    elif s.key=='wake_up':
        name,index = 'ward',4+8*ease(t,2.18,2.81)
    elif s.key=='terminal':
        index = 14+1.4*cos(5*t)
    elif s.key=='perch_edge':
        s.bob = -(13+4*sin(4*t))*k
        s.pose = sample(parts,'drift',int(t*9)%16)
        return
    else:
        index = (3 if s.key=='low_power' else 8)+1.6*sin(4*t)
    s.pose = sample(parts,name,index*k)


def airborne(p,s,t):
    """While off the line, balance on the two jets instead of dangling from the hood."""
    if not s.rig:return
    if s.key=='invert_suit':
        seal(p,(0,-16),59,s.t,gate(t,0,s.duration,.53))
    else:
        jets(p,feet(s),t,gate(t,0,s.duration,.42))
