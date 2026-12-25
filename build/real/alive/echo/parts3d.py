"""What only a bat needs: thin sheets with veins that let light through, wings that roll round the body, ears, toes, rings, drops.
A wing is drawn flat, as bones with angles in a plane, and that plane is then rolled round the body or opened out. So a bone
keeps its length however she folds, and the coat and the open wing are the same skin."""
from body import *

cos_, sin_ = (lambda a: np.cos(np.radians(a))), (lambda a: np.sin(np.radians(a)))


# ---------------------------------------------------------------- veins, worked out once on the flat skin
def grow(roots, seed=3, wiggle=16., fork=.16, step=.35, shrink=.985):
    """Branching lines from (x, y, direction in degrees, width, length). Gives back segments (x0, y0, x1, y1, width)."""
    r = np.random.default_rng(seed); out = []; todo = [(*q, 0) for q in roots]
    while todo:
        x, y, d, w, L, deep = todo.pop()
        while L > 0 and w > .025:
            d += r.normal() * wiggle; x2, y2 = x + step * math.cos(R(d)), y + step * math.sin(R(d)); out.append((x, y, x2, y2, w)); x, y = x2, y2; L -= step; w *= shrink
            if deep < 3 and r.random() < fork: a = r.choice((-1, 1)) * r.uniform(28, 55); todo.append((x, y, d + a, w * .68, L * r.uniform(.4, .8), deep + 1)); d -= a * .25; w *= .92
    return np.array(out)


