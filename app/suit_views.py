"""Additional views of the v6 shell, drawn in the suit's 240-high model space.

The shallow turn is the supplied standing pose. At larger yaws the same picture
is turned further, column by column, so every view keeps the rendered metal.
"""
from math import sin, cos, pi
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (QColor, QLinearGradient, QRadialGradient, QPainterPath,
                           QPen, QPainter, QImage, QPolygonF)
from motion import smooth, lerp, clamp
import acts


def metal(centre, radius, colours):
    grad = QRadialGradient(QPointF(*centre),radius)
    for i, colour in enumerate(colours):
        grad.setColorAt(i/(len(colours)-1), QColor(colour))
    return grad


RUBY = ('#ffd5c5','#e3493d','#b51b20','#8a151b','#510d12','#2b0c12')
GOLD = ('#fffce1','#ffdf93','#d6a552','#936129','#472518')
EDGE = '#3b1017'


def panel(p,colour,*nodes,edge=EDGE,width=.7):
    path = QPainterPath(QPointF(*nodes[0]))
    for node in nodes[1:]:
        if len(node)==2:
            path.lineTo(*node)
        elif len(node)==4:
            path.quadTo(*node)
        else:
            path.cubicTo(*node)
    path.closeSubpath()
    p.setBrush(colour)
    p.setPen(QPen(QColor(edge),width) if edge else Qt.NoPen)
    p.drawPath(path)


def disk(p,xy,w,h,colour,edge=None):
    p.setBrush(colour)
    p.setPen(QPen(QColor(edge),.8) if edge else Qt.NoPen)
    p.drawEllipse(QPointF(*xy),w,h)


def cutout(source, vertices):
    shape = QPolygonF([QPointF(*v) for v in vertices])
    rect = shape.boundingRect().toAlignedRect()
    image = QImage(rect.size(), QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.translate(-rect.x(),-rect.y())
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(Qt.white)
        p.setPen(Qt.NoPen)
        p.drawPolygon(shape)
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)
        p.drawImage(0,0,source)
    return image


