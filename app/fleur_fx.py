"""Flower hands, a second Robin, and small shipboard discoveries."""
from math import cos, pi, sin
from PySide6.QtGui import QColor

from motion import clamp
from petal_fx import scatter, petal, whirl
from sprite_adventures import arc, ramp
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, panel
from treasure_fx import _gleam, _wash

INK='#202239'
MINT='#88f6eb'
GOLD='#ffc66c'
PINK='#ff7da7'
CREAM='#fff1d7'


def _show(t,a,b,d=.32):
    return ramp(t,a,a+d)*(1-ramp(t,b-d,b))


def _halo(p,s,t,behind):
    if behind:
        for i in range(6):
            elapsed=t-abs(i-2.5)*.11
            f=_show(elapsed,-.52,3.20,.4)
            a=(-108+i*43.2)+sin(t*3+i)*6+34*(1-f)
            x,y=68*sin(a*pi/180),-40-68*cos(a*pi/180)
            pose=1 if elapsed<1.24 else 3 if elapsed<1.53 else 4 if elapsed<1.86 else 2
            s.arm(p,pose,x,y,a,61,f)
            if f:
                _gleam(p,x*f,y*f-36*(1-f),3*arc(elapsed,-.18,.33))
        return
    scatter(p,t+.42,0,-36)
    scatter(p,t-2.96,0,-37,67)


def _devil(p,s,t,behind):
    if behind:
        u=_show(t,-.66,3.81,.46)
        p.save()
        p.setOpacity(p.opacity()*u)
        p.translate(s.dx,-79+s.dy*.68)
        flare(p,0,0,113,'#b008d5',.64)
        for i in range(2):
            r=77+i*6
            for j in range(8):
                a=(18*t if i else -14*t)+j*45
                ring(p,0,0,r,'#fe649c' if i else '#cc8dff',1.5,a,37)
                if i:
                    phi=-a*pi/180
                    _gleam(p,cos(phi)*r,sin(phi)*r,1.6)
        p.restore()
        # Summon a second pair of dark palms that close into fists.
        for sign in (1,-1):
            u=_show(t,.53,2.46,.27)
            a=arc(t,1.44,2.28)
            if not u:continue
            p.save()
            p.setOpacity(p.opacity()*.76)
            x=s.dx+sign*(91-30*a)
            y=-69-40*sin(2*t)-24*arc(t,.95,1.73)+34*a
            size=min(69.,max(34.,-y))
            s.arm(p,1 if t<1.14 else 3 if t<1.39 else 4,x,min(-34.,y),19*sign,size,u)
            flare(p,x,y,32,'#a40bde',.7)
            p.restore()
    else:
        whirl(p,0,t+.36,False)
        scatter(p,t-.04,0,-71,95,27)
        scatter(p,t-3.17,s.dx,-77,88,29)
        for sign in (1,-1):
            burst(p,s.dx+sign*50,-8,t-2.09,'#ee87ff',61,11,.58)
        if 2.09<t<2.77:
            v=(t-2.09)/.68
            p.save()
            p.translate(s.dx,-6)
            p.setOpacity(1-v)
            p.scale(1,.13)
            ring(p,0,0,128*v,'#f1bcff',4.)
            p.restore()


def _parcel(p,x,y,a):
    p.save()
    p.translate(x,y)
    p.rotate(a)
    tile(p,-14,-13,28,26,2,'#be4161',INK)
    tile(p,-16,-14,32,6,1,'#f46679',INK)
    line(p,0,-13,0,12,GOLD,4.)
    for i in (-1,1):
        panel(p,'#ffc24a',(0,-13),(i*13,-13,i*11,-27,0,-13),edge='#803e31')
    p.restore()


def _catch(p,s,t,behind):
    if behind:
        u=_show(t,-.57,3.75,.38)
        dip=10*arc(t,.93,1.38)+6*arc(t,1.57,1.91)
        x=114-56*ramp(t,2.,2.97)
        y=-68+dip+23*ramp(t,2.,2.97)
        s.arm(p,5,x,y,0,-y+2,u)
        if u:
            scatter(p,t+.44,110,-7,32,10)
            scatter(p,t-3.34,x,-18,48,14)
        return
    if not -.65<t<3.61:return
    p.save()
    p.setOpacity(_show(t,-.65,3.61))
    v=clamp((t+.65)/1.58)
    x=114+35*(1-v)-56*ramp(t,2.,2.97)
    y=-173+90*v*v
    y-=24*arc(t,.94,1.57)+6*arc(t,1.58,1.91)
    y+=23*ramp(t,2.,2.97)
    _parcel(p,x,y,310*(v-1)+14*arc(t,.94,1.57))
    burst(p,114,-71,t-.93,GOLD,29,10,.42)
    _gleam(p,x+13,y-10,4.1*arc(t,2.49,3.5))
    p.restore()


