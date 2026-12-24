"""Four short, original desktop routines for each miniature in the screen collection.

Actors use the supplied Drift frames. The separate, time-sampled scenery keeps its
footing while the actor moves and works at either side of a display.
"""
from math import sin, cos, pi, exp
from PySide6.QtCore import QRectF, Qt
from motion import clamp, smooth, lerp
from art import col, mix
from suit_fx import line, ring, tile, flare, burst
import doom_stories, scarlet_stories, strange_stories, super_stories, thor_stories
from spider import SWING, sample, wall_contact, wall_pose
from stories_screen_art import (INK, NIGHT, ICE, BLUE, PINK, MINT, GOLD, CREAM, WHITE, PURPLE, RED,
    ease, gate, recoil, arc, gradient, oval, dot, ball, path, place, sparkle, stars, eyes, icon,
    lens, compass, power_cell, tape, atom, spray, balance, STONES, cobweb, brush)

PROFILES={
    'thor':('God of Thunder','#65d9ff',
            ('Awaken the lightning rune','Catch a star from Asgard','Split the storm clouds','Ride the northern lights')),
    'superman':('Man of Steel','#feb956',
              ('Listen for a distress call','Save a falling satellite','Freeze a comet','Race the sunrise')),
    'doctor-strange':('Master of the Mystic Arts','#ffae46',
              ('Turn the Eye of Agamotto','A visitor through the ring','Mirror dimension','Spinning spell discs')),
    'scarlet-witch':('Chaos magic','#ff365b',
              ('Read the Darkhold','A butterfly familiar','Catch a falling star','Dance of the fireflies')),
    'doctor-doom':('Monarch of Latveria','#35ffa0',
              ('Raise Castle Doom','Summon a Doombot','Deflect a meteor shower','Doom’s time platform')),
    'batman':('Night detective','#ffd268',
              ('The missing pawprints','Night owl','Pocket labyrinth','Midnight skyline')),
    'spider-man-stark':('Friendly neighborhood hero','#ff5266',
              ('Spin a web','Rooftop kitten rescue','Wall crawl','Swing through the skyline')),
    'thanos':('The Mad Titan','#c59aff',
              ('The six-stone snap','A moon of his own','Perfect balance','The Titan constellation')),
    'princess-leia':('Flight commander','#f8c6ed',
              ('Clear for landing','Medal thief','Binary orbit','The northern garden')),
    'r2-d2':('Astromech mechanic','#75dcff',
              ('Emergency power','Beep and repeat','Pinball protocol','A sea of light')),
    'marty-mcfly':('Time traveller','#ff8872',
              ('Rewind the mixtape','Alarm on the loose','Nothing but net','Four seasons in a flash')),
    'walter-white':('Science teacher','#62eac2',
              ('Molecule builder','The floating frog','Newton’s cradle','Weather in a jar')),
    'jesse-pinkman':('Street artist','#cc9dff',
              ('Stencil session','Midnight scavenger','Claw machine','Bass drop')),
    'saul-goodman':('Showman attorney','#ffcd73',
              ('The price of cake','Butterfly tie','Spin to win','Opening night')),
}

