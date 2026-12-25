"""A signature routine with a prop of its own: a stone that floats above the hand."""
import math


TRICKS = ('stone_balance',)

ART = {
    'stone': ('..SSSSS.. .SLLLSSS. SSLLSSDSS SSDSDDDDD .SSDDDDD. ...DDD...',
              {'S':'#7a809c','D':'#4c566c','L':'#b9c4ca'}),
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
        raised=getattr(self.hoverer,'raised',None)   # Thanos holds his open hand under it
        def levitate(prop,t):
            prop.x,prop.y=h.spot(14,-12-6*math.sin(t*3))
            if raised:h.clip_frame=raised(h.c.parts,min(1.,t/.24),t)
            prop.turn=11*math.sin(t*4)
            h.aim((prop.x,prop.y))
        yield from self.wait_for_prop(stone,1.38,levitate)
        h.clip_frame=None
        self.end_props(stone)
        yield from self.perch()