def _flight(p,s,t,behind):
    if behind:
        for i in range(22):
            u=(t-.042*i)/3.62
            if 0<u<1:
                x=144*ramp(u,0,1)
                y=-min(95,s.roof)*arc(u,0,1)
                petal(p,x-6+sin(i*5)*6,y-23+17*cos(i*4+t),i,u*28+i,3.7*(1-i/22))
    else:
        scatter(p,t,0,-16,34,12)
        scatter(p,t-3.58,144,-18,31,13)


def _twin(p,s,t,behind):
    u=_show(t,-.12,3.71,.32)
    x=115-38*ramp(t,.74,1.64)+26*ramp(t,2.57,3.31)
    if behind and u:
        key=(28 if t<.21 else 30 if t<.53 else 3 if t<.74 else
             13+int(16*t)%8 if t<1.64 else 29 if t<2.015 else 26 if t<2.41 else
             4 if t<2.95 else 27)
        frame=f'frame-{key:02d}'
        if s.parts.can(frame):
            p.save()
            p.translate(x,-7*arc(t,1.80,2.39))
            p.setOpacity(u)
            p.scale(-3.1,3.1)
            p.translate(0,-s.hero.foot)
            s.parts.draw(p,frame)
            p.restore()
    whirl(p,x,t+.4,behind)
    whirl(p,x,t-3.05,behind,True)
    if not behind and 2.12<=t<2.43:
        x,y=s.point() or (53,-54)
        burst(p,x,y,t-2.12,'#fff1a5',23,9,.31)


def _jump(p,s,t,behind):
    whirl(p,0,t+.06,behind)
    whirl(p,0,t-2.39,behind,True)
    if not s.remote:
        whirl(p,126,t-.04,behind,True)
        whirl(p,126,t-2.38,behind)
    if not behind:return
    dest=206 if s.remote else 126
    for i in range(19):
        for start,direction in ((.02,1),(2.28,-1)):
            u=(t-start-.014*i)/.67
            if 0<=u<1:
                x=dest*(u if direction==1 else 1-u)
                y=-38-83*arc(u,0,1)+13*sin(i+t*9)
                petal(p,x,y,i,7*u+i,4*sin(pi*u))


def _steps(p,s,t):
    for i,(x,y) in enumerate(s.stairs[1:]):
        f=_show(t,-.63+.393*i,3.08+.11*i,.35)
        s.arm(p,5,x,y+2,0,-y+1,f)
        if f:
            scatter(p,t-.4*(i+1),x,y,15,6,.35)
            scatter(p,t-2.91-.11*i,x,y,23,8,.54)


def _cursor(p,s,t,behind):
    if not behind:return
    x,y=s.cursor
    u=_show(t,-.74,3.51,.41)
    if not u:return
    p.save()
    p.setOpacity(u)
    r=18-9*arc(t,.44,1.76)
    for i in range(4):
        ring(p,x,y,r,MINT,1.35,90*i+32*t,45)
    v=arc(t,.33,2.08)
    s.arm(p,7 if t<.81 else 8 if t<1.56 else 1,x,y+19*(1-v),8,min(115,-y),u)
    _gleam(p,x,y,4*v)
    p.restore()


