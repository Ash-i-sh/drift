"""Clock-driven lightning, the rainbow bridge and Mjolnir's grip in local coordinates."""
from math import cos, degrees, hypot, pi, radians, sin, tau
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QLinearGradient, QPainterPath
from airborne import mix
from screen_play import ink
from suit_fx import flare, line, ring

SKY, ICE, HOT, GOLD = '#1e9bff','#76ecff','#efffff','#ffc271'
BRIDGE = ('#e44b59','#ff962e','#ffe877','#62ecac','#48d8ff','#768eff','#bd76fc')


def lightning(p,a,b,t,k=1.,width=1.,forks=True):
    """Reuse a root for all layers and branches. No changing state between repaints."""
    if k<=0:return
    dx,dy = b[0]-a[0],b[1]-a[1]
    length = hypot(dx,dy)
    if length<.4:return
    nx,ny = -dy/length,dx/length
    n = max(6,min(64,int(length/12)))
    amp = min(13,length*.14)
    phase = int(t*19)*1.67
    pts = [a]
    for j in range(1,n):
        f = j/n
        offset = (sin(phase+j*9.1)*.63+sin(j*2.1-phase*3)*.49+sin(f*17+phase)*.4)*amp*sin(pi*f)**.42
        x,y = mix(a,b,f)
        pt = x+nx*offset,y+ny*offset
        pts.append(pt)
        if forks and n>7 and j%6==3:
            sign = 1 if j%4==1 else -1
            x,y = mix(a,b,(j+1.1)/n)
            tip = x+nx*sign*amp*2.36,y+ny*sign*amp*2.36
            lightning(p,pt,tip,t,.67*k,.46*width,False)
    pts.append(b)
    path = QPainterPath()
    path.moveTo(*a)
    for pt in pts[1:]:path.lineTo(*pt)
    from PySide6.QtGui import QPen
    for colour,w,alpha in ((SKY,12,.15),(SKY,6,.36),(ICE,3,.9),(HOT,1.27,1.)):
        p.setPen(QPen(ink(colour,k*alpha),w*width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)


def flash(p,at,r,t,k):
    if k<=0:return
    flare(p,*at,r,SKY,k)
    flare(p,*at,r*.46,HOT,k)
    for j in range(6):
        a = j*pi/3+t*1.4
        d = r*(.56+.36*sin(t*9+j*3))
        end = at[0]+cos(a)*d,at[1]+sin(a)*d
        lightning(p,at,end,t,k,min(.49,r*.029),False)


def tip(at,angle,u,length=4.37):
    t = radians(angle)
    return at[0]+length*u*sin(t),at[1]-length*u*cos(t)


def hammer(p,parts,at,angle,scale,t,k):
    """The airborne hammer is separate only during a deliberate throw."""
    p.save()
    p.translate(*at)
    p.rotate(angle)
    p.scale(scale,scale)
    p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
    parts.draw(p,'mjolnir')
    flare(p,0,-4.37,4.47,SKY,k*.28)
    for j in (-1,1):
        a = j*2.59,-5.68
        lightning(p,a,(-j*.55,-5.23),t,k,.086,False)
        flare(p,*a,1.46,HOT,k)
    p.restore()


def bridge(p,at,t,k,r):
    if k<=0:return
    x,y = at
    # Diffuse prismatic edges, a white core and fine streaks racing up the column.
    top,foot = y-r*3,y+r*.79
    ramp = QLinearGradient(x-r,0,x+r,0)
    ramp.setColorAt(0,ink(SKY,0))
    ramp.setColorAt(1,ink(SKY,0))
    for j,col in enumerate(BRIDGE):
        ramp.setColorAt(.137+j*.121,ink(col,k*(.46+.18*cos(t*7+j))))
    p.fillRect(QRectF(x-r,top,2*r,foot-top),ramp)
    core = QLinearGradient(x-r*.78,0,x+r*.78,0)
    for f,a in ((0,0),(.32,.46),(.5,.97),(.68,.46),(1,0)):
        core.setColorAt(f,ink(HOT,k*k*a))
    p.fillRect(QRectF(x-r*.78,top,1.56*r,foot-top),core)
    for j in range(47):
        d = r*.76*sin(42.13*j+.24*t)
        f = (j*.61+t*(.71+.33*sin(j*17)))%1
        z = foot-f*(foot-top)
        line(p,x+d,z,x+d,max(top,z-r*(.11+.77*sin(j)**2)),
             ink(HOT if j%3 else BRIDGE[j%7],k*sin(f*pi)*.76),.7+1.5*cos(j*3)**4)
    p.save()
    p.translate(x,y+r*.7)
    p.scale(1,.24)
    ring(p,0,0,r,ink(GOLD,k),2.4)
    ring(p,0,0,r*.79,ink(ICE,k),2.)
    for j in range(10):
        a = j*tau/10+t
        line(p,r*.8*cos(a),r*.8*sin(a),r*cos(a),r*sin(a),ink(GOLD,.88*k),2.7)
        ring(p,0,0,r*.69,ink(HOT,k*.75),2.4,degrees(a),27)
        b = a+tau*.3
        line(p,r*.68*cos(a),r*.68*sin(a),r*.68*cos(b),r*.68*sin(b),ink(GOLD,.73*k),1.4)
    p.restore()
    flare(p,x,y,r*1.48,ICE,k)
