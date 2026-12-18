"""Contact-driven machinery, exhaust, projectiles, sparks and workshop props."""
from math import ceil, cos, exp, pi, sin, tau
from PySide6.QtGui import QColor
from motion import clamp, lerp
from sprite_adventures import arc, ramp
from suit_fx import burst, flare, line, ring, tile
from suit_views import disk, metal, panel
from treasure_fx import _gleam, _wash

INK='#10213c'
PALE='#e7feff'
GOLD='#ffc648'
CYAN='#4cdeff'
RED='#de3740'
STEEL=('#ebfcff','#5588ac','#25496b')
BRASS=('#fff0a1','#ffad24','#c85518')


def _show(t,a,b,d=.29):
    return ramp(t,a,a+d)*(1-ramp(t,b-d,b))


def _star(p,x,y,r,a,fill,edge):
    pts=[]
    for i in range(10):
        d=r if i%2==0 else r*.46
        pts.append((x+d*sin(a+i*pi/5),y-d*cos(a+i*pi/5)))
    panel(p,fill,*pts,edge=edge,width=max(1,r*.045))


def _salute(p,s,t,behind):
    u=max(_show(t,-.18,1.93),_show(t,2.06,3.91))
    if not u:return
    p.save()
    p.setOpacity(u)
    if behind:
        flare(p,0,-46,95,'#ff8234',.69)
        for i in range(12):
            a=i*tau/12+t*.54
            x,y=sin(a),cos(a)
            panel(p,_wash(-108,120,('#fff281','#ff9b32')),(x*26-y*2,y*26-43+x*2),
                  (x*(71+11*sin(19*i)),y*(71+11*sin(19*i))-43),
                  (x*26+y*2,y*26-43-x*2),edge=None)
        for i in range(7):
            a=i*pi/6
            _star(p,81*cos(a),-22-92*sin(a),6+2*sin(t*7+i),t*3+i,CYAN if i%2 else GOLD,INK)
    else:
        x,y=s.point() or (12,-60)
        _gleam(p,x+4,y-6,5+2*sin(7*t))
        for start in (0,2.15):
            burst(p,x,y,t-start,GOLD,52,18,.55)
    p.restore()


def _fist(p,s,x,y):
    key='frame-32'
    plug=s.parts.point(key,'grip')
    if not plug or not s.parts.can(key):
        disk(p,(x+8,y),9,7,metal((x+6,y-3),14,STEEL),INK)
        return
    p.save()
    p.translate(x,y)
    scale=14/max(.1,s.parts.box[key].height())
    p.scale(scale,scale)
    p.translate(-plug[0],-plug[1])
    s.parts.draw(p,key)
    p.restore()


def _bell(p,t):
    # The two hits send the pivoting brass bell swinging at different heights.
    f=_show(t,-1.81,4.31,.43)
    if not f:return
    height=-51+25*ramp(t,1.74,2.52)
    swing=sum(42*exp(-2.65*(t-hit))*sin(11*(t-hit)) for hit in (.40,2.73) if t>hit)
    p.save()
    p.setOpacity(f)
    p.translate(193,height-38)
    line(p,14,-3,14,38-height,INK,5)
    line(p,14,-3,14,38-height,'#df7051',2.6)
    line(p,-4,0,14,0,INK,5)
    line(p,-4,0,14,0,RED,3)
    tile(p,1,32-height,25,6,2,INK)
    disk(p,(0,0),4,4,QColor(GOLD),INK)
    p.rotate(-swing)
    line(p,0,2,0,29,INK,2.5)
    disk(p,(0,52),4,4,QColor('#ca6424'),INK)
    panel(p,_wash(24,24,BRASS),(-15,47),(-8,41,-14,25,0,25),(14,25,8,41,15,47),edge=INK)
    tile(p,-16,45,32,5,2,GOLD,INK)
    line(p,-5,31,-8,41,PALE,1.6)
    for hit in (.4,2.73):
        u=clamp((t-hit)/.58)
        if 0<u<1:
            p.setOpacity(1-u)
            for r in (19,24):
                ring(p,0,40,r+7*u,PALE,1.5,34,57)
                ring(p,0,40,r+7*u,PALE,1.5,99,49)
    p.restore()


