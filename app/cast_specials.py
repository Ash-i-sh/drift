"""Signature routines for the office cast and the Star Wars collection."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainterPath, QPen
from art import col
from motion import Spring, clamp, lerp, smooth


TRICKS = (
    'staff_meeting','perimeter','fold_glider','tiny_landscape','droid_scan',
    'servo_check','rebel_dispatch','stone_balance','force_cargo',
)

ART = {
    'agenda': ('..KKKKK.. .KWWWWWK. KWBBBBBWK KWWWWWWWK KWBBBBBWK KWWWWWWWK .KKKKKKK.',
               {'K':'#5f7594','W':'#eff3ed','B':'#85a7ce'}),
    'clipboard': ('.DDDWWDDD. DDDWWWWDDD DWWGWWWWWD DWGGWWWWWD DWWWDBBWWD DWWWWWWWWD .DDDDDDDD.',
                   {'D':'#a96e41','W':'#faf0d7','G':'#819250','B':'#948272'}),
    'paper-plane': ('...........W .......WWWWW ...WWWWDDDW WWWWWDDDDD. ...WDDDD... ....WD.....',
                    {'W':'#f3f7ff','D':'#93bdd9'}),
    'paper-art': ('BBBBBBBBBB BCCCCCCCCB BCCYYCCCCB BCCCBCBCCB BCBBBBBBCB BBGGBGGGGB BGGGGGGGGB BBBBBBBBBB',
                  {'B':'#536895','C':'#c0e9ef','Y':'#fad47f','G':'#96be8e'}),
    'marker': ('...NN ...NN ..RRN .RRR. RRR.. NN...',{'R':'#e6a5c4','N':'#45344f'}),
    'beet': ('..GGG.. .AGGA.. .RRRRR. RRPRRRR RRPRRRR .RRRRR. ..RRR.. ...R...',
             {'G':'#6fb881','A':'#add18a','R':'#aa4869','P':'#e38ea7'}),
    'holodisk': ('..DDDDD.. .DBBBBD. DBWWWBDD .DBBBBD. ..DDDDD..',
                 {'D':'#4a648a','B':'#80dcef','W':'#e0feff'}),
    'holo': ('....BB.... ...BWWB... ..BBWWBB.. .BCBBBBCB. BBCCBBCCBB ...BWWB... ...BBBB...',
             {'B':'#55a9de','W':'#d3faff','C':'#90e8ff'}),
    'servo': ('..NNNNN.. .NGDGDGN. NGDWDGDDN .NGDGDGN. ..NNNNN..',
              {'N':'#786049','G':'#f0ce8d','D':'#9a775c','W':'#fff0b5'}),
    'stone': ('..SSSSS.. .SLLLSSS. SSLLSSDSS SSDSDDDDD .SSDDDDD. ...DDD...',
              {'S':'#7a809c','D':'#4c566c','L':'#b9c4ca'}),
    'cargo': ('BBBBBBBBB BDDWWWDDB BDWWWWDDB BDDDDDDDB BWDDDDDWB BWWWWWWWB BBBBBBBBB',
              {'B':'#685773','D':'#9d6b75','W':'#d69c83'}),
    'badge': ('...BBB... .BWWWWWB. BWWDWWWWB BWWDWWWWB .BWDDWWB. ..BBBBB..',
              {'B':'#788ab2','W':'#dbeaf8','D':'#687fa3'}),
    'fuse': ('.RR..RR. RGWWWWGR RGWCCWGR .RR..RR.',
             {'R':'#716582','G':'#9b88af','W':'#baf2ff','C':'#52bce6'}),
}

# Small secondary gestures that the character can play between full routines.
BITS = {
    'michael-scott': ('mug','cheer','Rename the mug','I have promoted this mug to assistant manager.'),
    'dwight-schrute': ('beet','sneak','Inspect a beet','Firm roots. Excellent posture. I approve this beet.'),
    'jim-halpert': ('note-card','drift','Leave a sticky note','I left a note on the rope. It says this rope is reserved.'),
    'pam-beesly': ('marker','reach','Sketch the cast','Hold still. Your rope has a very expressive curve.'),
    'r2-d2': ('fuse','wind','Check a spare fuse','Beep-bip. Spare fuse located.'),
    'c-3po': ('note-card','flail','Translate a beep','That beep means yes. The longer beep is an editorial comment.'),
    'princess-leia': ('badge','reach','Check a flight pass','The good news is your pass works. The lift is another story.'),
    'yoda': ('mug','drift','Take a tea break','A noisy desk it is. A quiet tea it can still have.'),
    'darth-vader': ('badge','up','Inspect a visitor pass','This visitor badge expires at midnight. An efficient precaution.'),
}


class SpecialRoutines:
    def wait_for_prop(self, prop, seconds, update):
        start = self.clock
        while (elapsed := self.clock-start)<seconds:
            update(prop,elapsed)
            yield 0

    def end_props(self, *props):
        for prop in props:
            prop.life=.2
        self.idle()

    def do_staff_meeting(self):
        """Unfold an agenda, point at the items and celebrate too early."""
        h=self.hero
        agenda=self.job_prop('agenda',h.x+44,h.y-2,z=1.46,fixed=True)
        agenda.show=.02
        start=self.clock
        last=-1
        while (t:=self.clock-start)<3.5:
            agenda.x,agenda.y=h.spot(15,-3)
            agenda.show=smooth(t/.72)
            h.aim((agenda.x,agenda.y+5*math.sin(t*4)))
            section=int(t/.7)
            if section!=last:
                last=section
                h.squash.vel+=1.8
                if section in (2,4):
                    self.spark(agenda.x,agenda.y-14,8,['#ffe191','#93bcfa','#ffffff'],130)
            yield 0
        h.stand('cheer')
        yield .28
        self.end_props(agenda)
        yield .24

    def do_perimeter(self):
        """Lower on the line, check two points and winch back up."""
        h=self.hero
        checklist=self.job_prop('clipboard',*h.hand(),z=1.04,fixed=True,front=True)
        original=self.want
        side,_=self.route(170)
        self.towards(side)
        self.len.to=min(original+79,self.floor-self.anchor()[1]-49)
        self.gvx+=side*144
        h.stand('reach')
        def scan(prop,t):
            prop.follow(h)
            prop.turn=-12+7*math.sin(t*8)
            h.look.to=.7*math.cos(t*5)
        yield from self.wait_for_prop(checklist,1.34,scan)
        h.stand('punch')
        self.spark(checklist.x,checklist.y,9,['#f8f1bf','#81d8a0'],90)
        self.len.to=original
        self.gvx-=side*76
        yield from self.wait_for_prop(checklist,1.29,scan)
        self.end_props(checklist)
        yield .25

    def do_fold_glider(self):
        """Fold and release a glider that coasts on an air current."""
        h=self.hero
        side,_=self.route(250)
        h.face=side
        h.stand('pour')
        plane=self.job_prop('paper-plane',*h.hand(),z=.92,fixed=True,front=True)
        plane.show=.1
        def fold(prop,t):
            prop.x,prop.y=h.hand()
            prop.show=smooth(t/.65)
            prop.turn=side*(-50+100*t)
        yield from self.wait_for_prop(plane,.7,fold)
        h.stand('punch')
        self.gvx-=side*51
        plane.fixed=False
        plane.flow=(side*206,53)
        plane.sway=22
        plane.landed=False
        plane.life=2.2
        yield 1.85
        self.end_props(plane)
        yield .25

    def do_tiny_landscape(self):
        """Reveal painted rows as the marker moves over an easel."""
        h=self.hero
        painting=self.job_prop('paper-art',*h.spot(16,-4),z=1.5,fixed=True)
        brush=self.job_prop('marker',*h.hand(),z=.78,fixed=True,front=True)
        h.stand('punch')
        start=self.clock
        while (t:=self.clock-start)<2.9:
            painting.x,painting.y=h.spot(16,-5)
            painting.show=.20+.80*smooth(t/2.5)
            x=painting.x+math.sin(t*9)*12
            y=painting.y+13-23*smooth(t/2.5)
            h.aim((x,y))
            brush.x,brush.y=x-3,y+4
            brush.turn=-18+12*math.sin(t*10)
            yield 0
        self.spark(painting.x,painting.y,10,['#a9d1e3','#fdd498','#9cca91'],90)
        h.stand('cheer')
        yield .45
        self.end_props(brush,painting)
        yield .24

    def projection(self, pose='reach', key='holo'):
        """Hold a projected sprite above a thin beam drawn from the emitter."""
        from plays import Scenery
        h=self.hero
        disk=self.job_prop('holodisk',*h.hand(),z=.95,fixed=True,front=True)
        model=self.job_prop(key,disk.x,disk.y-44,z=1.6,fixed=True)
        model.show=0.
        h.stand(pose)
        def beam(painter, layer):
            x,y=disk.x,disk.y
            target=model.y+12
            cone=QPainterPath(QPointF(x,y))
            cone.lineTo(model.x-26,target)
            cone.lineTo(model.x+26,target)
            cone.closeSubpath()
            painter.setPen(Qt.NoPen)
            painter.setBrush(col('#6ddbff',.18*layer.k.v))
            painter.drawPath(cone)
            painter.setPen(QPen(col('#c7f4ff',.6*layer.k.v),1))
            painter.drawLine(QPointF(model.x-23,target),QPointF(model.x+23,target))
        layer=Scenery(self,lambda:QRectF(disk.x-58,model.y-24,116,115),beam)
        start=self.clock
        while (t:=self.clock-start)<2.2:
            if h.kind=='astromech':h.sprite_action=('scan',(t*1.1)%1)
            disk.x,disk.y=h.hand()
            model.x=disk.x+math.sin(t*6)*4
            model.y=disk.y-47+math.sin(t*5)*5
            model.show=smooth(t/.49)
            model.turn=9*math.sin(t*4)
            yield 0
        layer.k.to=0
        self.end_props(disk,model)
        yield .34

    def do_droid_scan(self):
        """Drop onto the wheels, roll to the scan point and project a map."""
        h=self.hero
        side,x=self.route(226)
        yield from self.land((side*102,-70))
        yield from self.run(lambda:x,335)
        yield from self.projection('drift')
        yield from self.comeback()

    def do_servo_check(self):
        """Exercise each mechanical arm and lock the servo in place."""
        h=self.hero
        pin=self.job_prop('servo',*h.hand(),z=1.05,fixed=True,front=True)
        for n in (0,1,0,1):
            h.joints[2*n].to=104.
            h.joints[2*n+1].to=24.
            def test(prop,t):
                prop.x,prop.y=h.hand(n)
                prop.turn=30*math.sin(t*24)
            yield from self.wait_for_prop(pin,.37,test)
            h.joints[2*n].to=32.
            h.joints[2*n+1].to=90.
            self.spark(pin.x,pin.y,3,['#ffd375','#fff4d4'],85)
            yield from self.wait_for_prop(pin,.20,test)
        h.stand('cheer')
        yield .25
        self.end_props(pin)
        yield .24

    def do_rebel_dispatch(self):
        yield from self.projection()

    def do_stone_balance(self):
        """A light jump and a floating target followed by a gentle return."""
        h=self.hero
        side,x=self.route(145)
        self.release((side*62,-103))
        h.stand('drift')
        h.mode='fly'
        h.pull=9
        yield from self.fly_to(x,self.anchor()[1]+78,.85)
        stone=self.job_prop('stone',*h.spot(15,-9),z=1.1,fixed=True)
        def levitate(prop,t):
            prop.x,prop.y=h.spot(14,-12-6*math.sin(t*3))
            prop.turn=11*math.sin(t*4)
            h.aim((prop.x,prop.y))
        yield from self.wait_for_prop(stone,1.38,levitate)
        self.end_props(stone)
        yield from self.perch()

    def do_force_cargo(self):
        """Two heavy crates follow separate spring targets, then drop."""
        h=self.hero
        side,_=self.route(230)
        h.face=side
        cargo=[self.job_prop('cargo',h.x+side*d,h.y+65,z=1.13,fixed=True) for d in (102,165)]
        springs=[(Spring(a.x),Spring(a.y)) for a in cargo]
        start=self.clock
        h.stand('reach')
        while (t:=self.clock-start)<2.85:
            for n,(item,(x,y)) in enumerate(zip(cargo,springs)):
                x.to=clamp(h.x+side*(110+62*n-42*smooth(t/2)),39,self.right-39)
                y.to=h.y-40+39*math.cos(t*3+n*.9)
                x.step(self.dt,'soft',.74)
                y.step(self.dt,'soft',.74)
                item.x,item.y,item.turn=x.v,y.v,clamp(x.vel*.05,-22,22)
            h.aim((cargo[0].x,cargo[0].y))
            yield 0
        for item in cargo:
            item.fixed=False
            item.bounce=.21
            item.life=.64
        h.stand('drift')
        yield .72
        self.end_props(*cargo)