# Blocking on the floor. Each cue specifies time, frame, horizontal travel,
# height above the floor, and the body and head angles at that beat.
CUES={
'spider-man-stark':(
    ((.24,'walk',0,0,-4,2),(.84,'react',-29,0,-6,-3),(1.2,'react',-29,0,4,5),
     (3.45,'offer',-29,0,0,-6),(4.48,'react',-29,0,-4,4),(5.14,'walk',-29,0,3,0),(5.76,'idle',0,0,0,0)),
    ((.3,'react',0,0,-6,-6),(1.24,'react',0,0,5,-8),(1.96,'react',0,0,-7,3),
     (2.57,'offer',0,0,1,3),(3.35,'offer',0,0,4,6),(4.6,'offer',0,0,6,5),
     (5.37,'cheer',0,0,-3,-2),(5.72,'idle',0,0,0,0)),
    ((.29,'walk',0,0,3,0),(.85,'crouch',24,0,0,0),(1.02,'leap',24,4,5,-5),
     (1.39,'wall-a',50,16,0,0),(3.77,'wall-b',50,84,0,0),(3.94,'leap',47,89,-8,0),
     (4.34,'act',3,99,-18,0),(4.9,'crouch',-20,0,0,0),(5.3,'walk',-20,0,4,2),(5.84,'idle',0,0,0,0)),
    ((.25,'crouch',0,0,0,0),(.53,'leap',0,4,-4,0),(1.12,'act',-68,59,25,0),
     (4.55,'leap',68,59,-25,0),(4.86,'leap',41,73,-8,0),(5.34,'crouch',0,0,0,0),
     (5.69,'idle',0,0,0,0)),
),
'thanos':(
    ((.38,'offer',0,0,5,7),(1.35,'react',0,0,-4,-6),(2.56,'snap',0,0,-3,-9),
     (2.69,'snap',0,0,4,2),(3.45,'offer',0,0,2,1),(4.88,'react',0,0,-5,-8),
     (5.42,'idle',0,0,0,0)),
    ((.33,'walk',0,0,3,0),(1.05,'offer',26,0,6,12),(1.72,'offer',26,0,8,12),
     (2.25,'offer',26,0,-7,-6),(3.18,'react',26,0,-8,-9),(4.54,'offer',26,0,5,3),
     (5.12,'walk',25,0,-3,0),(5.77,'idle',0,0,0,0)),
    ((.45,'offer',0,0,5,3),(1.46,'react',0,0,-5,-9),(2.23,'offer',0,0,5,6),
     (3.25,'react',0,0,-7,-3),(4.09,'snap',0,0,1,0),(5.18,'idle',0,0,0,3)),
    ((.39,'react',0,0,-4,-9),(.96,'snap',0,0,1,-6),(1.38,'cheer',0,0,5,2),
     (1.82,'act',0,26,-11,-8),(2.55,'act',43,65,8,2),(3.18,'cheer',76,0,5,10),
     (3.72,'react',76,0,-4,-9),(4.68,'walk',76,0,-2,-7),(5.8,'idle',0,0,0,0)),
),
'batman':(
    ((.24,'walk',0,0,3,8),(.95,'offer',18,0,8,12),(2.55,'react',27,0,4,15),
     (3,'walk',36,0,5,9),(3.58,'cheer',57,0,1,10),(4.31,'react',58,0,-9,-10),
     (4.98,'walk',52,0,-3,2),(5.7,'idle',0,0,0,0)),
    ((.45,'offer',0,0,5,-5),(1.4,'react',5,0,-5,-10),(2.09,'walk',11,0,4,0),
     (2.68,'offer',34,0,4,-6),(3.17,'react',33,0,-8,8),(3.84,'cheer',39,0,5,9),
     (4.4,'offer',44,0,3,-5),(5.12,'walk',35,0,-3,0)),
    ((.43,'offer',0,0,0,-1),(1.52,'react',9,0,7,5),(2.32,'offer',5,0,-4,4),
     (3.28,'react',12,0,6,-7),(4.12,'offer',8,0,3,4),(4.78,'cheer',5,0,0,6),
     (5.19,'react',3,0,-2,-1)),
    ((.46,'react',0,0,-6,-13),(1.1,'cheer',-7,0,2,3),(1.58,'act',-16,40,-11,-8),
     (2.55,'act',23,77,-5,-2),(3.44,'act',89,47,12,9),(3.93,'cheer',103,0,8,10),
     (4.49,'react',95,0,-9,-13),(4.84,'walk',82,0,-7,-3)),
),
'princess-leia':(
    ((.24,'walk',0,0,2,1),(.97,'offer',22,0,4,-8),(1.88,'cheer',19,0,-5,-16),
     (2.56,'offer',25,0,3,-4),(3.25,'cheer',20,0,-5,-14),(4,'offer',27,0,6,6),
     (4.66,'act',29,0,2,4),(5.22,'walk',22,0,-4,-1)),
    ((.46,'act',3,0,4,9),(1.31,'offer',0,0,2,3),(2.11,'react',-6,0,-9,6),
     (2.52,'walk',5,0,6,5),(3.38,'offer',62,0,4,9),(3.91,'react',64,0,2,11),
     (4.53,'cheer',55,0,-7,-8),(5.02,'walk',49,0,-4,2)),
    ((.48,'offer',0,0,2,3),(1.63,'cheer',4,0,-6,-15),(2.27,'offer',11,0,7,8),
     (3.05,'cheer',4,0,-8,-14),(3.76,'act',12,0,0,8),(4.63,'cheer',8,0,-4,-10),
     (5.22,'offer',0,0,1,-6)),
    ((.37,'walk',0,0,3,3),(1.2,'act',19,0,1,12),(1.95,'offer',14,0,4,5),
     (2.74,'cheer',8,0,-6,-11),(3.94,'cheer',-5,0,-8,-15),(4.62,'react',-9,0,-4,-12),
     (5.16,'offer',-5,0,4,-4)),
),
'r2-d2':(
    ((.27,'walk',0,0,5,0),(.98,'act',24,0,7,4),(1.94,'idle',16,0,-4,0),
     (2.6,'act',22,0,4,3),(3.22,'react',13,4,-8,0),(3.55,'act',18,0,5,0),
     (4.29,'cheer',22,0,-4,-5),(5.12,'walk',18,0,-3,0)),
    ((.35,'act',-4,0,4,-3),(1.19,'react',-9,0,-8,4),(1.85,'walk',5,0,5,0),
     (2.32,'act',32,0,8,7),(3.05,'react',30,0,-11,6),(3.78,'act',36,0,5,-5),
     (4.6,'cheer',40,0,-5,0),(5.11,'walk',28,0,-3,0)),
    ((.39,'walk',0,0,3,0),(1.02,'act',16,0,6,1),(1.9,'idle',8,0,-7,-6),
     (2.7,'act',15,0,8,4),(3.5,'idle',9,0,-7,-8),(4.11,'act',14,0,6,5),
     (4.74,'cheer',8,0,-6,0),(5.33,'walk',6,0,-3,0)),
    ((.6,'act',0,0,3,3),(1.28,'walk',-10,0,-4,-4),(1.82,'act',-20,0,-9,-10),
     (3.39,'act',-15,0,-4,-8),(4.76,'react',-8,0,4,5),(5.32,'walk',-19,0,-8,0)),
),
'marty-mcfly':(
    ((.44,'offer',0,0,4,9),(1.25,'react',6,0,-7,6),(1.76,'give',10,0,7,3),
     (2.19,'pull',7,0,-7,3),(2.94,'offer',4,0,6,5),(4.29,'listen',4,0,-4,4),
     (4.87,'offer',1,0,-7,-7),(5.44,'idle',0,0,2,0)),
    ((.57,'listen',0,0,6,8),(1.15,'react',-8,0,-9,-7),(1.48,'walk',-3,0,8,4),
     (2.54,'act',54,23,1,-3),(3.21,'act',88,13,9,5),(3.69,'pull',98,0,6,7),
     (4.31,'react',81,0,-7,6),(4.7,'walk',66,0,-8,-3)),
    ((.25,'offer',0,0,4,3),(1.4,'walk',4,0,6,4),(2.28,'give',37,0,9,9),
     (2.66,'cheer',48,28,-9,-11),(3.16,'listen',52,0,-6,-11),(3.94,'offer',51,0,-5,-6),
     (4.58,'walk',55,0,-3,6),(5.26,'offer',13,0,4,5)),
    ((.49,'listen',0,0,4,8),(1.05,'offer',13,0,7,6),(1.83,'react',6,0,-7,-7),
     (2.55,'offer',6,0,-4,-11),(3.45,'listen',10,0,6,-6),(4.18,'pull',-5,0,-9,-7),
     (4.9,'react',-2,0,-4,-5),(5.45,'idle',0,0,2,0)),
),
'walter-white':(
    ((.36,'act',2,0,2,3),(.94,'offer',3,0,4,2),(2.09,'give',10,0,6,8),
     (2.6,'offer',6,0,-4,2),(3.48,'act',11,0,5,-6),(4.31,'listen',7,0,-6,-8),
     (4.94,'cheer',6,0,-1,-7),(5.39,'act',0,0,2,0)),
    ((.41,'walk',0,0,4,4),(1.04,'offer',19,0,6,6),(1.98,'react',12,0,-8,-9),
     (2.6,'act',8,0,-7,-11),(3.53,'pull',-2,0,-11,-13),(4.08,'give',10,0,8,6),
     (4.76,'listen',17,0,8,10),(5.22,'walk',13,0,-3,0)),
    ((.48,'walk',0,0,4,4),(.96,'offer',18,0,6,4),(1.46,'pull',9,0,-8,-4),
     (1.83,'give',16,0,6,5),(2.71,'act',7,0,3,8),(3.4,'listen',14,0,8,10),
     (4.45,'react',6,0,-6,4),(5.1,'walk',11,0,-4,0)),
    ((.38,'act',0,0,4,6),(1.25,'give',16,0,6,1),(2.15,'react',10,0,-6,-8),
     (2.83,'pull',-4,0,-9,-12),(3.39,'act',-2,0,-6,-8),(4.49,'offer',11,0,5,-7),
     (5.21,'walk',8,0,-2,4)),
),
'jesse-pinkman':(
    ((.33,'walk',0,0,4,2),(.86,'offer',17,0,7,1),(1.74,'give',24,0,3,-6),
     (2.33,'offer',17,0,8,5),(3.09,'give',23,0,2,-6),(3.85,'pull',13,0,-6,6),
     (4.42,'react',5,0,-6,-7),(5.05,'cheer',1,0,-3,0)),
    ((.48,'listen',0,0,5,9),(1.29,'react',-6,0,-6,6),(1.91,'offer',4,0,8,4),
     (2.52,'walk',10,0,7,1),(3.15,'pull',54,0,-9,8),(3.91,'give',67,0,6,6),
     (4.48,'cheer',54,0,-6,-6),(4.94,'walk',49,0,-7,0)),
    ((.23,'walk',0,0,4,0),(.86,'offer',21,0,7,2),(2.13,'listen',17,0,4,-6),
     (2.97,'react',15,0,-7,5),(3.85,'offer',23,0,6,6),(4.59,'cheer',15,0,-6,-6),
     (5.2,'walk',12,0,-3,1)),
    ((.44,'walk',0,0,5,4),(.94,'offer',17,0,7,2),(1.46,'listen',8,0,-6,-5),
     (2.12,'wave',-6,0,-7,4),(2.97,'cheer',12,0,6,-3),(3.85,'pull',-8,0,-7,5),
     (4.68,'cheer',5,0,6,-5),(5.35,'listen',0,0,-5,3)),
),
'saul-goodman':(
    ((.44,'act',0,0,2,1),(.92,'offer',9,0,3,3),(1.95,'give',13,0,7,6),
     (2.53,'react',6,0,-7,-7),(3.15,'offer',9,0,5,3),(4.12,'listen',12,0,7,9),
     (4.76,'cheer',5,0,-5,-6),(5.31,'act',0,0,0,1)),
    ((.45,'act',0,0,4,6),(1.28,'react',-6,0,-9,-8),(1.99,'walk',13,0,6,-4),
     (2.78,'give',59,0,7,5),(3.38,'pull',56,0,-8,1),(3.98,'offer',62,0,4,-4),
     (4.6,'wave',54,0,-5,-6),(4.95,'walk',41,0,-4,-1)),
    ((.44,'act',0,0,1,2),(1.06,'offer',20,0,5,-5),(1.42,'pull',13,0,-9,6),
     (2.25,'listen',7,0,-5,-8),(3.44,'react',12,0,6,4),(4.31,'cheer',4,0,-6,-6),
     (4.94,'act',8,0,2,0)),
    ((.34,'walk',0,0,3,2),(1.25,'act',26,0,4,6),(1.94,'offer',28,0,3,-5),
     (2.63,'cheer',21,0,-6,-9),(3.6,'wave',13,0,5,-3),(4.39,'act',18,0,9,7),
     (5.1,'wave',6,0,-5,-3)),
),
}


def _wall_crawl(s,t):
    parts,unit=s.body.c.parts,s.body.u
    if not parts or 'wall-crawl' not in parts.motion:
        if 1.39<=t<3.77:
            step=(t-1.39)*6/2.38
            s.pose='wall-a' if int(step)%2==0 else 'wall-b'
            s.bob-=1.6*sin(2*pi*step)
        return
    # Align the same wall plane to the tower on either side of the character.
    edge=76-parts.box['wall-a'].right()*unit
    if t<1.39:
        s.dx=lerp(24,edge,ease(t,1.02,1.39))
        if t>1.16:
            s.pose=wall_contact(parts,0)
            s.lean=0
        return
    s.dx=edge
    s.lean=0
    cycles=2*clamp((t-1.59)/1.94)
    s.pose,rise=wall_pose(parts,cycles)
    s.bob=-16-rise*unit
    if t<1.59:
        s.pose=wall_contact(parts,.5*ease(t,1.39,1.59))
    elif 3.53<=t<3.77:
        s.pose=wall_contact(parts,.5+.5*ease(t,3.53,3.77))
    elif t>=3.77:
        s.pose=wall_contact(parts,1-ease(t,3.77,3.94))
        u=ease(t,3.94,4.34)
        s.dx=lerp(edge,3,u)
        s.bob=lerp(s.bob,-99,u)
        if t>4.04:
            s.pose='act'
            s.lean=-18*u