def turned(image, k, nodes, scale=3):
    """A rendered three-quarter view, turned further by k (0 to 1). `nodes` are pairs of columns: where a part is in the
    picture, and where it is in profile. The side comes forward and the far half gets narrow, with the metal of the picture."""
    at = [(lerp(a,b,k),a) for a,b in nodes]
    big = image.scaled(image.width()*8,image.height()*scale,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
    out = QImage(image.width()*scale,image.height()*scale,QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    def column(x):
        for (u,a),(v,b) in zip(at,at[1:]):
            if x <= v:
                return lerp(a,b,(x-u)/max(.001,v-u))
        return None
    with QPainter(out) as p:
        for n in range(out.width()):
            a,b = column(n/scale),column((n+1)/scale)
            if a is None:
                break
            b = at[-1][1] if b is None else b
            # Each column is the mean of what it covers, so narrow parts do not flicker.
            p.drawImage(QRectF(n,0,1,out.height()),big,QRectF(a*8,0,max(1.,(b-a)*8),big.height()))
    return out


def drape(p, image, nodes, top, high):
    """Paint a picture column by column. `nodes` are pairs of columns: where it goes, and where it is in the picture."""
    big = image.scaled(image.width()*8,image.height(),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
    def column(x):
        for (u,a),(v,b) in zip(nodes,nodes[1:]):
            if x <= v:
                return lerp(a,b,clamp((x-u)/max(.001,v-u)))
        return nodes[-1][1]
    for n in range(int(nodes[0][0]),int(nodes[-1][0])+1):
        a,b = column(n),column(n+1)
        p.drawImage(QRectF(n,top,1,high),big,QRectF(a*8,0,max(1.,(b-a)*8),big.height()))


def woven(size, k, first, second):
    """Two pictures of the same plates as one, `k` of the second. The outline lies in between and stays sharp."""
    rows = []
    for draw in (first,second):
        image = QImage(*size,QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        with QPainter(image) as p:
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            draw(p)
        rows.append(bytes(image.constBits()))
    out = bytearray(rows[0])
    a,b = rows
    for n in range(0,len(a),4):
        u,v = a[n+3],b[n+3]
        if not u and not v:
            continue
        full = u+(v-u)*k
        edge = clamp((full/255-.5)*3.4+.5)
        # Where only one of them has metal, its colour counts alone.
        one,two = (1-k)*u,k*v
        for i in range(n,n+3):
            colour = (a[i]*(1-k)+b[i]*k)/(one+two)*255 if one+two else 0
            out[i] = min(255,round(colour*edge))
        out[n+3] = round(255*edge)
    return QImage(bytes(out),*size,4*size[0],QImage.Format_ARGB32_Premultiplied).copy()


# Columns of the helmet and the torso of `idle`, in the picture and in profile.
HEAD = ((0,0),(10,15),(17,26),(47,55),(62,68),(82,81))
BODY = ((0,0),(17,14),(33,32),(48,43),(58,50))
# The same places on the helmet from the front and in the three-quarter view: shell, faceplate, both eyes, nose, faceplate, ear.
ACROSS = ((0,0),(6,3),(13,19),(16,26),(33,46),(41,53),(48,61),(66,76),(69,77),(82,82))
# And on the torso, from the middle of the chest: sides, gold plates, belly, reactor.
WIDTH = ((-36,-34),(-29,-27),(-18,-13),(-14,-8),(0,4),(13,15),(18,20),(28,28),(36,33))
WAYS = 7     # pictures from the front to the three-quarter view
TURN = .04,.34


def sideways(yaw):
    """How far he has left the front view, 0 to 1 at the three-quarter view."""
    return clamp((abs(yaw)-TURN[0])/(TURN[1]-TURN[0]))


class Views:
    def __init__(self,parts):
        self.faces = {
            0:cutout(parts.raw['react'],[(43,0),(125,0),(125,74),(110,80),(95,89),(72,89),(57,80),(43,73)]),
            1:cutout(parts.raw['idle'],[(22,0),(104,0),(104,74),(93,83),(87,91),(58,91),(33,79),(22,67)])
        }
        self.torso = cutout(parts.raw['idle'],[(45,91),(52,87),(84,87),(91,91),(95,98),(96,108),(93,122),(90,132),
                                              (90,141),(94,152),(92,156),(84,160),(72,170),(61,170),(50,158),(43,154),
                                              (40,149),(41,142),(41,134),(39,128),(38,120),(40,112),(42,98)])
        self.boot = cutout(parts.raw['idle'],[(73,211),(101,209),(118,224),(118,236),(76,236)])
        self.torsos = {}
        self.ways,self.lit,self.trunks = {},{},{}
        self.chest = None
        # The palm seen from behind. Keep the thumb on its own hinge so
        # it can tuck beside the fingers, clear of the repulsor.
        self.hand = cutout(parts.raw['act'],[(2,137),(15,126),(34,121),(37,130),(40,137),(35,142),(26,141),(10,149),(2,143)])
        self.thumb = cutout(parts.raw['act'],[(29,137),(36,139),(35,157),(28,157),(28,145)])
        # The loose hand in hang.png is already rolled in, with the thumb
        # beside the leg. The other views show the knuckles and the emitter.
        self.emitter = cutout(parts.raw['react'],[(16,139),(27,139),(33,144),(30,156),(17,157),(11,151)])
        self.back = cutout(parts.raw['act'],[(17,130),(31,122),(35,128),(28,137),(19,136)])
        self.relaxed = cutout(parts.raw['hang'],[(117,147),(130,141),(136,141),(141,153),(141,174),(117,174)])
        self.fist = cutout(parts.raw['idle'],[(1,150),(18,151),(31,160),(31,177),(1,177)])

    def body(self,yaw):
        """The torso, from the three-quarter view (.19) to the profile (1)."""
        n = round(clamp((abs(yaw)-.3)/.7)*8)
        if n not in self.torsos:
            self.torsos[n] = turned(self.torso,n/8,BODY)
        return self.torsos[n]

    def way(self,n):
        """A picture between the front and the three-quarter view. The plates of both slide to the same places, and one
        fades into the other, so nothing jumps while he turns his head."""
        if n not in self.ways:
            k = n/WAYS
            self.ways[n] = woven((82,95),k,
                lambda p:drape(p,self.faces[0],[(lerp(a,b,k),a) for a,b in ACROSS],0,89*lerp(1.,1.028,k)),
                lambda p:drape(p,self.faces[1],[(lerp(a,b,k),b) for a,b in ACROSS],0,89*lerp(1/1.028,1.,k)))
        return self.ways[n]

    def head(self,a):
        """The picture of the helmet for a turn, its name and its height."""
        n = round(sideways(a)*WAYS)
        if a>=.49:
            frame = 2+round((min(a,1)-.49)*16)
            if frame not in self.faces:
                self.faces[frame] = turned(self.faces[1],(frame-1)/9,HEAD)
            return frame,self.faces[frame],89.
        if n==0 or n==WAYS:
            return int(n>0),self.faces[int(n>0)],89.
        return ('way',n),self.way(n),95.

    def trunk(self,yaw,plates):
        """The torso for a turn: picture, its left and upper edge from the pivot of the chest, and the middle of the light."""
        a = abs(yaw)
        k = sideways(a)
        n = round(k*WAYS)
        if self.chest is None:
            self.chest = plates.layers['chest']
        x,y,front = self.chest
        if n==0:
            return front,x,y,0.
        size = 62,83
        key = n if n<WAYS else ('side',round(clamp((a-.3)/.7)*8))
        if key not in self.trunks:
            if n==WAYS:
                image = self.body(a).scaled(*size,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
            else:
                part = n/WAYS
                side = self.body(.3).scaled(*size,Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
                low = 3*part
                image = woven((72,90),part,
                    lambda p:drape(p,front,[(36+lerp(u,v,part),u-x) for u,v in WIDTH],64+y-1.4*part,front.height()+low),
                    lambda p:drape(p,side,[(36+lerp(u,v,part),v+29) for u,v in WIDTH],2+1.4*(1-part),83-3*(1-part)))
            self.trunks[key] = image
        image = self.trunks[key]
        if n==WAYS:
            return image,-31+6*a,-62,2+6*a
        return image,-36,-64,4*n/WAYS

    def lamps(self,name,image,high):
        """What is lit in a picture of the helmet: the eyes."""
        if name not in self.lit:
            from suit_life import lamps
            if (image.width(),image.height())!=(82,round(high)):
                image = image.scaled(82,round(high),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
            self.lit[name] = lamps(image,(40,60))
        return self.lit[name]

    def face(self,p,yaw,shut=0.,light=0.):
        """The helmet. `shut` closes the lids over the lights, `light` brightens them or, below nought, dims them."""
        a = abs(yaw)
        name,image,high = self.head(a)
        k = sideways(a)
        p.save()
        p.scale(-1 if yaw<0 else 1,1)
        p.drawImage(QRectF(-41,-84,82,high),image)
        if abs(light)>.02 and shut<.6:
            from suit_life import lit
            lit(p,self.lamps(name,image,high),(-41,-84),light)
        if shut:
            # Narrow the visor lights while sleeping or blinking.
            p.setOpacity(p.opacity()*clamp(shut))
            p.translate(0,-84)
            frame = name if isinstance(name,int) else 0
            for x,y,w in (((12+3*(frame-2),49,16),) if frame>1 else
                          tuple(tuple(lerp(u,v,k) for u,v in zip(one,two)) for one,two in
                                zip(((-16,48,19),(16,48,19)),((-5,50,22),(27,50,15))))):
                p.save()
                p.translate(x,y)
                p.rotate(6 if x<0 else -6)
                panel(p,metal((0,-5),13,GOLD),(-w*.64,-6),(-w*.4,-7,w*.62,-5),
                      (w*.54,4),(0,7,-w*.6,5),edge='#85532b')
                p.setPen(QPen(QColor('#47291e'),2.8,Qt.SolidLine,Qt.RoundCap))
                p.drawLine(QPointF(-w*.43,1),QPointF(w*.43,1))
                p.setPen(QPen(QColor('#a3d9f8'),1.15))
                p.drawLine(QPointF(-w*.38,1),QPointF(w*.38,1))
                p.restore()
        p.restore()


def views(parts):
    if not hasattr(parts,'suit_views'):
        parts.suit_views = Views(parts)
    return parts.suit_views



def headphones(p,face,t,call=False):
    light = '#64ffd9' if call else '#9ba8ff'
    band = QPainterPath(QPointF(-8,face.eye))
    band.cubicTo(-9,face.top-2,9,face.top-2,8,face.eye)
    for width,c in ((1.8,'#10172d'),(.9,light)):
        p.setPen(QPen(QColor(c),width))
        p.setBrush(Qt.NoBrush)
        p.drawPath(band)
    for side in (-1,1):
        x = side*7.8
        disk(p,(x,face.eye),2,3.5,metal((x-.5,face.eye-1.7),5,(light,'#41476c','#151b32')))
        disk(p,(x,face.eye),1.15,2.55,QColor(light))
        disk(p,(x,face.eye),.68,1.9,QColor('#303655'))
    if call:
        p.setPen(QPen(QColor('#93eedd'),.7))
        p.drawLine(QPointF(-8,face.eye+2),QPointF(-4,face.my))
        disk(p,(-3.4,face.my),1.2,.85,QColor('#24344b'))
    else:
        props = acts.Props(p,face,t)
        props.float(3,1.65,lambda k,i,a:props.g('pair' if i%2 else 'note',
                    (6+5*k)*(-1 if i%2 else 1),face.eye-2-9*k,
                    ('#97efff','#ff9fc5','#ffdc76')[i%3],.76,a,12*sin(k*7)))


def _visor(p,atlas,lift,t):
    """Pivot the supplied gold shell about its brow, revealing a rotating servo."""
    if lift < .005:
        return
    p.save()
    p.scale(.204,.204)
    p.translate(-41,-84+7.8/.204)
    opened(p,atlas,lift,t)
    p.restore()


def opened(p,atlas,lift,t):
    """The helmet with its faceplate up, in the pixels of the painted head."""
    if not hasattr(atlas,'visor'):
        atlas.visor = cutout(atlas.faces[0],[(12,18),(27,10),(55,10),(70,18),
                              (70,42),(74,54),(60,69),(56,77),(26,77),
                              (22,69),(8,54),(12,42)])
    p.save()
    panel(p,metal((40,48),43,('#325565','#142837','#080f15')),
          (12,18),(27,10),(55,10),(70,18),(70,42),(74,54),(56,77),
          (26,77),(8,54),(12,42),edge='#562022',width=2)
    for s in (-1,1):
        x = 41+s*21
        for j in range(4):
            p.setPen(QPen(QColor('#778c98' if j%2 else '#506476'),2.5))
            p.drawLine(QPointF(x-4,37+4*j),QPointF(x+4,37+4*j))
        disk(p,(x,54),4.2,4.2,QColor('#080c14'),'#92aabd')
        disk(p,(x,54),2.5,2.5,QColor('#faba52'))
    disk(p,(41,51),18,18,metal((37,42),24,('#cbeaff','#7397b4','#122e40')))
    disk(p,(41,51),15,15,QColor('#0c152b'))
    p.setPen(QPen(QColor('#7cfcff'),2.5))
    p.setBrush(Qt.NoBrush)
    for j in range(3):
        p.drawArc(QRectF(29,39,24,24),int(((120*j+t*185)%360)*16),72*16)
    disk(p,(41,51),8,8,metal((40,49),10,('#ffffff','#84faff','#1393e6')))
    for i in range(5):
        disk(p,(33+4*i,72),1.4,1.4,QColor('#6de8ff' if i<int(3+2*sin(t*9)) else '#3f616a'))
    # The front plate tilts up while the upper hinge retracts slightly.
    p.translate(0,10-7*lift)
    p.scale(1,cos(1.25*lift))
    p.drawImage(8,0,atlas.visor)
    p.restore()


def _scanner(p,face,t,focus):
    p.save()
    p.translate(face.mx,.8)
    path = QPainterPath()
    path.addRoundedRect(QRectF(-6.6,-1.65,13.2,3.3),1.35,1.35)
    if focus:
        p.setBrush(QColor(20,91,190,175))
        p.setPen(QPen(QColor('#8fecff'),.42))
        p.drawPath(path)
    p.setClipPath(path,Qt.IntersectClip)
    x = 7.5*sin(t*3.4)
    beam = QLinearGradient(x-3,0,x+2,0)
    beam.setColorAt(0,QColor(11,136,255,0))
    beam.setColorAt(.6,QColor('#ecffff'))
    beam.setColorAt(1,QColor(88,247,255,0))
    p.fillRect(QRectF(-7,-2,14,4),beam)
    p.restore()


def _lenses(p,face,t,weld):
    """Cut-glass shades for sunny weather, or flip-down shop goggles."""
    p.save()
    p.translate(face.mx,face.eye)
    p.setPen(QPen(QColor('#112438'),1.2))
    p.drawLine(QPointF(-7.8,-.4),QPointF(7.8,-.4))
    for side in (-1,1):
        p.save()
        p.translate(3.38*side,0)
        if weld:
            disk(p,(0,0),3.44,3.44,metal((-1.2,-2.5),6,GOLD),'#46231e')
            disk(p,(0,0),2.54,2.54,metal((1,1),4,('#28dbc1','#025f67','#082035')),'#092035')
            p.setPen(QPen(QColor('#acfff9'),.45))
        else:
            p.rotate(-7*side)
            panel(p,metal((.2,-3),6,('#50506c','#1d263b','#0b1027')),
                  (-3.1,-2),(3.1,-2),(3,1),(2.3,2.8,-1.7,2.5,-2.8,1.1),
                  edge='#080f1b',width=.65)
            p.setPen(QPen(QColor('#d7e8ff'),.45))
        offset = .8*sin(t*4)
        p.drawLine(QPointF(offset,-1.2),QPointF(offset-1.3,.4))
        p.restore()
    p.restore()


def _breath(p,t):
    # Fog forms along the cool lower edge of the visor and clears on inhale.
    k = .5+.5*sin(t*2.55)
    p.save()
    p.setOpacity(p.opacity()*(.32+.68*k))
    for j in (-1,1):
        centre = j*3,2.25
        disk(p,centre,3.85,2.1,metal(centre,3.4,('#c1ecfaff','#549edeff','#00b5f7ff')))
    for i in range(4):
        x = -4.5+3*i
        y = 2.3+.51*sin(i*3)+.9*k
        disk(p,(x,y),.39,.55,QColor('#94d7f5'))
        disk(p,(x-.1,y-.23),.17,.18,QColor('white'))
    p.restore()


def portrait(p,parts,x,base,unit,phase,turn,kinds,t,side,outfit,options):
    from kinds import wear
    if not phase:
        t,turn = 1.4,0.
    hat = outfit and outfit.get('hat')
    choice = options.get('hat') if options else None
    if not hat and (options or 'holiday' in kinds):
        options = options or {}
        choice = {'Crown':'crown','Wizard':'wizard','Beanie':'knit-scarf'}.get(choice,choice)
        if options.get('scene')=='Christmas' or 'holiday' in kinds:
            choice = 'knit-scarf'
        if choice in ('wizard','crown','knit-scarf'):
            if not hasattr(portrait,'hats'):
                import json
                from pathlib import Path
                portrait.hats = {a['id']:a['outfit']['hat']
                    for a in json.loads(Path(__file__).with_name('wardrobe.json').read_text('utf8'))
                    if 'hat' in a['outfit']}
            hat = portrait.hats.get(choice)
            outfit = {**(outfit or {}),'hat':hat}
    dx,dy,tilt = acts.bob(kinds,t) if phase else (0,0,0)
    gaze = acts.gaze(kinds,t) if phase else None
    yaw = clamp(gaze if gaze is not None else turn,-1,1)
    pitch = clamp((options or {}).get('suit_pitch',0),-1,1) if phase else 0.
    lift = clamp((options or {}).get('suit_mask',0)) if phase else 0.
    if phase and 'faceplate' in kinds:
        q = t%3.4
        lift = smooth(q/.52)*smooth((3.1-q)/.55)
    if phase and 'peek' in kinds:
        pitch = .93
        dy += .4+.25*sin(t*4)
    if phase and 'pull' in kinds:
        dx += sin(36*t)*.59
        tilt += 6*sin(19*t)
    if phase and 'throw' in kinds:
        tilt += 12*sin(12*t)
        dy -= 1.5*abs(sin(5*t))
    if lift:
        yaw = 0.
    if 'nap' in kinds:
        yaw = 0
        if phase:
            pitch = .48+.31*sin(t*2.55)
            dy += .35*sin(t*2.55)
    # The head and props live on the same grid as the wardrobe, with extra
    # space reserved at the crown so tall hats stay inside the closed notch.
    pad = max(0,len(hat['rows'])-2) if hat else 0
    z = unit*(13/(18+pad))
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.translate(x+unit*(dx+.75*yaw),base+unit*(dy+.84*pitch+(.24*sin(3*t) if phase else 0)))
    p.scale(z,z)
    p.translate(0,-9)
    p.rotate(tilt+(3+5*pitch)*yaw)
    p.save()
    p.translate(0,7.8)
    p.scale(.204,.204)
    shut = 'nap' in kinds or (phase and (t%5.2<.12 or 'yawn' in kinds))
    atlas = views(parts)
    atlas.face(p,.42*yaw,shut)
    p.restore()
    face = acts.Face(-8,8,-9,.7,1.6*yaw,5,9)
    _visor(p,atlas,lift,t)
    # Retract lens attachments as the faceplate opens to expose the servos.
    if lift<.2:
        if 'nap' in kinds:
            _breath(p,t)
        elif 'weld' in kinds or 'shades' in kinds or 'sun' in kinds:
            _lenses(p,face,t,'weld' in kinds)
        elif 'scan' in kinds or 'focus' in kinds:
            _scanner(p,face,t,'focus' in kinds)
        elif pitch and not shut:
            # The two source views have different lens centres. Keep the
            # moving glints inside the illuminated slits as the head turns.
            angled = sideways(.42*yaw)
            for ex in (lerp(-3.26,-1.02,angled),lerp(3.26,5.45,angled)):
                px=ex*(-1 if yaw<0 else 1)+.36*yaw
                py=lerp(.46,.86,angled)+.22*pitch
                disk(p,(px,py),.6,.21,QColor('#efffff'))
    if 'pull' in kinds:
        acts.Props(p,face,t).sweat()
    if 'throw' in kinds:
        marks = acts.Props(p,face,t)
        for j in (-1,1):
            marks.g('star',j*8,-6+2*sin(6*t+j),'#ffdd73',.72,1,(180*t)%360)
    sound = 'music' in kinds or 'calls' in kinds
    if sound or options and options.get('scene')=='Gaming':
        headphones(p,face,t,'calls' in kinds)
    if lift<.2 and acts.glasses(kinds) and not {'weld','shades','sun'}&set(kinds) and not (outfit and outfit.get('face')):
        p.setPen(QPen(QColor('#14192b'),.82))
        p.setBrush(QColor(86,213,249,80))
        for j in (-1,1):
            p.drawRoundedRect(QRectF(1.4*yaw+j*3.4-2.75,-1.1,5.5,3.9),1,1)
        p.drawLine(QPointF(1.4*yaw-.8,.5),QPointF(1.4*yaw+.8,.5))
    if outfit:
        if hat:
            # The wardrobe's ears sit higher than this rounded helmet. Seat
            # the hem on the shell instead of leaving air above the forehead.
            outfit = {**outfit,'hat':{**hat,'y':5-len(hat['rows'])}}
        wear(p,outfit,face)
    if not hat and choice=='Sprout':
        p.setPen(QPen(QColor('#41b98e'),.9))
        p.drawLine(QPointF(0,-8),QPointF(0,-11))
        for j in (-1,1):
            disk(p,(j*1.6,-11),1.9,1.05,QColor('#9ff197'))
    elif not hat and choice=='Bow':
        for j in (-1,1):
            disk(p,(4+1.5*j,-7),1.6,1.9,QColor('#ff4773'))
        disk(p,(4,-7),1,1,QColor('#ffccb8'))
    if 'sun' in kinds:
        disk(p,(9,-7.5),1.65,1.65,QColor('#ffd35c'))
        for j in range(8):
            a = pi*j/4+.7*t
            disk(p,(9+2.75*cos(a),-7.5+2.75*sin(a)),.4,.4,QColor('#ffd35c'))
    acts.Props(p,face,t,side=side).draw(k for k in kinds if k not in ('music','calls','sun'))
    p.restore()
