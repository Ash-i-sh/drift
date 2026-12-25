"""What only Gloop does: he loses a drop and takes it back, lets a bubble out, goes flat as a puddle, swallows a star.
His body, light and jelly come from gloop.py unchanged. Here every action is one run of the physics that starts in picture 0
of `hang` (or `idle`) with its speed and ends in it again.

    blender --background --factory-startup -t 4 --python acts.py -- look|render|fill|points OUT act-drop ...
    blender ... -- sim act-flat        only the physics"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))        # Blender does not look beside the script by itself
from gloop import *

#            where    pictures, a second      window: middle x, middle z, width, height
ACTS = {'act-drop': ('rope', 60, 13.5), 'act-bubble': ('rope', 50, 14.4), 'act-flat': ('floor', 50, 13.5), 'act-swallow': ('rope', 54, 13.)}
VIEW = {'act-drop': (2, -3, 32, 34), 'act-bubble': (1, 1, 32, 28), 'act-flat': (0, 4.9, 34, 23), 'act-swallow': (1, 1, 32, 28)}
LONG = {k: n / fps for k, (_, n, fps) in ACTS.items()}
SELF_VERSION = '1'


# ---------------------------------------------------------------- time that does not loop, in seconds
def way(keys, s):
    """Runs through (second, place) points without stopping at them, as a hand does. Two equal points in a row are a rest."""
    if s <= keys[0][0]: return V(*np.atleast_1d(keys[0][1]))
    if s >= keys[-1][0]: return V(*np.atleast_1d(keys[-1][1]))
    T = [k[0] for k in keys]; P = [V(*np.atleast_1d(k[1])) for k in keys]; i = max(j for j in range(len(T) - 1) if T[j] <= s)
    def slope(j):
        if j in (0, len(T) - 1): return P[0] * 0
        a, b = (P[j] - P[j - 1]) / (T[j] - T[j - 1]), (P[j + 1] - P[j]) / (T[j + 1] - T[j]); return np.where(a * b <= 0, 0, 2 * a * b / np.where(np.abs(a + b) < 1e-9, 1, a + b))
    h = T[i + 1] - T[i]; u = (s - T[i]) / h; return (2 * u ** 3 - 3 * u ** 2 + 1) * P[i] + (u ** 3 - 2 * u * u + u) * h * slope(i) + (3 * u * u - 2 * u ** 3) * P[i + 1] + (u ** 3 - u * u) * h * slope(i + 1)
def keys(*k): return lambda s: path(list(k), s)
def bell(s, at_, w): return math.exp(-((s - at_) / w) ** 2)
def ring(s, start, hz=3.4, fade=4.5): return 0. if s < start else math.exp(-fade * (s - start)) * math.cos(TAU * hz * (s - start))
def tense(a): return np.array(((1 + a) ** -.5, (1 + a) ** -.5, 1 + a))


# ---------------------------------------------------------------- what grows out of him
def bow(a, b, c, d, n=16):
    """A round way from a to d that leaves towards b and comes in from c: rubber has no elbow."""
    u = np.linspace(0, 1, n)[:, None]; return list((((1 - u) ** 3) * a + 3 * u * (1 - u) ** 2 * b + 3 * u * u * (1 - u) * c + u ** 3 * d)[1:])
class Grow(Nub):
    """The skin round one place drawn out along a line, with any thickness on the way: an arm with a palm, or a drop that is about to fall."""
    def draw(self, co, line, shape, out=1., turn=np.eye(3), share=.6, soft=.22):
        """shape(L): (how far along, how thick) from the root to the tip. share: how much of the skin the part before the last bulge gets."""
        if out < .02: return co
        t, b = self.spot; root = np.einsum('ijk,ij->ik', co[t], b)[0]; line = np.array([root] + [root + (np.asarray(p, float) - root) * out for p in line]); l = self.limb.pose(line, turn); L = l.now
        n = 400; F = W = cut = 0.
        for pts, split, part in shape(L): f, w = np.array(pts, float).T; q = np.r_[0, np.cumsum(np.hypot(np.diff(f), np.diff(w)))]; fine = np.linspace(0, q[-1], n); F, W, cut = F + part * np.interp(fine, q, f), W + part * np.interp(fine, q, w), cut + part * q[split] / q[-1]
        k = np.exp(-.5 * (np.arange(-30, 31) / 9.) ** 2); k /= k.sum(); pad = lambda a, end: np.r_[2 * a[0] - a[30:0:-1], a, end]
        F = np.convolve(pad(F, F[-2:-32:-1]), k, 'valid'); W = np.convolve(pad(W, -W[-2:-32:-1]), k, 'valid'); W = np.maximum(0, W); x = np.interp(self.h, [0, share, 1], [0, cut, 1]) * (n - 1); far, wide = np.interp(x, np.arange(n), F), np.interp(x, np.arange(n), W)
        c, _, u, v = l.along(np.clip(far, 0, L) / L * l.length); over = np.maximum(0, far - L)[:, None] * l.t[-1]; p = c + over + u * (self.a * wide)[:, None] + v * (self.b * wide)[:, None]; hold = ss(self.h, 0, soft) * ss(np.array(out), 0, .3); new = co.copy(); new[self.i] += (p - co[self.i]) * hold[:, None]; self.end = l.c[-1]; return new
    def arm(self, co, line, thick=1.1, out=1., turn=np.eye(3), palm=0.):
        r0 = self.wide * 1.02
        def shape(L):
            r = min(thick * (.55 + .45 * out), L * .7); p = r * (1 + .60 * palm); a = [(0, r0), (min(.10 * L, .7), lerp(r0, r, .66)), (min(.26 * L, 2.2), r * 1.10), (.5 * L, r), (max(.55 * L, L - 1.5 * r - .3 * palm), r * (1 - .06 * palm))]
            cap = [(L - r + r * math.sin(b), p * math.cos(b) ** (1 - .35 * palm)) for b in np.linspace(0, math.pi / 2, 9)[1:-1]] + [(L - .32 * r * palm, 0.)]; return [(a + cap, 4, 1.)]
        t, b = self.spot; root = np.einsum('ijk,ij->ik', co[t], b)[0]; end = root + (np.asarray(line[-1], float) - root) * out; first = np.asarray(line[len(line) // 3], float) - root; far = float(np.linalg.norm(end - root)); q = float(ss(np.array(far), 1.6, 4.2)) if out < .97 else 1.; full = self.draw(co, line, shape, out, turn, .62) if q > .01 else co
        if q > .99: return full
        hill = co.copy(); hill[self.i] += unit(first) * (min(far, 2.6) * ss(self.h, 0., 1.05) ** 1.1)[:, None]; self.end = lerp(root + unit(first) * far, self.end, q) if q > .01 else root + unit(first) * far; return hill + (full - hill) * q
    def bud(self, co, tip, neck, bulb, turn=np.eye(3)):
        """First only a hill in the skin, then a drop on a neck that gets thinner."""
        t, b = self.spot; root = np.einsum('ijk,ij->ik', co[t], b)[0]; way = np.asarray(tip) - root; L = np.linalg.norm(way); q = float(ss(np.array(L), 1.9, 4.0)); hill = co.copy(); hill[self.i] += way * (.92 * ss(self.h, 0., 1.05) ** 1.1)[:, None]; self.end = root + way
        if q < .01: return hill
        def shape(L): m = max(.3 * L, L - 1.9 * bulb); return [([(0, self.wide * .9), (.12 * L, lerp(self.wide * .9, max(neck, .1), .62)), (.5 * m, max(neck * 1.4, .1)), (m, neck)] + [(L - bulb + bulb * math.sin(b), max(neck, bulb * math.cos(b))) for b in np.linspace(-.85, math.pi / 2, 14)[:-1]] + [(L, 0.)], 3, 1.)]
        drop = self.draw(co, [tip], shape, 1., turn, .42, .5); return hill + (drop - hill) * q


# ---------------------------------------------------------------- loose things
class Bead:
    """A loose bit of him. The same jelly; `tail` draws it out upwards as falling drops are, `stretch` squashes it, volume kept."""
    def __init__(self, name, mat, segments=40): self.o = ball(name, 1., mat, segments=segments); self.P = points(self.o.data); self.o.hide_render = True; paint(self.o, 'rest', np.c_[self.P[:, 0] * 2 + 9, self.P[:, 1], self.P[:, 2] * 3.2 - .6], 'FLOAT_VECTOR'); [paint(self.o, a, np.zeros(len(self.P))) for a in ('stain', 'thin', 'warm')]; self.all = [self.o]
    def hide(self):
        for o in self.all: o.hide_render = True
    def warp(self, P):
        up = np.clip(P[..., 2], 0, 1); q = np.array(P, float); q[..., :2] *= (1 - .62 * self.tail * up ** 1.5)[..., None]; q[..., 2] += 1.25 * self.tail * up ** 2.4; return self.at + (q * V(self.k, self.k, self.st) * self.r) @ self.turn.T
    def pose(self, at, r, stretch=1., tail=0., turn=one):
        self.at, self.r, self.st, self.k, self.tail, self.turn = np.asarray(at, float), r, stretch, 1 / math.sqrt(stretch), tail, turn; self.o.hide_render = r < .06
        if r < .06: return
        move(self.o, self.warp(self.P)); n = np.empty(len(self.P) * 3, 'f4'); self.o.data.vertex_normals.foreach_get('vector', n); paint(self.o, 'thin', .55 * through(n.reshape(-1, 3)) + .25)


class Drop(Bead):
    """The drop with a face of its own."""
    def __init__(self, mat, ink):
        super().__init__('drop', mat, 56); self.eyes = [ball(f'drop eye {s}', 1., ink) for s in SIDES]; self.lit = [ball(f'drop spark {s}', 1., spark()) for s in SIDES]; pts = []
        for i in range(25): a = -1 + 2 * i / 24; pts.append(((a, 0, .55 * a * a), (.24, .24, .24)))
        dark = Tree('drop mouth'); dark.set(Base_Color=lin(INK), Roughness=.4); self.mouth = mesh('drop smile', *melt('drop smile', pts, .06, 3, 14), dark.mat); wet = Tree('gleam'); wet.set(Base_Color=lin('#ffffff'), Alpha=.62); wet.emit(lin('#f2fff8'), .7); self.gleam = ball('gleam', 1., wet.mat, segments=24); self.all += [*self.eyes, *self.lit, self.mouth, self.gleam]; self.hide()
    def face(self, look=(0, 0), lid=0., smile=1., wet=1.):
        fx, fz = .3 * look[0], .26 * look[1]
        def on(x, z): x, z = clamp(x, -.8, .8), clamp(z, -.75, .75); d = V(x, -math.sqrt(max(.05, 1 - x * x - z * z)), z); d = d / np.linalg.norm(d); n = d; a = unit(np.cross(V(0, 0, 1), -n)) * 1.; m = np.stack([-a, -n, np.cross(-a, -n)], 1); m[:, 2] *= math.copysign(1, m[2, 2]); m[:, 0] *= math.copysign(1, m[0, 0]); return self.warp(d), self.turn @ m
        for e, q, s in zip(self.eyes, self.lit, SIDES): p, ax = on(.40 * s + fx, .16 + fz); e.matrix_world = matrix(p, ax, (.235 * self.r, .12 * self.r, .29 * self.r * max(.13, 1 - lid))); e.hide_render = False; q.matrix_world = matrix(p + ax @ V(-.07, -.11, .11) * self.r, ax, (.085 * self.r, .03 * self.r, .085 * self.r)); q.hide_render = lid > .4
        d = V(-.50, -.60, .62); d = d / np.linalg.norm(d); self.gleam.matrix_world = matrix(self.warp(d), self.turn @ ry(-38), (.20 * self.r * wet, .05 * self.r, .10 * self.r * wet)); self.gleam.hide_render = wet < .05
        p, ax = on(fx * 1.1, -.2 + fz); self.mouth.matrix_world = matrix(p, ax, .165 * self.r * smile); self.mouth.hide_render = False


class Lens(Patch):
    """A bubble of air inside him, seen through the jelly: a bright rim where the light comes out, a small window at the top."""
    def __init__(self, skin, r, lift=.04):
        T = Tree('lens'); u, v, e = attr(T, 'u'), attr(T, 'v'), attr(T, 'edge'); rim = T.mul(T.step(e, .60, .90), T.step(e, 1., .93)); side = T.add(.62, T.mul(.38, T.sub(T.mul(u, .6), T.mul(v, .8)))); glint = T.step(T.math('SQRT', T.add(T.sq(T.mul(T.add(u, .36), 1 / .8)), T.sq(T.sub(v, .42)))), .27, .15)
        T.set(Base_Color=lin('#dcfff0'), Roughness=.3, Alpha=T.math('MINIMUM', 1., T.add(T.mul(T.step(e, 1., .95), .20), T.add(T.mul(rim, T.mul(side, 1.05)), T.mul(glint, .95))))); T.emit(lin('#e2fff1'), .42); super().__init__(skin, 0, 0, r, r, T.mat, lift, 40, 16); paint(self.o, 'u', self.p[:, 0] / r); paint(self.o, 'v', self.p[:, 1] / r); self.o.hide_render = True
    def at(self, x, z, size): self.x, self.z = x, z; self.shape(0, 0, size); self.o.hide_render = size < .08


class Film(Bead):
    """The same bubble outside in the air: nearly nothing in the middle, a wet rim, two reflections of the window."""
    def __init__(self, rim='#2fbd7c', inner='#b4f7d4'):
        T = Tree('film'); f = T.n.new('ShaderNodeLayerWeight'); f.inputs['Blend'].default_value = .5; edge = f.outputs['Facing']; T.set(Base_Color=lin('#000000'), Roughness=.9, Specular_IOR_Level=0., Alpha=T.add(.26, T.mul(.66, T.step(edge, .48, .90)))); T.emit(T.mix(T.step(edge, .42, .88), lin(inner), lin(rim)), 1.)
        super().__init__('film', T.mat, 64); white = Tree('window'); white.set(Base_Color=lin('#ffffff'), Alpha=.9); white.emit(lin('#ffffff'), .8); self.win = [ball(f'window {i}', 1., white.mat) for i in range(2)]; self.all += self.win; self.o.visible_shadow = False; self.hide()
    def pose(self, at, r, stretch=1., tail=0., turn=one):
        super().pose(at, r, stretch, tail, turn)
        for o, (x, z, a, b, c) in zip(self.win, ((-.46, .48, .20, .13, 42), (.50, -.52, .10, .055, 45))): p = self.warp(V(x, -math.sqrt(1 - x * x - z * z), z)); o.matrix_world = matrix(p, ry(-c) if a > .15 else ry(c - 90), (a * r, .03 * r, b * r)); o.hide_render = r < .3


class Star:
    """A sour star out of a paper bag: soft fruit jelly rolled in sugar. Inside him the sugar is gone and it glows through the green."""
    def __init__(self, r=2.15):
        arms = [q for i in range(5) for a in [math.pi / 2 + i * TAU / 5] for q in cone((0, 0, 0), (r * .86 * math.cos(a), 0, r * .86 * math.sin(a)), r * .46, r * .19, .74, .07)]; co, faces = melt('star', arms, .075, 4, 18); T = Tree('sour star'); d = T.dist(0, 0); c = T.mix(T.step(d, .2 * r, 1. * r), lin('#ffd21f'), lin('#ff9a1c')); g = T.tex('ShaderNodeTexVoronoi', 5.2); grain = T.mul(T.step(g.outputs['Distance'], .42, .12), T.step(T.red(g.outputs['Color']), .30, .36)); c = T.mix(T.mul(grain, .62), c, lin('#fff6d8'))
        T.bump(grain, .8, .10); T.set(Base_Color=c, Roughness=.42, Subsurface_Weight=.5, Subsurface_Radius=(1., .55, .15), Subsurface_Scale=.6, Coat_Weight=.15); T.emit(lin('#ffb01f'), .12); self.out = mesh('star', co, faces, T.mat); U = Tree('sunk star'); f = U.n.new('ShaderNodeLayerWeight'); f.inputs['Blend'].default_value = .5; d = U.dist(0, 0); U.set(Base_Color=U.mix(U.step(d, .1 * r, .95 * r), lin('#ffd93f'), lin('#ff9f12')), Roughness=.9, Specular_IOR_Level=0., Alpha=U.mul(.96, U.step(f.outputs['Facing'], .98, .45))); U.emit(lin('#ffb21f'), .34); self.inn = mesh('sunk star', co, faces, U.mat); self.inn.visible_shadow = False; self.hide()
    def hide(self): self.out.hide_render = self.inn.hide_render = True
    def pose(self, at, turn, size=1.): self.out.hide_render = size < .05; self.out.matrix_world = matrix(at, turn, size)
    def sunk(self, at, turn, size): self.inn.hide_render = size < .05; m = np.diag((1, .16, 1.)) @ turn; self.inn.matrix_world = matrix(at, m, size)


class Own(Gloop):
    TABLE = {**Gloop.TABLE, **ACTS}
    WINDOW = {**Gloop.WINDOW, **VIEW}
    HOME = {'drop': 'hang', 'dome': 'idle'}
    def __init__(self):
        super().__init__(); F = self.forms['drop']; mat = F.skin.o.data.materials[0]; self.warm_up(mat); [paint(f.skin.o, 'warm', np.zeros(len(f.skin.rest))) for f in self.forms.values()]; k = F.skin
        self.arms = {s: Grow(k, k.spot(6.85 * s, -1.2), 2.45) for s in SIDES}; self.udder = Grow(k, k.spot(3.3, -5.3), 2.8); ink = self.eyes[0].data.materials[0]; self.drop = Drop(mat, ink); self.spray = [Bead(f'spray {i}', mat, 24) for i in range(9)]
        self.lens = Lens(k, 1.6); self.fizz = [Lens(k, .42) for _ in range(4)]; self.film = Film(); self.puff = [Film('#f0a51e', '#ffe9a0') for _ in range(3)]; self.star = Star(); self.loose = [self.drop, *self.spray, self.film, *self.puff, self.star]
    def warm_up(self, mat):
        """Lets golden light spread through the jelly where `warm` says so. Where it is 0 nothing changes."""
        t = mat.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'warm'
        for name, tone, k in (('Base Color', '#e8dc4a', .85), ('Emission Color', '#ffd94a', 1.)):
            m = t.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; ins = [i for i in m.inputs if i.enabled]; src = b.inputs[name].links[0].from_socket; g = t.nodes.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.inputs[1].default_value = k; t.links.new(a.outputs['Fac'], g.inputs[0]); t.links.new(g.outputs[0], ins[0]); t.links.new(src, ins[1]); ins[2].default_value = lin(tone); t.links.new([o for o in m.outputs if o.enabled][0], b.inputs[name])
        g = t.nodes.new('ShaderNodeMath'); g.operation = 'MULTIPLY_ADD'; t.links.new(a.outputs['Fac'], g.inputs[0]); g.inputs[1].default_value = .30; t.links.new(b.inputs['Emission Strength'].links[0].from_socket, g.inputs[2]); t.links.new(g.outputs[0], b.inputs['Emission Strength'])

    # ------------------------------------------------ the physics: one run from the first picture of the rest to the first picture of the rest
    def home(self, row, s): return 1 - ease(s / .28) * ease((LONG[row] - s) / .45)
    def rest_time(self, row, s):
        """Where in the loop of the rest he would be: it runs on from picture 0, and at the end it arrives at picture 0."""
        h = self.HOME[self.table[row]['form']]; _, n, fps = self.TABLE[h]; return (s if s < LONG[row] / 2 else s - LONG[row]) * fps / n
    def net(self, row):
        if row not in ACTS: return super().net(row)
        if row in self.nets: return self.nets[row]
        m = self.table[row]; src = inspect.getsource(m['drive']) + inspect.getsource(m.get('force') or tense) + inspect.getsource(Own.net) + inspect.getsource(Gloop.drives) + SELF_VERSION + repr(ACTS[row]); f = os.path.join(folder('gloop'), row + '-' + hashlib.md5(src.encode()).hexdigest()[:10] + '.npy')
        if not os.path.exists(f):
            t0 = time.time(); T = LONG[row]; j = self.forms[m['form']].jelly; h = self.HOME[m['form']]; still = self.net(h); q = self.table[h]['drive']; _, n0, fps0 = self.TABLE[h]; step = n0 / fps0 / len(still); own = dict(m)
            def mixed(t):
                s = t * T; w = self.home(row, s); a, b = q(self.rest_time(row, s)), m['drive'](s); o = {}
                for k in {*a, *b}: base = dict(muscle=np.ones(3), lead=1., heavy=1., stretch=1., at=(0, 0, 0)).get(k, 0.); u, v = (np.asarray(d.get(k, base), float) for d in (a, b)); o[k] = v + (u - v) * w
                return o
            own['drive'] = mixed; go = self.drives(own); push = m.get('force'); j.x, j.v = still[0].copy(), (still[1] - still[-1]) / (2 * step); n = 2 * ACTS[row][1]; every = int(math.ceil(T / n / (j.dt * m.get('fine', 1.)))); was = j.dt; j.dt = T / n / every; out = []
            for i in range(n):
                out.append(j.x.copy())
                for e in range(every):
                    s = (i + e / every) * T / n; a = go(s / T)
                    if push is not None: a['pull'] = np.asarray(a['pull']) + push(s, j.rest) * (1 - self.home(row, s))
                    j.step(**a)
            j.dt = was; j.sound(out); out = np.array(out)
            for i in range(n):      # the last wobble dies away into the rest
                s = i * T / n; w = ease((s - T + .55) / .5)
                if w > 0: q_ = (self.rest_time(row, s) % 1) * len(still); a = int(q_); out[i] += (lerp(still[a % len(still)], still[(a + 1) % len(still)], q_ - a) - out[i]) * w
            np.save(f, out); print('SIM %s %.0fs, %d steps' % (row, time.time() - t0, n * every), flush=True)
        self.nets[row] = np.load(f); return self.nets[row]
    def body(self, row, t):
        if row not in ACTS: return super().body(row, t)
        x = self.net(row); q = clamp(t) * len(x); i = min(len(x) - 1, int(q)); b = x[i + 1] if i + 1 < len(x) else self.net(self.HOME[self.table[row]['form']])[0]; return x[i] + (b - x[i]) * (q - i)

    # ------------------------------------------------ skin, face and things
    def pose(self, row, t):
        for x in self.loose: x.hide()
        for x in (self.lens, *self.fizz): x.o.hide_render = True
        if getattr(self, 'dyed', None): paint(self.dyed.o, 'rest', self.dyed.rest, 'FLOAT_VECTOR'); self.dyed = None
        if row not in ACTS: return super().pose(row, t)
        s = t * LONG[row]; m = self.table[row]; F = self.forms[m['form']]; [f.show(f is F) for f in self.forms.values()]; self.form = F; k = F.skin; x = self.body(row, t); co = Jelly.carry(x, F.ties); self.at, self.turn = self.middle(x, F); self.s = s
        for p in (self.phones, self.berry, self.pad): p.hide()
        w = self.home(row, s); a = {'look': (0, 0), 'lid': 0., 'mouth': (1.1, .62, 0.), 'wide': 1., 'shut': .5, **self.table[self.HOME[m['form']]]['face'](self.rest_time(row, s))}; b = {'look': (0, 0), 'lid': 0., 'mouth': (1.1, .62, 0.), 'wide': 1., 'shut': .5, **m['face'](s)}; o = dict(b)
        for q in ('look', 'lid', 'mouth', 'wide', 'shut'): u, v = np.asarray(a[q], float), np.asarray(b[q], float); o[q] = v + (u - v) * w if q != 'shut' else b[q]
        if 'look2' in b: o['look2'] = [np.asarray(v, float) + (np.asarray(a['look'], float) - v) * w for v in b['look2']]
        self.glow = np.zeros(len(co)); self.fresh = None; co = m['skin'](s, co, k) if 'skin' in m else co; self.co0 = co
        if m['form'] == 'dome': co[:, 2] = np.maximum(co[:, 2], -self.FOOT)
        shoulder = {}
        if 'grow' in m: co, shoulder = m['grow'](s, co)
        k.pose(self.co0); k.over = co if co is not self.co0 else None; thin = through(normals(co, k.tri))
        if self.fresh is not None:      # what is about to come off him already has the colour and the light of a drop
            f, high = self.fresh; thin = lerp(thin, .55 * thin + .25, f); rest = k.rest.copy(); rest[:, 2] += (high * 3.2 - .6 - rest[:, 2]) * f; paint(k.o, 'rest', rest, 'FLOAT_VECTOR'); self.dyed = k
        paint_(k.o, 'thin', thin); paint_(k.o, 'stain', np.zeros(len(co))); paint_(k.o, 'warm', self.glow); self.features(o, F, k, s); [q.shape(.10 * sin(t, .2 * i), .28 * sin(t, .3 * i), (1 + .08 * sin(t, .1 * i)) * o.get('air', 1.)) for i, q in enumerate(F.air)]
        if 'things' in m: m['things'](s)
        out = dict(head=(self.at[0], self.at[2], lean(self.turn)), carry=shoulder.get('tip', self.on((6.9, -1.0))), shoulder=shoulder.get('root', self.on((6.4, -1.0))))
        if m['form'] == 'drop': out.update(grip=GRIP, slack=0.)
        return out
    def features(self, o, F, k, s):
        lid = float(o['lid']); fx, fz = .020 * o['look'][0], .020 * o['look'][1]; up = float(o['wide']); two = o.get('look2'); f = o.get('flat', 0.)
        for i, (e, sparks, sh, side) in enumerate(zip(self.eyes, self.lit, F.shut, SIDES)):
            ex, ez = (fx, fz) if two is None else (.020 * two[i][0], .020 * two[i][1]); p, ax = k.frame(k.spot(2.5 * side + ex * 1.35, 1.1 + ez * 1.3), 0.); size = V(.86 * (1 + .25 * lid), .5, .98 * up * max(.08, 1 - lid * .95)); at_ = p + ax[:, 1] * .12
            if f > 0: q, r = self.mounds[i]; q = q - V(0, 0, .95 * r * lid); at_ = lerp(at_, q, f); u, _, v = np.linalg.svd(ax * (1 - f) + one * f + 1e-6); ax = u @ v; size = lerp(size, V(r * 1.0, r * .62, r * 1.12 * max(.10, 1 - lid * .95)), f)
            e.matrix_world = matrix(at_, ax, size); e.hide_render = lid > .82 and f < .5
            for q, (dx, dz, r) in zip(sparks, ((-.26, .36, .23), (.24, -.34, .11))): z = size[0] / .86; q.matrix_world = matrix(at_ + ax @ (V(dx * z, -.43 * size[1] / .5 - .02, dz * (1 - lid) * z)), ax, (r * z, r * .3, r * (1 - .6 * lid) * z)); q.hide_render = lid > .5
            sh.shape(.86, float(o['shut']), 0., fx, fz - .1); sh.o.hide_render = lid <= .82 or f >= .5
        w, sm, op = o['mouth']; F.mouth.shape(w * (1 - f) + 1e-3, sm, op * (1 - f), fx * 1.7, fz * 1.5); F.mouth.o.hide_render = f > .8; [c.shape(fx * 1.2, fz * 1.1, max(.01, (1 - f) * o.get('blush', 1.))) for c in F.cheeks]; [setattr(c.o, 'hide_render', f > .8) for c in F.cheeks]

    # ------------------------------------------------ tools for the actions
    def at_skin(self, x, z): k = self.form.skin; p, n = k.place(k.spot(x, z)); return p[0], n[0]
    def swell(self, co, k, x, z, high, wide):
        """The skin swells round the place (x, z) of its front."""
        if abs(high) < .01: return co
        t, b = k.spot(x, z); c = np.einsum('ijk,ij->ik', k.rest[t], b)[0]; d = np.linalg.norm(k.rest - c, axis=1) / wide; return co + normals(co, k.tri) * (high * np.exp(-d ** 2) * ss(k.rest[:, 2], 9.6, 8.4))[:, None]
    def ripple(self, co, k, x, z, since, high=.40, fast=18., long=6.0):
        """A ring that runs from one place over the whole body, as over water."""
        if since <= 0: return co
        t, b = k.spot(x, z); c = np.einsum('ijk,ij->ik', k.rest[t], b)[0]; d = np.linalg.norm(k.rest - c, axis=1) - fast * since; return co + normals(co, k.tri) * (high * math.exp(-1.1 * since) * np.cos(TAU * d / long) * np.exp(-(d / (.52 * long)) ** 2) * ss(k.rest[:, 2], 6.6, 3.2) * ease(since / .07))[:, None]
    def rows(self): return {k: v for k, v in self.table.items()}
    def moves(self):
        M = super().moves(); L = LONG
        # -------- a drop falls off him, is caught, looked at, and put back
        OFF, CATCH, IN = 1.12, 1.44, 3.36; R0 = 2.1; PALM = V(4.5, -4.2, -13.4)
        fall = lambda s: ease((s - .28) / .25) * (0. if s > OFF else 1.)
        M['act-drop'] = dict(form='drop',
            drive=lambda s: dict(roll=path([(.3, 0), (.7, 4), (1.1, 6), (1.3, -5), (1.7, -1), (2.1, 5), (3., 6), (3.2, 2), (3.4, -5), (3.7, 2), (4., 0)], s), at=(path([(.3, 0), (1.1, .5), (1.3, -.6), (2., .6), (3., .7), (3.4, -.9), (3.8, 0)], s), 0, 0), muscle=tense(.13 * fall(s) - .10 * bell(s, 1.22, .08) - .06 * bell(s, CATCH + .1, .1) + .10 * bell(s, 2.95, .12) - .24 * bell(s, IN + .07, .06) + .17 * bell(s, IN + .23, .06) - .11 * bell(s, IN + .39, .06) + .06 * bell(s, IN + .55, .06)), yaw=path([(.4, 0), (.7, 6), (1.6, 8), (3.2, 9), (3.6, 0)], s)),
            force=lambda s, X: V(.10, -.05, -.42)[None] * G * (fall(s) * ease((s - .3) / .7) * np.exp(-np.sum((X - V(3.4, -1.5, -5.4)) ** 2, 1) / 9.))[:, None] + V(-.9, .2, -1.1)[None] * G * (bell(s, IN + .03, .035) * np.exp(-np.sum((X - V(4.6, -1., 2.6)) ** 2, 1) / 8.))[:, None],
            face=lambda s: dict(look=path([(.3, V(-6, 0)), (.52, V(26, -30)), (1.2, V(26, -36)), (1.5, V(26, -40)), (1.75, V(34, -24)), (2.05, V(40, 0)), (3.05, V(40, 0)), (3.25, V(34, 20)), (3.5, V(24, 16)), (3.9, V(0, 0))], s), wide=path([(.4, 1), (.6, 1.2), (1.5, 1.24), (1.8, 1.05)], s), lid=max(path([(2.40, 0), (2.47, 1), (2.50, 1), (2.60, 0)], s), path([(IN - .02, 0), (IN + .07, 1), (IN + .50, 1), (IN + .62, 0)], s)), shut=-.62 if s > 3 else .5, mouth=path([(.35, V(1.1, .62, 0)), (.55, V(.62, -.25, .5)), (1.4, V(.72, -.3, .85)), (1.65, V(1.2, .62, .5)), (2.6, V(1.3, .66, .62)), (3.2, V(1.0, .5, .25)), (3.42, V(1.4, .7, .95)), (3.85, V(1.3, .66, .6)), (4.1, V(1.1, .62, 0))], s)),
            skin=lambda s, co, k: self.ripple(self.swell(co, k, 4.5, 2.8, 1.35 * ease((s - 3.28) / .1) * ease((3.70 - s) / .30), 2.6), k, 4.5, 2.8, s - IN - .02, .66),
            grow=lambda s, co: self.drop_grow(s, co, OFF, CATCH, IN, PALM), things=lambda s: self.drop_things(s, OFF, CATCH, IN, PALM, R0))
        # -------- a bubble rises in him and gets out at the top
        POP = 2.52; trail = lambda s: way([(.12, (-2.6, -4.9)), (.45, (-3.5, -3.7)), (.80, (-2.7, -1.6)), (1.06, (-.5, 1.0)), (1.22, (0, 1.9)), (1.42, (.1, 2.2)), (1.66, (1.4, 3.9)), (1.86, (2.45, 4.9)), (2.6, (2.5, 5.0))], s); fat = lambda s: path([(.12, 0), (.42, .85), (1.2, 1.), (1.8, 1.08), (1.92, 1.05), (2.08, 0)], s); big = lambda s: 0 if s > POP else path([(1.84, 0), (1.98, 1.5), (2.25, 2.75), (2.45, 3.1)], s)
        def after(s):
            x, z = trail(s); y = 0. if s < POP else 1.; return [(clamp((x - ex) * 13, -40, 40), clamp((z + (2.2 if s > 1.9 else 0) - 1.1) * 12, -38, 40)) for ex in (-2.5, 2.5)]
        def eyes(s):
            a = after(min(s, POP)); w = ease((s - .2) / .15) * ease((2.95 - s) / .2); return [V(*q) * w for q in a]
        M['act-bubble'] = dict(form='drop', trail=trail, fat=fat, big=big, pop=POP,
            drive=lambda s: dict(roll=path([(.2, 0), (.5, -5), (.9, -3), (1.3, 0), (1.7, 4), (1.95, 5), (2.45, 6), (2.56, -8), (2.8, 3), (3.05, 0)], s), at=(path([(.2, 0), (.5, -.5), (1.3, 0), (2.4, .5), (2.55, -1.1), (2.85, .3), (3.1, 0)], s), 0, path([(2.4, 0), (2.5, -.5), (2.58, 1.8), (2.8, 0)], s)), muscle=tense(.05 * math.sin(TAU * 4 * s) * ease((s - .1) / .2) * ease((1. - s) / .3) + path([(1.4, 0), (1.85, .16), (2.05, -.03), (2.40, -.14), (POP, -.17), (POP + .10, .42), (POP + .24, -.18), (POP + .42, .06), (POP + .6, 0)], s))),
            force=lambda s, X: V(-.35, 0, 1.5)[None] * G * (bell(s, POP + .05, .035) * ss(X[:, 2], 7.5, 2.))[:, None],
            face=lambda s: dict(look=(0, 0), look2=eyes(s), lid=max(path([(.45, 0), (.6, .30), (1.0, .34), (1.15, .12), (1.5, .16), (1.7, .42), (1.95, .30), (2.2, .05)], s), 0.) if s < POP else path([(2.92, 0), (2.98, 1), (3.0, 1), (3.10, 0)], s), wide=path([(.2, 1), (.35, 1.16), (.5, 1.02), (2.15, 1.), (2.3, 1.14), (POP, 1.18), (POP + .06, 1.42), (2.85, 1.3), (3.0, 1)], s), mouth=path([(.15, V(1.1, .62, 0)), (.32, V(.6, -.2, .35)), (.8, V(.65, .1, .10)), (1.25, V(.5, -.1, .42)), (1.75, V(.85, -.35, 0)), (2.0, V(.7, -.2, 0)), (2.3, V(.6, .1, .5)), (POP, V(.6, .1, .5)), (POP + .06, V(.95, -.3, 1.7)), (2.80, V(.95, -.1, 1.3)), (3.0, V(1.35, .66, .85)), (3.3, V(1.1, .62, .1))], s)),
            skin=lambda s, co, k: self.ripple(self.swell(co, k, *trail(s), path([(.12, 0), (.45, .75), (1.2, .85), (1.7, 1.2), (1.95, 1.7), (2.15, .55), (POP, .45), (POP + .05, -.5), (POP + .16, 0)], s), 1.9), k, 2.5, 5., s - POP, .42),
            grow=lambda s, co: self.start(s, co, POP), things=lambda s: self.bubble_things(s, trail, fat, big, POP))
        # -------- flat as a puddle, only the eyes are left, and up again
        UP = 2.50; low = -.68
        flat = lambda s: path([(.22, 0), (.38, .18), (.68, low - .02), (.84, low), (2.16, low), (2.32, low + .13), (UP - .05, low), (UP + .155, .30), (UP + .33, .03), (UP + .49, -.17), (UP + .66, .05), (UP + .84, 0)], s)
        M['act-flat'] = dict(form='dome', fine=.42, force=lambda s, X: V(0, 0, -1.1)[None] * G * ease((s - .52) / .14) * ease((2.42 - s) / .10) * np.ones((len(X), 1)),
            drive=lambda s: dict(muscle=tense(flat(s)), stretch=1 + .9 * flat(s), lead=path([(.3, 1), (.6, .5), (2.4, .5), (2.7, 1)], s), grip=path([(.3, 14), (.6, 26), (2.4, 26), (2.6, 8), (3.0, 14)], s), at=(path([(.8, 0), (1.1, -1.2), (1.4, -1.2), (1.68, 1.3), (1.84, 1.3), (2.1, 0)], s), 0, 0)),
            face=lambda s: dict(look=path([(.05, V(-10, 2)), (.16, V(26, 2)), (.30, V(20, 0)), (.42, V(0, 12)), (.6, V(0, 0)), (UP + .05, V(0, 0)), (UP + .2, V(0, 18)), (UP + .5, V(0, 0))], s), lid=max(path([(2.06, 0), (2.12, 1), (2.14, 1), (2.20, 0)], s), path([(2.27, 0), (2.36, .74), (UP, .8), (UP + .07, 0)], s)), wide=path([(UP, 1), (UP + .1, 1.3), (UP + .5, 1.)], s), mouth=path([(.05, V(1.1, .62, 0)), (.16, V(1.0, .7, 0)), (.42, V(.7, .3, .2)), (.6, V(.8, .3, 0)), (UP + .02, V(.9, .6, .4)), (UP + .16, V(1.4, .7, 1.3)), (UP + .55, V(1.35, .66, .8)), (UP + .95, V(1.1, .62, 0))], s), flat=ease((s - .44) / .24) * ease((UP + .10 - s) / .12), air=.8),
            skin=lambda s, co, k: self.puddle(s, co, k, UP))
        # -------- a sour star, seen melting inside him, and what comes of it
        AT, BURP = 1.62, 3.30
        inside = lambda s: way([(AT, (0, -1.6)), (1.85, (-.3, -4.2)), (2.2, (-2.5, -3.7)), (2.65, (1.3, -4.5)), (3.0, (1.7, -3.5)), (3.3, (.8, -2.6))], s); left = lambda s: path([(AT, .62), (1.8, 1.06), (2.1, 1.02), (3.0, .34), (3.2, 0)], s)
        def toss(s): u = clamp((s - 1.06) / (AT - 1.06)); a, b = V(10.4, -4.5, 3.2), V(0, -7.6, -1.0); return a + (b - a) * u + V(0, -2.2, 7.6) * 4 * u * (1 - u)
        def see(s):
            if s < 1.06: return V(40, 14)
            if s < AT: p = toss(s); return V(clamp(p[0] * 4.2, -40, 40), clamp((p[2] - 1) * 5, -30, 40))
            x, z = inside(min(s, 3.05)); return V(clamp(x * 13, -34, 34), -36)
        M['act-swallow'] = dict(form='drop',
            drive=lambda s: dict(roll=path([(.2, 0), (.5, 6), (.9, 6), (1.05, 8), (1.25, -4), (1.55, -7), (AT + .08, 4), (2.2, -4), (2.7, 3), (3.1, -2), (3.27, -4), (3.36, 5), (3.7, 0)], s), at=(path([(.2, 0), (.5, .8), (1., .7), (1.5, -.5), (1.8, 0), (2.3, -.4), (2.8, .4), (3.2, 0)], s), 0, path([(1.2, 0), (1.5, .9), (1.75, -.4), (2., 0)], s)), muscle=tense(path([(.3, 0), (.6, .08), (1.0, -.08), (1.2, .12), (1.55, .22), (AT + .12, -.17), (AT + .30, .12), (2.1, 0), (3.02, 0), (3.22, -.17), (BURP + .06, .30), (3.5, -.10), (3.7, 0)], s) + .035 * math.sin(TAU * 2.4 * s) * ease((s - 1.9) / .2) * ease((3.1 - s) / .2))),
            force=lambda s, X: V(0, .3, -1.4)[None] * G * (bell(s, AT + .04, .035) * np.exp(-np.sum((X - V(0, -4, -2.)) ** 2, 1) / 12.))[:, None],
            face=lambda s: dict(look=see(s) * ease((s - .25) / .12) * (1 if s < 3.05 else ease((3.2 - s) / .12)) if s < BURP else path([(BURP, V(0, 0)), (3.5, V(0, 4))], s), lid=max(path([(1.68, 0), (1.76, 1), (1.98, 1), (2.08, 0)], s), path([(2.52, 0), (2.58, 1), (2.60, 1), (2.69, 0)], s), path([(3.46, 0), (3.53, 1), (3.82, 1), (3.92, 0)], s)), shut=-.62, wide=path([(.3, 1), (.5, 1.22), (1.6, 1.25), (1.75, 1), (3.0, 1), (3.15, 1.25), (3.45, 1.32), (3.55, 1)], s), blush=path([(3.2, 1), (3.4, 1.35), (3.75, 1.35), (4.0, 1)], s), mouth=path([(.2, V(1.1, .62, 0)), (.5, V(1.3, .66, .75)), (1.0, V(1.15, .6, .5)), (1.25, V(1.1, .3, 1.2)), (1.50, V(1.5, .3, 2.7)), (AT - .02, V(1.5, .3, 2.7)), (AT + .08, V(.95, .5, 0)), (2.1, V(1.25, .72, 0)), (2.9, V(1.2, .66, 0)), (3.10, V(.75, -.35, 0)), (BURP - .04, V(.55, -.35, 0)), (BURP + .04, V(.62, -.1, 1.15)), (3.48, V(.55, -.1, .8)), (3.6, V(1.25, .74, .1)), (4., V(1.1, .62, 0))], s)),
            skin=lambda s, co, k: self.star_skin(s, co, k, inside, left, AT, BURP), grow=lambda s, co: self.star_grow(s, co, toss, AT), things=lambda s: self.star_things(s, toss, inside, left, AT, BURP))
        return M

    # -------- act-drop
    def drop_hand(self, s, OFF, CATCH, IN, P): return way([(.80, (8.2, -2.2, -2.6)), (1.10, (9.6, -3.4, -8.2)), (1.34, P + V(.5, 0, .2)), (CATCH, P), (1.55, P + V(.1, 0, -1.4)), (1.72, P + V(1.2, 0, -.2)), (2.02, (11.4, -3.6, .1)), (2.16, (11.6, -3.6, -.9)), (2.9, (11.5, -3.6, -.7)), (3.06, (12.0, -3.6, -1.9)), (3.24, (10.2, -3.8, 1.3)), (IN, (8.7, -4.0, 1.3)), (3.52, (10.4, -3.4, 2.4)), (3.7, (10.4, -3, -.5))], s)
    def drop_grow(self, s, co, OFF, CATCH, IN, P):
        u = ease((s - .28) / (OFF - .28)) if s < OFF else 0; back = 0 if s < OFF else math.exp(-9 * (s - OFF)) * (1 + .5 * math.sin(TAU * 5 * (s - OFF)))
        if s < OFF and u > .01: r = self.udder_root(co); L = lerp(.3, 4.6, ((s - .28) / (OFF - .28)) ** 1.7); self.tipz = r + V(.35, -.6, -1.) * V(1, 1, L); co = self.udder.bud(co, self.tipz, lerp(1.15, .26, ease((s - .55) / (OFF - .60))), lerp(1.15, 1.95, u)); fat = lerp(1.15, 1.95, u); c = self.tipz + unit(r - self.tipz) * fat; near = np.zeros(len(co)); near[self.udder.i] = ss(np.linalg.norm(co[self.udder.i] - c, axis=1) / fat, 1.9, 1.15) * ss(np.linalg.norm(self.udder.skin.rest[self.udder.i] - co[self.udder.i], axis=1), .3, 1.6); self.fresh = (near * ease((s - .62) / .36), np.clip((co[:, 2] - c[2]) / fat, -1, 1))
        elif back > .05: r = self.udder_root(co); co = self.udder.bud(co, r + V(.1, -.3, -1.8 * back), 1., .8)
        out = ease((s - .84) / .22) * ease((3.74 - s) / .26); tip = {}
        if out > .02:
            h = self.drop_hand(s, OFF, CATCH, IN, P); r = self.arm_root(1); low = float(ss(np.array(h[2]), -4., -11.)); b = r + lerp(V(3.0, -.8, -2.4), V(7.4, -1., -7.0), low); c = h + lerp(V(.3, 0, -3.0), V(.6, 0, -5.4), low)
            co = self.arms[1].arm(co, bow(r, b, c, h), 1.12, out, self.turn, palm=ease((s - 1.0) / .3) * ease((3.34 - s) / .14)); tip = dict(tip=self.arms[1].end, root=r); self.hand = self.arms[1].end
        return co, tip
    def udder_root(self, co): t, b = self.udder.spot; return np.einsum('ijk,ij->ik', co[t], b)[0]
    def arm_root(self, s): t, b = self.arms[s].spot; return np.einsum('ijk,ij->ik', self.co0[t], b)[0]
    def drop_things(self, s, OFF, CATCH, IN, P, R0):
        if s < OFF or s > IN + .06: return
        if s < CATCH: u = (s - OFF) / (CATCH - OFF); a = self.udder_root(self.co0) + V(.35, -.6, -3.2); b = P + V(0, 0, R0 * .98); p = V(lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u * u)); self.drop.pose(p, R0, 1 + .22 * math.sin(math.pi * u), .75 * (1 - .75 * u)); self.drop.face((0, -.5 + u), 1 - ease((s - OFF) / .12), .5 + .5 * ease((s - OFF) / .12), ease((s - OFF + .02) / .14)); return
        hop = lambda a, d: 0 if not a < s < a + d else 4 * (s - a) / d * (1 - (s - a) / d); up = 1.7 * hop(2.62, .26); st = 1 - .42 * ring(s, CATCH, 3.6, 5.) + .16 * bell(s, 1.95, .1) - .20 * bell(s, 2.60, .05) + .16 * (up > .3) - .30 * ring(s, 2.88, 4., 8.) - .15 * bell(s, 3.08, .06); size = R0 * path([(IN - .10, 1.), (IN + .03, .72), (IN + .07, .0)], s); p = self.hand + V(0, 0, size * .93 * st - .12 + up)
        if s > IN - .16: q, n = self.at_skin(4.5, 2.8); p = lerp(p, q + n * lerp(1.0, -.5, clamp((s - IN + .1) / .13)), ease((s - IN + .16) / .12))
        look = path([(1.5, V(0, .2)), (1.8, V(-.5, .5)), (2.1, V(-1., .55)), (3.0, V(-1., .55)), (3.2, V(-1., .1))], s); self.drop.pose(p, size, st, 0., ry(path([(2.0, 0), (2.25, -9), (2.9, -9), (3.2, -20)], s))); self.drop.face(look, max(path([(2.28, 0), (2.34, 1), (2.37, 1), (2.46, 0)], s), .9 * ease((s - 3.18) / .06)), 1.15) if size > .4 else None

    # -------- act-bubble
    def start(self, s, co, POP):
        """Both arms fly out when it bursts."""
        out = ease((s - POP - .01) / .09) * ease((POP + .52 - s) / .2); tip = {}
        if out > .02:
            for d in SIDES: r = self.arm_root(d); q = s - POP; h = r + V((3.9 + .5 * ring(s, POP + .08, 4.5, 4)) * d, -.8, 3.4 + 1.0 * ring(s, POP + .08, 4.5, 4) - 4 * max(0, q - .3)); co = self.arms[d].arm(co, bow(r, r + V(2.6 * d, -.4, -.4), h + V(.4 * d, 0, -2.4), h), 1.15, out, self.turn); tip = dict(tip=self.arms[d].end, root=r)
        return co, tip
    def bubble_things(self, s, trail, fat, big, POP):
        f = fat(s); x, z = trail(s); self.lens.at(x + .10 * math.sin(TAU * 3.1 * s), z, f); r = big(s); p, n = self.at_skin(2.5, 5.0)
        if r > .1: st = 1 + .10 * math.sin(TAU * 3.4 * s) * (.5 + .5 * ease((s - 2.0) / .2)); c = p + n * (r * .80 - .25) + V(.15 * math.sin(TAU * 1.7 * s), 0, .5 * ease((s - 2.) / .4)); self.film.pose(c, r, st); self.burst = c
        q = s - POP
        if 0 <= q < .55:
            if not hasattr(self, 'burst'): self.burst = p + n * 2.2 + V(0, 0, .5)
            for i, b in enumerate(self.spray): a = R(-72 + 24 * i + 8 * math.sin(5 * i)); v = V(math.sin(a) * (24 + 7 * math.sin(3 * i)), -5 + 2 * i % 7, math.cos(a) * 25 + 8 + 4 * math.sin(7 * i)); c = p + n * 2.2 + V(0, 0, .5) + V(math.sin(a), 0, math.cos(a)) * 1.6 + v * q + V(0, 0, -.5 * 150 * q * q); b.pose(c, (.70 + .26 * math.sin(4 * i)) * ease((.52 - q) / .22), 1.12, .14, swing((0, 0, 1), unit(v + V(0, 0, -150 * q))))

    # -------- act-flat
    def swim(self, i, s):
        """Where on the puddle eye i is and how far it is out: 0 sunk in the jelly, 1 up. They come up one after the other, and one is always a little ahead."""
        d = SIDES[i]; lag = .045 if (d > 0) == (s < 1.45) else 0.; x = path([(.60, 0), (.82, -3.2), (1.0, -3.2), (1.16, -5.8), (1.40, -5.8), (1.68, 5.9), (1.82, 5.9), (2.02, 0)], s - lag); u = s - (.78 if i == 0 else .91); out = 0. if u < 0 else 1 - math.exp(-9 * u) * math.cos(TAU * 3.2 * u); return x + 1.75 * d, min(out, 1.35)
    def puddle(self, s, co, k, UP):
        f = ease((s - .44) / .22) * ease((UP + .08 - s) / .12); self.mounds = [(V(0, -6, 0), 1.)] * 2
        if f <= 0: return co
        co = co.copy(); up = normals(co, k.tri)[:, 2]; self.mounds = []; add = np.zeros(len(co)); spots = []
        for i in (0, 1): x, out = self.swim(i, s); y = -3.6; d2 = ((co[:, 0] - x) / 1.7) ** 2 + ((co[:, 1] - y) / 1.7) ** 2; add = np.maximum(add, 1.9 * out * np.exp(-d2) * ss(up, -.1, .35)); spots.append((x, y, out, (up > .1) & (d2 < .35)))
        co[:, 2] += f * add
        for x, y, out, near in spots: z = float(co[near, 2].max()) if near.any() else -3.; r = 1.12 * clamp(.35 + .65 * out, .1, 1.12); self.mounds.append((V(x, y - 1.05, z - 1.5 + 1.42 * min(out, 1.15)), r))
        return co

    # -------- act-swallow
    def star_hand(self, s): return way([(.18, (6.0, 2.5, -2.4)), (.36, (9.0, .6, -1.6)), (.52, (10.6, -3.4, 1.6)), (.62, (10.5, -3.6, 1.2)), (.90, (10.4, -3.6, 1.3)), (1.00, (10.7, -3.8, -.4)), (1.08, (10.3, -3.8, 3.0)), (1.18, (9.9, -3.6, 3.6)), (1.5, (9.0, -3., 1.6)), (1.8, (8.0, -2, -1.))], s)
    def star_grow(self, s, co, toss, AT):
        out = ease((s - .16) / .16) * ease((1.78 - s) / .3); tip = {}
        if out > .02: h = self.star_hand(s); r = self.arm_root(1); co = self.arms[1].arm(co, bow(r, r + V(2.6, -.6, -2.0), h + V(.3, 0, -2.8), h), 1.12, out, self.turn, palm=ease((s - .3) / .2) * ease((1.4 - s) / .2)); tip = dict(tip=self.arms[1].end, root=r); self.hand = self.arms[1].end
        if s > 3.36:      # shy: one hand comes up to the mouth
            out = ease((s - 3.40) / .1) * ease((4.02 - s) / .18)
            if out > .02: r = self.arm_root(1); co = self.arms[1].arm(co, bow(r, r + V(2.4, -3.6, -.4), V(5.2, -9.4, -2.6), V(1.6, -8.9, -1.9 + .25 * math.sin(TAU * 4 * s))), 1.1, out, self.turn); tip = dict(tip=self.arms[1].end, root=r)
        return co, tip
    def star_skin(self, s, co, k, inside, left, AT, BURP):
        g = left(s) if s > AT else 0.
        if g > .02 or 3.0 < s < BURP: x, z = inside(s); t, b = k.spot(x, z); c = np.einsum('ijk,ij->ik', k.rest[t], b)[0]; d = np.linalg.norm(k.rest - c, axis=1); fade = clamp((s - AT) / .12) * ease((3.3 - s) / .25); self.glow = np.clip(fade * (.34 * np.exp(-(d / (1.2 + 2.4 * g)) ** 2) + .22 * np.exp(-(d / 5.5) ** 2)), 0, 1); co = self.swell(co, k, x, z, .75 * g * clamp((s - AT) / .1), 2.2)
        cheeks = .95 * path([(2.98, 0), (3.20, 1), (BURP, 1), (BURP + .06, 0)], s); co = self.swell(self.swell(co, k, 4.2, -.9, cheeks, 2.2), k, -4.2, -.9, cheeks, 2.2); return self.ripple(co, k, 0, -1.4, s - BURP, .36)
    def star_things(self, s, toss, inside, left, AT, BURP):
        k = self.form.skin
        if .16 < s < 1.06: self.star.pose(self.hand + V(0, -.1, 1.85), ry(12 * math.sin(TAU * 1.6 * s)) @ rz(16 * math.sin(TAU * .9 * s)), ease((s - .16) / .1))
        elif 1.06 <= s < AT: p = toss(s); u = (s - 1.06) / (AT - 1.06); self.star.pose(p, ry(-560 * u) @ rz(26 * math.sin(TAU * 1.3 * u)), 1. - .28 * ease((u - .75) / .25))
        elif AT <= s < 3.3:
            x, z = inside(s); p, n = self.at_skin(x, z); self.star.sunk(p + V(0, -.45, 0), ry(-200 * (s - AT) + 20 * math.sin(6 * s)) @ rz(48 * math.sin(TAU * .8 * (s - AT))), left(s))
            for i, f in enumerate(self.fizz):      # it fizzes away
                age = (s * 1.5 + i / 4) % 1; born = s - age / 1.5
                if AT + .25 < born < 2.95: a, b = inside(born); f.at(a + .7 * math.sin(3.7 * i + 9 * born) + .3 * math.sin(TAU * (age * 1.5 + i / 4)), b + .7 + 2.6 * age, (.55 + .6 * age) * ease((1 - age) / .2))
        q = s - BURP
        if 0 <= q < .80:
            m, n = self.at_skin(0, -1.3)
            for i, (f, (dx, dz, r)) in enumerate(zip(self.puff, ((9.6, 6.6, 1.9), (7.6, 9.6, 1.05), (10.6, 2.6, .75)))): u = 1 - math.exp(-3.6 * max(0, q - .04 * i)); gone = .76 - .10 * i; f.pose(m + V(dx * u + .25 * math.sin(9 * q + i), -3.5 - i, .1 + dz * u * (.40 + .95 * q) - 2.6 * math.sin(math.pi * min(1., u / .8))), 0 if q > gone or q < .04 * i else r * (.35 + .65 * ease(q / .16)), 1 + .14 * math.sin(20 * q + i))


def dump(who):
    """The melted shapes for preview/pre.py, which shows poses without Blender."""
    d = {}
    for n, f in who.forms.items(): d[n], d[n + ' faces'] = f.skin.rest, f.skin.faces
    for n, o in (('star', who.star.out), ('drop smile', who.drop.mouth)): d[n] = points(o.data); q = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', q); d[n + ' faces'] = q.reshape(-1, 4)
    np.savez(os.path.join(folder('gloop'), 'forms.npz'), **d); print('SHAPES saved', flush=True)


if __name__ == '__main__':
    who = Own()
    if 'sim' in sys.argv or not os.path.exists(os.path.join(folder('gloop'), 'forms.npz')): dump(who)
    if 'sim' in sys.argv: [who.net(r) for r in (sys.argv[sys.argv.index('sim') + 1:] or ACTS)]
    else: director.run(who)
