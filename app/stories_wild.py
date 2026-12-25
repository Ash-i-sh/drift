"""Tiny jobs, visitors, games and rare events for the ten original Drift bodies.

Positions of fixed scenery are relative to the starting footprint. Handheld
objects use the actor's current joint sockets. All cues are in simulation seconds.
"""
from math import sin, cos, pi, tau
from PySide6.QtCore import QPointF
from PySide6.QtGui import QPainter, QPainterPath
from motion import clamp, lerp
from suit_fx import line, ring, tile, flare, burst
from stories_wild_art import (
    INK, AQUA, CREAM, GOLD, ROSE, MINT, VIOLET, SNOW, BLUE, RUST,
    ease, span, arc, move, at, oval, gem, shape, thread, eyes, glint, star,
    note, flower, leaf, wake, pad, shell, letter, button,
    potion, bunting, flake, cupcake, token, guest,
)


PROFILES = {
    'moko': ('Pond ranger', '#71dbaf', ('Pond portraits', 'Copycat frog', 'Lily pad relay', 'Koi ride')),
    'pinch': ('Beach architect', '#ffa276', ('Sand fort', 'Bucket burglar', 'Find the pearl', 'Harbour lights')),
    'wisp': ('Midnight postie', '#a8dafa', ('Moon mail', 'Scared of a mouse', 'Magic doors', 'Dream ray')),
    'thimble': ('Silk tailor', '#bf9cfc', ('Patchwork', 'Kitten tangle', 'Button sling', 'Dew chandelier')),
    'echo': ('Cave musician', '#ac98ff', ('Crystal sonar', 'Sleepy owl', 'Bell concert', 'Lunar eclipse')),
    'gloop': ('Bubble chemist', '#63e4cc', ('Fizz lab', 'Rubber duck', 'Jelly pinball', 'Prism bubbles')),
    'fern': ('Little gardener', '#8ada71', ('Thirsty cactus', 'Pollen sneeze', 'Windmill race', 'Sky vine')),
    'lupe': ('Festival maker', '#ff788f', ('Paper garlands', 'Maraca chase', 'Piñata party', 'Lantern procession')),
    'snowman': ('Ice sculptor', '#9beafe', ('Ice carving', 'Sled hitchhiker', 'Curling rink', 'Northern lights')),
    'sundae': ('Pastry chef', '#ffa3c2', ('Cupcake swirl', 'Hungry hamster', 'Waffle tower', 'Dessert wheel')),
}


def icon(p,actor_id,t):
    with at(p,0,0):
        p.setRenderHint(QPainter.Antialiasing)
        token(p,actor_id,t)


def animate(s,t):
    _CUES[s.actor](s,t)
    # The last beat settles into the neutral transition back to the rope.
    k = span(t,0,.23,5.58,6)
    s.lean *= k
    s.swing *= k
    s.look *= k
    s.nod *= k
    s.squash = clamp(s.squash*k,-.2,.2)
    if k<.15:
        s.pose = 'idle'


def _layer(p,s,t,fn):
    if 0<t<6:
        with at(p,0,0,alpha=span(t,0,.33,5.47,5.98)):
            p.setRenderHint(QPainter.Antialiasing)
            fn(p,s,t,s.floor-s.bob)


def paint(p,s,t):
    if (s.actor,s.slot) not in _SCENERY:
        _layer(p,s,t,_ART[s.actor])


def behind(p,s,t):
    if (s.actor,s.slot) in _SCENERY:
        _layer(p,s,t,_ART[s.actor])
    if s.slot==3 and s.actor in _BACK:
        _layer(p,s,t,_BACK[s.actor])


def _act(s,pose,lean=0,swing=0,nod=0,look=1):
    s.pose,s.lean,s.swing,s.nod,s.look = pose,lean,swing,nod,look


def _jump(s,t,start,end,h):
    s.bob -= h*arc(t,start,end)
    s.squash += .19*arc(t,start-.22,start+.04)+.18*arc(t,end-.03,end+.26)
    s.squash -= .1*arc(t,start,end)


def _toss(t,start,end):
    return clamp((t-start)/(end-start))


def _visitor(p,s,t,x,y,k=1,angle=0,happy=False):
    guest(p,s.actor,x,y,t,k,angle,happy)


def _twinkles(p,x,y,t,w,h,c=CREAM):
    for i in range(12):
        glint(p,x+w*sin(i*8.08),y+h*cos(i*5.27),max(0,3.7*sin(t*5+i*7)),c)


def _moko(s,t):
    if s.slot==0:
        snap = arc(t,1.61,1.98)+arc(t,3.31,3.68)
        s.dx = 12*span(t,.2,1.04,4.83,5.65)
        _act(s,'offer' if t<4.24 else 'give',8-10*snap,10*sin(t*4)-32*snap,5*sin(t*2))
    elif s.slot==1:
        s.look = 1
        for i in range(3):
            _jump(s,t,.67+1.43*i,1.23+1.43*i,15+11*i)
        _act(s,'cheer' if s.bob<-4 else 'listen',-6-8*sin(4.4*t),-1.6*s.bob,2*sin(8*t))
    elif s.slot==2:
        for i in range(4):
            a = .55+1.2*i
            s.dx += (48 if i<2 else -48)*ease(t,a,a+.77)
            _jump(s,t,a,a+.77,41 if i%2 else 30)
        _act(s,'cheer' if s.bob<-3 else 'pull',8*sin(t*5),-s.bob,look=1 if t<2.66 else -1)
    else:
        ride = span(t,.8,1.4,4.6,5.23)
        s.dx = 72*ride*sin(1.25*(t-1.4))
        s.bob = -(21+6*sin(t*5))*ride
        _jump(s,t,.55,1.41,24)
        _jump(s,t,4.57,5.3,24)
        _act(s,'wave',12*ride*cos(t*2),27*sin(t*7),4)