def _chain(p,s,t,behind):
    if behind:
        _bell(p,t)
        return
    starts=(0.,2.52)
    for start,duration in zip(starts,(1.74,.92)):
        age=t-start
        if 0<=age<duration:
            x,y=s.point() or (33,-42)
            u=age/duration
            travel=1-(1-clamp(u/.24))**3-ramp(u,.58,1)
            end=lerp(x,167,travel)
            rise=((-26 if start else -51)-y)*travel
            sag=(14+4*sin(17*age))*arc(u,.08,.96)
            n=max(1,ceil((end-x)/5.2))
            for j in range(n):
                f=(j+.5)/n
                q=x+(end-x)*f
                h=y+rise*f+sag*4*f*(1-f)
                disk(p,(q,h),3.3,1.8 if j%2 else 1.,QColor(INK),CYAN if j%3==0 else '#a8b7cb')
            _fist(p,s,end,y+rise)
            if .07<u<.29:
                for j in (-1,1):
                    line(p,end-26,y+rise+7*j,end-3,y+rise+7*j,PALE,1.2)
        burst(p,184,-48 if not start else -26,age-duration*.23,GOLD,35,12,.43)
        burst(p,34,-43,age-duration,CYAN,17,8,.34)


def _drone(p,t):
    # A little target with a dented rotor returns under a flag of surrender.
    f=_show(t,-1.81,4.32,.5)
    if not f:return
    hit=ramp(t,.48,.93)
    damaged=t>1.58
    x=184+21*hit-41*ramp(t,1.63,2.67)
    y=-45+(1-hit)*sin(6*t)*4-40*arc(t,.48,1.95)+24*ramp(t,1.58,2.07)
    p.save()
    p.setOpacity(f)
    p.translate(x,y)
    p.rotate(720*ramp(t,.48,1.75)+13*hit)
    for j in (-1,1):
        line(p,6*j,8,10*j,14,INK,2.8)
        line(p,8*j,14,13*j,14,INK,3)
    if damaged:
        u=ramp(t,2.05,2.61)
        if u:
            line(p,8,0,12,-38*u,INK,2.8)
            line(p,8,0,12,-38*u,GOLD,1.4)
            panel(p,PALE,(12,-38*u),(1,-42*u,-13,(-35+2*sin(t*9))*u),(-12,-22*u),
                  (1,-29*u,11,-24*u),edge=INK)
        for i in range(5):
            v=(t*1.6+.2*i)%1
            disk(p,(-7-12*v,-12-29*v),2+5*v,2+5*v,QColor(69,91,119,int(160*(1-v))))
    else:
        line(p,0,-9,0,-16,INK,3)
        disk(p,(0,-15),16*abs(cos(23*t)),1.7,QColor(GOLD),INK)
    disk(p,(0,0),17,13,metal((-5,-7),24,STEEL if damaged else ('#ffb85a','#ff483f','#7c1730')),INK)
    tile(p,-16,-5,27,11,4,INK)
    if damaged:
        for j in (-9,3):
            line(p,j-2,-2,j+2,3,PALE,1.25)
            line(p,j+2,-2,j-2,3,PALE,1.25)
    else:
        for j in (-9,3):
            line(p,j-2,-1,j+1,2 if j<0 else -3,CYAN,2)
    p.restore()


def _beam(p,s,t,behind):
    if behind:
        _drone(p,t)
        return
    if -.78<=t<1.77:
        x,y=s.point() or (33,-40)
        charge=ramp(t,-.78,.35)*(1-ramp(t,1.41,1.77))
        flare(p,x,y,34*charge,'#2297ff',.92)
        for j in range(8):
            a=pi*j/4+6*t
            ring(p,x,y,17*charge,CYAN,1.5,a*180/pi,21)
            _gleam(p,x+21*charge*cos(a),y+21*charge*sin(a),1.5*charge)
        disk(p,(x,y),9*charge,9*charge,metal((x,y),10,(PALE,CYAN,'#0b7fff')))
        v=_show(t,.35,1.65,.19)
        if v:
            x2=lerp(x,192,ramp(t,.35,.5))
            for w,c in ((21,'#354fc6ff'),(12,'#d514a3fc'),(8,CYAN),(4,PALE)):
                line(p,x,y,x2,y,c,w*v)
            for i in range(5):
                f=(t*2+i*.2)%1
                disk(p,(lerp(x,x2,f),y),2,14*v,QColor('#60bcf5ff'),PALE)
            flare(p,x,y,22,PALE,v)
    burst(p,197,-45,t-.53,CYAN,44,18,.64)