def animate(s,t):
    if s.actor=='thor':return thor_stories.animate(s,t)
    if s.actor=='superman':return super_stories.animate(s,t)
    if s.actor=='doctor-strange':return strange_stories.animate(s,t)
    if s.actor=='scarlet-witch':return scarlet_stories.animate(s,t)
    if s.actor=='doctor-doom':return doom_stories.animate(s,t)
    start=(0,'idle',0,0,0,0)
    for end in (*CUES[s.actor][s.slot],(5.95,'idle',0,0,0,0)):
        if t<end[0]:break
        start=end
    u=ease(t,start[0],end[0]) if end!=start else 1
    s.pose=start[1]
    s.dx=lerp(start[2],end[2],u)
    s.bob=-lerp(start[3],end[3],u)
    s.lean=lerp(start[4],end[4],u)
    s.nod=lerp(start[5],end[5],u)
    walking=s.pose=='walk'
    s.phase=s.dx*.28 if walking else t*7
    amp=gate(t,.04,5.96)
    s.look=amp*(.78+.18*sin(t*4))
    s.swing=amp*((10 if walking else 4)*sin(s.phase))
    if walking:
        s.bob-=2.5*abs(sin(s.phase*.5))
        s.lean+=1.5*sin(s.phase)
    if s.actor=='spider-man-stark':
        if s.slot==2 and 1.02<=t<4.34:
            _wall_crawl(s,t)
        elif s.slot==3 and 1.12<=t<4.55:
            # Three half-swings. Slow at the apex, fastest at the lowest point.
            phase=3*pi*(t-1.12)/(4.55-1.12)
            a=-.885*cos(phase)
            s.dx=88*sin(a)
            s.bob=88*cos(a)-115
            s.lean=-28*a
            parts=s.body.c.parts
            if parts:
                s.pose=sample(parts,SWING,(20-6*cos(phase)-2*sin(phase))/35,s.pose)
        if s.pose=='crouch':s.squash=.13*recoil(t-start[0])
    elif s.actor=='thanos':
        beat=(2.56,1.72,4.09,3.18)[s.slot]
        s.squash=.12*recoil(t-beat)
        s.swing+=gate(t,.6,5.1)*6*sin(t*4)
    elif s.actor=='batman' and s.slot==3:
        s.squash=.13*gate(t,.8,1.26,.17)+.15*recoil(t-3.93)
    elif s.actor=='r2-d2':
        s.nod+=amp*6*sin(5*t)
        if s.slot==1:
            for beat in (1.48,2.99,4.36,4.64):
                s.bob-=12*max(0,sin(pi*clamp((t-beat)/.27)))
                s.squash+=.13*recoil(t-beat-.27)
    elif s.actor=='marty-mcfly' and s.slot==2:
        jump=clamp((t-2.28)/.88)
        s.bob-=.35*(s.bob+114*jump*(1-jump))
        s.swing+=gate(t,.3,1.85)*18*sin(t*8)
        s.squash=.14*gate(t,2,2.4,.15)+.17*recoil(t-3.16)
    elif s.actor=='jesse-pinkman':
        if s.slot==0:s.swing+=17*gate(t,.8,3.85)*sin(t*5.6)
        if s.slot==3:
            a=gate(t,1.3,5.5)
            s.bob-=11*a*abs(sin((t-1.4)*pi*2))
            s.nod+=a*11*sin(t*4*pi)
            s.lean+=a*5*sin(t*2*pi)
            s.swing+=a*22*sin(t*4*pi)
    elif s.actor=='saul-goodman' and s.slot==3:
        s.nod+=12*gate(t,4.06,4.87,.36)
        s.swing+=20*gate(t,2.4,4.3)*sin(t*9)


def paint(p,s,t):
    draw(p,s,t,False)


def behind(p,s,t):
    draw(p,s,t,True)


def draw(p,s,t,back):
    f=_PAINTERS[s.actor]
    p.save()
    try:
        p.setOpacity(p.opacity()*gate(t,.02,5.97,.32))
        p.translate(-s.dx,s.floor-s.bob)
        x,y=s.hand()
        f(p,t,s.slot,(x+s.dx,y+s.bob-s.floor),back)
    finally:
        p.restore()


def _silk(p,hand,target,progress=1.,slack=0.):
    if progress<=0:return
    hx,hy=hand
    x,y=arc(hand,target,progress,0)
    # The wave disappears at impact, leaving a taut strand.
    bow=slack+10*sin(progress*pi)
    pts=[hand,((hx+x)/2,(hy+y)/2+bow,x,y)]
    path(p,pts,None,col(NIGHT,.58),2.3)
    path(p,pts,None,WHITE,1.15)
    dot(p,x,y,1.85,ICE)


def _kitten(p,t,x,y):
    place(p,x,y,4*sin(5*t))
    fur='#f3a45e'
    path(p,[(6,7),(19,9,15,-1,16+2*sin(6*t),-4)],None,fur,3.4)
    oval(p,0,3,8,8,fur,NIGHT)
    oval(p,0,5,4.8,5,CREAM)
    for i in (-1,1):
        path(p,[(i*9,-7),(i*9,-17),(i*2,-11)],fur,NIGHT)
        oval(p,i*5,10,3,1.8,CREAM,NIGHT,.6)
    oval(p,0,-6,10,8,fur,NIGHT)
    for i in (-1,1):
        dot(p,i*4,-7,1.74,INK)
        dot(p,i*4-.4,-7.5,.51,WHITE)
        oval(p,i*2,-3,2.5,1.8,CREAM)
    dot(p,0,-4,1.25,'#8a3d48')
    p.restore()


def _tower(p,x,height,width):
    brush(p,gradient(-height,0,'#425578','#17213a'),INK)
    p.drawRoundedRect(QRectF(x,-height,width,height),2,2)
    tile(p,x-2,-height-3,width+4,5,1,'#8797b1',NIGHT)
    for j in range(int(height/14)):
        for i in range(int(width/10)):
            lit=(3*i+j*7+height)%5<2
            tile(p,x+3+10*i,-height+6+14*j,4.5,6,1,GOLD if lit else '#1b2b47')


def _spider_man(p,t,k,hand,back):
    if k==0:
        if back:return
        x,y=78,-77
        wind=gate(t,1.16,4.99,.41)
        _silk(p,hand,(x,y),ease(t,.88,1.2)*ease(t,4.97,4.63),4*sin(9*t))
        if wind:
            place(p,x,y,3*sin(t*4),wind*5.7)
            cobweb(p,t-1.13)
            p.restore()
            stars(p,t,x,y,38,34,ICE,8)
    elif k==1:
        fall=clamp((t-.84)/1.18)
        catch=ease(t,2.06,3.14)
        x,y=arc((123-36*fall,-139+99*fall**2), (hand[0],hand[1]-12),catch,36)
        if back:
            place(p,0,0,opacity=gate(t,.05,5.6,.5))
            _tower(p,104,124,41)
            p.restore()
            return
        _silk(p,hand,(x,y+7),ease(t,1.59,1.98)*ease(t,2.91,2.58))
        if 1.94<t<3.1:
            place(p,x,y+7,0,1.7,gate(t,1.94,3.1))
            cobweb(p,2.2)
            p.restore()
        if t<5.35:
            place(p,0,0,opacity=ease(t,5.35,4.87))
            _kitten(p,t,x,y)
            p.restore()
        burst(p,x,y-10,t-3.24,GOLD,28,9)
    elif k==2:
        if back:
            place(p,0,0,opacity=gate(t,.02,5.64,.56))
            _tower(p,76,175,56)
            line(p,76,-173,76,0,ICE,1.6)
            p.restore()
        elif 1.39<=t<3.77 and hand[0]>74:
            sparkle(p,76,hand[1],3.7,ICE)
        elif 3.77<=t<4.45:
            burst(p,76,-171,t-3.79,WHITE,25,9)
    elif k==3:
        if back:
            place(p,0,0,opacity=gate(t,.02,5.94,.51))
            for x,h,w in [(-142,69,29),(-113,37,37),(-76,55,29),(-47,28,49),
                          (2,44,37),(39,26,49),(88,73,30),(118,53,26)]:
                _tower(p,x,h,w)
            dot(p,99,-153,16,CREAM)
            stars(p,t,0,-135,128,46,WHITE,12)
            p.restore()
        elif .53<=t<4.55:
            _silk(p,hand,(-38,-194),ease(t,.53,1.03))
            sparkle(p,-38,-194,4,ICE)
        elif 5.34<=t<5.95:
            burst(p,0,-4,t-5.34,ICE,36,13)