def _pond(p,s,t,g):
    if s.slot==0:
        hand = s.hand()
        fx = 84-s.dx+15*sin(t*2)
        fy = g-17+10*cos(t*4)
        flower(p,85-s.dx,g-7,8,ROSE,t*24)
        _visitor(p,s,t,fx,fy,.91,-6*sin(t*5),t>3.37)
        with at(p,*hand,span(t,.12,.7,3.85,4.34),-5):
            tile(p,-9,-11,24,16,3,'#364868',INK)
            tile(p,-4,-14,10,4,1,SNOW,INK)
            gem(p,4,-3,7,SNOW)
            gem(p,4,-3,5,BLUE)
            line(p,-6,-8,-4,-8,GOLD,2)
            for start in (1.72,3.42):
                k = span(t,start-.04,start,start+.05,start+.33)
                flare(p,7,-5,37,SNOW,k)
                glint(p,7,-5,k*19)
        with at(p,*hand,span(t,4.08,4.63,5.54,5.95),9):
            tile(p,-3,-24,26,30,1,SNOW,INK)
            tile(p,0,-21,20,19,1,'#92dae5')
            _visitor(p,s,3,10,-11,.78,0,True)
    elif s.slot==1:
        x = 70+66*ease(t,1,.1)+59*ease(t,5,5.8)
        h = sum((15+15*i)*arc(t,1.37+1.43*i,1.95+1.43*i) for i in range(3))
        pad(p,x,g-4,t)
        _visitor(p,s,t,x,g-15-h,1.16,14*sin(t*6),h>15)
        burst(p,x,g-16,t-4.82,MINT,17,8)
    elif s.slot==2:
        for i in range(3):
            x = 48*i-s.dx
            dip = 3*sum(arc(t,a,a+.27) for a in (1.3,2.5,3.7,4.9)) if abs(x)<8 else 0
            wake(p,x,g-2,23+sin(4*t+i)*2)
            pad(p,x,g-4+dip,t+i)
            if i==2:
                flower(p,x+14,g-11,6,ROSE)
    else:
        # The fish approaches from the left. Its back supports Moko's feet.
        k = span(t,.52,1.4,4.58,5.38)
        x = 121*(ease(t,4.58,5.66)-ease(t,1.42,.23))
        y = g-7+k*(s.bob+16)
        wake(p,x,g-4,37+6*sin(9*t))
        with at(p,x,y,.86):
            with at(p,-25,0,1,17*sin(10*t)):
                shape(p,'#fa744a',(1,0),(-18,-11),(-14,-1),(-19,9))
            gem(p,0,0,28,'#fff5d3',10)
            for i in (-14,-4,12):
                oval(p,i,-2,6,6,'#fb6849',None)
            eyes(p,20,-2,7)
            shape(p,'#ff9954',(-3,3),(1,11),(9,5))
        for i in range(8):
            k = (t*2.2+i*.137)%1
            oval(p,x-24-30*k,g-44*k*(1-k)-5,1.45,2,AQUA,None)


def _pinch(s,t):
    s.extra['snap'] = t<4.9
    if s.slot==0:
        dig = sin(t*tau-.3)
        s.dx = 21*span(t,.3,.95,4.61,5.43)
        _act(s,'walk' if t<.94 or t>4.63 else 'act',6+7*dig,32*dig,5*dig)
        s.squash = .12*dig
    elif s.slot==1:
        rush = span(t,2,3.64,4.4,5.56)
        s.dx = 53*rush
        _act(s,'react' if 1.37<t<2 else 'walk',-8+15*rush,20*sin(t*17),4)
        s.phase = t*18
        _jump(s,t,1.54,2,27)
    elif s.slot==2:
        s.dx = 19*span(t,3.62,4.4,5.13,5.8)
        _act(s,'give' if t>3.8 else 'listen',9*sin(4*t),18*sin(t*9),2*sin(t*5))
        _jump(s,t,4.7,5.15,17)
    else:
        _act(s,'wave',-9,29*sin(t*6),-7)
        s.look = cos(t*2)


def _bucket(p,x,y,a=0):
    with at(p,x,y,1,a):
        thread(p,(-8,0),(0,-20),(8,0),SNOW,1.4)
        shape(p,ROSE,(-10,-2),(-7,12),(7,12),(10,-2))
        tile(p,-11,-3,22,4,1,CREAM,INK)
        star(p,0,6,4,CREAM)


def _shore(p,s,t,g):
    if s.slot==0:
        x = 86-s.dx
        for j in range(3):
            tx = x+(j-1)*22
            k = ease(t,1+j,1.52+j)
            h = k*(44 if j==1 else 30)
            if h:
                tile(p,tx-12,g-h,24,h,2,'#eaa756',RUST)
                for z in range(3):
                    tile(p,tx-12+9*z,g-h-3*k,6,7*k,.8,'#ffe095',RUST)
                tile(p,tx-3,g-h+9*k,6,9*k,3,'#a75438')
            q = _toss(t,.6+j,1.25+j)
            if 0<q<1:
                for n in range(7):
                    a,b = move(s.hand(),(tx+5*sin(n),g-4),q,44+n)
                    oval(p,a,b,2,2,GOLD,None)
        a,b = s.hand()
        line(p,a-5,b+2,a+8,b-13,INK,3)
        shell(p,a+7,b-12,.76,27)
        with at(p,x,g-46,ease(t,3.63,4.22)):
            line(p,0,0,0,-23,RUST,1.9)
            shape(p,ROSE,(0,-23),(17,-18+3*sin(7*t)),(0,-12))
        burst(p,x,g-66,t-4.21,GOLD)
    elif s.slot==1:
        x = 48-s.dx+54*ease(t,1.82,3.48)+55*ease(t,4.6,5.84)
        lift = span(t,.91,1.54,4.35,5.2)
        jiggle = 2*lift*sin(18*t)
        _visitor(p,s,t,x,g-10+jiggle,lift,8*sin(10*t))
        _bucket(p,x,g-4-19*lift+jiggle,180+13*lift*sin(9*t))
        if 1.37<t<2.09:
            for i in range(3):
                line(p,13+5*i,g-52,12+9*i,g-59-i*2,CREAM,2)
    elif s.slot==2:
        # Three shuffles carry the pearl all the way across and back again.
        order = ((0,1,2),(1,0,2),(2,0,1),(0,2,1))
        turn = min(2,int(clamp((t-1.17)/3)*3))
        step = ease(t,1.17+turn,2.12+turn)
        for i in range(3):
            a,b = order[turn][i],order[turn+1][i]
            x = 52-s.dx+34*lerp(a,b,step)
            y = g-11-26*sin(pi*step)*(a<b)
            open_shell = i==0 and (1-span(t,.61,1.04,4.13,4.6))
            if open_shell:
                gem(p,x,y+1,5.3,SNOW)
                glint(p,x+4,y-5,4*open_shell)
            shell(p,x,y-21*open_shell,1.13,15*open_shell)
    else:
        x = 80
        h = ease(t,.23,1.49)
        with at(p,x,g,h):
            shape(p,SNOW,(-16,-1),(-9,-62),(9,-62),(16,-1))
            for y in (-22,-48):
                shape(p,ROSE,(-12,y),(12,y),(14,y+11),(-14,y+11))
            tile(p,-11,-77,22,17,2,GOLD,INK)
            shape(p,RUST,(-15,-77),(0,-91),(15,-77))
            x2 = 96*sin(2.65*t)
            shape(p,'#52ffe99c',(0,-72),(x2,-83),(x2,-42),(0,-65),edge=None)
            flare(p,0,-68,18,CREAM,.86)
            for j in (-1,1):
                line(p,j*7,-77,j*7,-60,INK,2)
        x = 149-lerp(0,113,ease(t,1.1,5.64))
        with at(p,x,g-6+2*cos(t*5),1,7*sin(4*t)):
            shape(p,'#a65046',(-17,-4),(16,-4),(10,3),(-10,3))
            line(p,0,-5,0,-28,CREAM,1.5)
            shape(p,CREAM,(-2,-28),(-15,-7),(-2,-7))
            shape(p,AQUA,(2,-22),(14,-7),(2,-7))
        for j in range(4):
            wake(p,50+29*j,g-3,16+4*sin(t*4+j))


