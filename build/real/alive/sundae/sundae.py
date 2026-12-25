"""Sundae the Ice Cream, alive: a scoop of strawberry ice cream that jiggles on its waffle cone, melts and pulls its drips
back in. The cone is stiff, everything on top of it is soft: a column of weights on springs is worked out for every move
(physics), and the ice, the sauce, the cream, the cherry, the sprinkles and the face all ride on that one column."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from stuff import *
from motion import ease
import director
from jelly import Nub, G
from props import Phones, Pad
GRIP = V(0, 0, 17.3); SIDES = (-1, 1); N = 9; HN = np.linspace(.9, 13.3, N); FINE = np.linspace(-1., 19., 401)
S.cycles.max_bounces = 5; S.cycles.diffuse_bounces = 3; S.cycles.glossy_bounces = 3; S.cycles.transmission_bounces = 2; S.cycles.transparent_max_bounces = 6; soft_rim(float(os.environ.get('RIM', .30)))
pulse = lambda t, at_, w: math.exp(-(((t - at_ + .5) % 1 - .5) / w) ** 2)
def up(t, a, b): return ease((t - a) / (b - a))
def hump(t, a, b, c, d): return up(t, a, b) * (1 - up(t, c, d))


def cubic(v, h):
    """A soft curve through the weights of the column, still at the foot, straight on above the top."""
    v = np.asarray(v, float); d = HN[1] - HN[0]; m = np.zeros(N); m[1:-1] = (v[2:] - v[:-2]) / (2 * d); m[-1] = (v[-1] - v[-2]) / d; x = np.clip((h - HN[0]) / d, 0, N - 1); i = np.minimum(N - 2, x.astype(int)); f = x - i
    y = (2 * f ** 3 - 3 * f ** 2 + 1) * v[i] + (f ** 3 - 2 * f ** 2 + f) * d * m[i] + (3 * f ** 2 - 2 * f ** 3) * v[i + 1] + (f ** 3 - f ** 2) * d * m[i + 1]; return y + np.maximum(0, h - HN[-1]) * m[-1]


class Field:
    """How the soft column stands now: for every height its middle, its turn, its lean and how wide it is."""
    def __init__(self, o, sink=0., fat=1.):
        h = FINE; X, Y, Z, T = (cubic(v, h) for v in o); g = np.gradient; dz = np.clip(g(h + Z, h), .5, 2.); w = ss(h, .9, 2.8); k = 1 + (fat * (1 + .015 * sink) / np.sqrt(dz) - 1) * w
        if sink > .01: Z = Z - sink * (1 - np.exp(-np.maximum(0, h - .9) / (1.1 * sink)))
        t = np.stack([.8 * g(X, h), .8 * g(Y, h), np.ones_like(h)], 1); t /= np.linalg.norm(t, axis=1)[:, None]; e1 = V(1, 0, 0) - t * t[:, :1]; e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 = np.cross(t, e1); c, s = np.cos(np.radians(T)) * k, np.sin(np.radians(T)) * k; self.tab = np.c_[X, Y, h + Z, e1 * c[:, None] + e2 * s[:, None], e2 * c[:, None] - e1 * s[:, None]]
    def at(self, h): x = np.clip((np.asarray(h, float) - FINE[0]) / (FINE[1] - FINE[0]), 0, len(FINE) - 1.001); i = x.astype(int); return i, (x - i)[..., None]
    def __call__(self, p, know=None): i, f = know or self.at(p[..., 2]); r = self.tab[i] * (1 - f) + self.tab[i + 1] * f; r[..., 2] += np.minimum(0, p[..., 2] - FINE[0]); return r[..., :3] + r[..., 3:6] * p[..., :1] + r[..., 6:] * p[..., 1:2]


class Hand(Nub):
    """An arm of ice pulled out of the scoop: thick where it grows, thin at the wrist, a mitten with a round thumb at its end.
    It is drawn out, so it has grooves along it, lumps and torn bits, wet underneath, dry and pale on top."""
    def pose(self, co, line, thick=.85, out=1., turn=np.eye(3), hand=1.5, thumb=1.):
        self.tex = None
        if out < .02: self.end = None; return co
        t, b = self.spot; root = np.einsum('ijk,ij->ik', co[t], b)[0]; line = np.array([root] + [root + (np.asarray(p, float) - root) * out for p in line]); l = self.limb.pose(line, turn); L = l.now; r = min(thick * (.55 + .45 * out), L * .7); rh = min(r * lerp(1., hand, out), L * .6); h1 = 1 - .40 * rh / self.wide * 1.2; h = self.h
        cap = np.clip((1 - h) / (1 - h1), 0, 1) * np.pi / 2; side = np.clip(h / h1, 0, 1); top = h > h1; far = np.where(top, L - rh + rh * np.cos(cap), (L - rh) * side ** 1.2); wrist = r * (1.14 - .20 * out * ss(far, .15 * L, max(.4 * L, L - 2.4 * rh))); shaft = wrist + (rh - wrist) * ss(far, L - 3.1 * rh, L - 1.15 * rh); wide = np.where(top, rh * np.sin(cap), shaft + np.maximum(0, self.wide * 1.02 - r) * (1 - side) ** 2.8)
        c, _, u, v = l.along(far / L * l.length); up_ = np.arctan2(self.b, self.a); best = math.atan2(v[len(v) // 2] @ V(0, -.35, 1), u[len(u) // 2] @ V(0, -.35, 1)); d = (up_ - best + math.pi) % TAU - math.pi; knob = min(1., thumb) * out * np.sqrt(np.maximum(0, 1 - (d / (.80 * (.6 + .4 * thumb))) ** 2 - ((far - (L - 1.95 * rh)) / (.62 * rh)) ** 2)) ** 1.25; wide = wide + .66 * rh * knob      # a round stub, like the rest of her
        ring = np.stack([np.cos(up_), np.sin(up_)], 1); q = np.column_stack([ring, far]) + 9 * self.c[0]; live = min(1, out) * np.minimum(1, h * 4); groove = noise(q * (2.3, 2.3, .34), 71); lump = noise(q * (1.1, 1.1, .62), 72); torn = noise(q * (3.6, 3.6, 1.15), 73); fade = np.where(top, np.sin(cap), 1.) ** .7      # nothing scooped is ever smooth
        rough = (.085 * groove + .11 * lump + .05 * torn) * fade; wide = wide * (1 + live * rough)
        p = c + u * (self.a * wide)[:, None] + v * (self.b * wide)[:, None] + l.t[-1] * (.34 * rh * knob)[:, None]; inn = np.minimum(0, (co[self.i] - root) @ l.t[0]); p += l.t[0] * (inn * (1 - side))[:, None]; w = ss(h, 0, .2) * ss(np.array(out), 0, .3); self.tex = self.i, w[:, None], self.c + np.column_stack([ring * np.maximum(.35, wide)[:, None] * .95, far])
        n = u * self.a[:, None] + v * self.b[:, None]; under = ss(-n[:, 2], .0, .8); q = groove * .6 + torn * .55 + lump * .25; self.look = dict(cav=np.clip(-q * 1.5 - .20, 0, .8), high=np.clip(q * 1.3 - .05, 0, 1) * (1 - .6 * under), wet=np.clip(.12 + .62 * under + .3 * ss(lump, .2, .6), 0, 1))
        new = co.copy(); new[self.i] += (p - co[self.i]) * w[:, None]; self.end = l.along(np.array([l.length * max(0, 1 - rh * .9 / L)]))[0][0]; return new
    def palm(self): return self.end


class Sundae:
    FOOT = 9.; PPU = 10; SAMPLES = 40; LOOK = float(os.environ.get('LOOK', 10))
    WINDOW = {'pose-reach': (1, 3.5, 30, 27.6), 'rope': (0, 4.2, 28, 29), 'free': (0, 4.0, 26, 28), 'floor': (1, 3.0, 30, 26.6), 'land': (0, 4.0, 26, 28.6), 'walk': (0, 5.2, 27, 31.2), 'pose-cheer': (0, 5.0, 26, 30.8), 'act-drip': (0, 2.4, 26, 33), 'act-sprinkles': (1.5, 6.4, 30, 34), 'act-cherry': (0, 8.4, 26, 40), 'worried': (0, 2.0, 24, 33.4), 'close': (0, 5.2, 17, 20)}
    from moves import TABLE
    def __init__(self):
        r = np.random.default_rng(4); ice, self.turn = ice_material(); self.scoop = o = Scoop(); self.skin = k = Skin('ice', (o.rest, o.faces), ice); self.flat = {}; T0 = time.time()
        for a, v in (('cav', o.cav), ('high', o.high), ('wet', o.wet), ('frost', 0), ('blush', 0), ('run', o.run)): paint(k.o, a, np.broadcast_to(v, len(o.rest)))
        self.sauce = Sauce(o); sauce = sauce_material(*(('#3a1712', '#6b2f22') if os.environ.get('CHOC') else ())); self.sauce_o = mesh('sauce', self.sauce.rest, self.sauce.faces, sauce); paint(self.sauce_o, 'rest', self.sauce.rest, 'FLOAT_VECTOR'); paint(self.sauce_o, 'thin', np.r_[np.repeat(ss(self.sauce.q, .80, 1.), self.sauce.NT), np.ones(self.sauce.NT)] * .8)
        self.cream, f = cream(); self.cream_o = mesh('cream', self.cream, f, cream_material()); paint(self.cream_o, 'rest', self.cream, 'FLOAT_VECTOR'); paint(self.cream_o, 'frost', np.zeros(len(self.cream)))
        self.cherry_o = mesh('cherry', *cherry(), cherry_material()); stem = Tree('stem', rest=False); stem.set(Base_Color=stem.ramp(stem.z, (.6, '#8a9a3a'), (2.4, '#6b8f3a'), (3.2, '#6a4a26')), Roughness=.42, Coat_Weight=.3, Subsurface_Weight=.1); p, f = sweep(stem_line(0), STEM_R, m=16); self.stem_o = mesh('stem', p, f, stem.mat)
        self.cone, f, tone = waffle(); w = waffle_material(); self.cone_o = mesh('cone', self.cone, f, w); paint(self.cone_o, 'rest', self.cone, 'FLOAT_VECTOR'); [paint(self.cone_o, a, v) for a, v in tone.items()]; paint(self.cone_o, 'frost', np.zeros(len(self.cone))); p, f = crumbs(); self.crumbs_o = mesh('crumbs', p, f, plain('crumb', '#c98a45', .8)); self.stiff = [self.cone_o, self.crumbs_o]
        # face
        x, z = np.meshgrid(np.linspace(-6, 6, 61), np.linspace(.9, 9.2, 43)); y = np.array([[(k.tree.ray_cast((a, -60., b), (0, 1., 0))[0] or (0, -.5, 0))[1] for a, b in zip(q, w_)] for q, w_ in zip(x, z)]); g = np.exp(-.5 * (np.arange(-6, 7) / 2.6) ** 2); g /= g.sum(); y = np.apply_along_axis(lambda a: np.convolve(np.pad(a, 6, 'edge'), g, 'valid'), 1, y); self.front_y = np.apply_along_axis(lambda a: np.convolve(np.pad(a, 6, 'edge'), g, 'valid'), 0, y)
        self.eyes = []; em, (lm, self.lid_cold) = eye_material_(), lid_material()
        for s in SIDES:
            e = ball(f'eye {s}', 1., em); lids = [ball(f'lid {s} {n}', 1.09, lm, True, 40) for n in 'ab']; lit = [ball(f'spark {s} {i}', 1., spark(), segments=20) for i in range(2)]; self.eyes.append((s, e, lids, lit))
            for l in lids: m = l.modifiers.new('thick', 'SOLIDIFY'); m.thickness = .07; m.offset = 1
        self.mouth = Mouth(k, 0, 2.2, INK, inside='#8c2440', tongue='#ff7f9c', lift=.06, line=.17, coat=.2); self.shut = {s: Mouth(k, 3.02 * s, 3.95, INK, lift=.05, line=.18, coat=.2) for s in SIDES}; self.hands = {s: Hand(k, k.spot(5.55 * s, 3.05), 2.15) for s in SIDES}; self.tongue_m = drop_material('tongue', '#e9476f'); n, m = 22, 18; self.tongue_o = mesh('tongue', np.zeros((n * m, 3)), grid(n, m)[:, ::-1], self.tongue_m); self.tongue_n = n, m
        # sprinkles: some on the ice, some on the sauce, a few on the cream
        tree = BVHTree.FromPolygons(np.r_[self.sauce.rest, o.rest].tolist(), np.r_[self.sauce.faces, o.faces + len(self.sauce.rest)].tolist()); self.rods = []
        while len(self.rods) < 54:
            a, z = r.uniform(-1.9, 1.9), r.uniform(4.2, 9.1); d = V(math.sin(a), -math.cos(a), 0); q, n_, *_ = tree.ray_cast(Vector(d * 20 + V(0, 0, z)), Vector(-d)); q = np.array(q) if q else None
            if q is None or abs(q[0]) < 4.4 and z < 5.4 or any(np.linalg.norm(q - b[0]) < .95 for b in self.rods) or z > 8.2 and np.hypot(q[0], q[1]) < 2.6: continue
            n_ = np.array(n_); way = np.cross(n_, unit(r.normal(size=3))); self.rods.append((q + n_ * .07, unit(way), n_, len(self.rods) % len(SPRINKLE)))
        self.rod_at = np.array([a[0] for a in self.rods]); self.rod_way = np.array([a[1] for a in self.rods]); p, f = rod(); self.rod = p; self.rods_o = mesh('sprinkles', np.tile(p, (len(self.rods), 1)), np.concatenate([f + len(p) * i for i in range(len(self.rods))])); [self.rods_o.data.materials.append(plain(f'sprinkle {i}', c, .35, .4, sss=.2)) for i, c in enumerate(SPRINKLE)]; self.rods_o.data.polygons.foreach_set('material_index', np.repeat([a[3] for a in self.rods], len(f)).astype('i4')); self.rod_seed = r.random((len(self.rods), 4))
        # strings, knots, drops, frost
        tw = twine_material(); n, m = 90, 12; self.string = [mesh(f'string {s}', np.zeros((n * m, 3)), grid(n, m)[:, ::-1], tw) for s in SIDES]; self.knots = [ball(f'knot {i}', 1., tw, segments=16) for i in range(3)]
        for q in (*self.string, *self.knots): c = len(q.data.vertices); paint(q, 'way', np.repeat(np.linspace(0, 19., n), m) if c == n * m else points(q.data)[:, 2] * 1.5); paint(q, 'round', np.tile(np.arange(m) / m, n) if c == n * m else np.arctan2(*points(q.data)[:, :2].T) / TAU); paint(q, 'rest', np.zeros((c, 3)), 'FLOAT_VECTOR')
        melt_, sweat = drop_material('melted', '#ff8fb0'), drop_material('sweat', '#7fc9f4', .88); a = np.linspace(0, math.pi, 22); prof = np.sin(a) * (1 - .0 * a); z = np.cos(a); prof = np.where(z > 0, np.sin(a) * (1 - .42 * np.maximum(0, z) ** 1.2), np.sin(a)); z = np.where(z > 0, z * 1.55, z); b = np.linspace(0, TAU, 24, False); p = np.stack([np.outer(prof, np.sin(b)), -np.outer(prof, np.cos(b)), np.repeat(z[:, None], 24, 1)], -1).reshape(-1, 3); self.drops = {'melt': [mesh(f'drop {i}', p, grid(22, 24), melt_) for i in range(10)], 'sweat': [mesh(f'sweat {i}', p, grid(22, 24), sweat) for i in range(8)], 'bubble': [ball('bubble', 1., bubble_material(), segments=40)]}
        c = r.choice(np.where((o.rest[:, 2] > .9) & (o.rest[:, 2] < 9) & (o.rest[:, 1] < 2.5))[0], 520, replace=False); c = c[(np.abs(o.rest[c, 0]) > 1.7) | (o.rest[c, 2] > 5.2)]; self.ice_at = c; n = len(c); self.ice_len = (.20 + .45 * r.random(n) ** 2); self.ice_way = unit3(k.restn[c] + .35 * r.normal(size=(n, 3))); f = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]); self.ice_o = mesh('crystals', np.zeros((5 * n, 3)), np.concatenate([f + 5 * i for i in range(n)]), frost_material()); self.ice_o.data.polygons.foreach_set('use_smooth', np.zeros(4 * n, bool))
        key = lambda p, a: np.clip((9.5 - p[:, 2]) / 13., 0, 1.3) * .9 + 1.7 * a * noise(p * .7, 61) + .9 * a * noise(p * 1.9, 62) + .30 * np.exp(-((p[:, 0] / 3.6) ** 2 + ((p[:, 2] - 2.4) / 1.6) ** 2)) * (p[:, 1] < 0); self.frost_key = {k.o: key(o.rest, .16), self.cream_o: key(self.cream, .1), self.cone_o: key(self.cone, .16) + .08}; self.frosty = 0.
        self.berry_o = mesh('strawberry', *strawberry(), self.berry_material()); leaf = plain('leaf', '#5da63f', .55, .1); bits = [((.45 * math.cos(a), .45 * math.sin(a), 1.12), (.5, .2, .09), 0) for a in np.arange(6) * 1.047]; lf = bmesh.new(); 
        for (x, y, z), size, _ in bits: q = bmesh.ops.create_uvsphere(lf, u_segments=16, v_segments=8, radius=1)['verts']; mm = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.atan2(y, x), 4, 'Z') @ Matrix.Rotation(.35, 4, 'Y') @ Matrix.Diagonal((*size, 1)); [setattr(v, 'co', mm @ v.co) for v in q]
        me = bpy.data.meshes.new('leaves'); lf.to_mesh(me); lf.free(); self.leaf_o = bpy.data.objects.new('leaves', me); S.collection.objects.link(self.leaf_o); me.materials.append(leaf); self.phones = Phones(6.35, 4.2, 10.0, (0, 0, 0), 1.95); self.pad = Pad(1.0); self.know = {}; self.nets = {}; import moves; self.table = moves.make(self); print('MADE %.0fs' % (time.time() - T0), flush=True)
    def berry_material(self):
        T = Tree('berry'); v = T.tex('ShaderNodeTexVoronoi', 3.4); v.inputs['Randomness'].default_value = .35; seed = T.step(v.outputs['Distance'], .22, .10); c = T.mix(T.step(T.z, .5, 1.2), lin('#e4213c'), lin('#ff8c7a')); c = T.mix(seed, c, lin('#ffd98a')); T.bump(T.step(v.outputs['Distance'], .1, .5), .6, .1); T.set(Base_Color=c, Roughness=.25, Coat_Weight=.7, Coat_Roughness=.08, Subsurface_Weight=.3, Subsurface_Radius=(1., .2, .15), Subsurface_Scale=.4); return T.mat
    def rows(self): return self.table

    # ------------------------------------------------ where the cone is
    def cone_frame(self, kind, o):
        """The middle of the rim, how far the cone leans, and its turn round its own axis. On the rope it swings from the grip, on the floor it stands on its tip."""
        roll = o.get('roll', 0.); a = o.get('swing', 0.); x, z = o.get('at', (0, 0))
        if kind == 'rope': b = GRIP + ry(a) @ -GRIP + V(x, 0, z); return b, a + roll
        if kind == 'floor': return V(x, 0, TIP + z) - ry(roll) @ V(0, 0, TIP), roll
        return V(x, 0, z) + V(0, 0, 2.) - ry(roll) @ V(0, 0, 2.), roll

    # ------------------------------------------------ physics
    def net(self, row):
        """The soft column, the stem, the drips and the loose strings through one loop (or, for a row without a loop, at rest)."""
        if row in self.nets: return self.nets[row]
        m = self.table[row]; kind = self.kind(row); fn = m['fn']; secs = m.get('seconds') or director.seconds(row, {**director.ROWS, **self.TABLE}); still = m.get('still'); M_ = 480; free = kind != 'rope'
        os_ = [fn(i / (M_ - 1) if still else i / M_) for i in range(M_)]; fr = [self.cone_frame(kind, o) for o in os_]; roll = np.array([f[1] for f in fr]); base = np.array([f[0] for f in fr]); rr = np.radians(roll); ex = np.stack([np.cos(rr), -np.sin(rr)], 1); ez = np.stack([np.sin(rr), np.cos(rr)], 1); H = np.r_[HN, HN[-1] + 2.4]
        def fast(y):    # speed and pull of a movement that goes round for ever, without what is quicker than 9 Hz
            f = np.fft.rfftfreq(M_, secs / M_); w = 2j * np.pi * f; k = np.exp(-(f / 9.) ** 2); q = np.fft.rfft(y, axis=0); s = (slice(None),) + (None,) * (y.ndim - 1); return np.fft.irfft(q * (w ** 2 * k)[s], M_, axis=0)
        P = np.stack([base[:, None, 0] + H[None] * ez[:, None, 0], base[:, None, 2] + H[None] * ez[:, None, 1]], -1); A = np.zeros_like(P) if still else fast(P); push = np.array([o.get('push', 0.) for o in os_])
        soft = m.get('soft', 1.); A = A * soft; fx = G * np.sin(rr)[:, None] + G * push[:, None] - (A * ex[:, None]).sum(-1); fz = G * (1 - np.cos(rr))[:, None] - (A * ez[:, None]).sum(-1); top = (HN - HN[0]) / (HN[-1] - HN[0]); want = np.zeros((M_, 4, N))
        for i, o in enumerate(os_): want[i] = o.get('lean', 0.) * top ** 1.35, -o.get('nod', 0.) * top ** 1.35, (o.get('stretch', 1.) - 1) * (HN - HN[0]), o.get('twist', 0.) * ss(HN, .5, 5.2) + o.get('swirl', 0.) * ss(HN, 6., 12.)
        K = np.array([2.5, 3.2, 3.5, 3.6]) * m.get('firm', 1.); K = (K * TAU / (2 * math.sin(math.pi / (2 * (2 * N - 1))))) ** 2; damp = m.get('damping', .15); C = K * 2 * damp / (np.array([2.5, 3.2, 3.5, 3.6]) * TAU); F = np.zeros((M_, 4, N)); F[:, 0] = fx[:, :N]; F[:, 2] = np.clip(fz[:, :N], -900, 900); F[:, 0] = np.clip(F[:, 0], -900, 900); K, C = K[:, None], C[:, None]
        x, v = want[0].copy(), np.zeros((4, N)); stem = np.zeros(2); sv = np.zeros(2); dr = dv = 0.; every = 4 if still else max(1, int(math.ceil(secs / M_ / .0011))); dt = .0012 if still else secs / M_ / every; loops = 1 if still else max(2, int(math.ceil(2.2 / secs))); ks, cs = (2.3 * TAU) ** 2, 2 * .13 * 2.3 * TAU; kd, cd = (2.6 * TAU) ** 2, 2 * .16 * 2.6 * TAU
        def step(f, w, thick=1.):
            nonlocal x, v, stem, sv, dr, dv
            d = np.diff(x - w, axis=1); q = np.diff(v, axis=1); a = f.copy(); l = K * d + C * thick * q; a[:, 1:] -= l; a[:, :-1] += l; v += a * dt; v[:, 0] = 0; x[:, 0] = 0; x += v * dt
        # the loose handle: a cord between the two knots, hanging behind the cone
        J = 25; long = m.get('long', 19.); start = m.get('arch'); rope = None
        if free: kn = np.stack([base[:, (0, 2)] + ex * s * 5.0 + ez * -1.15 for s in SIDES], 1); q = np.linspace(0, 1, J); rope = kn[0, 0] * (1 - q[:, None]) + kn[0, 1] * q[:, None] + np.stack([(q - .5) * 6 * np.sin(np.pi * q), -6.2 * np.sin(np.pi * q) * (1 if kind == 'floor' else m.get('hang', 1.))], 1); was = rope.copy(); wind = np.array([o.get('wind', (0., -1.)) for o in os_]) * G * .55
        def cord(i, h):
            nonlocal rope, was
            new = rope + (rope - was) * (1 - 2.2 * h) + wind[i] * h * h; was = rope; rope = new
            for _ in range(14):
                rope[0], rope[-1] = kn[i]
                for a in (0, 1): b = rope[a + 1::2][:len(rope[a:-1:2])]; c = rope[a:-1:2][:len(b)]; d = b - c; l = np.linalg.norm(d, axis=1)[:, None] + 1e-9; e = d * (.5 * (1 - long / (J - 1) / l)); rope[a:-1:2][:len(b)] += e; rope[a + 1::2][:len(b)] -= e
            rope[0], rope[-1] = kn[i]
            if kind == 'floor': rope[:, 1] = np.maximum(rope[:, 1], -8.8)
        out = np.zeros((M_, 4, N)); outs = np.zeros((M_, 3)); outr = np.zeros((M_, J, 2)) if free else None
        if still:
            for i in range(M_):
                x = np.c_[np.zeros(4), np.cumsum(np.cumsum(F[i][:, :0:-1], axis=1)[:, ::-1] / K, axis=1)] + want[i]      # at rest every spring carries what is above it
                out[i] = x; outs[i] = (2.2 * x[0, -1] - 1.2 * x[0, -2] + fx[i, -1] / ks - x[0, -1], 0, 0)
        else:
            for turn in range(loops):
                for i in range(M_):
                    j = (i + 1) % M_
                    if turn == loops - 1: out[i] = x; outs[i] = (stem[0], stem[1], dr); 
                    if free and turn == loops - 1: outr[i] = rope
                    for e in range(every):
                        k = e / every; f = F[i] * (1 - k) + F[j] * k; w = want[i] * (1 - k) + want[j] * k; v0 = v[(0, 2), -1].copy(); step(f, w); acc = (v[(0, 2), -1] - v0) / dt; s_ = np.array([fx[i, -1], fz[i, -1]]) - acc; sv += (np.clip(s_, -1500, 1500) - ks * stem - cs * sv) * dt; stem += sv * dt; dv += (-fz[i, 0] * .55 - kd * dr - cd * dv) * dt; dr += dv * dt
                    if free: h = secs / M_; n_ = max(1, int(round(h / .0042))); [cord(j, h / n_) for _ in range(n_)]
            q = np.arange(M_)[:, None, None] / M_; out -= q * (x - out[0])[None]; outs -= q[:, :, 0] * (np.r_[stem, dr] - outs[0])[None]
            if free: outr -= q * (rope - outr[0])[None]
            if start:       # she comes out of the air with the strings still above her: they drop behind her, a little too far, and hang
                w = np.arange(M_) / M_; e = np.where(w < .40, (w / .40) ** 1.7, 1 + .05 * np.sin((w - .40) / .60 * TAU) * np.exp(-(w - .40) * 4)); u = np.linspace(0, 1, J); top_ = kn[:, :1] * (1 - u[None, :, None]) + kn[:, 1:] * u[None, :, None] + np.stack([(u - .5) * 5 * np.sin(np.pi * u), start * np.sin(np.pi * u) ** .8], 1)[None]; outr = top_ + (outr - top_) * e[:, None, None]; outr[..., 1] = np.maximum(outr[..., 1], -8.75)
        if not np.isfinite(out).all(): raise SystemExit('the column burst in ' + row)
        self.nets[row] = (out, outs, outr, still); return self.nets[row]
    def moment(self, row, t):
        out = self.net(row); n = len(out[0]); q = clamp(t) * (n - 1) if out[3] else (t % 1) * n; i = int(q); f = q - i; j = min(n - 1, i + 1) if out[3] else (i + 1) % n; return [None if a is None else a[i % n] * (1 - f) + a[j] * f for a in out[:3]]

    # ------------------------------------------------ one picture
    def kind(self, row): return {**director.ROWS, **self.TABLE}[row][0]
    def place(self, p, key=None):
        """A place of the resting ice cream (in the frame of the cone) where it is now in the picture."""
        p = np.asarray(p, float); one_ = p.ndim == 1; p = p[None] if one_ else p
        if key is not None and key not in self.know: self.know[key] = self.field.at(p[:, 2])
        q = self.field(p, self.know.get(key)); q = self.base + q @ self.cone_turn.T; return q[0] if one_ else q
    def hard(self, p): return self.base + np.asarray(p, float) @ self.cone_turn.T
    def front(self, x, z): i, j = np.clip((z - .9) / 8.3 * 42, 0, 41.99), np.clip((x + 6) / 12 * 60, 0, 59.99); a, b = int(i), int(j); f, g = i - a, j - b; y = self.front_y; return V(x, (y[a, b] * (1 - g) + y[a, b + 1] * g) * (1 - f) + (y[a + 1, b] * (1 - g) + y[a + 1, b + 1] * g) * f, z)
    def frame(self, x, z, e=.45):
        """A place on the front of the ice with its own axes, taken from the smooth shape so an eye does not shake on a bump."""
        a, b, c, d = (self.place(self.front(x + i * e, z + j * e)) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))); across, upw = unit(b - a), unit(d - c); inn = unit(np.cross(upw, across)); upw = np.cross(across, inn); return self.place(self.front(x, z)), np.stack([across, inn, upw], 1)
    def pose(self, row, t):
        m = self.table[row]; kind = self.kind(row); o = m['fn'](t); self.o = o; self.row = row; self.t = t; col, (sx, sz, dz), rope = self.moment(row, t); base, roll = self.cone_frame(kind, o); self.base = base; self.roll = roll; self.cone_turn = ry(roll) @ rz(o.get('spin', 0.)); sink = o.get('sink', 0.); self.field = Field(col, sink, o.get('fat', 1.)); self.fz = .47 * sink; self.kind_ = kind; empty = o.get('empty'); alone = o.get('alone')
        # ice, with its drips
        L = np.array([r[2] for r in self.scoop.runs]); L = L * o.get('melt', 1.) * (1 + .10 * np.sin(TAU * (t + np.arange(8) * .37))) 
        for i, v in (o.get('drip') or {}).items(): L[i] = v
        L = np.maximum(.2, L * (1 + .30 * np.clip(dz, -.8, 1.2) * np.minimum(1, L / 2.))); rest = self.scoop.shape(L, o.get('loose', 0.), o.get('edge', 1.)); nb = self.scoop.NB * self.scoop.NT; co = np.r_[self.place(rest[:nb], 'ice'), self.place(rest[nb:])]
        if sink > .05: q = (co - base) @ self.cone_turn; r_ = np.hypot(q[:nb, 0], q[:nb, 1]); most = 6.15 + 2. * np.maximum(0, q[:nb, 2] - 1.0); f = np.where((r_ > most) & (rest[:nb, 2] > .95), most / np.maximum(r_, 1e-6), 1.); q[:nb, :2] *= f[:, None]; co = base + q @ self.cone_turn.T
        co[-2 * self.scoop.NT:] = self.hard(rest[-2 * self.scoop.NT:]); self.co = co; self.skin.pose(co); arms = o['arms'](self) if 'arms' in o else {}; over = co; self.arm = arms
        for s, a in arms.items(): over = self.hands[s].pose(over, *a[:3], turn=self.cone_turn, **(a[3] if len(a) > 3 else {}))
        self.skin.over = over; self.show = {}; tex = self.skin.rest; drawn = [self.hands[s].tex for s in arms if self.hands[s].tex]
        if drawn: tex = tex.copy(); [tex.__setitem__(i, tex[i] + (v - tex[i]) * w) for i, w, v in drawn]      # the grain of the ice goes along the arm instead of being pulled long
        if drawn or getattr(self, 'drawn', False): d = self.skin.o.data; d.attributes['rest'].data.foreach_set('vector', tex.astype('f4').ravel()); d.update_tag()
        self.drawn = bool(drawn); self.on_arm = np.concatenate([d_[0][d_[1][:, 0] > .3] for d_ in drawn]) if drawn else np.zeros(0, int)
        self.arm_look = [(self.hands[s].tex[0], self.hands[s].tex[1][:, 0], self.hands[s].look) for s in arms if self.hands[s].tex]
        # points for the app
        head = self.place(V(0, 0, 4.6 + self.fz * .5)); a, b = self.place(V(0, 0, 2.5 + sink)), self.place(V(0, 0, 8.)); d = b - a; h = self.hands[1]; tip = h.palm() if 1 in arms and arms[1][2] > .4 else self.place(self.scoop_side(1)); out = dict(head=(head[0], head[2], math.degrees(math.atan2(d[0], d[2]))), carry=tip, shoulder=self.root(1)); self.extra = (sx, sz, rope)
        if kind == 'rope': out.update(grip=GRIP, slack=.5)
        return out
    def scoop_side(self, s): return V(6.2 * s, -1.5, 3.05)
    def root(self, s): t, b = self.hands[s].spot; return np.einsum('ijk,ij->ik', self.co[t], b)[0]
    def on_skin(self, x, z, lift=0.): p, ax = self.frame(x, z); return p - ax[:, 1] * lift, ax
    def on_cone(self, angle, s, lift=.1): a = R(angle); r = RIMR + .05 - s * SA + CA * lift; return self.hard(V(r * math.sin(a), -r * math.cos(a), RIMZ - s * CA - SA * lift))
    def stem_tip(self): return self.cherry_m @ V(1.1, 0, 3.0) if hasattr(self, 'cherry_m') else self.place(CHERRY_AT + V(1., 0, 3.))
    def cherry_now(self):
        """Where the cherry is and how it is turned: on the cream, or in the air."""
        c = self.place(CHERRY_AT); a, b = self.place(CHERRY_AT - (0, 0, 1)), self.place(CHERRY_AT + (0, 0, 1)); d = unit(b - a); lean_ = math.degrees(math.atan2(d[0], d[2])); fly = self.o.get('cherry')
        if fly: at_, turn_ = fly(self, c, lean_); return np.asarray(at_, float), ry(turn_) @ rx(-14)
        return c, ry(lean_ + 2.2 * self.extra[0]) @ rx(-14)

    def push(self):
        """Hands everything to Blender."""
        o, t = self.o, self.t; sx, sz, rope = self.extra; k = self.skin; empty, alone = o.get('empty'), o.get('alone'); fz = self.fz; frost = o.get('frost', 0.); soft = [k.o, self.sauce_o, self.cream_o, self.cherry_o, self.stem_o, self.rods_o]
        for q in soft: q.hide_render = bool(empty)
        for q in self.stiff: q.hide_render = bool(alone); q.matrix_world = matrix(self.base, self.cone_turn)
        # face first: the mouth rides on the skin
        lx, lz = o.get('look', (0, 0)); fx, fz2 = .022 * lx, .018 * lz + fz; w, sm, op, *off = o.get('mouth', (1.25, .62, 0.)); mx, mz = off or (0, 0); self.mouth.shape(w, sm, op, fx * 1.25 + mx, fz2 * .8 + mz, o.get('mtilt', 0.)); self.mouth.o.hide_render = bool(empty) or o.get('nomouth', False); lids, low, tilt, wide = o.get('lid', 0.), o.get('low', 0.), o.get('tilt', 0.), o.get('wide', 1.)
        for s, e, (la, lb), lit in self.eyes:
            l1 = lids[(s + 1) // 2] if isinstance(lids, tuple) else lids; at_, ax = self.frame(3.02 * s * o.get('apart', 1.) + fx, 3.95 + fz2 + (.0 if s < 0 else .0)); size = V(1.0, .66, 1.20) * V(1 + .15 * (wide - 1), 1, wide); at_ = at_ + ax[:, 1] * (.16 + .26 * max(l1, low)); d = np.diag(size); g = rz(lx * .8) @ rx(-lz * .8)
            e.matrix_world = matrix(at_, ax @ d @ g); la.matrix_world = matrix(at_, ax @ d @ ry(tilt * -s) @ rx(lerp(-56, 42, l1))); lb.matrix_world = matrix(at_, ax @ d @ ry(o.get('lowtilt', 0.) * s) @ rx(lerp(64, -26, low * (1 - .0 * l1)) if low else lerp(64, 30, l1)) @ rx(180))
            for q, (dx, dz, r) in zip(lit, ((-.30, .40, .27), (.32, -.40, .13))): y = -math.sqrt(max(0, 1 - dx * dx - dz * dz)); q.matrix_world = matrix(at_ + ax @ (V(dx + lx * .004, y * 1.03, dz + lz * .003) * size), ax, (r, r * .25, r)); q.hide_render = bool(empty) or l1 + low > .52
            line = max(l1, low) > .80; sh = self.shut[s]; sh.o.hide_render = bool(empty) or not line
            if line: tight = o.get('tight'); sh.shape(.78 if tight else .92, 1.15 if tight else -.72 if low > l1 else .62, 0., 3.02 * s * (o.get('apart', 1.) - 1) + fx, fz2 - (0 if tight else .12), (62 if tight else 0) * s)
            for q in (e, la, lb): q.hide_render = bool(empty) or line
            if line: [setattr(q, 'hide_render', True) for q in lit]
        # blush, frost and the glint of the crystals
        P = k.rest; b = .62 * o.get('blush', 1.); near = P[:, 1] < 0; c = np.zeros(len(P))
        for s in SIDES: c += np.exp(-(((P[:, 0] - 4.55 * s - fx) / .95) ** 2 + ((P[:, 2] - 2.55 - fz2 * .9) / .62) ** 2) ** 1.6)
        c = c * near * b
        for i, w_, _ in self.arm_look: c[i] *= 1 - w_       # the cheek stays on the cheek, the arm is plain ice
        self.paint(k.o, 'blush', np.clip(c, 0, 1)); run_ = np.array(np.broadcast_to(self.scoop.run, len(P)), float); run_[self.on_arm] = .38; self.paint(k.o, 'run', run_)
        if self.arm_look or getattr(self, 'arm_was', False):
            for name, rest_ in (('cav', self.scoop.cav), ('high', self.scoop.high), ('wet', self.scoop.wet)):
                v = np.array(rest_, float)
                for i, w_, look_ in self.arm_look: v[i] += (look_[name] - v[i]) * w_
                self.paint(k.o, name, v)
        self.arm_was = bool(self.arm_look); self.turn.default_value = (self.cone_turn[0, 2] * 9 + np.interp(4., HN, self.net(self.row)[0][int(t * 479) % 480, 3]) * .05 + .8 * math.sin(TAU * t)) 
        if frost or self.frosty: [self.paint(q, 'frost', ss(frost * 1.32 - key, 0, .30)) for q, key in self.frost_key.items()]
        self.frosty = frost; self.lid_cold.default_value = float(ss(frost * 1.32 - .38, 0, .3)); self.ice_o.hide_render = frost < .02
        if frost >= .02:
            c = self.ice_at; g = ss(frost * 1.32 - self.frost_key[k.o][c], .1, .40) * self.ice_len * np.where(np.isin(c, self.on_arm), .45, 1.); a = k.over[c] if k.over is not None else k.now[c]; n_ = unit3(k.n[c] + (self.ice_way - k.restn[c])); u = unit3(np.cross(n_, V(.3, .2, .9))); v = np.cross(n_, u); r = (.10 + .05 * self.ice_len) * np.minimum(1, g * 5); move(self.ice_o, np.stack([a + u * r[:, None], a + v * r[:, None], a - u * r[:, None], a - v * r[:, None], a + n_ * g[:, None]], 1).reshape(-1, 3))
        # sauce, cream, cherry, stem
        if not empty:
            grow = o.get('syrup', 0.); q = self.sauce.shape(np.array([(.55 * math.sin(TAU * (t + .31 * i)) + grow) * (.6 + .4 * (i % 2)) for i in range(len(self.sauce.runs))])); move(self.sauce_o, self.place(q)); move(self.cream_o, self.place(self.cream, 'cream')); at_, turn_ = self.cherry_now(); self.cherry_o.matrix_world = matrix(at_, turn_, o.get('cherry_size', 1.)); self.stem_o.matrix_world = matrix(at_, turn_, o.get('cherry_size', 1.)); p, _ = sweep(stem_line(np.clip(sx * .42, -1.25, 1.25)), STEM_R, m=16); move(self.stem_o, p)
            a = self.place(self.rod_at, 'rods'); d = unit3(self.place(self.rod_at + self.rod_way * .3) - a); fly = o.get('fly')
            if fly: da, spin = fly(self, a); a = a + da; c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]; d = np.stack([d[:, 0] * c[:, 0] + d[:, 2] * s[:, 0], d[:, 1], d[:, 2] * c[:, 0] - d[:, 0] * s[:, 0]], 1)
            u = unit3(np.cross(d, V(.13, .9, .31))); v = np.cross(d, u); r = self.rod; p = a[:, None] + r[None, :, :1] * u[:, None] + r[None, :, 1:2] * v[:, None] + r[None, :, 2:] * d[:, None]; move(self.rods_o, p.reshape(-1, 3))
        # tongue
        tg = o.get('tongue'); self.tongue_o.hide_render = not tg or bool(empty)
        if tg:
            far, side, curl = tg; n, m = self.tongue_n; p0, ax = self.frame(fx * 1.25 + mx, 2.03 + fz2 * .8 + mz); s = np.linspace(0, 1, n); line = p0 + ax[:, 1] * .35 + (ax[:, 0][None] * (side * s ** 1.4)[:, None]) - ax[:, 1][None] * ((.75 + .6 * max(0., far - 1.)) * np.sin(np.minimum(1, s * 3.2) * math.pi / 2) + curl * s ** 2)[:, None] - ax[:, 2][None] * (far * s ** 1.15 - .22 * np.sin(math.pi * np.minimum(1, s * 2)))[:, None]; p, _ = sweep(line, 1., m=m); p = p.reshape(n, m, 3); c = line[:, None]; d = p - c; wide = (.62 + .05 * max(0, far - 1)) * np.sqrt(np.maximum(0, 1 - np.clip((s - .72) / .28, 0, 1) ** 2)) * (.8 + .2 * s); flat = d @ ax[:, 0]; thick = d - flat[..., None] * ax[:, 0]; groove = 1 - .45 * np.exp(-(flat / .22) ** 2); move(self.tongue_o, (c + flat[..., None] * ax[:, 0] * wide[:, None, None] + thick * (.24 * groove * np.minimum(1, wide / .3)[:, None])[..., None]).reshape(-1, 3))
        k.push(); self.strings(rope); self.things()
    def paint(self, o, name, value): o.data.attributes[name].data.foreach_set('value', np.asarray(value, 'f4')); o.data.update_tag()

    def strings(self, rope):
        n, m = 90, 12; alone = self.o.get('alone')
        for q in (*self.string, *self.knots): q.hide_render = bool(alone)
        if alone: return
        knots = [self.hard(V(5.12 * s, -.35, -1.2)) for s in SIDES]
        for i, s in enumerate(SIDES): self.knots[i].matrix_world = matrix(knots[i], self.cone_turn @ ry(20 * s), (.44, .44, .5))
        if self.kind_ != 'rope':       # one cord from knot to knot that hangs loose behind the cone
            self.string[1].hide_render = True; self.knots[2].hide_render = True; s = np.linspace(0, 1, len(rope)); q = np.linspace(0, 1, n); p = np.stack([np.interp(q, s, rope[:, 0]), -.35 + 6.4 * np.sin(np.pi * q) ** .55, np.interp(q, s, rope[:, 1])], 1); move(self.string[0], sweep(self.soft(p, 5), .25, m=m)[0]); return
        self.knots[2].matrix_world = matrix(GRIP - (0, 0, .15), one, (.44, .44, .56)); slack = self.o.get('slack', 0.)
        for i, s in enumerate(SIDES): move(self.string[i], sweep(self.soft(self.string_line(s, slack), 4), .26, m=m)[0])
    def string_line(self, s, slack=0., n=90):
        """Where the string of one side runs now: from its knot on the rim, tight round the ice, to the grip."""
        a, b = self.hard(V(5.12 * s, -.35, -1.2)), GRIP; u = unit((b - a) * (1, 0, 1)); L = float((b - a) @ u); side = V(u[2], 0, -u[0]) * s; c = self.co[self.scoop.column(R(87 * s))] if not self.o.get('empty') else a[None]; x, d, y = (c - a) @ u, (c - a) @ side + .12, c[:, 1]; ok = (x > .2) & (x < L - .3) & (d > 0); pts = sorted([(0., 0., a[1]), (L, 0., b[1]), *zip(x[ok], d[ok], y[ok] - .06)]); hull = []
        for p in pts:
            while len(hull) > 1 and (hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0]) >= 0: hull.pop()
            hull.append(p)
        h = np.array(hull); q = np.linspace(0, L, n); dd = np.interp(q, h[:, 0], h[:, 1]); yy = np.interp(q, h[:, 0], h[:, 2]); f = q / L; bow = slack * np.sin(np.pi * f) ** 1.2 * (1.2 + .5 * np.sin(f * 7 + SIDES.index(s))); p = a + u * q[:, None] + side * (dd + bow)[:, None]; p[:, 1] = yy; return p
    def on_string(self, s, z):
        """The place on that string at a height in the picture."""
        p = self.string_line(s, self.o.get('slack', 0.)); return V(np.interp(z, p[:, 2], p[:, 0]), np.interp(z, p[:, 2], p[:, 1]), z)
    @staticmethod
    def soft(p, k): w = np.exp(-.5 * (np.arange(-2 * k, 2 * k + 1) / k) ** 2); w /= w.sum(); a = np.r_[2 * p[0] - p[2 * k:0:-1], p, 2 * p[-1] - p[-2:-2 * k - 2:-1]]; return np.stack([np.convolve(a[:, i], w, 'valid') for i in range(3)], 1)
    def things(self):
        """Drops, a strawberry, headphones, a pad."""
        o = self.o; count = dict(melt=0, sweat=0, bubble=0); 
        for v in self.drops.values(): [setattr(d, 'hide_render', True) for d in v]
        for kind, at_, size, *more in (o['drops'](self) if 'drops' in o else ()):
            if size < .02 or count[kind] >= len(self.drops[kind]): continue
            q = self.drops[kind][count[kind]]; count[kind] += 1; long, turn_ = (more + [1., one])[:2] if len(more) < 2 else more[:2]; q.hide_render = False; q.matrix_world = matrix(at_, turn_, (size / math.sqrt(long), size / math.sqrt(long), size * long))
        b = o['berry'](self) if 'berry' in o else None
        for q in (self.berry_o, self.leaf_o): q.hide_render = not b or b[1] < .03
        if b: [setattr(q, 'matrix_world', matrix(b[0], ry(b[2]) @ rx(-12), b[1])) for q in (self.berry_o, self.leaf_o)]
        self.phones.hide(); self.pad.hide()
        if 'phones' in o: a, c = self.place(V(-6.15, 0, 5.8)), self.place(V(6.15, 0, 5.8)); d = c - a; u = unit(d); mid = (a + c) / 2; turn_ = swing(V(1, 0, 0), u) @ rx(-15); self.phones.o.hide_render = False; self.phones.o.matrix_world = matrix(mid - turn_ @ V(0, 0, 3.6), turn_, (np.linalg.norm(d) / 12.3 * o['phones'], 1., 1.))
        if 'pad' in o: at_, tilt_ = o['pad'](self); self.pad.pose(at_, self.cone_turn @ rx(tilt_))

    def head(self, OUT):
        """The face for the notch: the scoop without its cone."""
        import json; PPU = 24; doc = {}
        def snap(name, box): left, top = frame(*box, PPU); shoot(os.path.join(OUT, name + '.png'), 200); doc[name] = dict(left=left, top=top - 0, ppu=PPU)
        for n, lid in (('head', 0.), ('head-shut', 1.)): self.lid = lid; self.pose('still', 0.); self.push(); snap(n, (0, 1.2, 17, 19))
        for x in bpy.data.objects:
            if x.type == 'MESH' and not x.hide_render: x.is_holdout = True
        self.phones.o.hide_render = False; self.phones.o.is_holdout = False; self.phones.o.matrix_world = matrix(self.place(V(0, 0, 4.2)) - V(0, 0, 3.6), rx(-15), (1., 1., 1.)); snap('headphones', (0, 1.2, 21, 19)); json.dump(doc, open(os.path.join(OUT, 'heads.json'), 'w'))


def unit3(v): return v / np.maximum(1e-9, np.linalg.norm(v, axis=1))[:, None]
if __name__ == '__main__': director.run(Sundae())
