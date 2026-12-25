"""Fern the Sprout as a living bud: one downy green skin from the seed leaves on top over the stalks of her leaf hands to the
tip of her root foot. Her blades are thin sheets with veins the light shines through. Whatever moves starts in the bud and
runs out into the leaves, because every leaf, sepal and rootlet hangs on springs (rig/flora.py)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from flora import *
import director
from props import Phones, Pad
from studio import ease as profile
from motion import ease
GREEN, LIGHT, DEEP, INK, BLUSH, LEAF = '#86d66f', '#bdf08f', '#4f9f4a', '#23401f', '#ff9dbb', '#6cc35a'
soft_rim(.26); S.cycles.film_transparent_glass = True; S.cycles.max_bounces = 7; S.cycles.transmission_bounces = 5; S.cycles.transparent_max_bounces = 40; S.cycles_curves.shape = 'RIBBONS'
SIDES = (-1, 1); MID = V(0, .2, .4); GRIP = V(-4.4, .9, 11.0); LOW = -6.6; UP = V(0, 0, 1)
ROUND = [(-4.95, .2), (-4.75, 1.5), (-4.1, 3.5), (-3., 5.2), (-1.6, 6.2), (-.2, 6.4), (1.2, 6.15), (2.6, 5.45), (3.8, 4.3), (4.7, 3.0), (5.3, 1.9), (5.8, 1.2), (6.3, .88), (6.6, .5)]
ARM = {s: (V(4.3 * s, .3, -.1), unit(V(s, 0, .12)), 6.8) for s in SIDES}; EAR = {s: (V(.3 * s, 0, 5.5), unit(V(.55 * s, 0, 1)), 2.1) for s in SIDES}; ROOT = (V(0, .2, -4.1), V(0, 0, -1.), 4.3)
MA, NA, ME, NE, MR = 7, 13, 4, 9, 9        # points of a stalk, a hand blade, the stalk and blade of a seed leaf, the root
HAND, SEED = 6.1, 4.7                      # how long the blades are


def smooth(points, soft=.5):
    z, w = np.array(points, float).T; f = np.linspace(z[0] - 3, z[-1] + 3, 2400); y = np.interp(f, z, w, left=0, right=0); d = f[1] - f[0]; k = np.exp(-.5 * (np.arange(-900, 901) * d / soft) ** 2); y2 = np.convolve(np.interp(f, z, w), k / k.sum(), 'same'); q = ss(f, z[0] + .3, z[0] + 1.6) * ss(f, z[-1] - .1, z[-1] - 1.0); y = y * (1 - q) + y2 * q; return lambda v: np.interp(v, f, y)
wide = smooth(ROUND)


def body_shape(limbs=True, arms=True):
    out = []; n = 116
    for i in range(n + 1): z = -4.75 + 11.1 * i / n; w = float(max(.2, wide(z))); out.append(((0, 0, z), (w, w * lerp(.86, 1., ease((z - 3) / 3)), .24)))
    def limb(at, way, long, r, m=80):
        for i in range(m + 1): u = i / m; q = profile(r, u); out.append((tuple(at + way * long * u), (q, q, q)))
    for s in SIDES:
        if arms: limb(*ARM[s], [(0, 1.2), (.26, 1.12), (.42, .66), (.62, .46), (1, .37)])
        limb(*EAR[s], [(0, .8), (.35, .62), (1, .36)], 40)
    if limbs: limb(*ROOT, [(0, 1.5), (.2, 1.25), (.4, .82), (.7, .52), (1, .24)])
    co, faces = kept('skin', [tuple(np.round(np.r_[tuple(c), tuple(r)], 4)) for c, r in out], lambda: melt('fern', out, voxel=.115, smooth=7, rings=30))
    # Nothing grows perfectly round: shallow ribs from the root to the neck, and a few lumps.
    r = np.hypot(co[:, 0], co[:, 1]); a = np.arctan2(co[:, 0], -co[:, 1]); near = ss(r, .8, 3.) * ss(np.abs(r - wide(co[:, 2]) * .93), 1.6, .5); out_ = np.stack([co[:, 0], co[:, 1], 0 * r], 1) / np.maximum(.1, r)[:, None]
    bump = .055 * np.cos(11 * a + .5 * np.sin(co[:, 2])) + .07 * np.sin(1.3 * co[:, 0] + 2.) * np.sin(1.1 * co[:, 2] + .6) + .05 * np.sin(2.3 * co[:, 0] - 1.7 * co[:, 2]); return co + out_ * (bump * near)[:, None], faces


def green(T, hair_=False):
    """The colour of her skin by place: light where the light falls, deep below, pale ribs from root to neck, pink cheeks, a pale root."""
    x, y, z = T.x, T.y, T.z; c = T.ramp(z, (-5., '#2f7f33'), (-2.4, '#4da345'), (.8, '#66bd52'), (4.4, '#8ad566'), (6.4, '#74c05a')); c = T.mix(T.mul(T.spot(-2.6, 2.4, 2.6, 1.8), .45), c, lin('#a6e872'))
    soft = T.tex('ShaderNodeTexNoise', .8).outputs['Fac']; c = T.mix(T.mul(T.step(soft, .42, .70), .35), c, lin('#a9dc62')); c = T.mix(T.mul(T.step(soft, .50, .28), .30), c, lin('#3f983f'))
    a = T.math('ARCTAN2', x, T.mul(y, -1.)); r = T.math('SQRT', T.add(T.sq(x), T.sq(y))); q = T.add(T.mul(a, 11 / TAU), T.mul(T.tex('ShaderNodeTexNoise', .55).outputs['Fac'], .75)); d = T.mul(T.abs(T.sub(frac(T, q), .5)), T.mul(r, TAU / 11)); belly = T.mul(T.step(r, .9, 1.8), T.step(T.abs(x), 6.6, 6.2))
    c = T.mix(T.mul(T.mul(T.step(d, .42, .03), belly), .36), c, lin('#aee57c'))
    if not hair_:
        c = T.mix(T.mul(T.mul(T.step(d, .10, .02), belly), .50), c, lin('#c4f08e')); v = T.tex('ShaderNodeTexVoronoi', 1.25, feature='DISTANCE_TO_EDGE'); c = T.mix(T.mul(T.mul(T.step(v.outputs['Distance'], .06, .0), belly), .22), c, lin('#b4e680'))
        dot = T.tex('ShaderNodeTexVoronoi', 1.7); c = T.mix(T.mul(T.mul(T.step(T.red(dot.outputs['Color']), .70, .74), T.step(dot.outputs['Distance'], .13, .05)), .45), c, lin('#c9f394'))
    c = T.mix(T.mul(T.step(T.abs(x), 7.6, 10.4), .6), c, lin('#8fcd64')); root = T.mul(T.step(z, -4.7, -6.0), T.step(r, 2.6, 1.6)); c = T.mix(root, c, T.ramp(z, (-8.4, '#cfa36c'), (-6.6, '#ecdcae'), (-5.2, '#d5e59c')))
    T.mirror(); c = T.mix(T.mul(T.mul(T.spot(4.30, -1.70, .95, .62), T.step(y, -.6, -2.)), .88), c, lin('#ff86a8')); T.x = x; return c


def skin_material():
    T = Tree('fern skin', rest=True); c = green(T); thin = attr(T, 'thin'); h = T.add(T.mul(T.tex('ShaderNodeTexVoronoi', 5.5).outputs['Distance'], .5), T.mul(T.tex('ShaderNodeTexNoise', 3.).outputs['Fac'], .8)); T.bump(h, .22, .05); face = T.spot(0, -.6, 3.9, 1.3, 1.15, .75)
    T.set(Base_Color=c, Roughness=.46, Coat_Weight=T.mul(.16, T.sub(1., face)), Coat_Roughness=.25, Sheen_Weight=.12, Sheen_Roughness=.45, Subsurface_Weight=.45, Subsurface_Radius=(.55, 1., .22), Subsurface_Scale=.85); T.emit(T.mix(T.step(T.z, -4.6, -6.), lin('#c8ff62'), lin('#ffe9ad')), T.mul(thin, .26)); return T.mat


def eye_stuff(r):
    """Dark and deep like a small animal's: a wide pupil, moss green round it that catches light at the bottom, a little white only when she looks aside."""
    T = Tree('fern eye'); k = 1 / r; q = T.math('SQRT', T.add(T.sq(T.mul(T.x, k)), T.sq(T.mul(T.z, k)))); low = T.step(T.mul(T.z, k), .25, -.72); c = T.mix(low, lin('#1d3a16'), lin('#7cc23f')); a = T.math('ARCTAN2', T.x, T.z); ray = T.step(T.math('SINE', T.add(T.mul(a, 23), T.mul(T.tex('ShaderNodeTexNoise', 5.).outputs['Fac'], 9))), -1., 1.)
    c = T.mix(T.mul(ray, .35), c, lin('#11240e')); c = T.mix(T.step(q, .66, .56), c, lin('#060b05')); c = T.mix(T.step(q, .84, .92), c, lin('#0b160a')); white = T.step(q, .945, .975); c = T.mix(white, c, lin('#f3f7e6')); T.set(Base_Color=c, Roughness=.2, Coat_Weight=1., Coat_Roughness=.015, Specular_IOR_Level=.7); T.emit(c, T.mul(T.mul(low, T.sub(1., white)), .22)); return T.mat


