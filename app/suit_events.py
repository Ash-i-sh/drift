"""Desktop cues and occasional suit stories. Every scene uses the stage clock.

The poses and effects only sample time. There are no secondary timers or
per-frame random numbers, so interrupted or replayed actions leave no particles.
"""
from math import sin, cos, pi, atan2, degrees, hypot
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QLinearGradient
from armour import interval, UNIT, ORIGIN
from motion import clamp, lerp, smooth
from suit_fx import line, ring, tile, flare, burst, cable
from suit_views import disk, metal, panel

DURATIONS = dict(charging=3.95,low_power=4.0,cooling=4.25,delivery=4.0,
                 dance_music=5.15,terminal=4.35,focus_mode=3.9,wake_up=3.7,
                 shower=6.15,invasion=6.55,blackout=5.95,orrery=7.,fireworks=6.65)
GROUND = {'low_power','dance_music','terminal','blackout'}
HOVER = {'delivery','wake_up','shower','invasion','orrery','fireworks'}

ICE = '#81efff'
MINT = '#60ffd5'
PINK = '#ff81c6'
AMBER = '#ffd270'
FROST = '#f2ffff'
RIM = '#13203a'
SHOWER = ((1.6,-124), (2.2,118), (2.87,-36), (3.55,62), (4.1,-113), (4.53,128), (4.92,14))
SHOW = ((1.4,-64,-62,ICE),(2.1,58,-68,PINK),(2.95,98,-36,AMBER),
        (3.63,-99,-42,MINT),(4.48,-43,-79,AMBER),
        (5.1,64,-71,PINK),(5.36,-99,-36,ICE))


def window(t,start,end,fade=.28):
    return interval(t,start,start+fade)*interval(t,end,end-fade)


def mix_arm(a,b,k):
    return tuple(lerp(x,y,k) for x,y in zip(a,b))


def launch_position(t):
    # The character draws a lazy figure eight while the sparks climb.
    return 35*sin(1.66*t),7*sin(3.32*t)