def veined(p, seg, soft=.09):
    """How much of a vein is at each flat point p."""
    best = np.zeros(len(p))
    for part in np.array_split(seg, max(1, len(seg) // 60)):
        a, b, w = part[:, :2], part[:, 2:4], part[:, 4]; d = b - a; q = p[:, None] - a[None]; k = np.clip((q * d).sum(2) / np.maximum(1e-9, (d * d).sum(1)), 0, 1); far = np.linalg.norm(q - k[..., None] * d[None], axis=2)
        best = np.maximum(best, (np.clip(1 - (far - w) / soft, 0, 1) * np.minimum(1, w / .11)).max(1))
    return best


# ---------------------------------------------------------------- tubes: bones, toes, claws, rims, rings
class Tubes:
    def __init__(self, name, material, count, n, m=10, ref=(.1, 1, .15)):
        i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij'); f = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m], -1).reshape(-1, 4)
        self.o = mesh(name, np.zeros((count * n * m, 3)), np.concatenate([f + k * n * m for k in range(count)]), material); a = np.linspace(0, TAU, m, False); self.c, self.s, self.ref, self.n = np.cos(a), np.sin(a), V(*ref), n
    def pose(self, lines, radii):
        L = np.asarray(lines, float); t = np.gradient(L, axis=1); t /= np.maximum(1e-9, np.linalg.norm(t, axis=2))[..., None]; u = np.cross(t, self.ref); u /= np.maximum(1e-6, np.linalg.norm(u, axis=2))[..., None]; v = np.cross(t, u); r = np.broadcast_to(np.asarray(radii, float), L.shape[:2])[..., None, None]
        self.co = (L[:, :, None] + (u[:, :, None] * self.c[None, None, :, None] + v[:, :, None] * self.s[None, None, :, None]) * r).reshape(-1, 3); self.o.hide_render = False
    def hide(self): self.o.hide_render = True
    def push(self):
        if not self.o.hide_render: move(self.o, self.co)


def bow(a, b, c, n):
    """A soft curve from a over b to c."""
    t = np.linspace(0, 1, n)[:, None]; a, b, c = (np.asarray(q, float) for q in (a, b, c)); return (1 - t) ** 2 * a + 2 * t * (1 - t) * (2 * b - (a + c) / 2) + t * t * c


# ---------------------------------------------------------------- skin that light comes through
def sheet(name, front, back, light, share=.45, rough=.45, bump=.25, coat=.12, fine=9.):
    """front, back, light: colours (functions of the Tree) of the two sides and of the light that comes through it."""
    T = Tree(name, rest=True); g = T.n.new('ShaderNodeNewGeometry'); c = T.mix(g.outputs['Backfacing'], back(T), front(T)); vein = attr(T, 'vein')
    wrinkle = T.tex('ShaderNodeTexNoise', fine).outputs['Fac']; cell = T.tex('ShaderNodeTexVoronoi', fine * .55, feature='DISTANCE_TO_EDGE').outputs['Distance']
    T.bump(T.add(T.add(T.mul(wrinkle, .5), T.mul(T.step(cell, 0., .16), .4)), T.mul(vein, .8)), bump, .05); T.set(Base_Color=c, Roughness=rough, Coat_Weight=coat, Coat_Roughness=.3, Sheen_Weight=.15, Sheen_Roughness=.4)
    t = T.n.new('ShaderNodeBsdfTranslucent'); T.put(t.inputs['Color'], light(T)); m = T.n.new('ShaderNodeMixShader'); m.inputs[0].default_value = share; T.t.links.new(T.bsdf.outputs[0], m.inputs[1]); T.t.links.new(t.outputs[0], m.inputs[2]); T.t.links.new(m.outputs[0], T.out.inputs['Surface']); return T.mat


class Sheet(Skin):
    """A thin skin whose points are worked out by a function. Fur can ride on both of its sides."""
    def __init__(self, name, co, faces, material):
        if normals(co, np.concatenate([faces[:, (0, 1, 2)], faces[:, (0, 2, 3)]]))[:, 1].mean() < 0: faces = faces[:, ::-1]
        super().__init__(name, (co, faces), material)
    def other(self):
        """The same skin seen from its other side."""
        me = self
        class Other:
            name = me.name + ' in'; rest = me.rest; faces = me.faces; tri = me.tri[:, ::-1]; restn = -me.restn; riders = me.riders
            now = property(lambda s: me.now); n = property(lambda s: -me.n)
        return Other()


def grid(nu, nv, start=0): i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); return start + np.stack([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1], -1).reshape(-1, 4)


# ---------------------------------------------------------------- the wing
NAMES = ('hum', 'fore', 'd3', 'd4', 'd5', 'c3', 'c4', 'c5', 'l3', 'l4', 'l5', 'phi', 'kap', 'bil', 'gap', 'thumb', 'out', 'scallop')
AT = {k: i for i, k in enumerate(NAMES)}
BASE = dict(hum=0, fore=0, d3=-80, d4=-83, d5=-87, c3=0, c4=0, c5=0, l3=1, l4=1, l5=1, phi=0, kap=0, bil=0, gap=0, thumb=60, out=0, scallop=.17)
def wing(old=None, **k):
    v = np.array([float(BASE[n]) for n in NAMES]) if old is None else np.array(old, float)
    for n, x in k.items(): v[AT[n]] = x
    return v
def plus(v, **k):
    v = np.array(v, float)
    for n, x in k.items(): v[AT[n]] += x
    return v
GROUP = np.array([0, 0, 1, 2, 3, 1, 2, 3, 1, 2, 3, 0, 0, 0, 0, 0, 0, 0])
def between(a, b, arm, f3=None, f4=None, f5=None):
    """From wing a to wing b: the arm and each finger may be at another stage of the way."""
    k = np.array([arm, *(arm if f is None else f for f in (f3, f4, f5))])[GROUP]; return a + (b - a) * k


class Wing:
    LH, LF, LD = 4.6, 7.6, (13.4, 11.6, 9.8); S = V(3.2, .9, 3.0); K = 48
    HOOD = (5.45, 2.4)      # where the wings leave the muzzle out when she sleeps: the height, and half of how high the opening is
    PUSH = (5., 9.)         # how far round her the skin begins to give way, and where it gives way fully
    SIDE = (V(3.2, .9, 3.0), V(3.95, .9, .2), V(3.1, .9, -3.2))
    def __init__(self, s, skin, bone, claw, flat):
        self.s = s; self.sizes = dict(A=(26, 70), B=(26, 70), C=(84, 76), P=(44, 16)); k = 0; faces = []
        for nu, nv in self.sizes.values(): faces.append(grid(nu, nv, k)); k += nu * nv
        self.uv = {n: np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing='ij') for n, (a, b) in self.sizes.items()}; self.wide = None; self.flat = flat; L, n = self.lay(flat, -8.); self.wide = self.gaps
        L, n = self.lay(flat, -8.); co = np.stack([s * (self.S[0] + L[:, 0]), np.full(len(L), self.S[1]) + 0 * n, L[:, 1]], 1); self.sheet = Sheet(f'wing{s}', co, np.concatenate(faces), skin); self.rest = L
        E, W = self.arm[self.elbow], self.arm[-1]; T = [f[-1] for f in self.fingers]; roots = []
        for (nu, nv), name in zip(self.sizes.values(), self.sizes): pass
        aim = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); mid = lambda a, b, k: a + (b - a) * k
        roots += [(*W, aim(W, mid(T[0], T[1], .45)), .15, 10), (*W, aim(W, mid(T[1], T[2], .55)), .15, 9)]
        for k, q in ((.18, -100), (.40, -88), (.62, -96), (.82, -84), (.97, -100)): p = self.arm[int(k * (len(self.arm) - 1))]; roots.append((*p, q, .16, 9.5))
        ve = veined(L, grow(roots, 5 + s, fork=.2)); near = np.min([np.min(np.linalg.norm(L[:, None] - b[None, ::3], axis=2), axis=1) for b in (self.arm, *self.fingers)], axis=0)
        paint(self.sheet.o, 'vein', ve); paint(self.sheet.o, 'near', ss(near, 1.1, .1)); paint(self.sheet.o, 'root', ss(L[:, 0], 3.6, .2))
        self.bones = Tubes(f'bones{s}', bone, 4, self.K, 12); self.claw = Tubes(f'thumb{s}', claw, 1, 16, 10); q = np.linspace(0, 1, self.K); knob = lambda c, w, h: h * np.exp(-((q - c) / w) ** 2)
        self.radii = np.stack([lerp(.60, .34, q) + knob(self.LH / (self.LH + self.LF), .05, .14) + knob(1, .05, .16), *(lerp(.29, .09, q ** .8) + knob(.42, .025, .07) + knob(.73, .025, .05) for _ in range(3))])

    # ---- the flat drawing: (a, z), a = how far out from the side of the body along the skin, z = up
    def lay(self, v, ankle):
        g = dict(zip(NAMES, v)); S = V(0, self.S[2]); E = S + self.LH * V(cos_(g['hum']), sin_(g['hum'])); W = E + self.LF * V(cos_(g['fore']), sin_(g['fore'])); n = 60; k = self.LH / (self.LH + self.LF); q = np.linspace(0, 1, n)
        arm = np.where((q < k)[:, None], S + (E - S) * (q / k)[:, None], E + (W - E) * ((q - k) / (1 - k))[:, None]); w = np.exp(-.5 * (np.arange(-6, 7) / 2.4) ** 2); w /= w.sum(); full = np.r_[arm[:1] + (arm[:1] - arm[6:0:-1]), arm, 2 * arm[-1:] - arm[-2:-8:-1]]; arm = np.stack([np.convolve(full[:, i], w, 'valid') for i in range(2)], 1); self.arm = arm; self.elbow = int(k * (n - 1)); self.fingers = []
        for d, c, l, L in zip((g['d3'], g['d4'], g['d5']), (g['c3'], g['c4'], g['c5']), (g['l3'], g['l4'], g['l5']), self.LD): s = np.linspace(0, L * l, self.K); a = d + c * s; h = s[1] - s[0]; self.fingers.append(W + np.r_[np.zeros((1, 2)), np.cumsum(np.stack([(cos_(a[1:]) + cos_(a[:-1])) / 2, (sin_(a[1:]) + sin_(a[:-1])) / 2], 1) * h, axis=0)])
        F = self.fingers; out, push, gaps = [], [], []; line = lambda c, x: np.stack([np.interp(x, np.linspace(0, 1, len(c)), c[:, i]) for i in range(2)], -1); sc = g['scallop']
        for i, name in ((0, 'A'), (1, 'B')):
            u, w_ = self.uv[name]; dip = 4 * u * (1 - u); x = w_ * (1 - sc * dip * (.6 + .4 * dip)); a, b = line(F[i + 1], x), line(F[i], x); P = a + (b - a) * u[..., None]; far = np.linalg.norm(b - a, axis=2); gaps.append(far); was = far if self.wide is None else self.wide[i]; slack = np.clip(1 - far / np.maximum(.05, was), 0, 1)
            out.append(P); push.append(dip * (g['bil'] * .26 * far * np.minimum(1, w_ * 1.8) - .30 * slack * w_) + .15 * slack * np.sin(TAU * 2.5 * u) * np.minimum(1, w_ * 3))
        u, w_ = self.uv['C']; A, T5 = V(0, ankle), F[2][-1]; far = float(np.linalg.norm(T5 - A)); side = np.stack([0 * w_, S[1] + (A[1] - S[1]) * w_], -1); t = A + (T5 - A) * u[..., None]; up = unit(V(-(T5 - A)[1], (T5 - A)[0])); up = up if up @ (W - A) > 0 else -up; t = t + up * (4 * u * (1 - u) * far * sc * .95)[..., None]
        U, X = u[..., None], w_[..., None]; P = (1 - X) * line(arm, u) + X * t + (1 - U) * side + U * line(F[2], w_) - ((1 - U) * (1 - X) * S + U * (1 - X) * W + (1 - U) * X * A + U * X * T5); out.append(P); wide = np.linalg.norm(line(F[2], w_) - side, axis=2); gaps.append(wide); was = wide if self.wide is None else self.wide[2]; slack = np.clip(1 - wide / np.maximum(.05, was), 0, 1); dip = 4 * u * (1 - u)
        push.append(dip * np.minimum(1, w_ * 2.2) * (g['bil'] * .20 * wide) + slack * dip * np.sqrt(np.maximum(0, w_)) * (.17 * np.sin(TAU * (3.2 * u + .55 * w_)) + .10 * np.sin(TAU * (6.1 * u - .8 * w_ + .3))))
        u, w_ = self.uv['P']; lead = S + (W - S) * u[..., None]; Em = arm[self.elbow]; foot = S + (W - S) * float((Em - S) @ (W - S)) / max(1e-6, float((W - S) @ (W - S))); lead = lead + (Em - foot) * (4 * u * (1 - u) * .42)[..., None]; a = line(arm, u); out.append(a + (lead - a) * w_[..., None]); push.append(4 * u * (1 - u) * w_ * g['bil'] * .5); self.gaps = gaps; self.g = g
        return np.concatenate([p.reshape(-1, 2) for p in out]), np.concatenate([p.ravel() for p in push])

    def roll(self, a, z, n, g):
        """The flat drawing, rolled round her: phi is the way it starts off (0 out to the side, 90 towards you), kap how it bends on."""
        x = np.arange(-6, 46, .1); phi = np.radians(g['phi'] + g['kap'] * np.maximum(0, x)); X = np.cumsum(np.cos(phi)) * .1; Y = -np.cumsum(np.sin(phi)) * .1; X -= np.interp(0, x, X); Y -= np.interp(0, x, Y); f = np.interp(a, x, phi); return np.stack([self.S[0] + np.interp(a, x, X) + np.sin(f) * n, self.S[1] + np.interp(a, x, Y) + np.cos(f) * n, z], -1)

    def pose(self, v, body, ankle, solids, knee):
        """body: the Lump it grows from. ankle: where that foot is. solids: (middle, turn, radii) of what the skin may not go into."""
        s = self.s; m = np.diag((s, 1., 1.)); S3 = body(self.S * (s, 1, 1)); Rt = body.turn; world = lambda p: S3 + (p - self.S) @ m @ Rt.T; az = float((Rt.T @ (np.asarray(ankle, float) - S3))[2]) + self.S[2]; L, n = self.lay(v, az); g = self.g; n = n + g['out']
        def gapped(p, hem=0.):
            if g['gap']: p = p.copy(); p[:, 0] -= g['gap'] * np.exp(-np.abs((p[:, 1] - self.HOOD[0]) / self.HOOD[1]) ** 2.6) * ss(p[:, 0], *self.PUSH)
            return p
        L = gapped(L); P = world(self.roll(L[:, 0], L[:, 1], n, g)); nu, nv = self.sizes['C']; k0 = sum(a * b for a, b in (self.sizes['A'], self.sizes['B'])); q = np.linspace(0, 1, nv); zs = self.S[2] + (az - self.S[2]) * q
        pts = np.array([body(p * (s, 1, 1)) for p in self.SIDE] + [np.asarray(knee, float) + Rt @ V(s * .55, .45, 0), np.asarray(ankle, float) + Rt @ V(-s * .1, .35, .3)]); kz = min(float((Rt.T @ (np.asarray(knee, float) - S3))[2]) + self.S[2], -3.6); at_ = np.array([self.S[2], .2, -3.2, kz, min(az, kz - .4)]); goal = np.stack([np.interp(-zs, -at_, pts[:, i]) for i in range(3)], 1); off = goal - world(self.roll(0 * zs, zs, 0 * zs, g)); u = np.linspace(0, 1, nu); P[k0:k0 + nu * nv] += ((1 - u)[:, None, None] ** 1.7 * off[None]).reshape(-1, 3)
        def clear(p, a, more=0.):
            k = ss(a, .4, 2.4)[:, None]
            for c, t, r in solids:
                q_ = (p - c) @ t / (np.asarray(r) + more); d = np.linalg.norm(q_, axis=1); e = .5 * (d + 1 + np.sqrt((d - 1) ** 2 + .004)); p = p + k * (((q_ * (e / np.maximum(d, 1e-6))[:, None]) * (np.asarray(r) + more)) @ t.T + c - p)
            return p
        P = clear(P, L[:, 0]); self.sheet.pose(P); lines = []
        for c in (self.arm, *self.fingers): c = np.stack([np.interp(np.linspace(0, 1, self.K), np.linspace(0, 1, len(c)), c[:, i]) for i in range(2)], 1); c = gapped(c); lines.append(clear(world(self.roll(c[:, 0], c[:, 1], np.full(len(c), g['out'] + .06), g)), c[:, 0], .08))
        self.bones.pose(lines, self.radii); w = lines[0][-1]; c = self.arm[-1]; a = np.radians(g['thumb']); tip = c + 1.75 * V(math.cos(a), math.sin(a)); far = world(self.roll(np.array([c[0], tip[0]]), np.array([c[1], tip[1]]), np.array([g['out'] + .1, g['out'] + .75]), g)); d = far[1] - far[0]; mid = w + d * .55 + Rt @ V(0, -.35, 0); end = w + d; self.claw.pose([bow(w, mid, end, 16)], [np.interp(np.linspace(0, 1, 16), (0, .5, .62, 1), (.3, .25, .2, .03))]); self.wrist = w; self.tip = end; self.ends = [l[-1] for l in lines]
    def push(self): self.sheet.push(); self.bones.push(); self.claw.push()


