"""Short original routines for the ten supplied city and office miniatures.

The beat sheet drives the existing actor frames. Props share a stable stage
origin so they stay planted while their owner walks, jumps or leans over them.
"""
from math import sin, cos, pi
from PySide6.QtCore import QPointF
from motion import clamp, lerp, smooth
from stories_studio_art import (
    INK, WHITE, RED, PINK, BLUE, SILVER, GREEN, MINT, GOLD, WOOD, PLUM, PALETTE,
    ease, pop, arc, bell, at, path, thread, line, ring, tile, flare, shadow, enamel, table,
    dot, oval, orb, star, gleams, burst, smile, berry, leaf, bloom, note,
    cake, parcel, bag, clap, ball, rosette, palette, shell, sprout, case,
)

MON='monica-geller'
JOE='joey-tribbiani'
PHO='phoebe-buffay'
ROS='ross-geller'
RAC='rachel-green'
CHA='chandler-bing'
MIC='michael-scott'
DWI='dwight-schrute'
JIM='jim-halpert'
PAM='pam-beesly'

ROLES={
    MON:('Pastry chef',PINK), JOE:('Screen actor',GOLD),
    PHO:('Street musician',MINT), ROS:('Museum curator','#f0b879'),
    RAC:('Runway stylist','#ff83c3'), CHA:('Numbers man',PLUM),
    MIC:('Branch showman','#ffbd54'), DWI:('Weekend farmer','#8ade70'),
    JIM:('Office playmaker','#ff944d'), PAM:('Studio artist',BLUE),
}


def icon(p,actor_id,t):
    with at(p,0,0,.91,4*sin(t*2.6)):
        if actor_id==MON:cake(p,0,1,1,t)
        elif actor_id==JOE:clap(p,0,0,1,t)
        elif actor_id==PHO:note(p,0,0,1.3,MINT,6)
        elif actor_id==ROS:shell(p,0,0,10,t)
        elif actor_id==RAC:bag(p,0,0,1,PINK)
        elif actor_id==CHA:case(p,0,0,1,t)
        elif actor_id==MIC:rosette(p,0,0)
        elif actor_id==DWI:sprout(p,0,0,.96,t)
        elif actor_id==JIM:ball(p,0,0,10,t*55)
        elif actor_id==PAM:palette(p,0,0,1,t)


TAKES={actor:[] for actor in ROLES}


def take(actor,title,*timing):
    """Beats are time, pose, horizontal travel, lean, arm swing and jump height."""
    def register(draw):
        start=(0.,'idle',0,0,0,0)
        finish=(5.92,'idle',0,0,0,0)
        beats=(start,)+tuple(v+(0,)*(6-len(v)) for v in timing)+(finish,)
        TAKES[actor].append((title,beats,draw))
        return draw
    return register


def animate(s,t):
    _,beats,_=TAKES[s.actor][s.slot]
    for a,b in zip(beats,beats[1:]):
        if t>b[0]:continue
        f=clamp((t-a[0])/(b[0]-a[0]))
        u=smooth(f)
        s.pose=a[1] if f<.53 else b[1]
        s.dx=lerp(a[2],b[2],u)
        s.lean=lerp(a[3],b[3],u)
        s.swing=lerp(a[4],b[4],u)+2*sin(7*t)*sin(pi*t/6)
        s.bob=-lerp(a[5],b[5],u)
        s.look=clamp(s.lean*.12,-1.,1.)
        s.nod=3.5*sin(t*5.1)*sin(pi*t/6)+s.lean*.25
        if a[5]>0 and b[5]==0:
            s.squash=.15*bell(f,.91,.17)
        if s.pose=='walk':
            s.phase=t*10
            s.bob-=2.6*sin(s.phase)**2
        break


def paint(p,s,t):
    if t<=0 or t>=5.92:return
    with at(p,-s.dx,s.floor-s.bob):
        p.setOpacity(p.opacity()*ease(t,0,.24)*ease(t,5.92,5.45))
        TAKES[s.actor][s.slot][2](p,s,t)


# The supplied offer frames have explicit animated wrist sockets. Annotate the
# stills that lack sockets in fractions of their own crop, including held tools.
# The same point stays on the artwork at either facing and during a lean.
PALMS={
    #          act          react       cheer
    MON:((.85,.46),(.86,.55),(.76,.39)),
    JOE:((.81,.54),(.86,.40),(.90,.43)),
    PHO:((.75,.51),(.86,.35),(.75,.34)),
    ROS:((.86,.42),(.87,.48),(.89,.39)),
    RAC:((.78,.53),(.73,.54),(.68,.39)),
    CHA:((.72,.44),(.89,.41),(.87,.42)),
    MIC:((.82,.40),(.90,.38),(.91,.39)),
    DWI:((.82,.44),(.76,.49),(.86,.45)),
    JIM:((.81,.62),(.76,.40),(.78,.41)),
    PAM:((.76,.49),(.66,.57),(.87,.70)),
}


def hand(s):
    rig=getattr(s,'rig',None)
    if rig and rig.key in ('idle','act','react','cheer') and not rig.parts.point(rig.key,'carry'):
        fx,fy=((.89,.68),*PALMS[s.actor])[('idle','act','react','cheer').index(rig.key)]
        box=rig.parts.box[rig.key]
        pt=QPointF(box.x()+fx*box.width(),box.y()+fy*box.height())
        point=s.body.picture_transform().map(pt)
        x,y=s.to_local(point.x(),point.y())
    else:
        x,y=s.hand()
    return x+s.dx,y+s.bob-s.floor


def toss(a,b,u,h):
    return lerp(a[0],b[0],u),lerp(a[1],b[1],u)-4*h*u*(1-u)


# Monica. A pastry counter, a suspicious lid, a shell game, a chocolate fountain.
@take(MON,'Three layers, one cherry',
      (.6,'offer',8,5,11),(1.1,'act',6,10,-12),(1.6,'offer',10,6,9),
      (2.1,'act',7,5,-15),(2.65,'offer',9,0,14),(3.2,'act',8,3,-10),
      (3.86,'offer',4,-3,16),(4.48,'cheer',-1,-6,4,6),(4.85,'idle'))
def patisserie(p,s,t):
    x=57
    table(p,x,-21,68,21)
    oval(p,x,-24,28,4,SILVER,INK)
    for i in range(3):
        u=pop(t,.54+i*.85,.72)
        if u<=0:continue
        with at(p,x,-25-i*13-52*(1-u),u,-16*(1-u)):
            w=22-4*i
            enamel(p,-w,-13,2*w,14,'#eb9d6f')
            tile(p,-w,-6,2*w,2,.6,WHITE)
            for j in range(-w+3,w,5):
                oval(p,j,-12,3.3,4+(j%3),PINK)
            oval(p,0,-14,w,3.2,WHITE,INK)
    if t>2.98:
        a=clamp((t-3.15)/1.04)
        berry(p,*toss(hand(s),(x,-69),a,40),5)
        burst(p,x,-69,t-4.19,GOLD,33,11)
    if t>4.2:gleams(p,x,-52,40,35,t)


