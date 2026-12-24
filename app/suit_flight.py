"""How Iron Man flies: the body follows the path.

`Wings` measures where a scene takes him and turns that into a posture. Going up he is upright. Going sideways he is seen
from the side, stretched out along his path with his head up. Going down he sinks upright, or dives head first when he is
fast. Before he stops he throws his boots forward. `Route` is a curved way between two places, and `Pilot` steers towards
something that moves. Speed, turning and acceleration never jump: whatever starts, starts from the movement he has. Arms and legs use the angles of `armour`: 0 towards the feet, positive towards the side he faces."""
from bisect import bisect
from math import atan2, ceil, cos, degrees, exp, hypot, pi, radians, sin
from motion import clamp, lerp, smooth

# near arm, far arm (upper, lower, hand), near leg, far leg (thigh, shin, toe), and how far the head is raised
CRUISE = (-13,-19,-22), (-30,-34,-36), (-3,-13,-20), (9,-7,-15), 52     # palms and boots push
FIST = (-16,-24,-28), (124,130,132), (-6,-20,-26), (13,-16,-22), 46     # one fist ahead
DIVE = (-9,-13,-15), (-22,-25,-27), (-2,-7,-12), (4,-5,-10), 20
LEAN = (-26,-31,-33), (-5,-9,-12), (-10,-34,-30), (19,-14,-14), 9          # a short way, more a glide than a flight
BRAKE = (62,84,112), (78,96,124), (34,8,-4), (47,13,2), -4
# From the front: the arms are mirrored, only one knee is raised.
CLIMB = (13,18,20), (4,3,3), (4,2,2)
SINK = (46,64,92), (9,2,2), (27,-19,-9)
STYLES = dict(cruise=CRUISE, fist=FIST)


def mix(a, b, k):
    return tuple(lerp(x,y,k) for x,y in zip(a,b))


def shortest(angle, last):
    """The same direction, reached without going the long way round."""
    return last+(angle-last+180)%360-180