# ---------------------------------------------------------------- the ear
class Ear:
    """A cupped leaf of skin, thin enough to glow. It turns by itself, bends at the tip and comes after the head."""
    NU, NT, LONG = 45, 60, 8.2
    def __init__(self, s, skin, rim, base):
        self.s, self.base = s, V(*base); u, t = np.meshgrid(np.linspace(-1, 1, self.NU), np.linspace(0, 1, self.NT), indexing='ij'); self.u, self.t = u, t; self.wide = np.interp(t, (0, .12, .3, .48, .66, .82, .93, 1), (1.25, 1.75, 2.2, 2.1, 1.58, .92, .42, .03)); w = np.exp(-.5 * (np.arange(-4, 5) / 1.8) ** 2); w /= w.sum()
        self.wide = np.stack([np.convolve(np.pad(r, 4, mode='edge'), w, 'valid') for r in self.wide]); self.cup = np.interp(t, (0, .25, .55, 1), (118, 82, 50, 22)); flat = np.stack([(u * self.wide).ravel(), (t * self.LONG).ravel()], 1); co = self.local(V(0, 0, 0, 0, 0)); self.sheet = Sheet(f'ear{s}', co, grid(self.NU, self.NT), skin); seg = grow([(0, .3, 90, .19, 8), (-.7, .3, 106, .15, 6), (.7, .3, 74, .15, 6), (-1.1, .9, 100, .1, 3), (1.1, .9, 80, .1, 3)], 11 + s, wiggle=8, fork=.24)
        paint(self.sheet.o, 'vein', veined(flat, seg)); paint(self.sheet.o, 'edge', np.abs(u).ravel()); paint(self.sheet.o, 'high', t.ravel()); self.rim = Tubes(f'rim{s}', rim, 1, 2 * self.NT - 1, 8)
    def local(self, v):
        """v: lean (out), nod (forward), turn (its mouth out to the side), tip (how far the tip bends sideways) and tip2 (forward), in degrees."""
        s = self.s; u, t = self.u, self.t; th = np.radians(self.cup); top = np.where(self.cup > 90, 1, np.sin(np.minimum(th, math.pi / 2))); x = self.wide * np.sin(u * th) / top; f = -self.wide * (1 - np.cos(u * th)) / top * .9 + .5; f = f + .09 * np.sin(TAU * 7 * t) * ss(t, .12, .25) * ss(t, .8, .6) * (1 - u ** 2); g = t * self.LONG
        w = np.radians(v[2] * s); x, f = x * math.cos(w) - f * math.sin(w), x * math.sin(w) + f * math.cos(w); out = .55 * np.sin(t * math.pi * .9) * s; side, fwd = np.radians(v[3] + 9 * s), np.radians(v[4]); x = x + out + self.LONG * np.sin(side) * t ** 2.2 * .55; f = f - self.LONG * np.sin(fwd) * t ** 2.2 * .55; g = g - self.LONG * (2 - np.cos(side) - np.cos(fwd)) * t ** 2 * .5
        return np.stack([x, f, g], -1).reshape(-1, 3) @ (ry(v[0] * s) @ rx(v[1])).T
    def pose(self, v, head, size=1.): p = self.local(v) * size; self.sheet.pose(head(self.base) + p @ head.turn.T); q = self.sheet.now.reshape(self.NU, self.NT, 3); self.rim.pose([np.concatenate([q[0], q[-1][-2::-1]])], [np.full(2 * self.NT - 1, .10 * size)])
    def push(self): self.sheet.push(); self.rim.push()


