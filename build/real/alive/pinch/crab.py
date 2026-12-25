"""Pinch's body: a hard shell with pores and bumps, eight jointed legs, two heavy claws with teeth, eyes on stalks, busy
mouth parts and feelers. All of it is one melted skin; every point knows which part of the crab it belongs to."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from body import *
from keep import folder
from studio import ease as profile
from motion import ease
SHELL, LIGHT, DEEP, INK, ARM, CREAM, TIP = '#ff7a4d', '#ffab85', '#d9572c', '#3a1a12', '#e8663a', '#ffe3c4', '#6e2a18'
SIDES = (-1, 1); KS = (0, 1, 2, 3); LEGS = [(s, k) for s in SIDES for k in KS]; side = lambda s: 'R' if s > 0 else 'L'
MID = V(0, 0, 0)
# ---- where the limbs grow out, and how they lie in the resting shape
AZ = (-31, -8, 16, 42); HX = (4.4, 4.6, 4.4, 3.7); HY = (-1.2, .1, 1.4, 2.5)
HIP = {(s, k): V(s * HX[k], HY[k], -1.9) for s, k in LEGS}; WAY = {(s, k): V(s * math.cos(R(AZ[k])), math.sin(R(AZ[k])), 0) for s, k in LEGS}
L1, L2, TOE = 4.2, 3.7, 2.5; LONG = L1 + L2 + TOE
SHO = {s: V(4.7 * s, -1.9, -1.0) for s in SIDES}; AW = {s: V(s * math.cos(R(-60)), math.sin(R(-60)), 0) for s in SIDES}; A1, A2 = 3.7, 2.3; ARML = A1 + A2
STALK = {s: V(2.75 * s, -1.75, 2.5) for s in SIDES}; SW = {s: unit((.10 * s, -.12, 1)) for s in SIDES}; SL = 2.5; EYE = 1.32
PALP = {s: V(1.25 * s, -2.95, -2.25) for s in SIDES}; PW = {s: unit((.10 * s, -.85, -.55)) for s in SIDES}; PL = 1.6
UP = V(0, 0, 1)
# the hand's own axes: along the claw, up to the moving finger, and through its flat side
HB = {s: np.stack([AW[s], UP, np.cross(AW[s], UP)], 1) for s in SIDES}
WRIST = {s: SHO[s] + AW[s] * ARML for s in SIDES}
def hand(s, a, v, n=0.): return WRIST[s] + HB[s] @ V(a, v, n)
HINGE = (3.0, .95); GRIPAT = 4.1       # the hinge of the moving finger, and where a rope lies between the two


class Clay:
    """Balls with a name. Melted together they are the skin; the nearest ball tells each point whose it is."""
    def __init__(self): self.c, self.r, self.m, self.name, self.num = [], [], [], [], []
    def ball(self, name, c, r, m=one, **num): self.c.append(V(*c)); self.r.append(V(*(r if np.ndim(r) else (r, r, r)))); self.m.append(np.asarray(m, float)); self.name.append(name); self.num.append(num)
    def chain(self, name, pts, prof, step=.09, m=one, flat=(1, 1, 1), num=lambda q: {}):
        """Balls along a line through the points, as thick as the profile says at each share of the way."""
        pts = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; n = max(3, int(s[-1] / step))
        for i in range(n + 1): q = i / n; r = profile(prof, q); self.ball(name, [np.interp(q * s[-1], s, pts[:, k]) for k in range(3)], r * V(*flat), m, **num(q))
    def melt(self, voxel=.1, smooth=4, factor=.5, u=18):
        """Kept in clay/, so he is only melted again when his shape has changed."""
        import hashlib; key = hashlib.md5(repr((voxel, smooth, factor, u, np.array(self.c).round(5).tobytes(), np.array(self.r).round(5).tobytes(), np.array(self.m).round(5).tobytes())).encode()).hexdigest()[:12]; f = os.path.join(folder('pinch'), key + '.npz')
        if os.path.exists(f): d = np.load(f); self.co, self.f, self.who = d['co'], d['f'], d['who']; self.names = np.array(self.name)[self.who]; return self
        self.really(voxel, smooth, factor, u); os.makedirs(os.path.dirname(f), exist_ok=True); np.savez_compressed(f, co=self.co, f=self.f, who=self.who); return self
    def really(self, voxel, smooth, factor, u):
        """The skin round all balls together, worked out on a grid (surface nets), then relaxed without shrinking."""
        C, RR, MM = np.array(self.c), np.array(self.r), np.array(self.m); top = RR.max(1); lo = (C - top[:, None]).min(0) - 3 * voxel; hi = (C + top[:, None]).max(0) + 3 * voxel; n = np.ceil((hi - lo) / voxel).astype(int) + 1; D = np.full(n, 9., 'f4'); ax = [lo[k] + voxel * np.arange(n[k]) for k in range(3)]
        for c, r, m, t in zip(C, RR, MM, top):
            i = [slice(*np.searchsorted(ax[k], (c[k] - t - 2.5 * voxel, c[k] + t + 2.5 * voxel))) for k in range(3)]; X, Y, Z = np.meshgrid(*[ax[k][i[k]] - c[k] for k in range(3)], indexing='ij', sparse=True); q = [(X * m[0, k] + Y * m[1, k] + Z * m[2, k]) / r[k] for k in range(3)]; d = np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2); g = np.sqrt(sum((q[k] / r[k]) ** 2 for k in range(3))); s_ = tuple(i); D[s_] = np.minimum(D[s_], d * (d - 1) / np.maximum(1e-6, g))
        inside = D < 0; cell = np.zeros(n - 1, bool); one_ = inside[:-1, :-1, :-1]
        corner = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]; at_ = lambda A, q: A[tuple(slice(q[k], n[k] - 1 + q[k]) for k in range(3))]
        for q in corner[1:]: cell |= at_(inside, q) != one_
        ids = np.argwhere(cell); number = np.full(n - 1, -1); number[cell] = np.arange(len(ids)); total = np.zeros((len(ids), 3)); count = np.zeros(len(ids)); val = {q: at_(D, q)[cell] for q in corner}
        for q in corner:
            for k in range(3):
                if q[k]: continue
                w = tuple(v + (j == k) for j, v in enumerate(q)); a, b = val[q], val[w]; cut = (a < 0) != (b < 0); f = a[cut] / (a[cut] - b[cut]); p = np.tile(np.array(q, float), (len(f), 1)); p[:, k] += f; total[cut] += p; count[cut] += 1
        co = lo + (ids + total / count[:, None]) * voxel; quads = []
        for k in range(3):
            u, v = (k + 1) % 3, (k + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[k], s1[k] = slice(0, -1), slice(1, None); a, b = inside[tuple(s0)], inside[tuple(s1)]; e = np.argwhere(a != b); e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < n[u] - 1) & (e[:, v] < n[v] - 1)]; out = a[tuple(e.T)]; du, dv = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]; f = np.stack([number[tuple((e - i * du - j * dv).T)] for i, j in ((1, 1), (0, 1), (0, 0), (1, 0))], 1); f[~out] = f[~out][:, ::-1]; quads.append(f)
        f = np.concatenate(quads); group = np.arange(len(co))
        while True:
            low = group[f].min(1); new = group.copy(); [np.minimum.at(new, f[:, k], low) for k in range(4)]
            if (new == group).all(): break
            group = new
        ids, count = np.unique(group, return_counts=True); keep = group == ids[count.argmax()]
        if not keep.all(): print('CRUMBS', int((~keep).sum()))
        index = np.cumsum(keep) - 1; co, f = co[keep], index[f[keep[f].all(1)]]; e = edges(f); a, b = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]; d = np.bincount(a, minlength=len(co)).astype(float); mean = lambda x: np.stack([np.bincount(a, x[b, k], len(co)) for k in range(3)], 1) / d[:, None]
        for _ in range(smooth): co = co + factor * (mean(co) - co); co = co - (factor + .03) * (mean(co) - co)
        self.co, self.f = co, f
        # whose is every point: the ball it lies on
        C, RR, MM = np.array(self.c), np.array(self.r), np.array(self.m); best = np.full(len(self.co), 9e9); who = np.zeros(len(self.co), int)
        for i in range(0, len(C)):
            near = np.where((np.abs(self.co - C[i]) < RR[i].max() + .45).all(1))[0]
            if len(near): d = np.linalg.norm(((self.co[near] - C[i]) @ MM[i]) / RR[i], axis=1) - 1; d = d * RR[i].min(); m = d < best[near]; best[near[m]] = d[m]; who[near[m]] = i
        self.who = who; self.names = np.array(self.name)[who]; return self
    def number(self, key, spread=2):
        v = np.array([float(n.get(key, 0.)) for n in self.num])[self.who]; return relax(v[:, None], self.f, spread)[:, 0] if spread else v
    def pull(self, name): return (self.names == name).astype(float)


def rim(q, s, out=0.):
    """The edge of the shell, from beside the eye (q 0) round to the side (1) and on to the back (2)."""
    a = R(lerp(28, 97, q)); return V(s * (6.05 + out) * math.sin(a), .3 - (3.55 + out) * math.cos(a), lerp(.55, -.35, clamp(q)) + .15 * out)


def body(clay, legs=True):
    b = 'body'; rnd = np.random.default_rng(11)
    clay.ball(b, (0, .3, -.55), (6.25, 3.75, 3.2)); clay.ball(b, (0, .5, .55), (5.75, 3.5, 2.9)); clay.ball(b, (0, .1, -1.6), (4.6, 3.3, 2.3)); clay.ball(b, (0, -.6, .2), (4.3, 3.2, 2.7))
    for s in SIDES:
        n = 60
        for i in range(n + 1): q = 1.55 * i / n; clay.ball(b, rim(q, s, -.28), .36 * (ss(q, 0., .35) * .75 + .25))
        # blunt teeth along the front edge, none like the other
        for i, q in enumerate((.42, .60, .78, .97, 1.16)):
            big = (.46, .54, .62, .86, .5)[i] * (1 + .12 * rnd.normal()); a = rim(q, s, -.1); d = unit(rim(q, s, 1.) - rim(q, s, 0.) + V(0, 0, .25) - V(0, .15, 0)); clay.chain(b, [a, a + d * big * 1.05], [(0, .40), (1, .13)], .05, num=lambda k: dict(pale=k ** 2 * .8))
        # the rim of the eye socket
        for i in range(44): a = TAU * i / 44; cx, cy = .80 * math.cos(a), .60 * math.sin(a); clay.ball(b, STALK[s] + V(cx, cy, -.20 + .82 * cy - .38 * cx * s), .27 + .05 * math.sin(3 * a + s))
    # bumps on the back: bigger ones towards the middle, crowded near the edge
    pts = []
    for _ in range(4000):
        x, y = rnd.uniform(-5.8, 5.8), rnd.uniform(-2.9, 3.2); q = 1 - (x / 6.05) ** 2 - ((y - .4) / 3.6) ** 2
        if q < .06: continue
        z = max(-.55 + 3.2 * math.sqrt(max(0, 1 - (x / 6.25) ** 2 - ((y - .3) / 3.75) ** 2)), .55 + 2.9 * math.sqrt(max(0, 1 - (x / 5.75) ** 2 - ((y - .5) / 3.5) ** 2)))
        p = V(x, y, z); far = .95 if q > .4 else .75
        if z < .15 + 1.25 * (abs(x) < 3.2) or any(np.linalg.norm(p - c) < far for c in pts) or min(np.linalg.norm(p - STALK[s]) for s in SIDES) < 1.35: continue
        pts.append(p); r = rnd.uniform(.17, .33); clay.ball(b, p - V(0, 0, .02), (r * 1.15, r * 1.15, r), pale=rnd.uniform(.4, 1.))
    # belly: the folded tail of a crab, in plates
    for i, w in enumerate((1.9, 1.75, 1.5, 1.2, .8)): clay.ball(b, (0, 2.5 - .85 * i, -3.42 - .04 * i), (w, .50, .30), plate=1.)
    for s in SIDES:
        nm = 'stalk' + side(s); clay.chain(nm, [STALK[s] - SW[s] * .5, STALK[s] + SW[s] * SL], [(0, .62), (.35, .50), (.7, .56), (1, .74)], .06, num=lambda q: dict(joint=float(q < .28), dark=.3 * q))
        nm = 'palp' + side(s); clay.chain(nm, [PALP[s] - PW[s] * .3, PALP[s] + PW[s] * PL], [(0, .32), (.45, .30), (.52, .22), (.62, .29), (.85, .24), (1, .12)], .05, num=lambda q: dict(dark=.25, tip=float(q > .85) * .6))
    if not legs: return
    for s, k in LEGS:
        nm = f'leg{k}{side(s)}'; a, w = HIP[s, k], WAY[s, k]; fat = (1., 1.05, 1.02, .92)[k]; j1, j2 = L1 / LONG, (L1 + L2) / LONG
        prof = [(0, .74), (.1, .72), (.22, .82), (j1 - .06, .70), (j1, .48), (j1 + .07, .64), (j1 + .20, .60), (j2 - .05, .52), (j2, .36), (j2 + .05, .44), (.90, .28), (1, .09)]
        # a leg is higher than it is thick, with an edge above and below
        clay.chain(nm, [a, a + w * LONG], [(q, r * fat) for q, r in prof], .08, m=np.stack([w, np.cross(UP, w), UP], 1), flat=(1, .74, 1.05), num=lambda q: dict(along=q, joint=max(math.exp(-((q - j1) / .022) ** 2), math.exp(-((q - j2) / .018) ** 2)), tip=float(ss(q, .86, .95))))
    for s in SIDES:
        nm = 'arm' + side(s); a, w = SHO[s], AW[s]; j = A1 / ARML; m = HB[s]
        clay.chain(nm, [a, a + w * ARML], [(0, .72), (.12, .70), (.4, .98), (j - .06, .92), (j, .60), (j + .08, .95), (.86, .98), (.97, .66), (1, .62)], .08, m=m, flat=(1, 1, .86), num=lambda q: dict(along=q * .5, joint=max(math.exp(-((q - j) / .03) ** 2), float(ss(q, .95, .99)))))
        for q, v, r in ((.35, .85, .24), (.52, .86, .28), (.80, .92, .34)): p = a + w * ARML * q; clay.chain(nm, [p + UP * v * .8, p + UP * (v + .35) + w * .22], [(0, r), (1, .09)], .05, num=lambda k: dict(pale=k * .9))
        nm = 'hand' + side(s); H = lambda x, v, n=0.: hand(s, x, v, n); f = .74
        for x, v, ra, rv in ((.25, 0, .72, .74), (.8, .02, .9, 1.15), (1.5, .05, 1.1, 1.62), (2.25, .02, 1.15, 1.86), (2.9, -.12, 1.0, 1.72), (3.4, -.42, .8, 1.3)): clay.ball(nm, H(x, v), (ra, rv, rv * f), m)
        clay.chain(nm, [H(3.0, -.95), H(4.0, -1.08), H(5.0, -.92), H(5.9, -.52), H(6.45, -.10)], [(0, 1.0), (.25, .80), (.6, .56), (.85, .38), (1, .17)], .06, m, (1, 1, f), lambda q: dict(tip=float(ss(q, .52, .74))))
        for x, v, r in ((3.75, -.30, .30), (4.35, -.42, .27), (4.95, -.40, .23), (5.45, -.24, .17)): clay.ball(nm, H(x, v), (r, r * 1.1, r * .9), m, tooth=1.)
        for i in range(9):      # a few bumps on the back of the claw
            x = .7 + .31 * i; clay.ball(nm, H(x, 1.62 * math.sqrt(max(.05, 1 - ((x - 2.2) / 2.35) ** 2)) + .06, .25 * (-1) ** i), .17 + .05 * rnd.random(), pale=.8)
        for _ in range(26):
            x, v = rnd.uniform(.7, 3.3), rnd.uniform(-1.3, 1.3); q = 1 - ((x - 2.1) / 2.0) ** 2 - (v / 1.75) ** 2
            if q > .12: [clay.ball(nm, H(x, v, t * 1.36 * math.sqrt(q)), .13 + .09 * rnd.random(), pale=.7) for t in SIDES]
        nm = 'fing' + side(s); c, sn = math.cos(R(17)), math.sin(R(17)); X, Y = HINGE; F = lambda x, v: H(X + (x - X) * c - (v - Y) * sn, Y + (x - X) * sn + (v - Y) * c)      # held open in the resting shape
        clay.chain(nm, [F(2.75, .95), F(3.6, 1.18), F(4.6, 1.08), F(5.6, .62), F(6.35, .08)], [(0, .78), (.2, .80), (.55, .56), (.82, .38), (1, .16)], .06, m, (1, 1, f), lambda q: dict(tip=float(ss(q, .50, .72))))
        for x, v, r in ((3.9, .50, .27), (4.5, .46, .24), (5.05, .32, .19)): clay.ball(nm, F(x, v), (r, r * 1.1, r * .9), m, tooth=1.)
REST_OPEN = 17.


def tuck(c):
    """The folded tail of a crab lies flat in the belly. The plates stood out of it like the foot of a lamp when he reared up:
    whatever is lower than the shell itself is pressed down to a low relief."""
    x, y, z = c.co.T; low = np.full(len(z), 9.)
    for m, r in (((0, .3, -.55), (6.25, 3.75, 3.2)), ((0, .1, -1.6), (4.6, 3.3, 2.3))): q = 1 - ((x - m[0]) / r[0]) ** 2 - ((y - m[1]) / r[1]) ** 2; low = np.minimum(low, np.where(q > 0, m[2] - r[2] * np.sqrt(np.maximum(q, 0)), 9.))
    d = low - z; i = (c.names == 'body') & (z < -2.2) & (np.abs(x) < 3.2) & (y > -1.8) & (d > 0) & (low < 5); c.co = c.co.copy(); c.co[i, 2] = low[i] - .17 * np.tanh(d[i] / .17); return c


def material(T, dynamic=True):
    """Shell: grown in layers, freckled, pitted with pores, wet."""
    A = lambda n: attr(T, n); noise = lambda k, **kw: T.tex('ShaderNodeTexNoise', k, **kw).outputs['Fac']; z0 = T.z; isbody = A('isbody'); along = A('along')
    big, mid, fine = noise(.55), noise(1.7), noise(6.5)
    c = T.mix(T.step(big, .34, .66), lin('#f2602c', .86), lin('#ff7440', 1.0)); c = T.mix(T.mul(T.step(mid, .50, .68), .55), c, lin(DEEP, .82)); c = T.mix(T.mul(T.step(mid, .44, .30), .40), c, lin('#ff9a66'))
    limb = T.sub(1., isbody); c = T.mix(T.mul(limb, .30), c, lin(DEEP, .92))
    # darker and redder on the crown, where the sun and the sea have been at it
    c = T.mix(T.mul(T.mul(T.step(z0, .9, 3.4), isbody), .42), c, lin('#c8401f'))
    cell = T.tex('ShaderNodeTexVoronoi', 2.1, feature='F1'); dot = T.mul(T.step(cell.outputs['Distance'], .30, .14), T.step(T.red(cell.outputs['Color']), .55, .62)); c = T.mix(T.mul(dot, .62), c, lin('#ffc79c'))
    cell2 = T.tex('ShaderNodeTexVoronoi', 3.3, feature='F1'); dot2 = T.mul(T.step(cell2.outputs['Distance'], .24, .10), T.step(T.red(cell2.outputs['Color']), .70, .76)); c = T.mix(T.mul(dot2, .7), c, lin('#8f2f17'))
    c = T.mix(T.mul(A('pale'), .75), c, lin('#ffc9a1')); c = T.mix(T.mul(T.step(fine, .56, .74), .16), c, lin('#a23a1c'))
    # under the edge the shell turns pale
    under = T.mul(T.step(T.add(z0, T.mul(T.sub(mid, .5), .9)), -2.1, -3.3), isbody); c = T.mix(under, c, T.mix(T.step(fine, .35, .65), lin(CREAM, .93), lin('#ffd3a8', .95)))
    low = T.mul(T.step(T.z, -3.5, -3.75), A('plate')); c = T.mix(T.mul(low, .3), c, lin('#e7a980'))
    c = T.mix(T.mul(A('cream'), 1.), c, lin('#ffcfa6')); c = T.mix(T.mul(A('joint'), .82), c, lin('#ffd2aa')); c = T.mix(T.mul(A('dark'), .8), c, lin('#a83c1c')); c = T.mix(T.mul(A('tip'), .90), c, T.mix(T.step(fine, .35, .7), lin(TIP, .7), lin('#8a3a22'))); c = T.mix(T.step(A('tooth'), .25, .6), c, lin('#fff0d9'))
    if dynamic: c = T.mix(T.mul(A('blush'), .75), c, lin('#ff3d4a'))
    pores = T.step(T.tex('ShaderNodeTexVoronoi', 4.6, feature='F1').outputs['Distance'], .06, .30); grain = T.tex('ShaderNodeTexVoronoi', 7.5, feature='SMOOTH_F1').outputs['Distance']; c = T.mix(T.mul(T.sub(1., pores), .5), c, lin('#7d2a14'))
    T.bump(T.add(T.mul(pores, .55), T.add(T.mul(grain, -.35), T.mul(fine, .35))), .55, .055)
    wet = noise(1.1); rough = T.add(.05, T.mul(T.step(wet, .42, .66), .16)); shine = A('shine') if dynamic else 0.
    T.set(Base_Color=c, Roughness=T.mul(.55, T.sub(1., T.mul(shine, .8))) if dynamic else .55, Coat_Weight=T.add(.62, T.mul(shine, .38)) if dynamic else .62, Coat_Roughness=T.mul(rough, T.sub(1., T.mul(shine, .95))) if dynamic else rough, Coat_IOR=T.add(1.45, T.mul(shine, .75)) if dynamic else 1.45, Specular_IOR_Level=.28, Subsurface_Weight=T.add(.12, T.mul(limb, .16)), Subsurface_Radius=(1., .35, .2), Subsurface_Scale=.45); return T.mat


def eye_look():
    """A wet eye: ivory, a thin ring of amber and a big dark pupil."""
    T = Tree('eye'); k = 1 / EYE; r = T.math('SQRT', T.add(T.sq(T.mul(T.x, k)), T.sq(T.mul(T.z, k)))); streak = T.tex('ShaderNodeTexNoise', 6.).outputs['Fac']
    c = T.mix(T.step(r, .70, 1.), lin('#fff6e8'), lin('#f0c6a4')); iris = T.mix(T.step(streak, .3, .7), lin('#a8551f'), lin('#f0a545')); front = T.step(T.y, .2, -.1); c = T.mix(T.mul(T.step(r, .70, .66), front), c, lin('#5b2411')); c = T.mix(T.mul(T.step(r, .65, .61), front), c, iris); c = T.mix(T.mul(T.step(r, .55, .51), front), c, lin('#140a08'))
    T.set(Base_Color=c, Roughness=.22, Coat_Weight=1., Coat_Roughness=.02, Specular_IOR_Level=.6, Subsurface_Weight=.08, Subsurface_Scale=.2); return T.mat


class Tube:
    """A feeler: a thin rod that follows a line, thick at the root and fine at the tip."""
    def __init__(self, name, r0, r1, material, n=22, m=8):
        self.n, self.m, self.r = n, m, np.linspace(r0, r1, n + 1) * (1 + .10 * np.cos(np.arange(n + 1) * math.pi)); f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]; self.o = mesh(name, np.zeros(((n + 1) * m, 3)), f, material); paint(self.o, 'along', np.repeat(np.linspace(0, 1, n + 1), m))
    def pose(self, a, b, c):
        """From a towards b, ending at c."""
        q = np.linspace(0, 1, self.n + 1)[:, None]; p = a * (1 - q) ** 2 + 2 * b * q * (1 - q) + c * q ** 2; t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; u = np.cross(t, (0., 1., 0.)); u /= np.maximum(1e-6, np.linalg.norm(u, axis=1))[:, None]; v = np.cross(t, u); a_ = np.linspace(0, TAU, self.m, False)
        move(self.o, (p[:, None] + self.r[:, None, None] * (u[:, None] * np.cos(a_)[None, :, None] + v[:, None] * np.sin(a_)[None, :, None])).reshape(-1, 3))