def _salvo(p,s,t,behind):
    if behind:return
    if -.58<t<2.26:
        x,y=s.point() or (40,-40)
        for j,start in enumerate((.12,.57,1.02)):
            u=(t-start)/.65
            dest=(185,-98+j*35)
            if 0<u<1:
                rise=dest[1]-y
                px,py=lerp(x,dest[0],u),y+u*rise-25*arc(u,0,1)
                for i in range(1,9):
                    v=max(0,u-i*.026)
                    q=QColor(238,249,255,165-18*i)
                    disk(p,(lerp(x,dest[0],v),y+v*rise-25*arc(v,0,1)),1+i*.4,1+i*.4,q)
                flare(p,px-5,py,12,GOLD,.97)
                tile(p,px-7,py-3,11,6,2,PALE,INK)
                panel(p,RED,(px+2,py-3),(px+12,py),(px+2,py+3),edge=INK)
            burst(p,x,y,t-start,GOLD,21,8,.24)
            burst(p,*dest,t-start-.65,'#ffaf49',37,13,.48)
            if 1<u<1.4:
                _star(p,*dest,13*arc(u,1,1.4),u,RED,GOLD)


def _air(p,s,t,behind):
    if behind:
        for i in range(7):
            u=(t-.34-i*.105)/1.19
            if 0<u<1:
                p.save()
                p.setOpacity(sin(pi*u))
                p.translate(35+155*u,-41-18*u)
                p.scale(.27+u*.07,1)
                ring(p,0,0,14+27*u,PALE,4.5,120*i+184*u,290)
                ring(p,0,0,11+27*u,CYAN,1.9,90*i+150*u,244)
                p.restore()
        return
    for i in range(14):
        u=(t-.27-(7*i%19)*.041)/1.68
        if 0<u<1:
            p.save()
            p.translate(58+(i%5)*26+93*u,-6-(44+42*(i%3))*arc(u,0,1))
            p.rotate(i*33+u*466)
            panel(p,'#8adc70' if i%2 else '#ffe280',(-5,0),(-1,-5,6,0),(1,5,-5,0),edge='#585f41')
            p.restore()
    burst(p,39,-39,t-.35,PALE,42,13,.33)
    burst(p,-60,-6,t-1.48,GOLD,24,9,.45)



def _robot(p,s,t,behind):
    f=_show(t,-.78,4.33,.46)
    if behind and f:
        p.save()
        p.setOpacity(f)
        p.translate(s.dx,s.dy-35*s.hero.scale.v)
        flare(p,0,0,106,'#39a9f3',.67)
        for i in range(24):
            angle=i*pi/12+t*.91
            x,y=sin(angle),cos(angle)
            end=94 if i%3==0 else 87
            line(p,x*83,y*83,x*end,y*end,PALE,2)
            ring(p,0,0,80,CYAN,1.7,i*15-52*t,12)
        p.restore()
        return
    if not behind:
        for j,start in enumerate((.0,.30,.72,1.08)):
            for sign in (-1,1):
                burst(p,sign*(26+3*j),-33-21*j,t-start,PALE,26,8,.36)
        burst(p,62,-65,t-1.95,RED,47,17,.39)
        burst(p,7,-9,t-3.04,GOLD,57,18,.54)
        burst(p,s.dx,-63,t-3.74,CYAN,64,19,.53)


def _switch(p,s,t,behind):
    if not behind:
        for j,start in enumerate((0,.83,1.66,2.64)):
            burst(p,0,-64,t-start,(CYAN,RED,GOLD,PALE)[j],49,17,.43)
    elif -.45<t<3.22:
        f=_show(t,-.45,3.22)
        for j in range(3):
            x=60+j*27
            tile(p,x,-53,24,29,4,INK,GOLD)
            idx=min(2,max(0,int(t/.83)))
            _star(p,x+12,-39,(6+4*(j==idx))*f,j+t*2,[CYAN,GOLD,RED][j],PALE)
            if j==idx:_gleam(p,x+12,-62,5*f)


