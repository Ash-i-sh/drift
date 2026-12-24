"""Character adventures confined to Drift's overlay."""
import math

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QLinearGradient, QPainterPath, QPen
from art import col
from cast_specials import SpecialRoutines,ART as SPECIAL_PROPS,BITS as SPECIAL_BITS
from motion import clamp, lerp, smooth

PROPS = {
    'amulet': ('...GGG... .GG...GG. G..GEG..G .GG...GG. ...GGG...',
               {'G':'#ffc465','E':'#73ffce'}),
    'rune': ('....R.... .RRR.RRR. R..R.R..R R.R.L.R.R R..R.R..R .RRR.RRR. ....R....',
             {'R':'#ff365b','L':'#ffe6c1'}),
    'lookbook': ('.BBBBBBB. BWWWBWWWB BWPWBWPWB BWPWBWPWB BWWWBWWWB .BBBBBBB.',
                 {'B':'#735da3','W':'#fff2dd','P':'#e786a6'}),
    'pan': ('.GGGGGG...... GGYYYYGGGGGGG .GGGGGG..GGG.', {'G':'#465067','Y':'#f4bd72'}),
    'pancake': ('..YYYYYY.. .YYYWWYYY. YYYYYYYYYY .BBBBBBBB.',
                {'Y':'#f6be74','W':'#ffeab6','B':'#ae6638'}),
    'guitar': ('.....NN.. ....NNN.. ...NNN... ..NWB.... .BWBB.... BWBDB.... .BBB.....',
               {'N':'#8d512e','B':'#e5a45f','D':'#99562d','W':'#fbe2ac'}),
    'pizza': ('BBBBBBBBB .YYYYYYY. .RYRYYYR. ..YYYYY.. ..YRYY... ...YY.... ....Y....',
              {'Y':'#ffd479','B':'#c98845','R':'#e65357'}),
    'note-card': ('.NNNNNNN. NWBBWBWN. NWWWWWWN. NWBBBWWN. .NNNNNNN.',
                  {'N':'#afbccf','W':'#f8f1e0','B':'#7685ab'}),
    'fossil': ('.BBBBBBBB. BBYBBBBYBB BYYYYYYYYB BBYBBBBYBB .BBBBBBBB.',
               {'Y':'#f3dec3','B':'#90765d'}),
    'circuit': ('.DDDDDDDDD. DVVVVVVVVVD DVRVRVGVGVD DVVVVVVVVVD DVGYGYRYRVD .DDDDDDDDD.',
                {'D':'#687789','V':'#272f43','R':'#fc6962','Y':'#ffcb73','G':'#82e7bd'}),
    'lab-glass': ('...WW... ...WW... ...WW... ..WCCW.. .WCCLCW. .WCLCCW. ..WWWW..',
                  {'W':'#e3fcff','C':'#54d8c4','L':'#98f7dc'}),
    'blue-candy': ('.BRBBR. BLLLLLB BCRBRLB BLBBCCB .BBBBB.',
                   {'B':'#267384','R':'#7ef5f2','L':'#55c7e0','C':'#c8f7ff'}),
    'bubble': ('.BB. BL.B B..B .BB.',{'B':'#73f9df','L':'#f4ffff'}),
    'case': ('...NNN... ...N.N... .NNNNNNN. NLLLDLLLN NLLLLLLLN .NNNNNNN.',
             {'N':'#3f2d44','L':'#8d603d','D':'#fbca77'}),
    'camera': ('.BBWWBB. BNNNNNNB BNCLLCNB BNCLLCNB .BBBBBB.',
               {'B':'#40506a','N':'#202438','C':'#6ba6fc','W':'#e0ebf8','L':'#b7e8ff'}),
    'crown': ('Y...Y...Y YG.YGY.GY YGYGYGYGY YGGGGGGGY .YYYYYYY.',
              {'Y':'#ffe8a6','G':'#c88a35'}),
    'meter': ('..WWW.. .WVVVW. WVVGVVW WGVGGVW .WWWWW.',
              {'W':'#9c9fbc','V':'#292740','G':'#a5e2d3'}),
    'mug': ('.CCCC... .CBBCHH. .CBBCH.H .CCCCHH. ..CCC...',
            {'C':'#e9ddca','B':'#8a5842','H':'#f0b984'}),
    'hoverboard': ('......PPPP.... .PPPPPPPPPPPP. SSSSSSSSSSSSSS .GGGGGGGGGGGG.',
                   {'P':'#f786b4','S':'#d8418b','G':'#96e6a4'}),
}
PROPS.update(SPECIAL_PROPS)
# A second, shorter action for each character. The line is optional at playback.
CAST_BITS = {
    'iron-man': ('meter','punch','Run diagnostics','Boots, check. Landing software, optimistic.'),
    'batman': ('meter','sneak','Sweep the rooftop','Scanning the skyline. Just one suspicious pigeon.'),
    'spider-man-stark': ('camera','reach','Take a rooftop photo','Hold still. The timer is stuck to my glove.'),
    'thor': ('amulet','reach','Inspect an Asgardian rune','Only the worthy.'),
    'superman': ('camera','reach','Take a photo for the Daily Planet','Tomorrow’s front page.'),
    'doctor-strange': ('amulet','reach','Inspect the Eye of Agamotto','A moment worth keeping.'),
    'scarlet-witch': ('rune','reach','Study a rune','A little chaos can be useful.'),
    'doctor-doom': ('crown','reach','Inspect the crown','I left Latveria in charge of the Doombots. Or was it the other way around?'),
    'thanos': ('stone','reach','Inspect a seventh stone','A seventh stone? Oh. Just a pebble.'),
    'marty-mcfly': ('guitar','pour','Tune a guitar','This string is definitely from the right decade.'),
    'rachel-green': ('mug','reach','Coffee break','That cup is exactly the color I was looking for.'),
    'monica-geller': ('mug','pour','Serve coffee','I measured the milk. Of course I measured the milk.'),
    'phoebe-buffay': ('note-card','sneak','Work on a verse','I need a rhyme for desktop. Or a different song.'),
    'joey-tribbiani': ('note-card','punch','Audition take','Should I do the serious version or the one with pizza?'),
    'chandler-bing': ('mug','drift','A coffee break','This coffee is doing more work than I am.'),
    'ross-geller': ('bone','reach','Show a find','See this bone? Finally, a very still coworker.'),
    'walter-white': ('meter','pour','Check the candy timer','A precise timer makes a better batch. Start again.'),
    'jesse-pinkman': ('lab-glass','flail','Check the color','Sky blue. That is a lot better than gray.'),
    'saul-goodman': ('case','cheer','Pack the samples','Two bags, three labels and one very reasonable invoice.'),
}
CAST_BITS.update(SPECIAL_BITS)
JOB_STYLES = frozenset(('style','toss','music','snack','quip','dig','circuit'))


