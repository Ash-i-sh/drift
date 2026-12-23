"""Who comes out of the portal in `suit_battle`: four original villains, and every other character that is installed.

A foe is drawn around its middle, about 200 units high, looking to the right. `arms` runs from 0 (down) to 1 (raised)
and `hurt` from 0 (sure of itself) to 1 (not any more). `Foe` turns what somebody is doing into poses."""
from math import cos, hypot, pi, sin
from PySide6.QtCore import Qt
from PySide6.QtGui import QBitmap, QColor, QImage, QPainter, QRegion
from motion import lerp, smooth
from suit_pilot import dot, shade, shape, soft, stroke, tone

INK = '#1a1030'


def eye(p, x, y, r, hurt, colour, t, look=.35):
    if hurt > .5:
        for a,b in ((-1,1),(1,-1)):
            stroke(p,INK,r*.42,(x-r*.62,y+a*r*.62),(x+r*.62,y+b*r*.62))
        return
    dot(p,x,y,r,r*1.08,QColor('#fffbe8'),INK,1.4)
    dot(p,x+r*look,y+r*.12,r*.5,r*.58,QColor(colour))
    dot(p,x+r*look,y+r*.12,r*.24,r*.34,QColor(INK))
    dot(p,x+r*(look-.2),y-r*.2,r*.15,r*.15,QColor('#ffffff'))


def mouth(p, x, y, w, hurt, teeth='#fffdf0'):
    if hurt > .5:
        dot(p,x,y+w*.12,w*.24,w*.3,QColor('#4a1030'),INK,1.6)
        return
    shape(p,QColor('#4a1030'),INK,(x-w*.5,y-w*.14),(x,y+w*.12,x+w*.5,y-w*.2),(x+w*.34,y+w*.42,x-w*.02,y+w*.4),(x-w*.36,y+w*.34,x-w*.5,y-w*.14),width=1.6)
    for k,at in enumerate((-.32,-.1,.13,.34)):
        a = x+w*at
        shape(p,QColor(teeth),None,(a-w*.08,y-w*.03),(a+w*.08,y-w*.03),(a,y+w*(.17 if k%3 else .24)))


def arm(p, root, side, arms, colours, width, t, claws=3):
    """Two parts and a hand with claws. Raised, the hand is above the head."""
    a = lerp(.35,2.5,arms)+.09*sin(t*7+side)
    b = a+lerp(.5,.35,arms)
    elbow = root[0]+side*36*sin(a),root[1]+36*cos(a)
    hand = elbow[0]+side*32*sin(b),elbow[1]+32*cos(b)
    for w,c in ((width+3,INK),(width,colours[1]),(width*.4,colours[0])):
        stroke(p,c,w,root,elbow,hand)
    for k in range(claws):
        q = b+(k-(claws-1)/2)*.62
        tip = hand[0]+side*19*sin(q),hand[1]+19*cos(q)
        stroke(p,INK,6.5,hand,tip)
        stroke(p,colours[0],3.6,hand,tip)
    dot(p,*hand,width*.66,width*.66,QColor(colours[1]),INK,1.4)