class Wings:
    """The posture for a flight, taken from the places he passes. One object belongs to one flight or one scene."""
    def __init__(self, style='cruise', scale=1.):
        self.style = style
        self.scale = scale    # a small figure looks fast at a lower speed
        self.last = None
        self.vx = self.vy = self.brake = self.dive = self.turn = self.roll = 0.
        self.turning = self.rolling = 0.  # how fast the last two change
        self.round = 0        # full turns that are behind him
        self.tight = 0.       # in a loop the body follows more closely
        self.side = 1         # where he faces, seen from the side
        self.amount = 0.      # 0 while he hovers, 1 in full flight
        self.loop = False     # head over heels: he keeps his side and follows the path all the way round
        self.diving = False   # steeply down and fast: head first. There is nothing sensible between that and upright.
        self.limbs,self.k,self.share = {},0.,{}

    def step(self, place, dt):
        if self.last is None or dt <= 0:
            self.last = place
            return
        vx,vy = ((b-a)/dt for a,b in zip(self.last,place))
        self.last = place
        before = hypot(self.vx,self.vy)
        k = 1-exp(-dt*14)
        self.vx += (vx-self.vx)*k
        self.vy += (vy-self.vy)*k
        speed = hypot(self.vx,self.vy)
        slower = clamp((before-speed)/dt/(2300*self.scale))*smooth(speed/(260*self.scale))
        self.dive += (self.diving-self.dive)*(1-exp(-dt*11))
        self.brake += (slower-self.brake)*(1-exp(-dt*11))
        self.amount += (smooth((speed/self.scale-90)/430)-self.amount)*(1-exp(-dt*13))
        across = self.vx/speed if speed else 0.
        if not self.loop and abs(across) > .2 and speed > 60*self.scale:
            self.side = 1 if across > 0 else -1
        steep = self.vy > .5*speed
        self.diving = steep and speed > (380 if self.diving else 640)*self.scale
        # Seen from the side as soon as the way leads sideways. The view turns quickly, the body follows.
        turn = (1. if self.loop or self.diving else clamp(1.7*abs(across)-.12))*self.side*smooth(speed/(330*self.scale))
        # Both follow like something with weight.
        n = max(1,ceil(dt/.008))
        h = dt/n
        lie = shortest(self.lie(),self.roll)
        self.tight += (self.loop-self.tight)*(1-exp(-dt*10))
        w = 15+17*self.tight
        for _ in range(n):
            self.turning += ((turn-self.turn)*17*17-2*17*self.turning)*h
            self.turn += self.turning*h
            self.rolling += ((lie-self.roll)*w*w-2*w*self.rolling)*h
            self.roll += self.rolling*h
        if not self.loop and abs(self.roll-360*self.round) > 200:
            self.round = round(self.roll/360)

    def lie(self):
        """The angle of the body, clockwise from upright."""
        speed = hypot(self.vx,self.vy)
        if speed < 1:
            return 0.
        way = degrees(atan2(self.vx,-self.vy))
        fast = smooth((speed/self.scale-560)/640)
        if abs(way) <= 90:
            lie = way*lerp(.62,.9,fast)
        else:
            # Down: sinking he stays upright, diving he goes head first.
            lie = .94*way if self.diving else lerp(56*sin(radians(way)),.9*way,0. if abs(way) > 120 else fast)
        lie = lie*self.amount-30*self.brake*self.turn
        return lie+(shortest(way,lie)-lie)*self.tight

    def reach(self, one, pose):
        """The arm on side `one`: from the given pose to the one it has in flight."""
        return mix(pose,tuple(shortest(v,w) for v,w in zip(self.limbs[one],pose)),self.share[one]) if one in self.limbs else pose

    def wear(self, s, limit=1., arm=0, free=1.):
        """Put the posture on a scene. `limit` leaves room for what else he does, and the arm on side `arm` stays free.
        While an arm gets busy or idle, `free` tells how much of it is."""
        k = self.k = self.amount*limit
        self.limbs = {}
        # The body may be mirrored. Limbs, head and view are given in its own frame, the roll in that of the display.
        face = s.body.face
        roll = self.roll-360*self.round
        s.roll += roll*limit*(1 if s.grows else face)
        s.turn = self.turn*limit*face
        if k < .002:
            return
        speed = hypot(self.vx,self.vy)/self.scale
        # The side he shows, not the one he is about to: in between he is seen from the front.
        depth,side = abs(self.turn),(1 if self.turn >= 0 else -1)*face
        near,far,near_leg,far_leg,up = (mix(a,b,smooth((speed-420)/420)) if isinstance(a,tuple) else lerp(a,b,smooth((speed-420)/420))
                                        for a,b in zip(LEAN,STYLES[self.style]))
        for pose,share in ((DIVE,self.dive),(BRAKE,smooth(self.brake*1.5))):
            near,far,near_leg,far_leg = (mix(a,b,share) for a,b in zip((near,far,near_leg,far_leg),pose))
            up = lerp(up,pose[4],share)
        # From the front, the pose for going up or for sinking.
        sink = smooth((self.vy/max(1.,hypot(self.vx,self.vy))+.2)/.5)
        arms,low,high = (mix(a,b,sink) for a,b in zip(CLIMB,SINK))
        profile = smooth((depth-.12)/.4)
        legs = {}
        for one in (-1,1):
            # Turned to the right, the arm on the right is the far one.
            a,l = (far,far_leg) if one == side else (near,near_leg)
            front = tuple(one*v for v in arms),tuple(one*v for v in (high if one > 0 else low))
            a,l = mix(front[0],tuple(side*v for v in a),profile),mix(front[1],tuple(side*v for v in l),profile)
            if one != arm or free < 1:
                self.limbs[one],self.share[one] = a,k*(1-free if one == arm else 1.)
            rest = s.legs[one] if s.legs else (one*7,one*2,one*3)
            legs[one] = mix(rest,l,k)
        s.legs = legs
        # The arm that leads the way ends in a fist.
        if self.style == 'fist' and k*profile > .6 and max(self.dive,self.brake) < .3 and (side != arm or free < .3):
            s.fist = side
        s.right,s.left = self.reach(1,s.right),self.reach(-1,s.left)
        s.nod = lerp(s.nod,-side*up*profile,k)
        s.yaw = lerp(s.yaw,self.turn*face,min(1.,k*1.4))
        s.thrust = max(s.thrust,clamp(.4+speed/1050,0.,1.25)*k*(1-.35*self.brake))
        # With both arms trailing the jets oppose travel. When slowing he
        # rolls his wrists under, then forward to brake. In an upright
        # descent he checks the fall with both palms facing the floor.
        brake = smooth(self.brake*1.5)
        down = sink*(1-profile)
        length = max(1.,hypot(self.vx,self.vy))
        dx = (2*brake-1)*self.vx/length
        dy = lerp(-self.vy/length,.6,brake)+4*brake*(1-brake)
        s.exhaust_direction = (dx*(1-down),lerp(dy,1.,down))
        push = smooth((speed-210)/465)*(1-self.dive)
        strength = k*max(push*.78,self.brake*1.1,down*.75)
        s.palms = {}
        for one in (-1,1):
            # Stop the jet before the fingers close on the ball or a tool.
            power = strength*(1-smooth(free/.3) if one == arm else 1.)
            if one == side and self.style == 'fist':
                power *= 1-smooth(profile/.6)
            s.palms[one] = 0. if s.fist == one else power


