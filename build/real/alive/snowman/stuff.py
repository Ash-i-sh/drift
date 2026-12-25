"""What the snowman is made of: packed snow with grain and glitter, coal with broken faces, bark, wool in stitches, a carrot.
Shapes are worked out with numpy and handed to Blender, as in the kit."""
from body import *
from motion import ease
SNOW, SHADE, DEEP, COAL, BLUE, CUFF, CARROT, TWIG = '#f7fafe', '#d3e2f4', '#7fa5d6', '#222836', '#4f7fd6', '#dbe8fb', '#ff8a30', '#7a5136'
rng = np.random.default_rng
def num(name): return sum(ord(c) * (i + 3) for i, c in enumerate(name))     # the same in every run, unlike hash()


class Waves:
    """Smooth noise made of waves in every direction: the same for ever, cheap, and it can be asked anywhere."""
    def __init__(self, seed, low, high, n=36): r = rng(seed); d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; k = low * (high / low) ** r.random(n); self.k = d * k[:, None] * TAU; self.f = r.random(n) * TAU; self.a = (low / k) ** .6; self.a /= math.sqrt((self.a ** 2).sum() / 2)
    def __call__(self, p): return np.sin(np.asarray(p) @ self.k.T + self.f) @ self.a


# ---------------------------------------------------------------- materials
def dust(T, colour, k=.75, low=.45, high=.85):
    """Snow that has settled on whatever looks up."""
    g = T.n.new('ShaderNodeNewGeometry'); s = T.n.new('ShaderNodeSeparateXYZ'); T.t.links.new(g.outputs['Normal'], s.inputs[0]); n = T.tex('ShaderNodeTexNoise', 1.7).outputs['Fac']
    return T.mix(T.mul(T.step(T.add(s.outputs[2], T.mul(T.sub(n, .5), 1.2)), low, high), k), colour, lin(SNOW))


def snow(name='snow', rest=True, soft=True, tint=None):
    """Packed snow. Blue where it is hollow (painted as `hollow`), white where it stands out, wet and glassy where it melts (`wet`)."""
    T = Tree(name, rest=rest); hollow = attr(T, 'hollow') if rest else 0.; wet = attr(T, 'wet') if rest else 0.
    big = T.tex('ShaderNodeTexNoise', .55).outputs['Fac']; grain = T.tex('ShaderNodeTexNoise', 3.4, noise_dimensions='3D').outputs['Fac']; fine = T.tex('ShaderNodeTexVoronoi', 6.).outputs['Distance']
    c = T.mix(T.step(big, .30, .62), lin(SHADE), lin(tint or SNOW)); c = T.mix(T.mul(T.step(grain, .52, .34), .35), c, lin(SHADE, .92)); lw = T.n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; c = T.mix(T.mul(T.step(lw.outputs['Facing'], .55, 1.), .75), c, lin('#93b6e4'))
    if rest: c = T.mix(T.mul(hollow, .85), c, lin(DEEP)); c = T.mix(T.mul(wet, .55), c, lin('#a9cdef'))
    T.bump(T.add(T.mul(grain, 1.), T.add(T.mul(fine, .35), T.mul(T.tex('ShaderNodeTexNoise', 11.).outputs['Fac'], .45))), .75, .16)
    T.set(Base_Color=c, Roughness=T.sub(.62, T.mul(wet, .45)) if rest else .6, Specular_IOR_Level=.35, Sheen_Weight=.1, Sheen_Roughness=.5)
    if rest: T.set(Coat_Weight=T.mul(wet, .9), Coat_Roughness=.08)
    if soft: T.set(Subsurface_Weight=.55, Subsurface_Radius=(.45, .75, 1.15), Subsurface_Scale=.55)
    return T.mat


def coal(name='coal', gloss=.5):
    T = Tree(name); n = T.tex('ShaderNodeTexNoise', 2.6).outputs['Fac']; T.bump(T.tex('ShaderNodeTexNoise', 9.).outputs['Fac'], .22, .05)
    T.set(Base_Color=T.mix(T.step(n, .35, .7), lin('#12151d'), lin('#343c4e')), Roughness=T.add(.22, T.mul(n, .3)), Coat_Weight=gloss, Coat_Roughness=.06, Specular_IOR_Level=.7); return T.mat


