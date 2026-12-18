"""The wheel stays in Jinbe's hands. The deck, mast and crew share its roll."""
from math import cos, sin, tau

from PySide6.QtGui import QColor

from crew_fx import _pose
from jinbe_crew import _fish, _show, _drop
from jinbe_crossing import _spray
from motion import clamp, lerp
from sprite_adventures import arc, ramp
from suit_fx import line, ring, tile
from suit_views import disk, metal, panel
from tempo_fx import _cloud, bolt, _sun
from treasure_fx import _gleam, _wash

GOLD=('#fff4ba','#ffd04b','#a95318')
INK='#411f29'
CREAM='#ffefca'


def _hull(p,w):
    # Exposed boards, brass gunwale, inset portholes and a curled prow.
    p.save()
    p.scale(w/125,1)
    panel(p,_wash(-10,42,('#f3a95b','#ba4430','#641f2d','#251933')),
          (-128,-9),(-104,-3,-34,-3,87,-3),(117,-5,133,-24),
          (130,11,97,26,74,28),(-75,28),(-113,26,-128,-9),edge=INK,width=1.6)
    for i in range(4):
        y=5+6*i
        line(p,-111+6*i,y,112-6*i,y,'#653029',.9)
    for x in range(-96,97,24):
        disk(p,(x,10),6,6,metal((x-2,6),10,GOLD),INK)
        disk(p,(x,10),4,4,QColor('#232842'))
        line(p,x-1,8,x+1,8,'#8ee5ff',1)
    line(p,-123,-3,96,-3,'#fec775',2)
    line(p,-126,-7,99,-7,CREAM,2)
    for i in range(12):
        a=tau*i/12
        line(p,122+11*cos(a),-12+11*sin(a),122+17*cos(a),-12+17*sin(a),'#ff9335',5)
    disk(p,(122,-12),13,13,metal((120,-18),20,GOLD),INK)
    for x in (117,127):disk(p,(x,-14),1.8,2.6,QColor(INK))
    ring(p,122,-12,6,INK,1.3,210,120)
    p.restore()


def _rigging(p,t,w):
    line(p,0,1,0,-123,'#763d2e',5)
    line(p,0,-124,0,-108,'#efa13d',2)
    panel(p,QColor('#e34742'),(0,-123),(-18,-129,-19,-116,-39,-123+6*sin(t*6)),
          (-31,-112+7*sin(t*6)),(-15,-106,0,-113),edge=CREAM)
    _gleam(p,-10,-117,4)
    for sign in (-1,1):
        line(p,0,-118,sign*w*.85,-4,'#764336',1.6)
        line(p,0,-116,sign*w*.81,-3,CREAM,.7)
        line(p,sign*w*.82,-6,sign*w*.82,-87,'#91452a',3)
        for i in range(5):
            x0=(.15*i+.07)*sign*w
            x1=(.15*i+.22)*sign*w
            y0=-93-9*(5-i)/5
            y1=y0+1.8
            y=-30+7*sin(t*2)
            panel(p,_wash(y0,73,('#fffde0','#ddaf75') if i%2==0 else ('#ff8b5c','#ac303c')),
                  (x0,y0),(x1,y1),(x1+9*sign,-67,x1,y),
                  (x0,y),(x0+9*sign,-67,x0,y0),edge='#9c654b',width=.4)
        line(p,0,-104,sign*w*.83,-94,'#783e2a',3)
        line(p,0,-105,sign*w*.83,-95,'#efc68f',1)


def _deckhand(p,actor,x,y,i,t):
    if actor is None:return
    p.save()
    u=(t*1.9-i*.13)%1
    p.translate(x,y-5*arc(u,0,1))
    p.scale(.53,.53)
    # Only use common poses, so replacements that lack the guest's idle
    # variants can still appear on deck.
    frame=(1,14,16,18,20,1)[int(u*6)] if t<3.48 else 1
    _pose(p,actor,frame if actor.parts.can(f'frame-{frame:02d}') else 1,
          0,0,-1 if x>0 else 1,6*sin(5*t+i))
    p.restore()


def _ocean(p,t,u):
    for j in range(3):
        for i in range(11):
            x=-89+28*i-((t*50+11*j)%28)
            y=1-(10+6*sin(i+j*2+t*6))*u+j*3
            panel(p,_wash(y-9,18,('#c4ffff','#39ccfa','#094488')),
                  (x-18,3),(x-4,y+5,x+5,y-7,x+17,y-5),
                  (x+7,y-1,x+18,y+3,x+21,3),edge='#b1f5ff',width=.6)


def _storm(p,t):
    v=_show(t,-1.84,3.14,.53)
    if v:
        p.save()
        p.setOpacity(p.opacity()*v)
        for i in range(39):
            u=(i*.618+t*1.68)%1
            x=-78+((i*129)%289)-28*u
            y=-172+150*u
            line(p,x,y,x-2,y+7,'#8ddeffff',1)
        for x in (-43,150):_cloud(p,x,-142,.68,True)
        for a,x in ((.22,150),(1.78,-43)):
            if a<t<a+.23:bolt(p,t-a,(x,-138),(x+17,-73))
        p.restore()
    if t>2.49:
        p.save()
        p.setOpacity(p.opacity()*ramp(t,2.49,3.26))
        _sun(p,t,151,-136)
        p.restore()