class Bulb(Lump):
    """The bud. It keeps its volume when it is pressed, gets fat where water collects, and its top comes after the rest."""
    def pose(self, at=None, turn=one, stretch=1., bend=(0, 0, 0), belly=0., crown=0., wave=(-9., 0.)):
        super().pose(at, turn, stretch, bend); self.fatness = belly, crown, wave; return self
    def __call__(self, co):
        p = np.asarray(co, float) - self.middle; z = p[..., 2]; b, c, (wz, wa) = self.fatness; f = (1 + b * np.exp(-((z + 2.2) / 3.) ** 2) + c * np.exp(-((z - 2.2) / 2.6) ** 2) + wa * np.exp(-((z - wz) / 1.5) ** 2)) / math.sqrt(self.stretch); w = z / 5.; q = np.stack([p[..., 0] * f, p[..., 1] * f, z * self.stretch], -1) + self.bend * (w * np.abs(w))[..., None]; return self.at + q @ self.turn.T


def hand_width(u, s): w = 1.95 * math.sin(math.pi * u ** .78) ** .92 * (1 - .22 * u) + .07 * (1 - u); return w * (1 + .05 * s) * (1 + .03 * math.sin(26 * u + s))
def bitten(u, s): return hand_width(u, s) - (.62 * math.exp(-((u - .60) / .055) ** 2) if s > 0 else 0)      # something small has had a taste of this one
def seed_width(u, s): return (1.95 * math.sin(math.pi * min(1, u * .985 + .01) ** .86) ** .72 * (1 + .10 * u) + .03) * (1 - .10 * math.exp(-((u - 1.) / .07) ** 2)) * (1 + .04 * s)
def sepal_width(u, s): return 1.28 * (1 - u) ** .62 * (1 + 1.1 * u) * (.55 + .45 * min(1, u * 4)) + .02
def petal_width(u, s): return 1.72 * u ** .62 * max(0., 1 - u ** 5) ** .5 * (1 + .05 * math.sin(9 * u + s)) + .10