def animate(s,t):
    """Drive the articulation before the renderer resolves its sockets."""
    key = s.key
    duration = DURATIONS[key]
    k = window(t,0,duration,.4)
    beat = t*4*pi
    if key=='charging':
        plug = window(t,.58,3.55,.62)
        arm = mix_arm((47,89,100),(-27,-128,-103),plug)
        s.right = mix_arm((14,21,25),arm,k)
        s.lean = 4*k
        s.nod = k*(13+4*sin(t*5))
        s.fold = .85*k
        s.yaw = .37*k*(1-plug)
    elif key in ('low_power','blackout'):
        failure = key=='blackout'
        collapse = interval(t,.4,1.54)
        reboot = interval(t,3.42,4.43) if failure else interval(t,3.3,3.95)
        droop = collapse*(1-reboot)
        flutter = sin(t*36)*window(t,.12,1.49,.21)
        s.sit = droop
        s.dim = clamp(droop*.92+.18*flutter)
        s.eyes_closed = droop>.75
        s.lean = -10*droop+4*flutter
        s.nod = 24*droop+4*flutter-10*window(t,3.83,4.62)
        s.left = (-18-10*flutter,-7,-10)
        s.right = (14+13*flutter,9-21*droop,2)
        if failure:
            thanks = window(t,4.16,5.87,.36)
            s.wave = thanks
            s.yaw = .44*thanks
            s.right = mix_arm(s.right,(88,149+21*sin(t*10),166+29*sin(t*10)),thanks)
            s.bob = -9*sin(pi*interval(t,4.,4.61))
    elif key=='cooling':
        speed = window(t,.62,3.7,.63)
        s.lean = -5*speed
        s.nod = 4*speed+sin(t*21)*speed
        s.yaw = .42*k
        s.right = mix_arm((18,22,30),(65+sin(t*5)*6,101,99),k)
        s.fold = .8*k
    elif key=='delivery':
        caught = interval(t,.97,1.31)
        give = interval(t,1.68,2.65)
        s.thrust = k*(.48+.39*give)
        s.bob = 10*sin(pi*caught)-38*window(t,1.58,3.87,.84)
        s.nod = -14+24*caught-21*give
        s.yaw = .38*k
        s.right = mix_arm((51,102,84),(113,164,143),give)
        s.left = (-29-16*caught,-44,-36)
        s.cup = k
        s.lean = -8*give
    elif key=='dance_music':
        s.nod = (10*sin(beat-.5)+4)*k
        s.lean = 9*sin(beat*.5)*k
        s.bob = -6*abs(sin(beat*.5))*k
        s.duck = k*(.14+.08*cos(beat))
        s.legs = {side:(side*(10+17*lift),side*(-8-20*lift),18*side*lift)
                  for side in (-1,1) for lift in (k*max(0,side*sin(beat/2)),)}
        s.left = (-33,-97+19*sin(beat*.5),-72)
        s.right = (18+4*sin(beat),-72+32*sin(beat+.3),-50)
        s.fold = .76
    elif key=='terminal':
        s.nod = (10+4*sin(4*t))*k
        s.yaw = .26*sin(t*3)*k
        s.lean = 2*sin(t*4)*k
        s.left = (-3,44-12*sin(t*17),28)
        s.right = (3,-44+12*sin(t*20),-28)
        s.fingers = tuple(.48+.4*sin(19*t+j*1.7) for j in range(5))
    elif key=='focus_mode':
        s.nod = 9*k
        s.right = mix_arm((13,19,23),(72,163+14*sin(t*2),192),window(t,.12,1.53,.5))
        s.fold = window(t,.45,1.36)
    elif key=='wake_up':
        stretch = window(t,.58,2.51,.58)
        wave = window(t,1.92,3.66,.28)
        s.wave = wave
        s.eyes_closed = t<1.52
        s.bob = -15*stretch
        s.nod = lerp(17,-14,stretch)*(1-wave)-6*wave
        s.lean = 8*stretch*sin(4*t)-6*wave
        s.left = mix_arm((-22,-6,-8),(-126,-167,-164),stretch)
        s.right = mix_arm((22,6,8),(126,167,164),stretch)
        s.right = mix_arm(s.right,(93,147+29*sin(t*11),166+36*sin(t*11-.5)),wave)
        s.thrust = .33*k

    elif key=='shower':
        shield = window(t,.48,5.77,.52)
        kick = sum(sin(pi*interval(t,d,d+.32)) for d,_ in SHOWER)
        s.nod = k*(-11+13*kick)
        s.bob = 7*kick-6*shield
        s.lean = -4*sin(4*t)*shield
        s.thrust = k*(.48+.42*kick)
        s.yaw = next((.42*clamp(x/72,-1,1) for d,x in SHOWER if d>t),0)*k
        s.left = mix_arm((-28,-34,-32),(-72+26*kick,-143,-140),shield)
        s.right = mix_arm((28,34,32),(72-26*kick,143,140),shield)
    elif key=='invasion':
        dart = window(t,1.37,3.42,.45)
        peace = window(t,3.02,6.42,.51)
        s.dx = 30*sin(5*t)*dart
        s.bob = 16*sin(t*4+.8)*dart
        s.yaw = k*(.6*cos(t*3.2)*(1-peace)+.37*peace)
        s.lean = dart*16*sin(5*t-1.3)
        s.nod = 13*dart+6*sin(t*6)*peace
        s.thrust = k*(.34+.42*dart)
        s.left = (-49-40*dart,-62-73*dart,-76)
        s.right = (58+42*dart,102+41*dart,81+31*dart)
        s.cup = peace
        s.light = .8*peace
    elif key=='orrery':
        open_arms = window(t,.42,6.68,.9)
        s.lean = 3*sin(t*2)*k
        s.nod = -10*k+3*sin(t*4)
        s.yaw = (.41+.08*sin(t*2.8))*k
        s.bob = -3*k*sin(t*3)
        s.thrust = .4*k
        s.left = (-55-26*open_arms,-123+11*sin(t*4),-107)
        s.right = (52+29*open_arms,121+11*cos(t*3.2),101)
    elif key=='fireworks':
        s.dx,s.bob = (v*k for v in launch_position(t))
        s.lean = 15*k*cos(1.66*t)
        s.nod = -10*k
        s.thrust = .67*k
        s.yaw = .42*sin(t*3)
        s.right = (90+24*cos(1.66*t),127+15*sin(t*3),134)
        s.left = (-96+24*cos(1.66*t),-124+15*sin(t*3),-130)


