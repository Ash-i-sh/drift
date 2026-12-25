"""Gloop the Slime as real jelly: he sags, wobbles, drags his belly and rings down after every landing, because the body is
worked out as a soft solid (rig/jelly.py) and only then given its skin. His arms are pushed out of the jelly and go back in."""
import hashlib, inspect, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from body import *
from keep import folder
import director
from studio import ease as profile
from motion import ease
from jelly import Jelly, Nub, G
from props import Phones, Berry, Pad
GREEN, LIGHT, DEEP, INK, BLUSH, GOO = '#57cf8d', '#a6f3c4', '#2f8f5f', '#17402f', '#ff9dbb', '#6fdda0'
soft_rim(.05); S.cycles.film_transparent_glass = True; S.cycles.transmission_bounces = 4; S.cycles.max_bounces = 5
VERSION = "1"      # change it to work the physics of every row out again
BASE = np.array((.95, .95, 1.108)); FLOOR = -5.2; GRIP = V(0, 0, 8.7); SIDES = (-1, 1)
BALL = [(-6.1, .2), (-5.9, 1.8), (-5.2, 3.7), (-4., 5.3), (-2.4, 6.4), (-.6, 6.8), (1.2, 6.4), (2.8, 5.4), (4.3, 3.8), (5.6, 2.3), (6.6, 1.25), (7.4, .5)]
DROP = [(-6.5, .2), (-6.35, 1.9), (-5.8, 3.7), (-4.8, 5.3), (-3.2, 6.6), (-1.2, 7.2), (.8, 7.0), (2.6, 6.0), (4.2, 4.5), (5.6, 3.1), (7., 2.25), (8.4, 1.85), (10., 1.74), (10.6, 1.6), (11., .9)]
def dome(z): return 7.35 * math.sqrt(max(0., 1 - (z / 6.5) ** 2.2)) if z > 0 else 7.35 + .35 * math.sin(math.pi * min(1, -z / 4.4)) - (1.5 * ((-z - 4.) / 1.2) ** 2 if z < -4 else 0)
def smooth(points, soft=.55):
    """A profile without corners: the points joined by straight lines, then blurred."""
    z, w = np.array(points, float).T; f = np.linspace(z[0] - 3, z[-1] + 3, 2400); y = np.interp(f, z, w, left=0, right=0); d = f[1] - f[0]; k = np.exp(-.5 * (np.arange(-900, 901) * d / soft) ** 2); y2 = np.convolve(np.interp(f, z, w), k / k.sum(), 'same'); keep = ss(f, z[0] + .3, z[0] + 1.8) * ss(f, z[-1] - .2, z[-1] - 1.6); y = y * (1 - keep) + y2 * keep; return lambda q: float(np.interp(q, f, y))
def pile(name, width, z0, z1):
    out = []; n = int((z1 - z0) / .1)
    for i in range(n + 1): z = z0 + .2 + (z1 - z0 - .4) * i / n; w = max(.2, width(z)); out.append(((0, 0, z), (w, w * lerp(.74, 1., ease((z - 3.5) / 3.5)) if name == 'drop' else w * .74, .24)))
    return melt(name, out, voxel=.16, smooth=10, rings=40)


def material():
    T = Tree('jelly', rest=True); c = T.ramp(T.z, (-6., '#22995f'), (-1., '#4cc887'), (4.5, '#86e8b2')); c = T.mix(T.mul(T.step(T.z, 5., 8.4), .85), c, lin(GOO)); stain = attr(T, 'stain'); c = T.mix(T.mul(stain, .8), c, lin('#d8455c')); thin = attr(T, 'thin')
    T.set(Base_Color=c, Roughness=.40, Coat_Weight=T.mul(.5, T.sub(1., T.mul(.9, T.spot(0, -.2, 4.2, 1.6, 1.15, .75)))), Coat_Roughness=.13, Coat_IOR=1.4, Transmission_Weight=.36, IOR=1.3, Subsurface_Weight=.7, Subsurface_Radius=(.6, 1.6, 1.0), Subsurface_Scale=1.6); T.emit(T.mix(stain, lin('#8dffc4'), lin('#ff9a9a')), T.mul(thin, .70)); return T.mat


