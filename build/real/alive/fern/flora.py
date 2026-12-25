"""Leaves, petals, roots and drops. A leaf is one thin sheet with real veins that light shines through. Its middle line is a
chain of points; every point chases the place where it should be on a spring of its own, stiff at the stalk and soft at the
tip, so a movement of the body runs out into the leaf and swings past the end of it."""
from body import *
from keep import folder


def kept(name, key, make):
    """The result of slow work (a tuple of arrays), kept on the disk for the next start, in the folder for renders."""
    import hashlib, os, time
    f = os.path.join(folder('fern'), name + '-' + hashlib.md5(repr(key).encode()).hexdigest()[:12] + '.npz')
    if not os.path.exists(f): t = time.time(); r = make(); np.savez(f, *r); print('MADE %s %.0fs' % (name, time.time() - t), flush=True)
    z = np.load(f); return tuple(z[k] for k in z.files)


# ---------------------------------------------------------------- chains
def spline(n, m):
    """Weights that lay a smooth line through n points and read it at m places."""
    A = np.zeros((n, n)); A[0, 0] = A[-1, -1] = 1; B = np.zeros((n, n))
    for i in range(1, n - 1): A[i, i - 1:i + 2] = (1, 4, 1); B[i, i - 1:i + 2] = (6, -12, 6)
    M = np.linalg.solve(A, B); t = np.linspace(0, n - 1, m); i = np.minimum(t.astype(int), n - 2); f = t - i; W = np.zeros((m, n)); r = np.arange(m); W[r, i] = 1 - f; W[r, i + 1] = f
    return W + ((1 - f) ** 3 - (1 - f))[:, None] / 6 * M[i] + (f ** 3 - f)[:, None] / 6 * M[i + 1]


def bezier(a, o, e, b, n):
    """n points from a, leaving along o, to b, arriving along e."""
    t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * (a + o) + 3 * (1 - t) * t * t * (b - e) + t ** 3 * b


def arc(w, d, n, curl, length, k, drift=0., free=1.):
    """k points on from w: a blade that sets out along d with its face towards n and bends away from its face by curl degrees. Gives points and faces.
    free: from there on a tightly rolled blade stands off again, so its tip is seen."""
    d = unit(d); a = unit(np.cross(d, n)); n = np.cross(a, d); s = length / k; P = []; N = []; p = np.asarray(w, float); tight = clamp((abs(curl) - 120) / 200) if free < 1 else 0.
    for i in range(k):
        u = (i + .5) / k; h = R(curl / k) * (1 - tight + tight * ((1 / free) * .94 if u < free else -.42)); c, q = math.cos(h), math.sin(h); d, n = d * c - n * q, n * c + d * q; p = p + (d + a * drift) * s; P.append(p); N.append(n)
    return np.array(P), np.array(N)


def trail(x, seconds, hz, damp=.3):
    """x[time, point, 3] on springs, one frequency for every point, in a loop that closes exactly."""
    n = len(x); f = np.fft.rfftfreq(n, seconds / n)[:, None] / np.broadcast_to(np.asarray(hz, float), x.shape[1])[None]; H = 1 / (1 - f ** 2 + 2j * np.broadcast_to(np.asarray(damp, float), x.shape[1])[None] * f); return np.fft.irfft(np.fft.rfft(x, axis=0) * H[..., None], n, axis=0)


def keep(x, like):
    """Puts the points of a chain back at the distance from each other they had before the springs."""
    l = np.linalg.norm(np.diff(like, axis=1), axis=2); out = x.copy(); out[:, 0] = like[:, 0]
    for i in range(1, x.shape[1]): d = x[:, i] - out[:, i - 1]; out[:, i] = out[:, i - 1] + d / np.maximum(1e-9, np.linalg.norm(d, axis=1))[:, None] * l[:, i - 1, None]
    return out


