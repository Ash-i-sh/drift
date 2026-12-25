"""The snowman as one body of packed snow: three balls pressed together, which push against each other and lag behind one
another; grains, glitter and crumbs; twigs that bend like wood; a knitted hat that carries him on his rope of ice."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from stuff import *
import director
from props import Phones, solid, paintwork
soft_rim(float(os.environ.get('RIM', .12)))
for n, e in (('key', 3.15), ('fill', .62)): bpy.data.objects[n].data.energy = e
bg.inputs['Color'].default_value = lin('#a9c4ea'); bg.inputs['Strength'].default_value = .42
S.cycles.max_bounces = 6; S.cycles.diffuse_bounces = 3; S.cycles.transparent_max_bounces = 12; S.cycles_curves.shape = 'THICK'; S.cycles_curves.subdivisions = 2


def shape():
    out = [((0, 0, HB), (RB, RB * .95, RB)), ((0, 0, HM), (RM, RM * .95, RM)), ((0, 0, HH), (RH, RH * .95, 3.95))]
    for z, r, k in ((5.5, 3.9, .85), (13.35, 2.75, .75)): out += ring((0, 0, z), r, r * .95, k, 40)
    co, f = melt('snowman', out, voxel=float(os.environ.get('VOXEL', .14)), smooth=6, rings=48); balls = [(V(0, 0, HB), V(RB, RB * .95, RB), packed(RB, 3)), (V(0, 0, HM), V(RM, RM * .95, RM), packed(RM, 8)), (V(0, 0, HH), V(RH, RH * .95, 3.95), packed(RH, 21, pats=9, deep=.18))]
    d = np.stack([np.linalg.norm((co - c) / r, axis=1) for c, r, _ in balls], 1); w = np.exp(-(d - d.min(1, keepdims=True)) * 9); w /= w.sum(1, keepdims=True); push = np.zeros(len(co)); q = np.zeros_like(co)
    for k, (c, r, far) in enumerate(balls): n = (co - c) / np.maximum(1e-6, np.linalg.norm(co - c, axis=1))[:, None]; h = far(n) - r[0]; q += (w[:, k] * h)[:, None] * n; push += w[:, k] * h
    crease = np.exp(-((np.sort(d, 1)[:, 1] - np.sort(d, 1)[:, 0]) / .16) ** 2); fine = Waves(77, .45, 1.1); q += co + (.06 * fine(co))[:, None] * (q / np.maximum(1e-6, np.linalg.norm(q, axis=1))[:, None])
    front = q[:, 1] < 0; holes = [(EYE[0] * s, EYE[1], 1.15, .26) for s in SIDES] + [(*NOSE, 1.2, .2)]; dent = np.zeros(len(q))
    for x, z, r, k in holes: dent += k * np.exp(-(((q[:, 0] - x) ** 2 + (q[:, 2] - z) ** 2) / r ** 2) ** 2) * front
    q[:, 1] += dent; hollow = np.clip(-push / .34, 0, 1) * .55 + crease * .8 + np.clip(-fine(co) - .6, 0, 1) * .35 + dent * 1.3; return (q, f), np.clip(hollow, 0, 1)


class Hat:
    """Knitted: every stitch is a V of two strands on a soft cone between his head and the pompom. Pulled by the rope it gets
    long and tight, standing it falls over, and pushed from below it folds."""
    N, M, RIB = 28, 11, 34
    def __init__(self):
        r = rng(4); N, M = self.N, self.M; self.R = 4.3; du = TAU / N; dv = 1 / M; uv, off, rad, tone, motif = [], [], [], [], []
        K = 8; f = np.linspace(0, 1, K); leg = np.array(((.45, .70), (.35, .34), (.16, -.10), (.03, -.46))); la, lb = (np.interp(f, (0, .33, .67, 1), leg[:, c]) for c in (0, 1)); lo = np.interp(f, (0, .33, .67, 1), (.10, .28, .27, .08)); fat = np.interp(f, (0, .25, .7, 1), (.55, 1, 1, .45))
        for j in range(M):
            for i in range(N):
                for s in SIDES:
                    v = (j + .55) * dv; u = i * du; t0 = .55 * r.random() + .30 * ((i * 7 + j * 3) % 5) / 5; m_ = 1. if (j == 4 and i % 4 in (0, 1, 2)) or (j in (3, 5) and i % 4 == 1) else 0.; ph = r.random() * TAU; thin = 1 - .42 * v ** 2
                    for q in range(3):
                        w = ph + q * TAU / 3 + s * f * TAU * 1.15; uv.append(np.stack([u + s * la * du + .105 * fat * np.cos(w) / self.R, v + lb * dv + .010 * np.cos(w) * s], 1)); off.append(lo + .105 * fat * np.sin(w)); rad.append(.128 * fat * thin); tone.append(t0 + .15 * r.random()); motif.append(m_)
        self.uv, self.off, self.rad, self.kn = np.array(uv), np.array(off), np.array(rad), np.arange(len(uv)); wool = yarn('wool', ('#2f59a8', '#6f9bea', '#dfeafb')); self.st = Strands('stitches', len(uv), K, wool, self.rad, tone=tone, motif=motif)
        fz = 8000; self.fu = np.c_[r.random(fz) * TAU, r.random(fz) * .98]; self.fd = r.normal(size=(fz, 3)); self.fuzz = Strands('fuzz', fz, 3, wool, np.tile((.011, .010, .004), (fz, 1)), tone=.5 + .5 * r.random(fz), motif=np.zeros(fz))
        self.gu, self.gv = np.meshgrid(np.linspace(0, TAU, 44, False), np.linspace(0, 1, 18)); inner = plain('hat inside', '#27468a', .95); self.under = mesh('hat inside', np.zeros((18 * 44, 3)), grid(18, 44), inner)
        RIB = self.RIB; self.prof = np.array([(-.18, -.98), (.38, -.92), (.66, -.45), (.70, .05), (.66, .5), (.36, .98), (-.1, 1.08)]); k = np.arange(RIB * 2); self.cu = k * TAU / (RIB * 2) + r.normal(size=RIB * 2) * .012; self.cd = np.where(k % 2, -.16, .04) + r.normal(size=RIB * 2) * .035; pale = yarn('pale wool', ('#a9c0e4', '#e9f2ff', '#ffffff')); self.cuff = Strands('cuff', RIB * 2, 7, pale, np.where(k % 2, .22, .30)[:, None] * np.array((.8, 1, 1.04, 1., 1.04, 1, .8)), tone=np.where(k % 2, .0, .75) + .25 * r.random(RIB * 2), motif=np.zeros(RIB * 2))
        cv, co_, cq, ct, cr = [], [], [], [], []; rows = 6      # the ribs are columns of the same stitches
        for i in range(RIB):
            for j in range(rows):
                for s in SIDES:
                    ph = r.random() * TAU; t0 = .45 + .4 * r.random()
                    for q in range(3): w = ph + q * TAU / 3 + s * f * TAU * 1.1; cv.append(self.cu[2 * i] + (s * la * .62 * TAU / RIB) + .085 * fat * np.cos(w) / 4.9); cq.append(np.clip((j + .5 + lb) / rows, 0, 1)); co_.append(.10 + lo * .75 + .085 * fat * np.sin(w)); ct.append(t0 + .15 * r.random()); cr.append(.105 * fat)
        self.cv, self.cq, self.co_ = np.array(cv), np.array(cq), np.array(co_); self.cst = Strands('cuff stitches', len(cv), K, pale, np.array(cr), tone=np.array(ct), motif=np.zeros(len(cv)))
        self.ring = mesh('cuff inside', np.zeros((9 * 44, 3)), grid(9, 44), plain('cuff inside', '#9db6dc', .95)); n = 6000; d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; self.pd = d; self.pl = 1.18 + .34 * r.random(n); self.pj = r.normal(size=(n, 3)) * .27; self.pom = Strands('pompom', n, 4, yarn('pompom wool', ('#cddcf3', '#f6faff', '#ffffff')), np.tile((.036, .040, .040, .026), (n, 1)), tone=r.random(n), motif=np.zeros(n))
        g = 17; n = g * 34; cu_, cv_ = r.random(g) * TAU, r.random(g) ** 1.2 * .85 + .08; w = np.repeat(.4 + .8 * r.random(g), 34); self.su = np.c_[np.repeat(cu_, 34) + r.normal(size=n) * .055 * w, np.clip(np.repeat(cv_, 34) + r.normal(size=n) * .028 * w, 0, .97)]; self.sf = .34 + .16 * r.random(n) * w; self.sr = .045 + .10 * r.random(n) ** 2 * w; m = 170; self.snow = Dots('snow on the hat', n + m, MAT['loose']); self.cs = np.repeat(r.random(10) * TAU, 17) + r.normal(size=m) * .07; self.csr = .05 + .11 * r.random(m) ** 2; self.cz = r.random(m)
        self.objs = [self.st.o, self.cst.o, self.fuzz.o, self.under, self.cuff.o, self.ring, self.pom.o, self.snow.o]
    def show(self, on):
        for o in self.objs: o.hide_render = not on
    def pose(self, at, turn, tip, tipdir, taut, fold=0., wind=(0, 0, 0), wide=1., spin=0.):
        """at, turn: the middle and the way of the brim. tip: the middle of the pompom. taut: 0 fallen over, 1 pulled by the rope."""
        tipdir = unit(tipdir); p1 = np.asarray(tip, float) - tipdir * .95; p0 = np.asarray(at, float); up = turn @ V(0, 0, 1); L = max(1.2, float(np.linalg.norm(p1 - p0))); f = np.linspace(0, 1, 40)[:, None]; m0, m1 = up * L * 1.05, tipdir * L * .9
        c = (2 * f ** 3 - 3 * f ** 2 + 1) * p0 + (f ** 3 - 2 * f ** 2 + f) * m0 + (3 * f ** 2 - 2 * f ** 3) * p1 + (f ** 3 - f ** 2) * m1; t, X, Y = frames(c, turn @ V(1, 0, 0)); Y = -Y if (Y[0] @ (turn @ V(0, 1, 0))) < 0 else Y
        def on(u, v, off):
            x = np.clip(v, 0, 1) * 39; i = np.minimum(x.astype(int), 38); k = (x - i)[..., None]; C, A, B, T = (q[i] * (1 - k) + q[i + 1] * k for q in (c, X, Y, t)); v = np.clip(v, 0, 1); dome = np.sqrt(np.maximum(.02, 1 - v ** 2.3)); cone_ = 1 - .13 * v - .60 * v ** 1.9; r = dome * (1 - taut) + cone_ * taut
            r = r * (1 - .035 * taut * np.cos(9 * u + 2 * v) * v) * (1 + fold * .13 * np.sin(v * 21. + .8 * np.sin(u * 2)) * np.sin(np.pi * v) ** .5) + (1 - taut) * .035 * np.sin(3 * u + 5 * v) * v; R = self.R * r * wide
            return C + A * (np.cos(u) * (R + off))[..., None] + B * (np.sin(u) * (R * .94 + off))[..., None] + T * (off * .35)[..., None]
        u = self.uv[..., 0] + spin; self.p_st = on(u, self.uv[..., 1], self.off); a = on(self.fu[:, 0] + spin, self.fu[:, 1], np.full(len(self.fu), .30)); b = on(self.fu[:, 0] + spin + self.fd[:, 0] * .05, self.fu[:, 1] + self.fd[:, 1] * .02, .46 + .10 * np.abs(self.fd[:, 2])) + self.fd * .05; self.p_fz = np.stack([a, a * .45 + b * .55 + self.fd * .05, b], 1)
        self.p_un = on(self.gu.ravel() + spin, self.gv.ravel(), np.zeros(self.gu.size)); R = self.R * wide
        def brim(u, o, z): return p0 + (np.cos(u) * (R + o))[..., None] * X[0] + (np.sin(u) * (R * .94 + o))[..., None] * Y[0] + np.asarray(z)[..., None] * up
        pr = self.prof; h = np.linspace(0, 1, 7); self.p_cs = brim(self.cv + spin, np.interp(self.cq, h, pr[:, 0]) + self.co_, np.interp(self.cq, h, pr[:, 1])); self.p_cu = brim(self.cu[:, None] + spin, pr[None, :, 0] + self.cd[:, None], np.broadcast_to(pr[None, :, 1], (len(self.cu), 7))); q = np.linspace(0, 1, 9); o_, z_ = np.interp(q, np.linspace(0, 1, 7), pr[:, 0]), np.interp(q, np.linspace(0, 1, 7), pr[:, 1]); uu = np.linspace(0, TAU, 44, False); self.p_ri = brim(np.tile(uu, 9), np.repeat(o_ - .12, 44), np.repeat(z_ * .96, 44))
        P = np.asarray(tip, float); M = np.stack([X[-1], Y[-1], t[-1]], 1); d = self.pd @ M.T; l = self.pl[:, None]; w = np.array(wind, float); w[2] = min(w[2], .7); s = V(.12, .5, .8, 1.); self.p_po = P + (d[:, None] * s[None, :, None] + (self.pj @ M.T)[:, None] * (s ** 2)[None, :, None] + w * (s ** 2)[None, :, None] * .7) * l[:, None]
        z = self.p_po[..., 2]; self.p_po[..., 2] = np.where(z > 28.4, 28.4 + 1.1 * np.tanh((z - 28.4) / 1.1), z)      # the window of the app ends here
        g = on(self.su[:, 0] + spin, self.su[:, 1], self.sf); h = brim(self.cs, .34 + .45 * self.cz, 1.12 - .45 * self.cz ** 2); self.p_sn = np.r_[g, h]
    def push(self): self.st.pose(self.p_st); self.cst.pose(self.p_cs); self.fuzz.pose(self.p_fz); move(self.under, self.p_un); self.cuff.pose(self.p_cu); move(self.ring, self.p_ri); self.pom.pose(self.p_po); self.snow.pose(self.p_sn, np.r_[self.sr, self.csr])


class Twig:
    """An arm: a stick with an elbow of wood, a side twig, and three twigs for fingers that can close round something."""
    def __init__(self, s, mat):
        self.s = s; r = rng(30 + s); ph = r.random(6) * TAU; w = Waves(40 + s, .25, .7)
        def thick(q, a): return lerp(.40, .25, q ** .8) * (1 + .13 * math.sin(3 * a + ph[0] + 2.2 * q * TAU) * math.sin(9 * q + ph[1]) + .08 * float(w(V(math.cos(a), math.sin(a), q * 9)))) + .10 * math.exp(-((q - .5) / .035) ** 2) + .07 * math.exp(-((q - .27) / .02) ** 2) + .06 * math.exp(-((q - .78) / .02) ** 2)
        self.arm = Tube(f'arm{s}', 9., thick, mat, 64, 14, .75); self.fing = [Tube(f'finger{s}{k}', 2.2, lambda q, a, k=k: lerp((.19, .225, .19)[k], .065, q ** 1.2) * (1 + .15 * math.sin(2 * a + ph[k] + 7 * q)) + .035 * math.exp(-((q - .5) / .06) ** 2), mat, 16, 8, .25) for k in range(3)]
        self.side = Tube(f'side{s}', 1.7, lambda q, a: lerp(.15, .045, q), mat, 12, 7, .2); self.bud = Tube(f'bud{s}', .9, lambda q, a: lerp(.11, .05, q) + .06 * math.exp(-((q - .9) / .1) ** 2), mat, 10, 7, .15); self.all = [self.arm, *self.fing, self.side, self.bud]
    def pose(self, root, out, elbow, wrist, way=None, spread=1., curl=0.):
        """way: where the fingers point. spread: how far they open. curl: 0 straight, 1 closed round something."""
        s = self.s; end = np.asarray(wrist, float); self.arm.pose([root, out, elbow, end]); c, t, *_ = self.arm.at(1.); d = unit(way) if way is not None else t; n = V(0, -1, 0); u = np.cross(d, n); u = unit(u) if np.linalg.norm(u) > .2 else unit(np.cross(d, (1, 0, .2)))
        for k, f in enumerate(self.fing):
            a = R((-40, -3, 36)[k]) * spread; L = (1.75, 2.15, 1.7)[k]; b = a * (1 - 1.7 * curl) + (-.12, .10, .05)[k]; e = d * math.cos(a) + u * math.sin(a); g = d * math.cos(b) + u * math.sin(b); f.pose([c - t * .25, c + e * L * .5 + n * .25 * curl, c + e * L * .5 + g * L * .5 + n * .1 * curl])
        c1, t1, *_ = self.arm.at(.62); q = unit(np.cross(t1, n)) if np.linalg.norm(np.cross(t1, n)) > .2 else V(1, 0, 0); g = unit(t1 * .75 + q * .75 * -s); self.side.pose([c1, c1 + g * .8, c1 + g * .8 + unit(g + t1 * .5) * .85]); c2, t2, *_ = self.arm.at(.3); self.bud.pose([c2, c2 + unit(t2 * .6 + q * s) * .5, c2 + unit(t2 + q * s) * .8]); self.end = c; self.d = d; self.palm = c + d * 1.0; return self
    def push(self): [t.push() for t in self.all]


class Snowman:
    FOOT = 7.; PPU = float(os.environ.get('PPU', 7.5)); SAMPLES = 48; LOOK = float(os.environ.get('LOOK', 10))
    WINDOW = {'rope': (0, 8, 40, 40), 'free': (0, 10, 40, 42), 'floor': (0, 11, 40, 40)}
    def __init__(self):
        MAT.update(loose=snow('loose snow', rest=False, soft=False), flying=snow('flying snow', rest=False, soft=False, tint='#bdd1ee'), coal=coal(), eye=coal('eye coal', 1.), bark=bark(), lid=snow('lid', rest=False, soft=False)); (co, faces), hollow = shape(); print('SKIN', len(co)); self.hollow = hollow
        near = lambda z, a, b: ss(z, a, b); self.m = m = {'base': Lump((0, 0, HB), size=7.), 'mid': Lump((0, 0, HM), size=5.5), 'head': Lump((0, 0, HH), size=4.)}
        self.skin = k = Skin('snowman', (co, faces), snow('snow'), m, {'mid': lambda p: near(p[:, 2], 4.7, 6.3) * (1 - near(p[:, 2], 12.4, 13.7)), 'head': lambda p: near(p[:, 2], 12.4, 13.7)}, 14); paint(k.o, 'hollow', hollow); paint(k.o, 'wet', np.zeros(len(co)))
        self.sock = {s: self.stick(V(5.1 * s, -1.5, 10.6)) for s in SIDES}; self.arms = {s: Twig(s, MAT['bark']) for s in SIDES}; self.grains(); self.hat = Hat(); self.table = {}
        r = rng(9); self.eyes = {}
        for s in SIDES: e = Eye(f'eye{s}', .92, MAT['eye'], MAT['lid'], ((-.36, .40, .24), (.30, -.30, .10)), .10); e.o.data = lump(f'coal eye {s}', (.92, .62, .97), MAT['eye'], 60, 11 + s).data; self.eyes[s] = e
        self.lash = {s: Tube(f'lash{s}', 2., lambda q, a: .15 * math.sin(math.pi * clamp(q, .06, .94)) ** .5, MAT['coal'], 20, 8, .3) for s in SIDES}
        for o in [o for o in bpy.data.objects if o.name.startswith('coal eye')]: bpy.data.objects.remove(o)
        self.bits = [lump(f'mouth coal {i}', V(.43, .34, .42) * (1 + .15 * r.random()), MAT['coal'], 15, 60 + i) for i in range(5)]; self.buttons = [(lump(f'button {i}', (.70, .45, .66), MAT['coal'], 18, 80 + i), k.spot(*p)) for i, p in enumerate(((.35, 12.0), (.5, 9.4), (.35, 6.8)))]
        self.mouth = Mouth(k, 0, MOUTH, '#51739f', inside='#20304f', tongue='#b06a86', lift=.03, line=.13, coat=0); prof_ = lambda q: float(np.interp(q, (0, .08, .22, .5, .8, .95, 1.), (.80, 1.06, 1.05, .74, .36, .16, .05)))
        ph = rng(6).random(9) * TAU; self.carrot = Tube('carrot', 5.4, lambda q, a: prof_(q) * (1 + .035 * math.sin(2 * a + ph[0] + 3 * q) + .02 * math.sin(5 * a + ph[1])) - .05 * prof_(q) * max(0, math.sin(q * 34 + .6 * math.sin(a + ph[2]))) ** 6, carrot(), 56, 22, .5); hole = Tree('hole'); hole.set(Base_Color=lin('#5f86b8'), Roughness=.9, Alpha=hole.step(attr(hole, 'edge'), 1., .7)); self.hole = Patch(k, *NOSE, .85, .8, hole.mat, lift=.03)
        self.crumb = Dots('crumbs', 110 * CLUMP, MAT['flying']); r = rng(77); self.clump = r.normal(size=(110, CLUMP, 3)); self.clump *= (.62 / np.linalg.norm(self.clump, axis=2))[..., None]; self.clump[:, 0] *= .2; self.clump_r = np.r_[[.74], .34 + .26 * r.random(CLUMP - 1)][None] * (.85 + .3 * r.random((110, CLUMP))); self.things(); self.moves()
    def stick(self, p):
        """The place on the skin nearest to a point, for something that is stuck in the snow."""
        hit, _, i, _ = self.skin.tree.find_nearest(tuple(p)); return self.skin.bind(np.array(hit)[None], [i])

    def grains(self):
        """Loose grains all over him, more of them in the hollows and round the twigs, and flakes that glitter when they turn."""
        k = self.skin; r = rng(2); tri = k.tri; a, b, c = (k.rest[tri[:, i]] for i in range(3)); area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; mid = (a + b + c) / 3; hol = self.hollow[tri].mean(1); w = area * (.55 + 1.6 * hol) * np.where(mid[:, 1] > 2.5, .4, 1.); 
        for s in SIDES: p = k.place(self.sock[s])[0][0]; w = w * (1 + 9 * np.exp(-(np.linalg.norm(mid - p, axis=1) / .8) ** 2))
        for x, z, q in ((EYE[0], EYE[1], 1.05), (-EYE[0], EYE[1], 1.05), (*NOSE, 0.)): w = w * np.where((np.hypot(mid[:, 0] - x, mid[:, 2] - z) < q) & (mid[:, 1] < 0), .0, 1.)
        def some(n, w): i = r.choice(len(tri), n, p=w / w.sum()); u = r.random((n, 2)); f = u.sum(1) > 1; u[f] = 1 - u[f]; b = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); return tri[i], b
        n = int(os.environ.get('GRAINS', 26000)); self.gs = some(n, w); q = r.random(n); self.gr = .030 + .040 * r.random(n) + .10 * q ** 12; self.gl = self.gr * (r.random(n) * .9 - .45); at = np.einsum('ijk,ij->ik', k.rest[self.gs[0]], self.gs[1]); hollow = np.einsum('ij,ij->i', self.hollow[self.gs[0]], self.gs[1]); self.grain = Dots('grains', n, snow('grain', soft=False), rest=at, hollow=np.clip(hollow * .8 + .25 * (r.random(n) - .5), 0, 1), wet=np.zeros(n)); self.under = at[:, 2] > 19.2
        n = 2600; self.fs = some(n, area * np.where(mid[:, 1] > 1., .1, 1.)); self.fn = r.normal(size=(n, 3)) * .55; T = Tree('glitter'); g = attr(T, 'glow'); T.set(Base_Color=lin('#ffffff'), Roughness=.3); T.emit(lin('#f4faff'), T.mul(g, 3.2)); self.flakes = Dots('glitter', n, T.mat, glow=np.zeros(n)); self.fr = .05 + .06 * r.random(n)
    def things(self):
        """What he holds: a snowball, an ice lolly, a slab of ice and an icicle, drops of water, a snowflake, his breath."""
        co, f = melt('ball', [((0, 0, 0), (1, 1, 1))], voxel=.09, smooth=2, rings=40); far = packed(1., 5, pats=12, deep=.12); n = co / np.linalg.norm(co, axis=1)[:, None]; w = Waves(12, .5, 1.4); self.ball = mesh('snowball', n * (1 + .05 * w(n * 1.5) + (far(n) - 1) * .3)[:, None], f, snow('ball snow', rest=False, tint='#dbe8f8')); self.ball.hide_render = True
        self.phones = Phones(4.75, HH + .1, HH + 5.6, (0, 0, 0), cup=1.95, y=-.2); self.flake = Flake(1.75); self.puff = Puff(9); water = Tree('water'); water.set(Base_Color=lin('#8fc4f2'), Roughness=.06, Coat_Weight=1., Coat_Roughness=.02, Specular_IOR_Level=.9); water.emit(lin('#6aa9e6'), .12); self.drops = [ball(f'drop{i}', 1., water.mat, segments=24) for i in range(3)]
        T = Tree('lolly', rest=True); n = T.tex('ShaderNodeTexNoise', 2.4).outputs['Fac']; c = T.mix(T.step(T.z, 1.5, 2.3), lin('#ff4f6d'), lin('#ff9a4a')); T.bump(n, .3, .06); T.set(Base_Color=T.mix(T.mul(T.step(n, .5, .72), .55), c, lin('#ffe3e6')), Roughness=.28, Coat_Weight=.5, Coat_Roughness=.12, Subsurface_Weight=.4, Subsurface_Radius=(1., .4, .4), Subsurface_Scale=.4); self.lolly = Tube('lolly', 4.4, lambda q, a: (1.12 * min(1., (max(0., q) / .06 + .02) ** .5) * min(1., (max(0., 1 - q) / .10 + .01) ** .5)) * (1 - .06 * max(0, math.cos(2 * a)) ** 3), T.mat, 44, 28, .1); self.lstick = Tube('lolly stick', 2.4, lambda q, a: .20 if 0 < q < 1 else .02, plain('stick', '#e2c08d', .7, bump=.3), 8, 10, .1)
        ice = Tree('ice'); n = ice.tex('ShaderNodeTexNoise', .8).outputs['Fac']; edge = ice.add(ice.step(ice.abs(ice.x), 1.9, 2.5), ice.step(ice.abs(ice.z), 1.3, 1.9)); c = ice.mix(ice.step(n, .35, .7), lin('#2f7fca'), lin('#7cbcf0')); vein = ice.tex('ShaderNodeTexVoronoi', .55, feature='DISTANCE_TO_EDGE').outputs['Distance']; c = ice.mix(ice.mul(ice.step(vein, .05, .0), .55), c, lin('#d9f0ff')); ice.set(Base_Color=ice.mix(ice.mul(edge, .75), c, lin('#cfeaff')), Roughness=.42, Coat_Weight=.25, Coat_Roughness=.22, Specular_IOR_Level=.5); self.slab = solid('slab', [ice.mat], [('card', 0, (0, 0, 0), (2.55, .34, 1.95), one)]); mark = plain('mark', '#ffffff', .8); mark.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 1, 1, 1); mark.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .5; self.lines = [solid(f'line{i}', [mark], [('ball', 0, (1., 0, 0), (1., .08, .17), one)]) for i in range(3)]
        self.icicle = Tube('icicle', 3.4, lambda q, a: lerp(.34, .04, q ** .8) * (1 + .12 * math.sin(q * 26)), ice.mat, 26, 10, .1); self.props_ = [self.ball, self.slab, *self.lines, *self.drops, self.phones.o, self.flake.o, self.lolly.o, self.lstick.o, self.icicle.o]


MAT = {}; CLUMP = 6      # a crumb is a few grains stuck together, not a bead
from moves import *
from heads import head_
for f in (moves, pose, push, prep, place, extras, crumbs, burst, own, world): setattr(Snowman, f.__name__, f)
Snowman.head = head_; Snowman.rows = lambda self: self.table; Snowman.TABLE = TABLE
if __name__ == '__main__':
    import traceback
    def newest(): return max(os.path.getmtime(os.path.join(HERE, f)) for f in os.listdir(HERE) if f.endswith('.py'))
    def again(wait):
        """Looks: while the pictures are made they are looked at, and the scripts repaired. If something is new at the end, or
        within a moment, the same place in the queue is used for another round with the new scripts."""
        t0 = time.time()
        while newest() <= STAMP:
            if time.time() - t0 > wait: return
            time.sleep(1)
        time.sleep(1.5); print('ROUND', flush=True); [sys.modules.pop(m, None) for m in ('stuff', 'moves', 'acts', 'heads')]; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type not in ('LIGHT', 'CAMERA')]; [bpy.data.materials.remove(m) for m in list(bpy.data.materials)]
        try: MAT.clear()
        except NameError: pass
        exec(compile(open(__file__, encoding='utf-8').read(), __file__, 'exec'), dict(__name__='__main__', __file__=__file__))
    todo = os.path.join(HERE, 'todo.py'); looks = 'look' in sys.argv and os.path.exists(todo) and (not os.environ.get('PLAIN') or os.path.exists(os.path.join(HERE, 'goon'))); STAMP = newest(); wait = 45
    try:
        who = Snowman()
        if looks: exec(compile(open(todo, encoding='utf-8').read(), todo, 'exec'), globals())
        else: director.run(who)
    except Exception: traceback.print_exc(file=sys.stdout); print('BROKE', flush=True); wait = 100
    if looks: again(wait)
