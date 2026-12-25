"""Short scenes relative to the miniature's feet, timed to the casting hand."""
from math import cos, pi, sin
from airborne import mix
from portal_fx import AMBER, CORE, compass, gate, strand
from stories_screen_art import arc, dot, ease, gate as envelope, path, place, sparkle
from strange import dial, resting, sample
from suit_fx import flare


def animate(s,t):
    k = envelope(t,.12,5.93,.68)
    s.dx = (-45,-53,-49,0)[s.slot]*k
    s.bob = -k*(17+5*sin(4*t))
    s.lean = 3*k*sin(3*t)
    s.pose = ('offer','cheer','act','react')[s.slot] if k else 'idle'
    if not s.sorcerer or not k:return
    if s.slot==0:
        name,index = 'channel',8-7*cos(2.3*t)
    elif s.slot==1:
        name,index = 'channel',15*ease(t,0,2.42)-3*sin(t*3)
    elif s.slot==2:
        name,index = 'bolt',8+3*cos(t*4)
    else:
        name,index = 'ward',11+3*sin(t*3)
        s.bob -= 43*k
        s.dx += 30*k*sin(t*2)
    s.pose = sample(s.body.c.parts,name,index*k)


def react(s,t):
    if s.key in ('patrol','ledge'):return
    k = envelope(t,0,s.duration,.53)
    if s.key=='perch_edge':
        s.bob = -(15+4*sin(t*4))*k
        s.pose = resting(s.body.c.parts,s.stage.clock)
        return
    if s.key=='cursor':
        name,index = 'channel',s.extra['cursor'][1]*(14+sin(5*t))
    elif s.key in ('invert_suit','dance_music','wake_up'):
        name,index = 'ward',10+5*sin(s.phase*.73)
    elif s.key=='boundary':
        name,index = 'bolt',10+2*cos(7*t)
    else:
        name,index = 'channel',8-6*cos(t*3.5)
    s.pose = sample(s.body.c.parts,name,index*k)


def paint(p,t,k,hand,back):
    power = envelope(t,.5,5.36,.58)
    if not power:return
    if k==3:
        for i in range(5):
            a = 2*t+i*2*pi/5
            if (cos(a)<0)==back:
                compass(p,(112*sin(a),-83+52*cos(a)),power*(21+6*cos(a)),t+i,power)
    if back:return
    compass(p,hand,17,t,power)
    at = mix(hand,(70,-74+7*sin(3*t)),power)
    if k==0:
        dial(p,at,46,3*sin(2.6*t),power)
        strand(p,hand,at,t,power)
    elif k==1:
        gate(p,(88,-75),45,t,power,width=.7)
        u = envelope(t,1.21,4.85,.84)
        if not u:return
        x,y = arc((88,-75),hand,u,42)
        place(p,x,y,-14*sin(5*t),u)
        path(p,[(-12,1),(-17,-18),(-4,-13),(5,-13),(17,-18),(12,1),
                (7,11,-7,11),(-12,1)],'#292339',AMBER,1.5)
        for i in (-1,1):dot(p,i*5,-4,2,CORE)
        p.restore()
    elif k==2:
        for j in range(6):
            a = j*pi/3+1.71*t
            x,y = at[0]+36*cos(a),at[1]+36*sin(a)
            place(p,x,y,180*a/pi,power)
            path(p,[(-10,-13),(10,0),(-10,13),(-17,0)],'#245081','#95f7ff',1.6)
            p.restore()
        strand(p,hand,at,t,power)
        flare(p,*at,25,AMBER,power)
        sparkle(p,*at,9*power,CORE)
