"""One skin. A body is a single melted mesh, moved by a few movers whose pulls fade into each other over the flesh, so no
part can come off or turn by itself. Fur, eyes and mouth ride on the moved skin.

Everything is worked out with numpy; Blender only gets the finished points and renders them. That makes a pose cheap
(a tenth of a second), so points for the app can be measured without rendering."""
from studio import *
from motion import *
from mathutils import Matrix
from mathutils.bvhtree import BVHTree


# ---------------------------------------------------------------- movers: how a place in the resting shape moves
class Lump:
    """A solid or soft lump: a head, a belly, a claw. Turned by `turn`, moved to `at`, and squashed or stretched along its own
    axis `along` without losing volume. `bend` pushes the far end sideways, as a soft body leans behind its own movement."""
    def __init__(self, middle, along=(0, 0, 1), size=5.): self.middle = V(*middle); self.along = unit(along); self.size = size; self.pose()
    def pose(self, at=None, turn=one, stretch=1., bend=(0, 0, 0), fat=1.):
        self.at = self.middle.copy() if at is None else np.asarray(at, float); self.turn = np.asarray(turn, float); self.stretch = stretch; self.bend = np.asarray(bend, float); self.fat = fat; return self
    def __call__(self, co):
        p = np.asarray(co, float) - self.middle; up = p @ self.along; k = self.fat / math.sqrt(self.stretch); q = p * k + np.outer(up * (self.stretch - k), self.along).reshape(p.shape)
        w = (up / self.size)[..., None]; return self.at + q @ self.turn.T + self.bend * (w * abs(w))
    def frame(self, co): return self(co), self.turn


class Limb:
    """A soft tube: leg, arm, tail, stalk. In the resting shape it is straight, from `root` along `way`. Posed, its middle line
    runs through any points; corners are rounded by `soft` units, so a knee bends as flesh and never creases."""
    def __init__(self, root, way, length, soft=.55): self.root = V(*root); self.way = unit(way); self.length = length; self.soft = soft; self.n = max(24, int(length * 7)); self.u = unit(np.cross(self.way, (0, 0, 1) if abs(self.way[2]) < .9 else (0, 1, 0))); self.v = np.cross(self.way, self.u); self.pose([self.root, self.root + self.way * length])
    def pose(self, line, turn=one):
        """line: where the joints are now, the first at the root. turn: how the body it grows from is turned."""
        line = np.asarray(line, float); step = np.linalg.norm(np.diff(line, axis=0), axis=1); s = np.r_[0, np.cumsum(step)]; s *= 1 / max(1e-9, s[-1]); fine = np.linspace(0, 1, self.n + 1); c = np.stack([np.interp(fine, s, line[:, k]) for k in range(3)], 1)
        self.now = float(step.sum()); r = min(self.soft / max(.1, self.now), .16) * self.n; m = int(3 * r) + 1; w = np.exp(-.5 * (np.arange(-m, m + 1) / max(.3, r)) ** 2); w /= w.sum()
        a = np.r_[2 * c[0] - c[m:0:-1], c, 2 * c[-1] - c[-2:-m - 2:-1]]; c = np.stack([np.convolve(a[:, k], w, 'valid') for k in range(3)], 1); self.c = c
        t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; first = swing(turn @ self.way, t[0]) @ turn; us = [first @ self.u]
        for a, b in zip(t, t[1:]): q = us[-1] - b * ((us[-1] @ b)); q -= 0; us.append(unit(q))     # carried along without twisting
        self.t, self.us = t, np.array(us); self.vs = np.cross(t, self.us); return self
    def along(self, s):
        """The middle line at s units from the root (in resting length), its direction, and two directions across it."""
        x = np.clip(np.asarray(s, float) / self.length, 0, 1) * self.n; i = np.minimum(x.astype(int), self.n - 1); k = (x - i)[..., None]; return [r[i] * (1 - k) + r[i + 1] * k for r in (self.c, self.t, self.us, self.vs)]
    def __call__(self, co):
        p = np.asarray(co, float) - self.root; s = p @ self.way; c, t, u, v = self.along(s); over = (s - np.clip(s, 0, self.length))[..., None]
        return c + t * over + u * (p @ self.u)[..., None] + v * (p @ self.v)[..., None]
    def tip(self, back=0.): c, t, *_ = self.along(self.length - back); return c


