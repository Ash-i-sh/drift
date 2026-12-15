"""Character adventures confined to Drift's overlay."""
import math

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QPainterPath, QPen
from art import col
from cast_specials import SpecialRoutines,ART as SPECIAL_PROPS,BITS as SPECIAL_BITS
from motion import clamp, lerp, smooth

PROPS = {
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
    'spider-man': ('camera','reach','Rooftop snapshot','A rooftop selfie. The rope is my tripod.'),
    'iron-man': ('meter','punch','Run diagnostics','Boots, check. Landing software, optimistic.'),
    'batman': ('meter','sneak','Sweep the rooftop','Scanning the skyline. Just one suspicious pigeon.'),
    'doc-brown': ('meter','wind','Reset the clock','I set the clock five minutes early. Which year, though?'),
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


class CharacterRoutines(SpecialRoutines):
    def route(self, distance):
        """Turn inward near either side of the display."""
        side = 1 if self.hero.x < (self.left+self.right)/2 else -1
        return side, clamp(self.hero.x+side*distance,self.left+64,self.right-64)

    def fly_to(self, x, y, duration, trail=()):
        hero = self.hero
        start = self.clock
        hero.goal = (x, clamp(y,self.anchor()[1]+46,max(self.anchor()[1]+46,self.floor-44)))
        while self.clock-start < duration:
            if trail and self.clock % .048 < self.dt:
                self.spark(*hero.spot(-3,5),2,trail,95)
            yield 0

    def do_web_patrol(self):
        """Cast two webs and swing about each attachment point."""
        hero = self.hero
        side, _ = self.route(200)
        x,y = self.anchor()
        for reach in (105,190):
            target = (clamp(x+side*reach,48,self.right-48),y+8)
            self.towards(side)
            hero.aim(target)
            yield .18
            web = self.shoot(target,1700)
            yield lambda: web.hit
            web.done = True
            self.pivot = target
            self.len.snap(max(30,math.hypot(self.gx-target[0],self.gy-target[1])))
            self.len.to = self.want
            self.gvx += side*245
            self.gvy -= 120
            hero.stand('reach')
            yield .72
        self.pivot = None
        self.release((side*55,-70))
        hero.stand('air')
        yield from self.comeback()

    def do_repulsor(self):
        """Charge the boots, brake in midair and test a light pulse."""
        hero = self.hero
        side,end = self.route(250)
        hero.face = side
        hero.stand('reach')
        for power in (.28,.6,1.):
            hero.jet = power
            self.spark(*hero.spot(-3,5),5,['#f6ce7a','#fff7df'],80)
            yield .12
        self.release((side*160,-200))
        hero.mode = 'fly'
        hero.pull = 24
        hero.stand('air')
        yield from self.fly_to(end,self.anchor()[1]+73,.93,('#ffb85b','#fff1d4'))
        target = (clamp(end+side*115,32,self.right-32),hero.y+40)
        hero.aim(target)
        yield .42
        pulse = self.shoot(target,1200,False)
        yield lambda: pulse.done
        self.firework(*target,['#85ecff','#ffffff','#d2c7ff'],16)
        hero.vx -= side*175
        yield .30
        hero.stand('drift')
        yield from self.perch()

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

        layer = Scenery(self,lambda:QRectF(hero.x-165,hero.y-60,330,151),cape)
        yield .27
        self.release((side*228,-112))
        hero.mode = 'fly'
        hero.pull = 11
        yield from self.fly_to(end,self.floor-82,1.72)
        layer.k.to = 0
        hero.mode = 'air'
        hero.vx *= .27
        yield lambda: hero.mode == 'floor'
        hero.stand('crouch')
        yield .22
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
        board = self.job_prop('hoverboard',x,y+25,z=1.35,fixed=True)
        hero.face = side
        hero.stand('ride')
        yield .3
        self.release((side*95,-45))
        hero.mode = 'fly'
        hero.pull = 19
        start = self.clock
        while (elapsed := (self.clock-start)/2.2) < 1:
            hero.goal = (lerp(x,end,smooth(elapsed)),y-54*math.sin(elapsed*math.pi*2.1))
            board.x,board.y = hero.x,hero.y+24
            board.turn = clamp(hero.vx*.065+math.sin(elapsed*12)*8,-30,30)
            if self.clock % .045 < self.dt:
                self.spark(board.x-side*18,board.y,1,['#f384ba','#90f0bd'],100)
            yield 0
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
        if key in PROPS:
            prop = self.job_prop(key,*hero.hand(),z=.92,fixed=True,front=True)
        else:
            prop = self.new(key,*hero.hand(),.92,fixed=True,front=True)
        speech = SpeechBubble(hero,line,hero.c.line,self.right,self.floor)
        duration = speech.life
        self.speech = speech
        hero.stand(pose)
        start = self.clock
        pulsed = False
        while (elapsed := self.clock-start) < duration:
            speech.age = elapsed
            prop.follow(hero)
            prop.turn = 9*math.sin(elapsed*7)
            if elapsed>.78 and not pulsed:
                hero.squash.vel += 3
                hero.stand('reach' if pose!='reach' else 'cheer')
                self.spark(prop.x,prop.y,7,[hero.c.line,'#ffffff'],70)
                pulsed = True
            yield 0
        self.speech = None
        prop.life = .2
        self.idle()
        yield .26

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