def _thanos(p,t,k,hand,back):
    hx,hy=hand
    if k==0:
        # Draw the far half of the orbit first. All six paths meet the glove at the snap.
        gather=ease(t,1.52,2.56)
        scatter=ease(t,2.56,4.26)
        for i,c in enumerate(STONES):
            a=i*pi/3+2.4*t
            if (sin(a)<0)!=back:continue
            x=lerp(76*cos(a),hx,gather)
            y=lerp(-60+24*sin(a)+12*cos(a),hy,gather)
            x=lerp(x,102*cos(a),scatter)
            y=lerp(y,-67+53*sin(a),scatter)
            flare(p,x,y,15,c,.85)
            ball(p,x,y,4.8*(1-scatter),c)
            sparkle(p,x,y,scatter*8,c)
        if not back:
            burst(p,hx,hy,t-2.56,GOLD,55,22)
    elif k==1:
        if back:return
        # Catch a falling moon and give it a small satellite.
        caught=ease(t,.26,1.72)
        lift=ease(t,1.85,2.9)
        x=lerp(162,hx,caught)
        y=lerp(-134,hy-11,caught*caught)
        x,y=lerp(x,97,lift),lerp(y,-79,lift)
        r=(9+9*lift)*ease(t,5.72,4.62)
        if r<=0:return
        ball(p,x,y,r,PURPLE)
        for dx,dy,size in ((-.45,.2,.19),(.24,-.28,.24),(.31,.5,.16)):
            dot(p,x+dx*r,y+dy*r,r*size,'#674b94')
        oval(p,x,y,2*r*lift,.73*r*lift,None,col(ICE,.6))
        ball(p,x+2*r*cos(t*5),y+.73*r*sin(t*5),r*.28*lift,ICE)
    elif k==2:
        if back:return
        tilt=19*sin(4*t)*ease(t,4.1,2.7)
        scale=2.45
        place(p,102,-35,0,scale,gate(t,.32,5.65))
        balance(p,t,tilt)
        p.restore()
        angle=tilt*pi/180
        for side,c in ((-1,BLUE),(1,RED)):
            x=102+side*7*scale*cos(angle)
            y=-35+(1+side*7*sin(angle))*scale-7
            u=ease(t,.6 if side<0 else 1.85,1.38 if side<0 else 2.65)
            if u>0:
                ball(p,*arc(hand,(x,y),u,50),7*gate(t,.62,5.65),c)
        burst(p,102,-35,t-4.09,GOLD,33,12)
    else:
        if not back:
            burst(p,hx,hy,t-.96,PURPLE,38,12,.4)
            burst(p,76,-4,t-3.18,GOLD,43,19)
            return
        stars(p,t,19,-85,141,60,ICE,24)
        # The leap traces a crown and the landing lights its points.
        points=((-93,-87),(-103,-136),(-57,-104),(-22,-155),(14,-104),(58,-136),(48,-87),(-93,-87))
        for i,(a,b) in enumerate(zip(points,points[1:])):
            u=ease(t,1.08+i*.26,1.34+i*.26)
            if not u:continue
            line(p,*a,lerp(a[0],b[0],u),lerp(a[1],b[1],u),CREAM,1.6)
            sparkle(p,*a,4+4*ease(t,3.18,3.53),STONES[i%6])