def charging(p,s,t):
    plug = window(t,.58,3.55,.62)
    power = window(t,1.1,3.05,.18)
    hx,hy = s.hand()
    cx,cy = s.chest()
    x,y = lerp(hx,cx,plug),lerp(hy,cy,plug)
    origin = (79,18)
    cable(p,origin,(x,y),t,power)
    tile(p,71,6,18,21,4,'#183148','#7290aa')
    panel(p,QColor(AMBER),(82,8),(75,18),(79,18),(77,24),(85,14),(81,14),edge=None)
    disk(p,(x,y),6,6,QColor(RIM),'#7b94ae')
    disk(p,(x,y),3.8,3.8,QColor(ICE if power else '#71849d'))
    flare(p,cx,cy,18,ICE,power*(.82+.17*sin(13*t)))
    ring(p,cx,cy,8,MINT,1.5,90,-360*interval(t,1.14,2.84))


def battery(p,x,y,charge,t):
    tile(p,x-11,y-6,22,12,2,'#ed192539',FROST)
    tile(p,x+11,y-2.8,2,5.6,.7,FROST)
    c = MINT if charge>.3 else '#ff563d'
    tile(p,x-9,y-4,max(2,18*charge),8,1,c)
    if charge<.3:
        flare(p,x-8,y,10,c,.55+.3*sin(t*19))


def blackout(p,s,t):
    from suit_bot import draw_bot
    enter = window(t,1.34,5.88,.71)
    power = window(t,2.29,4.24,.35)
    cx,cy = s.chest()
    x = lerp(150,34+26*interval(t,3.82,4.44),enter)+2*sin(t*5)
    y = lerp(-92,cy-5,enter)+3*cos(t*4)
    if enter>.01:
        grip = (lerp(x-14,cx,power),lerp(y+10,cy,power))
        draw_bot(p,x,y,t,.91,-1,'alert' if t<3.7 else 'love',8*sin(t*5),'mint',grip)
        if power:
            cable(p,(x-7,y+5),grip,t,power)
            flare(p,*grip,15,MINT,power*(.72+.22*sin(35*t)))
            ring(p,*grip,8,MINT,1.45,90,-360*interval(t,2.58,3.7))
    q = interval(t,2.64,3.87)
    battery(p,-43,-41,q,t)
    burst(p,cx,cy,t-3.76,MINT,34)


def low_power(p,s,t):
    battery(p,41,-52,.06,t)
    if t<1.22:
        for i in (-1,1):
            x,y = s.boot(i)
            flare(p,x,y,9,'#ff7042',.35+.31*sin(47*t+i))
            for j in range(3):
                age = (t*5+j*.33+i*.09)%1
                line(p,x+i*3,y-1,x+i*(4+13*age),y-2-5*sin(pi*age),
                     '#ffc065' if j%2 else '#ff6e36',1.1*(1-age)+.2)