# ---------------------------------------------------------------- the feet
class Foot:
    """Four toes and their claws: flat on the floor, closed round the rope, or hanging loose."""
    def __init__(self, s, skin, claw): self.s = s; self.toes = Tubes(f'toes{s}', skin, 5, 14, 10, (1, .2, .15)); self.claws = Tubes(f'claws{s}', claw, 4, 10, 8, (1, .2, .15))
    def pose(self, ankle, hold=0., stand=0., turn=one, curl=.3):
        """hold: 1 closed round the rope at the ankle's height. stand: 1 flat on the floor. Otherwise loose."""
        s = self.s; a = np.asarray(ankle, float); lines, claws = [], []
        for i in range(4):
            q = (i - 1.5) / 1.5; loose = [turn @ V(*p) for p in ((q * .30, -.1, -.2), (q * .62, -.35, -.85), (q * .80, -.55 - .7 * curl, -1.45 + .5 * curl), (q * .85, -.45 - 1.0 * curl, -2.0 + .9 * curl))]; w = R(38 * q); d = V(math.sin(w), -math.cos(w), 0); flat = [turn @ p for p in (V(q * .3, -.1, -.20), d * .75 + V(0, 0, -.16), d * 1.35 + V(0, 0, -.38), d * 1.85 + V(0, 0, -.52))]
            z = -.62 + .42 * i; ring = [V(s * .02, .05, z * .7), V(-s * .35, -.62, z), V(-s * 1.0, -.62, z - .06), V(-s * 1.35, -.05, z - .1)]; p = [l + (f - l) * stand for l, f in zip(loose, flat)]; p = [l + (h - l) * hold for l, h in zip(p, ring)]; lines.append(a + bow(p[0], p[1], p[2], 14)); claws.append(a + bow(p[2], (p[2] + p[3]) / 2 + (p[2] - p[1]) * .16, p[3], 10))
        lines.append(np.linspace(a + turn @ V(0, .1, .35), a + turn @ V(0, -.15, -.2), 14)); t = np.linspace(0, 1, 14); self.toes.pose(lines, [np.where(t < .5, .27, .25)] * 4 + [lerp(.42, .40, t)]); self.claws.pose(claws, [np.linspace(.17, .02, 10)] * 4)
    def push(self): self.toes.push(); self.claws.push()