def _wisp(s,t):
    if s.slot==0:
        u = span(t,.53,1.86,3.34,5.12)
        s.dx = 52*u
        s.bob = -(13+4*sin(t*5))*u
        _act(s,'give' if u>.72 else 'wave',-4+7*u,19*sin(t*6),-4)
    elif s.slot==1:
        fright = span(t,1.25,1.56,3.2,4.95)
        s.bob = -46*fright
        s.dx = -18*fright
        s.extra['shy'] = fright
        _act(s,'react' if fright>.25 else 'listen',-13*fright+5*sin(14*t)*fright,32*fright,4)
    elif s.slot==2:
        # Bob up through a different door at each clap.
        s.dx = 78*span(t,1,1.72,2.92,3.57)
        hide = span(t,.51,.99,1.69,2.22)+span(t,2.53,2.93,3.6,3.97)
        s.extra['shy'] = hide
        s.size = 1-.99*hide
        s.squash = hide*.19
        _act(s,'wave',12*sin(t*5),40*cos(t*6),look=cos(t*4))
    else:
        sail = span(t,.78,1.68,4.42,5.44)
        s.dx = 70*sail*sin(t*1.51)
        s.bob = -(39+11*cos(4*t))*sail
        s.extra['shy'] = .27*sail
        _act(s,'cheer',13*sin(3*t),20*sin(t*5))


def _mail(p,s,t,g):
    if s.slot==0:
        x = 90-s.dx
        line(p,x,g,x,g-42,'#7d5e65',6)
        tile(p,x-14,g-55,31,23,9,BLUE,INK)
        tile(p,x-16,g-55,17,23,8,'#9fc5ff',INK)
        tile(p,x-14,g-47,13,4,1,INK)
        with at(p,x+9,g-43,1,92*ease(t,2.88,2.23)):
            line(p,0,0,0,-22,ROSE,2.4)
            tile(p,-1,-22,10,6,1,ROSE,INK)
        a = ease(t,1.53,2.62)
        if a<1:
            letter(p,*move(s.hand(),(x-8,g-45),a,8),-12*(1-a),1-.76*a)
        for i in range(5):
            u = _toss(t,2.71+i*.25,4.81+i*.25)
            if 0<u<1:
                x1,y1 = x-88*u+12*sin(t*6+i),g-48-80*u
                star(p,x1,y1,4+3*sin(pi*u),GOLD)
                for j in (-1,1):
                    line(p,x1+4*j,y1,x1+11*j,y1-7*sin(t*21),SNOW,2.2)
    elif s.slot==1:
        x = 114-96*ease(t,.3,1.46)+52*ease(t,3.2,4.67)-s.dx
        _visitor(p,s,t,x,g-11-7*arc(t,1.11,1.58),1.1,5*cos(t*15),t>4)
        for j in range(3):
            u = _toss(t,1.4+.13*j,1.95+.13*j)
            if 0<u<1:
                gem(p,-18-18*u,-19-14*u+31*u*u,3*(1-u),AQUA,5*(1-u))
        if t>3.64:
            letter(p,*move(s.hand(),(x-10,g-8),ease(t,3.75,4.69),21),-7,.63)
        burst(p,x,g-13,t-4.74,ROSE,22,20,shape='heart')
    elif s.slot==2:
        # A pair of folding velvet curtains veil the left-right dash.
        for i in (0,1):
            x = 78*i-s.dx
            a = span(t,.47,.95,3.61,4.1) if i==0 else 1-span(t,1.71,2.28,2.47,2.95)
            for j in (-1,1):
                width = 4+25*a
                cx = x+j*(28-width/2)
                tile(p,cx-width/2,g-63,width,63,3,'#66569e',INK)
                for k in (-.28,0,.28):
                    line(p,cx+k*width,g-57,cx+k*width,g-5,VIOLET,1)
                if a>.6:
                    star(p,cx,g-32,6,CREAM)
            line(p,x-31,g-64,x+31,g-64,GOLD,3)
            for j in (-1,1):
                gem(p,x+j*32,g-64,3.6,GOLD)
        # A streak of cold light hints which curtain will open next.
        for i in range(7):
            q = t-i*.034
            for start,end,x0,x1 in ((.88,1.7,0,78),(2.87,3.59,78,0)):
                if start<q<end:
                    x,y = move((x0-s.dx,g-34),(x1-s.dx,g-34),_toss(q,start,end),54)
                    flare(p,x,y,11-i,AQUA,.72)
                    glint(p,x,y,6-i*.64)
    else:
        u = span(t,.46,1.53,4.46,5.53)
        x,y = 104*(ease(t,4.46,5.72)-ease(t,1.62,.34)),s.floor+2
        with at(p,x,y,u):
            thread(p,(-17,3),(-51,-5+8*sin(5*t)),(-85,11*cos(4*t)),AQUA,2)
            for j in (-1,1):
                bend = 23*sin(t*5)
                shape(p,'#918afd',(0,1),(j*35,-7,j*52,bend),(j*19,13,0,7))
                line(p,7*j,4,34*j,bend*.43,AQUA,1.3)
            gem(p,0,3,17,'#6cbcd7',8)
            eyes(p,4,3,10)
            _twinkles(p,0,-16,t,66,27,AQUA)


def _thimble(s,t):
    if s.slot==0:
        sew = span(t,.51,1,4.15,4.85)
        s.dx = (44+25*sin(t*3))*sew
        s.bob = -25*sew
        s.phase = t*14
        _act(s,'walk',10*sin(12*t),nod=8*sin(t*14))
    elif s.slot==1:
        taut = span(t,1.23,2.1,3.32,4.17)
        s.dx = 32*taut
        _act(s,'pull',-15*taut+6*sin(t*11),nod=3)
        s.phase = t*17
        _jump(s,t,3.39,3.91,21)
    elif s.slot==2:
        pull = sum(span(t,a,a+.51,a+.64,a+.83) for a in (.16,1.87,3.58))
        s.dx = -17*pull
        s.squash = .14*pull
        _act(s,'pull',-17*pull,12*pull)
    else:
        s.bob = -58*span(t,.29,2.08,4.35,5.9)
        s.dx = 53*span(t,.43,2.28,4.16,5.85)*sin(t*4)
        s.phase = t*17
        _act(s,'walk',19*cos(4*t),0,7*sin(t*3))


