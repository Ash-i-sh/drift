"""Desktop cues and shared physical play with each character's token and rhythm."""
from math import hypot,atan2,sin,cos,pi,degrees
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QColor,QPen,QPolygonF
from motion import clamp,lerp,smooth
from armour import interval
from suit_fx import line,ring,flare,tile,burst
from stories import item,OFFWHITE,SKY,screen_point
from thanos import STEP,strolls
import living

INK='#122038'
PEACH='#ffb38b'
FROST='#85e2ff'


def pulse(t,a,b,d=.28):
    return interval(t,a,a+d)*interval(t,b,b-d)


def animate(s,t):
    b=s.body
    k=s.key
    amount=pulse(t,0,s.duration,.42)
    beat=(5.1+sum(map(ord,s.actor))%8*.38)*b.tempo
    s.phase=t*beat
    s.look=sin(2*t)
    if k in ('ledge','patrol'):
        reach=s.extra['span']
        heavy=strolls(b)
        if heavy:reach=max(1,reach//(STEP/2*b.u))*STEP/2*b.u   # he stops where both feet are down
        # Ease into each stop, look back and settle onto the new supporting foot.
        outbound=interval(t,.25,1.66)
        cross=interval(t,1.97,3.7)
        finish=interval(t,4.05,5.23)
        s.dx=reach*(outbound-2*cross+finish)
        s.direction=-1 if 1.81<t<3.85 else 1
        s.phase=(outbound+2*cross+finish)*reach*2*pi/(b.u*(18 if b.kind=='climber' else 10))
        moving=pulse(t,.17,1.73)+pulse(t,1.9,3.78)+pulse(t,3.98,5.25)
        s.pose='walk' if moving>.1 else 'listen'
        s.look=s.direction
        s.nod=4*sin(s.phase)
        s.lean=moving*(1 if heavy else 4)*s.direction
        if heavy:pass
        elif b.kind in SKY:
            s.bob=-moving*(20+8*sin(s.phase))
        elif living.on(b) and b.kind in ('bud','slime','cone','snowman'):pass   # the hop is in his pictures
        elif b.kind in ('bud','slime','cone','snowman'):
            s.bob=-abs(15*sin(s.phase))*moving
            s.squash=.15*cos(s.phase*2)*moving
        elif b.kind=='climber':
            s.bob=-2.5*abs(sin(s.phase))*moving
    elif k=='perch_edge':
        s.pose='cheer' if strolls(b) and amount>.4 else 'listen'   # he sits on the edge, his boots before it
        s.bob=min(20,s.floor*.74)*amount
        s.swing=22*sin(4*t)
        s.nod=7*amount*sin(t*3)
        s.lean=-7*amount
    elif k=='cursor':
        if 'target' in s.extra and 'gone' not in s.extra:
            mx,my=s.stage.mouse
            if hypot(mx-s.base[0],my-s.base[1])>112:s.extra['gone']=t
            else:s.extra['target']=mx,my
        target=s.extra.get('target',(s.base[0]+b.face*60,s.base[1]-45))
        x,y=s.to_local(*target)
        if 'gone' in s.extra:amount*=interval(t-s.extra['gone'],.35,0)
        s.extra['cursor']=target,amount
        s.pose='offer' if amount>.2 else 'idle'
        s.direction=-1 if x<0 else 1
        s.lean=clamp(x*.13,-10,10)*amount
        s.swing=clamp(-y-19,-19,29)*amount
        s.nod=6*sin(6*t)*amount
    elif k=='invert_suit':
        angle=180*pulse(t,.24,3.84,.88)
        s.turn=angle
        s.pose='react' if angle<120 else 'cheer'
        s.swing=21*sin(6*t)
        s.bob=-14*sin(angle*.01745)
        s.lean=sin(3*t)*8*amount
    elif k=='boundary':
        approach=pulse(t,.05,4.1,1.43)
        x=s.stage.right-s.base[0] if b.face>0 else s.base[0]-s.stage.left
        s.dx=(x-34)*approach
        s.pose='offer' if approach>.90 else 'walk'
        s.phase=s.dx/9
        if strolls(b):   # whole steps up to the edge
            far=.9*max(1.,x-34)
            s.phase=pi*min(5,max(1,round(far/(STEP/2*b.u))))*s.dx/far   # his rock carries him: on a wide screen he does not run
        s.lean=6*amount
        s.swing=5*sin(10*t)
        s.squash=.09*sin(12*t)*pulse(t,1.2,3)
    elif k=='dance_music':
        tick=t*beat
        s.pose=('act','cheer','offer','react')[int(tick/pi)%4]
        s.nod=9*cos(tick)
        s.lean=10*sin(tick*.5)*amount
        s.bob=-15*max(0,sin(tick))**2*amount
        s.swing=21*sin(tick)
        s.dx=24*sin(tick*.5)*amount
    elif k=='delivery':
        s.pose='give' if .52<t<3.12 else 'cheer' if t>=3.12 else 'listen'
        s.nod=-7+13*interval(t,.32,1.01)-10*interval(t,2.1,2.87)
        s.bob=-27*pulse(t,1.97,3.13,.57)
        s.squash=.19*sin((t-1)*15)*pulse(t,.9,1.65)
        s.swing=18*pulse(t,1.98,2.82)
    elif k=='charging':
        s.pose='offer' if t<2.7 else 'cheer'
        s.swing=12*sin(t*beat)
        s.bob=-10*pulse(t,2.7,3.5)
        s.nod=-7*sin(3*t)
    elif k in ('wake_up','low_power'):
        sit=pulse(t,0,2.47 if k=='wake_up' else 4.,.6)
        s.pose='listen' if sit>.5 else 'cheer' if t>2.2 else 'react'
        s.lean=-9*sit
        s.squash=.31*sit
        s.nod=9*sit+3*sin(4*t)
        s.bob=-18*pulse(t,2.48,3.02,.27) if k=='wake_up' else 0.
        if strolls(b) and (seat:=b.hoverer.seated(b,k,t)):s.pose,s.lean,s.squash=seat,0.,0.
    elif k=='cooling':
        s.pose='react' if t<1.28 else 'give'
        s.nod=5*cos(10*t)
        s.lean=-7*amount
        s.swing=12*sin(4*t)
    else:
        s.pose='offer' if k=='terminal' else b.hoverer.rest_frame(b) if strolls(b) and b.hoverer.waits(b,k) else 'listen'   # while he waits he breathes, weighs and closes his fingers
        s.swing=10*sin(t*16)
        s.nod=7+3*sin(t*5)
        s.lean=5*amount


def paint(p,s,t,front):
    k=s.key
    c=s.colour
    strength=pulse(t,0.,s.duration,.27)
    floor=s.floor-s.bob
    if not front:
        if 'shelf' in s.extra:
            x,y=s.to_local(s.extra['shelf'],s.surface)
            tile(p,x-138,y,276,9,3,INK,c)
        if k in ('cursor','invert_suit','boundary'):
            if s.stage.hoverer:return
            ax,ay=s.to_local(*s.stage.anchor())
            hx,hy=s.head()
            if k=='invert_suit':
                if s.rig and (grip:=s.rig.parts.point(s.rig.key,'ankle')):
                    hx,hy=screen_point(s.body,*grip)
                else:
                    hx=lerp(hx,0,interval(s.turn,60,132))
                    hy=lerp(hy,-s.floor,interval(s.turn,60,132))
            line(p,ax,ay,hx,hy,c,1.7)
            flare(p,hx,hy,6,c)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(5,11,23,75))
            p.drawEllipse(QPointF(0,floor),max(8,24+s.bob*.18),2.3)
        return
    p.setOpacity(strength)
    hx,hy=s.hand()
    x,y=s.head()
    if k in ('ledge','patrol'):
        item(p,s,42*s.direction, -24+9*sin(t*6),.78,13*sin(t*4))
    elif k=='perch_edge':
        item(p,s,42, floor-13,.96,6*sin(3*t))
        ring(p,42,floor-13,17,c,1,80*t,94)
    elif k=='cursor':
        target,reach=s.extra['cursor']
        if reach<.01:return
        p.setOpacity(reach)
        px,py=s.to_local(*target)
        if 'target' not in s.extra:
            grab=pulse(t,.2,2.94,.76)
            px,py=lerp(px,hx,grab),lerp(py,hy,grab)
            p.setBrush(QColor(OFFWHITE))
            p.setPen(QPen(QColor(INK),1))
            p.drawPolygon(QPolygonF([QPointF(px+a,py+b) for a,b in
                          ((0,0),(2,15),(5,10),(9,16),(12,14),(8,9),(14,8))]))
        line(p,hx,hy,px,py,c,1)
        ring(p,px,py,10+sin(8*t),c,1.4,220*t,256)
    elif k=='invert_suit':
        for side in (-1,1):
            item(p,s,side*51,-13+side*18*cos(t*5),.65,side*t*85)
    elif k=='boundary':
        right=s.stage.right if s.body.face>0 else s.stage.left
        ex,_=s.to_local(right,s.body.y)
        if ex<190:
            line(p,ex-3,-94,ex-3,44,c,2.7)
            item(p,s,min(ex-12,hx+10),hy,.67)
            for j in range(4):burst(p,ex-7,hy,t-1.4-.38*j,c,24,8,.48)
    elif k=='dance_music':
        for j in range(5):
            u=(t*.82+j*.2)%1.
            n=38*(-1 if j%2 else 1)+10*sin(j+t*3)
            h=-5-88*u
            if j==0:item(p,s,n,h,.84,24*sin(t*3))
            else:
                line(p,n,h,n,h-10,c,1.8)
                line(p,n,h-10,n+5,h-8,c,2.)
                tile(p,n-5,h-2,6,4,2,c)
    elif k=='delivery':
        ax,ay=s.to_local(*s.stage.anchor())
        drop=interval(t,.02,.98)
        rise=interval(t,2.16,3.05)
        px=lerp(hx,ax,rise)
        py=lerp(lerp(max(-171,ay-8),hy-13,drop**2),max(-186,ay),rise)
        p.setOpacity(strength*(1-rise))
        tile(p,px-14,py-12,28,24,3,'#ce945d','#ffd9a2')
        tile(p,px-2,py-12,4,24,1,'#ffe5b2')
        item(p,s,px,py,.72)
        burst(p,hx,hy,t-.98,c,30,12,.6)
    elif k in ('charging','low_power'):
        px,py=60,-45
        live=k=='charging'
        level=interval(t,.64,2.67) if live else .1+.06*sin(t*11)
        tile(p,px-15,py-8,32,16,3,INK,OFFWHITE)
        tile(p,px+18,py-3,3,6,1,OFFWHITE)
        tile(p,px-12,py-5,max(.5,26*level),10,1,c if live else '#fd697e')
        if live:
            u=interval(t,.02,.72)*interval(t,2.78,2.48)
            line(p,hx,hy,lerp(hx,px-15,u),lerp(hy,py,u),c,2)
            flare(p,hx,hy,12,c,u)
        item(p,s,px,py+25,.9,6*sin(7*t))
    elif k=='terminal':
        px,py=hx+19,hy-32
        tile(p,px-31,py-16,62,40,5,INK,c)
        for i,w in enumerate((27,42,29,38)):
            n=int((t*2.1)%5)
            if n>=i:line(p,px-23,py-7+7*i,px-23+w*clamp(2.1*t%5-i),py-7+7*i,c,2)
        item(p,s,px+34,py+20,.7)
    elif k=='focus_mode':
        ring(p,54,-43,24,INK,5)
        ring(p,54,-43,24,c,3,90,-360*t/s.duration)
        item(p,s,54,-43,1.)
        for i in range(3):flare(p,x+(-1)**i*26,y+9*sin(3*t+i),5,c,.8)
    elif k=='wake_up':
        if t<2.51:
            for j in range(3):
                u=(t*.8+j/3)%1.
                tile(p,x+24+13*u,y-37*u,3+6*u,2+5*u,3,OFFWHITE)
        else:
            item(p,s,44,-55+8*sin(7*t),1.2)
            burst(p,44,-55,t-2.6,c,36,14,.9)
    elif k=='cooling':
        ax,ay=58,-34
        line(p,ax,ay,ax,floor-3,INK,5)
        ring(p,ax,ay,21,c,1.25)
        for j in range(4):
            a=pi*.5*j+t*14
            line(p,ax+4*cos(a),ay+4*sin(a),ax+15*cos(a),ay+15*sin(a),c,6)
            u=(t*1.7+j*.25)%1.
            line(p,37-u*49,ay+j*6-9,25-u*49,ay+j*6-9,FROST,1)
        item(p,s,ax,ay,.52)
