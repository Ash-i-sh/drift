"""Physics for the notch. Every moving part is a damped spring or a pure function of time.

The stiffness and damping pairs are the D3 Motion presets."""
import math
presets=dict(
    follow=(900,50),  # tracks the pointer, no overshoot
    settle=(280,22),  # lands on a value with one small overshoot
    soft=(260,24),    # panels and size changes
    lead=(620,36),    # front edge of a stretchy pill
    trail=(190,19),   # back edge, the lag makes the stretch
    pop=(520,16),     # icons and badges
    fade=(420,32))    # closing and small slides
def clamp(a,lo=0.,hi=1.):return max(lo,min(hi,a))
def lerp(a,b,k):return a+(b-a)*k
class Spring:
    """Keeps its velocity, so a move that is interrupted stays smooth."""
    def __init__(self,v,near=.2):self.v=self.to=float(v);self.vel=0.;self.near=near
    @property
    def moving(self):return self.v!=self.to or self.vel!=0
    def step(self,dt,kind='soft',pace=1.,bounce='Subtle'):
        k,d=presets[kind];zeta=d/(2*math.sqrt(k))
        if bounce=='None':zeta=max(1.,zeta)
        elif bounce=='Playful':zeta*=.7
        k*=pace*pace;d=2*zeta*math.sqrt(k)
        n=max(1,math.ceil(dt/.004));h=dt/n
        for _ in range(n):
            self.vel+=((self.to-self.v)*k-d*self.vel)*h
            self.v+=self.vel*h
        if abs(self.to-self.v)<self.near and abs(self.vel)<self.near*30:self.snap()
    def snap(self,v=None):
        if v is not None:self.to=float(v)
        self.v=self.to;self.vel=0.
def smooth(a):
    a=clamp(a);return a*a*(3-2*a)
def settle(p):
    """Damped spring from rest, 0 to 1 with about 12% overshoot."""
    if p<=0:return 0.
    if p>=1:return 1.
    f=lambda q:1-math.exp(-6.5*q)*(math.cos(9.86*q)+6.5/9.86*math.sin(9.86*q))
    return f(p)/f(1)
def soft(p):
    """Critically damped, for fades and slides that must not overshoot."""
    if p<=0:return 0.
    if p>=1:return 1.
    f=lambda q:1-math.exp(-7*q)*(1+7*q)
    return f(p)/f(1)
def pop(t):
    """Extra scale after a press: up, back through zero, then still."""
    return .3*math.exp(-8*t)*math.sin(19*t) if 0<t<.6 else 0.
def shake(t):
    """Sideways nudge that asks for attention."""
    return 8*math.exp(-6.5*t)*math.sin(27*t) if 0<t<.8 else 0.
def rubber(x,limit=150):
    """Pull resistance, the further you pull the less it gives."""
    return 0. if x<=0 else (1-1/(x*.55/limit+1))*limit