def _silk(p,s,t,g):
    if s.slot==0:
        a = 44-s.dx
        tile(p,a-37,g-29,74,28,4,'#60538e',INK)
        tile(p,a-29,g-25,58,20,3,ROSE,INK)
        for i in range(18):
            x = a-25+(i%9)*6
            y = g-(22 if i<9 else 8)
            if t>.7+i*.17:
                line(p,x,y,x+3,y+1,CREAM,1.6)
        thread(p,(15,4),(20+6*sin(8*t),26),(a,g-15),CREAM)
        button(p,a,g-15,GOLD,18,span(t,3.73,4.26,5.95,6.7))
    elif s.slot==1:
        k = ease(t,.25,2.94)
        x = 53+61*k-28*ease(t,3.6,4.15)-s.dx
        y = g-11-18*arc(t,3.15,3.79)
        slack = 1-span(t,1.4,2.2,3.27,3.59)
        thread(p,(12,0),(x/2,g+18*slack),(x-11,y+1),ROSE,1.65)
        _visitor(p,s,t,x,y,1.18,8*sin(t*8),t>4)
        gem(p,x-15,y+4,8,ROSE)
        for i in range(3):
            with at(p,x-15,y+4,1,34*i+t*177):
                thread(p,(-6,-5),(4,0),(-4,6),CREAM,.85)
        for j in range(5):
            q = ease(t,3.36+j*.13,3.8+j*.13)
            if q:
                thread(p,(x-12*q,y-6+j*3),(x,y+j*3+4),(x+12*q,y-5+3*j),ROSE,1.75)
    elif s.slot==2:
        x = 116-s.dx
        line(p,x,g,x,g-44,RUST,4)
        for i,c in enumerate((ROSE,CREAM,ROSE)):
            oval(p,x,g-42,17-5*i,17-5*i,c)
        post = 34-s.dx
        line(p,post,g,post,g-23,RUST,4)
        for j in (-1,1):
            line(p,post,g-17,post+9*j,g-37,RUST,3)
        for i,c in enumerate((AQUA,VIOLET,GOLD)):
            start = .16+1.71*i
            if start<=t<start+1.69:
                q = _toss(t,start+.63,start+1.31)
                tx,ty = move((16,-8),(x+3*(1-i),g-42),q,23)
                for j in (-1,1):
                    line(p,post+9*j,g-37,*move((tx,ty),(post,g-37),ease(q,0,.22)),CREAM,1.5)
                button(p,tx,ty,c,q*310,.71)
                burst(p,x,g-42,t-start-1.26,c,16)
    else:
        cx,cy = -s.dx,g-125
        thread(p,(cx,cy),(cx,-34),(0,-10),SNOW,1.5)
        bloom = ease(t,.82,2.73)
        with at(p,cx,cy,bloom):
            for i in range(7):
                x = (i-3)*18
                y = 24+5*abs(i-3)+3*sin(t*4+i)
                line(p,0,0,x,y,CREAM,1.1)
                drop = 9+9*cos(i*2+1)
                line(p,x,y,x,y+drop,SNOW)
                gem(p,x,y+drop,4.4,AQUA,6.7)
                flare(p,x,y+drop,15,AQUA,.6+.3*sin(5*t+i))
                if i:
                    thread(p,last,(x-8,y+10),(x,y),SNOW)
                last = x,y
            _twinkles(p,0,49,t,69,26)


def _echo(s,t):
    fly = span(t,.11,.8,5.14,5.87)
    s.phase = 15*t+1.15*sin(2*t)
    s.extra['open'] = .2+fly*.8
    s.bob = -(24+6*cos(7*t))*fly
    if s.slot==0:
        ping = sum(arc(t,i,i+.31) for i in (.64,2.05,3.46))
        _act(s,'listen',-14*ping,10,-7*ping)
        s.dx = -9*ping
    elif s.slot==1:
        quiet = span(t,2.7,3.55,4.52,5.48)
        s.extra['open'] *= 1-.77*quiet
        s.bob *= 1-.86*quiet
        _act(s,'react' if quiet else 'act',-14*quiet,5,8*quiet)
    elif s.slot==2:
        s.dx = 66*fly*sin(t*3)
        s.bob -= 22*fly*abs(cos(t*3))
        _act(s,'wave',12*cos(t*3),0,-9,cos(3*t))
    else:
        s.dx = 75*fly*sin(t*1.89)
        s.bob = -(53+21*cos(t*1.89))*fly
        s.turn = 360*ease(t,2.13,3.38)
        _act(s,'cheer',18*sin(t*2))


def _cave(p,s,t,g):
    if s.slot==0:
        for i,c in enumerate((VIOLET,BLUE,AQUA)):
            x = 62+26*i-s.dx
            h = 23+i*19
            impact = 1.35+i*1.41
            flash = span(t,impact-.1,impact+.05,impact+.26,impact+.88)
            with at(p,x,g,1,flash*6*sin(t*18)):
                shape(p,c,(-9,0),(-11,-h+8),(0,-h-7),(11,-h+8),(9,0))
                shape(p,'#85ffffff',(-11,-h+8),(0,-h-7),(-2,-h+9),(-5,-2),edge=None)
                line(p,-2,-h+9,11,-h+8,CREAM)
                flare(p,0,-h,31,c,flash)
            q = _toss(t,impact-.77,impact)
            if 0<q<1:
                for j in range(3):
                    r = 7+(x-8)*q-j*6
                    if r>4:
                        ring(p,1,0,r,AQUA,1.4,-16,36)
            if flash:
                note(p,x,g-h-13-23*(t-impact),CREAM,14)
    elif s.slot==1:
        x,y = 82,g-30
        line(p,x-21,y+12,x+23,y+12,RUST,4)
        leaf(p,x+11,y+11,52,.9)
        _visitor(p,s,t,x,y-19*arc(t,1.55,2.02),1.21,7*sin(4*t),t<1.55 or t>3.6)
        if t<1.92:
            u = (t*1.3)%1
            note(p,25+45*u,-7+8*sin(pi*u),GOLD,11*sin(9*t))
        else:
            with at(p,x,y,span(t,2.17,2.81,5.56,5.99)):
                thread(p,(-13,-2),(0,-29),(13,-2),INK,3)
                for j in (-1,1):
                    gem(p,13*j,0,4.5,ROSE,7)
            for i in range(3):
                u = _toss(t,3.42+.4*i,4.72+.4*i)
                if 0<u<1:
                    with at(p,x+14+8*u,y-21-27*u,1-u*.52):
                        for a,b in (((0,0),(6,0)),((6,0),(0,7)),((0,7),(6,7))):
                            line(p,*a,*b,SNOW,1.4)
    elif s.slot==2:
        for i,c in enumerate((GOLD,AQUA,ROSE)):
            x = (i-1)*66-s.dx
            wobble = max(0,1-abs(x)/52)
            y = g-(68 if i!=1 else 91)
            with at(p,x,y,1,wobble*17*sin(12*t)):
                line(p,0,-21,0,-9,CREAM)
                gem(p,0,5,3,GOLD)
                shape(p,c,(-11,4),(-7,0,-10,-11,0,-11),(10,-11,7,0,11,4))
                line(p,-9,3,9,3,CREAM,1.7)
                if wobble:
                    note(p,14,-5-20*wobble,c,18)
    else:
        # The flock banks in an ellipse, crossing in front of the moon.
        for i in range(9):
            a = t*2.15+i*.37
            with at(p,92*cos(a)-s.dx,g-67+39*sin(a),.72+.23*sin(a),20*sin(a)):
                for j in (-1,1):
                    h = 8*sin(12*t+i)
                    shape(p,INK,(0,0),(5*j,h-6,12*j,h),(8*j,h+3,8*j,5),
                          (4*j,2,0,4),edge='#aea4f7')


