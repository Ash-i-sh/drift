"""Signature routines and interactions with the local screen and its windows."""
from math import pi, sin, cos, atan2, hypot, degrees, exp
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QColor,QPen,QPainterPath
from motion import smooth, lerp, clamp
from armour import interval, UNIT, hinge, local, pin
from suit_walk import STEP
from suit_fx import flare, burst, ring, line, tile
from suit_views import disk, metal, panel, RUBY

DURATIONS = dict(assembly=4.1,landing=3.05,workshop=5.4,misfire=4.1,service=5.15,
                 escape=4.35,loop=4.3,ledge=4.4,perch_edge=4.0,invert_suit=4.2,
                 boundary=4.1,cursor=3.25,transfer=3.7,portal=4.1)
GROUND = {'landing','service','ledge','perch_edge'}
HOVER = {'assembly','misfire','escape','loop','boundary','workshop'}
ICE = '#88efff'
GOLD = '#ffc76a'


def window(t,a,b,c,d):
    return interval(t,a,b)*interval(t,d,c)


def prepare(s):
    b = s.body
    stage = s.stage
    x,y = s.base
    s.extra['space'] = (stage.right-x if b.face>0 else x-stage.left)-50
    if s.key in ('ledge','perch_edge'):
        tops = getattr(stage.h,'tops',lambda _ : [])(stage)
        # Use only exposed top edges with space for the entire miniature.
        choices = [(max(stage.left,l),h,min(l+w,stage.right)) for l,h,w in tops
                   if 137<h<stage.floor-37 and min(l+w,stage.right)-max(stage.left,l)>168]
        if choices:
            l,h,r = min(choices,key=lambda row:abs((row[0]+row[2])*.5-x))
            s.surface = h
            s.extra['edge'] = l,h,r
        else:
            l,r = stage.left+25,stage.right-25
            s.surface = stage.floor-44
            s.extra['fallback'] = (l+r)*.5
        mid = (l+r)*.5
        dist = min(6,max(2,2*int((r-l-60)/(2*STEP*b.u*UNIT))))
        s.extra['steps'] = dist
        s.extra['land_x'] = mid-(b.face*dist*STEP*b.u*UNIT*.5 if s.key=='ledge' else 0)
    if s.key=='cursor':
        tx,ty = stage.mouse
        # The hand reaches for the pointer. The OS cursor stays under user control.
        if not getattr(stage,'suit_preview',False) and abs(tx-x)<95 and abs(ty-y)<90:
            s.extra['target'] = tx,ty


