"""Clock-driven lightning, the rainbow bridge and Mjolnir's grip in local coordinates."""
from math import cos, degrees, hypot, pi, radians, sin, tau
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QLinearGradient, QPainterPath, QPen
from airborne import mix
from motion import smooth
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
    stroke(p,path,k,width)


def stroke(p,path,k,width):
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


def sky(p,w,h,t,k,colour=SKY):
    """A low-contrast wash and wind across the sky, behind the foreground action."""
    if k<=0:return
    tint = QLinearGradient(0,0,0,h)
    tint.setColorAt(0,ink('#071733',.40*k))
    tint.setColorAt(.31,ink(colour,.095*k))
    tint.setColorAt(.8,ink(colour,.018*k))
    tint.setColorAt(1,ink(colour,.14*k))
    p.fillRect(QRectF(0,0,w,h),tint)
    for i in range(5):
        x = w*(i+.45+.16*sin(.8*t+2*i))/5
        flare(p,x,-.07*h,min(.53*h,.35*w),colour,k*(.37+.1*sin(2*t+i)))
    for i in range(53):
        age = (t*(.37+.12*sin(i))+i*.618)%1
        x,y = w*((i*.382+.091*age)%1),h*(1-age)
        line(p,x,y,x+2,y-4-5*cos(2*i)**2,ink(ICE,k*.64*sin(pi*age)**2),.7+.8*sin(i)**2)


def bolt(p,a,b,t,k,width=1.):
    """A branching discharge. Large bends drift slowly while the fine tips crackle."""
    if k<=0:return
    dx,dy = b[0]-a[0],b[1]-a[1]
    length = hypot(dx,dy)
    if length<1:return
    nx,ny = -dy/length,dx/length
    pts = [a,b]
    amplitude = min(length*.15,78.)
    # Bisect the path with successively smaller lateral displacements.
    for level in range(7):
        if length/(len(pts)-1)<9:break
        phase = t*(2.4+1.9*level)
        split = [a]
        for i,(start,end) in enumerate(zip(pts,pts[1:])):
            z = i*7.31+level*9.7
            bend = amplitude*(.71*sin(phase+z)+.42*cos(phase*.7+z*2.34))
            x,y = mix(start,end,.5+.18*sin(z*3.19))
            split.extend(((x+nx*bend,y+ny*bend),end))
        amplitude *= .59
        pts = split
    path = QPainterPath()
    path.moveTo(*a)
    for pt in pts[1:]:path.lineTo(*pt)
    stroke(p,path,k,width)
    for j in range(1,5):
        start = pts[round((len(pts)-1)*j*.19)]
        d = min(108.,length*.23)*sin(5*j+.9*t)
        tail = mix(start,b,.22)
        end = tail[0]+nx*d,tail[1]+ny*d
        lightning(p,start,end,t+j,.62*k,width*.46,False)


def storm(p,w,h,at,t,k):
    """Branch from the upper edges into a single trunk that follows the weapon."""
    if k<=0:return
    x,y = at
    joint = x+.07*w*sin(t*2),y*.48
    for i,f in enumerate((.025,.33,.69,.98)):
        bend = w*(f*.78+.22*x/w+.053*sin(t*1.7+i*5)),y*(.21+.08*cos(t*2+i))
        strength = k*(.56+.36*sin(3*t+2*i))
        bolt(p,(w*f,-4),bend,t+i,strength,.75)
        bolt(p,bend,joint,t+i,strength,.87)
        flare(p,w*f,0,h*.23,ICE,.63*strength)
    bolt(p,joint,at,t,k,1.45)
    flash(p,at,min(67,h*.1),t,k)


def impact(p,w,h,at,t,u):
    """A fast front travels along the ground while the shock wave expands into the sky."""
    x,y = at
    reach = 1-(1-u)**3
    k = (1-u)**1.4
    for edge in (0,w):
        end = x+(edge-x)*reach
        lightning(p,at,(end,y-8),t,k,1.4)
        crest = end,y-h*(.29+.15*sin(pi*reach))
        bolt(p,(end,y-7),crest,t,k*.72*smooth(u/.1),.82)
        flare(p,end,y-6,h*.13,ICE,k)
    flash(p,at,h*.28,t,k)
    radius = hypot(max(x,w-x),h)*u
    for f,colour in ((1,ICE),(.94,SKY)):
        ring(p,x,y,radius*f,ink(colour,k*.79),2+3*k)


def aurora(p,w,h,at,t,k):
    """Prismatic bands converge at the bridge. Each band crosses the whole display."""
    x,y = at
    for j,colour in enumerate(BRIDGE):
        path = QPainterPath()
        for i in range(121):
            a = i/120
            b = abs(w*a-x)/w
            v = (.17+.035*j+.13*sin(6*a+t*1.8+.12*j)+.08*sin(12*a-2*t))
            z = y+(h*v-y)*smooth(b*3.7)**.48
            if i:path.lineTo(a*w,z)
            else:path.moveTo(a*w,z)
        p.setBrush(Qt.NoBrush)
        for width,alpha in ((h*.055,.095),(2.2,.53)):
            p.setPen(QPen(ink(colour,k*alpha),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
            p.drawPath(path)


def bridge(p,at,t,k,r):
    if k<=0:return
    x,y = at
    # Diffuse prismatic edges, a white core and fine streaks racing up the column.
    top,foot = 0.,y+r*.79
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