REST = dict(at=(0, 0, 0), swing=0., roll=0., yaw=0., pitch=0., stretch=1., belly=0., crown=0., wave=(-9., 0.), flare=.30, shut=0., look=(0, 0), lid=0., low=.10, brow=0., mouth=(1.25, .78, 0.), eyes=1., turnto=.42, nod=.30,
    # a blade: angle of the stalk from straight down, angle of the blade, length of the stalk, how far each comes forward, how far the face looks up, curl, cup
    R=(48, 14, 3.9, 12, 8, 30, 30, 20), L=(48, 14, 3.9, 12, 8, 30, 30, 20), Rx=None, Lx=None, kR=0., kL=0., gR=0., gL=0., szR=1., szL=1.,
    # a seed leaf: angle outwards from straight up, forward, how far the face looks up, curl, cup, how far it turns to the light on the left
    r=(36, 10, 16, 26, 24, 0), l=(36, 10, 16, 26, 24, 0), szr=1., szl=1.,
    root=(0, 0, 0, 1.), thick=1., tip=None, kt=0., plant=0., foot=None, bulge=(0., 0.), dew=0., sun=0., loose=1.)


class Fern:
    FOOT = 6.6; PPU = 9; SAMPLES = 48; LOOK = float(os.environ.get('LOOK', 9))
    WINDOW = {'rope': (2., 1.2, 48, 34), 'free': (0, 0, 40, 34), 'floor': (1, 4.6, 46, 28)}
    TABLE = {'hang': ('rope', 56, 13), 'greeting': ('rope', 20, 15), 'cheer': ('rope', 20, 16), 'worried': ('rope', 28, 14), 'music': ('rope', 28, 22), 'work': ('rope', 28, 12), 'eat': ('rope', 42, 12.5), 'nap': ('rope', 24, 6), 'idle': ('floor', 40, 10), 'land': ('floor', 10, 20), 'walk': ('floor', 18, 0), 'pose-cheer': ('floor', 14, 14),
        'pose-offer': ('floor', 12, 8), 'pose-reach': ('floor', 12, 8), 'pose-punch': ('floor', 12, 10), 'pose-wind': ('floor', 12, 10), 'pose-crouch': ('floor', 12, 8), 'pose-sneak': ('floor', 12, 8), 'act-bloom': ('rope', 64, 14), 'act-drop': ('floor', 54, 15), 'act-sneeze': ('rope', 56, 16), 'act-sun': ('rope', 52, 12)}
    def __init__(self):
        movers = {'body': Bulb(MID)}; pulls = {}
        def limb(name, at, way, long, a, b, c, d):
            movers[name] = Swell(at, way, long, .5)
            def pull(p): q = p - at; s = q @ way; off = np.linalg.norm(q - s[:, None] * way, axis=1); return ss(s, a, b) * ss(off, d, c)
            pulls[name] = pull
        for s, n in zip(SIDES, 'LR'): limb('arm' + n, *ARM[s], 1.7, 3.1, 1.1, 2.0); limb('ear' + n, *EAR[s], .35, 1.3, .75, 1.15)
        limb('root', *ROOT, .8, 2.0, 1.3, 2.6); self.skin = k = Skin('fern', body_shape(), skin_material(), movers, pulls, 10); paint(k.o, 'thin', np.zeros(len(k.rest))); self.m = k.movers; print('SKIN', len(k.rest)); self.dress(k)
        hand, seed, sep = leaf('hand leaf', LEAF, '#d3f59a', '#a9dc86', '#c4f04e', HAND, 7, ink=lambda T, u, av: T.mul(T.step(u, .965, .995), .7)), leaf('seed leaf', '#5cb44e', '#c6f08c', '#a4d982', '#b6ee48', SEED, 5, .44, slant=.38), leaf('sepal', '#58a64c', '#a9dd78', '#8fcf70', '#a8e040', 4., 5, .3)
        self.hand = {s: Sheet(f'hand{s}', NA, bitten if s > 0 else hand_width, hand, 60, 29, .16, 3.5, 3 + s) for s in SIDES}; self.seed = {s: Sheet(f'seed{s}', NE, seed_width, seed, 44, 27, .07, 2., 8 + s) for s in SIDES}
        rib = plain('rib', lambda T: T.mix(attr(T, 'u'), lin('#a8dc7c'), lin('#d3f59a')), .5, sss=.2); self.rib = {s: Tube(f'rib{s}', NA, lambda u: .36 * (1 - u) ** 1.3 + .03, rib) for s in SIDES}; self.srib = {s: Tube(f'srib{s}', NE, lambda u: .35 * (1 - u) ** 1.4 + .03, rib) for s in SIDES}
        rootlet = plain('rootlet', lambda T: T.ramp(attr(T, 'u'), (0., '#e9dcae'), (.6, '#dcbd86'), (1., '#b98a56')), .6, sss=.3); r = np.random.default_rng(2); self.let = [(Tube(f'rootlet{i}', 6, lambda u, q=q: q * (1 - .8 * u), rootlet, 20), s, a, l) for i, (q, s, a, l) in enumerate(((.24, .60, -78, 2.3), (.24, .60, 78, 2.3), (.20, .72, -28, 2.0), (.20, .74, 34, 2.1), (.17, .86, -130, 1.7), (.17, .86, 140, 1.7), (.13, .45, 100, 1.1), (.13, .50, -110, 1.0)))]
        self.sep = [(Sheet(f'sepal{i}', 7, sepal_width, sep, 26, 13, .05, 1.5, 20 + i), a) for i, a in enumerate((-34, 32, 96, 158, -154, -97))]
        clear = water(); drink = water('drink', '#8ccdf8', .7, .80); self.dew = Drop('dew', clear); self.big = Drop('big drop', drink); self.bits = [Drop(f'bit{i}', drink) for i in range(4)]; self.still = [(Drop(f'still{i}', clear), k.spot(x, z), r) for i, (x, z, r) in enumerate(((-3.5, 2.7, .30), (2.9, 3.1, .20), (-4.7, 1.1, .17)))]
        self.phones = Phones(6.0, .4, 5.2, MID * V(1, 0, 0), 1.75); self.pad = Pad(1.02); self.pollen = Dust(); self.ray = sun('ray', (.75, .62, -.85), 0., 12, '#ffdc8a').data
        pet = petal('petal', '#ff8fb2', '#e2487c', '#ffd9e4'); inner = petal('inner petal', '#ffb3cb', '#f0689a', '#fff0f4'); self.petals = [(Sheet(f'petal{i}', 7, petal_width, pet if i < 6 else inner, 30, 17, .10, 2.5, 40 + i), i) for i in range(10)]; gold = plain('stamen', '#ffce3a', .5, sheen=.4); self.stamen = [ball(f'stamen{i}', 1., gold, segments=14) for i in range(15)]; self.neck = Tube('flower stalk', 5, lambda u: .42 + .30 * u ** 4, plain('stalk', '#8fd272', .5, sss=.3)); self.cache = {}; self.fn = self.moves()
    def dress(self, k):
        """Down, eyes and mouth for a skin. The down is what makes the edge soft and catches the light from behind."""
        def bare(p): x, z = np.abs(p[:, 0]), p[:, 2]; f = p[:, 1] < 0; eye = np.hypot(x - 2.35, z - .20) / 1.46; lips = np.hypot(np.maximum(0, x - .9), (z + 2.2) / 1.) / .6; return np.where(f, np.clip((np.minimum(eye, lips) - .9) / .3, 0, 1), 1.) * np.where(np.abs(p[:, 0]) > 7.6, .45, 1.) * (p[:, 2] > -7.2)
        def colour(T): return T.mix(.34, green(T, True), lin('#e2f8b4'))
        self.fur = Fur(k, colour, .30, 30000, .012, (0, .1, -.55), .25, .7, .22, bare, lambda p: np.where(np.abs(p[:, 0]) > 7.2, .6, 1.) * (1 + .5 * ss(p[:, 2], -4.6, -6.)), k=4, tip=1.1, root=.9)
        self.lash = []
        def lashed(T): q = T.n.new('ShaderNodeValue'); q.outputs[0].default_value = 0.; self.lash.append(q.outputs[0]); return T.step(T.sub(T.z, q.outputs[0]), .30, .20)
        lid = plain('lid', lambda T: T.mix(lashed(T), T.mix(T.step(T.tex('ShaderNodeTexNoise', 5.).outputs['Fac'], .3, .7), lin('#70bb4c'), lin('#8ad45e')), lin(INK)), .6, sheen=.12); self.eyes = [(Eye(f'eye{s}', 1.42, eye_stuff(1.42), lid, ((-.36, .40, .25), (.30, -.34, .11)), .06), k.spot(2.35 * s, .20), s) for s in SIDES]
        self.mouth = Mouth(k, 0, -2.05, INK, inside='#a83a54', tongue='#ff8fa9', lift=.06, line=.165, coat=0.)

    # ------------------------------------------------ from what a move wants to where everything is, for a whole loop at once
    def seconds(self, row): return director.seconds(row, {**director.ROWS, **self.TABLE})
    def work_out(self, row):
        if row in self.cache: return self.cache[row]
        kind, count, _ = {**director.ROWS, **self.TABLE}[row]; still = row in director.ENDS; n = count if still else 224; span = SPAN.get(row, 1.); T = self.seconds(row) * span; ts = [i / (n - 1) for i in range(n)] if still else [span * i / n for i in range(n)]; O = [{**REST, **self.fn[row](t)} for t in ts]; rope = kind == 'rope'; late = (lambda x, hz, d: x) if still else (lambda x, hz, d: trail(np.asarray(x, float).reshape(n, 1, -1), T, [hz], d).reshape(np.shape(x)))
        look = np.array([o['look'] for o in O], float); head = np.stack([[o['turnto'] for o in O] * look[:, 0], [o['nod'] for o in O] * look[:, 1]], 1); head = late(head, 1.5, .85); yaw = np.array([o['yaw'] for o in O]) + head[:, 0]; pitch = np.array([o['pitch'] for o in O]) + head[:, 1]; eyes = look - .45 * head     # the eyes go first, the bud follows
        A = np.zeros((n, 3)); M = np.zeros((n, 3, 3))
        for i, o in enumerate(O):
            M[i] = ry(o['roll'] + o['swing']) @ rz(yaw[i]) @ rx(-pitch[i]); A[i] = MID + V(*o['at'])
            if rope: A[i] = GRIP + ry(o['swing']) @ (A[i] - GRIP)
        top = A + np.einsum('nij,j->ni', M, V(0, 0, 5.)); lag = late(top, 3.1, .28) - top; lag *= np.minimum(1, 1.7 / np.maximum(1e-6, np.linalg.norm(lag, axis=1)))[:, None]; bend = np.einsum('nji,nj->ni', M, lag * V(1, 1, .4)); out = dict(n=n, still=still, o=O, at=A, turn=M, bend=bend, eyes=eyes); b = self.m['body']
        arms = {s: ([], [], []) for s in SIDES}; ears = {s: ([], []) for s in SIDES}; roots = []; seps = [([], []) for _ in self.sep]
        for i, o in enumerate(O):
            b.pose(A[i], M[i], o['stretch'], bend[i], o['belly'], o['crown'], o['wave']); half = ry(.55 * (o['roll'] + o['swing'])) @ rz(.8 * yaw[i]) @ rx(-.6 * pitch[i])
            for s, q in zip(SIDES, 'LR'):
                P0 = b(ARM[s][0]); way = M[i] @ ARM[s][1]; at = b(ARM[s][0] + ARM[s][1] * 2.1); X, N = self.arm(s, o[q], P0, at, way, half); x = o[q + 'x']; k = o['k' + q]
                if x is not None and k > 0: X2, N2 = self.led(P0, at, way, x); X, N = X + (X2 - X) * k, N + (N2 - N) * k
                arms[s][0].append(X); arms[s][1].append(N); arms[s][2].append(o['g' + q])
            for s, q in zip(SIDES, 'lr'): X, N = self.ear(s, o[q], b, M[i], o['sz' + q]); ears[s][0].append(X); ears[s][1].append(N)
            roots.append(self.rooted(o, b, M[i]))
            for (sh, a), (P, N) in zip(self.sep, seps): x, m = self.cup(b, a, o['flare'], M[i], o['shut']); P.append(x); N.append(m)
        def soften(X, N, hz, damp, hold=None):
            X = np.array(X); N = np.array(N) if N is not None else None
            if still: return X, N
            Y = keep(trail(X, T, hz, damp), X); Q = trail(N, T, hz[-N.shape[1]:], np.maximum(.4, damp)) if N is not None else None
            if hold is not None: g = np.array(hold)[:, None, None]; Y = Y + (X - Y) * g; Q = Q + (N - Q) * g
            return Y, Q
        L = out['loose'] = max(o['loose'] for o in O); out['arm'] = {s: soften(*arms[s][:2], np.r_[np.full(2, 30.), np.linspace(8, 4.2, MA - 2), np.linspace(3.9, 2.3, NA - 1)] * L, .30, arms[s][2]) for s in SIDES}; out['ear'] = {s: soften(*ears[s], np.r_[np.full(2, 40.), np.linspace(9, 5.5, ME - 2), np.linspace(5.0, 2.7, NE - 1)] * L, .24) for s in SIDES}
        hold = [max(o['plant'], o['kt']) for o in O]; out['root'] = soften(roots, None, np.r_[40., 30., np.linspace(8, 2.4, MR - 2)] * L, .28, None)[0] if not still else np.array(roots)
        if not still: g = np.array(hold)[:, None, None]; out['root'] = out['root'] + (np.array(roots) - out['root']) * g
        lets = [[self.rootlet(out['root'][i], O[i], *q[1:]) for i in range(n)] for q in self.let]; out['let'] = []
        for l in lets: l = np.array(l); y = l if still else keep(trail(l, T, np.linspace(20, 3.2, 6) * L, .3), l); out['let'].append(y + (l - y) * np.array([o['plant'] for o in O])[:, None, None])
        out['sep'] = [soften(P, N, np.linspace(14, 4.2, 7) * L, .3) for P, N in seps]; x = np.array([o['roll'] * .02 + .5 * o['dew'] for o in O]) + .05 * (A[:, 0] - A[:, 0].mean()); out['dew'] = late(x, 1.8, .25); self.cache[row] = out; return out
    def arm(self, s, spec, P0, at, way, m):
        a, bl, l, f, fb, tw, curl, cup = spec; ang = lambda a, f: V(s * math.sin(R(a)) * math.cos(R(f)), -math.sin(R(f)), -math.cos(R(a)) * math.cos(R(f))); p, d = m @ ang(a, f), m @ ang(bl, fb); w = at + p * l; e = unit(p * .45 + d * .75); face = V(0, -math.cos(R(tw)), math.sin(R(tw))); face = face - d * (face @ d); X = np.concatenate([P0[None], bezier(at, unit(way) * l * .42, e * l * .36, w, MA - 1)]); B, N = arc(w, d, unit(face), curl, HAND, NA - 1); return np.concatenate([X, B]), np.concatenate([unit(face)[None], N])
    def led(self, P0, at, way, x):
        """An arm that has to be somewhere: wrist, way of the blade, its face, curl, drift, and how the stalk arrives."""
        w, d, n, curl, drift, e = x; w = np.asarray(w, float); far = np.linalg.norm(w - at); X = np.concatenate([P0[None], bezier(at, unit(way) * far * .34, np.asarray(e, float) * far * .34, w, MA - 1)]); d = unit(d); n = np.asarray(n, float); n = unit(n - d * (n @ d)); B, N = arc(w, d, n, curl, HAND, NA - 1, drift, .72); return np.concatenate([X, B]), np.concatenate([n[None], N])
    def ear(self, s, spec, b, m, size):
        a, f, tw, curl, cup, lx = spec; a -= s * -lx * 16; at = b(EAR[s][0]); base = b(EAR[s][0] + EAR[s][1] * .8); d = V(s * math.sin(R(a)) * math.cos(R(f)), -math.sin(R(f)), math.cos(R(a)) * math.cos(R(f))); face = V(-.55 * lx, -math.cos(R(tw)), math.sin(R(tw))); up = m @ EAR[s][1]; d, face = m @ d, m @ face; w = base + unit(up * .5 + d) * 1.35; face = unit(face - d * (face @ d)); X = np.concatenate([at[None], bezier(base, up * .5, d * .5, w, ME - 1)]); B, N = arc(w, d, face, curl, SEED * size, NE - 1); return np.concatenate([X, B]), np.concatenate([face[None], N])
    def rooted(self, o, b, m):
        a = b(ROOT[0]); c = b(ROOT[0] + ROOT[1] * 1.); down = m @ V(0, 0, -1.); ax, ay, curl, long = o['root']; d = unit(ry(ax) @ rx(ay) @ unit(down * .5 + V(0, 0, -.5))); n = V(1, 0, 0) - d * d[0]; P, _ = arc(c, d, unit(n), -curl, 3.3 * long, MR - 2); X = np.concatenate([a[None], c[None], P])
        if o['kt'] > 0 and o['tip'] is not None: tip, e = o['tip']; Y = np.concatenate([a[None], bezier(c, down * 1.9, np.asarray(e, float) * 1.6, np.asarray(tip, float), MR - 1)]); X = X + (Y - X) * o['kt']
        if o['plant'] > 0: f = V(*o['foot']); Y = np.concatenate([a[None], bezier(c, down * .5, V(0, 0, -.5), f, MR - 1)]); X = X + (Y - X) * o['plant']
        return X
    def rootlet(self, X, o, s, a, l):
        x = s * (MR - 1); i = min(MR - 2, int(x)); p = X[i] + (X[i + 1] - X[i]) * (x - i); t = unit(X[i + 1] - X[i]); side = V(math.sin(R(a)), -math.cos(R(a)), 0); side = unit(side - t * (side @ t)); u = np.linspace(0, 1, 6)[:, None]; hung = p + (side * (.75 * u - .2 * u * u) + t * (.55 * u + .35 * u * u)) * l
        if o['plant'] <= 0: return hung
        f = V(*o['foot']); flat = unit(V(math.sin(R(a)), -.55 * math.cos(R(a)), 0)); p2 = X[int((MR - 1) * .7)]; far = f * V(1, 1, 0) + V(0, 0, LOW + .16); down = far + flat * (.35 + l * u) + V(0, 0, 1) * (.95 * (1 - u) ** 2.4 + .10 * np.sin(np.pi * u * 1.6) * (1 - u)); down[0] = p2; return hung + (down - hung) * o['plant']
    def cup(self, b, a, flare, m, shut=0.):
        u = np.linspace(0, 1, 7); z = -4.62 + (1.9 + 3.3 * shut) * u ** 1.25; w = wide(z) + .10 + .22 * shut * u; lift = flare * 3.1 * u ** 1.4; sa, ca = math.sin(R(a)), math.cos(R(a)); r = w + lift; p = np.stack([r * sa, -r * ca * .88, z - .55 * lift], 1); q = b(p); t = np.gradient(q, axis=0); o = m @ V(sa, -ca, 0); n = o - t * ((t @ o) / np.maximum(1e-9, (t * t).sum(1)))[:, None]; return q, n / np.linalg.norm(n, axis=1)[:, None]

    # ------------------------------------------------ one moment of it
    def pose(self, row, t):
        c = self.work_out(row); n = c['n']; x = clamp(t) * (n - 1) if c['still'] else (t / SPAN.get(row, 1.) % 1) * n; i = int(x) % n; j = min(n - 1, i + 1) if c['still'] else (i + 1) % n; f = x - int(x); mix = lambda r: r[i] * (1 - f) + r[j] * f; o = {**REST, **self.fn[row](t)}; self.o = o
        at, turn = mix(c['at']), mix(c['turn']); u, _, v = np.linalg.svd(turn); turn = u @ v; b = self.m['body'].pose(at, turn, o['stretch'], mix(c['bend']), o['belly'], o['crown'], o['wave']); self.at, self.turn = at, turn
        for s, q in zip(SIDES, 'LR'):
            X, N = (mix(r) for r in c['arm'][s]); self.m['arm' + q].pose(X[:MA], turn); P = X[MA - 1:]; self.hand[s].pose(P, N, o[q][7], o['sz' + q]); self.rib[s].pose(P[:] - N * .16)
            X, N = (mix(r) for r in c['ear'][s]); self.m['ear' + q].pose(X[:ME], turn); P = X[ME - 1:]; self.seed[s].pose(P, N, o[q.lower()][4], o['sz' + q.lower()]); self.srib[s].pose(P - N * .15)
        r = self.m['root']; r.bulge = o['bulge']; r.thick = o['thick']; r.pose(mix(c['root']), turn); [q[0].pose(mix(l)) for q, l in zip(self.let, c['let'])]; [sh.pose(mix(P), mix(N), 24, 1 + .5 * o['shut']) for (sh, _), (P, N) in zip(self.sep, c['sep'])]
        k = self.skin; k.pose(); self.k_thin = through(k.n); self.fur.wind = V(0, 0, -.12); e = mix(c['eyes'])
        for eye, spot, s in self.eyes: v = max(.06, o['lid']); shut = ease((v - .6) / .4); p, ax = k.frame(spot, -.80 - .24 * shut); eye.pose(p, ax @ rz(-11 * s), (18 * math.tanh(e[0] / 18), 15 * math.tanh(e[1] / 15)), v if v < .8 else .8 + .30 * (v - .8), max(o['low'], .9 * shut), o['brow'] * s, o['eyes'])
        for q in self.lash: q.default_value = .11 * ease((o['lid'] - .8) / .2)       # shut eyes are only a line, so it is a thick one
        self.mouth.shape(*o['mouth']); self.extras(row, t, o, mix(c['dew'])); g = dict(head=(at[0], at[2], lean(turn)), carry=self.hand[1].at(.62)[0], shoulder=b(ARM[1][0] + ARM[1][1] * 2.))
        if {**director.ROWS, **self.TABLE}[row][0] == 'rope': g.update(grip=GRIP, slack=o.get('slack', 2.6))
        return g
    def push(self): self.skin.push(); self.skin.o.data.attributes['thin'].data.foreach_set('value', self.k_thin.astype('f4'))

    # ------------------------------------------------ dew, the flower, water, pollen
    def extras(self, row, t, o, slide):
        for p in (self.phones, self.pad): p.hide()
        self.pollen.hide(); self.big.hide(); [b.hide() for b in self.bits]; self.ray.energy = 3.4 * o['sun']
        u = clamp(.50 + slide, .16, .99); p, n, d = self.seed[1].at(u, 0); hang = ease((u - .93) / .06); r = .62; self.dew.pose(p + n * (.40 * (1 - hang)) + V(0, -.1, -.45) * hang, r, n * (1 - hang) + UP * hang, lerp(.80, 1.22, hang)); k = self.skin
        for q, spot, z in self.still: p, n = k.place(spot, z * .35); q.pose(p[0], z, n[0], .7)
        if row == 'music': self.phones.pose(self.m['body'])
        if row == 'work': self.pad.pose(V(*PADAT) + V(.12 * sin(t), 0, .10 * sin(t, .1, 2)), ry(-5) @ rx(16))
        self.flower(o.get('flower')); drop = o.get('drop')
        if drop:
            kind = drop[0]
            if kind == 'on': _, s, u, r, flat = drop; p, n, d = self.hand[s].at(u); self.big.pose(p + n * r * flat * .90, r, n, flat)
            elif kind == 'at': _, p, r, way, long = drop; self.big.pose(V(*p), r, way, long)
            elif kind == 'over': _, u, r, flat = drop; (p, n, _), (q, m, _) = self.hand[1].at(1 - max(0., .5 - u) * 1.15), self.hand[-1].at(1 - max(0., u - .5) * 1.15); w = ease((u - .42) / .16); n = unit(n * (1 - w) + m * w); self.big.pose(p * (1 - w) + q * w + n * r * flat * .9, r, n, flat)
        for b, q in zip(self.bits, o.get('spray', ())): b.pose(V(*q[0]), q[1], q[2], q[3])
        if 'dust' in o: self.pollen.pose(*o['dust'])
    def flower(self, w):
        """w: how far it has grown (0 to 1) and a list: how far each petal is open."""
        on = w is not None and w[0] > .02
        for sh, _ in self.petals: sh.o.hide_render = not on
        for q in self.stamen: q.hide_render = True
        self.neck.o.hide_render = not on
        if not on: return
        grow, opened = w; b = self.m['body']; base = b(V(0, -.1, 6.0)); axis = self.turn @ unit(V(.10, -.50 - .42 * clamp(sum(opened) / 6), .80)); x = unit(np.cross(axis, V(0, 1, 0))); y = np.cross(x, axis); top = base + self.turn @ V(0, -.30, 1.) * (.3 + 1.9 * grow); self.neck.pose(np.array([base + (top - base) * q for q in np.linspace(0, 1, 5)]), .5 + .5 * grow); L = 4.9 * (.34 + .66 * grow)
        for sh, i in self.petals:
            ring_ = i >= 6; q = opened[i]; a = R((i * 60 + 8 if not ring_ else (i - 6) * 90 + 40)); out = x * math.cos(a) - y * math.sin(a); l = L * (.72 if ring_ else 1.) * (1 + .05 * math.sin(3 * i)); th0 = lerp(2, 40 if ring_ else 56, q); cu = lerp(4, 18 if ring_ else 34, q); u = np.linspace(0, 1, 7); th = np.radians(th0 + cu * u + 8 * q * np.sin(2.1 * i)); d = axis * np.cos(th)[:, None] + out * np.sin(th)[:, None]; P = np.concatenate([[V(0, 0, 0)], np.cumsum((d[1:] + d[:-1]) / 2 * l / 6, axis=0)]) + top + out * (.16 if ring_ else .32) * (1 - .3 * q) - axis * .1; N = axis * np.sin(th)[:, None] - out * np.cos(th)[:, None]; sh.pose(P, N, lerp(95 if not ring_ else 80, 26, clamp(q)), (.34 + .66 * grow) * (.74 if ring_ else 1.))
        full = clamp(sum(opened) / len(opened))
        for i, q in enumerate(self.stamen):
            q.hide_render = full < .25; a = i * 2.4; r = .95 * math.sqrt(i / 14); q.matrix_world = matrix(top + (x * math.cos(a) + y * math.sin(a)) * r * grow + axis * (.75 + .75 * math.sqrt(max(0, 1.2 - r * r))) * grow, one, .25 * grow)
    def rows(self): return self.fn

    # ------------------------------------------------ what she does
    def moves(self):
        import moves; return moves.moves(self)

    # ------------------------------------------------ the face for the notch
    def head(self, OUT):
        import json; self.cache.clear(); self.fn['still'] = lambda t: dict(R=(48, 14, 3.9, 12, 8, 30, 30, 20), r=(56, 14, 16, 26, 20, 0), l=(56, 14, 16, 26, 20, 0), szr=.92, szl=.92, dew=-.1, lid=self.shut, low=.10); self.TABLE = {**self.TABLE, 'still': ('floor', 4, 1)}
        for o in bpy.data.objects:
            if o.type in ('MESH', 'CURVES'): o['was'] = True
        old = [self.skin.o, self.fur.o, self.mouth.o, *[p for e, _, _ in self.eyes for p in e.all]]; arms = {a: m for a, m in self.m.items()}; k = Skin('face', body_shape(False, False), self.skin.o.data.materials[0], {a: arms[a] for a in ('body', 'earL', 'earR')}, {'ear' + q: (lambda p, s=s: ss((p - EAR[s][0]) @ EAR[s][1], .35, 1.3) * ss(np.linalg.norm((p - EAR[s][0]) - ((p - EAR[s][0]) @ EAR[s][1])[:, None] * EAR[s][1], axis=1), 1.15, .75)) for s, q in zip(SIDES, 'LR')}, 10); paint(k.o, 'thin', np.zeros(len(k.rest))); self.skin = k; self.dress(k); [q[0].hide() for q in self.still]; self.still = []; PPU = 26; Z = 1.36; MIDZ = 2.6; W, H = 15., 17.; left, top = frame(0, MIDZ, W, H, PPU)
        for lid, name in ((0., 'head'), (1., 'head-shut')):
            self.shut = lid; self.pose('still', 0); self.push()
            for o in old: o.hide_render = True
            for q in (*self.hand.values(), *self.rib.values(), *[q[0] for q in self.let], *[q[0] for q in self.sep]): q.hide()
            shoot(os.path.join(OUT, name + '.png'), 200)
        for x in bpy.data.objects:
            if x.type in ('MESH', 'CURVES') and not x.hide_render: x.is_holdout = True
        self.phones.pose(self.m['body']); left, top = frame(0, MIDZ, 18, H, PPU); shoot(os.path.join(OUT, 'headphones.png'), 96); at = lambda w: dict(left=-w / 2 / Z, top=-(MIDZ + H / 2) / Z + SHIFT, ppu=PPU * Z); json.dump({'head': at(W), 'head-shut': at(W), 'headphones': at(18)}, open(os.path.join(OUT, 'heads.json'), 'w'))


SPAN = {'land': 2.}; SHIFT = 1.85; PADAT = (2.7, -5.4, -7.2)
LAMP = unit(V(.50, -.30, -.80))
def through(n):
    """Where light that went into the bud comes out again: low on the side away from the window, and along the edge."""
    return np.clip(n @ LAMP, 0, 1) ** 2. + .30 * np.clip(1 + n[:, 1], 0, 1) ** 3.


if __name__ == '__main__': director.run(Fern())