def paint_exhaust(painter, origin, direction, length, width):
    """Paint a soft orange plume with a white-hot center."""
    painter.save()
    painter.translate(*origin)
    painter.rotate(math.degrees(math.atan2(-direction[0], direction[1])))
    glow = QLinearGradient(0, 0, 0, length)
    for stop, color, opacity in (
        (0, '#fff3cd', .96), (.20, '#ffc673', .90),
        (.60, '#ff742b', .61), (1, '#ff4724', 0),
    ):
        glow.setColorAt(stop, col(color, opacity))
    plume = QPainterPath(QPointF(-width, 0))
    plume.cubicTo(-width * 1.1, length * .31, -width, length * .82, 0, length)
    plume.cubicTo(width * .75, length * .76, width, length * .27, width, 0)
    plume.closeSubpath()
    painter.fillPath(plume, glow)

    core = QPainterPath(QPointF(-width * .47, 0))
    core.quadTo(-width * .48, length * .20, 0, length * .49)
    core.quadTo(width * .48, length * .16, width * .47, 0)
    core.closeSubpath()
    painter.fillPath(core, col('#fff4d7', .88))
    painter.restore()


class CharacterRoutines(SpecialRoutines):
    def route(self, distance):
        """Turn inward near either side of the display."""
        side = 1 if self.hero.x < (self.left+self.right)/2 else -1
        return side, clamp(self.hero.x+side*distance,self.left+64,self.right-64)

    def fly_to(self, x, y, duration, trail=(), *, pose=None):
        hero = self.hero
        start = self.clock
        hero.goal = (x, clamp(y,self.anchor()[1]+46,max(self.anchor()[1]+46,self.floor-44)))
        while self.clock-start < duration:
            if pose:
                hero.sprite_action = (pose, (self.clock-start)/duration)
            if trail and self.clock % .048 < self.dt:
                self.spark(*hero.spot(-3,5),2,trail,95)
            yield 0

    def do_web_patrol(self):
        """Cast two webs and swing about each attachment point."""
        hero = self.hero
        side, _ = self.route(200)
        x,y = self.anchor()
        # Leave space beyond the second attachment for the pendulum and the flip.
        room = self.right-x if side>0 else x-self.left
        scale = clamp(room/(190+self.want+32*hero.u))
        for reach in (105,190):
            target = (x+side*reach*scale,y+8)
            self.towards(side)
            hero.aim(target)
            if hero.c.parts and 'web-cast' in hero.c.parts.motion:
                hero.sprite_action=('web-cast',0.)
            yield .18
            web = self.shoot(target,1700)
            yield lambda: web.hit
            web.done = True
            self.pivot = target
            self.len.snap(max(30,math.hypot(self.gx-target[0],self.gy-target[1])))
            self.len.to = self.want
            self.gvx += side*245*scale
            self.gvy -= 120
            hero.stand('reach')
            yield .72
        yield from self.inverted_web(side)

    def inverted_web(self, side):
        """Shift the line to one ankle, hang head-down and release into a recovery."""
        hero=self.hero
        hero.stand('invert')
        hero.turn.to=180
        self.len.to=self.want+min(30,self.want*.25)
        start=self.clock
        while self.clock-start<1.65:
            hero.sprite_action=('web-invert',clamp((self.clock-start)/1.65))
            yield 0
        self.release((side*55,-70))
        hero.stand('air')
        self.len.to=self.want
        yield from self.comeback()

    def suit_action(self, action, duration):
        start = self.clock
        while self.clock-start < duration:
            self.hero.sprite_action = (action,(self.clock-start)/duration)
            yield 0
        self.idle()

    def do_patrol(self):
        if self.hero.armour:
            from suit_walk import patrol
            yield from patrol(self)
        else:
            yield from self.do_wave()

    def do_meteor(self):
        if self.hero.armour:
            from suit_meteor import encounter
            yield from encounter(self)
        else:
            yield from self.do_wave()

    def do_repulsor(self):
        """Ignite the suit, climb, cruise, brake in a hover and return to the rope."""
        from plays import Scenery

        hero = self.hero
        side, end = self.route(300)
        start = hero.x
        anchor_y = self.anchor()[1]
        rig = hero.armour if hero.armour and hero.armour.active() else None
        if rig:
            # Turning the entire sprite here would move the grip across the rope.
            rig.side = side * hero.face
            rig.target = None
        else:
            hero.face = side

        def exhaust(painter, layer):
            power = hero.jet * clamp(layer.k.v)
            if power < .025:
                return
            transform = hero.picture_transform()
            for index, (name, socket, axis, boot) in enumerate((
                ('boot-left', (-2.2, 9.4), (0, 1), True),
                ('boot-right', (2.2, 9.4), (0, 1), True),
                ('palm-left', (-5.1, 1.5), (-.8, .5), False),
                ('palm-right', (5.1, 1.5), (.8, .5), False),
            )):
                thrust = power
                if rig and rig.active():
                    pose = rig.pose()
                    if not boot:
                        thrust *= pose.power[1 if name == 'palm-right' else -1]
                    if thrust < .025:
                        continue
                x, y = hero.art_point(name) or socket
                point = transform.map(QPointF(x, y))
                tip = transform.map(QPointF(*(hero.art_point(name+'-tip') or (x+axis[0], y+axis[1]))))
                direction = (tip.x()-point.x(), tip.y()-point.y())
                if math.hypot(*direction)<.01:
                    continue
                shimmer = 1 + .12 * math.sin(layer.t * 43 + index * 1.9)
                length = (51 if boot else 29) * thrust * shimmer
                if rig:
                    from armour import plume
                    plume(painter, point, direction, length, (4.1 if boot else 2.8)*thrust, layer.t, index)
                else:
                    paint_exhaust(painter, (point.x(), point.y()), direction, length, (4.7 if boot else 3.1) * thrust)

        layer = Scenery(self, lambda: QRectF(hero.x - 135, hero.y - 95, 270, 240), exhaust)
        hero.stand('reach')
        ignition = hero.c.parts and 'jet-start' in hero.c.parts.motion
        if ignition:
            # The preflight artwork has both hands free. Let go first.
            self.release()
            hero.mode = 'fly'
            hero.goal = (hero.x,hero.y)
            hero.sprite_action = ('jet-start',0)
        if rig:
            ignition_start = self.clock
            while (progress := (self.clock-ignition_start)/.54) < 1:
                hero.sprite_action = ('jet-start',progress)
                hero.jet = smooth((progress-.35)/.65)
                yield 0
            hero.jet = 1.
        else:
            for power in (.32, .64, 1.):
                hero.jet = power
                yield .14

        if ignition:
            hero.vx,hero.vy=side*72,-225
        else:
            self.release((side*72, -225))
        hero.mode = 'fly'
        hero.pull = 21
        hero.stand('air')
        yield from self.fly_to(lerp(start, end, .20), anchor_y + 101, .54, pose='jet-lift')
        yield from self.fly_to(end, anchor_y + 66, 1.02, pose='jet-cruise')

        hero.jet = .76
        if rig:
            rig.target = (clamp(end+side*115,32,self.right-32),anchor_y+141)
        yield from self.fly_to(end, anchor_y + 101, .57, pose='jet-brake')
        if rig:
            hero.sprite_action = ('jet-brake',1.)
        target = (clamp(end+side*115, 32, self.right-32), hero.y+40)
        if rig:
            rig.target = target
        hero.aim(target)
        yield .32
        pulse = self.shoot(target,1200,False)
        yield lambda: pulse.done
        self.firework(*target,['#85ecff','#ffffff','#d2c7ff'],16)

        hero.jet = .62
        hero.sprite_action = ('jet-home' if rig else 'jet-lift', 0)
        yield from self.perch()
        layer.k.to = 0

    def do_cape_glide(self):
        """A spring opens the cape and velocity bends its trailing edge."""
        from plays import Scenery
        hero = self.hero
        side,end = self.route(310)
        hero.face = side
        hero.stand('air')

        def cape(painter, layer):
            x,y = hero.x,hero.y-18
            span = 85*layer.k.v
            trail = clamp(-hero.vx*.22,-65,65)
            path = QPainterPath(QPointF(x-18,y))
            path.cubicTo(x-span*.9,y-20,x+trail-span,y+32,x+trail-span,y+64)
            for step in (1,2,3,4):
                point = x+trail+span*(step/2-1)
                path.quadTo(point-span/4,y+40,point,y+64)
            path.cubicTo(x+span,y+32,x+span*.9,y-20,x+18,y)
            path.closeSubpath()
            painter.setPen(QPen(col('#7f91bf',.7),1.3))
            painter.setBrush(col('#252d49',.96))
            painter.drawPath(path)

        drawn_cape = hero.c.parts and 'collectible' in hero.c.parts.motion and 'flight' in hero.c.parts.motion
        layer = None if drawn_cape else Scenery(self,lambda:QRectF(hero.x-165,hero.y-60,330,151),cape)
        yield .27
        self.release((side*228,-112))
        hero.mode = 'fly'
        hero.pull = 11
        yield from self.fly_to(end,self.floor-82,1.72)
        if layer:layer.k.to = 0
        hero.mode = 'air'
        hero.vx *= .27
        yield lambda: hero.mode == 'floor'
        hero.stand('crouch')
        yield .48 if drawn_cape else .22
        yield from self.comeback()

    def job_prop(self, key, *position, **options):
        from cast import Sprite
        parts=self.hero.c.parts
        if parts and (art:=parts.prop(key)):
            item=self.new(art,*position,**options)
            item.art_flip=self.hero.face<0
            return item
        palette = self.__dict__.setdefault('job_art',{})
        if key not in palette:
            pixels,colors = PROPS[key]
            palette[key] = Sprite({'rows':pixels.split()},colors)
        return self.new(palette[key],*position,**options)

    def do_hoverboard(self):
        """Carve a curved flight path on a separate board sprite."""
        hero = self.hero
        side,end = self.route(280)
        x,y = hero.x,hero.y
        with_board = hero.c.parts and 'board-ride' in hero.c.parts.motion
        board = None if with_board else self.job_prop('hoverboard',x,y+25,z=1.35,fixed=True)
        hero.face = side
        hero.stand('ride')
        yield .3
        self.release((side*95,-45))
        hero.mode = 'fly'
        hero.pull = 19
        start = self.clock
        while (elapsed := (self.clock-start)/2.2) < 1:
            hero.goal = (lerp(x,end,smooth(elapsed)),y-54*math.sin(elapsed*math.pi*2.1))
            if board:
                board.x,board.y = hero.x,hero.y+24
                board.turn = clamp(hero.vx*.065+math.sin(elapsed*12)*8,-30,30)
            else:
                hero.sprite_action=('board-ride',elapsed)
            if self.clock % .045 < self.dt:
                self.spark(hero.x-side*18,hero.y+24,1,['#f384ba','#90f0bd'],100)
            yield 0
        if board:
            board.fixed = False
            board.vx = side*220
            board.spin = side*240
            board.life = .55
        hero.stand('reach')
        yield from self.perch()

    def job_beat(self, hero, prop, style, beat):
        if style == 'music':
            self.new('note',prop.x,prop.y,.52,flow=(30,-66),life=1.25)
            hero.joints[1].to = 68+(beat%2)*32
        elif style == 'circuit':
            self.spark(prop.x,prop.y,5,['#91f2ca','#ffc36f','#edf7ff'],82)
        elif style == 'dig':
            self.dust(prop.x,prop.y,5)
            hero.joints[1].to = 78+(beat%2)*22
        elif style == 'snack' and beat>=3:
            prop.eaten = clamp((beat-2)/9)
            hero.aim(hero.spot(3,-12))
            self.spark(prop.x,prop.y,3,['#ffcd78','#f37965'],78)
        elif style == 'style':
            prop.scale.to = 1.20 if beat%2 else 1.05
            self.spark(prop.x,prop.y,2,['#f5b7cd','#f3e6ff'],72)
        elif style == 'quip':
            hero.look.to = .8 if beat<6 else -.6
            if beat == 7:
                self.spark(prop.x,prop.y,15,['#ffee91','#b7cafa'],122)
                hero.stand('cheer')

    def do_desktop_job(self):
        hero = self.hero
        key,style = hero.c.prop,hero.c.job_style
        if not key or not style:
            yield from self.do_wave()
            return
        prop = self.job_prop(key,*hero.hand(),z=1.14,fixed=True,front=True)
        hero.stand('pour' if style in ('toss','circuit','music') else 'punch')
        pancake = None
        start = self.clock
        while (elapsed := self.clock-start) < 3.25:
            phase = ((elapsed-.4)*1.15)%1 if elapsed>.4 else 0.
            if style=='toss':hero.sprite_action=('toss',phase)
            elif hero.c.parts and hero.c.parts.motion.get('job'):
                hero.sprite_action=('job',(elapsed*0.9)%1)
            prop.follow(hero)
            prop.turn = 12*math.sin(elapsed*8) if style=='music' else 5*math.sin(elapsed*5)
            if self.clock % .25 < self.dt:
                self.job_beat(hero,prop,style,int(elapsed*4))
            if style == 'toss' and elapsed>.4:
                if pancake is None:
                    pancake = self.job_prop('pancake',prop.x,prop.y-10,z=.77,fixed=True,front=True)
                prop.turn = -18+20*math.cos(phase*math.tau)
                x,y=prop.art_point('bowl') or (prop.x,prop.y-10)
                pancake.x = x+14*math.sin(math.pi*phase)
                pancake.y = y-56*4*phase*(1-phase)
                pancake.turn = phase*360
            yield 0
        for item in (prop,pancake):
            if item:
                item.life = .25
        self.idle()
        yield .32

    def do_character_bit(self):
        # Move the prop with the character while the line is onscreen.
        from cast_dialogue import SpeechBubble
        hero = self.hero
        if hero.c.id not in CAST_BITS:
            yield from self.do_wave()
            return
        key,pose,_,line = CAST_BITS[hero.c.id]
        if hero.armour and hero.armour.active():
            speech = SpeechBubble(hero,line,hero.c.line,self.right,self.floor)
            speech.name = hero.c.name
            self.speech = speech
            start = self.clock
            for wait in self.suit_action('scan',max(3.,speech.life)):
                speech.age = self.clock-start
                yield wait
            self.speech = None
            return
        if key in PROPS:
            prop = self.job_prop(key,*hero.hand(),z=.92,fixed=True,front=True)
        else:
            prop = self.new(key,*hero.hand(),.92,fixed=True,front=True)
        speech = SpeechBubble(hero,line,hero.c.line,self.right,self.floor)
        duration = speech.life
        self.speech = speech
        hero.stand(pose)
        miniature = hero.c.parts and 'collectible' in hero.c.parts.motion
        if miniature:hero.stand('reach')
        start = self.clock
        pulsed = False
        while (elapsed := self.clock-start) < duration:
            speech.age = elapsed
            prop.follow(hero)
            prop.turn = 9*math.sin(elapsed*7)
            if elapsed>.78 and not pulsed:
                hero.squash.vel += 3
                if not miniature:hero.stand('reach' if pose!='reach' else 'cheer')
                self.spark(prop.x,prop.y,7,[hero.c.line,'#ffffff'],70)
                pulsed = True
            yield 0
        self.speech = None
        prop.life = .2
        self.idle()
        yield .26
        if miniature:
            yield from self.miniature_moment()

    def miniature_moment(self):
        """Show the pack's three floor poses, then run back and take the rope."""
        h=self.hero
        side,_=self.route(120)
        h.face=side
        yield from self.land((side*180,-62))
        h.vx=0
        frames=h.c.parts.motion['collectible']
        for i in range(len(frames)):
            h.sprite_action=('collectible',(i+.5)/len(frames))
            h.squash.vel+=.55
            yield .85 if i==1 else .58
        h.stand('stand')
        yield .18
        yield from self.comeback()

    def do_cast_visit(self):
        """Bring a partner from the same collection down on a second rope."""
        look = self.h.packs.cast.get(self.c.partner)
        if look and look.collection == self.c.collection and look is not self.c:
            yield from self.cast_scene([look])

    def do_cast_ensemble(self):
        """Give each member of the collection their own rope and entrance."""
        from plays import SMALL
        cast = sorted(self.h.packs.cast.values(),key=lambda look:look.name)
        members = [a for a in cast if a.collection==self.c.collection and self.c is not a and not a.guest]
        if len(members)>=2 and any(t not in SMALL for t in self.c.tricks):
            yield from self.cast_scene(members[:5])

    def cast_scene(self, members):
        from cast import Body, Chain
        from kinds import GRIP
        hero = self.hero
        side,_ = self.route(190)
        x,y = self.anchor()
        run = self.right-self.left-106
        if len(members)==1:
            positions = [clamp(x+side*112,52,self.right-52)]
        else:
            slots=len(members)+1
            positions=[53+run*(j+.5)/slots for j in range(slots)]
            positions.remove(min(positions,key=lambda tx:abs(tx-x)))
            positions.sort(key=lambda tx:abs(tx-x),reverse=True)
        seats=[]
        for j,(look,tx) in enumerate(zip(members,positions)):
            friend = Body(self,look,look.limbs,look.unit,look.body,look.head,look.torso)
            target = y+min(185,self.c.length+22+18*(j%2))
            # The closest guest hangs lower so the sprites naturally clear each other.
            if len(members)>1 and abs(x-tx)<75:
                target+=66
            target=min(target,self.floor-40)
            anchor = (tx,y)
            friend.x,friend.y = tx,y+12
            friend.face = 1 if tx<x else -1
            friend.mode = 'rope'
            friend.stand('drift',True)
            friend.scale.snap(0.)
            grip = friend.spot(*(friend.art_point('grip') or GRIP.get(friend.kind,(-2,-8))))
            line = Chain(anchor,grip,look.length,look.style,look.line)
            seats.append((friend,line,anchor,target))
        self.visitors=[(friend,line) for friend,line,_,_ in seats]
        self.towards(side)
        hero.stand('reach')
        start = self.clock
        greeted = False
        stagger = .19
        while (time := self.clock-start) < 2.95+stagger*(len(seats)-1):
            for j,(friend,line,anchor,target) in enumerate(seats):
                elapsed=time-j*stagger
                position = smooth(elapsed/.65)*(1-smooth((elapsed-2.25)/.65))
                friend.scale.to = smooth(elapsed/.45)*(1-smooth((elapsed-2.25)/.50))
                line.grow = friend.scale.to
                friend.y = lerp(y+12,target,position)
                friend.x = anchor[0]+8*math.sin(elapsed*5)*position
                for joint in friend.joints:
                    joint.step(self.dt,'settle')
                friend.common(self.dt)
                friend.stand('cheer' if .75<elapsed<1.65 else 'drift')
                grip = friend.spot(*(friend.art_point('grip') or GRIP.get(friend.kind,(-2,-8))))
                line.length = max(10,math.hypot(grip[0]-anchor[0],grip[1]-anchor[1]))
                line.step(self.dt,anchor,grip)
            if time>1.28 and not greeted:
                self.spark(hero.x,hero.y-36,18,['#ffe1a1','#ffd0da','#ffffff'],120)
                hero.stand('cheer')
                greeted = True
            yield 0
        self.visitors.clear()
        self.idle()