@take(MON,'Cloche with claws',
      (.72,'walk',8,4),(1.34,'offer',14,11,8),(1.98,'react',-9,-12,9,11),
      (2.32,'listen',-15,-9),(3.28,'offer',-6,13,10),(4.38,'walk',19,4),
      (4.97,'react',24,-7),(5.55,'walk',4))
def shellfish(p,s,t):
    x=60+65*ease(t,2.8,4.8)
    y=-10-3*abs(sin(t*13))
    u=pop(t,1.23,.52)
    shadow(p,x,25)
    with at(p,x,y,u):
        for side in (-1,1):
            for i in range(3):
                thread(p,RED,2,(side*(4+i*2),1),(side*(9+i*3),4),(side*(10+i*4),8+2*sin(t*15+i)))
            line(p,10*side,0,16*side,-8,RED,3)
            orb(p,17*side,-8,5,RED)
            path(p,INK,(17*side,-8),(19*side,-14),(14*side,-13),edge=None)
        oval(p,0,0,12,8,RED,INK)
        smile(p,0,-1,1.2)
    with at(p,x,-4-19*u+arc(t,1.28,2.25,53),1,14*sin(t*7)*u):
        path(p,SILVER,(-23,0),(-23,-28,23,-28,23,0))
        thread(p,WHITE,2,(-17,-7),(-14,-14,-7,-16))
        enamel(p,-26,-3,52,5,SILVER)
        orb(p,0,-22,3,GOLD)


@take(MON,'Find the berry',
      (.68,'offer',4,6,9),(1.33,'act',1,0,-8),(2.09,'listen',-6,-5),
      (2.82,'offer',4,5,10),(3.58,'react',-3,-7),(4.25,'offer',6,10),
      (4.91,'cheer',2,0,-12,6),(5.3,'idle'))
def cups(p,s,t):
    table(p,86,-26,128,26)
    # Each row tracks one physical cup through three adjacent exchanges.
    step=min(2,max(0,int((t-1.22)/.75)))
    u=ease(t,1.22+step*.75,1.89+step*.75)
    for i,order in enumerate(((-1,0,1,1),(0,-1,-1,0),(1,1,0,-1))):
        a,b=order[step:step+2]
        x=86+39*lerp(a,b,.5-.5*cos(u*pi))
        y=-29-(23 if a<b else 2)*sin(u*pi) if a!=b else -29
        lift=28*(1-ease(t,.65,1.11) if i==0 else 0)+31*ease(t,3.78+i*.18,4.26+i*.18)
        if i==0 and lift>1:berry(p,x,-36,6)
        with at(p,x,y-lift):
            path(p,(PLUM,PINK,BLUE)[i],(-14,0),(-9,-23),(9,-23),(14,0))
            line(p,-5,-19,-8,-6,WHITE,2)
            enamel(p,-15,-3,30,4,WHITE)
    burst(p,125,-38,t-4.31,PINK,32)


@take(MON,'Cocoa cascade',
      (.73,'offer',4,7,4),(1.53,'react',-12,-9),(2.43,'act',-8,-3,-9),
      (3.26,'offer',5,8,12),(4.12,'cheer',-3,-5,6,8),(4.52,'idle',-5),
      (5.05,'offer',2,7))
def chocolate(p,s,t):
    shadow(p,72,44)
    with at(p,72,-3,pop(t,.12,.92)):
        enamel(p,-10,-77,20,73,'#ae7048')
        for i in range(3):
            y=-8-i*29
            w=40-i*10
            oval(p,0,y,w,8,GOLD,INK)
            oval(p,0,y-2,w-2,6,'#74321e')
            if i:
                for j in range(8):
                    x=(j-3.5)*(w-3)/3.5
                    h=(27+4*sin(t*6+j))*ease(t,.87,1.56)
                    line(p,x,y,x*1.15,y+h,'#70301e',8)
                    pos=(t*1.15+j*.26)%1
                    oval(p,x*(1+.15*pos),y+h*pos,1.3,3.2,'#d78057')
        for i in range(8):
            u=(.58*t+i/8)%1
            x=(i%2*2-1)*42*u
            berry(p,x,-74-102*u+171*u*u,4)
        gleams(p,0,-64,49,39,t)


# Joey. A one-person film set, then snacks get involved.
@take(JOE,'Direct the close-up',
      (.61,'offer',3,6,9),(1.24,'act',6,5,-15),(1.81,'react',-9,-7),
      (2.38,'offer',-3,4),(3.08,'cheer',1,-5,13),(3.81,'act',1,11,-9),
      (4.53,'wave',-4,-4),(5.32,'cheer',1))
def camera(p,s,t):
    for x in (51,79,107):line(p,79,-42,x,-2,INK,3.6)
    enamel(p,62,-65,40,27,'#45516b')
    path(p,'#58627c',(62,-56),(45,-64),(45,-39),(62,-47))
    for x in (72,93):
        orb(p,x,-69,11,'#737f95')
        for i in range(5):
            a=1.257*i+t*4
            dot(p,x+6*cos(a),-69+6*sin(a),2.55,INK)
    if t<1.6:
        clap(p,*hand(s),1.22,t)
    else:
        path(p,'#35fff3c4',(45,-61),(45,-42),(7,-23),(7,-85),edge=None)
        flare(p,43,-51,19,WHITE,.56)
        dot(p,94,-51,3,RED if int(t*3)%2 else INK)
        for i in range(3):
            burst(p,41,-52,t-1.68-i*1.31,WHITE,26,8,.36)


@take(JOE,'Popcorn stowaway',
      (.68,'act',4,2,4),(1.26,'offer',4,6,9),(2.03,'react',-12,-14,11,9),
      (2.41,'idle',-12),(3.22,'offer',-3,9),(4.05,'walk',15,5),
      (4.86,'wave',21,-4),(5.47,'walk',6))
def popcorn(p,s,t):
    table(p,51,-20,47,20)
    with at(p,51,-24,1,3*sin(21*t)*bell(t,1.6,1.1)):
        path(p,WHITE,(-13,0),(-18,-33),(18,-33),(13,0))
        for k in range(-2,3):
            line(p,k*5,-2,k*7,-31,RED,4)
        for k in range(12):orb(p,-14+(k*7)%29,-34-(k*17)%7,4,WHITE)
    for i in range(12):
        f=clamp((t-1.48-i*.037)/1.17)
        if 0<f<1:
            orb(p,*toss((51,-59),(31+i*8,-5),f,46+16*cos(i)),3.2,GOLD)
    if t<1.61:return
    x=lerp(52,104,ease(t,1.61,2.63))+30*ease(t,4,5.4)
    y=-15-44*ease(t,2.62,1.83)+arc(t,1.61,2.63,43)-abs(sin(t*9))*4
    shadow(p,x,15)
    with at(p,x,y,pop(t,1.61,.38),6*sin(9*t)):
        orb(p,0,0,12,GOLD)
        orb(p,-4,-10,10,'#ffe189')
        path(p,'#ff792c',(-14,-12),(-21,-9),(-14,-6))
        dot(p,-8,-13,1.8,INK)
        oval(p,5,-1,7,5,'#ffca47',INK)
        orb(p,-18,-8,3,WHITE)