class Route:
    """A curve from one place to another: he leaves the ground or the notch upwards and arrives at an easy angle.
    `loop` is the radius of a loop halfway, up if positive."""
    def __init__(self, a, b, rise=None, land=None, loop=0.):
        self.loop = loop
        self.a,self.b = a,b
        dx,dy = b[0]-a[0],b[1]-a[1]
        self.far = far = hypot(dx,dy)
        lift = min(190.,far*.22)
        rise = (dx*.22,dy*.12-lift) if rise is None else rise
        land = (-dx*.26,-dy*.08-lift*.55) if land is None else land
        self.p = a,(a[0]+rise[0],a[1]+rise[1]),(b[0]+land[0],b[1]+land[1]),b
        # The places on the way with the distance to each, so that his speed does not depend on how the curve is made.
        rows = [self.curve(n/60) for n in range(61)]
        self.around = None
        if loop:
            x,y = self.curve(.55)
            q = self.curve(.551)
            dx,dy = q[0]-x,q[1]-y
            long = hypot(dx,dy) or 1.
            dx,dy = dx/long,dy/long
            side = 1 if dx > 0 else -1  # which way is up from the path
            ring = [(x+loop*(dx*sin(a)+side*dy*(1-cos(a))),y+loop*(dy*sin(a)-side*dx*(1-cos(a)))) for a in (2*pi*n/64 for n in range(65))]
            rows = [self.curve(.55*n/33) for n in range(33)]+ring+[self.curve(.55+.45*n/27) for n in range(1,28)]
            self.around = 33,33+64
        self.rows,self.miles = rows,[0.]
        for u,v in zip(rows,rows[1:]):
            self.miles.append(self.miles[-1]+hypot(v[0]-u[0],v[1]-u[1]))
        self.long = self.miles[-1]

    def seconds(self, speed=950., least=.8, most=3.):
        return clamp(.35+self.long/speed,least,most)+max(0.,self.long-2600)/2200

    @staticmethod
    def share(u):
        """How much of the way is behind him. He starts and stops gently, and takes longer to slow down."""
        u = clamp(u)**.92
        return u*u*u*(10-15*u+6*u*u)

    def at(self, u):
        d = self.share(u)*self.long
        n = min(len(self.rows)-2,max(0,bisect(self.miles,d)-1))
        # Between the points on a curve through their neighbours: straight pieces would show as small jolts.
        k = (d-self.miles[n])/((self.miles[n+1]-self.miles[n]) or 1.)
        p,q,r,s = (self.rows[clamp(n+j,0,len(self.rows)-1)] for j in (-1,0,1,2))
        return tuple(b+.5*k*(c-a+k*(2*a-5*b+4*c-e+k*(3*(b-c)+e-a))) for a,b,c,e in zip(p,q,r,s))

    def looping(self, u):
        return bool(self.around) and self.miles[self.around[0]]-8 < self.share(u)*self.long < self.miles[self.around[1]]

    def curve(self, u):
        v = 1-u
        return tuple(v*v*v*a+3*v*v*u*b+3*v*u*u*c+u*u*u*d for a,b,c,d in zip(*self.p))


class Pilot:
    """Where he is and how he moves, for ways that are not known beforehand. Even his acceleration changes gradually."""
    def __init__(self, x, y, vx=0., vy=0.):
        self.x,self.y,self.vx,self.vy = x,y,vx,vy
        self.ax = self.ay = 0.

    def step(self, goal, dt, top=900., power=3600.):
        """Towards a place that may move, slower as he gets there."""
        far = hypot(goal[0]-self.x,goal[1]-self.y)
        n = max(1,ceil(dt/.012))
        h = dt/n
        for _ in range(n):
            dx,dy = goal[0]-self.x,goal[1]-self.y
            way = hypot(dx,dy) or 1.
            want = min(top,2.9*way)
            ax,ay = (dx/way*want-self.vx)*9,(dy/way*want-self.vy)*9
            k = min(1.,power/(hypot(ax,ay) or 1.))
            soft = 1-exp(-h*20)
            self.ax += (ax*k-self.ax)*soft
            self.ay += (ay*k-self.ay)*soft
            self.vx += self.ax*h
            self.vy += self.ay*h
            self.x += self.vx*h
            self.y += self.vy*h
        return far

    def reach(self, goal, speed, left, dt):
        """One step of the softest way that is at `goal` with this speed in `left` seconds. Goal and speed may change."""
        T = max(left,dt,.001)
        new = []
        for p,v,a,q,w in ((self.x,self.vx,self.ax,goal[0],speed[0]),(self.y,self.vy,self.ay,goal[1],speed[1])):
            d = q-p
            c = (20*d-(8*w+12*v)*T-3*a*T*T)/(2*T**3)
            e = (-30*d+(14*w+16*v)*T+3*a*T*T)/(2*T**4)
            f = (12*d-6*(w+v)*T-a*T*T)/(2*T**5)
            t = min(dt,T)
            new.append((p+v*t+a*t*t/2+c*t**3+e*t**4+f*t**5,v+a*t+3*c*t*t+4*e*t**3+5*f*t**4,a+6*c*t+12*e*t*t+20*f*t**3))
        (self.x,self.vx,self.ax),(self.y,self.vy,self.ay) = new

    def put(self, x, y, dt):
        """A place that somebody else has worked out."""
        if dt > 0:
            self.vx,self.vy = (x-self.x)/dt,(y-self.y)/dt
        self.x,self.y = x,y
        self.ax = self.ay = 0.