def animate(s,t):
    b = s.body
    k = s.key
    room = s.extra['space']
    if k=='assembly':
        u=interval(t,.05,3.55)
        s.assembly=clamp((t-.24)/3.22)
        s.bob=5*sin(3*t)-7*u
        s.right=(57-34*u,52-27*u,36)
        s.left=tuple(-n for n in s.right)
        s.nod=12-12*u+6*sin(t*12)*interval(t,3.4,4.)
        s.thrust=.46*interval(t,.74,1.24)
        s.light=window(t,3.28,3.45,3.54,3.95)
    elif k=='landing':
        s.kneel = interval(t,0,.1)*(1-interval(t,1.05,2.48))
        # Lower the leading shoulder until the curled gauntlet touches down.
        s.lean = 38*s.kneel
        s.nod = 24*s.kneel-16*window(t,.46,1.22,1.68,2.55)
        s.right=(-5+18*s.kneel,14,0)
        s.left=(-22-42*s.kneel,-39,-20)
        s.fold=interval(t,2.48,1.7)
        s.yaw=.42*interval(t,.5,1.4)
        s.bob=2*sin(t*16)*exp(-t*6)
    elif k=='workshop':
        u=window(t,.02,.65,4.82,5.34)
        squeeze=window(t,2.1,2.78,3.2,3.95)
        s.bob=2*sin(2.7*t)
        s.thrust=.32
        s.nod=u*(14+5*cos(t*4))
        s.right=(18+20*u,25+u*(115+60*squeeze+11*sin(t*5)),80+u*69)
        s.left=tuple(-v for v in s.right)
        s.fingers = [u*(.47+.45*sin(9*t-j*.8)) for j in range(5)]
        s.light=u*.68
    elif k=='misfire':
        glitch=window(t,.52,.77,2.13,2.56)
        spin=interval(t,1.18,2.41)
        s.roll=360*spin-18*glitch*cos(7*t)
        s.thrust=.62
        s.jets={-1:.64+.19*sin(t*12),1:.65*(1-glitch)+glitch*(.04+.96*max(0,sin(31*t))**7)}
        s.dx=min(room,76)*sin(pi*interval(t,.54,3.19))
        s.bob=-21*sin(t*3)+14*glitch
        s.right=(24+88*glitch,30+106*glitch,68+97*glitch)
        s.left=(-30-50*glitch,-32-78*glitch,-38-53*glitch)
        blush=window(t,2.45,2.84,3.61,4.08)
        s.right=tuple(lerp(a,b,blush) for a,b in zip(s.right,(92,201,223)))
        s.nod=16*blush
        s.eyes_closed=blush>.88
    elif k=='service':
        s.sit=window(t,0,.55,4.5,5.13)
        s.bob=-6*s.sit
        s.yaw=.4*s.sit
        s.nod=16*s.sit+4*sin(13*t)
        s.right=(27,59,59)
        s.left=(11,88+13*sin(11*t),98)
        s.glove=1-window(t,.77,1.13,3.76,4.27)
        s.lean=5+3*sin(t*3)
    elif k=='escape':
        dive=window(t,.66,1.36,1.84,2.93)
        s.dx= -min(94,b.x-58,s.stage.right-b.x-58)*dive
        s.bob=31*dive-20*window(t,2.06,2.56,2.9,3.55)
        s.lean=-29*dive+19*window(t,2.,2.53,3.52,4.18)
        s.nod=-24+49*interval(t,1.12,1.76)-23*interval(t,3.65,4.35)
        s.yaw=.62
        s.right=(30+94*dive,35+126*dive,37+88*dive)
        s.left=(-43-39*dive,-46-72*dive,-37)
        s.thrust=.24+.75*window(t,.64,1.,2.3,3.1)
        s.push=s.light=window(t,2.51,2.98,3.75,4.35)
    elif k=='loop':
        u=interval(t,.36,3.75)
        a=2*pi*u
        x,y=s.extra.setdefault('origin',s.base)
        s.base=x+b.face*min(720,room)*(.5-.5*cos(a)),y-min(54,y-97)*sin(a)
        # The two passes use the same jets as a flight across displays.
        # Coast through the roll, so his hands never fire into his chest.
        roll=interval(t,1.62,2.49)
        s.roll=360*roll
        s.thrust=.46+.53*sin(pi*u)
        spread=sin(pi*roll)
        s.right=(15+65*spread,22+65*spread,26+48*spread)
        s.left=tuple(-v for v in s.right)
        s.fly(1-window(t,1.48,1.82,2.29,2.63))
    elif k=='ledge':
        walk=b.armour.walk
        s.edge_walk=True
        n=s.extra['steps']
        walk.direction=1
        walk.control=True
        walk.steps=n*interval(t,.64,3.74)
        walk.strength=window(t,.64,1.18,3.2,3.74)
        walk.yaw=window(t,.1,.7,3.75,4.37)
        walk.gaze=window(t,0,.46,3.65,4.21)
        s.dx=walk.steps*STEP*b.u*UNIT
    elif k=='perch_edge':
        s.sit=window(t,0,.6,3.4,4.)
        # Unlike the bottom edge of the screen, a sill has space below it.
        s.bob=17*s.sit
        s.yaw=.44*sin(t*1.5)
        s.nod=6+8*sin(2*t)
        s.eyes_closed=1.9<t<2.95
        s.right=(18,21,32)
        s.left=(-23,-17,-33)
    elif k=='invert_suit':
        u=window(t,.12,1.18,2.85,4.06)
        # Hang by the ankles, with the continuously moving attachment following
        # the body's turn. The chain solver consumes the same grip as the painter.
        b.turn.snap(180*u)
        s.hold=1-u
        s.right=(24+78*u,26+u*(89+29*sin(10*t)),54+u*55)
        s.left=(-36,-80,-95)
        s.legs={1:(9,10,0),-1:(-17,4,-7)}
        s.yaw=.35*sin(t*3)
        s.extra['invert']=u
    elif k=='boundary':
        u=window(t,0,1.22,2.95,4.07)
        press=window(t,.88,1.42,2.8,3.28)
        s.push=press
        s.thrust=.46+press*.41
        s.lean=11*u+press*4*sin(12*t)
        s.right=(45+38*press,48+47*press,60+33*press)
        s.yaw=.83*u
        s.dx=(room+7)*u
        s.nod=5*sin(9*t)
        s.bob=4*sin(t*5)
    elif k=='cursor':
        u=window(t,.14,.83,2.27,2.91)
        tx,ty=42,-31
        if 'target' in s.extra:
            if 'released' not in s.extra:
                x,y=s.to_local(*s.stage.mouse)
                if hypot(x,y+24)>112:
                    s.extra['released']=t
                else:
                    s.extra['target']=s.stage.mouse
            tx,ty=s.to_local(*s.extra['target'])
        release=interval(t-s.extra['released'],.32,0) if 'released' in s.extra else 1.
        if release==0:
            return
        u*=release
        side=clamp(tx/28,-1.,1.)
        s.lean=(15*side-4)*u
        # Aim the elbow and wrist together, including cross-body reaches.
        root=tuple(v*b.u for v in local(pin((123,98),s.lean)))
        upper,lower=hinge(root,(tx,ty),24*b.u*UNIT,34*b.u*UNIT,-1)
        s.right=(lerp(19,upper,u),lerp(24,lower,u),lerp(22,lower,u))
        s.fold=release*window(t,.68,.94,1.98,2.36)
        s.nod=6*sin(t*6)*u
        s.yaw=.37*u*side
        s.extra['cursor']=tx,ty



