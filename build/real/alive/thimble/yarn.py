"""Wool and thread: a scarf of real stitches that hangs as cloth, a ball of yarn, needles, a spool. For Thimble, but anybody
may knit. The scarf is worked out as cloth (points on springs, gravity, the body in the way) and every stitch is a small
loop of yarn that rides on it, with loose fibres standing off."""
import hashlib
from body import *
from props import solid, Prop, paintwork
FAR = -500.     # where things wait that are not made yet


def rings(lines, radius, k=7):
    """Tubes round many lines at once: lines (m, n, 3), radius a number or (m, n). Gives points in the order tube_faces wants."""
    lines = np.asarray(lines, float); m, n = lines.shape[:2]; t = np.gradient(lines, axis=1); t /= np.maximum(1e-9, np.linalg.norm(t, axis=2))[..., None]
    ref = np.where(np.abs(t[..., 1:2]) < .8, np.array((0., 1., 0.)), np.array((1., 0., 0.))); u = np.cross(t, ref); u /= np.maximum(1e-9, np.linalg.norm(u, axis=2))[..., None]; v = np.cross(t, u)
    a = np.linspace(0, TAU, k, False); r = np.broadcast_to(np.asarray(radius, float), (m, n))[..., None, None]
    return (lines[:, :, None] + r * (u[:, :, None] * np.cos(a)[None, None, :, None] + v[:, :, None] * np.sin(a)[None, None, :, None])).reshape(-1, 3)
def tube_faces(m, n, k=7):
    b = np.arange(k); c = (b + 1) % k; one_ = np.concatenate([np.stack([i * k + b, i * k + c, (i + 1) * k + c, (i + 1) * k + b], 1) for i in range(n - 1)]); return np.concatenate([one_ + j * n * k for j in range(m)])
def tube_rest(m, n, k, long, r):
    """Unrolled: round the yarn, and along it. That is what the twist of the yarn is drawn in."""
    a = np.linspace(0, TAU, k, False); s = np.linspace(0, long, n); return np.stack([np.tile(np.cos(a) * r, m * n), np.tile(np.sin(a) * r, m * n), np.tile(np.repeat(s, k), m)], 1)


def wool(name, colour, rough=.9, sheen=.6):
    """Yarn: two plies twisted round each other, soft fibres on it."""
    T = Tree(name, rest=True); ply = T.tex('ShaderNodeTexWave', 2.6, wave_type='BANDS', bands_direction='DIAGONAL').outputs['Fac']; fine = T.tex('ShaderNodeTexNoise', 9.).outputs['Fac']; h = T.add(T.mul(ply, .7), T.mul(fine, .4))
    c = colour(T) if callable(colour) else lin(colour); dark = T.n.new('ShaderNodeMixRGB'); dark.blend_type = 'MULTIPLY'; dark.inputs[0].default_value = 1.; T.put(dark.inputs[1], c); T.put(dark.inputs[2], T.mix(T.step(h, .2, .8), (.62, .58, .60, 1), (1.06, 1.06, 1.06, 1)))
    T.bump(h, .6, .05); T.set(Base_Color=dark.outputs[0], Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.4, Subsurface_Weight=.12, Subsurface_Radius=(1., .6, .5), Subsurface_Scale=.12); return T.mat


def wood(name, light='#e8b878', dark='#b3743a'):
    T = Tree(name); g = T.tex('ShaderNodeTexNoise', 3.2, noise_dimensions='3D'); g.inputs['Detail'].default_value = 6; fine = T.tex('ShaderNodeTexWave', 1.6, wave_type='RINGS'); fine.inputs['Distortion'].default_value = 5.; fine.inputs['Detail'].default_value = 3.
    v = T.add(T.mul(g.outputs['Fac'], .6), T.mul(fine.outputs['Fac'], .4)); T.bump(v, .25, .03); T.set(Base_Color=T.mix(T.step(v, .25, .75), lin(dark), lin(light)), Roughness=.45, Coat_Weight=.35, Coat_Roughness=.2); return T.mat