# ---------------------------------------------------------------- sheets and tubes
class Sheet:
    """A blade: k points of a middle line, nu rows and nv columns. width(u, side) is half its width in units."""
    def __init__(self, name, k, width, material, nu=54, nv=27, ruffle=.0, waves=4.5, seed=0):
        self.S = spline(k, nu); self.nu, self.nv = nu, nv; self.u = u = np.linspace(0, 1, nu); self.v = v = np.linspace(-1, 1, nv); side = np.where(v < 0, -1, 1); self.w = np.array([[width(a, b) for b in side] for a in u]); r = np.random.default_rng(seed); p = r.random(2) * TAU
        self.rough = ruffle * np.abs(v[None]) ** 2.5 * np.sin(waves * TAU * u[:, None] * (1 + .12 * side[None]) + p[0] + 1.7 * (side[None] > 0)) * np.sin(np.pi * u[:, None]) ** .5
        f = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]; self.o = mesh(name, np.zeros((nu * nv, 3)), f, material); U, V_ = np.meshgrid(u, v, indexing='ij'); paint(self.o, 'u', U); paint(self.o, 'v', V_); paint(self.o, 'hw', np.abs(self.w)); self.warm = None
    def pose(self, P, N, cup=0., size=1., fold=0.):
        """cup: how far the edges come up, in degrees. fold: the same, but as a sharp fold along the middle."""
        c = self.S @ P; n = self.S @ N; t = np.gradient(c, axis=0); t /= np.maximum(1e-9, np.linalg.norm(t, axis=1))[:, None]; a = np.cross(t, n); a /= np.maximum(1e-9, np.linalg.norm(a, axis=1))[:, None]; n = np.cross(a, t); self.c, self.n, self.a, self.t = c, n, a, t
        k = R(cup if abs(cup) > .5 else .5); q = k * np.abs(self.v); w = self.w * size; g = R(fold); x0 = np.sin(q) / k; y0 = (1 - np.cos(q)) / k; s = np.sign(self.v); x = s * (x0 * math.cos(g) - y0 * math.sin(g)); y = x0 * math.sin(g) + y0 * math.cos(g)
        co = c[:, None] + a[:, None] * (w * x)[..., None] + n[:, None] * (w * y + self.rough * size)[..., None]; self.co = co; self.o.hide_render = False; move(self.o, co.reshape(-1, 3))
    def at(self, u, lift=0.):
        """A place on the middle line, its face, its direction."""
        x = clamp(u) * (self.nu - 1); i = min(self.nu - 2, int(x)); f = x - i; m = lambda r: r[i] * (1 - f) + r[i + 1] * f; n = unit(m(self.n)); return m(self.c) + n * lift, n, unit(m(self.t))
    def hide(self): self.o.hide_render = True


class Tube:
    """A thin round thing along a chain: a rootlet, the rib under a leaf. radius(u) in units."""
    def __init__(self, name, k, radius, material, nu=26, ring=9):
        self.S = spline(k, nu); self.nu, self.ring = nu, ring; self.u = np.linspace(0, 1, nu); self.r = np.array([radius(u) for u in self.u]); self.a = np.linspace(0, TAU, ring, False); f = [(i * ring + j, i * ring + (j + 1) % ring, (i + 1) * ring + (j + 1) % ring, (i + 1) * ring + j) for i in range(nu - 1) for j in range(ring)]
        self.o = mesh(name, np.zeros((nu * ring, 3)), f, material); paint(self.o, 'u', np.repeat(self.u, ring))
    def pose(self, P, fat=1.):
        c = self.S @ P; t = np.gradient(c, axis=0); t /= np.maximum(1e-9, np.linalg.norm(t, axis=1))[:, None]; h = np.where(np.abs(t[:, 1:2]) < .8, np.array([[0, 1., 0]]), np.array([[1., 0, 0]])); u = np.cross(t, h); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(t, u); r = self.r * fat
        self.o.hide_render = False; move(self.o, (c[:, None] + r[:, None, None] * (np.cos(self.a)[None, :, None] * u[:, None] + np.sin(self.a)[None, :, None] * v[:, None])).reshape(-1, 3))
    def hide(self): self.o.hide_render = True