def _moon(p,s,t,g):
    x,y = -s.dx,g-74
    flare(p,x,y,77,'#e9adfd',.62)
    gem(p,x,y,42,'#fff2a9')
    clip = QPainterPath()
    clip.addEllipse(QPointF(x,y),42,42)
    with at(p,0,0):
        p.setClipPath(clip)
        oval(p,x+98*cos(pi*ease(t,.34,5.62)),y,40,40,'#202139')
    _twinkles(p,x,y,t,112,56)


def _gloop(s,t):
    if s.slot==0:
        pop = arc(t,2.61,3.46)
        _act(s,'act',13*sin(t*4)-22*pop,10,-7*pop)
        _jump(s,t,2.61,3.46,38)
        s.extra['lag'] = 7*sin(18*t)*pop
    elif s.slot==1:
        ride = span(t,.88,1.48,4.38,5.31)
        s.dx = 54*sin(2.4*t)*ride
        s.squash = .17*ride*sin(9*t)
        s.lean = 15*ride*cos(t*4.8)
        s.extra['lag'] = -7*ride*cos(2.4*t)
        _act(s,'react',s.lean,0,-7*ride,cos(t*2.4))
    elif s.slot==2:
        k = clamp((t-.39)/.77,0,6)
        i = min(5,int(k))
        u = k-i
        s.dx = lerp(_PINS[i][0],_PINS[i+1][0],u)
        s.bob = lerp(_PINS[i][1],_PINS[i+1][1],u)-81*u*(1-u)
        s.squash = .19*cos(u*tau)
        s.extra['lag'] = 6*(-1)**i*cos(u*pi)
        _act(s,'react',16*sin(k*pi),nod=5*cos(9*t),look=sin(k*pi))
    else:
        float_up = span(t,.52,1.92,4.53,5.69)
        s.bob = -(48+5*sin(4*t))*float_up
        s.dx = 22*float_up*cos(t*2)
        s.turn = 360*ease(t,1.86,4.29)
        _act(s,'cheer',12*sin(3*t),look=sin(2*t))


_PINS = ((0,0),(54,-12),(-34,-48),(-85,-12),(17,-43),(91,-38),(0,0))


def _bubble(p,x,y,r,t):
    if r<.4:
        return
    oval(p,x,y,r,r,'#2dc4f9ff',AQUA)
    for i,c in enumerate((ROSE,GOLD,MINT,VIOLET)):
        ring(p,x,y,.95*r,c,1.25,(57*t+90*i)%360,69)
    ring(p,x,y,.72*r,SNOW,1.75,102,34)


def _lab(p,s,t,g):
    if s.slot==0:
        a = span(t,.47,1.25,2.11,2.65)
        potion(p,33,g-13-26*a,1.36,115*a)
        potion(p,59,g-19,2)
        for i in range(6):
            q = _toss(t,1.25+i*.19,1.56+i*.19)
            if 0<q<1:
                gem(p,*move((46,g-32),(59,g-32),q,9),2.5,MINT)
        burst(p,59,g-33,t-2.56,MINT,46,22)
        for i in range(19):
            q = _toss(t,2.57+.09*i,3.95+.09*i)
            if 0<q<1:
                _bubble(p,59+42*q*sin(18*i),g-31-81*q,9*sin(pi*q),t+i)
    elif s.slot==1:
        x,y = move((112-s.dx,g-12),(-s.lean*.29,-24+s.squash*9),ease(t,.37,1.29),34)
        x,y = move((x,y),(98-s.dx,g-11),ease(t,4.42,5.49),27)
        _visitor(p,s,t,x,y,1.14,s.lean*.88,1.6<t<4.3)
        for i in range(6):
            u = (t*1.7+i/6)%1
            _bubble(p,-24*cos(2.4*t)*u,-5-14*u,3*sin(pi*u),t)
    elif s.slot==2:
        for i,(x,y) in enumerate(_PINS[1:-1]):
            q = t-1.16-.77*i
            x,y = x-s.dx,g+y+9
            squash = arc(q,-.14,.19)
            k = span(q,-1.02,-.46,.11,.62)
            if k:
                with at(p,x,y,k):
                    tile(p,-18,1,36,5,2,INK)
                    tile(p,-16,-7+4*squash,32,9-4*squash,3,(ROSE,GOLD,AQUA)[i%3],INK)
            burst(p,x,y-9,q,GOLD,17,7)
    else:
        k = span(t,.19,.98,4.26,4.63)
        _bubble(p,0,0,30*k,t)
        burst(p,0,-3,t-4.46,AQUA,53,19)
        for i in range(9):
            a = .9*t+i*tau/9
            x = cos(a)*72
            y = -6+35*sin(a)
            r = (11+4*cos(i*3))*k
            _bubble(p,x,y,r,t+i)
            if r>6:
                glint(p,x,y,5,(MINT,ROSE,CREAM)[i%3])