class Form:
    """One resting shape of him with its net: `drop` with a neck for the strand, `dome` for the floor."""
    def __init__(self, name, width, z0, z1, mat, cell, wobble):
        co, faces = pile(name, width, z0, z1); self.name = name; self.skin = k = Skin(name, (co, faces), mat); [paint(k.o, a, np.zeros(len(co))) for a in ('stain', 'thin')]; self.jelly = j = Jelly(co, k.tri, cell, wobble); self.ties = j.reach(co)
        self.nubs = {s: Nub(k, k.spot(6.85 * s, -1.2)) for s in SIDES}; cheek = Tree('blush'); cheek.set(Base_Color=lin(BLUSH), Roughness=.6, Alpha=cheek.mul(cheek.step(attr(cheek, 'edge'), 1., .35), .8))
        self.mouth = Mouth(k, 0, -1.15, INK, inside='#2a6b50', tongue='#ff9dbb', lift=.05, line=.17, coat=0); self.cheeks = [Patch(k, 3.85 * s, -.7, 1.0, .66, cheek.mat) for s in SIDES]; self.shut = [Mouth(k, 2.5 * s, 1.0, INK, lift=.06, line=.18, coat=0) for s in SIDES]
        B = Tree('bubble'); e = attr(B, 'edge'); B.set(Base_Color=lin('#eafff3'), Roughness=.2, Alpha=B.add(B.mul(B.mul(B.step(e, .55, .85), B.step(e, 1., .9)), .75), .10)); B.emit(lin('#d8ffe9'), .25)
        self.air = [Patch(k, x, z, q, q, B.mat, lift=.02) for x, z, q in ((4.5, -2.9, .62), (-4.9, -2.6, .42), (2.5, 3.4, .36), (-1.9, -3.9, .30), (5.1, .9, .26))]
        self.parts = [k.o, *[a.o for a in self.air], self.mouth.o, *[c.o for c in self.cheeks], *[m.o for m in self.shut]]
    def show(self, on):
        for o in self.parts: o.hide_render = not on