class Drops:
    """Water that flies off. Each one: when it leaves (0 to 1), from where, how fast."""
    def __init__(self, name, material, count):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1); self.b = np.array([v.co[:] for v in bm.verts]); bm.verts.index_update(); f = [[v.index for v in q.verts] for q in bm.faces]; bm.free(); f = np.array([(q + q[-1:])[:4] for q in f]); n = len(self.b); me = bpy.data.meshes.new(name); me.from_pydata(np.zeros((count * n, 3)).tolist(), [], [[i + k * n for i in dict.fromkeys(q)] for k in range(count) for q in f.tolist()]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); self.o = bpy.data.objects.new(name, me); S.collection.objects.link(self.o); me.materials.append(material); self.o.hide_render = True; self.count = count
    def hide(self): self.o.hide_render = True
    def pose(self, at_, size, way=None):
        """Round drops at these places; way stretches them along their flight."""
        p = np.asarray(at_, float); r = np.asarray(size, float)[:, None, None]; q = self.b[None] * r
        if way is not None: w = np.asarray(way, float); l = np.linalg.norm(w, axis=1); d = w / np.maximum(1e-6, l)[:, None]; k = np.minimum(1.2, l * .03); q = q + (q @ d[..., None]) * d[:, None] * k[:, None, None]
        self.co = (p[:, None] + q).reshape(-1, 3); self.o.hide_render = not (r > .01).any()
    def push(self):
        if not self.o.hide_render: move(self.o, self.co)