def imp(p, t, arms, hurt):
    skin = ('#d9a4ff','#8a48dd','#40207f')
    flap = sin(t*13)
    for side in (-1,1):
        p.save()
        p.translate(side*18,-6)
        p.scale(side,1)
        p.rotate(-12+16*flap)
        shape(p,shade(0,-60,80,40,('#a34a8f','#5c2464','#2c1038')),INK,(0,0),(24,-58,84,-62),(74,-36,92,-14),(70,-16,62,10),(46,-4,34,20),(18,8,0,20),width=2)
        for end in ((84,-62),(92,-14),(62,10)):
            stroke(p,'#d77fbd',2.2,(2,4),end)
        p.restore()
    wag = 14*sin(t*5)
    stroke(p,INK,9,(-6,58),(-46,86,-54+wag,52))
    stroke(p,skin[1],5.4,(-6,58),(-46,86,-54+wag,52))
    shape(p,QColor('#ff7ab8'),INK,(-54+wag,30),(-40+wag,54),(-54+wag,48,-68+wag,54),width=1.6)
    for side in (-1,1):
        kick = 6*sin(t*6+side)
        stroke(p,INK,17,(side*14,58),(side*20+kick,84))
        stroke(p,skin[1],13,(side*14,58),(side*20+kick,84))
        dot(p,side*23+kick,88,13,8,QColor(skin[2]),INK,1.6)
    shape(p,shade(-34,-10,34,70,skin),INK,(0,-22),(38,-16,36,38),(32,72,0,72),(-32,72,-36,38),(-38,-16,0,-22),width=2.2)
    dot(p,4,38,21,25,shade(0,12,0,64,('#ffe0f4','#e59ad0')))
    for side in (-1,1):
        arm(p,(side*30,4),side,arms,skin,11,t)
        shape(p,shade(0,-112,0,-70,('#fff3d0','#e6a94f','#8a5420')),INK,(side*20,-72),(side*28,-108,side*56,-112),(side*50,-88,side*40,-62),width=2)
        shape(p,QColor(skin[1]),INK,(side*40,-54),(side*70,-66,side*82,-54),(side*68,-34,side*42,-32),width=2)
    shape(p,shade(-46,-84,40,0,skin),INK,(0,-84),(50,-84,50,-42),(48,2,0,4),(-48,2,-50,-42),(-50,-84,0,-84),width=2.2)
    soft(p,-18,-62,30,20,'#ffffff',90)
    for x,r in ((-13,13),(22,14)):
        eye(p,x,-46,r,hurt,'#e8b700',t)
    if hurt < .5:
        stroke(p,INK,5,(-30,-66),(-4,-55))
        stroke(p,INK,5,(40,-68),(12,-55))
    mouth(p,6,-22,44,hurt)


def robot(p, t, arms, hurt):
    steel = ('#dff3f2','#6b9da3','#264850')
    lamp = '#ff5b4a' if hurt < .5 else '#4d5a66'
    soft(p,0,96,44,20,'#7fe3ff',150)
    for k in range(3):
        q = (t*3+k/3)%1
        dot(p,0,84+26*q,20*(1-q)+4,7*(1-q)+2,tone('#c9f6ff',int(190*(1-q))))
    shape(p,shade(-24,58,24,86,steel),INK,(-26,58),(26,58),(15,84),(-15,84),width=2)
    for side in (-1,1):
        arm(p,(side*44,-8),side,arms,('#f3fbfa','#8fb3b6'),13,t,2)
        dot(p,side*44,-10,15,15,shade(side*44-14,-24,side*44+14,6,steel),INK,2)
    shape(p,shade(-46,-26,46,64,steel),INK,(-38,-28),(0,-38,38,-28),(52,0,44,40),(34,64,0,64),(-34,64,-44,40),(-52,0,-38,-28),width=2.2)
    shape(p,QColor('#1c3038'),'#9cc7cb',(-24,-6),(24,-6),(20,30),(-20,30),width=1.8)
    for k in range(5):
        h = 4+12*abs(sin(t*6+k*1.3))*(hurt < .5)
        stroke(p,('#ffb14a','#7cf0c0')[k%2],4.4,(-14+7*k,25),(-14+7*k,25-h))
    for x,y in ((-34,-14),(34,-14),(-34,46),(34,46)):
        dot(p,x,y,2.8,2.8,QColor('#f4ffff'),'#2d4a50',.9)
    stroke(p,INK,14,(0,-34),(0,-46))
    stroke(p,steel[1],9,(0,-34),(0,-46))
    tip = 6*sin(t*9)
    stroke(p,INK,4.4,(-16,-92),(-24+tip,-112))
    dot(p,-24+tip,-113,6.5,6.5,QColor(lamp),INK,1.5)
    shape(p,shade(-44,-98,40,-42,steel),INK,(-46,-48),(-48,-96,0,-98),(48,-96,46,-48),(0,-38,-46,-48),width=2.2)
    shape(p,QColor('#12222a'),INK,(-38,-64),(0,-84,42,-66),(42,-50),(0,-46,-38,-52),width=2)
    if hurt > .5:
        eye(p,4,-61,13,1,lamp,t)
        for k in range(3):
            a = t*17+k*2.1
            stroke(p,'#ffe07a',2.4,(18+k*9,-92),(22+k*9+5*sin(a),-101),(18+k*9+7*cos(a),-111))
    else:
        x = 6+19*sin(t*3.1)
        soft(p,x,-60,27,16,lamp,220)
        dot(p,x,-60,10,8,QColor(lamp))
        dot(p,x-3,-63,3.4,2.6,QColor('#ffffff'))
    soft(p,-20,-84,22,9,'#ffffff',130)