def bark():
    T = Tree('bark', rest=True); m = T.n.new('ShaderNodeCombineXYZ'); T.put(m.inputs[0], T.mul(T.x, 5.)); T.put(m.inputs[1], T.mul(T.y, 5.)); T.put(m.inputs[2], T.mul(T.z, .9)); T.obj = m.outputs[0]
    n = T.tex('ShaderNodeTexNoise', .9).outputs['Fac']; crack = T.tex('ShaderNodeTexNoise', 2.2).outputs['Fac']; c = T.ramp(n, (.3, '#4b2f1f'), (.5, TWIG), (.68, '#b08a62')); c = T.mix(T.mul(T.step(crack, .46, .36), .8), c, lin('#2b1a12'))
    T.bump(T.add(n, crack), .6, .08); T.set(Base_Color=dust(T, c, .8, .62, 1.0), Roughness=.85, Specular_IOR_Level=.25); return T.mat


def carrot():
    T = Tree('carrot', rest=True); wob = T.tex('ShaderNodeTexNoise', .9).outputs['Fac']; z = T.add(T.z, T.mul(wob, .55)); f = T.math('FRACT', T.mul(z, 1.55)); some = T.step(T.tex('ShaderNodeTexNoise', 1.5, noise_dimensions='3D').outputs['Fac'], .40, .52); ring = T.mul(T.mul(T.step(f, .0, .10), T.step(f, .30, .14)), some)
    c = T.ramp(T.z, (0., '#ff7d1f'), (2.4, '#ff9338'), (5.2, '#ffb35c')); c = T.mix(T.mul(ring, .8), c, lin('#a8481a')); dirt = T.step(T.tex('ShaderNodeTexNoise', 2.1).outputs['Fac'], .60, .70); c = T.mix(T.mul(dirt, .6), c, lin('#6b4427'))
    T.bump(T.sub(T.mul(T.tex('ShaderNodeTexNoise', 5.).outputs['Fac'], .4), ring), .5, .08); T.set(Base_Color=c, Roughness=.46, Coat_Weight=.12, Coat_Roughness=.3, Subsurface_Weight=.35, Subsurface_Radius=(1., .45, .15), Subsurface_Scale=.35); return T.mat


def yarn(name, tones, k=1.):
    """Wool: each strand of the knit has its own tone, a twist and a soft shine at its edge."""
    T = Tree(name); tone = attr(T, 'tone'); a, b, pale = tones; c = T.mix(T.step(tone, .05, .95), lin(a, k), lin(b, k)); c = T.mix(attr(T, 'motif'), c, lin(pale))
    T.set(Base_Color=c, Roughness=.9, Sheen_Weight=.55, Sheen_Roughness=.45, Specular_IOR_Level=.15); return T.mat


# ---------------------------------------------------------------- shapes that are worked out anew for every picture
def grid(nu, nv, closed=True):
    m = nv if closed else nv - 1; return np.array([(i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j) for i in range(nu - 1) for j in range(m)])


