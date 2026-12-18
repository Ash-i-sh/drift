"""Doctor routines. The supplied frames carry anatomy, the painter adds props and impacts."""
from math import cos, exp, pi, sin, tau

from PySide6.QtGui import QColor
from motion import clamp, lerp
from sprite_adventures import arc, ramp
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal, panel
from treasure_fx import _gleam

INK='#182639'
LIGHT='#fff5ae'
MINT='#63ffdb'
PINK='#ff749c'
GOLD='#ffbd47'


def envelope(t,a,b,d=.26):
    return ramp(t,a,a+d)*(1-ramp(t,b-d,b))


def move(kind,t,room):
    x=y=angle=0.
    scale=1.
    # Impulse is applied at the same tick as the new silhouette.
    if kind=='monster':
        swell=ramp(t,-.05,.61)
        scale=1+(min(2.32,room/80)-1)*swell+.11*arc(t,.47,.81)
        x=11*ramp(t,1.72,2.10)+3*exp(-7*max(0,t-2.10))*sin(max(0,t-2.10)*56)
        y=-6*arc(t,1.65,2.10)
        angle=-4*arc(t,.9,1.64)+5*arc(t,1.92,2.39)
        scale=lerp(scale,.46,ramp(t,3.08,3.51))
        scale=lerp(scale,1,ramp(t,4.28,4.62))
    elif kind=='heavylift':
        scale=1+.55*envelope(t,-.05,3.94,.35)
        angle=1.6*sin(27*t)*arc(t,1.24,2.31)
    elif kind=='guardpoint':
        scale=1+.31*envelope(t,-.1,3.91,.37)
        x=67*ramp(t,.28,1.01)-33*ramp(t,1.08,2.12)+13*ramp(t,2.12,2.69)
        y=-58*arc(t,.28,1.01)-36*arc(t,1.08,1.66)-19*arc(t,1.72,2.12)-7*arc(t,2.17,2.51)
        angle=31*arc(t,.28,1.01)-20*arc(t,1.08,1.66)
        for a in (2.48,2.86,3.19):
            x-=5*arc(t,a,a+.21)
    elif kind=='gallop':
        x=-41*ramp(t,-1.66,-.68)+197*ramp(t,.42,2.89)
        y=-24*arc(t,.79,1.42)-43*arc(t,1.71,2.44)-4*sin(4*pi*t)**2*arc(t,.42,2.89)
        angle=-6*arc(t,1.71,2.1)+6*arc(t,2.09,2.44)
    elif kind=='horncharge':
        scale=1+.20*envelope(t,.01,3.89)
        x=-21*ramp(t,.27,.68)+110*ramp(t,.68,1.63)
        angle=8*arc(t,.71,1.51)-12*arc(t,1.55,2.08)
        y=-9*arc(t,1.55,1.94)
    elif kind=='kungfu':
        scale=1+.24*envelope(t,-.03,3.99)
        x=4*arc(t,.44,.83)+8*arc(t,.84,1.22)+44*ramp(t,1.47,2.07)
        y=-38*arc(t,1.43,2.22)
        angle=-8*arc(t,1.36,1.81)+7*arc(t,1.82,2.22)
    elif kind=='rumble':
        scale=(1+.25*envelope(t,-.05,3.59)+.61*envelope(t,2.24,3.58)
               -.52*envelope(t,3.53,4.65))
        x=47*ramp(t,.08,1.1)+29*ramp(t,1.27,1.88)
        y=-26*arc(t,.02,.68)-21*arc(t,1.27,1.88)
    return x,y,angle,scale


def smoke(p,x,t,wide=1.):
    if not 0<=t<.58:return
    u=t/.58
    p.save()
    opacity=p.opacity()
    for i in range(11):
        a=tau*i/11
        d=(1-(1-u)**3)*wide
        px=x+cos(a)*51*d
        py=-39+sin(a)*36*d-25*u*u
        r=(10+5*sin(i*9))*(1-u*u)*wide
        p.setOpacity(opacity*(1-u)**.75)
        disk(p,(px,py),r,r,metal((px-2,py-5),r*1.4,('#fffceb','#ffdf9c','#ff918c')))
    p.restore()
    burst(p,x,-41,t,LIGHT,79*wide,15,.46)


