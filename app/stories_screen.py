"""Four short, original desktop routines for each miniature in the screen collection.

Actors use the supplied Drift frames. The separate, time-sampled scenery keeps its
footing while the actor moves and works at either side of a display.
"""
from math import sin, cos, pi
from PySide6.QtCore import QRectF
from motion import clamp, smooth, lerp
from art import col
from suit_fx import line, ring, tile, flare, burst
import doom_stories, scarlet_stories, strange_stories, super_stories, thor_stories
from spider import SWING, sample, wall_contact, wall_pose
from thanos import STEP, strolls
from stories_screen_art import (INK, NIGHT, ICE, BLUE, PINK, MINT, GOLD, CREAM, WHITE, PURPLE, RED,
    ease, gate, recoil, arc, gradient, oval, dot, ball, path, place, sparkle, stars, eyes, icon,
    lens, balance, STONES, cobweb, brush)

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
    if strolls(s.body):   # the way to the next pose takes a moment: he sets out before the cue and is there when it comes
        soon=next((c[1] for c in reversed(CUES[s.actor][s.slot]) if c[0]<=t+.12),'idle')
        if 'walk' not in (s.pose,soon):s.pose=soon
    walking=s.pose=='walk'
    heavy=walking and strolls(s.body)
    s.phase=s.dx*.28 if walking else t*7
    if heavy:   # whole steps, from both feet down to both feet down
        far=end[2]-start[2]
        s.phase=pi*u*(1 if far>=0 else -1)*max(1,round(abs(far)/(STEP/2*s.body.u)))
    amp=gate(t,.04,5.96)
    s.look=amp*(.78+.18*sin(t*4))
    s.swing=amp*((10 if walking else 4)*sin(s.phase))
    if walking and not heavy:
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


_PAINTERS={'thor':thor_stories.paint,'superman':super_stories.paint,'doctor-strange':strange_stories.paint,'scarlet-witch':scarlet_stories.paint,'doctor-doom':doom_stories.paint,'batman':_batman,'spider-man-stark':_spider_man,'thanos':_thanos}