def _stairs(p,s,t,behind):
    if not behind:
        for i,(x,y) in enumerate(s.steps[1:]):
            burst(p,x,y,t-(i+1)*.4,GOLD,19,9,.32)
        burst(p,153,-4,t-3.91,CYAN,29,12,.41)
        return
    for i,(x,y) in enumerate(s.steps[1:]):
        u=_show(t,.4*i-.49,3.32+i*.14,.43)
        if not u:continue
        p.save()
        p.translate(x+32*(1-u)**2,y*u)
        p.setOpacity(u)
        line(p,8,-y*u,8,4,INK,4.7)
        line(p,8,-y*u,8,4,CYAN,1.8)
        line(p,-8,5,8,17,'#9f5133',2)
        p.rotate((1-u)*76)
        tile(p,-11,0,23,7,1.5,'#b05d33',INK)
        line(p,-10,1,11,1,'#ffcd72',1.9)
        for x0 in (-7,8):disk(p,(x0,4),1,1,QColor(GOLD),INK)
        p.restore()


def _repair(p,s,t,behind):
    if behind:return
    if -1.56<t<3.41:
        x,y=s.point() or (21,-29)
        for a in (-1.1,-.54,.44,.92,1.39,1.87,2.06,2.33,2.92):
            if a<t<a+.39:
                burst(p,x,y,t-a,CYAN if 1.8<a<2.5 else GOLD,29,11,.39)
        u=_show(t,-1.56,3.41)
        p.save()
        p.setOpacity(u)
        tile(p,55,-85,66,31,6,'#dd102139',CYAN)
        ring(p,71,-69,8,CYAN,2,90,-360*ramp(t,-1.33,3.1))
        for j in range(5):
            c=GOLD if 1.87<t<2.38 else ('#65ffd6' if t>-.77+j*.8 else '#305e80')
            line(p,87+j*6,-63,87+j*6,-66-2.2*j,c,3.6)
        p.restore()
    if 3.55<t<4.55:
        _gleam(p,-24,-58,9*arc(t,3.55,4.55))


def _refuel(p,s,t,behind):
    if not -1.91<t<4.42:return
    u=_show(t,-1.91,4.42)
    if behind:
        p.save()
        p.setOpacity(u)
        tile(p,103,-65,7,14,2,GOLD,INK)
        tile(p,49,-72,56,28,5,INK,PALE)
        for i in range(5):
            active=i==0 or t>(.51+i*.55)
            c=('#ff494f' if t<.92 else '#60ffb8') if active else '#395069'
            tile(p,54+10*i,-67,7,18,1,c)
        p.restore()
    elif .6<t<3.86:
        for i in range(13):
            a=(t*1.35+i*.49)%1
            r=1+.9*cos(i)
            ring(p,-17+36*sin(i*4+t),-40-59*a,r,'#ffde85',.85)
        burst(p,88,-61,t-2.7,GOLD,28,12,.57)


def _stereo(p,s,t,behind):
    if behind or not -.6<t<4:return
    for j,point in enumerate((s.point(),s.point('grip'))):
        if not point:continue
        x,y=point
        beat=(t*2)%1
        c=('#ffdf50','#67fdff')[j]
        flare(p,x,y,12,c,1-beat)
        ring(p,x,y,6+4*beat,c,1.1*(1-beat))
        for i in range(4):
            u=(t*.8+i*.25)%1
            sign=j*2-1
            p.save()
            p.translate(sign*(40+u*38+6*sin(u*7+i)),-40-75*u)
            p.rotate(12*sign*sin(t*5+i))
            p.setOpacity(sin(u*pi)*_show(t,-.6,4))
            disk(p,(0,0),3.8,2.8,QColor(c),INK)
            line(p,3,0,3,-12,c,2.15)
            line(p,3,-12,9,-9,c,2.7)
            p.restore()