def _fern(s,t):
    if s.slot==0:
        pour = span(t,.8,1.66,3.13,3.8)
        s.dx = 22*span(t,.16,1.11,4.16,5.37)
        _act(s,'give' if t<3.63 else 'cheer',6*pour,12*pour+10*sin(t*5),8*pour)
    elif s.slot==1:
        inhale = span(t,1.71,2.53,2.56,2.74)
        puff = arc(t,2.55,2.98)
        s.squash = .16*inhale
        _jump(s,t,2.54,3.12,21)
        _act(s,'react',-15*inhale+24*puff,28*sin(t*12),-7*inhale+8*puff)
    elif s.slot==2:
        wind = span(t,.56,1.37,3.88,4.61)
        s.phase = 12*t
        _act(s,'act',-13*wind,42*wind*sin(t*14),5)
        s.squash = -.12*wind*sin(t*14)
        _jump(s,t,4.55,5.15,29)
    else:
        climb = span(t,.81,2.56,4.31,5.78)
        s.bob = -53*climb
        s.dx = 12*sin(s.bob*.09)*climb
        _act(s,'wave',8*sin(t*3),23*sin(t*8),-5)


def _garden(p,s,t,g):
    if s.slot==0:
        x = 88-s.dx
        grow = ease(t,1.62,3.46)
        with at(p,x,g-10,.48+.68*grow):
            tile(p,-7,-28,14,30,6,'#52b067',INK)
            for j in (-1,1):
                thread(p,(3*j,-10),(13*j,-6),(13*j,-19+3*j),MINT,5)
            eyes(p,0,-16,6,grow<.8)
            flower(p,3,-28,8*ease(t,3.35,3.96),ROSE,9*sin(6*t))
        shape(p,RUST,(x-13,g-13),(x+13,g-13),(x+10,g),(x-10,g))
        line(p,x-14,g-13,x+14,g-13,'#ffbd8c',4)
        a,b = s.hand()
        with at(p,a+8,b,1,36*span(t,.87,1.36,3.14,3.65)):
            ring(p,-7,-4,6,BLUE,2.7)
            line(p,6,1,21,-12,AQUA,5)
            tile(p,-8,-8,17,16,3,BLUE,INK)
            tile(p,-9,-8,19,3,1,AQUA,INK)
        for i in range(17):
            u = _toss(t,1.34+i*.107,1.81+i*.107)
            if 0<u<1:
                gem(p,*move((a+29,b+2),(x-6,g-17),u,8),1.6,AQUA,2.3)
        burst(p,x,g-42,t-3.69,ROSE,22,14)
    elif s.slot==1:
        x = 108-98*ease(t,.21,1.96)+98*ease(t,2.54,3.04)-38*ease(t,3.7,5.12)
        y = -29+8*sin(5*t)-32*arc(t,2.55,3.49)
        k = s.body.u/3.2                 # she wears it on her head, whatever her size
        flower(p,9*k,-17*k,6.6*k,ROSE,14*sin(7*t))
        _visitor(p,s,t,x,y,1,-360*ease(t,2.59,3.25),t>4)
        for i in range(18):
            q = _toss(t,2.57+.01*i,3.01+.052*i)
            if 0<q<1:
                oval(p,12+q*(88+20*sin(i)),q*24*sin(6.6*i)-9,1.9,1.6,GOLD,None)
        burst(p,x,y,t-4.95,ROSE,21,16,shape='heart')
    elif s.slot==2:
        for i in range(3):
            x = 53+33*i
            line(p,x,g,x,g-41,RUST,3)
            with at(p,x,g-42,1,29+90*i+1120*ease(t,.5+i*.47,4.81)):
                for j,c in enumerate((ROSE,GOLD,MINT,BLUE)):
                    p.rotate(90)
                    shape(p,c,(0,0),(7,-15),(-6,-13))
                gem(p,0,0,3,CREAM)
            burst(p,x,g-44,t-3.98-i*.28,CREAM,16)
        for i in range(4):
            u = (t+i*.25)%1
            if .89<t<4.64:
                x,y = 30+99*u,-4+17*cos(i*16)
                thread(p,(x,y),(x+12,y-4),(x+18,y),SNOW,1.2)
    else:
        leaf(p,0,s.floor+1,84,1.9)
        leaf(p,0,s.floor+1,-84,1.9)
        for i in range(7):
            k = span(t,1.12+i*.28,1.78+i*.28,4.8,5.49)
            if k:
                x = (1 if i%2 else -1)*(42+10*i)
                flower(p,x,g-79-23*cos(i*1.57)+5*sin(4*t+i),10*k,(GOLD,ROSE,VIOLET)[i%3],t*43)
        _twinkles(p,0,-24,t,78,45)


def _beanstalk(p,s,t,g):
    points = [(12*sin(-j*.51)-s.dx,g-6*j) for j in range(10) if 6*j < -s.bob]
    points.append((0,s.floor))
    for i,(a,b) in enumerate(zip(points,points[1:])):
        if a==b:
            continue
        line(p,*a,*b,'#318561',7)
        line(p,*a,*b,MINT,4)
        if i%2:
            leaf(p,*a,64 if i%4==1 else -64,1.5)


def _lupe(s,t):
    if s.slot==0:
        hang = span(t,.16,.69,4.16,5.31)
        s.dx = 76*ease(t,.14,4.13)-76*ease(t,4.89,5.87)
        _act(s,'walk' if t<4.1 or t>4.89 else 'cheer',-4*hang,20*sin(7*t),-6)
        s.phase = t*10
    elif s.slot==1:
        chase = span(t,1.65,3.64,4.21,5.83)
        s.dx = 65*chase
        _act(s,'offer' if t<1.84 or 3.63<t<4.23 else 'walk',
             9*chase,22*sin(17*t),6*cos(6*t))
        s.phase = t*13
    elif s.slot==2:
        hit = sum(arc(t,a,a+.48) for a in (.74,1.89,3.04))
        _act(s,'offer' if t<3.58 else 'cheer',-5+14*hit,33*hit,3*hit)
        s.dx = 6*hit
        _jump(s,t,3.75,4.34,20)
    else:
        s.dx = 60*sin(t*1.17)*span(t,.36,1.32,4.66,5.63)
        _act(s,'offer' if t<1 or t>4.86 else 'walk',5*sin(t*4),15*cos(t*3),-5)
        s.phase = 9*t


def _maraca(p,x,y,a):
    with at(p,x,y,1,a):
        line(p,0,4,0,-11,RUST,4)
        gem(p,0,-14,6,ROSE,8)
        line(p,-5,-13,5,-13,GOLD,2)
        line(p,-4,-16,4,-16,MINT,2)


def _lantern(p,x,y,t,k=1):
    with at(p,x,y,k,5*sin(4*t)):
        tile(p,-7,-11,14,22,5,'#ff9b58',INK)
        for j in (-1,1):
            line(p,-5,9*j,5,9*j,RUST,2)
        line(p,0,10,0,16,ROSE,1.5)
        flare(p,0,0,20,GOLD,.67+.19*sin(t*9))
        glint(p,0,0,7)