def cooling(p,s,t):
    run = window(t,.64,3.87,.58)
    cx,cy = s.chest()
    x,y = s.hand()
    y -= 14
    for side in (-1,1):
        for i in range(3):
            px,py = cx+side*14,cy-6+3*i
            line(p,px,py,px+side*9*run,py-4*run,RIM,3.4)
            line(p,px,py,px+side*8*run,py-4*run,'#ff9861',1.3)
        for i in range(5):
            age = (t*1.23+i*.2)%1
            disk(p,(cx+side*(23+14*age)+sin(t*6+i)*3,cy-3-27*age),
                 2+age*5,3+age*4,QColor(228,244,255,round(105*run*(1-age))))
    line(p,x,y,x,y+15,'#354462',4)
    disk(p,(x,y),13,13,QColor('#df122a40'),ICE)
    p.save()
    p.translate(x,y)
    p.rotate(1080*(max(0,t-1.17)+.485*clamp((t-.2)/.97)**2))
    for _ in range(4):
        panel(p,QColor('#89f9f2'),(0,0),(-1,-14,10,-13,7,-6),(5,-2,0,0),edge=None)
        p.rotate(90)
    p.restore()
    disk(p,(x,y),2.9,2.9,QColor(FROST))
    for j in range(3):
        x0 = x-14-14*((t*2.3+j*.3)%1)*run
        line(p,x0,y+j*4,x0-8*run,y+j*4-2,ICE,1)




def delivery(p,s,t):
    hx,hy = s.hand()
    x,y = s.to_local(*s.stage.anchor())
    rise = interval(t,2.56,3.27)
    drop = clamp((t-.04)/.99)
    px = lerp(hx+27*(1-drop),x,rise)
    py = lerp(lerp(max(-141,y-48),hy-10,drop**2),y-6,rise)
    p.save()
    p.translate(px,py)
    p.rotate(19*(1-drop)*sin(6*t)-9*sin(rise*pi))
    z = 1-.76*rise
    p.scale(z,z)
    panel(p,QColor('#c48246'),(-11,-6),(11,-6),(11,9),(-11,9),edge='#693f2e')
    panel(p,QColor('#fac479'),(-11,-6),(-6,-11),(8,-11),(11,-6),edge='#905933')
    panel(p,QColor('#ffeab1'),(-1,-11),(2,-11),(2,-6),(2,9),(-2,9),(-2,-6),edge=None)
    tile(p,-9,-3,5,4,.3,FROST)
    for i in range(3):
        line(p,-8+1.3*i,-2,-8+1.3*i,0,RIM,.6)
    p.restore()
    burst(p,x,y+8,t-3.13,MINT,21,12,.55)


def reach_over(p,s,side):
    """The prop sits in front of the torso but behind these moving gauntlets."""
    import suit_hands
    rig = s.body.armour.pose()
    _,_,elbow,lower,wrist,hand,_ = rig.arms[side]
    p.save()
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.scale(UNIT*s.body.u,UNIT*s.body.u)
    p.translate(-ORIGIN[0],-ORIGIN[1])
    rig.plates.place(p,'gauntlet',elbow,side*31-lower,side>0)
    suit_hands.draw(p,rig,wrist,hand,side,s.fingers if side==s.work else None)
    p.restore()