class Strand:
    """One thread through any points."""
    def __init__(self, name, mat, n=48, r=.12, k=7, long=12.): self.n, self.r, self.k = n, r, k; self.o = mesh(name, np.zeros((n * k, 3)), tube_faces(1, n, k), mat); paint(self.o, 'rest', tube_rest(1, n, k, long, r), 'FLOAT_VECTOR'); self.o.hide_render = True
    def hide(self): self.o.hide_render = True
    def pose(self, line, r=None):
        line = np.asarray(line, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; f = np.linspace(0, max(1e-6, s[-1]), self.n); p = np.stack([np.interp(f, s, line[:, k]) for k in range(3)], 1); w = np.array((1, 2, 3, 2, 1.)) / 9
        q = np.concatenate([2 * p[:1] - p[2:0:-1], p, 2 * p[-1:] - p[-2:-4:-1]]); p = np.stack([np.convolve(q[:, k], w, 'valid') for k in range(3)], 1); self.o.hide_render = False; move(self.o, rings(p[None], r or self.r, self.k))


def droop(a, b, sag, n=24):
    """A thread between two points that hangs through by `sag`."""
    s = np.linspace(0, 1, n)[:, None]; return np.asarray(a) * (1 - s) + np.asarray(b) * s + np.array((0, 0, -1.)) * sag * 4 * s * (1 - s)


class Ball(Prop):
    """A ball of yarn, wound."""
    def __init__(self, colour, r=1.6, turns=30, thick=.21, seed=4):
        g = np.random.default_rng(seed); n = 46; a = np.linspace(0, TAU * 1.02, n); lines = []
        for i in range(turns):
            ax = unit(g.normal(size=3)); u = unit(np.cross(ax, g.normal(size=3))); v = np.cross(ax, u); off = g.uniform(-.42, .42) * r; rr = r * (.86 + .20 * i / turns); k = math.sqrt(max(.1, rr * rr - off * off)); lines.append(ax * off + k * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v))
        self.o = mesh('ball of yarn', rings(np.array(lines), thick, 7), tube_faces(turns, n, 7), wool('ball wool', colour)); paint(self.o, 'rest', tube_rest(turns, n, 7, TAU * r, thick), 'FLOAT_VECTOR'); core = ball('ball core', r * .84, wool('ball core', '#8e1f2c')); core.parent = self.o; self.core = core; self.r = r; self.hide()
    def hide(self): self.o.hide_render = self.core.hide_render = True
    def pose(self, at, turn=one, size=1.): super().pose(at, turn, size); self.core.hide_render = False


class Needle(Prop):
    """A wooden knitting needle: its middle line is z, the point is up, 0 is where the foot holds it."""
    def __init__(self, name, up=5.0, down=2.9, r=.25, knob='#4fc3b0'):
        mid = (up - down) / 2; self.o = solid(name, [wood(name + ' wood', '#f3cf95', '#cf9450'), paintwork(name + ' knob', knob, .3, .7)], [('disc', 0, (0, 0, mid), (r, r, (up + down) / 2), one), ('ball', 0, (0, 0, up), (r * .98, r * .98, .75), one), ('ball', 1, (0, 0, -down), (.66, .66, .58), one)])


class Spool:
    """A wooden spool with a thread wound on it. Its axle is x. What is unwound is missing on the spool."""
    def __init__(self, colour='#19b8a6', r=2.0, half=1.45):
        dots = []
        for s in SIDES_: dots += [('bead', 1, (s * (half + .27), 1.28 * math.cos(a), 1.28 * math.sin(a)), (.10, .34, .34), one) for a in np.linspace(0, TAU, 5, False)] + [('bead', 2, (s * (half + .26), 0, 0), (.12, .5, .5), one)]
        self.o = solid('spool', [wood('spool wood'), paintwork('spool dots', '#ff6f61', .4, .5), paintwork('spool hole', '#5b371d', .8, 0)], [('disc', 0, (s * half, 0, 0), (r, r, .27), ry(90)) for s in SIDES_] + [('disc', 0, (0, 0, 0), (.8, .8, half), ry(90))] + dots)
        turns = 15; n = turns * 30; a = np.linspace(0, TAU * turns, n); x = np.linspace(-half + .22, half - .22, n); two = [np.stack([x * d, 1.42 * (1 + .03 * (d < 0)) * np.cos(a + p), 1.42 * (1 + .03 * (d < 0)) * np.sin(a + p)], 1) for d, p in ((1, 0), (-1, 2.))]
        self.w = mesh('winding', rings(np.array(two), .115, 6), tube_faces(2, n, 6), wool('spool thread', colour, .55, .3)); paint(self.w, 'rest', tube_rest(2, n, 6, 60, .1), 'FLOAT_VECTOR'); c = solid('winding core', [paintwork('winding core', colour, .7, 0)], [('disc', 0, (0, 0, 0), (1.42, 1.42, half - .16), ry(90))]); self.c = c; self.r = r; self.half = half; self.hide()
    def hide(self): self.o.hide_render = self.w.hide_render = self.c.hide_render = True
    def pose(self, at, turn, spin, full=1.):
        m = np.asarray(turn) @ rx(spin); self.o.hide_render = self.w.hide_render = self.c.hide_render = False; self.o.matrix_world = matrix(at, m); self.w.matrix_world = self.c.matrix_world = matrix(at, m, (1., full, full))
