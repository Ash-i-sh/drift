"""Short feats of hearing, strength, cold and speed for the Man of Steel."""
from math import cos, pi, sin
from airborne import mix
from stories_screen_art import dot, ease, gate, path, place, sparkle
from suit_fx import flare, line, ring
from screen_play import ink
from superman import BLUE, GOLD, RED, sample, solar


def animate(s,t):
    k = gate(t,.12,5.93,.68)
    s.dx = (-42,-57,-45,0)[s.slot]*k
    s.bob = -k*(21+5*sin(4*t))
    s.lean = 3*k*sin(3*t)
    s.pose = ('react','offer','act','cheer')[s.slot] if k else 'idle'
    if not s.kryptonian or not k:return
    if s.slot==0:
        name,index = 'ward',8+sin(t*3)
    elif s.slot==1:
        name,index = 'channel',15*ease(t,.32,2.24)-5*ease(t,2.64,4.24)
        s.bob += 13*gate(t,2,3,.48)
    elif s.slot==2:
        name,index = 'bolt',9*ease(t,.51,2.1)+7*ease(t,3.2,4.8)
    else:
        phase = (t-.8)*2.5
        drive = cos(phase)
        name,index = ('flight' if drive>=0 else 'rise'),13*abs(drive)
        s.bob -= 32*k
        s.dx += 79*k*sin(phase)
        s.lean = 73*k*drive
    s.pose = sample(s.body.c.parts,name,index*k)


def react(s,t):
    if s.key in ('patrol','ledge'):return
    k = gate(t,0,s.duration,.53)
    if s.key=='perch_edge':
        s.bob = -(15+4*sin(t*4))*k
        s.pose = sample(s.body.c.parts,'drift',int(t*9)%16)
        return
    if s.key=='cursor':
        name,index = 'channel',s.extra['cursor'][1]*15
    elif s.key=='boundary':
        name,index = 'bolt',9+2*sin(t*5)
    elif s.key=='dance_music':
        name,index = 'ward',10+4*sin(s.phase*.8)
    else:
        name,index = 'ward',5+4*gate(t,.71,s.duration-.5,.37)
    s.pose = sample(s.body.c.parts,name,index*k)


def paint(p,t,k,hand,back):
    power = gate(t,.48,5.38,.52)
    if not power:return
    if k==3:
        if back:solar(p,(0,-88),56,t,power)
        return
    if back:return
    if k==0:
        at = 86,-91
        flare(p,*at,31,RED,power)
        sparkle(p,*at,10+4*sin(7*t),GOLD)
        for j in range(4):
            f = (t*.95+.25*j)%1
            ring(p,*at,6+f*91,ink(BLUE,power*(1-f)),2,143,74)
    elif k==1:
        u = ease(t,.53,2.32)
        x,y = mix((120,-184),(hand[0],hand[1]-11),u)
        place(p,x,y,(1-u)*310+8*sin(5*t),power)
        line(p,-26,0,26,0,GOLD,3)
        for side in (-1,1):
            for j in range(3):
                a = side*(10+j*7)
                path(p,[(a,-7),(a+side*6,-7),(a+side*6,7),(a,7)],'#2862ab',BLUE)
        dot(p,0,0,8,GOLD,'#371737')
        dot(p,0,0,4,'#edefef')
        p.restore()
    else:
        u = ease(t,1.61,3.44)
        x,y = 107-32*u,-89+16*sin(t*2)
        for j in range(9):flare(p,x+j*5,y-j*3,22-j,RED,power*(1-u))
        dot(p,x,y,18,'#86eaff' if u>.62 else '#944329',GOLD)
        for j in range(8):
            a = j*pi/4
            sparkle(p,x+14*cos(a),y+14*sin(a),6*u,BLUE)
        frost = gate(t,1.59,3.75,.44)
        if frost:
            for j in range(18):
                f = (t*1.5+j*.618)%1
                px,py = mix((-17,-95),(x,y),f)
                flare(p,px,py+f*15*cos(j),8,BLUE,power*frost)