def impact(p,x,t,r):
    if not 0<=t<.69:return
    u=t/.69
    p.save()
    p.translate(x,-3)
    p.setOpacity(p.opacity()*(1-u))
    for i in range(13):
        sp=(i+2)/15
        dx=r*(sp*2-1)*(1-(1-u)**2)
        y=-r*(.14+.32*((i*37)%11)/11)*sin(u*pi)
        size=1.4+(i%5)*.41
        panel(p,'#e9b870',(dx-size,y),(dx+size,y-size*1.4),(dx,y+size),edge=INK)
    p.scale(1,.14)
    ring(p,0,0,r*(1-(1-u)**3),LIGHT,3.1)
    ring(p,0,0,r*u,GOLD,2.1)
    p.restore()


def crate(p,x,y,a=0):
    p.save()
    p.translate(x,y)
    p.rotate(a)
    tile(p,-16,-16,32,32,2,'#874127',INK)
    for i in range(4):
        tile(p,-14+i*7,-14,6,28,1,'#c38046' if i%2 else '#db9655')
    for i in (-1,1):
        line(p,-13,i*13,13,-i*13,'#764234',6)
        line(p,-13,i*13,13,-i*13,'#f2bd76',3)
    for i in (-13,13):
        for j in (-13,13):disk(p,(i,j),1.3,1.3,QColor(INK))
    p.restore()


def monster(p,t,x,h,behind,strike):
    if behind:
        u=envelope(t,-.62,3.39)
        p.save()
        p.setOpacity(p.opacity()*u)
        flare(p,x,-h*.59,123,'#ff522c',.53+.13*sin(t*18))
        for i in range(10):
            q=(t*.64+i*.21)%1
            px=x+cos(i*2.2)*63+8*sin(q*9)
            py=-156*q
            line(p,px,py,px+1.5,py+7,GOLD,1.5*sin(q*pi)+.1)
        p.restore()
    else:
        if .88<t<1.71:
            for i in range(3):
                u=((t-.88)*2.15+i/3)%1
                ring(p,x+15,-h*.60,22+46*u,'#ffe375',3*(1-u),-34,73)
        impact(p,strike,t-2.10,103)
        burst(p,strike,-8,t-2.1,'#ff9045',77,26,.48)
        smoke(p,x,t-3.23,1.45)
        if 3.6<t<4.3:
            for i in range(3):
                a=t*6+i*tau/3
                _gleam(p,x+16*cos(a),-42+4*sin(a),3)


def guard(p,t,x,y,h,behind):
    if behind:
        for a in (1.01,1.66,2.12,2.51):
            impact(p,x,t-a,38)
        return
    for i,at in enumerate((2.48,2.86,3.19)):
        a=t-at
        if -.54<a<.61:
            px=88+104*abs(a)/.60
            py=(-29-16*i)-(0 if a<=0 else 95*a)
            p.save()
            p.setOpacity(p.opacity()*envelope(a,-.54,.61,.1))
            line(p,px,py,px+(1 if a<0 else -1)*15,py+(8 if a>0 else 0),LIGHT,2.3)
            disk(p,(px,py),7,7,metal((px-3,py-3),11,('#ecf8ff','#7097b5','#172237')),INK)
            burst(p,88,-29-16*i,a,LIGHT,24,8,.28)
            p.restore()


def barbell(p,t,tip):
    if not .19<t<3.53:return
    p.save()
    p.setOpacity(p.opacity()*envelope(t,.19,3.53,.17))
    height=-20
    x=0.
    if tip and .378<=t<2.854:
        x,y=tip
        height=y-1
        if t>=2.438:
            height=lerp(height,-20,ramp(t,2.438,2.82))
    if .99<t<1.23:
        for dx in (-64,64):
            line(p,dx,height+14,dx,height+54*(1-ramp(t,.99,1.23)),LIGHT,1.5)
    p.translate(x,height)
    line(p,-84,0,84,0,INK,7)
    line(p,-84,-1,84,-1,'#c9e4f0',4)
    for side in (-1,1):
        for i in range(3):
            radius=19-i*4
            px=side*(52+10*i)
            tile(p,px-5,-radius,10,2*radius,3,'#294060',INK)
            line(p,px-2,-radius+3,px-2,radius-6,'#80c1da',1.7)
            line(p,px+2,-radius+4,px+2,radius-5,PINK,1.2)
    p.restore()
    impact(p,58,t-2.81,36)
    impact(p,-58,t-2.81,36)