def wraith(p, t, arms, hurt):
    cloth = ('#5d78b8','#2b3a72','#121838')
    soft(p,0,40,86,76,'#4be3c9',60)
    hem = [(70-20*k,96+11*sin(t*6+k*1.7)+(13 if k%2 else -6)) for k in range(8)]
    nodes = [(44,-50,58,20)]
    for k,(x,y) in enumerate(hem):
        nodes.append((x+10,y+8 if k%2 else y-13,x,y))
    nodes.append((-56,20,-34,-44))
    shape(p,shade(-50,-60,56,90,cloth),INK,(20,-60),*nodes,width=2.2)
    for x in (-26,4,32):
        stroke(p,tone('#0d1230',150),3,(x*.5,-8),(x,40,x*1.2+5*sin(t*5+x),84))
    for side in (-1,1):
        arm(p,(side*30,-18),side,arms,('#a9f4e2','#4bb8a4'),9,t,4)
        a = lerp(.35,2.5,arms)+.09*sin(t*7+side)
        x,y = side*(30+34*sin(a)),-18+34*cos(a)
        stroke(p,INK,29,(side*24,-16),(x,y))
        stroke(p,cloth[1],25,(side*24,-16),(x,y))
    shape(p,shade(-40,-112,44,-20,cloth),INK,(-46,-34),(-58,-98,4,-114),(58,-104,50,-36),(30,-14,2,-14),(-30,-14,-46,-34),width=2.2)
    shape(p,shade(0,-94,0,-20,('#05060f','#12183a')),'#7f9bdd',(-26,-40),(-32,-88,8,-92),(46,-86,40,-42),(24,-22,6,-22),(-14,-22,-26,-40),width=1.8)
    glow = '#6dffdf'
    for x in (-7,25):
        if hurt > .5:
            dot(p,x,-58,7,9,QColor('#05060f'),glow,2.6)
        else:
            soft(p,x,-58,20,15,glow,190)
            s = 1 if x < 8 else -1
            shape(p,QColor(glow),None,(x-s*11,-67),(x+s*2,-62,x+s*10,-56),(x,-46,x-s*9,-56))
    if hurt > .5:
        dot(p,9,-36,6,8,QColor(glow))
    else:
        stroke(p,glow,2.6,(-6,-37),(2,-32),(9,-38),(16,-32),(24,-39))


def squid(p, t, arms, hurt):
    skin = ('#d8ff9a','#5fbf4a','#1f6438')
    for k in range(6):
        x = -40+16*k
        lift = arms*(54 if k in (0,5) else 14)
        side = -1 if k < 3 else 1
        wave = 13*sin(t*6+k*1.2)
        end = x+side*(18+lift*.7)+wave,88-lift*1.55
        mid = x+side*(8+lift*.5)-wave*.7,58
        for w,c in ((17,INK),(13,skin[1 if k%2 else 2]),(4.4,skin[0])):
            stroke(p,c,w,(x*.72,28),(*mid,*end))
    shape(p,shade(-56,-96,50,44,skin),INK,(0,-104),(62,-100,60,-24),(58,44,0,44),(-58,44,-60,-24),(-62,-100,0,-104),width=2.4)
    soft(p,-24,-74,30,18,'#ffffff',150)
    for x,y,r in ((-40,-30,7),(-33,-10,4.5),(43,-66,6),(-14,-90,5)):
        dot(p,x,y,r,r*.8,tone('#1f6438',120))
    eye(p,8,-38,29,hurt,'#ff8a1f',t,.24)
    if hurt < .5:
        shape(p,QColor(skin[2]),INK,(-28,-68),(8,-60,44,-76),(42,-58),(8,-46,-26,-54),width=2)
    mouth(p,8,14,52,hurt)