class Swell(Limb):
    """A limb with a bulge that can run along it, as a gulp of water does."""
    bulge = (0., 0.); thick = 1.
    def __call__(self, co):
        p = np.asarray(co, float) - self.root; s = p @ self.way; c, t, u, v = self.along(s); over = (s - np.clip(s, 0, self.length))[..., None]; g = (self.thick * (1 + self.bulge[1] * np.exp(-((s - self.bulge[0]) / .8) ** 2)))[..., None] if self.bulge[1] or self.thick != 1 else 1.
        return c + t * over + g * (u * (p @ self.u)[..., None] + v * (p @ self.v)[..., None])


# ---------------------------------------------------------------- materials
def frac(T, v): return T.math('FRACT', v)


def leaf(name, base, pale, under, light, long=6.4, veins=7, through=.42, rough=.42, slant=.30, coat=.12, ink=None):
    """A leaf: ribs that branch off left and right in turn, a fine net between them, puffed up cells, a pale rim, a paler back."""
    T = Tree(name); u, v, hw = (attr(T, k) for k in ('u', 'v', 'hw')); av = T.abs(v); x = T.mul(av, hw); cv = T.n.new('ShaderNodeCombineXYZ'); T.put(cv.inputs[0], T.mul(u, long)); T.put(cv.inputs[1], T.mul(v, hw)); T.obj = cv.outputs[0]
    mid = T.step(T.math('DIVIDE', x, T.add(.30, T.mul(u, -.18))), .55, .25); side = T.step(v, -.002, .002); q = T.add(T.mul(T.sub(u, T.mul(slant, T.math('POWER', av, 1.25))), veins), T.add(T.mul(side, .45), T.mul(T.tex('ShaderNodeTexNoise', 1.1).outputs['Fac'], .5))); d = T.abs(T.sub(frac(T, q), .5)); far = T.mul(d, long / veins)
    lat = T.mul(T.step(far, .14, .04), T.mul(T.step(av, 1.0, .75), T.step(u, .02, .10))); vo = T.tex('ShaderNodeTexVoronoi', 2.5, feature='DISTANCE_TO_EDGE'); net = T.mul(T.step(vo.outputs['Distance'], .07, .015), .32); rib = T.math('MAXIMUM', mid, T.math('MAXIMUM', T.mul(lat, .85), net)); puff = T.step(d, .02, .34)
    spot = T.step(T.tex('ShaderNodeTexNoise', 1.6).outputs['Fac'], .32, .72); c = T.mix(spot, lin(base, .80), lin(base, 1.12)); c = T.mix(T.mul(puff, .30), c, lin(pale, .92)); c = T.mix(T.mul(rib, .80), c, lin(pale, 1.05)); c = T.mix(T.mul(T.step(av, .90, 1.0), .55), c, lin(pale)); c = T.mix(T.mul(T.step(u, .30, .0), .5), c, lin(pale, .95))
    if ink: c = T.mix(ink(T, u, av), c, lin('#a98046'))
    g = T.n.new('ShaderNodeNewGeometry'); b = T.mix(T.mul(rib, .7), T.mix(spot, lin(under, .92), lin(under, 1.05)), lin(pale, 1.1)); c = T.mix(g.outputs['Backfacing'], c, b); T.bump(T.add(T.mul(puff, .8), T.mul(rib, -.9)), .55, .06)
    T.set(Base_Color=c, Roughness=rough, Coat_Weight=coat, Coat_Roughness=.22, Sheen_Weight=.22, Sheen_Roughness=.4); tr = T.n.new('ShaderNodeBsdfTranslucent'); T.put(tr.inputs['Color'], T.mix(T.mul(rib, .5), T.mix(spot, lin(light, .85), lin(light, 1.05)), lin(pale, 1.1))); m = T.n.new('ShaderNodeMixShader'); m.inputs[0].default_value = through
    T.t.links.new(T.bsdf.outputs[0], m.inputs[1]); T.t.links.new(tr.outputs[0], m.inputs[2]); T.t.links.new(m.outputs[0], T.out.inputs['Surface']); return T.mat