@take(JOE,'Meatball rally',
      (.7,'offer',4,7),(1.16,'react',-6,-3),(1.92,'offer',7,9,10),
      (2.61,'act',-2,0,-12),(3.24,'offer',8,5,13),(4.02,'react',-3,-9),
      (4.57,'offer',3,4,8),(5.21,'cheer',-2,-3))
def rally(p,s,t):
    x,y=hand(s)
    oval(p,x+5,y,16,4,SILVER,INK)
    for i in range(4):
        thread(p,GOLD,1.8,(x-6,y-i),(x+9,y-10-i,x+4,y+1,x+11,y-5))
    table(p,116,-34,42,34)
    oval(p,116,-38,19,4,SILVER,INK)
    u=clamp((t-.45)/.68,0,6)
    n=min(5,int(u))
    a=u-n
    point=toss((x+4,y-8),(116,-45),a if not n%2 else 1-a,47+5*sin(n))
    for j in range(3):
        v=clamp(a-j*.046)
        dot(p,*toss((x+4,y-8),(116,-45),v if not n%2 else 1-v,47+5*sin(n)),3-j,'#99f6bf4b')
    orb(p,*point,6,'#ae5031')
    if 0<n<6:burst(p,*((x,y-7) if not n%2 else (116,-43)),a*.68,GOLD,17,6,.31)


@take(JOE,'Velvet premiere',
      (.68,'walk',6,2),(1.4,'idle',14),(2.12,'wave',14,-6),
      (2.95,'offer',15,6,11),(3.56,'offer',17,-5,13,9),(4.04,'offer',17,7,-9),
      (4.76,'offer',10,-7,12),(5.46,'walk',2))
def premiere(p,s,t):
    u=ease(t,.22,1.57)
    for side in (-1,1):
        x=16+side*(9+78*u)
        for i in range(4):
            with at(p,x+7*side*i,-102,1,-side*3):
                enamel(p,-5,0,11,90+6*cos(i),'#b22a51' if i%2 else '#8a1f40')
                line(p,-5,90,-2,95,GOLD,1.1)
        line(p,x-5,-47,x+side*25,-43,GOLD,3)
    for i in range(9):
        star(p,16+(i-4)*18,-100+9*cos(i*pi*.25),5,GOLD,5,t*.7)
    if t>1.35:
        x,y=hand(s)
        with at(p,x,y,pop(t,1.48,.61),24+7*sin(t*5)):
            enamel(p,-10,-1,20,6,INK)
            line(p,0,-3,0,-19,GOLD,5)
            star(p,0,-22,13,GOLD,5,t*.6)
            star(p,0,-22,7,WHITE,5,t*.6)
        for n in range(5):
            burst(p,16+(-1)**n*58,-61+26*sin(n),t-2.1-n*.55,WHITE,38,11,.43)


# Phoebe. A busker conducts little kinetic instruments.
@take(PHO,'Bottle symphony',
      (.72,'offer',3,8,15),(1.27,'act',-4,5,-12),(2.05,'offer',4,7,9),
      (2.72,'act',1,2,-10),(3.35,'offer',7,6,14),(4.08,'act',1,-4,-6),
      (4.76,'cheer',-4,0,5,8),(5.21,'wave'))
def orchestra(p,s,t):
    table(p,82,-23,109,23)
    for i in range(6):
        x=39+17*i
        a=t-.61-.36*i
        y=-25-10*bell(a%2.16,.17,.19) if a>0 else -25
        c=PALETTE[i]
        h=14+i*4
        enamel(p,x-6,y-h,12,h,c,4)
        enamel(p,x-3,y-h-9,6,11,c,2)
        line(p,x-3,y-6,x-3,y-h+4,WHITE,1)
        if a>0 and a%2.16<1.15:
            q=(a%2.16)/1.15
            note(p,x+5*sin(q*6),y-h-14-28*q,.83*(1-q*q),c,11*sin(t*6))
    x,y=hand(s)
    line(p,x,y,x+12,y-12+9*sin(t*9),WHITE,2)


@take(PHO,'Purr in harmony',
      (.57,'wave',-4),(1.27,'listen',-7,6),(2.1,'offer',5,9),
      (3.02,'react',1,-8),(3.74,'act',-3,4),(4.53,'offer',2,9,7),
      (5.05,'cheer'))
def purr(p,s,t):
    a=ease(t,.14,1.72)
    x=127-74*a
    shadow(p,x)
    with at(p,x,-15-4*abs(sin(t*14))*(1-a)):
        thread(p,INK,6,(9,9),(32,8,31,-20,20+7*cos(t*4),-13))
        oval(p,0,3,13,11,'#565369',INK)
        with at(p,-6,-10,1,10*sin(t*4)):
            path(p,'#777186',(-13,-3),(-13,-16),(-5,-10),(4,-10),(12,-16),(13,-1))
            oval(p,0,-1,14,10,'#777186',INK)
            smile(p,0,-3,1.45,sin(t*7)>.61)
            for side in (-1,1):
                for j in range(2):line(p,side*7,0,side*17,3-5*j,WHITE,.8)
    for j in range(6):
        f=(t-1.45-.58*j)/1.28
        if 0<f<1:
            cx,cy=x-9+32*f+9*sin(f*6),-36-60*f
            ring(p,cx,cy,11,MINT,1.1)
            note(p,cx,cy,.75,PALETTE[j],10*sin(f*6))


@take(PHO,'Echo the lights',
      (.58,'listen',-6,3),(1.22,'react',1,-5),(1.87,'offer',5,6),
      (2.66,'act',3,6,-8),(3.26,'offer',6,9,11),(3.95,'act',-1,2,-10),
      (4.54,'offer',4,5,10),(5.02,'cheer',3,-4,6,7),(5.29,'idle'))
def echo(p,s,t):
    sequence=(1,3,0,2,1)
    enamel(p,31,-41,82,27,'#46435b',7)
    for i in range(4):
        x=41+20*i
        dot(p,x,-28,8,PALETTE[i],INK)
    for i,k in enumerate(sequence):
        c=PALETTE[k]
        x=41+20*k
        dot(p,51+i*11,-53,3.5,c if t>.2+i*.4 else INK,WHITE)
        for turn in (0,1):
            a=t-.25-i*.406-turn*2.39
            if 0<a<.43:
                flare(p,x,-28,17,c)
                ring(p,x,-28,10+6*a,WHITE,1.25)
                if turn:line(p,*hand(s),x,-28,c,1.9)
                note(p,x,-65-50*a,.9,c)
    burst(p,70,-52,t-4.73,MINT,42)


@take(PHO,'Moonlight whale',
      (.72,'listen',-8,-3),(1.42,'react',-21,-8),(2.3,'offer',-17,-7,12),
      (3.12,'wave',-11,-4),(4.09,'cheer',-6,-6,9,7),
      (4.65,'idle',-3),(5.14,'wave',-7))