# ---------------------------------------------------------------- the skin
def ss(v, a, b): q = np.clip((v - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)


def edges(faces):
    f = np.asarray(faces); k = f.shape[1]; e = np.concatenate([np.stack([f[:, i], f[:, (i + 1) % k]], 1) for i in range(k)]); e.sort(axis=1); return np.unique(e, axis=0)


def relax(W, faces, times):
    """Every point takes the average of its neighbours, again and again, so a pull spreads through the flesh."""
    e = edges(faces); a = np.r_[e[:, 0], e[:, 1]]; b = np.r_[e[:, 1], e[:, 0]]; n = len(W); d = np.maximum(1, np.bincount(a, minlength=n)).astype(float); W = W.copy()
    for k in range(W.shape[1]):
        w = W[:, k]
        for _ in range(times): w = .5 * w + .5 * np.bincount(a, w[b], n) / d
        W[:, k] = w
    return W


def normals(co, tri):
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]; f = np.cross(b - a, c - a); n = np.stack([sum(np.bincount(tri[:, i], f[:, k], len(co)) for i in range(3)) for k in range(3)], 1); return n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]


class Skin:
    """The body: resting points, faces, movers and how much each of them pulls at every point.
    pulls: name -> weight for every point, or a function of the points. What is left over belongs to the first mover."""
    def __init__(self, name, shape, material, movers=None, pulls=None, soften=40):
        self.name = name; self.rest, self.faces = shape; f = self.faces; self.tri = np.concatenate([f[:, (0, 1, 2)], f[:, (0, 2, 3)]]) if f.shape[1] == 4 else f; self.movers = movers or {'body': Lump((0, 0, 0))}; names = list(self.movers)
        W = np.zeros((len(self.rest), len(names)))
        for k, p in (pulls or {}).items(): W[:, names.index(k)] = p(self.rest) if callable(p) else p
        W[:, 0] = np.maximum(0, 1 - W[:, 1:].sum(1)); W /= W.sum(1, keepdims=True); self.W = relax(W, f, soften) if len(names) > 1 and soften else W; self.W /= self.W.sum(1, keepdims=True)
        self.o = mesh(name, self.rest, f, material); paint(self.o, 'rest', self.rest, 'FLOAT_VECTOR'); self.riders = []; self.tree = BVHTree.FromPolygons(self.rest.tolist(), self.tri.tolist()); self.restn = normals(self.rest, self.tri); self.now = self.rest; self.n = self.restn; self.dirty = True; self.over = None     # over: what is shown when an arm has grown out; the face stays on `now`
    def pose(self, co=None):
        """Moves the skin where the movers say, or to points worked out elsewhere (a jelly)."""
        if co is None:
            co = np.zeros_like(self.rest)
            for k, m in enumerate(self.movers.values()):
                w = self.W[:, k]; i = np.where(w > 1e-4)[0]
                if len(i): co[i] += w[i, None] * m(self.rest[i])
        self.now = co; self.n = normals(co, self.tri); self.dirty = True; self.over = None; return self
    def push(self):
        """Hands the points to Blender. Only needed before a picture is taken."""
        if self.dirty: [r.push() for r in self.riders]; move(self.o, self.now if self.over is None else self.over); self.dirty = False
    # places on the skin
    def spot(self, x, z, front=True):
        """The place of the front (or back) of the resting body at (x, z): stays on the same bit of skin for ever."""
        hit, _, i, _ = self.tree.ray_cast((x, -60. if front else 60., z), (0, 1. if front else -1., 0))
        if hit is None: hit, _, i, _ = self.tree.find_nearest((x, -4., z))
        return self.bind(np.array(hit)[None], [i])
    def bind(self, p, i):
        t = self.tri[i]; a, b, c = (self.rest[t[:, k]] for k in range(3)); u, v, w = b - a, c - a, p - a; uu, uv, vv, wu, wv = (np.einsum('ij,ij->i', *q) for q in ((u, u), (u, v), (v, v), (w, u), (w, v))); d = np.maximum(1e-12, uu * vv - uv * uv); y = (vv * wu - uv * wv) / d; z = (uu * wv - uv * wu) / d; return t, np.stack([1 - y - z, y, z], 1)
    def place(self, spot, lift=0.):
        """Where that place is now, lifted off the skin."""
        t, b = spot; p = np.einsum('ijk,ij->ik', self.now[t], b); n = np.einsum('ijk,ij->ik', self.n[t], b); n /= np.linalg.norm(n, axis=1)[:, None]; return p + n * np.asarray(lift).reshape(-1, 1), n
    def carried(self, spot, way):
        """A direction drawn on the resting skin, as it runs now."""
        t, b = spot; f = lambda co: (co[t[:, 1]] - co[t[:, 0]], co[t[:, 2]] - co[t[:, 0]]); u, v = f(self.rest); way = np.broadcast_to(np.asarray(way, float), u.shape); uu, uv, vv, wu, wv = (np.einsum('ij,ij->i', *q) for q in ((u, u), (u, v), (v, v), (way, u), (way, v))); d = np.maximum(1e-12, uu * vv - uv * uv)
        a, c = (vv * wu - uv * wv) / d, (uu * wv - uv * wu) / d; u, v = f(self.now); return a[:, None] * u + c[:, None] * v
    def frame(self, spot, lift=0.):
        """One place with its own axes: across, away from the viewer (into the skin), up. For things that sit on the skin."""
        p, n = self.place(spot, lift); up = self.carried(spot, (0, 0, 1))[0]; n = n[0]; up = unit(up - n * (up @ n)); return p[0], np.stack([np.cross(up, n) * 1., -n, up], 1)