def gallop(p,t):
    p.save()
    p.setOpacity(p.opacity()*envelope(t,-.3,3.47))
    for x,h in ((-2,17),(106,31)):
        line(p,x-12,-2,x+12,-2,INK,4)
        line(p,x,-2,x,-h,INK,5)
        line(p,x,-2,x,-h,LIGHT,2)
        panel(p,PINK,(x,-h),(x+18,-h+4),(x,-h+8),edge=INK)
    for i in range(6):
        impact(p,-43+i*35,t-(.49+i*.41),16)
    p.restore()


def dojo(p,t,x,behind):
    if behind:
        u=envelope(t,-.21,3.72,.25)
        wobble=sum(arc(t,a,a+.36)*10 for a in (.56,.94,1.82))
        px=60+wobble+28*ramp(t,1.56,1.81)+21*ramp(t,1.82,2.16)
        p.save()
        p.setOpacity(p.opacity()*u)
        tile(p,46,-7,39,7,3,'#435f66',INK)
        line(p,66,-7,px,-42,INK,5)
        tile(p,px-12,-83,24,62,9,'#d94550',INK)
        line(p,px-7,-74,px-7,-31,'#ff9269',2)
        for a in (-70,-42):
            disk(p,(px,a),7,7,QColor('#ffffdd'),INK)
            disk(p,(px,a),4,4,QColor('#db2b4a'))
        p.restore()
    else:
        for a in (.56,.94,1.82):
            burst(p,82 if a>1.5 else 51,-70 if a>1.5 else -48,t-a,LIGHT,35,11,.26)
        impact(p,x,t-2.22,43)



def cargo(p,t):
    p.save()
    p.setOpacity(p.opacity()*envelope(t,-.48,3.87))
    u=clamp((t-1.60)/1.25)
    crate(p,137+47*u,-17-104*arc(u,0,1)-18*arc(t,2.85,3.26),360*u)
    impact(p,184,t-2.85,34)
    burst(p,122,-26,t-1.6,LIGHT,37,12,.34)
    p.restore()


def target(p,t,cursor):
    if not -1.34<t<3.16:return
    p.save()
    alpha=envelope(t,-1.34,3.16,.3)
    p.setOpacity(p.opacity()*alpha)
    cx=lerp(115+30*sin(t*3.2),cursor[0],ramp(t,-.49,.56))
    cy=lerp(-87+22*cos(t*4),cursor[1],ramp(t,-.49,.56))
    p.translate(cx,cy)
    u=ramp(t,.12,1.89)
    r=30-12*u
    disk(p,(0,0),r+3,r+3,QColor('#aa132434'),INK)
    for i in range(4):
        ring(p,0,0,r,MINT,2.2,i*90+25*t,69)
        ring(p,0,0,r-4,LIGHT,.76,i*90-56*t,42)
    tile(p,-9,-2,18,4,1,PINK)
    tile(p,-2,-9,4,18,1,PINK)
    if t<2.2:
        y=11*sin(t*6)
        line(p,-12,y,12,y,'#eaffff',1.5)
    else:
        burst(p,0,0,t-2.2,LIGHT,45,12,.41)
        _gleam(p,12,-12,4.)
    p.restore()


def mast(p,t):
    p.save()
    p.setOpacity(p.opacity()*envelope(t,-1.83,3.58))
    tile(p,95,-124,10,124,3,'#824331',INK)
    line(p,98,-121,98,-1,'#e8a554',1.8)
    for i in range(5):
        line(p,94,-11+2*i,106,-14+2*i,'#ffd27e',1.8)
    disk(p,(100,-122),5,5,metal((98,-125),8,('#fffccd',GOLD,'#964729')),INK)
    h=4*sin(t*5)
    panel(p,'#ef485b',(105,-118),(124,-124+h,136,-109+h,155,-117+h),
          (145,-102+h),(157,-90+h),(133,-83+h,125,-99+h,105,-91),(105,-118),edge=INK)
    p.translate(124,-105+h*.65)
    line(p,-5,-5,5,5,'#fffff7',3.2)
    line(p,-5,5,5,-5,'#fffff7',3.2)
    p.restore()