def bend(line, n, soft=.6):
    """A line through points with round corners, as n evenly spread points."""
    line = np.asarray(line, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; L = max(1e-6, d[-1]); m = 160; f = np.linspace(0, L, m + 1); c = np.stack([np.interp(f, d, line[:, k]) for k in range(3)], 1); s = min(soft, L * .22) / L * m
    if s > .4: q = int(3 * s) + 1; w = np.exp(-.5 * (np.arange(-q, q + 1) / s) ** 2); w /= w.sum(); a = np.r_[2 * c[0] - c[q:0:-1], c, 2 * c[-1] - c[-2:-q - 2:-1]]; c = np.stack([np.convolve(a[:, k], w, 'valid') for k in range(3)], 1)
    x = np.linspace(0, m, n); i = np.minimum(x.astype(int), m - 1); k = (x - i)[:, None]; return c[i] * (1 - k) + c[i + 1] * k


def frames(c, u0=None):
    """Directions along and across a line, carried along without twisting."""
    t = np.gradient(c, axis=0); t /= np.maximum(1e-9, np.linalg.norm(t, axis=1))[:, None]; u = np.cross(t[0], (0, 1., 0)) if u0 is None else np.asarray(u0, float); us = []
    if np.linalg.norm(u) < 1e-3: u = np.cross(t[0], (1., 0, 0))
    for a in t: u = u - a * (u @ a); u = u / max(1e-9, np.linalg.norm(u)); us.append(u)
    us = np.array(us); return t, us, np.cross(t, us)


class Tube:
    """A stick, a finger or a carrot: a skin round a line. radius(s, a) says how thick it is at each place, so knots, ridges and
    rings are part of the shape. The line may bend any way; the bark stays where it is on the wood."""
    def __init__(self, name, length, radius, material, ns=48, na=14, soft=.6):
        s, a = np.linspace(0, 1, ns), np.linspace(0, TAU, na, False); self.R = np.array([[radius(q, b) for b in a] for q in s]); self.ns, self.na, self.soft, self.length = ns, na, soft, length; self.cs = np.stack([np.cos(a), np.sin(a)], 1); self.o = mesh(name, np.zeros((ns * na, 3)), grid(ns, na), material)
        paint(self.o, 'rest', np.concatenate([np.c_[self.cs * .4 + num(name) % 7, np.full(na, q * length + num(name) % 5 * (not name.startswith(('carrot', 'lolly', 'icicle'))))] for q in s]), 'FLOAT_VECTOR')
    def pose(self, line, u0=None, size=1.):
        c = bend(line, self.ns, self.soft); t, u, v = frames(c, u0); self.c, self.t, self.u, self.v = c, t, u, v; R = self.R[..., None] * size; self.co = (c[:, None] + R * (self.cs[None, :, :1] * u[:, None] + self.cs[None, :, 1:] * v[:, None])).reshape(-1, 3); return self
    def at(self, s): i = int(round(clamp(s) * (self.ns - 1))); return self.c[i], self.t[i], self.u[i], self.v[i]
    def push(self): move(self.o, self.co)
    def show(self, on=True): self.o.hide_render = not on


class Dots:
    """Many small balls at once: grains of snow, glitter, crumbs in the air. Taken by Blender as one cloud of points."""
    def __init__(self, name, n, material, **marks):
        self.pc = bpy.data.pointclouds.new(name); self.pc.resize(n); self.n = n; self.o = bpy.data.objects.new(name, self.pc); S.collection.objects.link(self.o); self.pc.materials.append(material); self.pc.attributes.new('radius', 'FLOAT', 'POINT')
        for k, v in marks.items(): self.mark(k, v)
    def mark(self, name, v): v = np.asarray(v, 'f4'); a = self.pc.attributes.get(name) or self.pc.attributes.new(name, 'FLOAT_VECTOR' if v.ndim == 2 else 'FLOAT', 'POINT'); a.data.foreach_set('vector' if v.ndim == 2 else 'value', v.ravel())
    def pose(self, p, r): self.pc.attributes['position'].data.foreach_set('vector', np.asarray(p, 'f4').ravel()); self.pc.attributes['radius'].data.foreach_set('value', np.asarray(r, 'f4').ravel()); self.pc.update_tag()


class Strands:
    """Threads of k points each: stitches, ribs, the pompom."""
    def __init__(self, name, n, k, material, radius, **marks):
        cu = bpy.data.hair_curves.new(name); cu.add_curves([k] * n); self.cu, self.n, self.k = cu, n, k; self.o = bpy.data.objects.new(name, cu); S.collection.objects.link(self.o); cu.materials.append(material); a = cu.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.broadcast_to(np.asarray(radius, 'f4'), (n, k)).astype('f4').ravel())
        for q, v in marks.items(): a = cu.attributes.new(q, 'FLOAT', 'CURVE'); a.data.foreach_set('value', np.asarray(v, 'f4'))
    def pose(self, p): self.cu.attributes['position'].data.foreach_set('vector', np.asarray(p, 'f4').ravel()); self.cu.update_tag()


def lump(name, size, material, points=22, seed=1, flat=True):
    """A bit of coal: the outside of a few points, so it has broken faces and edges."""
    r = rng(seed); p = r.normal(size=(points, 3)); p /= np.linalg.norm(p, axis=1)[:, None]; p *= np.asarray(size) * (.88 + .24 * r.random((points, 1))); bm = bmesh.new(); vs = [bm.verts.new(q) for q in p]; h = bmesh.ops.convex_hull(bm, input=vs); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(size) * .06, segments=1, affect='EDGES'); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [not flat] * len(me.polygons)); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); me.materials.append(material); return o