SIDES_ = (-1, 1)


class Scarf:
    """Stitches in columns and rows. `born` rows have been knitted; the ones above are still nothing and wait at the needles."""
    C, R, SX, SZ, FRINGE = 8, 21, .60, .54, .75; LOW = 2; VERSION = 7
    def __init__(self, colours=('#ef4b4f', '#fff0d2'), band=3, thick=.20, seed=2):
        self.L = self.R + 1 + self.LOW; g = np.random.default_rng(seed); self.thick = thick
        paintrow = lambda T: T.mix(T.step(T.math('MODULO', T.add(attr(T, 'row'), .01), 2. * band), band - .05, band + .02), lin(colours[0]), lin(colours[1]))
        # one stitch leg: a fat little loop of yarn, leaning outwards to the top. Two of them are the V everybody knows.
        nu, nv = 9, 9; th = np.linspace(0, TAU, nu, False); ph = np.linspace(-1, 1, nv); w = np.sqrt(np.maximum(0, 1 - np.abs(ph) ** 3.)) * .92 + .08
        a = (w[:, None] * np.cos(th)[None]).ravel(); d = (w[:, None] * np.sin(th)[None]).ravel(); b = np.repeat(ph, nu); f = tube_faces(1, nv, nu); J, K, S_ = (x.ravel() for x in np.meshgrid(np.arange(self.R), np.arange(self.C), SIDES_, indexing='ij')); m = len(J); wob = g.normal(size=(m, 3)) * (.022, .05, .10)
        self.u = (K[:, None] + .5 + wob[:, :1] + S_[:, None] * (.25 + .16 * b[None]) + a[None] * .27).ravel(); self.v = (J[:, None] + self.LOW + .5 + wob[:, 1:2] + b[None] * .80 - S_[:, None] * a[None] * .10).ravel(); self.d = ((d[None] * thick + .07 * (1 - b[None] ** 2)) * (1 + wob[:, 2:])).ravel(); self.j = np.repeat(J, len(a))
        self.o = mesh('scarf', np.zeros((len(self.u), 3)), np.concatenate([f + i * len(a) for i in range(m)]), wool('scarf wool', paintrow)); paint(self.o, 'row', self.j); paint(self.o, 'rest', np.stack([np.tile(a * .16, m), np.tile(d * .16, m), np.tile(b * .45, m) + np.repeat(g.random(m) * 9, len(a))], 1), 'FLOAT_VECTOR')
        # fringe: threads tied into the first row
        self.fm, self.fn = self.C * 2, 9; self.fu = np.linspace(.25, self.C - .25, self.fm) ; self.fs = g.normal(size=(self.fm, 2)) * .16; self.fl = 1 - .3 * g.random(self.fm); self.fo = mesh('fringe', np.zeros((self.fm * self.fn * 6, 3)), tube_faces(self.fm, self.fn, 6), wool('fringe wool', colours[1])); paint(self.fo, 'rest', tube_rest(self.fm, self.fn, 6, 1.5, .11), 'FLOAT_VECTOR')
        # loose fibres
        n = self.hn = 9000; self.hk = 4; self.hu = g.random(n) * self.C; self.hv = self.LOW + g.random(n) * self.R; self.hs = np.where(g.random(n) < .5, -1., 1.); self.hd = np.stack([g.normal(size=n) * .8, g.normal(size=n) * .8, .5 + .6 * g.random(n)], 1); self.hl = .16 + .24 * g.random(n) ** 2
        edge = g.random(n) < .25; self.hu = np.where(edge, np.where(g.random(n) < .5, .06, self.C - .06), self.hu); self.hd[:, 0] = np.where(edge, np.sign(self.hu - self.C / 2) * (.6 + g.random(n)), self.hd[:, 0])
        cu = bpy.data.hair_curves.new('fuzz'); cu.add_curves([self.hk] * n); self.cu = cu; self.ho = bpy.data.objects.new('fuzz', cu); S.collection.objects.link(self.ho); cu.materials.append(hair('fuzz', paintrow, .5, .95, 1.15, rest=True)); q = cu.attributes.new('radius', 'FLOAT', 'POINT'); q.data.foreach_set('value', np.tile(.017 * np.linspace(1, .3, self.hk), n).astype('f4'))
        q = cu.attributes.new('row', 'FLOAT', 'CURVE'); q.data.foreach_set('value', np.floor(self.hv - self.LOW).astype('f4')); q = cu.attributes.new('rest', 'FLOAT_VECTOR', 'CURVE'); q.data.foreach_set('vector', np.stack([self.hu, self.hv, self.hu], 1).astype('f4').ravel()); self.hide()
    def hide(self): self.o.hide_render = self.fo.hide_render = self.ho.hide_render = True

    def hang(self, seconds, frames, top, born, body, wall, cache, sub=24, g=420.):
        """Works out the cloth for a whole move. top(t): left and right end of the edge that is held. born(t): rows made. body(t): (middle, radii)
        of the lump it must not go through. wall(t): how far back it may swing,
        so it does not go through the leg that holds it. Keeps the result, because it takes some seconds."""
        n = frames * sub; ts = np.arange(n + 1) / n; A = np.array([np.r_[tuple(top(t))] for t in ts[::6]]); A = np.stack([np.interp(ts, ts[::6], A[:, k]) for k in range(6)], 1); N = np.array([born(t) for t in ts]); F = np.array([wall(t) for t in ts[::6]])[np.arange(n + 1) // 6]; B = np.array([np.r_[tuple(body(t))] for t in ts[::6]]); B = np.stack([np.interp(ts, ts[::6], B[:, k]) for k in range(6)], 1)
        key = hashlib.sha1(np.round(np.r_[A.ravel(), N, B.ravel(), F, g, seconds, self.VERSION], 4).tobytes()).hexdigest()[:16]; os.makedirs(cache, exist_ok=True); f = os.path.join(cache, f'scarf-{key}.npy')
        if os.path.exists(f): self.P, self.N = np.load(f), N[::sub]; return
        C, L, low = self.C, self.L, self.LOW; I = np.arange(L * (C + 1)).reshape(L, C + 1); h = seconds / n; row = np.arange(L)
        def pairs(a, b, rest, k): return a.ravel(), b.ravel(), rest, k
        across = [pairs(I[:, s:C:2], I[:, s + 1:C + 1:2], None, 1.) for s in (0, 1)]; dg = []
        P = None; old = None; out = []; t0 = time.time()
        for i in range(n + 1):
            a, b = A[i, :3], A[i, 3:]; edge = a[None] + (b - a)[None] * (np.arange(C + 1) / C)[:, None]; held = row >= low + N[i]; gap = np.r_[np.full(low, self.FRINGE * min(1, N[i])), self.SZ * np.clip(N[i] - np.arange(L - low), 0, 1)][:L - 1]      # how far each line is from the next one up
            if P is None: down = np.r_[np.cumsum(gap[::-1])[::-1], 0]; P = edge[None] + np.array((0, 0, -1.)) * down[:, None, None]; old = P.copy()
            else:
                v = (P - old) * math.exp(-2.8 * h); most = .35; v = np.clip(v, -most, most); old = P; P = P + v; P[:, :, 2] -= g * h * h
            w = np.where(held, 0., 1.); P[held] = edge
            for _ in range(14):
                for s in (0, 1):     # across the rows
                    x, y = P[:, s:C:2], P[:, s + 1:C + 1:2]; d = y - x; l = np.maximum(1e-6, np.linalg.norm(d, axis=2)); c = (d * ((l - self.SX) / l * .5)[..., None]) * w[:, None, None]; P[:, s:C:2] += c; P[:, s + 1:C + 1:2] -= c
                for s in (0, 1):     # along the columns
                    x, y = P[s:L - 1:2], P[s + 1:L:2]; r = gap[s::2][:len(x)]; y = y[:len(x)]; wx, wy = w[s:L - 1:2], w[s + 1:L:2][:len(x)]; tot = np.maximum(1e-9, wx + wy); d = y - x; l = np.maximum(1e-6, np.linalg.norm(d, axis=2)); c = d * ((l - r[:, None]) / l)[..., None]; P[s:L - 1:2] += c * (wx / tot)[:, None, None]; P[s + 1:L:2][:len(x)] -= c * (wy / tot)[:, None, None]
                for s in (0, 1):     # slanting, softly: knitting gives way
                    for p_, q_ in ((slice(0, C), slice(1, C + 1)), (slice(1, C + 1), slice(0, C))):
                        x, y = P[s:L - 1:2, p_], P[s + 1:L:2, q_]; m = min(len(x), len(y)); x, y = x[:m], y[:m]; r = np.sqrt(gap[s::2][:m] ** 2 + self.SX ** 2); wx, wy = w[s:L - 1:2][:m], w[s + 1:L:2][:m]; tot = np.maximum(1e-9, wx + wy); d = y - x; l = np.maximum(1e-6, np.linalg.norm(d, axis=2)); c = d * ((l - r[:, None]) / l * .22)[..., None]; cx, cy = c * (wx / tot)[:, None, None], c * (wy / tot)[:, None, None]
                        P[s:L - 1:2, p_][:m] += cx; P[s + 1:L:2, q_][:m] -= cy
            free = ~held; q = P[free].reshape(-1, 3); m_, r_ = B[i, :3], B[i, 3:]; z = (q - m_) / r_; far = np.linalg.norm(z, axis=1); hit = far < 1
            if hit.any(): z[hit] /= np.maximum(1e-6, far[hit])[:, None]; q[hit] = m_ + z[hit] * r_; P[free] = q.reshape(-1, C + 1, 3)
            P[:, :, 1] = np.minimum(P[:, :, 1], F[i])
            # it may not fold up like paper: every point leans a little towards the middle of its neighbours
            if L > 2: mid = .5 * (P[2:] + P[:-2]); k = .03 * w[1:-1, None, None]; P[1:-1] += (mid - P[1:-1]) * k
            mid = .5 * (P[:, 2:] + P[:, :-2]); P[:, 1:-1] += (mid - P[:, 1:-1]) * .10 * w[:, None, None]
            if i % sub == 0: out.append(P.copy())
        self.P, self.N = np.array(out), N[::sub]; np.save(f, self.P); print('SCARF %.1fs' % (time.time() - t0), 'furthest', np.abs(self.P).max(axis=(0, 1, 2)).round(1), flush=True)

    def pose(self, i):
        """The scarf in picture i."""
        P, n = self.P[i], float(self.N[i]); self.o.hide_render = self.fo.hide_render = self.ho.hide_render = n < .2
        if n < .2: return
        L, C = self.L, self.C; top = self.LOW + n; full = min(L - 1, int(math.ceil(top)))
        Q = P[:full + 1]; gu = np.gradient(Q, axis=1); gv = np.gradient(Q, axis=0) if len(Q) > 1 else np.tile((0, 0, 1.), Q.shape[:2] + (1,)); N = np.cross(gu, gv); N /= np.maximum(1e-6, np.linalg.norm(N, axis=2))[..., None]; gu /= np.maximum(1e-6, np.linalg.norm(gu, axis=2))[..., None]
        def on(u, v):
            v = np.clip(v, 0, full - 1e-4); uc = np.clip(u, 0, C - 1e-4); a, b = v.astype(int), uc.astype(int); s, t = (v - a)[:, None], (uc - b)[:, None]; mix = lambda G: (G[a, b] * (1 - s) * (1 - t) + G[a + 1, b] * s * (1 - t) + G[a, b + 1] * (1 - s) * t + G[a + 1, b + 1] * s * t); return mix(Q) + mix(gu) * ((u - uc) * self.SX)[:, None], mix(N), mix(gu)
        p, nn, _ = on(self.u, self.v); grow = np.clip(n - self.j, 0, 1); p = p + nn * (self.d * np.minimum(1, grow * 1.5))[:, None]; p[grow < .12] = (0, 0, FAR); move(self.o, p)
        s = np.linspace(0, 1, self.fn); u = (self.fu[:, None] + self.fs[:, :1] * s ** 2).ravel(); v = (self.LOW + .35 - s[None] * (self.LOW + .3) * self.fl[:, None]).ravel(); p, nn, _ = on(u, v); p = p + nn * np.tile(.16 * (1 - s), self.fm)[:, None] + nn * (self.fs[:, 1:] * s).ravel()[:, None]; r = np.tile(.13 * np.minimum(1, (1.04 - s) * 4), (self.fm, 1)); move(self.fo, rings(p.reshape(self.fm, self.fn, 3), r, 6))
        p, nn, uu = on(self.hu, self.hv); vv = np.cross(nn, uu); way = nn * (self.hd[:, 2:] * self.hs[:, None]) + uu * self.hd[:, :1] + vv * self.hd[:, 1:2]; way /= np.linalg.norm(way, axis=1)[:, None] + 1e-6; root = p + nn * (self.hs * self.thick * .8)[:, None]; s = np.linspace(0, 1, self.hk)[None, :, None]; line = root[:, None] + way[:, None] * self.hl[:, None, None] * s + np.array((0, 0, -.10)) * s ** 2 * self.hl[:, None, None] * 2; line[self.hv - self.LOW > n - .3] = (0, 0, FAR)
        self.cu.attributes['position'].data.foreach_set('vector', line.astype('f4').ravel()); self.cu.update_tag()
