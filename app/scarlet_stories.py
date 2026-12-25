"""Four pocket scenes, staged relative to the feet and the casting hand."""
from math import cos, sin
from airborne import mix
from motion import clamp
from scarlet import Witch, sample
from scarlet_fx import LIGHT, RED, ROSE, hexagon, thread, wings, wisp
from stories_screen_art import arc, ease, gate, path, place, sparkle
from suit_fx import flare


def animate(s,t):
    k = gate(t,.1,5.93,.68)
    s.dx = (-50,-42,-51,0)[s.slot]*k
    s.bob = -k*(17+5*sin(4*t))
    s.lean = 3*k*sin(3*t)
    s.pose = ('offer','cheer','act','react')[s.slot] if k else 'idle'
    if not s.witch:return
    if s.slot==0:
        name,index = 'channel',6+1.4*sin(6*t)+8*ease(t,3.5,4.75)
    elif s.slot==1:
        name,index = 'channel',14-8*gate(t,1.5,4.1,1.1)+.9*sin(3.4*t)     # the hand the butterfly sits on is never quite still
        s.bob -= 10*k*sin(5*t)
    elif s.slot==2:
        name,index = 'bolt',5+6*gate(t,1.2,4.8,.88)+1.5*sin(t*5)
    else:
        name,index = 'ward',10+4*sin(t*3)
        s.dx += 46*k*sin(t*2)
        s.bob -= 52*k
    if k:s.pose = sample(s.body.c.parts,name,index*k)


def react(s,t):
    if s.key in ('patrol','ledge'):return
    k = gate(t,0,s.duration,.58)
    if s.key=='perch_edge':
        s.bob = -(13+4*sin(t*4))*k
        s.pose = Witch.rest_frame(s.body)
        return
    if s.key=='cursor':
        name,index = 'channel',s.extra['cursor'][1]*(13+1.4*sin(t*5))
    elif s.key in ('invert_suit','dance_music','wake_up'):
        name,index = 'ward',9+5*sin(s.phase*.61)
    elif s.key=='boundary':
        name,index = 'bolt',9+2*cos(9*t)
    elif s.key in ('delivery','charging','cooling'):
        name,index = 'channel',6+9*ease(t,1.3,3.1)+1.3*sin(6*t)
    else:
        name,index = 'channel',8+2*sin(4*t)
    s.pose = sample(s.body.c.parts,name,index*k)


def book(p,pt,t,k):
    place(p,*pt,6*sin(t*3),k)
    for side in (-1,1):
        p.save()
        p.scale(side,1)
        path(p,[(0,9),(0,-13),(19,-21,35,-15),(35,10),(15,5,0,14)],'#341025',ROSE,2)
        path(p,[(1,9),(1,-13),(18,-23,31,-17),(31,6),(17,1,1,9)],'#ffcd9c',LIGHT)
        for j in range(4):
            y = -11+4*j
            path(p,[(5,y),(13,y-5,26,y-3)],None,'#8a2637',1.4)
        p.restore()
    # A leaf rolls across the spine once per beat.
    x = 31*cos(t*5)
    path(p,[(0,8),(0,-14),(x*.6,-31,x,-20),(x,2),(x*.4,-4,0,8)],LIGHT,'#be6951')
    p.restore()


def paint(p,t,k,hand,back):
    power = gate(t,.46,5.54,.62)
    if not power:return
    if k==3:
        for i in range(19):
            a = t*1.97+i*2.4
            if (cos(a)<0)!=back:continue
            x,y = 127*sin(a),-87+63*cos(i*1.73+t*2.5)
            flare(p,x,y,13,RED,power)
            sparkle(p,x,y,(3+2*sin(6*t+i))*power,LIGHT)
    if back:return
    wisp(p,hand,18,t,power)
    if k==0:
        pt = mix(hand,(60,-67+6*sin(t*3)),power)
        thread(p,hand,pt,t,power)
        book(p,pt,t,power)
        hexagon(p,(pt[0],pt[1]-49*power),19*power,t,power)
    elif k==1:
        u = gate(t,1,4.84,1.3)
        x,y = arc(hand,(79,-58),u,56)
        wings(p,(x+34*u*sin(t*4),y+23*u*cos(t*5)),20,t,power,26*sin(t*3))
    elif k==2:
        u = clamp((t-.57)/1.52)
        pt = arc((136,-148),(71,-62),u,17)
        if u==1:
            pt = arc(pt,hand,gate(t,2.09,4.92,1.36),67)
        thread(p,hand,pt,t,power*ease(t,1.33,2.1))
        flare(p,*pt,30,ROSE,power)
        sparkle(p,*pt,16*power,LIGHT)