def _batman(p,t,k,hand,back):
    if k==0:
        if back:
            # Tiny inked tracks resolve into a trail as each one comes under the lens.
            for i in range(6):
                a=gate(t,.35+.38*i,5.57)
                place(p,49+17*i,-5-(i%2)*9,-50,1,a)
                oval(p,0,0,4,3,GOLD)
                for j in (-1,0,1):dot(p,3.5*j,-6+abs(j),1.45,CREAM)
                p.restore()
            return
        x,y=hand
        if t<2.66:
            place(p,x+11,y-12,8*sin(5*t),1.4,gate(t,.92,2.53))
            lens(p,t)
            p.restore()
        # A very small black kitten was hiding in the cardboard box.
        a=ease(t,3.45,3.83)+.23*recoil(t-3.74)
        tile(p,132,-30,43,29,3,'#c67e48','#623842')
        place(p,153,-18-25*a,-7*sin(3.9*t),.6+.4*a)
        for j in (-1,1):
            path(p,[(j*14,-1),(j*14,-16),(j*3,-9)],INK)
            path(p,[(j*11,-4),(j*12,-12),(j*6,-8)],PINK)
        oval(p,0,0,15,13,INK,'#45547b')
        eyes(p,t,-2,0,6,2.1,GOLD)
        dot(p,-2,4,1.5,PINK)
        for j in (-1,1):
            for n in (-1,1):line(p,j*8,4+n,j*18,4+n*3,CREAM,.75)
        p.restore()
        tile(p,131,-31,45,31,2,'#de9859','#734839')
        tile(p,148,-31,9,31,1,'#ffcf87')
        for j in (-1,1):
            place(p,153+22*j,-31,-130*j*a)
            tile(p,-21 if j>0 else 0,-2,21,4,1,'#ffd08b','#744238')
            p.restore()
        burst(p,151,-53,t-3.75,PINK,23,12,.73,'heart')
    elif k==1:
        if back:
            line(p,124,-3,124,-82,INK,7)
            line(p,124,-3,124,-82,'#67759c',2)
            tile(p,105,-87,38,7,3,INK,'#8f9bc1')
            tile(p,110,-7,29,7,3,INK)
            tile(p,111,-83,26,18,5,INK)
            lit=gate(t,.58,2.95)*(.85+.15*sin(11*t))+gate(t,3.77,5.62)
            flare(p,124,-75,56,GOLD,lit)
            tile(p,114,-81,20,12,3,col(CREAM,lit))
            return
        # A dozing owl drops off the lamp, wakes up and flaps back to its perch.
        a=clamp((t-2.91)/.52)
        fly=ease(t,3.4,4.7)
        y=-103+80*(a*a-fly)
        x=124-34*sin(pi*fly)-13*(a-fly)
        place(p,x,y,-21*sin(pi*(a-fly))+5*sin(5*t))
        for j in (-1,1):
            place(p,j*11,0,j*(28+gate(t,3.25,4.83)*65*(1+sin(26*t))))
            oval(p,0,4,5,11,'#965342',INK)
            p.restore()
            path(p,[(j*4,-10),(j*13,-18),(j*13,-5)],'#b46847')
        oval(p,0,0,14,17,'#a46043',INK)
        oval(p,0,5,10,10,'#f6c38c')
        for j in (-1,1):dot(p,j*6,-4,7,CREAM)
        if 1.04<t<3.06:
            for j in (-1,1):ring(p,j*6,-5,3.7,INK,1.5,203,130)
        else:eyes(p,t+.3,0,-4,6,2.6)
        path(p,[(-3,0),(3,0),(0,4)],GOLD)
        p.restore()
        burst(p,109,-23,t-3.43,GOLD,23)
    elif k==2:
        if back:return
        # The brass puck must round each corner before it can reach the exit.
        stops=[(60,-74),(60,-32),(82,-32),(82,-74),(105,-74),(105,-18),
               (148,-18),(148,-50),(127,-50),(127,-75),(150,-75)]
        place(p,106,-45,3*sin(t*5))
        p.translate(-106,45)
        tile(p,42,-93,128,92,12,NIGHT,'#d9a771')
        tile(p,48,-87,116,80,8,'#273653','#636d87')
        u=10*clamp((t-.57)/3.9)
        for a,b in zip(stops,stops[1:]):line(p,*a,*b,INK,13)
        x,y=stops[0]
        for i,(a,b) in enumerate(zip(stops,stops[1:])):
            if u<i:break
            x,y=arc(a,b,smooth(u-i),0)
            line(p,*a,x,y,GOLD,2)
        ring(p,*stops[-1],8,MINT,2)
        ball(p,x,y,5.6,CREAM)
        burst(p,150,-75,t-4.47,MINT,28)
        p.restore()
    elif back:
        moon=ease(t,.25,2.93)
        x,y=93,-34-87*moon
        flare(p,x,y,53,ICE,.7)
        dot(p,x,y,24,gradient(y-25,y+20,WHITE,'#90cdff'))
        for a,b,r in ((-10,-6,4),(6,11,5),(-4,15,2)):dot(p,x+a,y+b,r,col(BLUE,.33))
        stars(p,t,27,-112,120,39,ICE,22)
        for layer in range(2):
            for i in range(9):
                x=-101+30*i+13*layer
                h=(45+23*sin(2.1*i+layer)+26*(1-layer))*ease(t,.16+.112*i,.94+.112*i)
                if h<1:continue
                tile(p,x,-h,28,h,2,('#384e7b','#141e37')[layer])
                if i%3==0:line(p,x+10,-h,x+10,-h-13,INK,1.5)
                for j in range(int(h//11)):
                    for m in range(3):
                        if (j*7+m+i)%4:tile(p,x+5+7*m,5-h+10*j,3.5,4,1,col(GOLD if layer else ICE,.74))
        for i in range(6):
            u=clamp((t-1.9-i*.13)/2.73)
            x,y=155-248*u,-104-17*sin(6*u+i)
            if 0<u<1:
                for j in (-1,1):
                    path(p,[(x,y),(x+j*5,y-10*sin(18*t+i),x+10*j,y-3)],None,INK,2)
    else:
        burst(p,104,-8,t-3.92,GOLD,25)


def _princess_leia(p,t,k,hand,back):
    if k==0:
        if back:
            oval(p,113,-9,63,9,col(NIGHT,.85),ICE)
            oval(p,113,-10,49,4,None,BLUE)
            for i in range(6):
                x=69+18*i
                flare(p,x,-10,9,ICE,.45+.32*sin(t*10-i))
                dot(p,x,-10,1.6,ICE)
            return
        for i,c in enumerate((ICE,PINK,GOLD)):
            u=ease(t,.31+1.06*i,2.52+1.06*i)
            x,y=arc((174,-109+6*i),(81+32*i,-18),u,25)
            x-=36*sin(pi*u)
            place(p,x,y,-18*sin(6*u),.33+.67*u,gate(t,.29+.99*i,5.66))
            plume=sin(u*pi)
            flare(p,0,9,23,c,plume)
            path(p,[(-4,7),(0,7+plume*(18+5*cos(30*t))),(4,7)],c)
            path(p,[(-14,7),(-6,-3),(0,-13),(6,-3),(14,7)],'#d0dff1',INK)
            oval(p,0,0,6,10,gradient(-10,10,WHITE,'#818fae'),INK)
            dot(p,0,-3,4,c,INK)
            line(p,-5,6,5,6,c,2.5)
            p.restore()
            burst(p,x,y+3,t-2.52-i*1.06,c,15,10)
    elif k==1:
        if back:return
        # A furry moonling runs away with the award. It ends up earning it.
        reach=ease(t,.42,1.87)
        flee=ease(t,2,3.38)
        x=163-125*reach+81*flee
        y=-16-26*sin(pi*reach)-15*abs(sin(2*pi*flee))-12*gate(t,4.31,4.77)
        place(p,x,y,8*sin(11*t))
        for j in (-1,1):
            oval(p,j*7,12,5,3.4,'#99655e')
            oval(p,j*14,-8,8,9,'#a36147',INK)
            ring(p,j*14,-8,4.6,'#efae79',1,50,290)
        oval(p,0,0,16,15,gradient(-16,15,CREAM,'#eda375'),INK)
        eyes(p,t,-1,-2,6,2.3)
        dot(p,-1,1,1.8,'#824d58')
        p.restore()
        u=ease(t,1.68,2.22)
        m,n=arc((hand[0],hand[1]-8),(x,y+8),u,12)
        place(p,m,n,8*sin(7*t),.78,gate(t,1.22,5.47))
        path(p,[(-5,-10),(0,0),(5,-10)],None,PINK,2.8)
        ball(p,0,0,7,GOLD)
        sparkle(p,0,0,5)
        p.restore()
        burst(p,x,y-19,t-4.42,PINK,25,13,.72,'heart')
    elif k==2:
        if back:return
        # Two miniature worlds must meet the bright pair of docking guides.
        x,y=101,-64
        a=7*pi*ease(t,.38,4.51)
        flare(p,x,y,69,BLUE,.27)
        for j,c in ((1,ICE),(-1,PINK)):
            place(p,x,y,j*34)
            oval(p,0,0,66,25,None,col(c,.75),1.5)
            for i in range(9):
                u=j*(a-.09*i)
                dot(p,66*cos(u)*j,25*sin(u),2-i*.19,col(c,.8-.07*i))
            dx,dy=66*cos(a)*j,25*sin(a)*j
            flare(p,dx,dy,22,c,.73)
            ball(p,dx,dy,9,c)
            ring(p,-66*j,0,13,c,1.7,40+t*80,265)
            burst(p,-66*j,0,t-4.42,c,22)
            p.restore()
        place(p,x,y,a*180/pi,.93)
        compass(p,t)
        p.restore()
    elif back:
        # A ribbon of aurora moves across a soft field of stars.
        place(p,0,0,opacity=gate(t,1.55,5.8,.85))
        stars(p,t,0,-102,157,53,ICE,24)
        wave=[(-153+i*4.8,-92+16*sin(i*.16+1.9*t)+7*cos(i*.33-t)) for i in range(65)]
        for z,ink in ((1,PURPLE),(.68,BLUE),(.39,MINT),(.12,ICE)):
            edge=[(x+11*z,y-z*(35+16*cos(i*.22-3*t))) for i,(x,y) in enumerate(wave)]
            path(p,wave+edge[::-1],gradient(-73,-153,col(ink,.49),col(ink,0)))
        path(p,wave,None,col(MINT,.56),1.4)
        p.restore()
    else:
        for i in range(7):
            x=-108+i*43
            if abs(x)<35:continue
            u=ease(t,.64+.26*(6-i),1.9+.26*(6-i))
            if not u:continue
            y=-(24+18*(i%3))*u
            x2=x+sin(t*2+i)*6
            path(p,[(x,0),(x+6,-17*u,x2,y)],None,MINT,2)
            for j in range(6):
                place(p,x2,y,60*j+9*t,u)
                path(p,[(0,0),(-6,-9),(0,-18),(6,-9)],gradient(0,-18,PURPLE,ICE),WHITE,.7)
                p.restore()
            ball(p,x2,y,4,GOLD)
            burst(p,x2,y,t-(1.9+.26*(6-i)),MINT,17)


def _r2_d2(p,t,k,hand,back):
    if k==0:
        if back:return
        # A tiny solar station powers on, one panel at a time.
        x=126
        tile(p,x-35,-44,70,43,6,INK,'#7292bc')
        for i in range(3):
            a=ease(t,1.28+.81*i,1.86+.81*i)
            tile(p,x-29+i*20,-38,17,30,3,'#314b6d')
            if a:tile(p,x-29+i*20,-8-30*a,17,30*a,3,MINT)
        u=ease(t,.47,1.34)*ease(t,5.27,4.61)
        a,b=hand[0]+8,hand[1]+24
        c,d=lerp(a,90,u),lerp(b,-23,u)
        for ink,w in ((NIGHT,5),(BLUE,2.4)):
            path(p,[(a,b),(a+9,1,c-16,1,c,d)],None,ink,w)
        tile(p,c-8,d-4,10,8,2,ICE,INK)
        place(p,x,-73,0,1.52,gate(t,3.17,5.68))
        flare(p,0,0,24,MINT,.72)
        power_cell(p,t)
        p.restore()
        burst(p,x,-73,t-3.34,MINT,35)
    elif k==1:
        if back:return
        # A rubber duck copies the droid's beeps, then trades hopping patterns.
        hops=(.73,2.18,3.65,3.94)
        u=sum(clamp((t-v)/.39) for v in hops)
        x=151-21*u
        y=-16-27*abs(sin(u*pi))
        place(p,x,y,-10*sin(u*pi*2)+3*sin(t*5))
        path(p,[(-15,0),(-16,23,17,20,20,-6),(12,1),(3,-6)],
             gradient(-5,15,CREAM,GOLD,'#df8534'),INK)
        dot(p,-7,-5,11,GOLD,INK)
        tile(p,-22,-5,11,5,2,RED,INK)
        dot(p,-11,-9,2,INK)
        dot(p,-11.5,-9.5,.67,WHITE)
        oval(p,5,5,8,4,'#ef9933',CREAM)
        p.restore()
        for j,beats in enumerate((hops,(1.48,2.99,4.36,4.64))):
            for beat in beats:
                u=clamp((t-beat)/.58)
                if 0<u<1:
                    a,b=(x-21,y-6) if not j else hand
                    ring(p,a,b,6+22*u,col((GOLD,ICE)[j],1-u),2.3,148 if not j else -32,64)
    elif k==2:
        if back:return
        tile(p,48,-106,115,105,17,'#243657','#7adfff')
        tile(p,54,-100,103,87,13,NIGHT,PURPLE)
        stops=[(144,-27),(144,-81),(110,-65),(73,-79),(62,-41),(95,-33),
               (120,-83),(142,-27),(86,-62),(67,-28),(110,-65),(133,-45),(111,-17)]
        u=(len(stops)-1)*clamp((t-.78)/3.82)
        for i,c in ((2,ICE),(3,PINK),(6,GOLD),(11,MINT)):
            x,y=stops[i]
            pulse=gate(u,i-.25,i+.5,.24)
            flare(p,x,y,22,c,.28+.6*pulse)
            dot(p,x,y,8+3*pulse,INK,c,2.1)
            ball(p,x,y,4,c)
            burst(p,x,y,(u-i)*.31,c,18,8,.37)
        for i in range(2):
            a=gate(u,(5,7)[i]-.42,(5,7)[i]+.49,.27)
            line(p,68+i*74,-25,96+i*18,-18-17*a,(PINK,ICE)[i],6)
        for i in range(9,-1,-1):
            v=max(0,u-i*.053)
            j=min(len(stops)-2,int(v))
            x,y=arc(stops[j],stops[j+1],v-j,6)
            dot(p,x,y,4.4-.34*i,col(ICE,.95-.085*i))
        burst(p,111,-19,t-4.63,GOLD,24)
    elif back:
        a=gate(t,.57,5.58,.72)
        place(p,0,0,opacity=a)
        path(p,[hand,(126,-138),(144,-24)],gradient(-143,-20,col(ICE,.12),col(BLUE,.31)))
        flare(p,*hand,29,BLUE,.8)
        for j in range(19):
            v=(t*.4+j*.241)%1
            ring(p,57+101*(j%7)/7+6*cos(j+t*2),-13-v*123,1.3+j%4,col(ICE,.6*sin(pi*v)),1)
        p.restore()
    else:
        # Swim up a projected cone, with tail flex delayed behind the body.
        for i in range(5):
            u=clamp((t-.76-i*.29)/3.48)
            if not 0<u<1:continue
            x=29+111*u
            y=-44-54*u+14*sin(6*u+i)+sin(pi*u)*(i-2)*14
            place(p,x,y,-19+11*cos(i+u*6),(.64 if i else 1.72)*sin(pi*u)**.56)
            c=(ICE,MINT,PINK,GOLD,BLUE)[i]
            flare(p,0,0,26,c,.44)
            place(p,-11,0,24*cos(11*t+i))
            path(p,[(3,0),(-9,-8),(-6,0),(-9,8)],c)
            p.restore()
            path(p,[(-13,0),(-5,-11,11,-10,14,-2),(12,9,-5,10,-13,0)],
                 gradient(-10,10,c,BLUE,ICE),WHITE,.8)
            path(p,[(-3,1),(5,11),(5,1)],c)
            dot(p,9,-3,1.3,INK)
            p.restore()


def _marty_mcfly(p,t,k,hand,back):
    if k==0:
        if back:return
        # A pencil spins the slack tape back into its cassette.
        c=ease(t,.55,1.21)
        x,y=arc(hand,(108,-57),c,13)
        place(p,x,y,5*sin(t*4),2.45)
        a=gate(t,.67,4.15,.84)
        path(p,[(-6,4),(-16,16*a,-5,25*a,2,15*a),(10,3*a,13,24*a,6,4)],
             None,'#9b6753',1.7)
        tape(p,4*t)
        place(p,4.5,0,1050*ease(t,1.6,4.12),1,gate(t,1.19,4.43,.3))
        tile(p,-.8,-13,1.6,15,.6,GOLD,INK)
        tile(p,-1,-13,2,2,.5,PINK)
        p.restore()
        p.restore()
        for i in range(4):
            u=clamp((t-3.77-i*.2)/1.33)
            if not 0<u<1:continue
            place(p,x+13*i-20+6*sin(6*u),y-15-58*u,-9,1,sin(pi*u))
            ink=(GOLD,ICE,PINK,MINT)[i]
            oval(p,0,0,4,3,ink)
            line(p,3,0,3,-12,ink,2)
            line(p,3,-12,8,-9,ink,3)
            p.restore()
    elif k==1:
        if back:return
        # Escaping clock accelerates until the alarm winds itself down.
        u=ease(t,.54,3.5)
        x=53+88*u-38*ease(t,4.31,5.72)
        y=-22-abs(sin(u*8*pi))*21
        place(p,x,y,16*sin(8*t)*gate(t,.45,4.35))
        for j in (-1,1):
            a=j*sin(14*t)*5*gate(t,.4,4)
            line(p,9*j,12,10*j+a,19,INK,3)
            oval(p,10*j+a,19,5,2.5,'#64819d',INK)
            place(p,11*j,-14,j*36+14*sin(36*t)*gate(t,.5,3.7))
            oval(p,0,0,8,5,RED,INK)
            p.restore()
        dot(p,0,0,16,CREAM,INK,2.4)
        for j in range(12):dot(p,13*cos(j*pi/6),13*sin(j*pi/6),1,INK)
        a=3+9*pi*ease(t,.2,4.02)
        line(p,0,0,11*sin(a),-11*cos(a),RED,2)
        line(p,0,0,7*sin(a/5),-7*cos(a/5),INK,2)
        dot(p,0,0,2,INK)
        p.restore()
        if .45<t<3.73:
            for j in (-1,1):
                ring(p,x,y,24+5*sin(24*t),GOLD,2,48+j*47,45)
        burst(p,x,y,t-3.74,ICE,28)
    elif k==2:
        if back:
            line(p,167,-4,167,-92,INK,7)
            line(p,167,-4,167,-92,'#acb9ce',3)
            tile(p,149,-6,34,6,3,INK)
            tile(p,157,-130,13,61,2,ICE,INK)
            tile(p,154,-118,4,23,1,RED)
            return
        if t<2.48:
            u=clamp((t-.32)/1.65)
            fall=abs(sin(3*pi*u))
            x,y=hand[0]+3,lerp(hand[1]-3,-9,fall)
        elif t<3.62:
            x,y=arc((77,-68),(136,-86),clamp((t-2.48)/1.14),53)
        else:
            u=clamp((t-3.62)/.61)
            x,y=136,-86+77*u*u
            if t>4.23:
                v=clamp((t-4.23)/1.26)
                x,y=arc((136,-9),hand,v,30)
        place(p,x,y,t*233)
        ball(p,0,0,9,'#ff8b3f')
        ring(p,0,0,9,'#613238',1.1)
        line(p,-8.6,0,8.6,0,INK,1)
        line(p,0,-8.6,0,8.6,INK,1)
        for j in (-1,1):path(p,[(-7,6*j),(0,2*j,7,6*j)],None,INK,.95)
        p.restore()
        q=7*recoil(t-3.65)
        for j in range(5):
            a=121+8*j
            line(p,a,-86,124+6*j,-62+q,WHITE,1.2)
            if j<4:line(p,a,-85,130+6*j,-62+q,ICE,1)
        line(p,116,-86,157,-86,RED,4)
        burst(p,133,-85,t-3.68,GOLD,26)
    elif back:
        # One little sapling lives through blossom, summer, autumn and snow.
        place(p,107,0,0,.1+.9*ease(t,.16,.93))
        path(p,[(-13,0),(-2,-16,-7,-47),(-24,-74),(-4,-58),(0,-92),(6,-51),
                (33,-68),(7,-42),(2,-18,13,0)],'#845043','#4e3340')
        for i in range(34):
            angle=i*2.4
            r=(i/34)**.5
            x=40*cos(angle)*r
            y=-78+35*sin(angle)*r
            u=clamp((t-3.01-.022*i)/1.19)
            ink=mix(PINK,'#68d887',ease(t-i*.018,1.16,1.56))
            ink=mix(ink,GOLD,ease(t-i*.013,2.38,2.88))
            if i%4==1:ink=mix(ink,CREAM,.39)
            place(p,x+u*(21+18*cos(10*u+i)),lerp(y,-5,u),i*96+175*u,
                  gate(t,.32+i*.01,4.51+i*.021,.36))
            oval(p,0,0,10,6,ink)
            line(p,-5,0,3,1,CREAM,.78)
            p.restore()
        for i in range(22):
            u=(t*.53+i*.223)%1
            dot(p,54*cos(4*i)+7*sin(5*u),-132+124*u,2.1*gate(t,3.8,5.67,.7),WHITE)
        p.restore()
    else:
        place(p,51,-41,-23,1,gate(t,.55,5.36))
        dot(p,0,0,12,NIGHT,ICE,1.4)
        for a in (t*13,t*4):line(p,0,0,9*sin(a),9*cos(a),GOLD,1.6)
        p.restore()


def _walter_white(p,t,k,hand,back):
    if k==0:
        if back:return
        # A ball-and-stick model rotates on its vertical axis after assembly.
        theta=3.7*ease(t,2.9,5.45)
        x,y=105,-57
        flare(p,x,y,63,MINT,.38)
        atoms=[]
        for i,c in enumerate((BLUE,CREAM,MINT,CREAM)):
            u=ease(t,.98+i*.56,1.69+i*.56)
            a=theta+i*pi*.5
            tx=x+cos(a)*42
            ty=y-9*sin(a)+26*(-1 if i%2 else 1)
            dx,dy=arc(hand,(tx,ty),u,22)
            if u:
                line(p,x,y,dx,dy,'#2a666c',5*u)
                line(p,x,y,dx,dy,ICE,2*u)
                atoms.append((sin(a),dx,dy,(9+2*sin(a))*u,c))
                burst(p,tx,ty,t-1.69-i*.56,c,15,8,.38)
        atoms.append((0,x,y,17,RED))
        for _,dx,dy,r,c in sorted(atoms):ball(p,dx,dy,r,c)
        place(p,106,-115,0,1,gate(t,3.37,5.44))
        atom(p,t)
        p.restore()
    elif k==1:
        if back:return
        a=ease(t,.69,2.75)
        u=clamp((t-3.39)/.86)
        jump=clamp((t-4.54)/.89)
        x=85-42*a+32*u+79*jump
        y=-13-88*a+88*u*u-42*sin(pi*jump)
        place(p,x,y,13*sin(4*t))
        for j in (-1,1):
            oval(p,j*10,9,6,3,'#45c274',INK)
        oval(p,0,0,14,11,'#63da84',INK)
        for j in (-1,1):
            dot(p,j*8,-8,6,'#68d989',INK)
            dot(p,j*8,-8,4,CREAM)
        eyes(p,t,-.5,-8,8,1.8)
        ring(p,0,-2,7,INK,1.1,220,99)
        p.restore()
        a=gate(t,.17,3.52,.34)
        r=25*a
        dot(p,x,y,r,col(ICE,.15),ICE)
        ring(p,x,y,.91*r,PINK,2,209,76)
        ring(p,x,y,.85*r,WHITE,2.8,96,47)
        for i in range(8):
            v=(i*.21+.69*t)%1
            dot(p,79+21*sin(i*3.35),-16-40*v,(6-v*4)*a,col(BLUE,.18),ICE)
        burst(p,43,-100,t-3.4,ICE,31)
    elif k==2:
        if back:return
        # One alternating pendulum moves at a time, with decaying amplitude.
        tile(p,53,-8,116,8,3,INK,'#637a92')
        path(p,[(62,-8),(62,-89),(160,-89),(160,-8)],None,INK,6)
        path(p,[(62,-8),(62,-89),(160,-89),(160,-8)],None,ICE,2)
        u=max(0,t-1.61)
        start=-.78*ease(t,.37,1.43)
        a=start*cos(u*6.17)*exp(-.42*u)*ease(t,5.62,4.7)
        for i in range(5):
            x=79+16*i
            q=min(0,a) if i==0 else max(0,a) if i==4 else 0
            dx=x+56*sin(q)
            dy=-88+56*cos(q)
            for j in (-1,1):line(p,x+6*j,-88,dx,dy,'#d2ecff',.95)
            ball(p,dx,dy,8,(GOLD,ICE,ICE,ICE,GOLD)[i])
        for i in range(7):
            when=1.61+(.5+i)*pi/6.17
            burst(p,135 if i%2==0 else 87,-32,t-when,MINT,16-i,7,.32)
    elif back:
        u=gate(t,2.71,5.71,.41)
        if u:
            for i,c in enumerate((PINK,GOLD,MINT,BLUE,PURPLE)):
                ring(p,92,-33,87-5*i,col(c,.8*u),5,0,180*ease(t,3.2,4.35))
    else:
        x=99
        tile(p,x-38,-68,76,66,14,col(BLUE,.22),ICE)
        tile(p,x-32,-76,64,9,3,INK,ICE)
        line(p,x-30,-52,x-30,-23,col(WHITE,.72),2)
        u=gate(t,.67,4.53,.81)
        for i in range(15):
            a=(t*2+i*.24)%1
            dx=x+25*sin(3.73*i)
            line(p,dx,-79+68*a,dx-2,-73+68*a,col(ICE,u),1.26)
        tile(p,x-34,-8-20*u,68,5+20*u,6,col(BLUE,.71))
        if u:
            for i in range(6):
                y=-87-13*sin(i*.69)+2*sin(t*5+i)
                dot(p,x-31+i*12,y,(13+4*sin(i))*u,gradient(-117,-73,WHITE,'#78abdd'))
        place(p,99,-91,0,1,gate(t,4.15,5.76,.44))
        flare(p,0,0,31,GOLD,.72)
        for i in range(10):
            a=i*pi/5+.65*t
            line(p,15*sin(a),15*cos(a),20*sin(a),20*cos(a),GOLD,2.6)
        ball(p,0,0,12,GOLD)
        p.restore()


def _raccoon(p,t,x,y,size):
    place(p,x,y,3*sin(8*t),size)
    for j in (-1,1):
        path(p,[(j*18,-1),(j*15,-19),(j*4,-12)],'#a4b4cb',INK)
        path(p,[(j*14,-4),(j*14,-15),(j*8,-10)],INK)
    oval(p,0,1,17,14,'#adbcd0',INK)
    oval(p,0,6,13,8,CREAM)
    for j in (-1,1):oval(p,j*8,-.5,8,6,INK)
    eyes(p,t,-.5,-1,8,2.1,WHITE)
    oval(p,0,5,3,2,INK)
    p.restore()


def _jesse_pinkman(p,t,k,hand,back):
    if k==0:
        if back:
            tile(p,69,-99,105,96,9,NIGHT,'#829aba')
            for i in range(6):
                line(p,71,-15*i-10,172,-15*i-10,'#36405c',1)
                for j in range(3):
                    x=74+j*35+(i%2)*18
                    line(p,x,-15*i-10,x,-15*i-25,'#36405c',1)
            # The stencil fills in layers from the edge nearest the paint can.
            for i,c in enumerate((PURPLE,PINK,GOLD)):
                u=ease(t,.74+.88*i,1.88+.88*i)
                if not u:continue
                p.save()
                p.setClipRect(QRectF(70,-104,u*107,105),Qt.IntersectClip)
                if i==0:
                    for n in range(49):
                        dot(p,120+45*sin(n*4.2),-53+34*sin(2.9*n),1+n%4,c)
                    dot(p,121,-52,38,c)
                elif i==1:
                    dot(p,121,-52,32,c,WHITE,2)
                    for dx in (-16,2,12):tile(p,119+dx,-27,4,17+dx*.4,2,c)
                else:
                    path(p,[(130,-85),(99,-48),(118,-48),(110,-20),(145,-60),(126,-60)],c,INK,2)
                    sparkle(p,151,-77,6,WHITE)
                p.restore()
            return
        x,y=hand
        place(p,x+3,y-5,-3,1.12,gate(t,.53,4.07))
        spray(p,t)
        p.restore()
        if .8<t<3.87:
            for i in range(16):
                u=(i*.137+t*3.2)%1
                c=(PURPLE,PINK,GOLD)[min(2,int((t-.8)/1.04))]
                dot(p,lerp(x+11,96,u),y-15+u*(18*sin(i*3.6)+12*cos(t*6)),1.65-u,c)
        burst(p,143,-75,t-4.04,GOLD,27)
    elif k==1:
        if back:return
        # One pink doughnut is traded for a tiny victory dance.
        u=ease(t,.57,1.94)
        v=ease(t,2.14,3.49)
        x=154-97*u+61*v
        y=-17-16*abs(sin((u+v)*pi*3))-17*gate(t,4.21,4.72)
        path(p,[(x+8,y+6),(x+34,y+12,x+32,y-12,x+25,y-9)],None,'#98a8bf',8)
        for j in (16,22,28):line(p,x+j,y+2,x+j-2,y+9,INK,3)
        _raccoon(p,t,x,y,1)
        a=ease(t,1.86,2.13)
        dx,dy=arc((hand[0]+1,hand[1]-8),(x-5,y+8),a,7)
        place(p,dx,dy,16*sin(7*t),1,gate(t,1.43,4.32,.31))
        ring(p,0,0,6,'#b95f43',7)
        ring(p,0,-1,6,PINK,5.7)
        for i in range(8):dot(p,6*cos(i*.8),6*sin(i*.8),.9,CREAM)
        p.restore()
        burst(p,x,y-18,t-4.3,PINK,22,12,.62,'heart')
    elif k==2:
        if back:
            tile(p,68,-112,99,110,8,'#624d9a',PINK)
            tile(p,73,-100,89,80,4,NIGHT,ICE)
            for i in range(9):dot(p,81+9*i,-106,1.9,(GOLD,MINT,PINK)[i%3])
            tile(p,50,-43,27,13,3,PURPLE,INK)
            line(p,61,-43,57,-50,ICE,3)
            ball(p,57,-51,4,RED)
            for i in range(6):ball(p,80+15*i,-28,7,(GOLD,BLUE,PINK)[i%3])
            return
        side=ease(t,.76,1.97)
        lower=gate(t,2,3.76,.61)
        home=ease(t,3.63,4.43)
        x=91+42*side-42*home
        y=-85+31*lower
        line(p,x,-99,x,y,ICE,2)
        tile(p,x-7,y-4,14,7,3,PINK)
        for j in (-1,1):
            d=10-5*gate(t,2.57,4.54)
            path(p,[(x,y),(x+22*j,y+6,x+j*d,y+16)],None,ICE,2.7)
        if t<2.75:dx,dy=133,-39
        else:
            u=clamp((t-4.37)/.52)
            dx,dy=x,lerp(y+15,-39,u*u)
        _raccoon(p,t,dx,dy,.78)
        burst(p,91,-41,t-4.85,PINK,28)
    elif back:
        for i in range(18):
            a=gate(t,1.17,5.69,.47)
            h=a*(49+26*sin(12.56*t+i*.71)+33*sin(6.28*t+i*.57)**2)
            x=4+i*9
            for j in range(int(h//7)):
                tile(p,x,-7*(j+1),6,5,1.6,(BLUE,PURPLE,PINK,CREAM)[min(3,j//4)])
    else:
        tile(p,59,-49,100,48,6,INK,ICE)
        tile(p,91,-55,38,7,2,NIGHT,ICE)
        for x in (81,137):
            a=gate(t,1.13,5.65)*abs(sin((t-1.4)*2*pi))
            dot(p,x,-25,18,NIGHT,PURPLE,2)
            dot(p,x,-25,10+4*a,'#414b77',PINK,1.5)
            ball(p,x,-25,5+2*a,ICE)
            ring(p,x,-25,18+10*a,col(PINK,.7*(1-a)),1.4)
        for i in range(3):dot(p,109,-31+7*i,2,(GOLD,MINT,PINK)[i])


def _saul_goodman(p,t,k,hand,back):
    if k==0:
        if back:return
        # Bargaining with coins until the cake and the offer balance.
        x,y=109,-44
        tilt=14-7*ease(t,1.19,1.64)-7*ease(t,3.61,3.96)
        tilt+=5*recoil(t-1.61)+7*recoil(t-3.93)
        place(p,x,y,0,4)
        balance(p,t,tilt)
        p.restore()
        for j in (-1,1):
            a=tilt*pi/180
            dx,dy=x+j*28*cos(a),y+3+j*28*sin(a)
            if j==1:
                tile(p,dx-11,dy-17,22,16,3,'#ff999f',INK)
                tile(p,dx-11,dy-9,22,4,1,CREAM)
                tile(p,dx-12,dy-20,24,6,2,CREAM)
                ball(p,dx,dy-23,4,RED)
                line(p,dx,dy-26,dx+4,dy-30,MINT,1.4)
            else:
                for i,at in enumerate((.85,3.06)):
                    u=ease(t,at,at+.76)
                    if u:
                        m,n=arc(hand,(dx,dy-4-6*i),u,38)
                        place(p,m,n,360*u)
                        tile(p,-9,-3,18,6,2,GOLD,INK)
                        line(p,-6,-1.7,5,-1.7,CREAM,1)
                        p.restore()
        burst(p,109,-85,t-4.28,GOLD,26)
    elif k==1:
        if back:return
        # The bow tie turns into a butterfly before he can straighten it.
        a=ease(t,.41,1.58)
        b=ease(t,1.73,2.81)
        c=ease(t,3.18,4.51)
        d=ease(t,4.51,5.47)
        x=7+62*a+55*b-28*c+52*d
        y=-47-47*a+41*b-27*c-46*d
        x+=9*sin(t*7)*a
        y+=8*sin(4*t)*a
        place(p,x,y,18*sin(6*t),1+.43*a,gate(t,.19,5.67))
        for j in (-1,1):
            z=1-a*.74*sin(t*13)**2
            p.save()
            p.scale(j*z,1)
            path(p,[(0,0),(17,-15,17,-4,12,1),(13,14,6,9,0,2)],
                 gradient(-11,11,PINK,PURPLE,BLUE),INK)
            dot(p,9,-3,2.1,CREAM)
            line(p,1,-4,4,-8,GOLD)
            p.restore()
        tile(p,-2,-4,4,9,2,INK,GOLD)
        p.restore()
        for i in range(6):
            sparkle(p,x-9*i,y+9*sin(i+5*t),gate(t,.74,5.67)*(.7+1.2*cos(t*6+i)),PINK)
    elif k==2:
        if back:
            tile(p,103,-58,14,54,4,NIGHT,CREAM)
            tile(p,80,-8,60,7,3,INK,GOLD)
            return
        x,y=110,-66
        place(p,x,y,6+1138*ease(t,1.28,4.46)+4*recoil(t-4.46))
        dot(p,0,0,52,INK,GOLD,2)
        for i in range(12):
            place(p,0,0,30*i)
            path(p,[(0,0),(-12,-43),(0,-47,12,-43)],(BLUE,PINK,PURPLE,MINT)[i%4],INK)
            sparkle(p,0,-33,5)
            dot(p,0,-48,1.7,CREAM)
            p.restore()
        p.restore()
        dot(p,x,y,14,NIGHT,CREAM)
        place(p,x,y)
        balance(p,t)
        p.restore()
        place(p,x,-116,4*sin(40*t)*gate(t,1.6,4.28))
        path(p,[(-7,-11),(7,-11),(0,8)],GOLD,INK)
        p.restore()
        burst(p,x,-113,t-4.48,GOLD,29)
    elif back:
        # Art-deco theatre rises behind the host, bulbs chase, curtains part.
        a=ease(t,.17,1.25)
        open_=ease(t,1.11,2.46)
        place(p,13,0,0,a)
        tile(p,-121,-108,242,109,6,'#4d2549','#ad7390')
        tile(p,-103,-94,206,94,3,NIGHT,GOLD)
        for j in (-1,1):
            p.save()
            p.scale(j,1)
            for i in range(8):
                x=101-(1-.74*open_)*i*13
                path(p,[(x,-102),(x-11,-57,x-18,-17,x-8,-1),(x+8,-1),(x+5,-45,x+9,-76,x+11,-102)],
                     gradient(-102,-3,'#ff6276','#922443','#54223d'))
            p.restore()
        tile(p,-127,-123,254,26,9,'#662d4f',GOLD)
        for i in range(19):
            x=-116+i*12.8
            u=sin(t*9+i*1.5)
            flare(p,x,-110,15,GOLD,.47+.43*u)
            dot(p,x,-110,3.4,CREAM if u>-.24 else '#bd654a')
        place(p,0,-113,0,1.6)
        dot(p,0,0,13,NIGHT,GOLD)
        balance(p,t)
        p.restore()
        p.restore()
    else:
        for i in range(18):
            u=clamp((t-2.19-.104*i)/1.55)
            if not 0<u<1:continue
            place(p,119*sin(i*4.15)+9*sin(u*7),-114+112*u*u,t*140+i*60,1,sin(pi*u))
            c=(ICE,GOLD,PINK)[i%3]
            tile(p,-7,-4,14,8,1.7,c,INK)
            line(p,-3,-3,-3,3,INK,.7)
            sparkle(p,2,0,3,WHITE)
            p.restore()


_PAINTERS={'thor':thor_stories.paint,'superman':super_stories.paint,'doctor-strange':strange_stories.paint,'scarlet-witch':scarlet_stories.paint,'doctor-doom':doom_stories.paint,'batman':_batman,'spider-man-stark':_spider_man,'thanos':_thanos,
           'princess-leia':_princess_leia,'r2-d2':_r2_d2,
           'marty-mcfly':_marty_mcfly,'walter-white':_walter_white,
           'jesse-pinkman':_jesse_pinkman,'saul-goodman':_saul_goodman}