def dance_music(p,s,t):
    from acts import Props, HEAD
    x,y = s.hand()
    nx,ny = s.hand(-1)
    # The fretting hand grips the neck. Leave the strumming wrist loose.
    bx,by = 9,-14+2*sin(4*pi*t)
    length = hypot(nx-bx,ny-by)+8
    p.save()
    p.translate(bx,by)
    p.rotate(degrees(atan2(by-ny,bx-nx)))
    tile(p,-length,-2.7,length+5,5.4,1.4,'#663623','#eec07f')
    for i in range(6):
        line(p,-length+6+4*i,-2.6,-length+6+4*i,2.6,AMBER,.55)
    tile(p,-length-3,-4,9,8,1.5,'#da7955',AMBER)
    for i in range(3):
        line(p,-length+2*i,-5,-length+2*i,5,FROST,.94)
    panel(p,metal((2,-8),21,('#ffd4b8','#f95434','#bd1847','#561441')),
          (-10,-11),(-4,-5,-3,-13,6,-12),(18,-12,19,11,7,12),
          (-1,13,-6,4,-12,10),(-16,6,-12,0,-10,-1),(-16,-9,-10,-11),edge=AMBER)
    disk(p,(1,0),5.5,5.5,QColor('#111321'),'#ffdc91')
    for k in range(-1,2):
        line(p,-length,k*1.4,10,k*1.4,FROST,.52)
    line(p,10,-4,10,4,'#161f32',2.1)
    p.restore()
    # Draw the pick at its actual end effector above the strings.
    reach_over(p,s,1)
    x,y = x-3,y+3
    panel(p,QColor(FROST),(x-3,y-2),(x+3,y-2),(x,y+4),edge='#d79638')
    notes = Props(p,HEAD,t)
    for i in range(5):
        u = (t*.68+i*.2)%1
        notes.g('note' if i%2 else 'pair',
                (-1 if i%2 else 1)*(29+14*u+6*sin(u*7+i)),
                -23-60*u,(MINT,PINK,AMBER,ICE,'#cd9eff')[i],
                1.36+u*.9,window(u,0,1,.19),18*sin(6*u))
    flare(p,x,y,7,AMBER,.75*abs(sin(t*4*pi)))


def terminal(p,s,t):
    p.save()
    p.translate(0,-18)
    tile(p,-22,-16,44,22,3,'#d70b2334',ICE)
    for i,c in enumerate((PINK,AMBER,MINT)):
        disk(p,(-18+3.3*i,-13.2),.9,.9,QColor(c))
    for i in range(4):
        y = -10+3.7*i
        k = interval(t,.42+.56*i,.94+.56*i)
        if not k:
            continue
        indent = 3 if i in (1,2) else 0
        line(p,-18+indent,y,-18+indent+6*k,y,'#cb90ff',1.38)
        line(p,-10+indent,y,-10+indent+k*(21-4*i),y,MINT,1.38)
    panel(p,QColor('#bd1e4b64'),(-21,6),(21,6),(26,13),(-26,13),edge=ICE)
    for i in range(10):
        tile(p,-19.5+i*4,7.8+1.6*sin(t*18+i),2.5,1.76,.4,
             FROST if int(t*11)%10==i else '#68b5da')
    x,y = 18,-14
    if t>2.73:
        disk(p,(x,y),7,7,QColor('#0f7c7e'),MINT)
        line(p,x-3,y,x-1,y+2.5,FROST,1.6)
        line(p,x-1,y+2.5,x+3.2,y-2.4,FROST,1.6)
        burst(p,x,y,t-2.73,MINT,19)
    p.restore()
    for side in (-1,1):
        reach_over(p,s,side)
        hx,hy = s.hand(side)
        flare(p,hx,hy+4,5,ICE,.6)


def focus_mode(p,s,t):
    x,y = s.head()
    drop = window(t,.48,3.76,.54)
    if drop:
        p.save()
        p.setOpacity(p.opacity()*drop)
        p.translate(x,y+2-13*(1-drop))
        p.rotate(s.body.armour.pose().head)
        viz = QLinearGradient(0,-6,0,6)
        viz.setColorAt(0,QColor('#b5faff'))
        viz.setColorAt(.3,QColor('#0064ad'))
        viz.setColorAt(1,QColor('#b524caff'))
        panel(p,viz,(-15,-5),(15,-5),(14,2),(5,5),(0,3),(-5,5),(-14,2),edge=ICE)
        for i in (-1,1):
            line(p,i*4,1,i*11,-1,FROST,1.1)
        px = 12*sin(4.5*t)
        flare(p,px,-1,5,ICE)
        line(p,px,-4,px,2,FROST,1.35)
        p.restore()
    hx,hy = s.hand()
    if t>1.53:
        charge = interval(t,1.53,3.28)
        ring(p,hx+10,hy-4,8,'#385073',2.7)
        ring(p,hx+10,hy-4,8,ICE,2.1,90,-360*charge)
        line(p,hx+10,hy-4,hx+10,hy-9,FROST)
        line(p,hx+10,hy-4,hx+13,hy-3,FROST)