def star(p, x, y, r):
    shape(p,QColor('#ffe27a'),'#a8681c',(x,y-r),*[(x+r*(1 if n%2 == 0 else .46)*sin(n*pi/5),y-r*(1 if n%2 == 0 else .46)*cos(n*pi/5)) for n in range(1,10)],width=1.6)


ORIGINALS = dict(imp=imp, robot=robot, wraith=wraith, squid=squid)
TITLES = dict(imp='Imp', robot='Robot', wraith='Wraith', squid='Squid')
COLOURS = dict(imp=('#c98bff','#ff7ab8','#ffe27a'), robot=('#8fd8e0','#ffb14a','#ffffff'),
               wraith=('#6dffdf','#7f9bdd','#ffffff'), squid=('#b9f27c','#5fbf4a','#ffd35c'))


# How the authored moves of an imported character are used here, by the effect they were drawn for.
CHARGES = {'rocket','horncharge','gallop','steamkick','surfbreak','vortex','cyclone','skywalk','skywalksteel','iceglide',
           'hookedcane','jetpack','sniperking','beetle'}
THROWS = {'kabuto','firebird','wolf','triple','greens','candy','thunder','squall','gustsword','rain','climatact','waterbullet',
          'watersling','splitwave','stormtide','cannonwork','radical','shoulders','weaponsleft','coupvent','roboeyes','soulsolid',
          'ghoststorm','flambe','concasse','flambage'}
STRIKES = {'impact','barrage','crosscut','drawcut','inferno','asura','diable','ifrit','tablekick','trio','kungfu','monster',
           'heavylift','guardpoint','seis','gigantesco','demonio','cuerpo','strongright','general','superpose','iceduel',
           'soulking','karate','brickfist','whirlthrow','bottomless'}
TAUNTS = ('resolve','cheer','superpose','talltale','yohoho','climatact')
FLURRY = {'barrage','trio','kungfu','asura'}
# What the thrown light looks like: fire, water, lightning, leaves or a ghost.
TINTS = {**dict.fromkeys(('firebird','flambe','flambage','concasse','cannonwork','weaponsleft','kabuto'),'#ff8a3c'),
         **dict.fromkeys(('waterbullet','watersling','splitwave','stormtide','rain','coupvent','gustsword','squall'),'#4fb4ff'),
         **dict.fromkeys(('thunder','climatact','roboeyes','radical','shoulders'),'#ffd94a'),
         **dict.fromkeys(('greens','wolf','triple'),'#7ed957'), 'candy':'#ff8fc7', 'soulsolid':'#8ff0e0', 'ghoststorm':'#b9a2ff'}
KINDS = ('strike','throw','charge')
HIT = .5          # the part of an attack after which it lands
# The angles of front arm, back arm, front leg and back leg, as in `cast.poses`.
POSES = dict(guard=(52,128,58,142,24,-14,-22,-34), taunt=(150,178,-150,-178,22,-4,-22,-8), windup=(-70,-128,50,86,40,-16,-30,-56),
             strike=(92,92,-48,-88,58,10,-46,-62), throw=(112,96,-58,-20,48,6,-36,-50), charge=(76,92,58,80,62,-22,-56,-82),
             hurt=(128,152,-128,-150,48,-34,-26,-72), stand=(16,30,-16,4,9,-3,-9,-5))


def swing(t):
    """A step of the walk, for bodies with separate arms and legs."""
    a = 42*sin(t*13)
    return -a+10,-a+58,a+10,a+58,a+6,min(a,0)*1.1,-a+6,min(-a,0)*1.1