def whale(p,s,t):
    flare(p,85,-99,55,'#9fa7fd',.55)
    orb(p,85,-99,25,'#fff6c2')
    for i in range(4):dot(p,87+12*sin(i*2),-102+13*cos(i*3),2+i*.5,'#50aa9367')
    gleams(p,66,-78,86,53,t,22)
    a=ease(t,.32,5.52)
    x,y=117-90*a,-38-36*sin(a*pi)
    with at(p,x,y,pop(t,.45,.79)*ease(t,5.62,4.85),-12*cos(t*3)):
        path(p,'#5484dd',(33,0),(17,-16,-22,-26,-32,-6),(-46,19,-4,29,33,0))
        path(p,'#c3ecff',(-34,4),(-22,21,6,21,28,1),(0,12,-19,11,-34,4),edge=None)
        with at(p,29,0,1,17*sin(t*5)):
            path(p,BLUE,(0,1),(-3,-12,11,-13,15,-10),(14,-1,13,0,8,2),(16,12,6,16,0,1))
        dot(p,-21,-2,2.35,INK)
        dot(p,-21.7,-3,.85,WHITE)
        oval(p,-16,3,3,1.6,PINK)
        for i in range(4):
            v=(t*.87+i*.25)%1
            note(p,-9+16*sin(i*9)*v,-19-24*v,1-v,MINT)
    for i in range(3):
        note(p,x+44+i*14,y+8*sin(t*4-i),.7,PALETTE[i+2])


# Ross. Museum scale models and a live exhibit.
@take(ROS,'Mount a stegosaur',
      (.73,'offer',1,6,12),(1.52,'act',-2,7,-7),(2.25,'offer',6,8,8),
      (3.04,'listen',-3,3),(3.86,'offer',3,4,13),(4.63,'react',-6,-6),
      (5.15,'wave',-3))
def gallery(p,s,t):
    enamel(p,28,-16,111,16,'#536679')
    tile(p,64,-12,36,8,1,GOLD)
    for x in (58,95):
        line(p,x,-17,x,-49,SILVER,2)
    for j in range(13):
        f=pop(t,.25+j*.195,.48)
        if f<=0:continue
        x=36+j*8
        y=-40-18*sin(j*pi/12)-64*(1-f)
        with at(p,x,y,f):
            if 2<j<10:
                thread(p,WHITE,2.1,(0,1),(-4,10,-1,17))
                g=pop(t,3.03+(j-3)*.17,.49)
                with at(p,0,-2,g):
                    path(p,'#e1bc82',(-5,-1),(-5,-10),(0,-16),(5,-10),(4,-2))
            if j in (4,8):thread(p,WHITE,3,(0,4),(6,21),(2,34),(-5,34))
            if j==0:
                oval(p,-2,0,9,6,WHITE,INK)
                dot(p,-4,-2,1.7,INK)
            else:line(p,-6,0,5,1,WHITE,4)
            dot(p,0,0,3,'#d3ac7c',INK)
    gleams(p,82,-55,54,24,t,8)


@take(ROS,'A very small roar',
      (.66,'listen',6,5),(1.36,'offer',13,11),(1.95,'react',-10,-12,10,9),
      (2.23,'idle',-11),(3.14,'offer',1,8),(3.83,'react',-6,-6),
      (4.53,'wave',1),(5.19,'offer',6,8))
def hatch(p,s,t):
    shadow(p,62,22)
    u=pop(t,1.45,.6)
    with at(p,62,-15,1,7*cos(t*24)*(1-u)):
        oval(p,0,0,17,15,'#ffe4bc',INK)
        with at(p,-3,-6-22*u,u,6*sin(t*6)):
            oval(p,1,12,11,18,GREEN,INK)
            for j in range(3):star(p,11,-4+j*8,5,GOLD,4)
            oval(p,0,0,16,13,MINT,INK)
            oval(p,-12,5,12,8,GREEN,INK)
            dot(p,-3,-3,3,INK)
            dot(p,-4,-4,1.2,WHITE)
            dot(p,-19,4,1,INK)
            oval(p,-13,10,6,1+3*bell(t,3.7,.46),INK)
        path(p,'#fff0cb',(-17,-1),(-9,-7),(-3,-2),(4,-9),(10,-2),(17,-5),(17,21,-17,21,-17,-1))
        for x in (-10,1,9):dot(p,x,3+2*sin(x),2.1,'#c69072')
        with at(p,0,-3-u*38+arc(t,1.49,2.41,42),1,23*u):
            path(p,'#ffebc9',(-17,0),(-15,-31,15,-31,17,0),(10,4),(4,-4),(-3,2),(-9,-3))
    for i in range(3):
        a=t-3.54-.12*i
        if 0<a<.57:ring(p,49,-37,5+38*a,GOLD,2,161,47)


@take(ROS,'Amber search',
      (.82,'offer',1,6),(1.58,'act',8,9,-12),(2.24,'listen',-2),
      (2.93,'offer',5,3,17),(3.68,'react',-2,-6),(4.52,'act',5,9,-7),
      (5.08,'cheer',2))
def amber(p,s,t):
    table(p,81,-24,120,24)
    u=ease(t,.47,3.94)
    x=32+78*u
    for j in range(4):
        a=37+j*25
        orb(p,a,-36,10,'#c49266')
        if abs(x-a)<15:
            flare(p,a,-36,20,GOLD,.8)
    v=pop(t,3.87,.72)
    line(p,*hand(s),x-8,-43-37*v,INK,5)
    ring(p,x,-39-37*v,17,GOLD,3)
    if v:
        with at(p,x,-39-37*v,v):
            orb(p,0,0,15,'#ffae37')
            for side in (-1,1):
                oval(p,6*side,-3,5,8,'#eefff4be',INK)
                line(p,0,-5,6*side,-10,INK,1)
            oval(p,0,0,2.3,8,INK)
        burst(p,x,-77,t-4.57,GOLD,37)


@take(ROS,'Island of giants',
      (.6,'walk',-12),(1.52,'offer',-6,4),(2.23,'react',-24,-11,10,7),
      (2.62,'idle',-22),(3.25,'wave',-18,-6),(4.1,'listen',-11,-5),
      (4.88,'cheer',-8))
def island(p,s,t):
    orb(p,101,-76,23,'#ff9956')
    with at(p,69,-5,pop(t,.15,.84)):
        oval(p,0,-1,63,6,BLUE,INK)
        path(p,'#6a5761',(-51,-3),(-12,-65),(9,-65),(51,-3))
        path(p,'#fa6747',(-22,-48),(-12,-65),(9,-65),(26,-40),(8,-50),(0,-33),(-8,-56),edge=None)
        for j in range(13):
            q=(t-1.22-j*.14)/1.12
            if 0<q<1:
                x=41*sin(7*j)*q
                y=-66-4*(28+20*cos(j)**2)*q*(1-q)+39*q*q
                orb(p,x,y,2.6,GOLD)
        for x in (-39,42):
            line(p,x,-3,x,-26,WOOD,4)
            for k in range(5):leaf(p,x,-25,k*58-116)
    for j in range(2):
        q=ease(t,1.7+j*.51,4.53+j*.63)
        with at(p,126-117*q,-72-27*sin(q*pi)-j*11,sin(q*pi)):
            h=16*sin(t*9+j)
            path(p,'#5b475f',(-19,0),(-6,-5),(2,h),(7,-1),(18,2),(5,4),(1,8),(0,2))