def wake_up(p,s,t):
    x,y = s.head()
    if t<1.4:
        from acts import Props, HEAD
        props = Props(p,HEAD,t)
        for i in range(2):
            u = (t+i*.5)%1
            props.g('zed',x+16+u*14,y-13-22*u,ICE,1+u,window(u,0,1,.24),9)
    else:
        burst(p,x-23,y-5,t-1.4,AMBER,22)
        burst(p,x+26,y-9,t-1.57,MINT,18)




def shower(p,s,t):
    from suit_meteor import streak, stone
    active = window(t,.48,5.77,.52)
    radius = 64.
    cy = -24
    if active:
        p.save()
        p.setOpacity(p.opacity()*active)
        # Project the dome from both moving palms.
        for side in (-1,1):
            hx,hy = s.hand(side)
            line(p,hx,hy,side*radius,cy,ICE,1.1)
            flare(p,hx,hy,8,ICE)
        path = QPainterPath(QPointF(-radius,cy))
        path.arcTo(QRectF(-radius,cy-radius,radius*2,radius*2),180,-180)
        p.fillPath(path,QColor(28,197,255,27))
        ring(p,0,cy,radius,'#5026cbff',5,0,180)
        ring(p,0,cy,radius,ICE,1.4,0,180)
        for i in range(21):
            ring(p,0,cy,radius-4,'#7ddfff',.88,i*8.5,3.8)
        p.restore()
    for i,(hit,start) in enumerate(SHOWER):
        # Incoming rocks strike distinct points on the dome, then scatter.
        angle = 1.07*start/126
        x,y = radius*sin(angle),cy-radius*cos(angle)
        if hit-1.29<t<=hit:
            u = ((t-hit+1.29)/1.29)**1.5
            dx,dy = x-start,y+136
            px,py = start+dx*u,-136+dy*u*u
            r = 8+2*sin(i)
            streak(p,px,py,degrees(atan2(2*u*dy,dx)),r,t+i)
            stone(p,px,py,r,t+i)
        burst(p,x,y,t-hit,AMBER if i%2 else ICE,30,13,.54)


def invasion(p,s,t):
    from suit_bot import draw_bot
    from suit_meteor import star
    from acts import Props, HEAD
    invite = interval(t,3.15,4.42)
    hx,hy = s.hand()
    if invite>0:
        p.save()
        p.setOpacity(invite*window(t,3.1,6.07,.36))
        star(p,hx+7,hy-19,7,t)
        p.restore()
    for i,side in enumerate((-1,1,1)):
        phase = t*3.46+i*2.41
        arrive = window(t,.08+.35*i,6.24-.19*i,.89)
        if arrive<.01:
            continue
        if i==2:
            x,y = 40*cos(phase),-95+5*sin(phase)
            perch = (-44,-70)
        else:
            x,y = side*(63+17*cos(phase)),-31+36*sin(phase)
            perch = (side*76,-24)
        x = lerp(side*167,lerp(x,perch[0]+3*cos(phase),invite),arrive)
        y = lerp(-86,lerp(y,perch[1]+4*sin(phase),invite),arrive)
        value = i*.19+3.85
        mood = 'love' if t>value else 'alert' if t<1.43 else 'cheeky'
        p.save()
        p.setOpacity(arrive)
        draw_bot(p,x,y,t+i,.84,1 if x<0 else -1,mood,
                 sin(phase)*13,('amber','violet','mint')[i])
        if t>value:
            burst(p,x,y-13,t-value,PINK,14,12,.49,'heart')
            Props(p,HEAD,t).g('heart',x+4,y-23+2*sin(phase),PINK,1.36)
        p.restore()