class Foe:
    """Someone from the portal: what it can do, and how that looks.

    `draw` paints it around the origin, about 200 units high, looking to the right. `act` is what it is doing and `u` how
    far it is with that. Imported characters play the frames of their own moves, miniatures their separate poses, and
    everyone else moves arms and legs."""
    def __init__(self, stage, key):
        self.key = key
        self.body = None
        self.reach = 98.
        self.radius = 185.
        self.moves = {kind:[None] for kind in KINDS}
        if key not in ORIGINALS:
            from cast import Body
            look = stage.h.packs.cast[key]
            b = self.body = Body(stage,look,look.limbs,look.unit,look.body,look.head,look.torso)
            b.mode = 'show'
            b.armour = None
            self.motion = look.parts.motion if look.parts else {}
            self.box = look.parts.box if look.parts else {}
            self.clips = look.clips
            if self.clips:
                found = {kind:[k for k,c in self.clips.items() if c.get('effect') in names]
                         for kind,names in zip(KINDS,(STRIKES,THROWS,CHARGES))}
                self.moves = {k:v for k,v in found.items() if v} or self.moves
            # Between the attacks: the stance from which its first strike starts.
            strikes = sorted((k for k in self.moves.get('strike',()) if k),key=lambda k:self.clips[k].get('effect') in FLURRY)
            strike = self.clips[strikes[0]]['frames'] if strikes else ()
            self.stance = strike[1] if len(strike) > 1 else None
            self.fit = self.measure()
        self.colours = COLOURS.get(key) or (self.body.c.line,'#ffe27a','#ffffff')
        self.icon = self.prop()

    def prop(self):
        """What it throws: the object of its own stories, or nothing in particular."""
        import stories
        if self.body is None or not stories.available(self.body.c):
            return None
        return getattr(stories.module(self.key),'icon',None)

    def measure(self):
        """Scale and offset that give every character the same height, around its middle."""
        image = QImage(400,400,QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        k = 6/self.body.u
        with QPainter(image) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.translate(200,200)
            p.scale(k,k)
            self.pose(p,0,'stand',0.,None)
        r = QRegion(QBitmap.fromImage(image.createAlphaMask(Qt.ThresholdDither))).boundingRect()
        if r.isEmpty():
            return k,0.,0.
        # The arms may reach further to the sides than the four villains do.
        grow = min(200/r.height(),250/r.width(),2.)
        x,y,k = (200-r.center().x())*grow,(200-r.center().y())*grow,k*grow
        # Long arms, tails and swords: how far the largest picture reaches from the middle.
        scale = k*self.body.u
        if self.body.kind == 'crab':
            # The standing measurement misses the raised claws. Allow for their
            # full reach in kinds.crab and the tilt around the feet on impact.
            self.radius = max(self.radius,17*scale+hypot(x,y)+80)
        for name in {n for clip in self.used() for n in self.clips[clip]['frames']}|{n for row in self.motion.values() for n in row}:
            if name in self.box:
                b = self.box[name]
                far = max(hypot(px*scale+x,py*scale+y) for px in (b.left(),b.right()) for py in (b.top(),b.bottom()))
                self.radius = max(self.radius,min(420.,far*1.12+34))
        return k,x,y

    def used(self):
        return [k for clips in self.moves.values() for k in clips if k]

    def stretch(self, clip):
        """How far in front of its middle a blow lands."""
        if not clip:
            return self.reach
        key = self.clips[clip]['frames'][self.clips[clip]['cue']]
        k,x,_ = self.fit
        return max(70.,min(260.,self.box[key].right()*k*self.body.u+x-6)) if key in self.box else self.reach

    def blows(self, clip):
        return 4 if clip and self.clips[clip].get('effect') in FLURRY else 1

    def tint(self, clip):
        return TINTS.get(self.clips[clip].get('effect'),self.colours[0]) if clip else self.colours[0]

    def taunt(self):
        return next((k for effect in TAUNTS for k,c in self.clips.items() if c.get('effect') == effect),None) if self.body and self.clips else None

    # Pictures.
    def clip_frame(self, clip, u):
        """The frames around the cue of a move, in their own rhythm, with the cue where the blow lands."""
        c = self.clips[clip]
        frames,ms,cue = c['frames'],c['ms'],c.get('cue',len(c['frames'])//2)
        after = 12 if c.get('effect') in FLURRY else 5
        a,b = (max(0,cue-7),cue) if u < HIT else (cue,min(len(frames),cue+after))
        if a == b:
            return frames[cue]
        part = u/HIT if u < HIT else (u-HIT)/(1-HIT)
        # Long pauses in the original would swallow the few tenths of a second there are.
        spans = [min(v,190) for v in ms[a:b]]
        at = part*sum(spans)
        for name,span in zip(frames[a:b],spans):
            at -= span
            if at < 0:
                return name
        return frames[b-1]

    def frame(self, act, u, t, clip):
        """The picture for this moment, if the character has separate ones."""
        m = self.motion
        def first(*names):
            for name in names:
                if name in m:
                    return m[name][int(t*9)%len(m[name])]
                if name in self.box:
                    return name
        if act == 'look':
            return first('idle')
        if act == 'walk' or act == 'charge' and not clip:
            return first('walk','idle')
        if clip and clip in self.clips:
            return self.clip_frame(clip,u)
        if self.clips:
            return first('drag','air') if act in ('hurt','lost') else first('greet','idle') if act == 'taunt' else self.stance or first('idle')
        if self.body.kind == 'astromech':
            return first('scan','idle') if act != 'stand' else 'idle'
        if act == 'strike':
            return first('hang') if u < HIT*.8 else first('ground-offer','offer')
        if act == 'throw':
            return first('react') if u < HIT*.5 else first('hang') if u < HIT*.9 else first('ground-offer','offer')
        if act in ('hurt','lost'):
            return first('pull','react')
        if act == 'taunt':
            return first('cheer') if u < .55 else first('act','cheer')
        if act == 'guard':
            return first('stride-a','idle')
        return first('idle')

    def angles(self, act, u, t):
        """Arms and legs of a body that is drawn from its joints."""
        if act == 'walk':
            return swing(t)
        if act == 'taunt':
            k = 14*sin(t*21)
            return tuple(a+(k if n < 4 else 0) for n,a in enumerate(POSES['taunt']))
        if act in ('hurt','lost'):
            return tuple(a+20*sin(t*(17+n)+n*1.7) for n,a in enumerate(POSES['hurt']))
        if act in ('strike','throw'):
            a,b = POSES['windup'],POSES[act]
            k = smooth(u/(HIT*.62)) if u < HIT*.72 else 1.
            if u >= HIT*.72:
                k = smooth((u-HIT*.72)/(HIT*.28))
                back = smooth((u-.78)/.22)
                return tuple(lerp(lerp(x,y,k),z,back) for x,y,z in zip(a,b,POSES['guard']))
            return tuple(lerp(x,y,k) for x,y in zip(POSES['guard'],a))
        if act == 'charge':
            run = swing(t*1.5)
            return POSES['charge'][:4]+run[4:]
        bounce = 5*sin(t*6)
        return tuple(a+(bounce if n < 4 else 0) for n,a in enumerate(POSES['guard' if act == 'guard' else 'stand']))

    def pose(self, p, t, act, u, clip):
        b = self.body
        b.x = b.y = 0.
        for joint,angle in zip(b.joints,self.angles(act,u,t)):
            joint.snap(angle)
        b.clip_frame = self.frame(act,u,t,clip) if self.motion else None
        b.phase = t*13
        b.look.snap(0)
        b.dazed = float(act in ('hurt','lost'))
        b.draw(p)

    def carriage(self, act, u, t):
        """What the whole body does with every move: lean in degrees, width, height, and how far it is off the ground."""
        if act == 'walk':
            return 6+4*sin(t*13),1.,1.,13*abs(sin(t*13))
        if act == 'taunt':
            k = sin(pi*u)
            return 7*sin(t*19)*k,1+.05*k,1+.09*k*abs(sin(t*9.5)),20*k*abs(sin(t*9.5))
        if act in ('strike','throw'):
            far = 1. if act == 'strike' else .75
            if u < HIT*.72:
                k = smooth(u/(HIT*.6))
                return -17*k*far,1+.07*k,1-.09*k,0.
            k = smooth((u-HIT*.72)/(HIT*.28))
            k2 = 1-smooth((u-.72)/.28)
            return lerp(-17,20,k)*far*k2,1+.1*k*k2,1-.03*k*k2,7*k*k2
        if act == 'charge':
            if u < .22:
                return -14*smooth(u/.18),1.08,.88,0.
            return 23*(1-smooth((u-.8)/.2)),1.06,.97,8*abs(sin(t*20))*(u < .55)
        if act == 'hurt':
            k = 1-smooth((u-.5)/.5)
            return (-24+7*sin(t*30))*k,1-.05*k,1+.04*k,24*sin(pi*min(1.,u*1.5))*k
        if act == 'lost':
            return 8*sin(t*19),1.,1.,0.
        if act == 'look':
            # Somewhere new: it leans forward and peers around.
            return 4+3*sin(t*2.6),1.,1.+.012*sin(t*5),0.
        # Ready for the next round: up and down on the toes.
        k = abs(sin(t*6.2))
        return 2.5*sin(t*3.1),1+.025*(1-k),1-.035*(1-k),9*k

    def draw(self, p, t, act, u, clip=None):
        lean,sx,sy,up = self.carriage(act,u,t)
        p.save()
        p.translate(0,100-up)
        p.rotate(lean)
        p.scale(sx,sy)
        p.translate(0,-100)
        if self.body is None:
            arms = dict(walk=.3+.2*sin(t*13),taunt=1.,guard=.5+.1*sin(t*6),charge=.72,hurt=.9).get(act,.35)
            if act in ('strike','throw'):
                arms = lerp(.5,1.,smooth(u/(HIT*.6))) if u < HIT*.72 else lerp(1.,.42,smooth((u-HIT*.72)/(HIT*.28)))
            ORIGINALS[self.key](p,t,1. if act == 'lost' else arms,float(act in ('hurt','lost')))
        else:
            k,x,y = self.fit
            p.save()
            p.translate(x,y)
            p.scale(k,k)
            self.pose(p,t,act,u,clip)
            p.restore()
            if act in ('hurt','lost'):
                for n in range(5):
                    a = t*6+n*2*pi/5
                    star(p,62*cos(a),-120+13*sin(a),11+3*sin(a))
        p.restore()


def default(look):
    """Rendered characters fight unless they are switched off. The simple pixel drawings only when they are switched on."""
    return look.parts is not None


def cast_of(hub):
    """The installed characters. A preview may come without any."""
    return getattr(hub.packs,'cast',{})


def roster(hub, hero):
    """Everyone who could come out: key and name, the installed characters first, the best artwork before the pixels."""
    rows = sorted((a for k,a in cast_of(hub).items() if k != hero),key=lambda a:(a.parts is None,a.name))
    return [(a.id,a.name) for a in rows]+[(k,TITLES[k]) for k in ORIGINALS]


def allowed(hub, key):
    """Whether this one may come out. Only what the user changed is saved, so a new download joins by itself."""
    rows = getattr(hub,'o',{}).get('battleFoes')
    mine = rows.get(key) if isinstance(rows,dict) else None
    if isinstance(mine,bool):
        return mine
    return key in ORIGINALS or key in cast_of(hub) and default(cast_of(hub)[key])


def rivals(hub, hero):
    """The four villains and the installed characters that are switched on."""
    keys = [key for key,_ in roster(hub,hero) if allowed(hub,key)]
    return [k for k in keys if k in ORIGINALS],[k for k in keys if k not in ORIGINALS]
