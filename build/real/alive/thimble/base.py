"""Thimble the Spider as one furry body: a round velvety head with a soft back behind it and eight legs that grow out of it.
He hangs from his own thread, which runs through his two back feet and on into his back; the front legs are his hands."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from body import *
from keep import folder
import director
from props import Phones, Berry, Pad
soft_rim(.5)
BODY, LIGHT, INK, BLUSH, LEG, FOOT = '#6c58a6', '#9a84d6', '#241c3a', '#ff9dbb', '#8571c2', '#ffc46b'
MID = V(0, .4, .1); L1, L2, TOE = 5.3, 5.2, 1.5; LONG = L1 + L2 + TOE; SIDES = (-1, 1); LEGS = [(s, k) for s in SIDES for k in range(4)]
AZ = (-46, -15, 15, 50)
WAY = {(s, k): V(s * math.cos(R(AZ[k])), math.sin(R(AZ[k])), 0) for s, k in LEGS}
HIP = {(s, k): V(0, .9, -.9) + WAY[s, k] * V(3.7, 2.9, 0) for s, k in LEGS}
name = lambda s, k: f'leg{k}{"R" if s > 0 else "L"}'


def shape(legs=True):
    out = [((0, .4, .1), (5.4, 4.6, 4.3)), ((0, .9, 1.2), (4.7, 4.0, 3.3)), ((0, 3.6, .2), (2.6, 2.2, 2.4)), ((0, 6.0, .9), (4.0, 3.9, 3.6)), ((0, 9.3, .4), (1.0, 1.2, .9))]
    for q in LEGS if legs else ():
        a, w = HIP[q], WAY[q]; n = 90
        for i in range(n + 1):
            s = i / n; r = ease_([(0, .86), (.1, .74), (.4, .56), (.47, .6), (.56, .5), (.86, .42), (.95, .5), (1, .44)], s); out.append((tuple(a + w * LONG * s), (r, r, r)))
    return melt('thimble', out, voxel=.115, smooth=5, rings=24)


ease_ = globals()['ease']      # motion.ease has the last word below; studio.ease reads a profile
from studio import ease as profile
ease_ = profile
from motion import ease


def legwise(p):
    """For every point: which leg it belongs to and how far along it is, from 0 at the hip to 1 at the tip. -1 on the body."""
    best = np.full(len(p), -1.); near = np.full(len(p), 9e9)
    for q in LEGS:
        d = p - HIP[q]; s = d @ WAY[q]; off = np.linalg.norm(d - s[:, None] * WAY[q], axis=1); mine = (off < 1.25) & (s > 1.2) & (off < near); near[mine] = off[mine]; best[mine] = s[mine] / LONG
    return best


def velvet(T, a, k0=.85, k1=1.12): return T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.2).outputs['Fac'], .3, .72), lin(a, k0), lin(a, k1))
def coat(T):
    along = attr(T, 'along'); tone = attr(T, 'tone'); c = velvet(T, BODY); c = T.mix(T.mul(T.spot(-2.3, 3.0, 1.9, 1.3), .75), c, lin(LIGHT)); c = T.mix(T.mul(T.step(T.dist(.2, 4.4, -.2), 1.9, .8), .9), c, lin('#b9a6ee'))
    x = T.x; T.mirror(); c = T.mix(T.mul(T.mul(T.spot(3.75, -1.55, 1.0, .45), T.step(T.y, -.5, -1.6)), 1.), c, lin('#ff84ac', 1.1)); T.x = x
    c = T.mix(T.step(along, .02, .16), c, velvet(T, LEG)); band = T.mul(T.step(T.abs(T.sub(along, .455)), .055, .02), .45); c = T.mix(band, c, lin(INK, 1.6)); foot = T.step(along, .74, .84); c = T.mix(T.mul(T.step(tone, .5, 0.), .35), c, lin(INK, 1.4)); c = T.mix(T.mul(T.step(tone, .55, 1.), .30), c, lin('#d9ccff'))
    return T.mix(foot, c, T.mix(T.step(tone, .1, .9), lin('#f0a43c'), lin('#ffd98f', 1.1)))


def under():
    T = Tree('thimble skin', rest=True); c = coat(T); T.set(Base_Color=T.mix(.55, c, lin('#0c0816')), Roughness=.9, Sheen_Weight=.4); return T.mat


def bare(p):
    """Where the fur stops: under the eyes. Round the mouth it is only short, or the skin would show as a dark patch."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; d = np.minimum.reduce([np.hypot(x - 2.5, z) / 1.2, np.hypot(x - .95, z - 2.15) / .42]); return np.where(y > -1.5, 1., np.clip((d - .9) / .25, 0, 1))