def _festival(p,s,t,g):
    colours = (ROSE,GOLD,AQUA,VIOLET,MINT)
    if s.slot==0:
        x = -13-s.dx
        y = g-128
        thread(p,(x,y),(x+56,y+22),(x+112,y),CREAM,1.5)
        for i,c in enumerate(colours):
            u = (i+1)/6
            a,b = x+112*u,y+44*u*(1-u)+8
            k = ease(t,.31+i*.84,.86+i*.84)
            if k:
                bunting(p,*move(s.hand(),(a,b),k,17),c,15*sin(t*4+i),.97*k)
        flower(p,*s.hand(),5.8,GOLD,t*23)
    elif s.slot==1:
        x = 39+64*ease(t,1.81,3.51)+71*ease(t,.83,.1)-s.dx
        y = g-11-16*arc(t,1.24,1.86)-10*abs(sin(8*t))*span(t,1.82,2,3.34,3.71)
        _visitor(p,s,t,x,y,1.18,4*sin(t*13),t>3.62)
        k = span(t,1.18,1.68,3.77,4.16)
        _maraca(p,*move(s.hand(),(x-9,y),k),27*sin(16*t)+45*k)
        for i in range(3):
            q = (t*1.44+i/3)%1
            if t<1.19 or t>4.25:
                a,b = s.hand()
                note(p,a+23*q,b-25*q,colours[i],13)
    elif s.slot==2:
        a,b = s.hand()
        x,y = 62-s.dx,g-53
        angle = 24*sin(5.46*(t-.94))
        if t<3.31:
            x += 11*abs(sin(2.73*(t-.95)))
            line(p,69-s.dx,g-117,x,y,CREAM)
            with at(p,x,y,1,angle):
                for i,c in enumerate(colours):
                    p.rotate(72)
                    shape(p,c,(-6,-4),(0,-22),(6,-4))
                gem(p,0,0,10,VIOLET)
                flower(p,0,0,7,ROSE)
        if t<3.48:
            with at(p,a,b,1,38-56*cos(5.46*(t-.96))):
                line(p,0,3,35,0,RUST,4.5)
                for j in range(3):
                    line(p,6*j+13,-1,6*j+13,1,CREAM,2.5)
        for j in range(3):
            burst(p,x-11,y,t-.95-1.15*j,ROSE,13+j*12,10)
        for i in range(19):
            q = clamp((t-3.28)/(.8+i*.037))
            if q:
                h = 47*(1-q)+4*q*(1-q)*(23+17*sin(i*4))+9*arc(t,4.08+i*.037,4.48+i*.037)
                with at(p,x+61*q*cos(i*6.91),g-h-5,.72,360*q+13*i):
                    shape(p,CREAM,(-7,-3),(7,3),(7,-3),(-7,3))
                    gem(p,0,0,4,colours[i%5])
    else:
        for j in range(7):
            u = _toss(t,.21+j*.48,2.87+j*.48)
            if 0<u<1:
                x,y = move(s.hand(),(-91+32*j-s.dx,g-135),u,22)
                _lantern(p,x,y,t+j,sin(pi*u)**.4)
        for i in range(13):
            flower(p,19*i-109-s.dx,g-4,4.4+sin(i*6),GOLD,i*13)


def _snowman(s,t):
    if s.slot==0:
        tap = cos(t*8.4)
        s.dx = 15*span(t,.34,1.19,4.16,5.31)
        _act(s,'offer' if t<4.13 else 'cheer',6+3*tap,27*tap,3*tap)
    elif s.slot==1:
        ride = span(t,.21,.9,5.03,5.64)
        s.dx = 78*ride*sin(t*1.8)
        s.bob = -11*ride
        _jump(s,t,2.55,3.39,23)
        _act(s,'react' if t<2.63 else 'cheer',12*ride*cos(t*1.8),17*sin(7*t),4)
    elif s.slot==2:
        s.dx = 57*span(t,.88,2.54,4.75,5.81)
        _act(s,'act' if t<3.64 else 'wave',12*span(t,.42,1.1,2.87,3.55),
             15*sin(t*14),4)
    else:
        _act(s,'cheer',4*sin(t*3),19*sin(t*4),-7,cos(t*2))


def _ice(p,s,t,g):
    if s.slot==0:
        x = 72-s.dx
        k = ease(t,.63,4.07)
        with at(p,x,g-28,k):
            # An ice swan takes shape under each tap.
            gem(p,0,12,24,SNOW,13)
            shape(p,'#9edff5',(-15,16),(11,13),(23,-4),(4,6,-7,0,-15,16))
            thread(p,(-14,12),(-28,-16),(-9,-19),AQUA,8)
            gem(p,-11,-19,7,SNOW,5)
            shape(p,GOLD,(-17,-21),(-25,-18),(-16,-17))
            oval(p,-13,-20,1,1,INK,None)
            glint(p,10,8,6)
        if k<1:
            with at(p,x,g,1,0,1-k):
                tile(p,-24,-52,48,52,4,'#bee6ff',BLUE)
                line(p,-20,-34,-7,-48,SNOW,3)
                line(p,-21,-23,2,-48,SNOW,1.4)
        for i in range(5):
            burst(p,x-19,g-29,t-.8-i*.75,SNOW,18,7)
        a,b = s.hand()
        with at(p,a,b,1,34*cos(t*8.4)):
            line(p,-3,0,13,-12,RUST,3)
            tile(p,7,-15,16,7,1,BLUE,INK)
    elif s.slot==1:
        k = span(t,.21,.9,5.03,5.64)
        y = s.floor
        with at(p,0,y,k):
            tile(p,-46,-2,82,6,2,RUST,INK)
            for i in (-24,17):
                line(p,i,4,i,9,GOLD,3)
            line(p,-45,9,38,9,SNOW,2.6)
            thread(p,(38,9),(51,7),(48,-3),SNOW,2.6)
        join = ease(t,1.04,1.93)
        x,y = move((-102-s.dx,g-11),(-32,s.floor-13),join,42)
        _visitor(p,s,t,x,y,1.1,360*join,t>2)
        for i in range(8):
            u = (t*2+i/8)%1
            flake(p,-40-33*u,g-22*u,4*(1-u),t*135)
    elif s.slot==2:
        x = 128-s.dx
        with at(p,x,g-6):
            p.scale(1,.32)
            for r,c in ((27,ROSE),(18,SNOW),(9,BLUE)):
                oval(p,0,0,r,r,c)
        for i,c in enumerate((GOLD,ROSE)):
            q = _toss(t,.59+i*1.97,2.41+i*1.97)
            a = x-94*(1-q)**2-25*ease(t,3.69,4.54)*(1-i)
            if t>.4+1.97*i:
                tile(p,a-12,g-12,24,10,4,'#aabbd2',INK)
                tile(p,a-6,g-16,12,5,2,c,INK)
        a,b = s.hand()
        x1 = a+18+7*cos(16*t)
        line(p,a,b,x1,g-7,RUST,2.5)
        tile(p,x1-7,g-8,14,5,2,CREAM,INK)
        burst(p,x,g-15,t-3.86,SNOW,21)
    else:
        ring(p,0,g-57,64,SNOW,1.6,8,161)
        ring(p,0,g-57,60,AQUA,1.8,106,37)
        for i in range(19):
            x = sin(22*i+1.7*t)*52
            y = g-94+80*((.36*t+i*.273)%1)
            flake(p,x,y,3+sin(t*5+i),i*39+t*66)
        tile(p,-55,g-8,110,9,3,'#8a5756',INK)
        line(p,-46,g-5,46,g-5,GOLD,1.3)