def behind(p,s,t):
    if 'fallback' in s.extra:
        x,y = s.to_local(s.extra['fallback'],s.surface)
        tile(p,x-146,y,292,8,3,'#26304c','#7299bb')
        line(p,x-144,y,x+144,y,'#addef5',1)
    if s.key=='service' and s.sit>0:
        # Raise a maintenance case from the taskbar. Keep its feet on the
        # display boundary while the figure settles onto the padded lid.
        _,base=s.to_local(s.body.x,s.surface)
        p.save()
        p.setOpacity(s.sit)
        h=25*s.sit
        tile(p,-32,base-h,64,h,3,'#182334','#536885')
        tile(p,-34,base-h-2,68,5,2,'#455c78','#8ea6bd')
        for j in (-1,1):
            tile(p,j*24-3,base-h+1,6,7,1,'#afbdc8','#1b2c3f')
        if h>16:
            for j in range(4):
                tile(p,-9+j*5,base-9,3,4,.8,ICE if j<1+int(t*2)%4 else '#36516a')
        p.restore()
    elif s.key=='landing':
        age = t/.81
        if age<1:
            p.save()
            p.setOpacity(1-age)
            p.translate(0,s.to_local(s.body.x,s.surface)[1])
            p.scale(1,.17)
            for j in (0,1):
                ring(p,0,0,12+94*(1-(1-age)**3)-10*j,ICE if j else GOLD,4-2*j)
            p.restore()
    elif s.key=='assembly':
        p.save()
        p.scale(1,.24)
        for i in range(3):
            ring(p,0,108,48+7*i,ICE,1.55,120*i+t*85,180)
        p.restore()
    elif s.key=='boundary':
        x,y = s.to_local(s.stage.right if s.body.face>0 else s.stage.left,s.body.y)
        line(p,x-2,-78,x-2,45,ICE,1.6)
        flare(p,x-3,-29,18,ICE,window(t,.95,1.44,2.81,3.11))


