"""Expressive helper drone and its short encounters with the v6 suit.

All times are simulation seconds. Targets are local to the animated suit, so a
tug on the tether or a mirrored stage carries the bot, tools and ball with it.
"""
from math import sin, cos, pi, atan2, radians, degrees, hypot, sqrt
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QLinearGradient
from motion import clamp, lerp, smooth
from suit_views import metal, disk, panel

DURATIONS = dict(tools=4.4, heist=5.3, foam=4.6, repair=5.4, catch_ball=5.1, guard=5.8)
GROUND = {'heist','repair','guard'}
_PALETTES = {
    'mint': ('#90fff4','#23bcb2','#126778'),
    'violet': ('#f6b9ff','#cb60e7','#69379f'),
    'amber': ('#ffed94','#ff9d50','#9f4412'),
}
_WHITE = ('#ffffff','#e1f6ff','#8ca9bc','#49657c')
_INK = '#152536'
_DARK = '#0a1628'


def _line(p,a,b,c,width):
    p.setPen(QPen(QColor(c),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.drawLine(QPointF(*a),QPointF(*b))


def _arc(p,box,start,span,c,width):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(c),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    p.drawArc(QRectF(*box),round(16*start),round(16*span))


def _limb(p,side,target,colours):
    x,y = 13*side,3
    tx,ty = target
    dx,dy = tx-x,ty-y
    d = max(.1,hypot(dx,dy))
    # Flexible segmented tool arm, with two hinged links and a pivoting claw.
    a = min(7,sqrt(max(0,9**2-(d/2)**2)))*side
    elbow = (x+.5*dx-dy*a/d,y+.5*dy+dx*a/d)
    for start,end in [((x,y),elbow),(elbow,target)]:
        _line(p,start,end,_DARK,3.7)
        _line(p,start,end,'#8098af',2.2)
    disk(p,elbow,2.4,2.4,QColor(_INK))
    disk(p,elbow,1.25,1.25,QColor(colours[0]))
    p.save()
    p.translate(tx,ty)
    p.rotate(degrees(atan2(ty-elbow[1],tx-elbow[0])))
    disk(p,(-1,0),3,3.4,metal((-2,-2),6,_WHITE))
    for k in (-1,1):
        _line(p,(-1,k*2.5),(2,k*2.0),colours[1],1.8)
    p.restore()


def _display(p,t,look,mood,light):
    # Pan just the face within the glass to aim the bot at an object.
    p.save()
    p.translate(look*2,.15*sin(t*3.2))
    for s in (-1,1):
        x = 5*s
        blink = abs((t+.26)%3.4-1.7)
        c = '#ff8fa5' if mood=='love' else light
        if blink<.06 or mood=='sleep':
            _arc(p,(x-2,-4,4,2),200,140,c,1.5)
        elif mood in ('happy','cheeky') and (s==-1 or mood=='happy'):
            _arc(p,(x-1.9,-4.4,3.8,4),15,150,c,1.7)
        elif mood=='love':
            panel(p,QColor(c),(x,-4),(x-2,-8,x-4,-4,x-2,-2),(x,0),
                  (x+2,-2),(x+4,-4,x+2,-8,x,-4),edge=None)
        else:
            h = {'alert':3.7,'focus':1.7,'sad':2.1}.get(mood,2.7)
            disk(p,(x,-3),1.65,h,QColor(c))
            disk(p,(x-.35,-3.8),.63,.63,QColor('#f1ffff'))
            if mood in ('sad','focus'):
                slope = 1 if mood=='sad' else -1
                _line(p,(x-1.8*s,-5.9-slope),(x+1.5*s,-5.9+slope),c,1.05)
    if mood=='alert':
        disk(p,(0,1),1.25,1.5,QColor(light))
    elif mood=='sleep':
        disk(p,(0,.5),.5,.5,QColor(light))
    elif mood=='sad':
        _arc(p,(-1.6,.2,3.2,2.4),20,140,light,1.1)
    else:
        _arc(p,(-2,-1,4,2.5),190,160,light,1.1)
    p.restore()


def draw_bot(p,x,y,t,scale=1.,look=-1.,mood='happy',roll=0.,variant='mint',reach=None):
    """Draw a floating companion. Optional reach is a gripper target in caller space."""
    if scale<=.01:
        return
    colours = _PALETTES.get(variant,_PALETTES['mint'])
    light,accent,shade = colours
    look = clamp(look,-1.,1.)
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(x,y)
    p.rotate(roll)
    p.scale(scale,scale)
    if reach is not None:
        a = radians(roll)
        dx,dy = reach[0]-x,reach[1]-y
        target = ((dx*cos(a)+dy*sin(a))/scale,(-dx*sin(a)+dy*cos(a))/scale)
    for k in (-1,1):
        if reach is not None and (target[0]>=0)==(k>0):
            _limb(p,k,target,colours)
        else:
            disk(p,(k*14,5+sin(t*5+k)),3,4,metal((k*14-1,3),6,_WHITE),_INK)
    # A magnetically suspended drive ring, lit from below.
    hover = 1.25*sin(t*8)
    disk(p,(0,11),9,4,QColor(_INK))
    disk(p,(0,12),7,1.9,QColor(accent))
    disk(p,(0,13),4.5,1.2,QColor(light))
    disk(p,(0,14),11,5,metal((0,13),10,('#acf8ffff','#457ceeff','#0000d7ff')))
    _arc(p,(-6,14+hover,12,2.2),0,360,light,.8)
    # A springy aerial and two little stabilizer fins.
    tip = (-4+1.8*sin(t*4),-17.5+.6*cos(t*5))
    _line(p,(-2,-11),tip,_INK,2.5)
    disk(p,tip,2.15,2.15,QColor(light),shade)
    for k in (-1,1):
        disk(p,(15*k,-2),3.5,5.5,metal((15*k,-6),10,colours),_INK)
    # Enamel shell, rubber gasket, and domed OLED.
    panel(p,metal((-6,-10),26,_WHITE),(-15,-3),(-15,-10,-10,-13,0,-13),
          (11,-13,15,-9,15,-3),(15,6,10,11,0,11),(-12,11,-15,6,-15,-3),
          edge=_INK,width=.85)
    px = look*1.3
    p.save()
    p.translate(px,0)
    p.setBrush(metal((-6,-8),17,('#396480','#132d46','#061224')))
    p.setPen(QPen(QColor(_INK),1.2))
    p.drawRoundedRect(QRectF(-12.55,-9.3,25.1,14.7),6.4,6.4)
    _display(p,t,look,mood,light)
    p.restore()
    for j in (-1,0,1):
        _line(p,(j*2.7-0.6,8),(j*2.7+.6,8),shade,1.15)
    p.restore()



def _ease(t,a,b):
    return smooth((t-a)/(b-a))


def _window(t,a,b,c,d):
    return _ease(t,a,b)*_ease(t,d,c)


def _mix(a,b,u):
    return tuple(lerp(x,y,u) for x,y in zip(a,b))


def _move(pt,dx,dy):
    return pt[0]+dx,pt[1]+dy


def _arc_point(a,b,f,peak):
    x,y = _mix(a,b,f)
    return x,y-4*f*(1-f)*peak


def _hand(pose,amount):
    return _mix((15,21,25),pose,amount)


def animate(s,t):
    """Set the joints first. Props use the resulting hand and helmet sockets."""
    enter = _window(t,0,.58,s.duration-.56,s.duration)
    s.yaw = .39*enter
    if s.key=='tools':
        offer = _window(t,.22,.96,3.52,4.15)
        admire = _window(t,1.56,2.07,2.4,2.86)
        s.right = _hand(_mix((48,105,78),(48,157,103),admire),offer)
        s.fold = _window(t,1.22,1.39,3.12,3.32)
        s.nod = 11*offer-10*admire+5*sin(11*t)*admire
        s.lean = 5*offer
    elif s.key=='heist':
        # The bot steals the shell, darts just beyond reach, then gives it back.
        run = _window(t,1.42,1.88,3.2,3.68)
        reach = _window(t,1.03,1.52,3.62,4.34)
        surprise = _window(t,.76,1.12,1.40,1.76)
        s.helmet = 1.-_window(t,.83,.96,4.03,4.21)
        out = _ease(t,1.45,2.5)
        back = _ease(t,2.52,3.69)
        s.dx = 51*(out-back)
        s.stride = 3*(out+back) if run else None
        s.yaw = (.47+.28*run)*enter
        s.nod = -12*reach+4*run*sin(18*t)
        s.lean = -10*surprise+10*run
        s.right = _hand((113+24*sin(t*10),145+15*sin(t*10-.4),122),reach)
        s.left = tuple(-a for a in _hand((81-38*sin(t*10),105-29*sin(t*10),81),reach))
        s.duck = .38*_window(t,4.06,4.24,4.36,4.61)
    elif s.key=='foam':
        spray = _window(t,.75,1.09,1.77,2.23)
        wipe = _window(t,1.88,2.39,2.90,3.41)
        s.duck = .63*spray
        s.lean = -13*spray+3*wipe
        s.nod = -14*spray+10*wipe+7*sin(t*21)*_window(t,2.83,3.1,3.43,3.9)
        s.eyes_closed = .90<t<2.69
        s.yaw *= 1-wipe
        s.right = _hand((91,130,125),spray)
        s.right = _mix(s.right,(160+10*sin(16*t),225+18*cos(13*t),212),wipe)
    elif s.key=='repair':
        reach = _window(t,.41,.99,4.34,4.96)
        weld = _window(t,1.32,1.6,3.19,3.55)
        salute = _window(t,3.6,4.07,4.21,4.57)
        s.sit = _window(t,0,.56,3.68,4.35)
        s.nod = 14*reach-18*salute+2.8*sin(24*t)*weld
        s.lean = 3*reach
        s.right = _hand(_mix((45,95,58),(108,160,145),salute),reach)
        s.left = tuple(-a for a in _hand((25,-14,-21),reach))
        s.fold = .9*reach*(1-salute)
        s.wave = salute
        s.light = .8*salute
        s.eyes_closed = weld>.72
    elif s.key=='catch_ball':
        active = _window(t,.04,.59,4.49,4.99)
        # Crouch the arm on impact and extend it on the throw.
        beat = sin((t-.57)*pi/1.78)
        swing = cos((t-.57)*pi/.89)
        s.nod = active*(6-15*beat*beat)
        s.lean = active*5*swing
        s.right = _hand((64+17*swing,114+16*swing,72+31*swing),active)
        s.cup = active
        s.fold = active*max(0,-swing)
    elif s.key=='guard':
        sleep = _window(t,.12,.9,4.1,5.13)
        s.sit = _window(t,.04,.72,4.76,5.56)
        s.nod = sleep*(16+2.4*sin(4.6*t))
        s.lean = sleep*5
        s.yaw = .25*sleep
        s.eyes_closed = sleep>.43
        s.dim = .62*sleep
        s.right = _hand((16,-21,-40),sleep)
        s.left = tuple(-a for a in s.right)


def _wrench(p,position,roll):
    p.save()
    p.translate(*position)
    p.rotate(roll)
    for width,colour in ((5,_DARK),(3,'#bacad5'),(1,'#6694a9')):
        _line(p,(0,-9),(0,6),colour,width)
    for width,colour in ((5,_DARK),(3,'#e6f7ff')):
        _arc(p,(-4,-16,8,8),153,248,colour,width)
    disk(p,(0,6),3.2,3.2,QColor('#ffb649'),_INK)
    disk(p,(0,6),1.55,1.55,QColor('#88441a'))
    p.restore()


def _glint(p,x,y,r,c):
    if r>.12:
        p.save()
        p.translate(x,y)
        p.scale(r,r)
        panel(p,QColor(c),(0,-1),(.1,-.16),(1,0),(.1,.16),(0,1),(-.1,.16),(-1,0),(-.1,-.16),edge=None)
        p.restore()


def _heart(p,x,y,t):
    if not 0<t<1:
        return
    p.save()
    p.translate(x,y-t*17)
    z = sin(t*pi)**.55
    p.scale(z,z)
    panel(p,QColor('#ff6d98'),(0,-2),(-5,-8,-10,-2,-5,2),(0,7),
          (5,2),(10,-2,5,-8,0,-2),edge='#ffb9d4')
    disk(p,(-4,-2),1,1,QColor('#fff3f4'))
    p.restore()


def _tools(p,s,t):
    hand = s.hand()
    receive = _window(t,.57,1.26,3.18,3.96)
    handed = _window(t,1.18,1.42,3.01,3.33)
    inspect = _window(t,1.56,2.07,2.4,2.86)
    x,y = _mix((91,-53),(hand[0]+21,hand[1]-10),receive)
    x += 21*handed
    y += 3*sin(7*t)-13*handed
    tool = _mix((x-18,y+8),hand,receive)
    grip = _mix(tool,(x-19,y+11),handed)
    draw_bot(p,x,y,t,reach=grip,roll=7*sin(t*4),mood='love' if inspect>.7 else 'happy')
    angle = -23+42*inspect+12*sin(12*t)*inspect
    _wrench(p,tool,angle)
    a = radians(angle)
    _glint(p,tool[0]+12*sin(a),tool[1]-12*cos(a),7*inspect*abs(sin(10*t)),'#fff7b2')
    _heart(p,x,y-17,t-2.08)


def _heist(p,s,t):
    from suit_views import views
    head = s.head()
    theft = _window(t,.88,1.64,3.37,4.13)
    collect = _window(t,0,.77,4.21,4.96)
    # The shell stays attached to the same claw all the way home.
    helmet = _arc_point(head,(62+8*sin(7*t),-57+7*cos(9*t)),theft,13)
    x,y = _mix((90,-61),(helmet[0]+20,helmet[1]-22),collect)
    grip = _move(helmet,7,-10) if .66<t<4.40 else None
    draw_bot(p,x,y,t,roll=-12*theft+5*sin(6*t),reach=grip,mood='cheeky' if theft>.45 else 'happy')
    if s.helmet < 1:
        p.save()
        p.translate(*helmet)
        p.rotate(13*sin(11*t)*theft)
        p.setOpacity(p.opacity()*(1-s.helmet))
        p.scale(.415,.415)
        p.translate(0,40)
        views(s.body.c.parts).face(p,.24*theft)
        p.restore()
    _heart(p,x,y-14,(t-4.27)*1.28)


def _foam(p,s,t):
    head = s.head()
    spray = _window(t,.56,.84,1.45,1.91)
    x = 78+11*sin(2.7*t)+7*spray
    y = -42+8*cos(5*t)
    nozzle = (x-19,y+4)
    draw_bot(p,x,y,t,reach=nozzle,mood='alert' if .64<t<1.88 else 'sad' if t<3.6 else 'love',roll=12*spray)
    _line(p,(x-16,y+3),nozzle,_INK,6)
    disk(p,nozzle,2.6,2.6,QColor('#94dbff'))
    if spray:
        for j in range(15):
            u = (t*2.2+j/15)%1
            px,py = _arc_point(nozzle,(head[0],head[1]-7),u,11)
            radius = spray*(1.6+3*u)
            disk(p,(px,py+4*sin(8*j)),radius,radius,metal((px,py),7,('#ffffff','#bceaff','#75bdf1')))
    foam = _window(t,.81,1.16,2.48,2.99)
    if foam:
        for j in range(18):
            f = clamp((t-2.3-.3*sin(j*4))/.8)
            x0 = head[0]+14*cos(j*2.4)+15*f*sin(j)
            y0 = head[1]-9+7*sin(j*2.4)+.13*j+36*f*f
            r = (5+2*cos(j*9))*foam
            disk(p,(x0,y0),r,r,metal((x0-2,y0-2),8,('#ffffff','#d9f7ff','#9cd5fc')))
            disk(p,(x0-r*.35,y0-r*.35),r*.24,r*.2,QColor('white'))
    _heart(p,x,y-14,t-3.37)



def _repair(p,s,t):
    hand = s.hand()
    weld = _window(t,1.32,1.6,3.19,3.55)
    salute = _window(t,3.6,4.07,4.21,4.57)
    close = _window(t,.18,1.17,4.25,5.15)
    x,y = _mix((91,-56),(hand[0]+25,hand[1]-17+3*sin(t*5)),close)
    tip = _move(hand,-4+3*sin(t*7),-4)
    reach = _mix((x-16,y+7),tip,close)
    draw_bot(p,x,y,t,roll=6*sin(t*6),reach=reach,mood='focus' if weld else 'happy')
    if weld:
        px,py = tip
        disk(p,tip,13*weld,13*weld,metal(tip,13,('#f5fffe','#a486f5ff','#0000b9ff')))
        _glint(p,px,py,10*weld*(.9+.3*sin(42*t)),'#ecffff')
        for j in range(9):
            age = (t*3+j*.618)%1
            dx,dy = -15*age*cos(j*2.4),-20*age-9*sin(j)*age+25*age*age
            _line(p,(px+dx*.74,py+dy*.74),(px+dx,py+dy),'#ffce68',1.3*weld*(1-age))
    if salute:
        _glint(p,hand[0],hand[1],14*salute,'#aafaff')
        _heart(p,x,y-15,(t-3.87)*1.08)


def _catch_ball(p,s,t):
    x,y = 92+6*sin(3.3*t),-38+9*cos(5*t)
    hand = s.hand()
    far = x-17,y+6
    half = clamp((t-.57)/.89,0,4)
    i = min(3,int(half))
    u = half-i
    ball = _arc_point(*( (far,hand) if i%2 else (hand,far) ),u,29 if i%2 else 34)
    # A quick recoil at each catch and a blink on the last return.
    angle = 13*sin(half*pi)
    draw_bot(p,x,y,t,roll=angle,reach=far,mood='alert' if i%2==0 and u>.70 else 'happy')
    r = 6.5*_window(t,.12,.47,4.29,4.77)
    if r>.05:
        p.save()
        p.translate(*ball)
        p.rotate(half*350)
        disk(p,(0,0),r,r,metal((-r*.45,-r*.45),r*1.7,('#fffbd9','#ffc857','#ed6537','#a62b3c')))
        _arc(p,(-r*.5,-r*.94,r,1.88*r),80,200,'#fff7cd',1.1)
        disk(p,(-.43*r,-.36*r),r*.2,r*.2,QColor('#ffffee'))
        p.restore()
        if 0<half<4:
            _glint(p,ball[0]+4,ball[1]-3,8*max(0,1-abs(half-round(half))*9),'#fffbc6')


def _guard(p,s,t):
    sleep = _window(t,.36,.96,4.25,4.97)
    head = s.head()
    x,y = _mix((86,-55),_move(head,40,-4),_window(t,.16,1.18,4.3,5.38))
    y += 2*sin(t*3)
    if sleep:
        p.save()
        p.setOpacity(p.opacity()*sleep)
        # A moving beam from the bot projects a small star canopy.
        beam = QLinearGradient(x,y,head[0],head[1]-41)
        beam.setColorAt(0,QColor(143,235,255,95))
        beam.setColorAt(1,QColor(81,112,234,6))
        panel(p,beam,(x,y),_move(head,-29,-28),_move(head,16,-37),edge=None)
        for j in range(7):
            a = .4+.39*j
            _glint(p,head[0]+33*cos(a),head[1]-32*sin(a),2.4+1.2*sin(4*t+j),'#cdf7ff')
        mx,my = head[0]-17,head[1]-29
        panel(p,QColor('#ffe392'),(mx+2,my-7),(mx-9,my-8,mx-10,my+9,mx+6,my+6),
              (mx-2,my+4,mx-5,my-3,mx+2,my-7),edge=None)
        for j in range(2):
            a = (t*.8+j*.5)%1
            zx,zy = head[0]+14+7*a,head[1]-7-15*a
            size = 2.2*sin(pi*a)
            for v,w in [((-1,-1),(1,-1)),((1,-1),(-1,1)),((-1,1),(1,1))]:
                _line(p,(zx+size*v[0],zy+size*v[1]),(zx+size*w[0],zy+size*w[1]),'#dfedff',1.15)
        p.restore()
    draw_bot(p,x,y,t,look=-.8+.18*sin(4*t),roll=-7*sleep,
             mood='sleep' if 2.78<t<3.81 else 'love' if t>4.1 else 'happy')
    _heart(p,x,y-15,t-4.5)


_DRAW = dict(tools=_tools,heist=_heist,foam=_foam,repair=_repair,catch_ball=_catch_ball,guard=_guard)


def paint(p,s,t):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.setOpacity(p.opacity()*_window(t,0,.27,s.duration-.39,s.duration))
    _DRAW[s.key](p,s,t)
    p.restore()