# Rachel. One little fashion house.
@take(RAC,'Drape the dress form',
      (.6,'walk',4),(1.18,'offer',12,7,7),(2.04,'act',4,9,-8),
      (2.82,'offer',10,3,16),(3.65,'pull',6,5),(4.33,'react',-6,-7),
      (5.06,'cheer',-4))
def couture(p,s,t):
    shadow(p,68,22)
    line(p,68,-2,68,-80,GOLD,3)
    enamel(p,51,-6,34,5,GOLD)
    orb(p,68,-83,4,GOLD)
    with at(p,68,-71):
        path(p,'#d5ad82',(-6,-8),(-16,0),(-8,16),(-13,32),(13,32),(8,16),(16,0),(6,-8))
        for i,c in enumerate((PLUM,RED,PINK)):
            u=pop(t,.75+i*.66,.62)
            if u:
                with at(p,0,18,u,8*(1-u)):
                    path(p,c,(-14,-17),(-6,-22),(0,-14),(6,-22),(14,-17),(7,0),
                         (11,17,27,30+i*3),(3,42+i*3,-26,31+i*3),(-10,12,-7,0))
                    for j in (-1,0,1):line(p,j*6,3,j*15,30+i*3,'#cc5467',1)
        u=ease(t,2.94,3.72)
        if u:
            line(p,-9,18,-9+18*u,18,GOLD,4)
            x,y=hand(s)
            thread(p,GOLD,1,(x-68,y+71),(0,48,-9+18*u,18))
        if t>3.67:bloom(p,5,18,6*pop(t,3.67),WHITE,25*t)
    if t>4:gleams(p,68,-52,39,43,t)


@take(RAC,'The runaway tape',
      (.71,'offer',5,6,5),(1.54,'act',6,10,-6),(2.28,'react',-9,-8,5,9),
      (2.68,'idle',-8),(3.42,'walk',13,5),(4.16,'offer',23,6),
      (4.86,'react',8,-5),(5.41,'walk',3))
def tape(p,s,t):
    x=49+62*ease(t,.88,3.18)-49*ease(t,4.07,5.24)
    shadow(p,x,14)
    orb(p,x,-13,12,PINK)
    ring(p,x,-13,6,WHITE,1.8,t*141,213)
    pts=[]
    for i in range(36):
        f=i/35*ease(t,.27,1.94)*ease(t,5.53,4.58)
        pts.append((x+8-38*f+13*sin(t*6+7*f)*f,-10-54*f+4*sin(9*f+t*6)*f))
    for w,c in ((8,INK),(6,GOLD)):thread(p,c,w,*pts)
    for a,b in pts[1::3]:line(p,a-2,b,a+1,b,INK,.9)
    a,b=pts[-1]
    with at(p,a,b,pop(t,.64),8*sin(t*5)):
        oval(p,0,0,10,7,GOLD,INK)
        smile(p,0,-1,1.1,sin(t*5)>.83)


@take(RAC,'Snap the buttons',
      (.56,'offer',5,9),(1.23,'act',5,8,-7),(2.01,'offer',6,4,11),
      (2.72,'act',5,9,-14),(3.54,'offer',9,4,14),(4.23,'pull',6,5),
      (5.02,'cheer',1,-5))
def buttons(p,s,t):
    enamel(p,70,-81,48,78,'#5c609b',8)
    for x in (77,111):
        for i in range(11):line(p,x,-9-i*6,x,-12-i*6,WHITE,.77)
    for i,c in enumerate((MINT,GOLD,PINK,BLUE)):
        y=-70+i*18
        ring(p,94,y,6,c,1.5)
        a=t-.52-.94*i
        if a<0:continue
        q=clamp(a/.77)
        x,b=toss(hand(s),(94,y),q,30)
        with at(p,x,b,1,460*q):
            orb(p,0,0,7,c)
            for k in (-2,2):dot(p,k,0,1.25,INK)
        burst(p,94,y,a-.77,c,18,7,.34)
    if t>4.05:gleams(p,94,-42,35,48,t)


@take(RAC,'Silk migration',
      (.58,'offer',4,5),(1.43,'act',1,3,-10),(2.2,'react',-9,-7),
      (3.25,'wave',-5,-5),(4.08,'cheer',2,-6,8,5),(4.55,'idle'),(5.17,'offer',6,5))
def silk(p,s,t):
    x,y=hand(s)
    bag(p,x+4,y+13,1.47,PINK,6*sin(t*4))
    for i in range(9):
        a=(t-.69-i*.29)/2.63
        if not 0<a<1:continue
        k=sin(pi*a)
        cx=x+(65+34*cos(i*5))*a+15*sin(a*6+i)*k
        cy=y-54*k-(28+7*sin(i*4))*a
        c=PALETTE[i%6]
        with at(p,cx,cy,k,22*sin(a*7+i)):
            for side in (-1,1):
                p.save()
                p.scale(side*(.22+.78*abs(sin(t*11+i))),1)
                path(p,c,(0,0),(16,-18,19,-7,7,3),(15,11,3,15,0,0))
                dot(p,8,-4,2,WHITE)
                p.restore()
            line(p,0,-3,0,6,INK,2)
    gleams(p,74,-79,62,34,t)


# Chandler. The back office after hours.
@take(CHA,'Make the numbers dance',
      (.73,'act',-2,4),(1.37,'offer',5,7,8),(2.02,'listen',1,-2),
      (2.77,'offer',8,8,10),(3.58,'react',-4,-5),(4.45,'act',2,6),
      (5.17,'wave',-2))
def numbers(p,s,t):
    enamel(p,39,-79,89,60,'#2b3759',5)
    line(p,83,-19,83,-6,SILVER,6)
    enamel(p,62,-7,42,6,SILVER)
    pts=[]
    for i in range(6):
        x=49+14*i
        h=pop(t,.2+i*.35)*(10+4*i+6*sin(t*5+i))
        tile(p,x-4,-25-h,8,h,1.5,PALETTE[i])
        pts.append((x,-31-h))
    thread(p,WHITE,1.1,*pts)
    for pt in pts:dot(p,*pt,2.3,WHITE)
    x,y=hand(s)
    a=(t*.95)%5
    j=int(a)
    line(p,x,y,*[lerp(l,r,a-j) for l,r in zip(pts[j],pts[j+1])],GOLD,1.4)
    if t>4:case(p,49,-10,pop(t,4),t)


@take(CHA,'Endless expense report',
      (.72,'offer',7,8),(1.36,'act',8,9,-10),(2.02,'react',-4,-7),
      (2.83,'pull',3,4),(3.44,'pull',-8,-6,12),(4.22,'react',-23,-10,5,9),
      (4.6,'idle',-19),(5.33,'walk',-3))