def _voyage(p,s,t,behind):
    whole=s.kind=='fullsail'
    v=_show(t,-2.36,4.85,.91)
    if not v:return
    w=125 if whole else 78
    p.setOpacity(p.opacity()*v)
    if behind:_storm(p,t)
    p.save()
    p.translate(s.dx,s.dy)
    p.rotate(s.hero.tilt.v*s.side)
    if behind:
        _rigging(p,t,w)
        if whole:
            # A raised platform over the wheel supports the centre lookout.
            for x in (-15,15):
                line(p,x,-54,x,-64,INK,3)
            line(p,-21,-64,21,-64,INK,5)
            line(p,-21,-65,21,-65,CREAM,1.6)
            for j,a in enumerate((s.brook,s.robin,s.franky,s.nami,s.usopp)):
                _deckhand(p,a,(j-2)*47,-54 if j!=2 else -64,j,t)
            for d in (-1,1):
                line(p,18*d,-54,113*d,-54,INK,5)
                line(p,18*d,-55,113*d,-55,'#ffca75',1.7)
            for j,(x,a) in enumerate(((-98,s.zoro),(-48,s.chopper),(49,s.luffy),(95,s.sanji))):
                _deckhand(p,a,x,0,6+j,t)
    else:
        _hull(p,w)
    p.restore()
    if not behind:
        _ocean(p,t,v)
        for at,d in ((.69,1),(2.,-1),(3.07,1)):
            _spray(p,48+w*d,t-at,.78)


def _rescue(p,s,t,behind):
    if behind:
        if t>-1.72:_spray(p,143,t+1.72,.9)
        return
    if not -1.64<t<4.57:return
    # Aim for the palms on the exact catch frame, then follow the keyed art.
    def hand(n):
        key=f'frame-{n:02d}'
        x,y=s.contact(key) if s.parts.can(key) else (22,-39)
        return 32+x,y-2
    if t<.76:
        a,b=hand(70)
        u=clamp((t+1.64)/2.4)
        x,y=lerp(143,a,u),lerp(0,b,u)-110*arc(u,0,1)
    elif 2.11<=t<2.89:
        x,y=hand(70)
        y-=73*arc(t,2.11,2.89)
    elif t>=3.82:
        a,b=hand(71)
        x=lerp(a,126,ramp(t,3.82,4.46))
        y=lerp(b,0,ramp(t,3.82,4.46))-38*arc(t,3.82,4.46)
    else:
        x,y=s.point() or hand(70)
        y-=2
    p.setOpacity(p.opacity()*_show(t,-1.64,4.57,.19))
    if s.luffy:
        p.save()
        p.translate(x,y)
        p.scale(.63,.63)
        air=t<.76 or 2.11<t<2.89 or t>3.82
        _pose(p,s.luffy,9 if air and s.luffy.parts.can('frame-09') else 1,
              0,0,-1,14*sin(6*t) if air else 0)
        p.restore()
    else:
        _fish(p,x,y-11,t,-1,1.6)
    for at in (.76,2.89):
        for d in (-1,1):
            _gleam(p,x+24*d,y-12,7*arc(t,at,at+.47))


def _lookout(p,s,t,behind):
    if not behind:
        if s.hero.clip_frame=='frame-81':
            _gleam(p,*(s.point() or (33,-61)),6+2*sin(t*11))
        return
    p.setOpacity(p.opacity()*_show(t,-1.1,4.7,.45))
    p.translate(116,-64+sin(4*t)*3)
    _sun(p,t,28,-52)
    disk(p,(0,0),52,51,QColor('#7027afdf'),'#aeffff')
    ring(p,0,0,47,'#e0fcff',.68)
    for i in range(12):
        a=tau*i/12
        line(p,43*cos(a),43*sin(a),47*cos(a),47*sin(a),CREAM)
    disk(p,(1,23),35,7,QColor('#ffe7aa'),INK)
    tile(p,10,7,19,12,2,'#a85232',INK)
    for j in range(3):line(p,10+j*8,7,10+j*8,20,'#ffbe52',2)
    line(p,-16,20,-9,-19,'#854a32',4)
    for i in range(5):
        x=-9+24*cos(2.1*i)
        panel(p,QColor('#52cf87'),(-9,-19),(x,-31-i*2,x,-9+6*sin(i+t)),(-9,-19),edge='#17644f')
    _gleam(p,20,6,4+3*sin(6*t))
    for i in range(4):_drop(p,-23+i*16,32+2*sin(t*6+i),1.25)


def draw(p,s,t,behind):
    if s.kind=='lifeguard':_rescue(p,s,t,behind)
    elif s.kind=='lookout':_lookout(p,s,t,behind)
    else:_voyage(p,s,t,behind)

