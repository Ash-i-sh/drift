"""Wisp the ghost: a very thin old sheet, really woven, with a frayed hem and two sewn-on patches, and a soft light inside that
breathes. The sheet is worked out as cloth (cloth.py), what she does is in moves.py; here she gets her material and her face."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from body import *
import director, moves, cloth, folds
from moves import MOVES, TABLE, ACTS, GRIP
from cloth import M, N, U, V as DOWNWARD, L, REST, ZROW, ACROSS, DOWN, grid
from props import Phones, Berry, Pad
V = lambda *a: np.array(a, float)
TOP, HEM, INK, BLUSH, ORANGE, BLUE, THREAD, MIST = '#eaf9f2', '#b2dfd3', '#2a2546', '#ff9dbb', '#ffab74', '#8b9dff', '#4a4463', '#dff7f0'
soft_rim(.30); S.cycles.max_bounces = 7; S.cycles.diffuse_bounces = 3; S.cycles.transmission_bounces = 5; S.cycles.transparent_max_bounces = 128; S.cycles.sample_clamp_indirect = 4.
VN = DOWNWARD
TRY = json.loads(os.environ.get('TRY', '{}'))
def tune(name, usual): return TRY.get(name, usual)      # other numbers for one look, to compare


class Dial:
    """A number in a material that every picture may set."""
    def __init__(self, T, name, v=0.): n = T.n.new('ShaderNodeValue'); n.label = name; n.outputs[0].default_value = v; self.o = n.outputs[0]
    def set(self, v): self.o.default_value = float(v)


def vec(T, name):
    a = T.n.new('ShaderNodeAttribute'); a.attribute_name = name; s = T.n.new('ShaderNodeSeparateXYZ'); T.t.links.new(a.outputs['Vector'], s.inputs[0]); return a.outputs['Vector'], *s.outputs[:3]


def scaled(T, u, v, su, sv, k=0.):
    """A texture place on the flat cloth, stretched along or across the threads."""
    c = T.n.new('ShaderNodeCombineXYZ'); T.put(c.inputs[0], T.mul(u, su)); T.put(c.inputs[1], T.mul(v, sv)); c.inputs[2].default_value = k; return c.outputs[0]


def noise(T, at, scale=1., detail=2., kind='FBM', rough=.5):
    n = T.n.new('ShaderNodeTexNoise'); n.noise_type = kind; n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; T.t.links.new(at, n.inputs['Vector']); return n.outputs['Fac'] if 'Fac' in n.outputs else n.outputs[0]


def weave(T, u, v, p):
    """Threads over and under each other: height, and how open the cloth is between them."""
    a, b = T.math('SINE', T.mul(u, math.pi / p)), T.math('SINE', T.mul(v, math.pi / p)); w1, w2 = T.abs(a), T.abs(b); over = T.step(T.mul(a, b), -.12, .12)
    return T.add(T.mul(w1, T.add(.35, T.mul(over, .65))), T.mul(w2, T.sub(1., T.mul(over, .65)))), T.mul(T.sub(1., w1), T.sub(1., w2))


def fabric(name, colour, patch=False):
    """Thin old linen: light goes through it, a little straight through the holes and most of it softened by the threads."""
    T = Tree(name); T.n.remove(T.bsdf); at, u, v, low = vec(T, 'flat'); D = {}
    p = .30 if not patch else .42; high, open_ = weave(T, u, v, p); slub = T.add(noise(T, scaled(T, u, v, 2.6, .16, 3.), 1., 3.), noise(T, scaled(T, u, v, .16, 2.6, 7.), 1., 3.))
    crease = noise(T, scaled(T, u, v, .42, .30), 1., 4., 'RIDGED_MULTIFRACTAL', .55); soft = noise(T, scaled(T, u, v, .22, .13, 2.), 1., 2.); age = noise(T, scaled(T, u, v, .12, .16, 9.), 1., 5.)
    # It lay folded in a cupboard for a hundred years: the lines of that never went out.
    def press(q, step, off): d = T.abs(T.sub(T.math('FRACT', T.add(T.math('DIVIDE', q, step), off)), .5)); return T.step(T.mul(d, step), .16, .0)
    wob = T.mul(T.sub(noise(T, scaled(T, u, v, .5, .5, 5.), 1., 2.), .5), .9); lines = T.math('MAXIMUM', press(T.add(u, wob), 5.1, .06), press(T.add(v, wob), 4.7, .33)) if not patch else 0.
    b = T.n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .55; b.inputs['Distance'].default_value = .09; T.put(b.inputs['Height'], T.add(T.mul(high, .30), T.mul(slub, .30))); b2 = T.n.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = tune('crease', .75) if not patch else .3; b2.inputs['Distance'].default_value = .60; T.put(b2.inputs['Height'], T.add(T.add(T.mul(crease, .34), T.mul(soft, .55)), T.mul(lines, .16))); T.t.links.new(b2.outputs['Normal'], b.inputs['Normal']); normal = b.outputs['Normal']
    c = colour(T, v, low); c = T.mix(T.mul(T.step(slub, 1.02, 1.32), .30), c, lin('#ffffff')); c = T.mix(T.mul(T.step(slub, .98, .72), .20 if not patch else 0.), c, lin('#8fbfb2')); c = T.mix(T.mul(T.step(T.add(high, T.mul(slub, .3)), .95, .25), .16 if not patch else .30), c, lin('#6fae9f' if not patch else '#6a4a48')); c = T.mix(T.mul(T.step(age, .52, .74), .16 if not patch else .1), c, lin('#b9a56f'))
    for k in ('solid', 'warm', 'inner'): D[k] = Dial(T, k, 1. if k == 'solid' else 0.)
    if not patch:
        c = T.mix(T.mul(attr(T, 'blush'), .78), c, lin(BLUSH)); c = T.mix(T.mul(attr(T, 'shade'), .55), c, lin('#5f8f92')); face_ = T.n.new('ShaderNodeLayerWeight'); face_.inputs[0].default_value = .5; c = T.mix(T.mul(T.step(face_.outputs['Facing'], .45, .97), tune('rim', .55)), c, lin('#7fb5aa'))      # round the edge there is more cloth in the way of the light
    diff = T.n.new('ShaderNodeBsdfDiffuse'); trans = T.n.new('ShaderNodeBsdfTranslucent'); sheen = T.n.new('ShaderNodeBsdfSheen'); clear = T.n.new('ShaderNodeBsdfTransparent'); glow = T.n.new('ShaderNodeEmission')
    for n in (diff, trans, sheen): T.put(n.inputs['Color'], c); T.t.links.new(normal, n.inputs['Normal'])
    diff.inputs['Roughness'].default_value = 1.; sheen.inputs['Roughness'].default_value = .5; T.put(glow.inputs['Color'], c); D['self'] = Dial(T, 'self', .05); T.put(glow.inputs['Strength'], D['self'].o)
    def mix(f, a, b_): m = T.n.new('ShaderNodeMixShader'); T.put(m.inputs[0], f); T.t.links.new(a.outputs[0], m.inputs[1]); T.t.links.new(b_.outputs[0], m.inputs[2]); return m
    def plus(a, b_): m = T.n.new('ShaderNodeAddShader'); T.t.links.new(a.outputs[0], m.inputs[0]); T.t.links.new(b_.outputs[0], m.inputs[1]); return m
    body = plus(mix(.10, mix(tune('through', .42) if not patch else .28, diff, trans), sheen), glow)
    if patch: cover = T.sub(1., T.mul(open_, .15))
    else:
        cover = attr(T, 'cover'); cover = T.mul(cover, T.sub(1., T.mul(open_, .18))); cover = T.add(cover, T.mul(T.step(slub, 1.0, 1.3), .10))
        # Seen from the side there are more threads in the way.
        lw = T.n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; T.t.links.new(normal, lw.inputs['Normal']); cosine = T.math('MAXIMUM', T.sub(1., lw.outputs['Facing']), .22); cover = T.sub(1., T.math('POWER', T.math('MAXIMUM', T.sub(1., cover), .002), T.math('DIVIDE', 1., cosine)))
        # The hem is worn away unevenly.
        edge = attr(T, 'edge'); cover = T.mul(cover, T.step(T.sub(edge, T.mul(noise(T, scaled(T, u, v, 1.5, .9, 4.), 1., 3.), .85)), -.30, -.12))
        # Thin: it goes by patches, along the threads, until nothing is left.
        q = T.add(T.mul(noise(T, scaled(T, u, v, .33, .22, 5.), 1., 4.), .75), T.mul(slub, .14)); cover = T.mul(cover, T.step(T.sub(T.add(T.mul(D['solid'].o, 1.32), -.04), q), -.30, .22))
    if patch: cover = T.mul(cover, D['solid'].o)
    top = mix(T.math('MINIMUM', T.math('MAXIMUM', cover, 0.), 1.), clear, body); T.t.links.new(top.outputs[0], T.out.inputs['Surface']); T.dial = D; return T


def sheet_colour(T, v, low): return T.ramp(low, (0., '#e2f3ed'), (.40, TOP), (.74, '#d3ebe3'), (1., HEM))


# ---------------------------------------------------------------- the face
def face_spot(x, z):
    """Where on the sheet the place (x, z) of the face lies, as (row, column). Arrays go too."""
    x, z = np.asarray(x, float), np.asarray(z, float); r = np.interp(-z, -ZROW, np.arange(M)); w = np.interp(r, np.arange(M), np.abs(REST[:, N // 4, 0])); return r, np.arcsin(np.clip(x / w, -1, 1)) / TAU * N


class Eye:
    """A dark wet eye set into the sheet. Where a lid covers it the eye is simply not there, so the cloth itself closes over it;
    only the dark line of the lashes is drawn. Light from the side of the window lies on it, and a second light from below."""
    W, H, NX = .98, 1.27, 56
    def __init__(self, side, material):
        n = self.NX; a = np.linspace(-1, 1, n + 1); X, Z = np.meshgrid(a, a, indexing='ij'); q = np.maximum(1e-9, np.hypot(X, Z)); k = np.maximum(np.abs(X), np.abs(Z)) / q; self.X, self.Z = (X * k).ravel(), (Z * k).ravel(); self.side = side     # a square net pressed into a disc
        i = np.arange(n * (n + 1)).reshape(n, n + 1)[:, :n].ravel(); f = np.stack([i, i + n + 1, i + n + 2, i + 1], 1); self.o = mesh(f'eye {side}', np.zeros((len(self.X), 3)), f, material); [paint(self.o, a_, np.zeros(len(self.X))) for a_ in ('see', 'line', 'ix', 'iz', 'spark')]
    def pose(self, p, ax, look, lid, joy, wide, tilt, swirl=0., under=None, bare=0.):
        X, Z = self.X, self.Z; w, h = self.W * (1 + .55 * (wide - 1)), self.H * wide; r2 = X ** 2 + Z ** 2; y = -.30 * np.sqrt(np.maximum(0, 1 - r2)) - .05; s = self.side; squash = 1 - .30 * joy
        co = p + (np.stack([X * w, y, Z * h], 1)) @ ax.T; arch = 1 - X ** 2
        # The two lids: the upper one comes down to a soft curve, the lower one comes up into a happy arch.
        k_ = ease(lid); shut = ss(lid, .70, 1.); line_ = -.50 + .40 * X ** 2; down = lerp(1.35, -.50, k_) + lerp(-.62, .40, k_ ** 3) * X ** 2 + tilt * s * X * .55; up = lerp(-1.4 + 0 * X, .30 * arch - .20 + .02, ease(joy)); up = np.maximum(up, lerp(-1.4 + 0 * X, line_, shut)); down = np.where(joy > .02, np.minimum(down, lerp(1.35, .30 * arch + .02, ease(joy))), down); up = np.minimum(up, down)
        d = np.minimum(down - Z, Z - up); closed = max(lid, joy) > .02; see = np.clip(d / .05 + .5, 0, 1); see = see * (1 - ss(joy, .85, 1.)) * (1 - ss(lid, .93, 1.)); inside = ss(1.0 - np.sqrt(r2), 0, .03); lash = np.maximum(np.exp(-((Z - down) / .115) ** 4) * (lid > .02) , np.exp(-((Z - up) / .125) ** 4) * (joy > .02)) if closed else 0 * X; taper = ss(1.0 - np.abs(X), 0., .16); lash = lash * taper
        move(self.o, co); paint(self.o, 'see', see * inside); paint(self.o, 'line', lash * (ss(1.0 - np.sqrt(r2), -.02, .02))); gx, gz = look
        paint(self.o, 'ix', X - gx * .20); paint(self.o, 'iz', Z * h / w - gz * .20)
        # one big light and one small one; they stay on the side of the window while the eye turns under them
        t = swirl * 5.; bx, bz = -.30 - .10 * gx, .42 - .08 * gz; big = ss(1 - np.hypot((X - bx) / .30, (Z - bz) / .27), 0., .22); small = ss(1 - np.hypot((X - .34 + .06 * gx) / .15, (Z + .42) / .13), 0., .3) * .85; paint(self.o, 'spark', np.maximum(big, small) * see * inside * (1 if under is None else 1 - under(co))); self.bare.set(bare)


def eye_material():
    T = Tree('eye'); bare = Dial(T, 'bare'); Eye.bare = bare; x, z = attr(T, 'ix'), attr(T, 'iz'); see, lash, light = attr(T, 'see'), attr(T, 'line'), attr(T, 'spark'); r = T.math('SQRT', T.add(T.sq(x), T.sq(z)))
    c = T.mix(T.step(r, .30, .62), lin('#07060f'), lin('#2c2652')); below = T.mul(T.step(T.sub(T.mul(x, .15), z), -.05, .95), T.step(r, .28, .60)); streak = noise(T, scaled(T, T.math('ARCTAN2', x, z), r, 5., 1.2), 1.4, 2.); c = T.mix(T.mul(below, T.add(.55, T.mul(streak, .7))), c, lin('#7d74c9')); c = T.mix(T.step(r, .86, 1.12), c, lin('#0d0a1c')); c = T.mix(T.mul(T.step(z, .10, .95), .75), c, lin('#090713')); c = T.mix(light, c, lin('#ffffff')); c = T.mix(T.step(lash, .35, .65), c, lin(INK))
    glow = T.add(T.mul(light, 1.0), T.mul(T.mul(below, see), .10)); T.set(Base_Color=c, Roughness=1., Coat_Weight=0., Specular_IOR_Level=0., Alpha=T.math('MAXIMUM', see, T.step(lash, .25, .6))); rim_ = T.mul(T.step(r, .74, .98), bare.o); T.emit(T.mix(rim_, c, lin('#8f86e6')), T.add(glow, T.mul(rim_, 1.1))); return T.mat


class Smile:
    """Her mouth, sewn into the sheet: it moves with the cloth. A line that smiles or turns down, opens, shows a tongue and lets
    a little of the light out."""
    NU, NV = 44, 13
    def __init__(self, x=0., z=.05, line=.15):
        self.x, self.z, self.line = x, z, line; nu, nv = self.NU, self.NV; f = [(a * (nv + 1) + b, (a + 1) * (nv + 1) + b, (a + 1) * (nv + 1) + b + 1, a * (nv + 1) + b + 1) for a in range(nu) for b in range(nv)]
        T = Tree('mouth'); edge = attr(T, 'edge'); low = attr(T, 'low'); self.warm = Dial(T, 'warm', 0.); self.bare = Dial(T, 'bare'); inky = T.mix(self.bare.o, lin(INK), lin('#8f86e6')); line_ = T.step(edge, 1., .72); c = T.mix(T.step(low, .02, .30), lin('#3a1836'), lin('#e8748a')); c = T.mix(line_, inky, c); T.set(Base_Color=c, Roughness=.5, Coat_Weight=.15); T.emit(T.mix(line_, lin('#8f86e6'), lin('#ff9a6a')), T.add(T.mul(T.mul(line_, self.warm.o), .5), T.mul(T.sub(1., line_), T.mul(self.bare.o, 1.15)))); self.o = mesh('mouth', np.zeros(((nu + 1) * (nv + 1), 3)), f, T.mat)
    def pose(self, x, n, width, smile, open_, dx=0., dz=0., power=2.4):
        w = self.line; u = np.linspace(-1, 1, self.NU + 1); v = np.linspace(0, 1, self.NV + 1); top = smile * u ** 2 - smile * .5; q = np.sqrt(np.maximum(0, 1 - np.abs(u) ** power)); up = top + w * np.maximum(.3, q) + .28 * open_ * q; low = top - w * np.maximum(.3, q) - .72 * open_ * q
        X = np.repeat(u * (width + w * .4), self.NV + 1); Z = (up[:, None] + (low - up)[:, None] * v[None]).ravel(); deep = np.minimum(np.minimum(v[None] * (up - low)[:, None], (1 - v[None]) * (up - low)[:, None]), ((1 - np.abs(u)) * width)[:, None]).ravel(); edge = 1 - np.clip(deep / (2 * w), 0, 1) if open_ > .05 else np.ones_like(deep); tongue = ss(v[None] + .16 * np.cos(1.9 * u[:, None]) - .08, .58, .74) * ss(-np.abs(u)[:, None], -.84, -.66); tongue = np.broadcast_to(tongue, (self.NU + 1, self.NV + 1)).ravel() * min(1, open_ * 1.6)
        r, c = face_spot(X + self.x + dx, Z + self.z + dz); move(self.o, grid(x, r, c) + grid(n, r, c) * .09); paint(self.o, 'edge', edge); paint(self.o, 'low', tongue)


# ---------------------------------------------------------------- what else is on the sheet or in the air
class Patchwork:
    """A square of other cloth, sewn on by hand: it bends with the sheet, its edge is frayed, the stitches pull it down."""
    def __init__(self, x, z, size, turn, colour, seed):
        self.r, self.c = (float(q) for q in face_spot(x, z)); n = 22; a = np.linspace(-1, 1, n); A, B = np.meshgrid(a, a, indexing='ij'); g = np.random.default_rng(seed); rag = 1 + .035 * g.normal(size=(n, n)) * (np.maximum(np.abs(A), np.abs(B)) > .97); k, s = math.cos(R(turn)), math.sin(R(turn)); X, Z = A * size * rag, B * size * .94 * rag; P, Q = X * k + Z * s, Z * k - X * s
        self.rc = self.place(P, Q); hold = np.minimum.reduce([np.hypot(A - p, (B - q)) for p in (-.62, 0, .62) for q in (-.86, .86)]); self.lift = (.05 + .11 * ss(hold, .05, .5) * (.8 + .4 * g.random((n, n)))).ravel(); i = np.arange(n * n).reshape(n, n); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        T = fabric(f'patch {seed}', lambda T, v, low: lin(colour), True); self.T = T; self.o = mesh(f'patch {seed}', np.zeros((n * n, 3)), f, T.mat); m = self.o.modifiers.new('thick', 'SOLIDIFY'); m.thickness = .06; m.offset = 1; paint(self.o, 'flat', np.stack([X.ravel(), Z.ravel(), 0 * X.ravel()], 1), 'FLOAT_VECTOR')
        st = []
        for p in (-.62, 0, .62):
            for q in (-1, 1): j = g.normal(size=4) * .06; line = np.linspace(-1, 1, 7); st.append((p * size + j[0] + line * (.05 + j[1]), q * size * .94 + line * (.36 + j[2])))
        X = np.array([a for a, _ in st]); Z = np.array([b for _, b in st]); self.src = self.place((X * k + Z * s), (Z * k - X * s)); arch = 1 - np.linspace(-1, 1, 7) ** 4; self.up = np.tile(.05 + .16 * arch, len(st)); cu = bpy.data.hair_curves.new('stitches'); cu.add_curves([7] * len(st)); o = bpy.data.objects.new('stitches', cu); S.collection.objects.link(o); cu.materials.append(plain('thread', THREAD, .8, sheen=.3)); rad = cu.attributes.new('radius', 'FLOAT', 'POINT'); rad.data.foreach_set('value', np.full(7 * len(st), .115, 'f4')); self.cu, self.so = cu, o
    def place(self, du, dv): i = int(round(self.r)); w = float(ACROSS[i].mean()); return self.r - dv / float(DOWN[min(i, M - 2)].mean()), self.c + du / w
    def pose(self, x, n):
        i, j = int(round(self.r)), int(round(self.c)) % N; far = lambda a, b: float(np.linalg.norm(grid(x, *a) - grid(x, *b))); su = far((i, j + 5.), (i, j - 5.)) / (10 * float(ACROSS[i].mean())); sv = far((i + 4., j), (i - 4., j)) / (8 * float(DOWN[min(i, M - 2)].mean())); su, sv = min(1.15, 1 / max(.3, su)), min(1.1, 1 / max(.5, sv)); fit = lambda q: (self.r + (q[0] - self.r) * sv, self.c + (q[1] - self.c) * su)
        r, c = (q.ravel() for q in fit(self.rc)); move(self.o, grid(x, r, c) + grid(n, r, c) * self.lift[:, None]); r, c = (q.ravel() for q in fit(self.src)); self.cu.attributes['position'].data.foreach_set('vector', (grid(x, r, c) + grid(n, r, c) * self.up[:, None]).astype('f4').ravel()); self.cu.update_tag()


class Fray:
    """The loose ends of the threads along the hem, most of them short, a few long ones."""
    K = 6
    def __init__(self, count=760, seed=4):
        g = np.random.default_rng(seed); self.c = np.sort(g.random(count) * N); self.r = M - 1.02 - g.random(count) * 1.1; self.len = .22 + .85 * g.random(count) ** 3.2 + .9 * (g.random(count) > .965) * g.random(count); self.side = g.normal(size=count) * .42; self.curl = g.normal(size=count) * .55; self.out = g.normal(size=count) * .32; cu = bpy.data.hair_curves.new('fray'); cu.add_curves([self.K] * count); self.o = bpy.data.objects.new('fray', cu); S.collection.objects.link(self.o); s = np.linspace(0, 1, self.K); self.s = s; rad = cu.attributes.new('radius', 'FLOAT', 'POINT'); rad.data.foreach_set('value', np.tile(.040 * (1 - .55 * s), count).astype('f4')); self.cu = cu
        T = Tree('fray'); T.n.remove(T.bsdf); a, b = T.n.new('ShaderNodeBsdfDiffuse'), T.n.new('ShaderNodeBsdfTranslucent'); a.inputs['Color'].default_value = b.inputs['Color'].default_value = lin('#bfe8dc'); m = T.n.new('ShaderNodeMixShader'); T.t.links.new(a.outputs[0], m.inputs[1]); T.t.links.new(b.outputs[0], m.inputs[2]); t = T.n.new('ShaderNodeBsdfTransparent'); f = T.n.new('ShaderNodeMixShader'); self.solid = Dial(T, 'solid', .8); T.put(f.inputs[0], self.solid.o); T.t.links.new(t.outputs[0], f.inputs[1]); T.t.links.new(m.outputs[0], f.inputs[2]); T.t.links.new(f.outputs[0], T.out.inputs['Surface']); cu.materials.append(T.mat)
    def pose(self, x, n, v):
        p = grid(x, self.r, self.c); d = p - grid(x, self.r - 3, self.c); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; a = grid(x, self.r, self.c + .8) - grid(x, self.r, self.c - .8); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; nn = grid(n, self.r, self.c); late = -grid(v, self.r, self.c) * .035; big = np.linalg.norm(late, axis=1)[:, None]; late *= np.minimum(1, .8 / np.maximum(big, 1e-6)); s = self.s[None, :, None]
        way = d * .75 + V(0, 0, -.35) + a * self.side[:, None] + nn * self.out[:, None]; line = p[:, None] + (way[:, None] * s + (a * self.curl[:, None] + late)[:, None] * s ** 2) * self.len[:, None, None]; self.cu.attributes['position'].data.foreach_set('vector', line.astype('f4').ravel()); self.cu.update_tag()


class Mist:
    """Soft puffs that face the camera. Many faint ones make a strand of mist, a breath or the glow round a light."""
    def __init__(self, name, count, colour=MIST, strength=1., power=1.):
        self.n = count; f = np.arange(4 * count).reshape(-1, 4); self.o = mesh(name, np.zeros((4 * count, 3)), f); T = Tree(name); T.n.remove(T.bsdf); at, x, y, k = vec(T, 'puff'); r = T.math('SQRT', T.add(T.sq(x), T.sq(y))); a = T.math('POWER', T.step(r, 1., 0.), power); e = T.n.new('ShaderNodeEmission'); self.colour = e.inputs['Color']; e.inputs['Color'].default_value = lin(colour); e.inputs['Strength'].default_value = strength; self.strength = e.inputs['Strength']; t = T.n.new('ShaderNodeBsdfTransparent'); m = T.n.new('ShaderNodeMixShader'); T.put(m.inputs[0], T.mul(a, k)); T.t.links.new(t.outputs[0], m.inputs[1]); T.t.links.new(e.outputs[0], m.inputs[2]); T.t.links.new(m.outputs[0], T.out.inputs['Surface']); self.o.data.materials.append(T.mat); self.q = np.array(((-1, -1), (1, -1), (1, 1), (-1, 1)), float); self.o.visible_shadow = False; self.o.visible_diffuse = False; self.o.visible_transmission = False; self.o.visible_glossy = False
    def pose(self, p, r, a, flat=1.):
        n = self.n; p = np.asarray(p, float); r = np.broadcast_to(r, (n,)); a = np.broadcast_to(a, (n,)); co = p[:, None] + np.stack([self.q[None, :, 0] * r[:, None], 0 * r[:, None] + 0 * self.q[None, :, 0], self.q[None, :, 1] * r[:, None] * flat], 2); move(self.o, co.reshape(-1, 3)); paint(self.o, 'puff', np.concatenate([np.tile(self.q, (n, 1)), np.repeat(a, 4)[:, None]], 1), 'FLOAT_VECTOR')


def lamp(name, energy, colour, radius):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = energy; l.color = lin(colour)[:3]; l.shadow_soft_size = radius; o = bpy.data.objects.new(name, l); S.collection.objects.link(o); o.visible_camera = False; return o


def knot_shape():
    """A real overhand knot of thick cloth, as a line in space."""
    t = np.linspace(0, TAU, 150, False); p = np.stack([np.sin(t) + 2 * np.sin(2 * t), -.75 * np.sin(3 * t), np.cos(t) - 2 * np.cos(2 * t)], 1) * .36; return p


class Wisp:
    FOOT = 8.5; PPU = 10; SAMPLES = 48; LOOK = float(os.environ.get('LOOK', 10)); TABLE = TABLE
    WINDOW = {'rope': (0, .3, 40, 32), 'free': (0, .4, 32, 28), 'floor': (0, .8, 34, 25)}
    def __init__(self):
        i = np.arange(M * N).reshape(M, N); j = np.roll(i, -1, 1); f = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4); self.T = fabric('sheet', sheet_colour); self.o = mesh('sheet', REST.reshape(-1, 3), f, self.T.mat); sd = self.o.modifiers.new('smooth', 'SUBSURF'); sd.levels = sd.render_levels = 1; self.tri = np.concatenate([f[:, (0, 1, 2)], f[:, (0, 2, 3)]])
        low = np.repeat((L / L[-1])[..., None], 1, 2)[..., 0]; paint(self.o, 'flat', np.stack([U, VN, low], 2).reshape(-1, 3), 'FLOAT_VECTOR'); left = (L[-1] - L); paint(self.o, 'edge', left.ravel()); z = ZROW[:, None] + 0 * U
        cover = .80 - .06 * ss(z, 1., -2.) - .34 * ss(z, -2.5, -8.0) - .55 * ss(z, 8.7, 10.2); paint(self.o, 'cover', cover.ravel()); self.cover = cover; [paint(self.o, k, np.zeros(M * N)) for k in ('blush', 'shade')]; X, Y, Z = REST[..., 0], REST[..., 1], REST[..., 2]; self.front = Y < 0
        self.cheek = sum(np.exp(-(np.hypot((X - s * 3.75) / 1.12, (Z - .72) / .70)) ** 3.2) for s in (-1, 1)) * self.front
        ink = eye_material(); self.eyes = {s: Eye(s, ink) for s in (-1, 1)}; self.mouth = Smile(); self.sewn = [Patchwork(3.0, -4.3, 1.45, 12, ORANGE, 1), Patchwork(-3.3, -5.0, 1.35, -9, BLUE, 2)]; self.fray = Fray(); self.strand = Mist('strand', 40); self.breath = Mist('breath', 60); self.halo = Mist('halo', 3, '#ffc55c', 1.15, 1.2)
        self.light = lamp('light', 1., '#f4fff9', 1.7); self.low = lamp('low light', 1., '#f4fff9', 1.2); self.out = lamp('lantern', 0., '#ffd9a0', .7); self.core = Mist('core', 1, '#fff3cf', 2.0, .8); self.heart = Mist('heart', 2, '#fffaf0', 1.25, 1.5); self.phones = Phones(6.9, 1.6, 7.6, (0, 0, 0), cup=1.9); self.berry = Berry(1.05); self.pad = Pad(.90); k = knot_shape(); self.knot = None; self.k = k
        self.tied = self.make_knot(); self.last = None

    def make_knot(self):
        """The knot itself, of the same cloth, with the folds running along it."""
        p = self.k; n = len(p); t = np.roll(p, -1, 0) - np.roll(p, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; u = np.cross(t, V(0, 1, 0)); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(t, u); m = 36; a = np.arange(m) / m * TAU; co = []
        for i in range(n): r = .50 * (1 + .10 * np.sin(5 * a + i * .06) + .07 * np.sin(9 * a - i * .11)); co.append(p[i] + np.outer(np.cos(a) * r, u[i]) + np.outer(np.sin(a) * r, w[i]))
        co = np.array(co); i = np.arange(n * m).reshape(n, m); i2, i3 = np.roll(i, -1, 0), np.roll(i, -1, 1); f = np.stack([i, i2, np.roll(i2, -1, 1), i3], -1).reshape(-1, 4); T = fabric('knotted', lambda T, v, low: lin('#b4e2d5'), True); T.dial['solid'].set(1.); o = mesh('knot', co.reshape(-1, 3), f, T.mat); paint(o, 'flat', np.stack([np.tile(a * .5, n), np.repeat(np.arange(n) * .06, m), np.zeros(n * m)], 1), 'FLOAT_VECTOR'); o.hide_render = True; return o

    # ------------------------------------------------ one picture
    def pose(self, row, t):
        m = MOVES[row]; F_ = {**m['face'](t)}; n = TABLE[row][1]; X = self.net(row)
        if m.get('still'): q = clamp(t) * (n - 1); i = min(n - 2, int(q)); x = X[i] + (X[i + 1] - X[i]) * (q - i); v = np.zeros_like(x)
        else: q = (t % 1) * n; i = int(q + 1e-6) % n; k = q - int(q + 1e-6); act = row in ACTS or row in director.ONCE; i2 = min(n - 1, i + 1) if act else (i + 1) % n; x = X[i] + (X[i2] - X[i]) * k; v = (X[i2] - X[max(0, i - 1) if act else i - 1]) / 2 * n / moves.secs(row)
        o = moves.wish(row, t); return self.dress(row, t, np.asarray(x, float), np.asarray(v, float), o, F_)
    def net(self, row):
        if self.last is None or self.last[0] != row: self.last = (row, moves.sheet(row))
        return self.last[1]
    def dress(self, row, t, x, v, o, F_):
        turn, at, big = np.asarray(o['turn']), np.asarray(o['at']), o['grow']; warm, solid, glow, blush = F_.get('warm', 0.), F_.get('solid', 1.), F_.get('glow', 1.), F_.get('blush', 1.); hood = F_.get('hood', 0.); T = self.T; shade = np.zeros((M, N)); hold = F_.get('hold')
        x = folds.drape(x, turn, t); calm = folds.smooth_face(x); side_ = folds.outward(calm, turn); self.flat_x = calm
        if hood > .01:
            x, edge = folds.hood(x, turn, at, {s: o['hands'][s]['at'] for s in (-1, 1)}, hood); q_ = (x - at) @ turn; d_ = edge(q_[..., 0]) - q_[..., 2]; shade += .85 * ss(d_, .02, .20) * (1 - ss(d_, .5, 2.3)) * ss(np.cos(cloth.TH), .1, .5)[None]
        look_ = [R(q) * 1.15 for q in F_.get('look', (0, 0))]; x = folds.clear(x, turn, at, big, F_.get('mouth', (1.12, .5, 0.)), 1.5 * clamp(look_[0], -.55, .55), .8 * clamp(look_[1], -.55, .55)) if row not in ('eat', 'worried', 'music') else x
        nn = folds.outward(x, turn); shade += tune('deep', .85) * folds.hollows(x, nn) * (1 - .45 * folds.FACE)
        self.x, self.nn, self.v = x, nn, v; lx, lz = (R(q) * 1.15 for q in F_.get('look', (0, 0))); self.face = F_
        # the eyes: they slide over the face and turn, the head follows later
        gx, gz = clamp(lx, -.55, .55), clamp(lz, -.55, .55)
        for s, e in self.eyes.items():
            ex, ez = 2.55 * s + 1.15 * gx, 2.95 + .95 * gz; r, c = face_spot(ex, ez); rr, cc = np.meshgrid(r + np.array((-2., 0, 2.)), c + np.array((-2., 0, 2.))); p = grid(calm, rr, cc).mean((0, 1)); y = V(ex / 7.3 ** 2, -math.sqrt(max(.05, 1 - (ex / 7.3) ** 2 - ((ez + .6) / 7.9) ** 2)) / 4.6, (ez + .6) / 7.9 ** 2); y = turn @ unit(y); up = turn @ V(0, 0, 1); up = unit(up - y * (up @ y)); ax = np.stack([np.cross(up, y) * -1. if np.cross(up, y) @ (turn @ V(1, 0, 0)) < 0 else np.cross(up, y), -y, up], 1); scare = F_.get('scare', 0.)
            e.pose(p + y * .03, ax * big ** .8, (gx / .5, gz / .5), F_.get('lid', 0.) + .24 * scare, F_.get('joy', 0.), F_.get('wide', 1.), F_.get('tilt', .0) + .85 * scare, F_.get('swirl', 0.), (lambda co: ss(((co - at) @ turn)[:, 2] - edge(((co - at) @ turn)[:, 0]), -.1, .1)) if hood > .01 else None, 1 - ease(solid / .5)); d = np.hypot((REST[..., 0] - ex) / 1.55, (REST[..., 2] - ez) / 1.85); shade += .55 * np.exp(-d ** 4) * self.front
        w, sm, op = F_.get('mouth', (1.12, .5, 0.)); self.mouth.pose(calm + side_ * .10, side_, w, sm, op, 1.5 * gx, .8 * gz, F_.get('round', 2.4)); self.mouth.warm.set((.9 * glow if F_.get('lamp') is not None or F_.get('orb') and op > 1. else .05 * glow) if op > .3 else 0.); self.mouth.bare.set(1 - ease(solid / .5))
        paint(self.o, 'blush', (self.cheek * np.clip(blush, 0, 2) * .62).ravel()); paint(self.o, 'shade', np.clip(shade, 0, 1).ravel()); move(self.o, x.reshape(-1, 3)); T.dial['solid'].set(solid)
        for p in self.sewn: p.pose(x, nn); p.T.dial['solid'].set(ease((solid - .20) / .35)); p.so.hide_render = solid < .36
        self.fray.pose(x, nn, v); self.fray.solid.set(.80 * ease((solid - .35) / .35)); self.fray.o.hide_render = solid < .36
        # the light inside, and the one that may be out
        cool, gold, pink = np.array(lin('#ecfff6')[:3]), np.array(lin('#ffc27a')[:3]), np.array(lin('#ff7fa6')[:3]); col = cool + (gold - cool) * clamp(warm); col = col + (pink - col) * .75 * clamp(F_.get('pink', 0.)); place = F_.get('lamp'); place = at + turn @ V(0, .5, -.6) if place is None else V(*place); energy = tune('light', 420.) * glow * (.25 + .75 * solid)
        self.light.location = place; self.light.data.energy = energy; self.light.data.color = col; self.low.location = at + turn @ V(0, .3, -5.2); self.low.data.energy = energy * .42; self.low.data.color = col; T.dial['self'].set(tune('self', .022) * (.6 + glow))
        inside = float(np.clip(glow, 0, 1.8)) * solid * (0 if F_.get('orb') and F_['orb'][1] > .5 else 1) * float(ss(np.median(x[-1, :, 2]) - at[2], -1.4, -3.0)); self.heart.o.hide_render = inside < .03; self.heart.colour.default_value = (*(np.array(lin('#fffaf0')[:3]) * .4 + col * .6), 1.); self.heart.pose(np.array([at + turn @ V(0, .8, -2.0), at + turn @ V(0, 1.2, -2.6)]), np.array((2.9, 4.4)) * big, np.array((.36, .26)) * inside)
        orb = F_.get('orb'); p, k = orb if orb else (V(0, 0, 0), 0.); self.out.data.energy = 520. * k; self.out.data.color = lin('#ffd9a0')[:3]; self.out.location = p; n_ = 3; screen = F_.get('screen', 0.)
        if screen: self.out.data.energy = tune('screen', 150.) * screen; self.out.data.color = lin('#bcdcff')[:3]; self.out.location = at * V(1, 0, 1) + V(0, -7.3, -3.3)      # the pad shines up into her face
        self.halo.o.hide_render = self.core.o.hide_render = k < .02
        if k >= .02: self.halo.pose(np.array([p + V(0, .3 + .05 * i, 0) for i in range(n_)]), np.array((1.55, 2.3, 3.6)) * (.6 + .4 * k), np.array((.80, .50, .22)) * k); self.core.pose([p], .92 * (.5 + .5 * k), k)
        self.mist(row, t, o, F_, x, solid); self.props(row, t, o, F_, x); self.tied.hide_render = not F_.get('knot')
        if F_.get('knot'): a, K, *_ = o['knot']; g = moves.tug(t); self.tied.matrix_world = matrix(np.asarray(K) + V(0, -1.3, .25), ry(8 * math.sin(TAU * 13.5 * t) * g) @ rx(10), (1.50 + .22 * g, 1.3, 1.36 - .12 * g))
        return self.points(o, x, turn, at, big)
    def mist(self, row, t, o, F_, x, solid):
        """The strand she hangs on: the tip of the sheet turns into it."""
        kind = TABLE[row][0] if row in TABLE else 'floor'; self.strand.o.hide_render = kind != 'rope'
        if kind == 'rope':
            n = self.strand.n; s = np.linspace(0, 1, n); g = np.random.default_rng(8); tip = grid(x, np.full(n, 0.) + 11 * (1 - s) ** 1.0, np.full(n, 0.)) * .5 + grid(x, np.full(n, 0.) + 11 * (1 - s), np.full(n, N / 2.)) * .5; a = TAU * (s * 1.6 - t) + g.integers(0, 3, n) * TAU / 3; r = .16 + .62 * (1 - s) ** 1.6; p = tip + np.stack([np.cos(a) * r, np.sin(a) * r - .2, 0 * a], 1); p[:, 2] = np.where(s > .8, p[:, 2] + (s - .8) * 1.4, p[:, 2]); fade = ease_(s / .25) * (.55 + .45 * s); self.strand.pose(p, .42 + .34 * g.random(n) + .25 * (1 - s), .22 * fade * (.10 + .90 * ease(solid / .8)), 1.5)
        b = self.breath.o; go = moves.gone(t) if row == 'act-fade' else 0.; b.hide_render = not (0. < go < 1. or row == 'act-fade' and .12 < t < .9)
        if not b.hide_render:
            n = self.breath.n; g = np.random.default_rng(3); c = g.random(n) * N; life = (g.random(n) + 2.2 * t) % 1; r0 = 74 - 62 * np.clip(go + .20 * (g.random(n) - .5), 0, 1); p = grid(x, r0, c) + np.stack([1.1 * np.sin(TAU * (life + g.random(n))), g.normal(size=n) * .4 - .8, 3.4 * life], 1); k = math.sin(math.pi * clamp(go)) ** .6; self.breath.pose(p, .45 + .75 * life, .10 * np.sin(math.pi * life) ** 1.5 * k, 2.4)
    def props(self, row, t, o, F_, x):
        for p in (self.phones, self.berry, self.pad): p.hide()
        turn, at = np.asarray(o['turn']), np.asarray(o['at'])
        if row == 'music':
            k = 1 / math.sqrt(o['stretch']); q = np.eye(4); q[:3, :3] = turn * np.array((k * 1.02, k, o['stretch'])); q[:3, 3] = at + turn @ V(0, -.4, 0); self.phones.o.hide_render = False; self.phones.o.matrix_world = Matrix(q.tolist())
        if row == 'work': self.pad.pose(at * V(1, 0, 1) + V(0, -11.0, -5.9) + V(0, 0, .12 * sin(t, .3, 2) - .16 * (moves.tap(1, t) + moves.tap(-1, t))), rx(16) @ ry(3.5 * moves.line(t)))
        if row == 'eat':
            z, y, size, _ = moves.snack(t)
            if size > .03: self.berry.pose(at + turn @ V(0, y, z), turn @ ry(8), size)
    def points(self, o, x, turn, at, big):
        up = turn @ V(0, 0, 1); h = o['hands']; out = dict(head=(at[0], at[2] - .3, lean(turn)))
        # where the mitten really is now
        H = cloth.HANDS[1]; w = H.w ** 3; hand = (x[H.i, H.j] * w[:, None]).sum(0) / w.sum(); out['carry'] = hand + (np.asarray(h[1]['axes'])[2]) * .75; out['shoulder'] = np.asarray(h[1]['root'])
        if 'pin' in o: out['grip'] = GRIP; out['slack'] = .5
        return out
    def push(self): pass
    def rows(self): return MOVES

    def head(self, OUT):
        """For the notch: the face alone, the sheet without a face and without hands, one hand, and the headphones."""
        import json; doc = {}; PPU = 24; x = moves.portrait(); I = np.eye(3); o = dict(turn=I, at=V(0, 0, 0), grow=1., stretch=1., hands={s: dict(at=V(6 * s, 0, 0), root=V(4 * s, 0, 0), axes=I) for s in (1, -1)}); every = [q for q in bpy.data.objects if q.type in ('MESH', 'CURVES')]
        def snap(name, box): left, top = frame(*box, PPU); shoot(os.path.join(OUT, name + '.png'), 256); doc[name] = dict(left=left, top=top, ppu=PPU)
        def only(*keep):
            for q in every: q.hide_render = q not in keep
        F_ = dict(mouth=(1.12, .5, 0.), glow=1., blush=1.); MOVES['still'] = dict(drive=lambda t: {}, face=lambda t: F_); TABLE['still'] = ('floor', 1, 1); self.dress('still', 0., x, 0 * x, o, F_); sheet_ = [self.o, self.fray.o, *[p.o for p in self.sewn], *[p.so for p in self.sewn]]; paint(self.o, 'blush', np.zeros(M * N)); paint(self.o, 'shade', (.85 * folds.hollows(self.x, self.nn)).ravel()); keep = self.cover.copy(); paint(self.o, 'cover', np.maximum(keep, .62 + .28 * ss(ZROW[:, None] + 0 * U, -5.5, -2.0)).ravel()); self.light.data.energy *= 1.8; only(*sheet_)      # denser and brighter: behind her is the black of the notch
        snap('sheet', (0, -.6, 22, 21)); paint(self.o, 'cover', keep.ravel())
        # the cheeks go with the face, as soft pink on nothing
        T = Tree('cheek'); T.set(Base_Color=lin(BLUSH), Roughness=.8, Alpha=T.mul(T.step(attr(T, 'edge'), 1., .25), .75)); a = np.linspace(0, TAU, 40, False); q = np.linspace(.02, 1, 10); P = np.array([(r * math.cos(b), r * math.sin(b)) for r in q for b in a]); f = [(k * 40 + i, (k + 1) * 40 + i, (k + 1) * 40 + (i + 1) % 40, k * 40 + (i + 1) % 40) for k in range(9) for i in range(40)]; cheeks = []
        for s in (-1, 1): r, c = face_spot(3.75 * s + 1.15 * P[:, 0], .72 + .74 * P[:, 1]); ck = mesh('cheek', grid(x, r, c) + V(0, -.12, 0), f, T.mat); paint(ck, 'edge', np.linalg.norm(P, axis=1)); cheeks.append(ck); every.append(ck)
        for lid, name in ((0., 'head'), (1., 'head-shut')):
            F_['lid'] = lid; self.dress('still', 0., x, 0 * x, o, F_); only(self.mouth.o, *[e.o for e in self.eyes.values()], *cheeks); snap(name, (0, 1.8, 14, 9))
        only(); hand_ = mesh('hand', *moves.mitten(), self.T.mat); n_ = len(hand_.data.vertices); co = points(hand_.data); paint(hand_, 'flat', np.stack([co[:, 0], co[:, 2], np.full(n_, .5)], 1), 'FLOAT_VECTOR'); paint(hand_, 'cover', np.full(n_, .97)); paint(hand_, 'edge', np.full(n_, 9.)); hand_.modifiers.new('smooth', 'SUBSURF').render_levels = 1; self.light.location = (0, .6, 0); self.light.data.energy = 100.; self.low.data.energy = 0.; snap('hand', (0, 0, 7, 7)); hand_.hide_render = True
        self.dress('still', 0., x, 0 * x, o, F_); a, b = np.linspace(0, math.pi, 30), np.linspace(0, TAU, 60, False); A, B = np.meshgrid(a, b, indexing='ij'); i = np.arange(1800).reshape(30, 60); j = np.roll(i, -1, 1); egg = mesh('egg', np.stack([7.0 * np.sin(A) * np.sin(B), -4.4 * np.sin(A) * np.cos(B), 7.6 * np.cos(A) - .6], 2).reshape(-1, 3), np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), self.T.mat); egg.is_holdout = True; paint(egg, 'cover', np.ones(1800)); paint(egg, 'edge', np.full(1800, 9.)); every.append(egg); only(egg, self.phones.o); self.phones.o.matrix_world = matrix((0, -.4, 0), one, (1.03, 1., 1.)); snap('headphones', (0, 2.0, 24, 20)); json.dump(doc, open(os.path.join(OUT, 'heads.json'), 'w'))


def ease_(q): q = np.clip(q, 0, 1); return q * q * (3 - 2 * q)


if __name__ == '__main__': director.run(Wisp())