def laptop(p,t):
    if not -1.64<t<3.13:return
    p.save()
    p.setOpacity(p.opacity()*envelope(t,-1.64,3.13))
    tile(p,38,-56,83,53,5,'#516e88',INK)
    tile(p,41,-53,77,45,3,'#062837')
    tile(p,33,-6,93,6,3,'#deedf4',INK)
    line(p,72,-4,84,-4,INK,1.)
    # A fictional patient. This scene never reads sensor data.
    temp=.22+.7*envelope(t,-1.20,1.82,.69)
    c=PINK if temp>.6 else MINT
    line(p,52,-41,52,-22,'#c8fffc',6)
    line(p,52,-22-temp*18,52,-20,c,3)
    disk(p,(52,-19),4.6,4.6,QColor(c),INK)
    for i in range(39):
        def signal(d):
            u=(d*.044-t*1.7)%1
            return -28+3*arc(u,.1,.19)-13*arc(u,.17,.34)+8*arc(u,.34,.44)-4*arc(u,.51,.7)
        line(p,64+1.2*i,signal(i),65.2+1.2*i,signal(i+1),c,1.3)
    for x in (74,98):
        disk(p,(x,-43),2,2,QColor(c))
    ring(p,86,-17,4,c,1.4,10 if temp>.6 else 195,154)
    burst(p,79,-33,t-1.74,MINT,36,12,.52)
    p.restore()


def dream(p,t):
    if not -.23<t<3.19:return
    p.save()
    f=envelope(t,-.23,3.19,.39)
    p.setOpacity(p.opacity()*f)
    for i in range(3):
        disk(p,(21+10*i,-63-8*i+3*sin(4*t-i)),2+i,2+i,QColor('#f8fcff'),INK)
    p.translate(75,-97+5*sin(3*t))
    p.scale(f,f)
    disk(p,(0,0),36,28,QColor('#edf9ff'),INK)
    line(p,-2,17,6,-6,'#b3784a',2)
    for x,y in ((-5,-6),(6,-12),(10,-4),(0,0)):
        disk(p,(x,y),8,8,metal((x-2,y-3),10,('#fff3fb','#ffafcc','#fa7597')))
    _gleam(p,18,11,3+sin(t*6))
    _gleam(p,-18,-14,2+sin(t*9))
    p.restore()


def draw(p,kind,t,behind,x,y,h,tip,cursor,impact_x):
    strike=x-16 if impact_x is None else impact_x
    if kind in ('monster','guardpoint','heavylift','gallop','horncharge','kungfu','rumble'):
        if not behind:
            smoke(p,x,t+.04)
            if -.88<t<-.10:
                flare(p,x,y-32,36,GOLD,.51*arc(t,-.88,-.10))
            if kind=='rumble':
                for cue in (.72,1.27,2.02,2.47,3.51,4.62):
                    smoke(p,x,t-cue,.83)
                impact(p,strike,t-2.97,68)
            elif kind!='monster':
                smoke(p,x,t-3.72,.8)
            else:
                smoke(p,x,t-4.33,.7)
        if kind=='monster':
            monster(p,t,x,h,behind,strike)
        elif kind=='guardpoint':
            guard(p,t,x,y,h,behind)
        elif kind=='heavylift' and not behind:
            barbell(p,t,tip)
        elif kind=='gallop' and behind:
            gallop(p,t)
        elif kind=='horncharge' and behind:
            cargo(p,t)
        elif kind=='kungfu':
            dojo(p,t,x,behind)
    elif kind=='hiding' and not behind:
        mast(p,t)
    elif kind=='brainpoint' and behind:
        target(p,t,cursor)
    elif kind=='backpack' and behind:
        dream(p,t)
    elif kind=='fever' and behind:
        laptop(p,t)
    elif kind=='hatdrop' and not behind:
        impact(p,x,t,54)
        if .38<t<1.91:
            for i in range(4):
                a=t*5+i*pi*.5
                _gleam(p,27*cos(a),-77+6*sin(a),3.2)