def lips(p): x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; return ss(np.hypot(np.maximum(0, x - 1.1), (z + 2.0) / 1.15), 1.0, .5) * (y < -1.5)


class Thimble:
    FOOT = 5.8; PPU = 9; SAMPLES = 48; LOOK = float(os.environ.get('LOOK', 10))
    WINDOW = {'rope': (0, 1.0, 34, 28), 'free': (0, 0, 30, 27), 'floor': (0, 1.2, 30, 25)}
    TABLE = {'walk': ('floor', 24, 0)}
    GRIP = V(0, 3.2, 9.9)
    def __init__(self):
        S.cycles_curves.shape = 'RIBBONS'; S.cycles_curves.subdivisions = 2; co, faces = shape(); movers = {'body': Lump(MID, size=4.6), 'back': Lump((0, 6., .9), (0, 1, 0), 4.)}; pulls = {'back': lambda p: ss(p[:, 1], 2.6, 4.8) * (np.abs(p[:, 0]) < 5)}
        for q in LEGS:
            movers[name(*q)] = Limb(HIP[q], WAY[q], LONG, .62)
            def pull(p, q=q): d = p - HIP[q]; s = d @ WAY[q]; off = np.linalg.norm(d - s[:, None] * WAY[q], axis=1); return ss(s, .3, 1.9) * ss(off, 1.9, 1.1)
            pulls[name(*q)] = pull
        self.skin = k = Skin('thimble', (co, faces), under(), movers, pulls, 14); paint(k.o, 'along', legwise(co)); self.m = k.movers; print('SKIN', len(co))
        leg = lambda p: legwise(p) > .05
        def longer(p): crown = np.exp(-(((p[:, 0] - .2) / .85) ** 2 + ((p[:, 1] + .2) / 1.0) ** 2) ** 2) * (p[:, 2] > 3.); face = (p[:, 1] < -2.2) * np.exp(-(p[:, 0] / 4.) ** 2); return np.where(leg(p), .66 + .3 * (legwise(p) > .78), 1 + 1.35 * crown - .35 * face) * (1 - .72 * lips(p))
        def comb(p): l = legwise(p); out = np.tile(V(0, .25, -.30), (len(p), 1)); out[:, 0] += .10 * p[:, 0]; [out.__setitem__((l > .05) & (np.linalg.norm((p - HIP[q]) - ((p - HIP[q]) @ WAY[q])[:, None] * WAY[q], axis=1) < 1.25), WAY[q] * .55) for q in LEGS]; return out
        self.coat_of = lambda k: Fur(k, coat, .62, 120000, .032, comb, .62, .50, .16, bare, longer, marks={'along': legwise}); self.fur = self.coat_of(k)
        lid = plain('lid', lambda T: T.mix(T.step(T.z, .40, .28), T.mix(T.step(T.tex('ShaderNodeTexNoise', 7.).outputs['Fac'], .3, .7), lin('#5d4a94'), lin('#7865b4')), lin(INK)), .9, sheen=.25); white = glossy_eye(INK, iris='#fbf8ff', pupil_r=.60, ring='#cfc4ea', size=1.36); bead = glossy_eye(INK, name='bead', size=.42)
        self.eyes = [(Eye(f'eye{s}', 1.36, white, lid), V(2.5 * s, -3.22, 0.)) for s in SIDES]; self.little = [(Eye(f'bead{s}', .42, bead, lid, ((-.3, .4, .26),)), V(.95 * s, -3.42, 2.15)) for s in SIDES]
        self.mouth = Mouth(k, 0, -2.0, INK, lift=.26, line=.17); self.phones = Phones(5.5, 1.15, 5.3, V(0, .6, .1)); self.berry = Berry(1.0); self.pad = Pad(.86)
    def surface(self, x, z): p, _ = self.skin.place(self.skin.spot(x, z)); return p[0]

    # ------------------------------------------------ the pose: a dict of what the moves decide
    def place(self, o):
        b = self.m['body']; at_ = MID + np.asarray(o.get('at', (0, 0, 0)), float); turn = ry(o.get('roll', 0)) @ rz(o.get('yaw', 0)) @ rx(o.get('pitch', 0)); b.pose(at_, turn, o.get('stretch', 1.), turn.T.T @ V(*o.get('bend', (0, 0, 0)))); self.turn = turn; self.at = at_
        tail = b(V(0, 3.6, .3)); back = turn @ rx(o.get('sit', 0)) @ rz(o.get('wag', 0)); self.m['back'].pose(tail + back @ V(0, 2.4, .6), back, o.get('swell', 1.))
        self.feet = {}
        for q in LEGS:
            foot, toe, pole = o['legs'][q]; hip = b(HIP[q]); toe = unit(toe); foot = np.asarray(foot, float); ankle = foot - toe * TOE; kn, ankle = knee(hip, ankle, L1, L2, np.asarray(pole, float)); tip = ankle + toe * TOE; self.m[name(*q)].pose([hip, kn, ankle, tip], turn); self.feet[q] = tip
        self.skin.pose(); self.fur.wind = V(*o.get('wind', (0, 0, -.15)))
        look, lid, low, brow = o.get('look', (0, 0)), o.get('lid', 0.), o.get('low', .12), o.get('brow', 0.)
        for (e, c), s in zip(self.eyes, SIDES): e.pose(b(c), turn @ rz(9 * s), (look[0] - 5 * s, look[1]), max(.10, lid), low, brow * s)
        for (e, c), s in zip(self.little, SIDES): e.pose(b(c), turn @ rz(6 * s), (0, 0), lid, 0)
        self.mouth.shape(*o.get('mouth', (1.3, .85, 0.)))
        for p in (self.phones, self.berry, self.pad): p.hide()
        if o.get('phones'): self.phones.pose(b)
        return dict(head=(at_[0], at_[2], lean(turn)), carry=self.feet[1, 0], shoulder=b(HIP[1, 0]))
    def push(self): self.skin.push()
    def out(self, p):
        """A point given on the body (x right, y away, z up, from its middle) as it is turned now."""
        return self.at + self.turn @ np.asarray(p, float)

    # ------------------------------------------------ on the thread
    def base(self, t, T):
        look = curve([(.05, -26), (.32, -24), (.52, 24), (.84, 22)], t); br = sin(t, .1, 2)
        return dict(at=(0, 0, -.35 + .10 * sin(t, .05, 2)), roll=2.6 * sin(t, .1), yaw=4 + 9 * sin(t, .24), pitch=-3 + 1.6 * br, stretch=1.035 + .012 * br, swell=1 + .03 * sin(t, .2, 2), sit=-14 + 5 * sin(t, .3), wag=7 * sin(t, .35), look=(look, 2 + 3 * sin(t, .2)), lid=blink(t, .42, .93), low=.12, mouth=(1.3, .85, 0.), kick=1., curl=0.)
    def loose(self, t, q, lag=.12, kick=1., curl=0., spread=0.):
        """A leg nobody uses: it hangs out from the hip, bent at the knee, and comes after the body."""
        s, k = q; o = self.past(t - lag - .03 * k); turn = ry(o.get('roll', 0)) @ rz(.8 * o.get('yaw', 0)); c = MID + V(*o['at']); a = (0, .33, .16, .5)[k] + (.21 if s > 0 else 0)
        x, y, z = ((6.3, -5.0, -5.0), (8.5, -1.6, -4.3), (8.2, 2.6, -6.6), (6., 5., -6.5))[k]; x += spread * 2.4; z += spread * 3.
        x = lerp(x, 3.6 + .9 * k, curl); z = lerp(z, -4.6 + .5 * k, curl); off = V(s * (x + .45 * kick * sin(t, a)), y + .5 * kick * sin(t, a + .2), z + .62 * kick * sin(t, a + .1))
        foot = c + turn @ off; pole = c + turn @ V(s * (12 + 2 * k), y - 1, 9 + 2 * spread); return foot, turn @ V(-s * .55 + s * .9 * spread, 0, -1 + .5 * spread), pole
    def hold(self, q, z, off=0.):
        """A foot closed round the thread at height z, or off units away from it on its way up."""
        s, k = q; g = self.GRIP; return V(g[0] + s * (.12 + off), g[1] - .5 - .4 * off, z), V(-s * .75, .25, .55), V(s * 9.5, 5, z - 2)
    def hanging(self, row, t, fn):
        T = director.seconds(row); self.past = lambda u: {**self.base(u, T), **fn(u)}; o = self.past(t); legs = {(s, 3): self.hold((s, 3), self.GRIP[2] - (0 if s > 0 else 1.5)) for s in SIDES}
        for q in LEGS:
            if q not in legs: legs[q] = self.loose(t, q, kick=o['kick'], curl=o['curl'], spread=o.get('spread', 0.))
        own = o.pop('own', None); o['legs'] = legs; b = self.m['body']; turn = ry(o['roll']) @ rz(o['yaw']) @ rx(o['pitch']); self.turn, self.at = turn, MID + V(*o['at'])
        if own: legs.update({q: v for q, v in own(self).items()})
        a = self.place(o); a.update(grip=self.GRIP, slack=7.5); self.props(row, t, o); return a
    def props(self, row, t, o):
        if row == 'music': self.phones.pose(self.m['body'])
        if row == 'eat':
            k = 1. if t < .34 else 0. if t < .86 else min(1, (t - .86) / .1)
            if k > .04: self.berry.pose((self.feet[1, 0] + self.feet[-1, 0]) / 2 + V(0, -.5, .35), ry(8), k)
        if row == 'work': self.pad.pose(self.out((0, -7.6, -5.0)), self.turn @ rx(20))

    def rows(self):
        P = lambda *a: V(*a)
        def reach(q, foot, toe=(0, 0, 1), pole=None): return lambda me: {q: (me.out(foot), me.turn @ V(*toe), me.out(pole or (q[0] * 13, -3, 3)))}
        def many(*fs): return lambda me: {k: v for f in fs for k, v in f(me).items()}

        def hang(t):
            # Now and then he rubs his front feet together, the way spiders do.
            rub = curve([(.0, 0), (.56, 0), (.64, 1), (.82, 1), (.92, 0)], t)
            def own(me):
                out = {}
                for s in SIDES:
                    f, toe, pole = me.loose(t, (s, 0)); g = me.out((s * .55, -7.2 + .5 * s * sin(t, 0, 11), -4.9 + .5 * s * sin(t, 0, 11))); out[s, 0] = (lerp(f, g, rub), lerp(toe, V(-s * .9, -.2, .4), rub), lerp(pole, me.out((s * 13, -4, 2)), rub))
                return out
            return dict(own=own)
        def sway(t):
            s = 2 * t - 1; k = abs(s); return dict(at=(1.3 * s, 0, -.3 + .25 * k), roll=-13 * s, yaw=4 - 16 * s, pitch=-3, stretch=1.03 + .03 * k, sit=-14, wag=-16 * s, look=(24 * -s, 2), lid=0, low=.0 + .2 * (1 - k), mouth=(1.1 - .1 * k, .34 - .1 * k, .55 * max(0, k - .35)), kick=0, wind=(.55 * s, 0, -.15), trail=s,
                own=lambda me: {q: (f + V(3.4 * s, 0, .9 * k), toe + V(.8 * s, 0, 0), p) for q in LEGS if q[1] < 3 for f, toe, p in [me.loose(0, q, 0, 0)]})
        def climb(t):
            # He takes the thread in with four feet, two and two, and it goes on into his back.
            DUTY, TOP = .60, self.GRIP[2] + .5; PULL = self.PULL; w = sin(t, -.16)
            def grab(at0, top):
                u = (t - at0) % 1
                if u <= DUTY: return top - PULL * u / DUTY, 0.
                q = (u - DUTY) / (1 - DUTY); e = ease(q); return top - PULL + PULL * e + .5 * math.sin(math.pi * q), math.sin(math.pi * q)
            def own(me):
                out = {}
                for q, at0, top in (((1, 3), 0., TOP), ((-1, 3), .5, TOP), ((-1, 2), .22, TOP - 1.7), ((1, 2), .72, TOP - 1.7)): z, off = grab(at0, top); out[q] = me.hold(q, z, 1.5 * off)
                return out
            return dict(at=(.35 * w, 0, -.2 + .30 * sin(t, .1, 2)), roll=5 * w, yaw=6 + 7 * w, pitch=6 + 2 * sin(t, .2, 2), stretch=1.03 + .045 * sin(t, .12, 2), sit=-8 + 5 * sin(t, .3, 2), wag=9 * sin(t, .1), look=(4 * w, 24), low=.1, lid=0, mouth=(1.0, .30, .22 + .12 * sin(t, .1, 2)), kick=1.4, curl=.25, own=own)
        def aim(t):
            a = lerp(10, 110, t); d = V(math.sin(R(a)), -.34, -math.cos(R(a))) * 9.4
            return dict(at=(.3, 0, -.3), roll=lerp(3, -5, t), yaw=lerp(18, 26, t), pitch=lerp(-9, 7, t), look=(22, lerp(-24, 22, t)), lid=0, low=.25, mouth=(.95, .24, .12), kick=0, own=lambda me: {(1, 0): (me.m['body'].at * 0 + me.out(HIP[1, 0] - MID) + d, unit(d), me.out((9, -3, 6)))})
        def greeting(t):
            w = sin(t, 0, 3); return dict(at=(0, 0, -.3 + .22 * sin(t, .1, 3)), roll=-4 + 2.5 * sin(t, .1, 3), yaw=8, pitch=4, look=(10, 6), low=.45, lid=blink(t, .82), mouth=(1.25, .40, .75 + .2 * sin(t, .1, 3)), kick=1.2,
                own=many(reach((1, 0), (8.2 + 1.9 * w, -4.2, 6.2 - .5 * abs(w)), (.35 + .7 * w, 0, 1), (13, -3, -1)), reach((1, 1), (10.8 + 1.0 * sin(t, .12, 3), -1, 2.2), (.6 + .5 * sin(t, .12, 3), 0, 1), (12, 0, -4))))
        def cheer(t):
            up = .5 - .5 * math.cos(TAU * 2 * t); late = .5 - .5 * math.cos(TAU * 2 * (t - .06))
            return dict(at=(0, 0, -1.2 + 1.7 * up), roll=5 * sin(t, .05), yaw=4 * sin(t, .1), pitch=-2 + 9 * up, stretch=.96 + .11 * up, sit=-14 + 12 * late, look=(0, 12), low=.55, lid=0, mouth=(1.35, .42, .7 + .55 * up), kick=1.6, own=many(*(reach((s, 0), (s * (7.6 + .8 * up), -4., 2.2 + 5.2 * late), (s * .3, 0, 1), (s * 13, -2, 0)) for s in SIDES), *(reach((s, 1), (s * (10.4 + .4 * up), -1., -1. + 4.2 * late), (s * .6, 0, .8), (s * 13, 0, 0)) for s in SIDES)))
        def worried(t):
            j = math.sin(TAU * 7 * t) * (.65 + .35 * sin(t, .1)); d = curve([(.04, -1), (.38, -1), (.48, 1), (.9, 1)], t)
            return dict(at=(.10 * j, 0, .1), roll=1.4 * j, yaw=3 + 1.3 * j + 7 * d, pitch=-6, stretch=.955 + .012 * j, swell=.95, sit=-22, wag=2 * j, look=(34 * d, -2), low=0, lid=blink(t, .43), brow=16, mouth=(.80, -.34, .10 + .05 * j), kick=.15, curl=.8, own=many(*(reach((s, 0), (s * (1.5 + .08 * j), -6.6, -3.5 + .12 * j * s), (-s * .7, -.2, .6), (s * 10, -5, -1)) for s in SIDES)))
        def music(t):
            beat = abs(math.sin(TAU * t)); side = sin(t, .02); drum = lambda s: abs(math.sin(TAU * (t + (.0 if s > 0 else .25))))
            return dict(at=(.6 * side, 0, -.9 + .75 * beat), roll=8 * side, yaw=6 * side, pitch=-5 + 6 * beat, stretch=.955 + .08 * beat, sit=-14 + 8 * side, wag=12 * side, look=(10 * side, 0), low=.6, lid=curve([(.3, 0), (.38, 1), (.62, 1), (.7, 0)], t), mouth=(1.2, .36, curve([(0, .9), (.13, .2), (.25, .8), (.38, .1), (.5, 1.), (.66, .35), (.78, .7), (.9, .1)], t)), kick=1.2,
                own=many(*(reach((s, 0), (s * (7.4 + .6 * side * s), -5.2, -3.6 + 3.2 * drum(s)), (s * .3, -.2, -.6), (s * 13, -3, 6)) for s in SIDES), *(reach((s, 1), (s * 10.2, -1.6, -3.0 + 2.6 * drum(-s)), (s * .3, 0, -.6), (s * 14, 0, 7)) for s in SIDES)))
        def eat(t):
            up = curve([(.0, 0), (.2, 1), (.34, 1), (.52, 0), (.92, 0)], t); chew = max(0, curve([(.36, 0), (.42, 1), (.88, 1), (.97, 0)], t)); c = chew * math.sin(TAU * 3 * t); a = abs(c)
            return dict(at=(.12 * c, 0, -.35), pitch=-4 + 5 * up, roll=1.5 * c, yaw=3, stretch=1.03 - .035 * a, look=(0, lerp(-22, -6, up)), low=.2 + .3 * chew, lid=max(blink(t, .62), .3 * chew * (t > .66)), mouth=(lerp(1.05, .8, a) if t > .36 else 1.05, .34, curve([(.08, .1), (.2, 1.35), (.3, 1.3), (.36, 0), (.9, .0)], t) + .22 * a), kick=.4,
                own=many(*(reach((s, 0), (s * 1.0, lerp(-7.6, -5.9, up), lerp(-6.2, -2.7, up)), (-s * .7, .1, .5), (s * 12, -5, -3)) for s in SIDES)))
        def nap(t):
            b = sin(t, .1); return dict(at=(0, 0, -.75 + .16 * b), roll=9 + 1.2 * b, yaw=6, pitch=-13 + 2 * b, stretch=1.03 + .022 * b, swell=1 + .05 * b, sit=-22 + 3 * b, look=(0, -10), lid=1, low=.35, mouth=(.55, .22, .16 + .16 * max(0, b)), kick=.2, curl=.55)
        def work(t):
            line = curve([(.0, -1), (.38, 1), (.47, -1), (.86, 1), (.96, -1)], t); tap = lambda s: max(0, math.sin(TAU * (7 * t + (.5 if s > 0 else 0)))) * curve([(.0, 1), (.38, 1), (.44, .0), (.5, 1), (.88, 1), (.94, 0)], t)
            return dict(at=(0, 0, -.1 + .05 * sin(t, .1, 2)), roll=1.2 * sin(t, .1), yaw=2 + 2 * line, pitch=-10, look=(13 * line, -26), low=.2, lid=max(.18, blink(t, .42)), mouth=(.8, .22, 0), kick=.35, curl=.1,
                own=many(*(reach((s, 0), (s * 1.25 + .5 * line, -8.3, -4.9 + .9 * tap(s)), (-s * .15, -.1, -1), (s * 14, -3, -5)) for s in SIDES), *(reach((s, 1), (s * 2.5, -7.2, -5.8), (-s * .8, -.4, .2), (s * 14, 0, -6)) for s in SIDES)))
        rope = dict(hang=hang, sway=sway, climb=climb, aim=aim, greeting=greeting, cheer=cheer, worried=worried, music=music, eat=eat, nap=nap, work=work)
        self.table = {k: (lambda k, f: lambda t: self.hanging(k, t, f))(k, f) for k, f in rope.items()}
        self.table.update({'drag': lambda t: self.flying(t, .25), 'air': lambda t: self.flying(t, 1.), 'idle': self.idle, 'walk': self.walk, 'pose-cheer': self.jump, 'pose-offer': self.offer, 'pose-reach': self.reach, 'pose-punch': self.punch, 'pose-wind': self.wind, 'pose-crouch': self.crouch, 'land': self.land, 'pose-sneak': self.sneak}); return self.table
    PULL = 4.2
    def pose(self, row, t): return self.table[row](t)

    # ------------------------------------------------ off the thread
    def flying(self, t, wild):
        """Lifted by the pointer, or falling: eight legs feel for something to hold."""
        legs = {}; turn = ry(3 * wild * sin(t)) @ rz(5 * sin(t, .1))
        for s, k in LEGS:
            a = .23 * k + (.5 if s > 0 else 0); x, y = ((6.4, -6.), (9.6, -2.6), (9.9, 2.6), (7., 6.))[k]; z = lerp(-4.6, 2.6 - 1.2 * k + (2.2 if k == 0 else 0), wild); amp = lerp(1.1, 1.5, wild); foot = MID + turn @ V(s * (x + .6 * sin(t, a + .25)), y + .9 * amp * sin(t, a + .3), z + amp * sin(t, a)); legs[s, k] = (foot, V(s * .4, 0, lerp(-1, 1.1, wild) + .5 * sin(t, a + .12)), MID + turn @ V(s * 13, y, lerp(8, -3, wild)))
        return self.place(dict(legs=legs, at=(0, 0, .12 * sin(t, .1, 2)), roll=3 * wild * sin(t), yaw=5 * sin(t, .1), pitch=lerp(-4, 7, wild), stretch=lerp(1.03, 1.07, wild) + .02 * sin(t, .1, 2), sit=lerp(-12, 24, wild) + 6 * sin(t, .2), wag=8 * sin(t, .2), look=(12 * sin(t, .05), lerp(4, -16, wild)), lid=0, low=0, brow=8 * wild, mouth=(lerp(1., .75, wild), lerp(.3, .1, wild), lerp(.3, 1.25, wild) + .15 * sin(t, .1, 2)), wind=(0, 0, lerp(-.15, 1.1, wild))))
    def standing(self, t, o, lift=None, steps=None, own=None):
        """On all eight feet. The soles stay where they are; the body moves over them."""
        o = {'at': (0, 0, 0), **o}; yaw = o.get('floor', 0); f = rz(yaw); legs = {}; c = V(o.get('cx', 0), 0, 0); low = -self.FOOT + .42
        for s, k in LEGS:
            x, y = ((6.9, -6.4), (9.6, -2.6), (10.8, 2.6), (8.6, 6.8))[k]; dx, dz = (steps or (lambda s, k: (0, 0)))(s, k); up = (lift or {}).get((s, k), 0) + dz; foot = c + f @ V(s * x, y, 0) + V(dx, 0, low + up); hip = MID + V(*o['at']); legs[s, k] = (foot, unit(f @ V(s * .35, .1 * (k - 1.5), 0) + V(0, 0, -1)), hip + f @ V(s * (8.5 + k), y * .9, o.get('knees', 14.)))
        self.turn = ry(o.get('roll', 0)) @ rz(o.get('yaw', 0)) @ rx(o.get('pitch', 0)); self.at = MID + V(*o['at'])
        if own: legs.update(own(self))
        return self.place({**o, 'legs': legs})
    def idle(self, t):
        look = curve([(.06, -26), (.34, -24), (.54, 25), (.86, 23)], t); br = sin(t, .1, 2); w = sin(t, .05); tap = curve([(.56, 0), (.60, 1), (.64, 0), (.68, 1), (.72, 0)], t)
        return self.standing(t, dict(at=(.35 * w, 0, .05 + .17 * br), roll=1.8 * w, yaw=.35 * look, pitch=-1 + 1.2 * br, stretch=1 + .022 * br, swell=1 + .035 * sin(t, .2, 2), sit=3 * sin(t, .2, 2), wag=6 * sin(t, .2), look=(.75 * look, 2), lid=blink(t, .43, .94), low=.14), lift={(1, 0): .9 * tap})
    def walk(self, t):
        """Two quick rounds of steps a loop, four feet down and four in the air, turned to where he goes."""
        G = 23.92; N = 2; D = .56; stroke = G / N * D
        def step(s, k):
            u = (t * N + (0 if (k + (s > 0)) % 2 else .5) + .04 * k) % 1
            if u < D: return stroke * (.5 - u / D), 0.
            q = (u - D) / (1 - D); return stroke * (ease(q) - .5), 1.9 * math.sin(math.pi * q)
        return self.standing(t, dict(at=(.6, 0, .25 + .24 * sin(t, .05, 4)), roll=5 + 1.6 * sin(t, .1, 2), yaw=46 + 3 * sin(t, 0, 2), pitch=-3 + 2 * sin(t, .1, 4), stretch=1.01 + .035 * sin(t, .1, 4), sit=5 + 6 * sin(t, .25, 4), wag=8 * sin(t, .15, 2), look=(8, 2), low=.3, mouth=(1.1, .36, .45 + .15 * sin(t, .1, 4)), floor=40, wind=(-.55, 0, -.1), knees=13.), steps=step)
    def jump(self, t):
        up = .5 - .5 * math.cos(TAU * 2 * t); late = .5 - .5 * math.cos(TAU * 2 * (t - .07)); return self.standing(t, dict(at=(0, 0, -.9 + 2.2 * up), roll=5 * sin(t), pitch=9 * up, stretch=.93 + .13 * up, sit=14 * late, look=(0, 10), low=.55, lid=0, mouth=(1.35, .42, .7 + .5 * up)),
            own=lambda me: {**{(s, 0): (me.out((s * (7.4 + up), -4.4, 4.6 + 2.6 * late)), V(s * .3, 0, 1), me.out((s * 13, -2, -1))) for s in SIDES}, **{(s, 1): (me.out((s * 10.4, -1.4, 1.2 + 2.8 * late)), V(s * .6, 0, .8), me.out((s * 13, 0, -2))) for s in SIDES}})
    def land(self, t):
        """Eight feet touch down, the body falls on into the legs, the abdomen a little later, and it swings out."""
        def fall(t): return -math.exp(-5.2 * t) * math.sin(TAU * 1.55 * t) if t > 0 else 0.        # down first, then a little too high, then still
        y = fall(t); late = fall(t - .07); return self.standing(t, dict(at=(0, 0, .35 + 4.4 * y), pitch=7 * y, stretch=1 + .13 * y, swell=1 + .10 * -late, sit=26 * late, wag=4 * late, look=(0, lerp(-16, 4, ease(t / .5))), low=.12 + .2 * max(0, -y), lid=path([(0, 0), (.10, .75), (.30, .75), (.45, 0)], t), brow=8 * max(0, 1 - 2 * t), mouth=(1.0, lerp(.1, .3, t), .9 * math.exp(-4 * t)), wind=(0, 0, .8 * math.exp(-9 * t) - .15)))
    def quiet(self, t, **o): br = sin(t, .1); return {**dict(at=(0, 0, .15 * br), stretch=1 + .02 * br, swell=1 + .03 * sin(t, .2), sit=3 * sin(t, .2), wag=4 * sin(t, .1)), **o}
    def offer(self, t):
        p = V(8.9, -6.4, .3); return self.standing(t, self.quiet(t, yaw=17, roll=3, look=(16, -2 + 4 * sin(t, .1)), low=.4, lid=blink(t, .6), mouth=(1.2, .38, .35 + .1 * sin(t, .1))), own=lambda me: {(1, 0): (MID + p, V(.85, -.3, .25), MID + V(10, -3, 9))})
    def reach(self, t):
        w = sin(t, 0, 1); return self.standing(t, self.quiet(t, at=(.5, 0, .5 + .2 * w), yaw=16, roll=-7, pitch=10, look=(16, 24), low=.1, lid=0, mouth=(1., .32, .55 + .12 * w)), own=lambda me: {(1, 0): (MID + V(7.6 + .25 * w, -4.6, 7.9 + .3 * w), V(.25 + .25 * w, 0, 1), MID + V(13, -3, 1)), (1, 1): (MID + V(11.2, -1.5, 2.6 + .3 * sin(t, .15)), V(.8, 0, .6), MID + V(13, 0, -2))})
    def punch(self, t):
        w = sin(t, 0, 1); push = lambda me: {(s, 0): (MID + V(9.6 + .3 * w + (.0 if s > 0 else -.9), -6.4 if s > 0 else -8.2, .4 if s > 0 else -1.6), V(1, 0, .1), MID + V(5, -9, 8)) for s in SIDES}; return self.standing(t, self.quiet(t, at=(1.1 + .25 * w, 0, -.1), yaw=48, roll=9 + w, floor=30, look=(12, 2), low=.55, lid=.22, brow=-14, mouth=(1.05, .06, .45 + .15 * abs(w)), stretch=.97), own=push)
    def wind(self, t):
        """Startled: he rears up with four legs in the air, the way a spider does."""
        w = sin(t, 0, 1); j = sin(t, .1, 3); return self.standing(t, self.quiet(t, at=(-.8, 0, .7 + .15 * w), yaw=14, pitch=19 + w, roll=-8, stretch=1.05, look=(10, -12), low=0, lid=0, brow=14, mouth=(.6, -.05, .85 + .1 * j)), own=lambda me: {**{(s, 0): (MID + V(s * 6.8 + .2 * j, -5.4, 6.6 + .4 * w), V(s * .3 + .2 * j, 0, 1), MID + V(s * 13, -3, 0)) for s in SIDES}, **{(s, 1): (MID + V(s * 10.6, -2., 3.9 + .3 * sin(t, .2)), V(s * .6, 0, .9), MID + V(s * 14, 0, -2)) for s in SIDES}})
    def crouch(self, t): br = sin(t, .1); return self.standing(t, self.quiet(t, at=(0, 0, -1.25 + .1 * br), pitch=-3, stretch=.93 + .015 * br, look=(12 * sin(t, .05), 12), low=.3, lid=blink(t, .5), mouth=(1., .3, .1), knees=16))
    def sneak(self, t):
        a = [.9 * max(0, sin(t, .25 * i)) for i in range(4)]; return self.standing(t, self.quiet(t, at=(.4, 0, 1.5 + .12 * sin(t, .1, 2)), yaw=36, floor=26, pitch=-4, roll=3, stretch=1.05, look=(18, -4), low=.45, lid=.2, mouth=(.7, .28, 0)), lift={(1, 0): 1.4 * a[0], (-1, 1): 1.4 * a[1], (-1, 0): 1.4 * a[2], (1, 1): 1.4 * a[3]})

    # ------------------------------------------------ his face for the notch
    def head(self, OUT):
        # In the notch he is only his round face: the same skin and fur, made once more without legs.
        import json; self.skin.o.hide_render = self.fur.o.hide_render = True; k = Skin('face', shape(False), self.skin.o.data.materials[0], {'body': Lump(MID, size=4.6)}); paint(k.o, 'along', np.full(len(k.rest), -1.)); k.keep = k.rest[:, 1] < 4.4
        self.skin = k; self.m = {'body': k.movers['body']}; self.fur = self.coat_of(k); self.mouth = Mouth(k, 0, -2.0, INK, lift=.26, line=.17); self.mouth.shape(1.3, .85, 0.); k.pose(); k.push()
        for q in (self.phones, self.berry, self.pad): q.hide()
        PPU = 26; W, H = 15.4, 13.4; left, top = frame(0, .5, W, H, PPU)
        for lid, n in ((0., 'head'), (1., 'head-shut')):
            for (e, c), s in zip(self.eyes, SIDES): e.pose(c, rz(9 * s), (-5 * s, 2), max(.10, lid), .12)
            for (e, c), s in zip(self.little, SIDES): e.pose(c, rz(6 * s), (0, 0), lid, 0)
            shoot(os.path.join(OUT, n + '.png'), 160)
        for x in bpy.data.objects:
            if not x.hide_render: x.is_holdout = True
        self.phones.pose(Lump(MID, size=4.6)); shoot(os.path.join(OUT, 'headphones.png'), 96); json.dump(dict(left=left, top=top, ppu=PPU), open(os.path.join(OUT, 'heads.json'), 'w'))


if __name__ == '__main__': director.run(Thimble())