def packed(radius, seed, squeeze=(1, 1, 1), pats=16, deep=.30):
    """How far a ball of snow reaches in a direction: lumps, dents and the flat places where hands have patted it."""
    r = rng(seed); d = r.normal(size=(pats, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; h = 1 - deep / radius * (.35 + .65 * r.random(pats)); w = Waves(seed, .07, .16); m = Waves(seed + 50, .22, .5)
    def far(n):     # n: unit directions
        q = np.full(len(n), 1.)
        for a, b in zip(d, h): c = n @ a; q = np.minimum(q, np.where(c > .3, b / np.maximum(.3, c), 9.))
        return radius * q + .10 * w(n * radius) + .065 * m(n * radius)
    return far


class Flake:
    """One real snowflake: six arms with side arms, thin ice."""
    def __init__(self, size=1.6):
        T = Tree('ice crystal'); T.set(Base_Color=lin('#8fbbf0'), Roughness=.12, Coat_Weight=1., Coat_Roughness=.04, Specular_IOR_Level=.8); T.emit(lin('#6fa4ea'), .42); bm = bmesh.new()
        def bar(a, b, w):
            a, b = V(a[0], 0, a[1]), V(b[0], 0, b[1]); d = unit(b - a); s = np.cross(d, (0, 1, 0)) * w; q = [bm.verts.new(p) for p in (a - s, a + s * 1., b + s * .55, b + d * w, b - s * .55)]; back = [bm.verts.new(p.co + Vector((0, .16, 0))) for p in q]; mid = [bm.verts.new(p) for p in (a + V(0, -.12, 0), b + V(0, -.05, 0))]
            for f in ((q[0], mid[0], mid[1], q[4]), (mid[0], q[1], q[2], mid[1]), (mid[1], q[2], q[3]), (mid[1], q[3], q[4]), tuple(back[::-1])): bm.faces.new(f)
            for i in range(5): bm.faces.new((q[i], back[i], back[(i + 1) % 5], q[(i + 1) % 5]))
        for k in range(6):
            t = k * TAU / 6; u = lambda r, da=0.: (r * math.sin(t + da), r * math.cos(t + da)); bar((0, 0), u(size), .13 * size)
            for r0, l in ((.42, .36), (.70, .26)):
                for s in (-1, 1): p = u(r0 * size); bar(p, (p[0] + l * size * math.sin(t + s * 1.0), p[1] + l * size * math.cos(t + s * 1.0)), .085 * size)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new('flake'); bm.to_mesh(me); bm.free(); self.o = bpy.data.objects.new('flake', me); S.collection.objects.link(self.o); me.materials.append(T.mat); self.o.hide_render = True
    def pose(self, at, turn=one, size=1.): self.o.hide_render = False; self.o.matrix_world = matrix(at, turn, size)
    def hide(self): self.o.hide_render = True


class Puff:
    """Snow breath: soft clouds that open and thin out."""
    def __init__(self, n=9):
        self.all = []
        for i in range(n):
            T = Tree(f'puff{i}'); a = attr(T, 'edge'); noise = T.tex('ShaderNodeTexNoise', 1.5).outputs['Fac']; self.k = None; v = T.n.new('ShaderNodeValue'); v.outputs[0].default_value = 0.; T.set(Base_Color=lin('#a3adc0'), Roughness=1., Specular_IOR_Level=0., Alpha=T.mul(T.mul(T.step(T.add(a, T.mul(T.sub(noise, .5), .9)), 1., .05), T.step(a, 1., .7)), v.outputs[0])); T.emit(lin('#8494b2'), .26)
            r = np.linspace(.02, 1, 7); t = np.linspace(0, TAU, 26, False); p = np.array([(q * math.cos(b), 0, q * math.sin(b)) for q in r for b in t]); o = mesh(f'puff{i}', p, grid(7, 26), T.mat); paint(o, 'edge', np.linalg.norm(p, axis=1)); o.hide_render = True; o.visible_shadow = False; self.all.append((o, v.outputs[0]))
    def pose(self, clouds):
        """clouds: (place, size, how thick from 0 to 1, turn)"""
        for (o, v), c in zip(self.all, list(clouds) + [None] * len(self.all)):
            o.hide_render = c is None or c[2] < .02
            if not o.hide_render: o.matrix_world = matrix(c[0], ry(c[3]), c[1]); v.default_value = float(c[2])


# ---------------------------------------------------------------- his measures
HB, HM, HH = 0., 9., 16.4           # where the middles of the three balls are at rest
RB, RM, RH = 7., 5.5, 4.45
GRIP = V(0, 0, 25.); D1, D2, D3 = 25. - HH, HH - HM, HM - HB
SIDES = (-1, 1); NOSE = (0., 15.95); EYE = (1.85, 17.05); MOUTH = 14.55; UP, LOW = 4.5, 4.3