class Gloop:
    FOOT = 5.2; PPU = 10; SAMPLES = 48; LOOK = float(os.environ.get('LOOK', 10))
    WINDOW = {'rope': (0, .4, 32, 27), 'free': (0, .4, 28, 24), 'floor': (0, 1.6, 34, 19)}
    TABLE = {'hang': ('rope', 56, 15.4), 'idle': ('floor', 56, 15.), 'eat': ('rope', 40, 14.), 'music': ('rope', 24, 21.4), 'walk': ('floor', 20, 0), 'pose-cheer': ('floor', 16, 14)}
    def __init__(self):
        mat = material(); self.forms = {'drop': Form('drop', smooth(DROP), -6.5, 11., mat, 1.45, 85.), 'dome': Form('dome', dome, FLOOR, 6.5, mat, 1.5, 85.), 'ball': Form('ball', smooth(BALL, .5), -6.1, 7.4, mat, 1.5, 85.)}
        ink = glossy_eye(INK, size=.85); self.eyes = [ball(f'eye {s}', 1., ink) for s in SIDES]; self.lit = [[ball(f'spark {s} {i}', 1., spark()) for i in range(2)] for s in SIDES]
        self.phones = Phones(6.7, .4, 5.6, (0, 0, 0)); self.berry = Berry(1.05); self.pad = Pad(.86); self.nets = {}; self.table = self.moves()
        d = self.forms['drop'].jelly.rest[:, 2]; self.hold = 60 + 5200 * ss(d, 3.0, 8.0); self.fast = np.where(d > 8.6)[0]

    # ------------------------------------------------ the physics of a row, worked out once and kept
    def net(self, row):
        if row in self.nets: return self.nets[row]
        m = self.table[row]; src = inspect.getsource(m['drive']) + inspect.getsource(type(self).drives) + VERSION + repr((DROP, m.get('seconds')))
        f = os.path.join(folder('gloop'), row + '-' + hashlib.md5(src.encode()).hexdigest()[:10] + '.npy'); os.makedirs(os.path.dirname(f), exist_ok=True)
        if not os.path.exists(f):
            import time; t0 = time.time(); j = self.forms[m['form']].jelly; T_ = {**director.ROWS, **self.TABLE}; n = T_[row][1]; x, gap = j.play(self.drives(m), m.get('seconds', director.seconds(row, T_)), n if m.get('still') else m.get('frames', 2 * n), still=m.get('still', False), runin=m.get('runin', 2.5), most=m.get('most', 8)); np.save(f, x); print('SIM %s %.0fs, seam %.3f' % (row, time.time() - t0, gap), flush=True)
        self.nets[row] = np.load(f); return self.nets[row]
    def drives(self, m):
        """Turns what a move wants (where the body is led, how it leans, how it tenses) into what acts on the jelly."""
        fn = m['drive']; j = self.forms[m['form']].jelly; X = j.rest
        def led(o): s = o.get('stretch', 1.); k = 1 / math.sqrt(s); c = V(0, 0, 0); return (X - c) * V(k, k, s) @ (ry(o.get('roll', 0)) @ rz(o.get('yaw', 0))).T + V(*o.get('at', (0, 0, 0)))
        if m['form'] == 'drop':
            k = self.hold; q = .5 * np.sqrt(k); neck = ss(X[:, 2], 3., 8.5)[:, None]
            def go(t): o = fn(t); w = led(o) * (1 - neck) + X * neck; return dict(pull=(o.get('push', 0) * G, 0, -.16 * G * o.get('heavy', 1.)), muscle=o.get('muscle'), guide=(k * np.where(X[:, 2] < 3, o.get('lead', 1.), 1.), q, w), pins=(self.fast, X[self.fast]))
        elif m.get('free'):
            k = np.full(len(X), 150.); q = np.full(len(X), 6.)
            def go(t): o = fn(t); return dict(pull=(o.get('push', 0) * G, 0, o.get('lift', 0.) * G), muscle=o.get('muscle'), guide=(k * o.get('lead', 1.), q, led(o)))
        else:
            up = ss(X[:, 2], -3.5, 3.); net = j
            def go(t):      # on the floor only sideways is led, and the top more than the belly: the belly drags behind
                o = fn(t); w = led(o); w[:, 0] += o.get('top', 0.) * up; k = 90. * o.get('lead', 1.) * (1. if 'top' not in o else .12 + .88 * up) * np.ones(len(X)); return dict(pull=(o.get('push', 0) * G, 0, -.62 * G * o.get('down', 1.)), muscle=BASE * o.get('muscle', 1.), guide=(k, (.35 if 'top' in o else .12) * np.sqrt(k), np.c_[w[:, :2], net.x[:, 2]]), floor=FLOOR, slide=o.get('slide', 0.), grip=o.get('grip', 14.))
        return go
    def body(self, row, t):
        x = self.net(row); m = self.table[row]; n = len(x)
        if 'part' in m: t = m['part'][0] + t * m['part'][1]      # a move that is played once: only this part of the loop is seen
        if m.get('still'): q = clamp(t) * (n - 1); i = min(n - 2, int(q)); return x[i] + (x[i + 1] - x[i]) * (q - i)
        q = (t % 1) * n; i = int(q); return x[i % n] + (x[(i + 1) % n] - x[i % n]) * (q - i)

    # ------------------------------------------------ skin, face and arms on top of it
    def pose(self, row, t):
        m = self.table[row]; F = self.forms[m['form']]; o = {**m['face'](t)}; [f.show(f is F) for f in self.forms.values()]; self.form = F; x = self.body(row, t); co = Jelly.carry(x, F.ties); k = F.skin
        if 'gulp' in o:     # a swallow of strand on its way down the neck
            for z, big in o['gulp']: w = big * np.exp(-((k.rest[:, 2] - z) / 1.25) ** 2); a = np.exp(-((np.hypot(k.rest[:, 0], k.rest[:, 1])) / 5.) ** 2); co[:, :2] += (co[:, :2] - co[:, :2].mean(0) * 0) * (w * a)[:, None]
        if m['form'] == 'dome' and not m.get('free'): co[:, 2] = np.maximum(co[:, 2], -self.FOOT)
        c = self.middle(x, F); self.at, self.turn = c; self.co0 = co; shoulder = {}
        arms = m['arms'](t, self) if 'arms' in m else {}
        for s, (line, thick, out) in arms.items(): root = np.einsum('ijk,ij->ik', co[F.nubs[s].spot[0]], F.nubs[s].spot[1])[0]; shoulder[s] = root; co = F.nubs[s].pose(co, line, thick, out, self.turn)
        if m['form'] == 'dome' and not m.get('free'): co[:, 2] = np.maximum(co[:, 2], -self.FOOT)
        k.pose(self.co0); k.over = co; paint_(k.o, 'thin', through(normals(co, k.tri))); b = o.get('berry'); paint_(k.o, 'stain', np.zeros(len(co)) if not b or not b[3] else b[3] * np.exp(-((k.rest[:, 0] ** 2 + (k.rest[:, 2] + 2.2 + 1.2 * b[5]) ** 2) / (2.2 + 14 * b[5])) ** 1.5))
        lx, lz = o.get('look', (0, 0)); lid = o.get('lid', 0.); fx, fz = .020 * lx, .020 * lz; self.face = o
        for e, sparks, sh, s in zip(self.eyes, self.lit, F.shut, SIDES):
            up = o.get('wide', 1.); p, ax = k.frame(k.spot(2.5 * s + fx * 1.35, 1.1 + fz * 1.3), 0.); e.matrix_world = matrix(p - ax[:, 1] * -.12, ax, (.86 * (1 + .25 * lid), .5, .98 * up * max(.08, 1 - lid * .95))); e.hide_render = lid > .82
            for q, (dx, dz, r) in zip(sparks, ((-.26, .36, .23), (.24, -.34, .11))): q.matrix_world = matrix(p + ax @ V(dx, -.43, dz * (1 - lid)), ax, (r, r * .3, r * (1 - .6 * lid))); q.hide_render = lid > .5
            sh.shape(.78, o.get('shut', .5), 0., fx, fz - .1); sh.o.hide_render = lid <= .82
        w, sm, op = o.get('mouth', (1.1, .62, 0.)); F.mouth.shape(w, sm, op, fx * 1.7, fz * 1.5); [c_.shape(fx * 1.2, fz * 1.1, 1.) for c_ in F.cheeks]
        [q.shape(.10 * sin(t, .2 * i), .28 * sin(t, .3 * i), 1 + .08 * sin(t, .1 * i)) for i, q in enumerate(F.air)]      # they drift a little inside him
        self.props(row, t, o); hand = arms.get(1); tip = F.nubs[1].tip() if hand and hand[2] > .4 else self.on((6.9, -1.0))
        out = dict(head=(self.at[0], self.at[2], lean(self.turn)), carry=tip, shoulder=shoulder.get(1, self.on((6.4, -1.0))))
        if m['form'] == 'drop': out.update(grip=GRIP, slack=0.)
        return out
    def on(self, p): k = self.form.skin; return k.place(k.spot(*p))[0][0]
    def middle(self, x, F):
        """Where his middle is and how he leans, as hats see it."""
        X = F.jelly.rest; w = np.exp(-np.sum((X - V(0, 0, 1.)) ** 2, 1) / 30.); a = (w @ X) / w.sum(); b = (w @ x) / w.sum(); A = ((X - a) * w[:, None]).T @ (x - b); u, s, v = np.linalg.svd(A); d = np.diag([1, 1, np.sign(np.linalg.det(u @ v))]); turn = (u @ d @ v).T; return b - turn @ a, turn
    def props(self, row, t, o):
        for p in (self.phones, self.berry, self.pad): p.hide()
        if row == 'music': self.phones.o.hide_render = False; r = self.form.skin; a, b = (r.place(r.spot(6.8 * s, .6))[0][0] for s in (-1, 1)); w = np.linalg.norm(b - a) / 2 / 6.7; self.phones.o.matrix_world = matrix((a + b) / 2 * V(1, 0, 1) + self.turn @ V(0, -.6, -.2), self.turn, (w * 1.0, 1., 1 / w ** .5))
        if row == 'work': self.pad.pose(self.at + self.turn @ V(0, -7.4, -4.0), self.turn @ rx(18))
        b = o.get('berry')
        if b and b[4] > .03: self.berry.pose(V(*b[:3]), ry(8), b[4])
    def push(self): self.form.skin.push()

    # ------------------------------------------------ the moves: `drive` is what he wants, `face` what he shows, `arms` what grows out
    def moves(self):
        look = lambda t: curve([(.05, -26), (.32, -24), (.52, 24), (.84, 22)], t)
        def arm(s, *pts, thick=1.1, out=1.): return {s: ([V(*p) for p in pts], thick, out)}
        pulse = lambda t, at_, w: math.exp(-(((t - at_ + .5) % 1 - .5) / w) ** 2)
        def tense(a): return np.array(((1 + a) ** -.5, (1 + a) ** -.5, 1 + a))       # longer or shorter, same volume
        M = {}
        def add(row, form, drive, face, arms=None, **k): M[row] = {'form': form, 'drive': drive, 'face': face, **({'arms': arms} if arms else {}), **k}

        # on the strand
        add('hang', 'drop', lambda t: dict(at=(.35 * sin(t, .1), 0, 0), roll=2.5 * sin(t, .1), yaw=.3 * look(t), muscle=tense(.05 * sin(t, .1, 2) + .22 * pulse(t, .60, .025) - .10 * pulse(t, .66, .03))),
            lambda t: dict(look=(look(t), 3 * sin(t, .2)), lid=blink(t, .42, .93), mouth=(1.1, .62, .30 * pulse(t, .60, .03)), gulp=[(lerp(10.5, 3., clamp((t - .56) / .12)), .42 * ease((t - .54) / .03) * ease((.70 - t) / .04))]))
        add('sway', 'drop', lambda t: dict(push=.42 * (2 * t - 1), roll=-10 * (2 * t - 1), at=(1.1 * (2 * t - 1), 0, 0)), lambda t: dict(look=(-26 * (2 * t - 1), 0), mouth=(1.1, .5, .55 * max(0, abs(2 * t - 1) - .3)), wide=1 + .08 * abs(2 * t - 1)), still=True)
        add('climb', 'drop', lambda t: dict(muscle=tense(.16 * sin(t, .05) + .06 * sin(t, .3, 2)), at=(.25 * sin(t), 0, .5 * sin(t, .1)), roll=2 * sin(t)), lambda t: dict(look=(0, 30), mouth=(.85, .5, .28 + .16 * sin(t, .1)), lid=0, gulp=[(lerp(11.2, 2.2, (t + d) % 1), .46 * ease(((t + d) % 1) / .15) * ease((1 - (t + d) % 1) / .3)) for d in (0, .5)]), seconds=1.0)
        def aim_arm(t, me): a = lerp(10, 110, t); d = V(math.sin(R(a)), -.10, -math.cos(R(a))); r = me.co0[0] * 0 + me.root(1); return arm(1, r + V(1.5, -.3, -.35 + .5 * t), r + V(1.2, -.4, 0) + d * 5.7, thick=1.15)
        add('aim', 'drop', lambda t: dict(yaw=14, roll=lerp(3, -4, t), push=.02), lambda t: dict(look=(26, lerp(-26, 22, t)), mouth=(.95, .45, .16)), aim_arm, still=True)
        def wave(t, me): w = sin(t, 0, 3); r = me.root(1); return arm(1, r + V(2.4, -.4, 1.2), r + V(3.3 + .7 * sin(t, .06, 3), -.7, 4.4), r + V(3.2 + 2.0 * sin(t, .14, 3), -.8, 7.1), thick=1.1)
        add('greeting', 'drop', lambda t: dict(roll=-3 + 3 * sin(t, .1, 3), at=(.3 * sin(t, 0, 3), 0, 0), muscle=tense(.05 * sin(t, .1, 3))), lambda t: dict(look=(12, 8), lid=blink(t, .85), mouth=(1.25, .62, .75 + .2 * sin(t, .1, 3))), wave)
        def both(t, me): a = {}; u = .5 - .5 * math.cos(TAU * 2 * (t - .05)); [a.update(arm(s, me.root(s) + V(2.0 * s, -.3, 1.0), me.root(s) + V((2.8 + .3 * u) * s, -.5, 4.2 + 2.6 * u), thick=1.05)) for s in SIDES]; return a
        add('cheer', 'drop', lambda t: dict(muscle=tense(.26 * sin(t, .15, 2)), at=(0, 0, .8 * sin(t, .15, 2)), roll=5 * sin(t)), lambda t: dict(look=(0, 14), mouth=(1.35, .62, .85 + .45 * sin(t, .3, 2)), lid=0), both)
        add('worried', 'drop', lambda t: dict(muscle=tense(-.13 + .035 * math.sin(TAU * 8 * t)), at=(.22 * math.sin(TAU * 8 * t), 0, .5), yaw=9 * curve([(.04, -1), (.38, -1), (.48, 1), (.9, 1)], t)), lambda t: dict(look=(36 * curve([(.04, -1), (.38, -1), (.48, 1), (.9, 1)], t), 4), mouth=(.8, -.5, .10 + .06 * math.sin(TAU * 8 * t)), wide=1.14, lid=blink(t, .43)))
        def drum(t, me): a = {}; [a.update(arm(s, me.root(s) + V(1.6 * s, -1.6, .2), me.root(s) + V(1.8 * s, -3.0, -1.2 + 2.4 * abs(math.sin(TAU * (t + (0 if s > 0 else .25))))), thick=1.0)) for s in SIDES]; return a
        add('music', 'drop', lambda t: dict(muscle=tense(.17 * sin(t, .0, 2)), at=(.9 * sin(t), 0, .3 * sin(t, 0, 2)), roll=9 * sin(t)), lambda t: dict(look=(10 * sin(t), 0), lid=curve([(.3, 0), (.38, 1), (.62, 1), (.7, 0)], t), mouth=(1.2, .6, curve([(0, .9), (.13, .2), (.25, .8), (.38, .1), (.5, 1.), (.66, .35), (.78, .7), (.9, .1)], t))), drum)
        tap = lambda s, t: max(0, math.sin(TAU * (7 * t + (.5 if s > 0 else 0)))) * curve([(.0, 1), (.38, 1), (.44, .0), (.5, 1), (.88, 1), (.94, 0)], t)
        line = lambda t: curve([(.0, -1), (.38, 1), (.47, -1), (.86, 1), (.96, -1)], t)
        def type_(t, me): a = {}; [a.update(arm(s, me.root(s) + V(.7 * s, -2.8, -1.2), V(s * 1.5 + .5 * line(t), -8.6, -3.0 + 1.0 * tap(s, t)), thick=.95)) for s in SIDES]; return a
        add('work', 'drop', lambda t: dict(muscle=tense(.02 * sin(t, .1, 2)), roll=1.5 * line(t), at=(.2 * line(t), 0, 0)), lambda t: dict(look=(12 * line(t), -28), lid=max(.12, blink(t, .42)), mouth=(.8, .4, 0.)), type_)
        def snack(t):   # the berry goes in through the mouth and is seen melting away inside
            z = curve([(.0, -6.6), (.20, -2.5), (.30, -1.6), (.34, -1.6), (.95, -6.6)], t) if t < .5 else -6.6; y = curve([(0, -8.2), (.20, -7.4), (.31, -4.0), (.95, -8.2)], t); size = 0 if .31 < t < .94 else 1 if t < .31 else ease((t - .94) / .06); inside = ease((t - .30) / .04) * (1 - .9 * ease((t - .40) / .48)) * ease((.93 - t) / .08); return (0, y, z if t < .31 else -6.6, inside, size, ease((t - .36) / .5) if t < .93 else 0.)
        def feed(t, me): z = snack(t); up = ease(clamp(1 - abs(t - .16) / .14)) if t < .35 else 0; g = ease((.38 - t) / .07) if t < .5 else ease((t - .88) / .07); a = {}; [a.update(arm(s, me.root(s) + V(.9 * s, -2.8, -1.8), V(s * 1.5, -7.6 if t < .5 else -8.0, (z[2] if t < .28 or t > .5 else -2.5) - .4), thick=.95, out=clamp(g))) for s in SIDES]; return a
        add('eat', 'drop', lambda t: dict(muscle=tense(.12 * pulse(t, .32, .03) - .07 * pulse(t, .42, .05) + .05 * curve([(.4, 0), (.46, 1), (.8, 1), (.9, 0)], t) * math.sin(TAU * 4 * t)), roll=2 * sin(t)), lambda t: dict(look=(0, curve([(.0, -24), (.2, -10), (.32, -4), (.7, -14)], t)), lid=max(blink(t, .62), .9 * curve([(.36, 0), (.40, 1), (.56, 1), (.62, 0)], t)), mouth=(1.05, .55, curve([(.1, .1), (.2, 1.5), (.29, 1.4), (.34, .0), (.95, .0)], t) + .14 * abs(math.sin(TAU * 4 * t)) * curve([(.36, 0), (.42, 1), (.8, 1), (.88, 0)], t)), berry=snack(t)), feed)
        add('nap', 'drop', lambda t: dict(muscle=tense(.075 * sin(t, .1)), roll=7 + 1.5 * sin(t, .1), heavy=1.4), lambda t: dict(look=(0, -14), lid=1., shut=.5, mouth=(.5, .3, .14 + .14 * max(0, sin(t, .1)))))

        # in the air
        add('drag', 'ball', lambda t: dict(muscle=tense(.14 + .10 * sin(t, 0, 2)), at=(.5 * sin(t), 0, 0), roll=5 * sin(t, .1), lift=-.18), lambda t: dict(look=(14 * sin(t, .05), -10), mouth=(1., .3, .35 + .15 * sin(t, .1, 2)), wide=1.08), free=True)
        add('air', 'ball', lambda t: dict(muscle=tense(.30 + .10 * sin(t, 0, 2)), at=(.4 * sin(t), 0, 0), roll=5 * sin(t), lift=.12), lambda t: dict(look=(0, -22), mouth=(.62, -.35, .85 + .15 * sin(t, .1, 2)), wide=1.16), free=True)

        # on the floor
        add('idle', 'dome', lambda t: dict(muscle=tense(.035 * sin(t, .1, 2) + .075 * pulse(t, .52, .02) - .05 * pulse(t, .56, .02)), at=(.5 * sin(t, .1), 0, 0)), lambda t: dict(look=(curve([(.06, -26), (.34, -24), (.54, 25), (.86, 23)], t), 2), lid=blink(t, .43, .94)))
        hop = lambda t, a=.42: tense(-.24 * pulse(t, .88, .11) + a * pulse(t, .05, .06))
        add('walk', 'dome', lambda t: dict(muscle=hop(t, .44), slide=-23.92 / .62, grip=40., lead=4.4, at=(.8, 0, 0), top=1.8 * sin(t, .80)), lambda t: dict(look=(24, 2), mouth=(1.15, .6, .4 + .25 * sin(t, .1))), seconds=.62)
        # he is lifted and drawn long, let go, and from the moment he touches the floor on it is all his own softness
        add('land', 'dome', lambda t: dict(down=curve([(.42, 1), (.50, -.25), (.62, -.25), (.68, 1.6), (.90, 1.6), (.96, 1.)], t), muscle=tense(.25 * curve([(.44, 0), (.60, 1), (.74, 1), (.80, 0)], t))), lambda t: dict(look=(6, lerp(-20, 4, ease(t / .6))), lid=path([(0, 0), (.10, 1), (.34, 1), (.48, 0)], t), shut=.6, mouth=path([(0, V(.62, -.3, .8)), (.12, V(1.3, .2, .1)), (.40, V(1.2, .5, .2)), (.8, V(1.1, .62, .3))], t), wide=1.1), seconds=1.6, frames=96, runin=1., most=2, part=(73.6 / 96, .5 / 1.6))
        def up2(t, me): a = {}; u = .5 - .5 * math.cos(TAU * 2 * (t - .1)); [a.update(arm(s, me.root(s) + V(2.0 * s, -.3, 1.2), me.root(s) + V((2.7 + .3 * u) * s, -.5, 5.0 + 1.6 * u), thick=1.05)) for s in SIDES]; return a
        add('pose-cheer', 'dome', lambda t: dict(muscle=hop(2 * t % 1, .46)), lambda t: dict(look=(0, 12), mouth=(1.35, .62, .8 + .4 * sin(t, .3, 2))), up2)
        quiet = lambda t, **o: dict(muscle=tense(.035 * sin(t, .1)), **o)
        def give(t, me): r = me.root(1); return arm(1, r + V(1.7, -.7, .2), V(12.4, -3.2, -.3 + .12 * sin(t)), thick=1.15)
        add('pose-offer', 'dome', lambda t: quiet(t, at=(.4, 0, 0)), lambda t: dict(look=(24, -2), lid=blink(t, .6), mouth=(1.2, .6, .3)), give)
        def stretch(t, me): r = me.root(1); return arm(1, r + V(2.0, -.5, 1.0), V(9.9, -2.0, 4.6), V(9.9 + .15 * sin(t), -2.2, 8.4 + .2 * sin(t, .1)), thick=1.1)
        add('pose-reach', 'dome', lambda t: dict(muscle=tense(.16 + .03 * sin(t, .1)), at=(.6, 0, 0)), lambda t: dict(look=(22, 28), mouth=(1., .5, .55)), stretch)
        def push(t, me): r = me.root(1); return arm(1, r + V(1.8, -.7, .5), V(14.4 + .25 * sin(t), -2.6, 1.0), thick=1.5)
        add('pose-punch', 'dome', lambda t: quiet(t, at=(1.0 + .2 * sin(t), 0, 0), push=.10), lambda t: dict(look=(26, 0), lid=.25, mouth=(1.0, .1, .4)), push)
        add('pose-wind', 'dome', lambda t: dict(muscle=tense(.22 + .04 * sin(t, 0, 3)), at=(-.8, 0, 0), push=-.10), lambda t: dict(look=(14, 6), mouth=(.55, -.3, .75 + .08 * sin(t, 0, 3)), wide=1.2), None)
        add('pose-crouch', 'dome', lambda t: dict(muscle=tense(-.22 + .02 * sin(t, .1))), lambda t: dict(look=(12 * sin(t, .05), 14), lid=blink(t, .5), mouth=(1., .5, .1)))
        add('pose-sneak', 'dome', lambda t: dict(muscle=tense(-.16 + .10 * sin(t)), at=(.5 * sin(t, .25), 0, 0), slide=-6.), lambda t: dict(look=(28, -4), lid=.3, mouth=(.7, .45, 0.)))
        return M
    def rows(self): return self.table
    def root(self, s): t, b = self.form.nubs[s].spot; return np.einsum('ijk,ij->ik', self.co0[t], b)[0]

    def head(self, OUT):
        import json; F = self.forms['dome']; [f.show(f is F) for f in self.forms.values()]; self.form = F; self.table['still'] = {'form': 'dome', 'face': lambda t: dict(lid=self.lid), 'drive': None}; self.nets['still'] = np.array([F.jelly.rest] * 2); PPU = 24; doc = {}
        def snap(name, box): left, top = frame(*box, PPU); shoot(os.path.join(OUT, name + '.png'), 240); doc[name] = dict(left=left, top=top, ppu=PPU)
        self.lid = 0.; self.pose('still', 0); self.push(); face = [*self.eyes, *[q for l in self.lit for q in l], *F.parts[1 + len(F.air):]]; vis = {o: o.hide_render for o in bpy.data.objects if o.type == 'MESH'}
        for o in face: o.hide_render = True
        snap('jelly', (0, .65, 17, 13))
        for lid, n in ((0., 'head'), (1., 'head-shut')):
            self.lid = lid; self.pose('still', 0); self.push(); F.skin.o.is_holdout = False; F.skin.o.hide_render = True
            for q in F.air: q.o.hide_render = True
            snap(n, (0, .2, 12, 6))
        F.skin.o.hide_render = False
        for x in bpy.data.objects:
            if x.type == 'MESH' and not x.hide_render: x.is_holdout = True
        self.phones.o.hide_render = False; self.phones.o.is_holdout = False; self.phones.o.matrix_world = matrix((0, -.4, .4), one, (1.1, 1., 1.22)); snap('headphones', (0, 1.5, 21, 18)); json.dump(doc, open(os.path.join(OUT, 'heads.json'), 'w'))


LAMP = unit(V(.50, -.42, -.76))
def through(n):
    """Where the light comes out again after it went through him: low on the side away from the window, and along the edge."""
    return np.clip(n @ LAMP, 0, 1) ** 2.2 * 1.0 + .35 * np.clip(1 + n[:, 1], 0, 1) ** 3.


def paint_(o, name, value): o.data.attributes[name].data.foreach_set('value', np.asarray(value, 'f4'))


if __name__ == '__main__':
    who = Gloop()
    if 'sim' in sys.argv: [who.net(r) for r in (sys.argv[sys.argv.index('sim') + 1:] or who.table)]
    else: director.run(who)