def _northern(p,s,t,g):
    oval(p,0,g-57,64,64,'#264274')
    clip = QPainterPath()
    clip.addEllipse(QPointF(0,g-57),64,64)
    p.setClipPath(clip)
    for i in range(34):
        x = i*3-49
        y = g-85+16*sin(i*.22+t*2)
        for j,c in enumerate(('#656fffdb','#5e8ab6ee','#5ae58cff')):
            h = 7+4*sin(i*.32+t)
            line(p,x,y-j*h,x,y-(j+1)*h,c,3.4)
    _twinkles(p,0,g-73,t,56,27)


def _sundae(s,t):
    if s.slot==0:
        pour = span(t,.71,1.36,3.7,4.64)
        s.dx = 12*pour
        _act(s,'offer',21*pour+4*sin(t*7),-9,7)
        s.squash = .09*sin(t*9)
    elif s.slot==1:
        bounce = arc(t,2.41,2.79)+arc(t,3.07,3.42)
        _act(s,'react',-12*bounce,0,-7*bounce)
        s.squash = .19*bounce
        _jump(s,t,3.38,4.11,32)
    elif s.slot==2:
        flip = sum(arc(t,.52+i*.83,.88+i*.83) for i in range(5))
        s.squash = -.13*flip
        _act(s,'act',-5+17*flip,0,-5*flip)
        s.bob = -12*flip
    else:
        a = tau*ease(t,.42,5.58)
        s.dx = 40*sin(a)
        s.bob = -38*(1-cos(a))
        _act(s,'wave',13*sin(2*a),0,-6*cos(a),cos(a))


def _bakery(p,s,t,g):
    if s.slot==0:
        x = 76-s.dx
        oval(p,x,g-4,30,4,CREAM)
        cupcake(p,x,g-17,1.5)
        for i in range(17):
            u = _toss(t,1.18+i*.144,1.76+i*.144)
            if not u:
                continue
            tx,ty = x+12*sin(i*5),g-27-1.2*i
            a,b = move((25,-23),(tx,ty),u,37)
            gem(p,a,b,6,(CREAM,'#ffb7c4','#ffe0cc')[i%3],5)
            if i%2==0:
                line(p,a-2,b+1,a+1,b-1,VIOLET,1.9)
        k = ease(t,3.61,4.39)
        if k:
            tx,ty = move((24,-22),(x,g-53),k,47)
            gem(p,tx,ty,7,ROSE)
            thread(p,(tx,ty-5),(tx+1,ty-13),(tx+7,ty-16),MINT,1.7)
        burst(p,x,g-54,t-4.41,ROSE,21,14)
    elif s.slot==1:
        pounce = span(t,1.64,2.41,3.38,4.09)
        x = 64+54*ease(t,1.2,.31)-64*pounce
        y = g-11-(s.floor+32)*pounce-34*(arc(t,1.63,2.4)+arc(t,3.38,4.09))
        _visitor(p,s,t,x,y,1.24,-14*pounce,pounce>.92)
        a,b = move((0,-38),(x-10,y+4),ease(t,2.88,3.33))
        gem(p,a,b,5,ROSE)
        leaf(p,a,b-4,58,.55)
        burst(p,x,y,t-4.33,ROSE,26,20,shape='heart')
    elif s.slot==2:
        x = 74
        oval(p,x,g-5,30,5,SNOW,BLUE)
        for i in range(5):
            q = _toss(t,.61+i*.83,1.41+i*.83)
            if q:
                a,b = move((18,-14),(x+2*cos(t*6+i),g-13-8*i),q,44)
                with at(p,a,b,1,360*q):
                    tile(p,-19,-4,38,9,4,'#d58449',INK)
                    oval(p,0,-2,18,4,'#ffcb77',RUST)
                    for j in range(-2,3):
                        line(p,5*j,-5,5*j+2,1,RUST)
                    line(p,-13,-3,13,-3,RUST)
                burst(p,x,g-11-8*i,t-1.4-.83*i,GOLD,13,6)
        with at(p,x,g-54,ease(t,4.73,5.14)):
            tile(p,-7,-4,14,7,2,'#ffe774',RUST)
    else:
        # The cone is the sixth gondola. Other baskets swing on their own axles.
        wheel = tau*ease(t,.42,5.58)
        for i in range(1,6):
            a = wheel+i*tau/6
            x,y = 40*sin(a)-s.dx,g-51+38*cos(a)
            with at(p,x,y,1,12*sin(7*t+i)):
                cupcake(p,0,0,1.14)
        glint(p,-s.dx,g-51,8)


def _wheel(p,s,t,g):
    x,y = -s.dx,g-51
    for j in (-1,1):
        line(p,x,y,x+j*25,g-4,'#b94765',4.2)
    ring(p,x,y,40,GOLD,3.5)
    for i in range(6):
        a = tau*(ease(t,.42,5.58)+i/6)
        line(p,x,y,x+40*sin(a),y+38*cos(a),ROSE,2)
    gem(p,x,y,8,VIOLET)
    _twinkles(p,x,y,t,72,42)


_CUES = dict(moko=_moko, pinch=_pinch, wisp=_wisp, thimble=_thimble, echo=_echo,
             gloop=_gloop, fern=_fern, lupe=_lupe, snowman=_snowman, sundae=_sundae)
_ART = dict(moko=_pond, pinch=_shore, wisp=_mail, thimble=_silk, echo=_cave,
            gloop=_lab, fern=_garden, lupe=_festival, snowman=_ice, sundae=_bakery)
_SCENERY = {('thimble',0), ('thimble',3), ('lupe',3)}
_BACK = dict(echo=_moon, fern=_beanstalk, snowman=_northern, sundae=_wheel)