def _reading(p,s,t,behind):
    if s.kind=='booknap':
        if behind:
            s.arm(p,5,-8,-17,-6,19,_show(t,-.91,4.07,.42))
        elif .78<t<3.25:
            for i in range(3):
                u=((t-.78)/1.43+i/3)%1
                x,y=21+u*17+3*sin(7*u),-68-u*37
                r=2+2*u
                p.save()
                p.setOpacity(sin(pi*u)*_show(t,.78,3.25))
                for a,b,c,d in ((-1,-1,1,-1),(1,-1,-1,1),(-1,1,1,1)):
                    line(p,x+a*r,y+b*r,x+c*r,y+d*r,CREAM,r*.46)
                p.restore()
        return
    if behind:
        f=_show(t,-.38,4.05,.37)
        if not f:return
        y=-46+sin(t*3)*2
        s.arm(p,5,68,y,0,-y,f)
        p.save()
        p.translate(68,y)
        p.scale(f,f)
        for sign in (1,-1):
            p.save()
            p.scale(sign,1)
            panel(p,'#074546',(0,-1),(21,-6),(21,-22),(0,-17),edge=GOLD)
            panel(p,CREAM,(0,-17),(8,-23,20,-22),(20,-20),(9,-20,0,-16),edge=None)
            ring(p,11,-13,4,GOLD,1.)
            p.restore()
        a=cos(4*t)
        panel(p,'#fff9df',(0,-17),(7*a,-21,19*a,-25),(18*a,-22),(0,-16),edge=None)
        p.restore()
    elif 0<t<4.1:
        tip=s.point()
        if not tip:return
        x,y=tip
        for i in range(7):
            u=(t*1.3+i/7)%1
            disk(p,(x+sin(6*u)*2,y-u*15),.7+u,1.6,QColor(255,255,255,int(138*(1-u))))


def _stone(p,s,t,behind):
    if not behind:
        if -.50<t<1.3:
            tip=s.point()
            if tip:_gleam(p,*tip,2+1.8*sin(t*16))
        scatter(p,t-2.14,78,-58,49,15)
        return
    f=_show(t,-1.99,4.32,.42)
    if not f:return
    p.save()
    p.setOpacity(f)
    p.translate(45,21*(1-f))
    panel(p,'#32405b',(64,-56),(77,-63),(77,-8),(64,0),edge=INK)
    panel(p,'#9aa0ad',(0,-56),(13,-63),(77,-63),(64,-56),edge=INK)
    panel(p,_wash(-56,56,('#63758b','#46536f','#283349')),(0,0),(0,-56),(64,-56),(64,0),edge=INK)
    for j in range(4):
        for i in range(6):
            x,y=7+10*i,-47+12*j
            a=ramp(t,.34+.114*i+.16*j,1.21+.114*i+.16*j)
            c=QColor(int(21+111*a),int(33+216*a),int(63+180*a))
            if a>0:flare(p,x,y,8,MINT,.38*a)
            n=(i*3+j*7+i*j)%5
            if n==1:
                ring(p,x,y,3.1,c,1.45)
                line(p,x-1,y,x+1,y,c,1.)
            else:
                line(p,x-3,y+3,x+2-n,y-3,c,1.6)
                line(p,x+2-n,y-3,x+3,y+2,c,1.6)
                line(p,x-3,y-3+n,x+3,y-1+n,c,1.25)
    v=ramp(t,1.81,2.58)
    if v:
        p.translate(37,-61-26*v+2*cos(t*5))
        p.scale(v,v)
        flare(p,0,0,30,MINT,.85)
        panel(p,'#1388bf',(-10,0),(0,-16),(10,0),(0,16),edge=CREAM)
        panel(p,'#82fff9',(-10,0),(0,-16),(2,1),edge=None)
        panel(p,'#59cadb',(10,0),(0,16),(2,1),edge=None)
        _gleam(p,-5,-7,4+2*sin(t*7))
    p.restore()


def _garden(p,s,t,behind):
    if behind:
        for row in range(2):
            for j in range(13):
                x=-86+j*21+row*10
                u=t-j*.09-row*.23
                f=_show(u,-.57,2.94,.5)
                if not f:continue
                h=58+row*28+29*cos(.032*(x-38)-t*3)
                angle=11*sin(t*3-j*.65)
                pose=3 if u<.02 else 1 if u<2.42 else 2
                s.arm(p,pose,x,-h,angle,h,f)
        if s.dy<0:s.arm(p,5,s.dx,s.dy+1,0,2-s.dy,clamp(-s.dy/12))
    else:
        for i in range(6):
            scatter(p,t-i*.32-.19,-74+i*40,-69+13*cos(i),54,11,1.43)
        whirl(p,s.dx,t-3.13,False)


_SCENES={'seis':_halo,'demonio':_devil,'gigantesco':_catch,'cuerpo':_twin,
         'wings':_flight,'petaljump':_jump,'cursorbloom':_cursor,'booknap':_reading,
         'cafe':_reading,'poneglyph':_stone,'milfleur':_garden}


def draw(p,s,t,behind):
    if s.kind=='stairs':
        if behind:_steps(p,s,t)
    else:
        _SCENES[s.kind](p,s,t,behind)