def receipt(p,s,t):
    table(p,85,-22,62,22)
    with at(p,85,-37,1,4*sin(30*t)*sin(t*.5)):
        enamel(p,-24,-17,48,30,'#9daabc')
        tile(p,-16,-15,32,4,1,INK)
        dot(p,16,1,2.3,MINT)
        smile(p,0,-1,1.3)
    x,y=hand(s)
    pts=[]
    for i in range(41):
        q=i/40*ease(t,.42,2.95)
        sag=12*sin(6*pi*q+t*5)*q*(1-q)
        a=lerp(85,x,q)-44*q*ease(t,4,4.57)+sag
        b=lerp(-50,y,q)-47*sin(q*pi)+42*q*ease(t,4,4.84)
        pts.append((a,min(-8,b)))
    thread(p,INK,14,*pts)
    thread(p,WHITE,12,*pts)
    for i,(a,b) in enumerate(pts[::3]):line(p,a-3,b,a+2,b,RED if i%3==0 else '#72758e',1.4)
    burst(p,x,y,t-4.1,WHITE,26,8)


@take(CHA,'Breakroom pinball',
      (.72,'offer',5,5),(1.43,'act',5,3,-17),(2.12,'react',-6,-5),
      (2.85,'offer',7,6,16),(3.62,'listen',3,-4),(4.36,'act',5,9,-9),
      (5.1,'cheer',-2,-6))
def pinball(p,s,t):
    enamel(p,36,-93,83,92,'#353258',11)
    tile(p,42,-88,71,82,8,'#231f43',PLUM)
    nodes=((76,-14),(100,-70),(57,-55),(77,-77),(98,-44),(60,-26),(98,-70),(74,-10))
    u=clamp((t-.42)/.69,0,7)
    for i,(x,y) in enumerate(nodes[1:6]):
        orb(p,x,y,7,PALETTE[i])
        flare(p,x,y,16,PALETTE[i],bell(u,i+1,.42))
    for side in (-1,1):
        line(p,78+side*24,-15,78+side*4,-12-10*bell(u,5,.38),PINK,4)
    j=min(6,int(u))
    orb(p,*toss(nodes[j],nodes[j+1],u-j,5),4,WHITE)
    burst(p,76,-15,t-5.15,PLUM,29)


@take(CHA,'Midnight commute',
      (.56,'walk',-8),(1.32,'offer',-8,5),(2.17,'react',-16,-6),
      (3.02,'listen',-18,-5),(3.83,'walk',-5,3),(4.62,'wave',1,-6),
      (5.19,'idle'))
def skyline(p,s,t):
    orb(p,98,-92,17,'#fbd7a5')
    for j,w in enumerate((39,68,53,88,47,65,31)):
        x=22+17*j
        h=w*pop(t,.2+.22*j)
        if h<1:continue
        enamel(p,x,-12-h,19,h,('#424873','#504572','#536990')[j%3],1)
        for i in range(int(h/9)):
            for k in range(2):
                if sin(i*13+j*7+k*9+int(t*3))>.08:
                    tile(p,x+4+7*k,-20-i*9,4,5,.6,'#ffd88d')
    x=146-141*ease(t,1.84,5.34)
    with at(p,x,-9,pop(t,1.71)):
        enamel(p,-12,-10,23,11,GOLD)
        tile(p,-8,-8,14,6,2,INK)
        enamel(p,-19,-5,37,11,GOLD)
        for k in (-11,11):orb(p,k,5,4,INK)
        flare(p,-19,-1,14,GOLD,.85)
    gleams(p,86,-95,63,28,t)


# Michael. Everything is an occasion.
@take(MIC,'Ribbon cutting',
      (.7,'walk',6),(1.44,'offer',12,6,9),(2.14,'act',13,5,-10),
      (2.83,'offer',18,3,12),(3.35,'react',5,-8),(4.22,'cheer',3,-6,4,6),
      (4.73,'wave',5),(5.51,'walk',1))
def ribbon(p,s,t):
    cut=ease(t,2.64,3.26)
    for side in (-1,1):
        x=75+side*45
        enamel(p,x-7,-6,14,6,GOLD)
        line(p,x,-6,x,-48,GOLD,3)
        orb(p,x,-51,5,GOLD)
        end=75+side*30*cut
        thread(p,RED,7,(x,-43),(x-side*14,-38,end,-39+34*cut))
    x,y=hand(s)
    if t<2.7:
        line(p,x,y,75,-39,GOLD,2)
        rosette(p,75,-39,1.15)
    else:
        rosette(p,*toss((75,-39),hand(s),clamp((t-2.7)/1.04),34),1.23)
        burst(p,75,-39,t-2.7,GOLD,52,24)
    if t>3:gleams(p,77,-39,59,36,t)


@take(MIC,'The copier takes a bow',
      (.67,'offer',3,5),(1.36,'act',6,9,-11),(2.08,'react',-8,-7,6,6),
      (2.63,'idle',-6),(3.38,'offer',1,7),(4.04,'react',-7,-8),
      (4.95,'wave',-3))
def copier(p,s,t):
    shadow(p,72,36)
    with at(p,72,-1,1,4*sin(t*9)*ease(t,2.1,2.64)):
        enamel(p,-28,-47,56,45,'#8291aa')
        enamel(p,-31,-52,62,7,SILVER)
        line(p,-19,-39,18,-39,INK,4)
        line(p,-20+40*abs(sin(t*4)),-52,-24+40*abs(sin(t*4)),-52,MINT,4)
        smile(p,0,-22,2,sin(t*8)>.94)
        for j in range(4):
            f=clamp((t-.65-j*.96)/1.67)
            if f<=0:continue
            with at(p,10+44*f,-39-39*sin(pi*f)+31*f,pop(f,0,.23),32*f-9*j):
                tile(p,-13,-9,26,18,1,WHITE,INK)
                rosette(p,0,0,.69,PALETTE[j])


@take(MIC,'Applause challenge',
      (.79,'offer',3,6,12),(1.37,'act',0,2,-13),(2.04,'cheer',-4,-5,8),
      (2.54,'act',0,3,-13),(3.14,'cheer',-3,-7,8),(3.83,'pull',-1,7),
      (4.55,'cheer',-4,-5,8,14),(4.98,'idle'),(5.31,'wave'))
