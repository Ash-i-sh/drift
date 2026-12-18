"""Stage lighting, concert effects and the crew's dance. No audio or input capture."""
from math import pi, sin, cos
from PySide6.QtGui import QColor
from crew_fx import _pose
from sprite_adventures import ramp, arc
from suit_fx import burst, flare, line, ring
from suit_views import panel, disk, metal
from treasure_fx import _gleam, _wash


def _note(p,x,y,r,angle,colour):
    p.save()
    p.translate(x,y)
    p.rotate(angle)
    p.scale(r,r)
    flare(p,0,0,9,colour,.43)
    disk(p,(-2,2),2.9,1.9,QColor(colour),'#523551')
    line(p,.35,2,.35,-6,colour,1.55)
    panel(p,QColor(colour),(0,-6),(6,-4,4,.3),(3,-2,0,-2.4),edge=None)
    p.restore()


def _lamp(p,x,y,colour,sway):
    panel(p,_wash(y,-y,('#08'+colour,'#61'+colour)),(x+sway,y),
          (x-27,-2),(x+27,-2),edge=None)
    disk(p,(x,-2),29,2.6,QColor('#91'+colour))
    flare(p,x+sway,y,13,'#'+colour,.52)


def _guests(p,s,t):
    # Two rows, staggered arrivals on eighth notes. Fill empty places with spirits.
    for i,actor in enumerate((s.usopp,s.robin,s.franky,s.nami,s.sanji,s.luffy,s.chopper,s.zoro)):
        x=(-72,-10,52,114,176,-57,63,123)[i]
        y=-68 if i<5 else 0
        show=ramp(t,-1.6+i*.17,-1.18+i*.17)*(1-ramp(t,3.67+i*.059,4.26+i*.059))
        if show<=0:continue
        beat=(t*2-i*.23)%1
        lift=arc(beat,0,1)
        p.save()
        p.setOpacity(p.opacity()*show)
        if y:
            line(p,x-28,y+1,x+28,y+1,'#78203958',3.7)
            line(p,x-28,y,x+28,y,'#ffea92',1)
        p.translate(x,y-lift*(9 if i%2 else 6)-20*(1-show))
        p.scale(.7,.7)
        if actor:
            _pose(p,actor,1 if t>3.67 else (14,16,18,20)[int(4*beat)],0,0,
                  1 if x<30 else -1,8*sin(t*2*pi-i*.7))
        else:
            s.ghost(p,0,-29,t,.83,1 if x<30 else -1,10*sin(t*5+i))
        p.restore()


def _moon(p,t):
    x,y=68,-95+4*cos(t)
    flare(p,x,y,42,'#fad595',.58)
    panel(p,_wash(y-20,40,('#fffdcb','#ffb670')),(x+3,y-19),
          (x-29,y-12,x-14,y+30,x+17,y+10),(x-1,y+12,x-9,y-5,x+3,y-19),edge='#fff4c4')
    for i in range(18):
        _gleam(p,15+89*cos(i*7.6),-88+35*sin(i*17.4),2+1.9*sin(3*t+i))


def _midnight(p,s,t):
    x,y=0,-104
    disk(p,(x,y),22,22,metal((-7,-114),32,('#42497a','#13162c')),'#ffe6a1')
    ring(p,x,y,19,'#bd8859',.8)
    for i in range(12):
        a=i*pi/6
        line(p,15*sin(a),y-15*cos(a),17*sin(a),y-17*cos(a),'#fff8d5',1.5)
    a=-.94*(1-ramp(t,-1.8,0))
    line(p,0,y,14*sin(a),y-14*cos(a),'#ffdf86',1.4)
    line(p,0,y,0,y-9,'#fffdec',2)
    burst(p,0,y,t,'#ffe69d',54,26)
    for i in range(4):
        side=1 if i%2 else -1
        a=t-i*.16
        u=ramp(a,-.3,.4)*(1-ramp(a,2.94,3.8))
        s.ghost(p,side*(50+34*(i//2))*u,y+(53+10*sin(a*5)-17*(i//2))*u,
                a,.92*u,-side,8*sin(4*a),67+(int(a*4)%2))


def draw(p,s,t,behind):
    kind=s.kind
    v=ramp(t,-2.1,-.84)*(1-ramp(t,3.98,4.79))
    if not v:return
    p.setOpacity(p.opacity()*v)
    x,y=s.dx,s.dy
    if behind:
        if kind=='serenade':
            _moon(p,t)
        elif kind=='midnightshow':
            _midnight(p,s,t)
        elif kind=='spotlight':
            cx,cy=s.cursor
            _lamp(p,x,cy-23,'ffe49f',cx-x)
            ring(p,cx,cy,9,'#fbe6a6',.85,t*125,240)
            _gleam(p,cx,cy,6+sin(t*6))
        else:
            for i in range(3):
                xx=x+58*(i-1)
                _lamp(p,xx,-145,('7adfff','ffe887','ff7398')[i],36*sin(3*t+3*i))
            if kind=='crewjam':
                _guests(p,s,t)
            for j in range(-7,8):
                radius=2.4+sin(j*1.7+t*10)
                flare(p,x+12*j,-2,3*radius,'#ffad4d')
                disk(p,(x+12*j,-2),1.5,1.5,QColor('#fff5c3'))
        return
    if kind in ('soulking','midnightshow','serenade'):
        if -.8<t<3.7:
            a,b=s.point() or (x,y-30)
            _gleam(p,a,b,4+2*sin(t*16))
        if kind=='soulking':
            burst(p,46,-7,t-2.36,'#ffb146',46,18)
            for j in (-1,1):
                burst(p,x+j*57,-71,t-2.98,'#ffd769',38,22)
    # Reading from the edge of the instrument keeps the face unobstructed.
    for i in range(8):
        u=(t*(.37 if kind=='serenade' else .69)+i/8)%1
        sign=1 if i%2 else -1
        scale=sin(pi*u)
        xx=x+sign*(23+58*u+6*sin(8*u+i))
        yy=y-34-74*u+7*sin(10*u+i)
        if kind=='spotlight':
            _gleam(p,xx,yy,5*scale)
        else:
            _note(p,xx,yy,scale,24*sin(t*4+i),('#ffd570','#fe8bbb','#88ffe5')[i%3])