def blueprint(p,s,t):
    """Project a spinning cube frame, then snap its six panels into a tiny satellite."""
    u=window(t,.35,1.,4.6,5.32)
    if u<.005:return
    close=interval(t,1.46,3.33)
    x,y=0,-6-5*sin(t*2)-9*close
    p.save()
    p.setOpacity(u)
    for side in (-1,1):
        hx,hy=s.hand(side)
        panel(p,QColor(37,223,255,42),(hx,hy),(x-10,y),(x+10,y),edge=None)
        line(p,hx,hy,x+side*10,y,ICE,.74)
    flare(p,x,y,45,ICE,.42)
    p.translate(x,y)
    p.scale(u,u)
    p.rotate(-11*sin(t*2))
    angle=t*1.85
    def project(i,j,k):
        depth=k*cos(angle)-i*sin(angle)
        return i*cos(angle)+k*sin(angle),j*.86-depth*.46
    for side in (-1,1):
        for j in (-1,1):
            for k in (-1,1):
                a=project(9*side,9*j,9*k)
                for d in (project(-9*side,9*j,9*k),project(9*side,-9*j,9*k),project(9*side,9*j,-9*k)):
                    line(p,*a,*d,ICE,.67)
        for n in range(2):
            tile(p,side*(34-18*close+8*n)-4,-8,8,16,1,'#a3286791',ICE)
        line(p,side*(24-11*close),0,side*9,0,ICE)
    disk(p,(0,0),5,5,metal((-1,-1),7,('#ffffff',ICE,'#2178ef')))
    burst(p,0,0,t-3.3,GOLD,39,12)
    p.restore()


def paint(p,s,t):
    k=s.key
    if k=='assembly':
        if t<3.56:
            y=lerp(31,-76,t/3.56)
            line(p,-38,y,38,y,ICE,.76)
            flare(p,0,y,26,ICE,.44)
        burst(p,*s.head(),t-3.45,ICE,48,16)
    elif k=='workshop':
        blueprint(p,s,t)
    elif k=='landing':
        burst(p,s.hand()[0],s.to_local(s.body.x,s.surface)[1],t,GOLD,33,17)
    elif k=='misfire':
        for i in range(4):
            burst(p,*s.boot(),t-.77-i*.34,GOLD,21,7,.35)
        if 2.7<t<3.7:
            x,y=s.head()
            disk(p,(x+16,y-7+15*(t-2.7)),1.9,3.6,QColor(ICE))
    elif k=='service':
        removed=1-s.glove
        if removed>.01:
            p.save()
            p.setOpacity(removed)
            hx,hy=s.hand()
            x,y=lerp(hx,4,removed),lerp(hy,-6,removed)
            p.translate(x,y)
            p.rotate(-69+12*sin(t*8))
            p.scale(.46,.46)
            s.body.armour.plates.place(p,'gauntlet',(0,-17),0,True)
            s.body.armour.plates.place(p,'palm',(11,4),0,True)
            p.restore()
            ax,ay=s.hand(-1)
            line(p,ax,ay,x,y,'#9eb9ce',2.3)
            for j in range(5):
                burst(p,x,y,t-1.26-j*.46,ICE if j%2 else GOLD,20,7,.36)
    elif k=='escape':
        from suit_meteor import streak,stone
        k1=(t-.26)/1.65
        x,y=s.to_local(s.base[0]+s.body.face*(132-184*k1),s.base[1]-137+159*k1*k1)
        if 0<k1<1.38:
            streak(p,x,y,degrees(atan2(318*k1,-184)),15,t)
            stone(p,x,y,15,t)
        if 2.62<t<4.1:
            q=interval(t,2.62,4.1)
            ring(p,47,-10,22*q,ICE,1.2,q*560,215)
            line(p,*s.hand(),47,-10,ICE,.75)
    elif k=='invert_suit':
        u=s.extra['invert']
        if .05<u<.95:
            ring(p,0,-12,51,ICE,1.3,t*320,103)
    elif k=='boundary':
        for i in range(3):
            burst(p,*s.hand(),t-1.32-i*.55,ICE,18,6,.41)
    elif k=='cursor':
        if 'released' in s.extra:return
        x,y=s.extra['cursor']
        if 'target' not in s.extra:
            # The preview uses a miniature pointer. A real pointer is never moved.
            q=window(t,.1,.82,2.07,2.85)
            hx,hy=s.hand()
            x,y=lerp(84,hx,q),lerp(-66,hy,q)
            panel(p,QColor('#f8fdff'),(x,y),(x+3,y+18),(x+7,y+13),(x+11,y+19),(x+14,y+17),
                  (x+10,y+11),(x+17,y+10),edge='#122032',width=1.2)
        q=window(t,.45,.96,1.97,2.52)
        if q>0:
            ring(p,x,y,11*q,ICE,1.4,t*210,218)
            line(p,*s.hand(),x,y,'#87dfff',.8)
        burst(p,x,y,t-2.04,ICE,29,9)