# ---------------------------------------------------------------- fur
class Fur:
    """Real strands that ride on the moved skin. Made once, in the resting shape: the same strand is in every picture, so the
    fur never crawls. `wind` bends them all: against the movement and down with gravity."""
    def __init__(self, skin, colour, length=.4, count=60000, thick=.03, comb=(0, .2, -.35), clump=.45, tufts=.55, rough=.12, density=None, longer=None, seed=1, k=5, rough_=.35, tip=1.15, root=.55, sink=.05, marks=None):
        self.skin = skin; r = np.random.default_rng(seed); tri = skin.tri; co = skin.rest; a, b, c = (co[tri[:, i]] for i in range(3)); area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        if density: area = area * np.clip(density((a + b + c) / 3), 0, 1)
        i = r.choice(len(tri), count, p=area / area.sum()); u = r.random((count, 2)); flip = u.sum(1) > 1; u[flip] = 1 - u[flip]; bary = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); self.spot = (tri[i], bary)
        p = np.einsum('ijk,ij->ik', co[tri[i]], bary); n = np.einsum('ijk,ij->ik', skin.restn[tri[i]], bary); n /= np.linalg.norm(n, axis=1)[:, None]; L = length * (1 - .4 * r.random(count) ** 1.5) * (longer(p) if longer else 1.)
        s = np.linspace(0, 1, k); way = np.asarray(comb(p) if callable(comb) else np.broadcast_to(np.asarray(comb, float), p.shape)); way = way - n * np.einsum('ij,ij->i', way, n)[:, None]; jit = r.normal(size=(count, 3)) * rough * 2.2
        first = n + .35 * way + jit * .5; last = n * .55 + way * 1.5 + jit; line = p[:, None] + (first[:, None] * s[None, :, None] * (1 - s[None, :, None]) + last[:, None] * s[None, :, None] ** 2 + first[:, None] * s[None, :, None] * .4) * L[:, None, None] - n[:, None] * sink
        if clump:   # tips lean together in tufts, as real fur does; the tufts are what is left to see at 120 pixels
            m = max(8, int(area.sum() / tufts ** 2)); j = r.choice(len(tri), m, p=area / area.sum()); g = np.einsum('ij,ijk->ik', r.dirichlet((1, 1, 1), m), co[tri[j]]); from mathutils import kdtree; kd = kdtree.KDTree(m); [kd.insert(q, q_) for q_, q in enumerate(g)]; kd.balance(); near = np.array([kd.find(q)[1] for q in p])
            who = np.argsort(near, kind='stable'); mean = np.stack([np.bincount(near, line[:, -1, q], m) for q in range(3)], 1) / np.maximum(1, np.bincount(near, minlength=m))[:, None]; pull = (clump * (.6 + .4 * r.random(m)))[near]; line += (mean[near] - line[:, -1])[:, None] * pull[:, None, None] * (s ** 1.6)[None, :, None]; self.tone = (r.random(m) * .75 + .25 * r.random(m))[near]
        else: self.tone = r.random(count)
        # Every strand is kept in the axes of its own bit of skin.
        e = co[tri[i][:, 1]] - co[tri[i][:, 0]]; e = e - n * np.einsum('ij,ij->i', e, n)[:, None]; e /= np.linalg.norm(e, axis=1)[:, None]; f = np.cross(n, e); d = line - p[:, None]; self.local = np.stack([np.einsum('ijk,ik->ij', d, q) for q in (n, e, f)], 2); self.s = s; self.L = L; self.k = k; self.wind = V(0, 0, 0); self.puff = 0.
        T = hair(skin.name + ' fur', colour, rough_, root, tip, rest=True); cu = bpy.data.hair_curves.new(skin.name + ' fur'); cu.add_curves([k] * count); self.cu = cu; o = bpy.data.objects.new(skin.name + ' fur', cu); S.collection.objects.link(o); cu.materials.append(T); self.o = o
        a = cu.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.tile(thick * (1 - .82 * s ** 1.5), count).astype('f4')); a = cu.attributes.new('rest', 'FLOAT_VECTOR', 'CURVE'); a.data.foreach_set('vector', p.astype('f4').ravel()); a = cu.attributes.new('tone', 'FLOAT', 'CURVE'); a.data.foreach_set('value', self.tone.astype('f4')); skin.riders.append(self)
        for name, fn in (marks or {}).items(): a = cu.attributes.new(name, 'FLOAT', 'CURVE'); a.data.foreach_set('value', np.asarray(fn(p), 'f4'))
    def push(self):
        t, b = self.spot; co = self.skin.now; p = np.einsum('ijk,ij->ik', co[t], b); n = np.einsum('ijk,ij->ik', self.skin.n[t], b); n /= np.linalg.norm(n, axis=1)[:, None]; e = co[t[:, 1]] - co[t[:, 0]]; e = e - n * np.einsum('ij,ij->i', e, n)[:, None]; e /= np.maximum(1e-9, np.linalg.norm(e, axis=1))[:, None]; f = np.cross(n, e)
        l = self.local * V(1 + .25 * self.puff, 1 - .6 * self.puff, 1 - .6 * self.puff); line = p[:, None] + l[..., :1] * n[:, None] + l[..., 1:2] * e[:, None] + l[..., 2:] * f[:, None]
        if np.any(self.wind):
            # Blown over, a strand keeps its length: it turns, it does not grow. It never goes into the skin.
            w = self.wind - n * np.minimum(0, n @ self.wind)[:, None]; line += (w[:, None] * (self.L[:, None] * self.s[None] ** 2)[..., None]); d = line - p[:, None]; was = np.linalg.norm(l, axis=2); now = np.maximum(1e-6, np.linalg.norm(d, axis=2)); line = p[:, None] + d * (was / now)[..., None]
        self.cu.attributes['position'].data.foreach_set('vector', line.astype('f4').ravel()); self.cu.update_tag()