def _parcel(p,s,t,behind):
    if behind or not -.72<t<3.29:return
    # The package lands on the palm, then rides a curved path into the notch.
    hand=s.contact('frame-89') if s.parts.can('frame-89') else (25,-44)
    f=clamp((t+.72)/1.44)
    u=ramp(t,1.53,3.26)
    hx,hy=s.hook
    if .66<t<1.16 and s.hero.clip_frame=='frame-89':
        palm=s.point()
        if palm:hand=(palm[0],palm[1]-s.dy)
    x=lerp(hand[0]+98*(1-f),hx,u)+76*arc(u,0,1)
    y=lerp(hand[1]-14-120*(1-f*f)+s.dy,hy,u)
    p.save()
    p.translate(x,y)
    p.rotate(-270*(1-f)+360*u)
    shrink=1-.98*ramp(u,.82,1)
    p.scale(shrink,shrink)
    tile(p,-13,-12,26,24,3,'#d08237',INK)
    tile(p,-14,-13,28,7,1,'#ffbe5e',INK)
    line(p,0,-12,0,11,RED,5.)
    disk(p,(0,2),6,6,QColor('#167e99'),INK)
    line(p,-3,2,-1,4,PALE,1.6)
    line(p,-1,4,3,0,PALE,1.6)
    p.restore()
    burst(p,*hand,t-.72,GOLD,27,12,.48)
    _gleam(p,x-10,y-11,5*arc(t,1.06,1.95))


def _jet(p,s,t,behind):
    key=s.hero.clip_frame
    if behind and s.kind=='notchweld':
        u=_show(t,-.93,3.44,.44)
        if u:
            x,y=s.dx,s.dy+3
            tile(p,x-26*u,y,52*u,6,2,INK,CYAN)
            for sign in (-1,1):flare(p,x+18*sign,y+6,12,CYAN,.8)
        return
    if behind:return
    if key in ('frame-46','frame-47','frame-48'):
        for name in (('carry',) if key=='frame-48' else ('carry','grip')):
            point=s.point(name)
            if not point:continue
            p.save()
            p.translate(*point)
            p.rotate(s.hero.tilt.v*s.side)
            p.scale(s.hero.face*s.side,1)
            p.rotate(90 if key=='frame-48' else 39 if key=='frame-47' else 0)
            length=25+6*sin(69*t)
            flare(p,0,0,16,'#149afd',.85)
            for r,c in ((5,'#1f7eff'),(3.3,CYAN),(1.9,PALE)):
                panel(p,c,(-r,0),(-r,length*.46,0,length),(r,length*.46,r,0),edge=None)
                length*=.77
            for i in range(5):
                u=(t*3.6+i*.2)%1
                disk(p,(sin(i*7)*9*u,14+u*21),1-u,1-u,QColor(CYAN))
            p.restore()
    if s.kind=='notchweld' and -.53<t<2.86:
        x,y=s.point() or (s.dx+22,s.dy-15)
        tx,ty=s.repair
        # Telescoping torch and articulated elbow reach above his hair.
        mx=max(x+17,tx+12)
        my=y-21
        for c,w in ((INK,5),('#ccdae2',3)):
            line(p,x,y,mx,my,c,w)
            line(p,mx,my,tx,ty,c,w)
        disk(p,(mx,my),4,4,metal((mx-1,my-1),6,BRASS),INK)
        flare(p,tx,ty,19,CYAN,.88)
        disk(p,(tx,ty),2.4,2.4,QColor(PALE))
        for i in range(17):
            u=(i*.41+t*2.42)%1
            a=cos(i*31)*19
            line(p,tx+a*u,ty+23*u*u,tx+a*(u+.04),ty+24*(u+.04)**2,GOLD if i%2 else CYAN,1.15)
    burst(p,s.dx,-6,t-(4.08 if s.kind=='notchweld' else 4.02),GOLD,43,14,.45)


_SCENES={'superpose':_salute,'strongright':_chain,'radical':_beam,'weaponsleft':_salvo,
         'general':_robot,'coupvent':_air,'hairdial':_switch,'skywalksteel':_stairs,
         'repair':_repair,'colacell':_refuel,'speakers':_stereo,'delivery':_parcel,
         'notchweld':_jet,'jetpack':_jet}


def draw(p,s,t,behind):
    _SCENES[s.kind](p,s,t,behind)