def petal(name, base, deep, pale):
    T = Tree(name); u, v, hw = (attr(T, k) for k in ('u', 'v', 'hw')); cv = T.n.new('ShaderNodeCombineXYZ'); T.put(cv.inputs[0], T.mul(u, .5)); T.put(cv.inputs[1], T.mul(v, 2.6)); T.obj = cv.outputs[0]; line = T.step(T.tex('ShaderNodeTexNoise', 3.4).outputs['Fac'], .42, .66)
    c = T.ramp(u, (0., deep), (.42, base), (1., pale)); c = T.mix(T.mul(T.mul(line, T.step(u, 1., .45)), .55), c, lin(deep)); c = T.mix(T.mul(T.step(u, .16, .02), .9), c, lin('#ffe27a')); T.bump(line, .3, .04); T.set(Base_Color=c, Roughness=.5, Sheen_Weight=.5, Sheen_Roughness=.35)
    tr = T.n.new('ShaderNodeBsdfTranslucent'); T.put(tr.inputs['Color'], T.mix(T.mul(line, .5), lin(pale), lin(base))); m = T.n.new('ShaderNodeMixShader'); m.inputs[0].default_value = .4; T.t.links.new(T.bsdf.outputs[0], m.inputs[1]); T.t.links.new(tr.outputs[0], m.inputs[2]); T.t.links.new(m.outputs[0], T.out.inputs['Surface']); return T.mat


def water(name='water', tint='#bfe9ff', body=.34, clear=1.):
    """Clear water that can still be seen on white and on black: see-through in the middle, a bright edge below, a dark one above."""
    T = Tree(name); T.set(Base_Color=lin(tint), Roughness=.02, Transmission_Weight=clear, IOR=1.33, Coat_Weight=1., Coat_Roughness=.01); g = T.n.new('ShaderNodeNewGeometry'); s = T.n.new('ShaderNodeSeparateXYZ'); T.t.links.new(g.outputs['Normal'], s.inputs[0]); nx, ny, nz = s.outputs[:3]
    rim = T.step(T.abs(ny), .75, .15); low = T.step(T.add(nz, T.mul(nx, -.35)), -.15, -.95); e = T.mix(low, lin('#4fa8dc' if clear == 1 else '#1f82cc'), lin('#f2fcff' if clear == 1 else '#c4f0ff')); T.emit(e, T.add(T.mul(low, .75 if clear == 1 else .55), T.add(T.mul(rim, .30 if clear == 1 else .55), body * .25))); return T.mat


class Drop:
    """A drop of water with the window in it. It gets flat when it sits and long when it falls."""
    def __init__(self, name, material):
        self.o = ball(name, 1., material, segments=40); self.lit = [ball(f'{name} spark {i}', 1., spark(), segments=16) for i in range(2)]
    def pose(self, at, r, long=(0, 0, 1), stretch=1., show=True):
        """stretch along `long`: above 1 a falling drop, below 1 one that sits."""
        ok = show and r > .03; self.o.hide_render = not ok; [setattr(q, 'hide_render', not ok) for q in self.lit]
        if not ok: return
        m = swing(V(0, 0, 1), unit(long)); k = 1 / math.sqrt(stretch); s = V(k, k, stretch) * r; self.o.matrix_world = matrix(at, m, s); at = np.asarray(at, float)
        for q, (d, z) in zip(self.lit, (((-.42, -.80, .42), .19), ((.40, -.86, -.30), .09))): q.matrix_world = matrix(at + m @ (V(*d) * s * .98), one, (r * z, r * z * .5, r * z * 1.25))
    def hide(self): self.o.hide_render = True; [setattr(q, 'hide_render', True) for q in self.lit]