def orrery(p,s,t):
    # Eight distinct orbits on a rotating, tilted disc. The foreground planets
    # occlude the sun. A thin ring billboards the sixth planet.
    opening = window(t,.18,6.78,.8)
    if opening<=0:
        return
    hx,hy = s.hand()
    cx,cy = lerp(hx,74,opening),lerp(hy,-63,opening)
    p.save()
    p.setOpacity(p.opacity()*opening)
    line(p,hx,hy,cx,cy,'#9378faff',.95)
    panel(p,QColor('#1e78e4ff'),(hx,hy),(cx-9,cy),(cx+9,cy),edge=None)
    p.translate(cx,cy)
    p.rotate(-14+6*sin(t*.8))
    p.scale(opening,opening)
    planets = []
    colours = ('#caab98','#ffb649','#1faff0','#f4644e','#dc8852','#e9ad6c','#42cdcc','#3572f1')
    sizes = (1.35,1.82,2.07,1.94,4.43,3.82,2.8,2.74)
    for i,c in enumerate(colours):
        k = interval(t,.58+i*.24,1.21+i*.24)
        if not k:
            continue
        r = 13+5.8*i
        a = 2.4*i+5.25*t/(1+i*.66)
        x,z = r*cos(a),r*sin(a)
        y = z*.42
        p.setPen(QPen(QColor(127,230,255,108),.6))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(-r,-.42*r,2*r,.84*r),0,round(360*16*k))
        planets.append((z,i,x,y,sizes[i]*k*(1+.003*z),c))
    planets.append((0,-1,0,0,7+.57*sin(9*t),AMBER))
    for z,i,x,y,r,c in sorted(planets):
        if r < .1:
            continue
        if i==-1:
            flare(p,0,0,20,'#ff9829')
        disk(p,(x,y),r,r,metal((x-.32*r,y-.42*r),r*1.55,
                 ('#fffde9',c,'#ff6532' if i==-1 else '#171c40')))
        if i==5:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(AMBER),1.25))
            p.drawArc(QRectF(x-2*r,y-r*.48,4*r,r*.96),150*16,228*16)
    p.restore()


def fireworks(p,s,t):
    # The launch points follow the hand. Bursts keep their world coordinates
    # when the suit banks back across the screen.
    for hit,x,y,c in SHOW:
        x -= s.dx
        y -= s.bob
        r = 39 if c==PINK else 31
        age = t-hit
        if -.47<age<0:
            hx,hy = s.hand(1 if x>0 else -1)
            u = (1+age/.47)
            px,py = lerp(hx,x,u),lerp(hy,y,u)-20*sin(pi*u)
            path = QPainterPath(QPointF(hx,hy))
            path.quadTo((hx+px)*.5,(hy+py)*.5-31*u*u,px,py)
            trail = QLinearGradient(hx,hy,px,py)
            trail.setColorAt(0,QColor(90,144,230,48))
            trail.setColorAt(1,QColor(c))
            p.setPen(QPen(trail,1.6))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            flare(p,px,py,8,c)
            disk(p,(px,py),1.8,1.8,QColor(FROST))
        burst(p,x,y,age,c,r,30,.99,'heart' if c==PINK else 'round')
        if c!=PINK:
            burst(p,x,y,age-.08,FROST,r*.56,12,.69)


_EFFECTS = dict(charging=charging,low_power=low_power,cooling=cooling,delivery=delivery,
                dance_music=dance_music,terminal=terminal,focus_mode=focus_mode,wake_up=wake_up,
                shower=shower,invasion=invasion,blackout=blackout,orrery=orrery,fireworks=fireworks)


def paint(p,s,t):
    opacity = window(t,0,DURATIONS[s.key],.22)
    if opacity > 0:
        p.save()
        p.setOpacity(p.opacity()*opacity)
        _EFFECTS[s.key](p,s,t)
        p.restore()