# ---------------------------------------------------------------- things that ride along
def matrix(at, turn=one, size=1.):
    m = np.eye(4); m[:3, :3] = np.asarray(turn) * (np.asarray(size) if np.ndim(size) else size); m[:3, 3] = at; return Matrix(m.tolist())


def ball(name, r, material, half=False, segments=48):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments // 2, radius=r)
    if half: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); o.data.materials.append(material); return o


def spark(name='glint'):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = 1.; b.inputs['Base Color'].default_value = (1, 1, 1, 1); return m


class Eye:
    """An eyeball with an upper and a lower lid and two sparks where the window shines. It turns, squints and blinks.
    The sparks stay on the side of the light when the eye turns; that is what makes a dark eye look at you."""
    def __init__(self, name, r, white, lid, sparks=((-.34, .38, .2), (.3, -.32, .09)), thick=.07):
        self.r = r; self.o = ball(name, r, white); self.top = ball(name + ' lid', r * 1.05, lid, True); self.low = ball(name + ' low lid', r * 1.04, lid, True); self.lit = []
        for l in (self.top, self.low): m = l.modifiers.new('thick', 'SOLIDIFY'); m.thickness = thick * r; m.offset = 1; m = l.modifiers.new('round', 'BEVEL'); m.width = thick * r * .45; m.segments = 2; m.limit_method = 'ANGLE'
        for i, (x, z, s) in enumerate(sparks): o = ball(f'{name} spark {i}', 1., spark()); self.lit.append((o, V(x * r, -math.sqrt(max(0, 1 - x * x - z * z)) * r * 1.0, z * r), s * r))
        self.all = [self.o, self.top, self.low, *[l[0] for l in self.lit]]
    def pose(self, at, turn=one, look=(0, 0), lid=0., low=0., tilt=0., size=1.):
        """look: degrees to the right and up. lid: 0 open, 1 shut. low: how far the lower lid comes up (a smile in the eyes). tilt: the brow, + is worried."""
        self.o.matrix_world = matrix(at, turn @ rz(look[0]) @ rx(-look[1]), size); self.top.matrix_world = matrix(at, turn @ ry(tilt) @ rx(lerp(-52, 44, lid)), size); self.low.matrix_world = matrix(at, turn @ rx(lerp(60, 14, max(low, lid * .9))) @ rx(180), size)
        for o, p, s in self.lit:
            q = np.asarray(at) + (turn * .25 + np.eye(3) * .75) @ p * size; o.matrix_world = matrix(q, turn @ rz(0), (s * size, s * size * .35, s * size)); o.hide_render = bool(lid > .5)