class Dust:
    """Pollen: hundreds of grains in one mesh, and soft clouds behind them that are only light and transparency."""
    def __init__(self, grains=420, puffs=16, colour='#ffc62e', pale='#ffe98a', seed=4):
        r = np.random.default_rng(seed); self.r = r; g = (1 + 5 ** .5) / 2; self.v = np.array([(0, y, z * g) for y in (-1, 1) for z in (-1, 1)] + [(y, z * g, 0) for y in (-1, 1) for z in (-1, 1)] + [(z * g, 0, y) for y in (-1, 1) for z in (-1, 1)]) / math.hypot(1, g); D = np.linalg.norm(self.v[:, None] - self.v[None], axis=2); q = D[D > .1].min() * 1.01; f = np.array([(a, b, c) for a in range(12) for b in range(a + 1, 12) for c in range(b + 1, 12) if D[a, b] < q and D[b, c] < q and D[a, c] < q]); w = np.einsum('ij,ij->i', np.cross(self.v[f[:, 1]] - self.v[f[:, 0]], self.v[f[:, 2]] - self.v[f[:, 0]]), self.v[f[:, 0]]) < 0; f[w] = f[w][:, ::-1]; m = len(self.v); self.n = grains; T = Tree('pollen'); tone = attr(T, 'tone'); c = T.mix(tone, lin('#f0a51c'), lin('#ffe066')); T.set(Base_Color=c, Roughness=.6, Subsurface_Weight=.2); T.emit(c, .35)
        self.o = mesh('pollen', np.zeros((grains * m, 3)), np.concatenate([f + i * m for i in range(grains)]), T.mat); self.o.data.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(r.random(grains), m).astype('f4')); self.clouds = []
        for i in range(puffs):
            T = Tree(f'puff {i}', 'ShaderNodeEmission'); tc = T.tex('ShaderNodeTexNoise', 1.5); a = T.n.new('ShaderNodeMapping'); T.t.links.new(T.obj, a.inputs[0]); a.inputs['Location'].default_value = (i * 3.1, i * 1.7, 0); T.t.links.new(a.outputs[0], tc.inputs['Vector']); d = T.math('SQRT', T.add(T.sq(T.x), T.sq(T.z))); n = T.sub(tc.outputs['Fac'], .5); body = T.step(T.add(d, T.mul(n, .9)), 1.0, .15); lit = T.step(T.add(T.z, T.mul(n, .8)), -.9, .7); T.put(T.bsdf.inputs['Color'], T.mix(lit, lin(colour, .95), lin(pale, 1.05))); T.bsdf.inputs['Strength'].default_value = .95
            tr = T.n.new('ShaderNodeBsdfTransparent'); mx = T.n.new('ShaderNodeMixShader'); val = T.n.new('ShaderNodeValue'); T.put(mx.inputs[0], T.mul(body, val.outputs[0])); T.t.links.new(tr.outputs[0], mx.inputs[1]); T.t.links.new(T.bsdf.outputs[0], mx.inputs[2]); T.t.links.new(mx.outputs[0], T.out.inputs['Surface']); q = mesh(f'puff {i}', [(-1.3, 0, -1.3), (1.3, 0, -1.3), (1.3, 0, 1.3), (-1.3, 0, 1.3)], [(0, 1, 2, 3)], T.mat); q.visible_shadow = False; q.visible_diffuse = False; q.visible_glossy = False; self.clouds.append((q, val.outputs[0]))
        self.hide()
    def hide(self): self.o.hide_render = True; [setattr(q, 'hide_render', True) for q, _ in self.clouds]
    def pose(self, at, size, puffs=()):
        """at: a place for every grain, size: its radius (0 hides it). puffs: (place, radius, strength, turn) for the clouds."""
        self.o.hide_render = False; move(self.o, (at[:, None] + self.v[None] * size[:, None, None]).reshape(-1, 3))
        for (q, val), p in zip(self.clouds, [*puffs, *[None] * len(self.clouds)]):
            q.hide_render = p is None or p[2] < .01
            if p is not None: q.matrix_world = matrix(p[0], ry(p[3]), p[1]); val.default_value = p[2]