def applause(p,s,t):
    x,y=hand(s)
    line(p,x,y,x+4,y-13,INK,4)
    orb(p,x+4,y-14,5,SILVER)
    enamel(p,47,-84,42,81,'#4b465f',6)
    level=clamp(t/4.46+.18*sin(t*9))
    for j in range(9):
        tile(p,53,-14-7*j,30,4,1,PALETTE[(9-j)//2] if level*9>j else INK)
    for j in range(3):
        q=(t*1.63+j/3)%1
        ring(p,x+4,y-14,7+12*q,GOLD,1.5,-40,80)
    if t>4.36:
        star(p,68,-95,13*pop(t,4.36),GOLD,5,t)
        burst(p,68,-95,t-4.56,GOLD,33)


@take(MIC,'Disco branch',
      (.54,'walk',-5,2),(1.24,'cheer',-9,-8,14),(1.9,'act',0,8,-9),
      (2.55,'cheer',11,-7,12,7),(2.92,'pull',11,9),(3.63,'walk',1),
      (4.2,'wave',-9,-8),(4.93,'cheer',-4,-4,10,8),(5.28,'idle'))
def disco(p,s,t):
    y=-110+25*ease(t,0,1)
    line(p,47,-118,47,y,SILVER,1)
    orb(p,47,y,22,PLUM)
    for j in range(-3,4):
        r=19*cos(j*.39)
        for i in range(6):
            q=(i/6+t*.4)%1
            tile(p,45+r*sin((q-.5)*pi),y+j*5-2,4,4,.4,PALETTE[(j+i)%6])
    for i in range(7):
        x=41+97*sin(t*2+i)
        path(p,'#2b'+PALETTE[i%6][1:],(47,y),(x-11,-1),(x+11,-1),edge=None)
        oval(p,x,-3,12,2,PALETTE[i%6])
    gleams(p,47,y,52,29,t,15)


# Dwight. An improbably productive patch of soil.
@take(DWI,'Instant greenhouse',
      (.71,'offer',4,8),(1.44,'act',3,5,-12),(2.1,'offer',7,8,11),
      (2.73,'listen',1,4),(3.51,'offer',5,8),(4.08,'react',-6,-6),(4.92,'wave'))
def greenhouse(p,s,t):
    enamel(p,32,-20,93,19,WOOD)
    for j in range(3):
        x=49+30*j
        u=pop(t,1+j*.86,.92)
        if u:sprout(p,x,-22-14*u,1.75*u,t+j)
        if t>1.68+j*.86:bloom(p,x,-57,8*pop(t,1.68+j*.86),PALETTE[j],t*20)
        for i in range(4):
            a=(t-.39-j*.86-.11*i)/.53
            if 0<a<1:orb(p,*toss(hand(s),(x,-19),a,20),2.3,BLUE)
    if t>4:gleams(p,78,-49,55,27,t)


@take(DWI,'Garden intruder',
      (.65,'listen',0,5),(1.35,'offer',7,9),(2.05,'react',-5,-7),
      (2.97,'walk',17,5),(3.58,'pull',19,10),(4.36,'react',1,-8,9,8),
      (4.71,'idle',1),(5.29,'wave'))
def mole(p,s,t):
    for i in range(3):
        x=51+i*35
        oval(p,x,-6,16,5,WOOD,INK)
        oval(p,x,-6,12,3,INK)
        u=pop(t,.4+1.43*i,.49)*ease(t,2.28+i*1.56,1.86+i*1.56)
        if not u:continue
        with at(p,x,-6,u,6*sin(t*8)):
            oval(p,0,-11,11,14,'#ad7f59',INK)
            smile(p,0,-14,1.34)
            oval(p,0,-12,2.9,1.8,PINK)
            path(p,'#ff922e',(-10,-8),(13,-12),(13,-4))
            leaf(p,10,-9,52)


@take(DWI,'Catch the rain',
      (.62,'offer',2,8), (1.18,'act',-2,7,-9),(1.96,'offer',9,8),
      (2.75,'pull',5,7),(3.48,'offer',8,6,10),(4.22,'act',1,5,-7),
      (5.09,'cheer',-3))
def rain(p,s,t):
    x=77+31*sin(t*3)
    for i in range(3):
        oval(p,77+17*(i-1),-94-7*(i%2),20,13,SILVER,INK)
    for j in range(9):
        start=.25+j*.48
        a=t-start
        target=77+31*sin((start+.68)*3)
        if 0<a<.68:
            orb(p,target,-82+58*(a/.68)**2,3.6,BLUE)
        burst(p,target,-24,a-.68,BLUE,15,6,.31)
    line(p,*hand(s),x-12,-14,SILVER,1.8)
    path(p,'#738796',(x-15,-23),(x+15,-23),(x+10,-2),(x-10,-2))
    oval(p,x,-23,16,3,BLUE,INK)


@take(DWI,'The firefly farm',
      (.65,'walk',-8),(1.48,'offer',-1,4),(2.17,'listen',-5,-4),
      (2.96,'wave',-7,-6),(3.7,'offer',6,5,6),(4.52,'react',-2,-6),
      (5.27,'cheer',-4))
def farm(p,s,t):
    with at(p,88,-3,pop(t,.14,1)):
        oval(p,0,0,54,5,GREEN,INK)
        path(p,'#df7653',(-20,0),(-13,-62),(13,-62),(20,0))
        path(p,INK,(-20,-56),(0,-79),(20,-56))
        enamel(p,-7,-20,14,20,GOLD)
        for j in range(4):
            with at(p,0,-51,1,t*99+90*j):
                path(p,WHITE,(0,0),(-10,-29),(1,-40),(3,-18))
        orb(p,0,-51,6,GOLD)
    for j in range(14):
        x=68+52*cos(j*4+t*.96)
        y=-42-36*sin(j*7+t*1.62)
        flare(p,x,y,9,GOLD,.6+.36*sin(t*6+j))
        dot(p,x,y,1.5,WHITE)


# Jim. Paper logistics, office sport and a folding skyline.
@take(JIM,'Express shipping',
      (.61,'act',2,4),(1.19,'offer',7,5,9),(1.85,'pull',3,9),
      (2.47,'offer',6,6,10),(3.21,'act',2,5,-9),(3.94,'offer',6,9),
      (4.74,'wave',-5,-3))
def shipping(p,s,t):
    enamel(p,32,-21,98,14,'#48647f')
    for i in range(8):
        orb(p,39+i*12,-14,4,SILVER)
    for i in range(3):
        a=t-.26-i*1.32
        if a<0:continue
        q=clamp(a/.55)
        x,y=toss(hand(s),(49,-31),q,27)
        x+=66*ease(a,.56,1.76)
        stack=ease(a,1.07,1.77)
        parcel(p,x,y-i*18*stack,1,('#f5b968','#9ddafa','#ff9168')[i],-11*(1-q))
    burst(p,115,-71,t-4.69,MINT,29)


@take(JIM,'Wind-up delivery duck',
      (.57,'act',4,9),(1.26,'offer',9,7,14),(2.13,'react',-6,-6),
      (3.05,'walk',19,4),(3.76,'offer',24,8),(4.49,'react',2,-8,4,7),
      (4.82,'idle'),(5.23,'wave'))
def duck(p,s,t):
    x=45+73*ease(t,1.36,3.28)-66*ease(t,3.64,4.79)
    shadow(p,x)
    with at(p,x,-15+arc(t,3.51,4.24,29),1,6*sin(t*12)):
        p.scale(-1 if t>3.81 else 1,1)
        for i in (-9,9):orb(p,i,11,5,INK)
        oval(p,0,0,18,11,GOLD,INK)
        orb(p,9,-11,11,GOLD)
        dot(p,13,-13,2,INK)
        oval(p,21,-8,6,2.5,'#ff7033',INK)
        with at(p,-8,-15,1,360*t):
            for j in (-4,4):ring(p,j,0,4,WHITE,1.5)
        parcel(p,-8,-1,.61,BLUE)
    if t>3.56:note(p,x+11,-74,1,GOLD)


@take(JIM,'Bank shot',
      (.58,'pull',1,6),(1.17,'offer',5,-5,12,13),(1.63,'idle',2),
      (2.33,'react',-7,-9),(3.08,'offer',5,6),(3.73,'pull',3,8,-4),
      (4.12,'offer',6,-6,12,14),(4.58,'idle',4),(5.18,'cheer'))
def hoops(p,s,t):
    line(p,127,-4,127,-88,INK,5)
    enamel(p,121,-91,9,43,WHITE)
    for i in range(5):
        line(p,90+7*i,-60,95+4*i,-40,SILVER,1.2)
    for j in range(3):oval(p,104,-59+7*j,14-2*j,2,'#409ac9ea',SILVER)
    line(p,88,-61,121,-61,'#fb6639',3)
    points=((1.1,hand(s)),(1.95,(114,-70)),(2.66,(73,-9)),(3.11,hand(s)),
            (4.,hand(s)),(4.83,(104,-74)),(5.23,(104,-10)),(5.83,(77,-10)))
    x,y=hand(s)
    for j,((a,l),(b,r)) in enumerate(zip(points,points[1:])):
        if a<=t<b:
            x,y=toss(l,r,(t-a)/(b-a),(36,9,14,0,38,5,23)[j])
    ball(p,x,y,8,t*370)
    burst(p,104,-55,t-5,GOLD,29)


@take(JIM,'Origami city',
      (.67,'offer',6,6),(1.26,'act',1,7,-11),(2.08,'react',-12,-7),
      (2.98,'wave',-7,-5),(3.64,'listen',-2),(4.39,'offer',2,8),(5.02,'cheer'))
def paper(p,s,t):
    for j in range(6):
        x=28+17*j
        h=(34+27*sin(j*.61))*pop(t,.24+.3*j)
        if h<2:continue
        path(p,WHITE,(x,-2),(x,-h),(x+9,-h-12),(x+17,-h),(x+17,-2))
        path(p,'#93bde1',(x+9,-h-12),(x+17,-h),(x+17,-2),(x+9,-2))
        line(p,x,-h,x+17,-2,'#95afd1',1.1)
        for i in range(int(h/13)):tile(p,x+3,-10-12*i,3,6,1,GOLD)
    for j in range(4):
        u=(t-1.57-.59*j)/2.17
        if 0<u<1:
            with at(p,27+103*u,-56-45*sin(pi*u),sin(pi*u),-21*cos(pi*u)):
                path(p,WHITE,(-10,0),(12,-5),(-1,7),(6,0),(0,2),(-6,-6))
                path(p,BLUE,(-3,1),(-13,11*sin(t*9)),(4,-1))
    gleams(p,76,-76,61,30,t)


# Pam. Ink, pigment and light.
@take(PAM,'Letterpress invitations',
      (.63,'offer',8,5),(1.23,'pull',6,9),(1.99,'act',4,3,-11),
      (2.72,'offer',11,9,12),(3.45,'pull',5,6),(4.24,'offer',9,8),(4.97,'wave'))
def press(p,s,t):
    table(p,75,-21,97,21)
    for x in (48,98):line(p,x,-23,x,-76,INK,5)
    enamel(p,41,-78,65,7,WOOD)
    u=max(bell(t,1.3,.73),bell(t,3.41,.74))
    line(p,73,-74,73,-58+u*24,SILVER,5)
    enamel(p,48,-59+u*24,50,10,WOOD)
    line(p,73,-76,*hand(s),GOLD,3)
    for j in range(2):
        a=ease(t,1.31+j*2.11,2.36+j*2.11)
        with at(p,73+45*a,-28-24*a,1,-(4+13*j)*a):
            enamel(p,-20,-2-a*22,40,4+a*22,WHITE)
            if a>.1:
                bloom(p,-9,-10*a,7*a,PINK,28)
                for y in (-16,-11,-6):line(p,0,y*a,13,y*a,'#725687',1.3)


@take(PAM,'Inky little paws',
      (.7,'act',2,6),(1.46,'offer',5,7),(2.1,'react',-8,-7,6,8),
      (2.48,'idle',-3),(3.4,'walk',16,3),(4.06,'offer',22,9),
      (4.63,'react',12,-6),(5.4,'walk',1))
def mouse(p,s,t):
    enamel(p,33,-23,25,22,PLUM)
    oval(p,45,-23,13,4,INK)
    x=45+83*ease(t,1.48,4.66)
    for i in range(11):
        if x>62+6*i:dot(p,54+i*6,-3-(i%2)*4,2.2,PALETTE[(i+4)%6])
    with at(p,x,-13-4*abs(sin(t*14))+arc(t,1.34,2.22,39),pop(t,.78)):
        thread(p,PINK,2,(-8,1),(-24,-14,-26,14,-34,3))
        oval(p,0,0,14,9,'#9a96ae',INK)
        dot(p,5,-9,6,PLUM,INK)
        dot(p,10,-3,1.7,INK)
        dot(p,15,0,2.4,PINK)
        line(p,-4,2,20,-15,WOOD,3)
        oval(p,21,-16,3,5,BLUE,INK)


@take(PAM,'Marble paint maze',
      (.69,'offer',5,8),(1.31,'act',1,6,-8),(2.04,'offer',10,-3,9),
      (2.73,'pull',3,8),(3.45,'offer',6,-3,14),(4.3,'react',-4,-6),
      (5.09,'cheer'))
def marble(p,s,t):
    with at(p,78,-49,1,10*sin(t*4)):
        enamel(p,-39,-39,78,78,WHITE,9)
        a=ease(t,.43,4.93)
        prev=(0,0)
        for i in range(1,1+int(a*122)):
            k=2*pi*i/122
            q=(30*sin(3*k),30*sin(4*k))
            line(p,*prev,*q,PALETTE[(i//21)%6],3.5)
            prev=q
        orb(p,*prev,5,INK)
        burst(p,0,0,t-4.84,PINK,29)


@take(PAM,'A garden in glass',
      (.66,'act',3,5),(1.37,'offer',6,7,11),(2.09,'react',-11,-6),
      (2.82,'listen',-8,-5),(3.65,'wave',-5,-5),(4.41,'offer',-1,4),
      (5.09,'cheer'))
def glass(p,s,t):
    x,y=79,-61
    flare(p,x,y,59,PLUM,ease(t,1.03,3.1)*.64)
    for i in range(12):
        u=pop(t,.27+.24*i,.77)
        if not u:continue
        with at(p,x,y,u,i*30+18*(1-u)):
            path(p,PALETTE[i%6],(0,-3),(-12,-24),(-6,-41),(0,-48),(6,-41),(12,-24))
            path(p,WHITE,(0,-7),(-4,-23),(0,-38),(3,-25),edge=None)
            dot(p,0,-43,2.5,GOLD,INK)
    with at(p,x,y,pop(t,2.92,.86)):
        ring(p,0,0,49,GOLD,2.1)
        bloom(p,0,0,17,PINK,23*t)
    if t>3.72:gleams(p,x,y,59,54,t,17)


PROFILES={actor:(role,c,tuple(name for name,_,_ in TAKES[actor]))
          for actor,(role,c) in ROLES.items()}