class Mouth:
    """A mouth drawn on the skin that follows it: a line that smiles or turns down, opens, and shows a tongue. Each point of it
    sticks to the skin by itself, so it bends over the round of the face."""
    def __init__(self, skin, x, z, ink='#241c3a', inside='#7d2436', tongue='#e8748a', lift=.05, nu=40, nv=13, line=.13, coat=.5):
        self.skin, self.x, self.z, self.lift, self.nu, self.nv, self.line = skin, x, z, lift, nu, nv, line; f = [(a * (nv + 1) + b, (a + 1) * (nv + 1) + b, (a + 1) * (nv + 1) + b + 1, a * (nv + 1) + b + 1) for a in range(nu) for b in range(nv)]
        T = Tree('mouth'); edge = attr(T, 'edge'); low = attr(T, 'low'); c = T.mix(T.step(low, .0, .12), lin(inside, .6), lin(tongue)); c = T.mix(T.step(edge, 1.0, .75), lin(ink), c); T.set(Base_Color=c, Roughness=.4, Coat_Weight=coat, Coat_Roughness=.1); self.o = mesh('mouth', np.zeros(((nu + 1) * (nv + 1), 3)), f, T.mat); skin.riders.append(self); self.shape()
    def shape(self, width=1.1, smile=.3, open=0., dx=0., dz=0., tilt=0.): self.now = (width, smile, open, dx, dz, tilt)
    def push(self):
        width, smile, open_, dx, dz, tilt = self.now; w = self.line; u = np.linspace(-1, 1, self.nu + 1); v = np.linspace(0, 1, self.nv + 1); top = smile * u ** 2 - smile * .5; q = np.sqrt(np.maximum(0, 1 - np.abs(u) ** 2.4)); up = top + w * np.maximum(.25, q); low = top - w * np.maximum(.25, q) - open_ * q
        X = np.repeat(u * (width + w * .4), self.nv + 1); Z = (up[:, None] + (low - up)[:, None] * v[None]).ravel(); deep = np.minimum(np.minimum(v[None] * (up - low)[:, None], (1 - v[None]) * (up - low)[:, None]), ((1 - np.abs(u)) * width)[:, None]).ravel(); edge = 1 - np.clip(deep / (2 * w), 0, 1) if open_ > .05 else np.ones_like(deep); tongue = np.clip((v[None] - .62) / .3, 0, 1) * (np.abs(u)[:, None] < .72); tongue = np.broadcast_to(tongue, (self.nu + 1, self.nv + 1)).ravel() * min(1, open_ * 2)
        c, s = math.cos(R(tilt)), math.sin(R(tilt)); X, Z = X * c + Z * s, Z * c - X * s; spots = [self.skin.spot(self.x + dx + x, self.z + dz + z) for x, z in zip(X, Z)]; spot = (np.concatenate([a for a, _ in spots]), np.concatenate([b for _, b in spots])); p, _ = self.skin.place(spot, self.lift); move(self.o, p); paint(self.o, 'edge', edge); paint(self.o, 'low', tongue)


class Patch:
    """A soft oval on the skin, such as a pink cheek on jelly. On fur, paint the fur instead."""
    def __init__(self, skin, x, z, wide, tall, material, lift=.03, n=28, rings=8):
        self.skin, self.x, self.z, self.lift = skin, x, z, lift; a = np.linspace(0, TAU, n, False); r = np.linspace(.02, 1, rings); self.p = np.array([(wide * q * math.cos(b), tall * q * math.sin(b)) for q in r for b in a])
        f = [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for k in range(rings - 1) for i in range(n)]; self.o = mesh('patch', np.zeros((len(self.p), 3)), f, material); paint(self.o, 'edge', np.linalg.norm(self.p / (wide, tall), axis=1)); self.shape(); skin.riders.append(self)
    def shape(self, dx=0., dz=0., size=1.): self.now = dx, dz, size
    def push(self):
        dx, dz, k = self.now; s = [self.skin.spot(self.x + dx + a * k, self.z + dz + b * k) for a, b in self.p]; p, _ = self.skin.place((np.concatenate([a for a, _ in s]), np.concatenate([b for _, b in s])), self.lift); move(self.o, p)
