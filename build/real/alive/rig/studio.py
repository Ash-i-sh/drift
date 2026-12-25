"""The studio: one place for the light, the materials and the shapes of every Drift original.

The light is the one of build/real/kit.py, which Moko stands in. One difference: a material made with
Tree(rest=True) reads where a point was before the body moved from an attribute called rest, on skin and on fur alike.
Use Tree(rest=True) for everything that bends, or the pattern will swim over the skin."""
import bpy, bmesh, math, json, os, sys, time
import numpy as np
from mathutils import Vector, Matrix

OUT = WHO = None


def lin(hex_, k=1.0):
    """An sRGB colour such as '#5fd3a6' as the linear RGBA Blender wants."""
    c = [int(hex_.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(k * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c) + (1.0,)



# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI'):      # NVIDIA, Apple, AMD, Intel. Without one the processor does it
    try:
        prefs.compute_device_type = kind; prefs.refresh_devices()
        if any(d.type == kind for d in prefs.devices): break
    except TypeError:
        pass
for d in prefs.devices: d.use = d.type != 'CPU'
S.cycles.device = 'GPU' if any(d.use for d in prefs.devices) else 'CPU'
print('rendering on:', ', '.join(d.name for d in prefs.devices if d.use) or 'the processor, which is slow')
S.render.threads_mode = 'FIXED'; S.render.threads = 4 if S.cycles.device == 'GPU' else max(1, (os.cpu_count() or 4) - 2)   # leaves room for your other programs
S.cycles.samples = int(os.environ.get('SAMPLES', 128)); S.cycles.use_denoising = True
S.render.film_transparent = True
S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
S.render.resolution_percentage = 100
world = bpy.data.worlds.new('studio'); S.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = lin('#cfd8e6'); bg.inputs['Strength'].default_value = .45
cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'
CAM = bpy.data.objects.new('cam', cam_data); S.collection.objects.link(CAM); S.camera = CAM
CAM.rotation_euler = (math.radians(90), 0, 0)


def sun(name, toward, strength, softness, colour='#ffffff'):
    """A soft light from a direction. Mostly from the camera's side, so a part still looks lit when the rig turns it."""
    l = bpy.data.lights.new(name, 'SUN'); l.energy = strength; l.angle = math.radians(softness); l.color = lin(colour)[:3]
    o = bpy.data.objects.new(name, l); S.collection.objects.link(o)
    o.rotation_euler = Vector(toward).to_track_quat('-Z', 'Y').to_euler(); return o


sun('key', (.45, 1, -.55), 3.2, 38, '#fff4e6')
sun('fill', (-.6, 1, .1), 1.1, 60, '#e6f0ff')
RIM = sun('rim', (-.15, -1, -.6), 2.6, 20)


def soft_rim(k=.45):
    """Fur glows round its edge in a strong back light, like a cut-out. Furry characters turn it down."""
    RIM.data.energy *= k


# ---------------------------------------------------------------- materials
class Tree:
    """A small helper for shader nodes. Positions come from the object's own coordinates, in body units."""
    def __init__(self, name, kind='ShaderNodeBsdfPrincipled', rest=False):
        self.mat = bpy.data.materials.new(name); self.mat.use_nodes = True
        self.t = self.mat.node_tree; self.n = self.t.nodes; self.n.clear()
        self.out = self.n.new('ShaderNodeOutputMaterial'); self.bsdf = self.n.new(kind)
        self.t.links.new(self.bsdf.outputs[0], self.out.inputs['Surface'])
        if rest:
            # Where the point was in the resting shape, so a pale tuft stays on its place however the body bends.
            at = self.n.new('ShaderNodeAttribute'); at.attribute_name = 'rest'; self.obj = at.outputs['Vector']
            sep = self.n.new('ShaderNodeSeparateXYZ'); self.t.links.new(self.obj, sep.inputs[0]); self.x, self.y, self.z = sep.outputs[:3]
        else:
            tc = self.n.new('ShaderNodeTexCoord'); self.obj = tc.outputs['Object']
            sep = self.n.new('ShaderNodeSeparateXYZ'); self.t.links.new(self.obj, sep.inputs[0]); self.x, self.y, self.z = sep.outputs[:3]

    def put(self, socket, v):
        if isinstance(v, (int, float)): socket.default_value = v
        elif isinstance(v, tuple): socket.default_value = v
        else: self.t.links.new(v, socket)

    def set(self, **kw):
        for k, v in kw.items():
            name = k.replace('_', ' ')
            if name in self.bsdf.inputs: self.put(self.bsdf.inputs[name], v)
            else: print('no input', name)

    def math(self, op, a, b=0.0):
        m = self.n.new('ShaderNodeMath'); m.operation = op; self.put(m.inputs[0], a); self.put(m.inputs[1], b); return m.outputs[0]

    def step(self, v, a, b):
        """0 at a, 1 at b, smooth between."""
        m = self.n.new('ShaderNodeMapRange'); m.interpolation_type = 'SMOOTHSTEP'
        self.put(m.inputs['Value'], v); m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b
        return m.outputs['Result']

    def mix(self, f, a, b):
        m = self.n.new('ShaderNodeMix'); m.data_type = 'RGBA'
        ins = [s for s in m.inputs if s.enabled]; self.put(ins[0], f); self.put(ins[1], a); self.put(ins[2], b)
        return [s for s in m.outputs if s.enabled][0]

    def tex(self, kind, scale, **kw):
        t = self.n.new(kind); self.t.links.new(self.obj, t.inputs['Vector']); t.inputs['Scale'].default_value = scale
        for k, v in kw.items(): setattr(t, k, v)
        return t

    def bump(self, height, strength, distance=.05):
        b = self.n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = distance
        self.put(b.inputs['Height'], height); self.t.links.new(b.outputs['Normal'], self.bsdf.inputs['Normal'])

    def sq(self, v): return self.math('MULTIPLY', v, v)
    def mul(self, a, b): return self.math('MULTIPLY', a, b)
    def add(self, a, b): return self.math('ADD', a, b)
    def sub(self, a, b): return self.math('SUBTRACT', a, b)
    def abs(self, v): return self.math('ABSOLUTE', v)

    def red(self, colour):
        s = self.n.new('ShaderNodeSeparateColor'); self.put(s.inputs[0], colour); return s.outputs[0]

    def dist(self, x=0.0, z=0.0, y=None, sx=1.0, sz=1.0):
        """How far from a point, across the front (x, z), or in 3D when y is given. sx and sz stretch it into an oval."""
        d = self.add(self.sq(self.mul(self.sub(self.x, x), 1 / sx)), self.sq(self.mul(self.sub(self.z, z), 1 / sz)))
        if y is not None: d = self.add(d, self.sq(self.sub(self.y, y)))
        return self.math('SQRT', d)

    def mirror(self):
        """From here on, x is the distance from the middle, so one mark makes a pair."""
        self.x = self.abs(self.x); return self

    def spot(self, x, z, r, soft=.15, sx=1.0, sz=1.0, y=None):
        """1 inside an oval spot, 0 outside, soft at the edge."""
        return self.step(self.dist(x, z, y, sx, sz), r + soft, r - soft)

    def ramp(self, v, *stops):
        """A colour picked along v from (position, hex) stops."""
        c = lin(stops[0][1])
        for (a, _), (b, h) in zip(stops, stops[1:]): c = self.mix(self.step(v, a, b), c, lin(h))
        return c

    def emit(self, colour, strength):
        """Lets a part glow, as a screen or a light does."""
        self.set(Emission_Color=colour, Emission_Strength=strength)


def skin(name, base='#5fd3a6', pale=None, marks=(), grooves=(), scale=7.5, deep='#3ba883', cream='#f4f1d8', ink='#20302c', warm='#a3d98b', freckles=('#2c7a60', '#d9f5e4'), rest=False):
    """Gecko skin: tiny raised scales, a soft glow under the surface, paler where `pale` says, dark lines and dots from `marks`."""
    T = Tree(name, rest=rest)
    cells = T.tex('ShaderNodeTexVoronoi', scale, feature='F1')
    scales = T.step(cells.outputs['Distance'], .62, .08)  # a small dome for every scale
    lumps = T.step(T.tex('ShaderNodeTexVoronoi', scale * .38, feature='F1').outputs['Distance'], .5, .1)
    big = T.tex('ShaderNodeTexNoise', 1.3).outputs['Fac']
    mottle = T.tex('ShaderNodeTexNoise', 3.1, noise_dimensions='3D', normalize=True).outputs['Fac']
    spots = T.step(T.tex('ShaderNodeTexNoise', 1.9, noise_dimensions='3D').outputs['Fac'], .6, .7)
    colour = T.mix(T.step(big, .35, .7), lin(base, .84), lin(base, 1.03))
    colour = T.mix(T.mul(T.step(mottle, .5, .68), .45), colour, lin(warm))  # warmer, yellower patches, as real skin has
    colour = T.mix(T.mul(T.step(T.z, -2.0, 5.0), .35), colour, lin(deep, .8))  # darker along the back, as lizards are
    colour = T.mix(T.mul(spots, .5), colour, lin(deep, .62))
    # Scattered freckles, dark and light, one in some of the cells of a coarse pattern.
    for size, pick, tone, k in ((1.9, .8, lin(freckles[0]), .75), (2.7, .84, lin(freckles[1]), .55)):
        cell = T.tex('ShaderNodeTexVoronoi', size, feature='F1')
        dot = T.mul(T.step(T.red(cell.outputs['Color']), pick - .02, pick + .02), T.step(cell.outputs['Distance'], .3, .16))
        colour = T.mix(T.mul(dot, k), colour, tone)
    if pale is not None: colour = T.mix(pale(T), colour, lin(cream, .96))
    colour = T.mix(T.mul(T.sub(1.0, scales), .2), colour, lin(deep, .45))
    height = T.add(T.mul(scales, .7), T.mul(lumps, .5))
    for m in marks:
        f = m(T); colour = T.mix(f, colour, lin(ink)); height = T.sub(height, T.mul(f, .8))
    for g in grooves:
        f = g(T); colour = T.mix(T.mul(f, .55), colour, lin(deep, .5)); height = T.sub(height, T.mul(f, .9))
    T.bump(height, .5, .03)
    T.set(Base_Color=colour, Roughness=T.add(.42, T.mul(T.sub(1.0, scales), .2)), Subsurface_Weight=.22, Subsurface_Radius=(.35, .9, .55),
          Subsurface_Scale=.22, Sheen_Weight=.3, Sheen_Roughness=.45, Coat_Weight=.08, Coat_Roughness=.4)
    return T.mat


def eye_material(gold='#ffd35c'):
    """A gecko's eye: gold with fine streaks, a dark rim, a tall slit pupil and a glassy coat that catches the lights."""
    T = Tree('eye')
    r = T.math('SQRT', T.add(T.sq(T.x), T.sq(T.z)))
    pupil = T.step(T.add(T.sq(T.mul(T.x, 1 / .38)), T.sq(T.mul(T.z, 1 / 1.3))), 1.15, .85)
    streak = T.tex('ShaderNodeTexNoise', 7.0, noise_dimensions='3D').outputs['Fac']
    colour = T.mix(T.step(streak, .3, .75), lin(gold, .82), lin(gold, 1.05))
    colour = T.mix(T.step(r, .55, 1.05), lin('#e9902c'), colour)
    colour = T.mix(T.step(r, 1.45, 1.85), colour, lin('#5a3f12'))
    colour = T.mix(pupil, colour, lin('#0b0f0e'))
    T.set(Base_Color=colour, Roughness=.3, Coat_Weight=1.0, Coat_Roughness=.03, Specular_IOR_Level=.6)
    return T.mat


def knit(colour='#ff8a4c', name='knit'):
    """A knitted scarf or cuff: ribs, a little fuzz and the sheen of wool."""
    T = Tree(name)
    rib = T.tex('ShaderNodeTexWave', 2.6, wave_type='BANDS', bands_direction='X').outputs['Fac']
    fuzz = T.tex('ShaderNodeTexNoise', 22.0).outputs['Fac']
    v = T.tex('ShaderNodeTexVoronoi', 7.0).outputs['Distance']
    height = T.add(T.mul(rib, .6), T.add(T.mul(fuzz, .25), T.mul(v, .3)))
    colour = T.mix(T.step(height, .2, .9), lin(colour, .62), lin(colour, 1.05))
    T.bump(height, .55, .06)
    T.set(Base_Color=colour, Roughness=.85, Sheen_Weight=.9, Sheen_Roughness=.35, Subsurface_Weight=.05)
    return T.mat


def plain(name, colour, rough=.5, coat=0.0, sheen=0.0, sss=0.0, metal=0.0, bump=0.0, bump_scale=9.0, spec=.5, rest=False):
    """A simple surface: paint, plastic, metal, cloth. colour is a hex or a function of the Tree."""
    T = Tree(name, rest=rest); c = colour(T) if callable(colour) else lin(colour)
    if bump: T.bump(T.tex('ShaderNodeTexNoise', bump_scale).outputs['Fac'], bump, .03)
    T.set(Base_Color=c, Roughness=rough, Coat_Weight=coat, Coat_Roughness=.08, Sheen_Weight=sheen, Sheen_Roughness=.4,
          Subsurface_Weight=sss, Subsurface_Radius=(1.0, .5, .35), Subsurface_Scale=.25, Metallic=metal, Specular_IOR_Level=spec)
    return T.mat


def glossy_eye(colour='#1a1410', iris=None, pupil_r=.45, ring='#000000', name='glossy eye', glow=0.0, slit=1.0, size=1.0):
    """A wet, dark animal eye, or one with a coloured iris and a round (or, with slit < 1, a narrow) pupil, under a clear
    coat that catches the lights. size is the eye's radius, so the pattern fits any eye."""
    T = Tree(name); c = lin(colour)
    if iris:
        r = T.math('SQRT', T.add(T.sq(T.mul(T.x, 1 / size)), T.sq(T.mul(T.z, 1 / size))))
        pr = T.math('SQRT', T.add(T.sq(T.mul(T.x, 1 / (size * slit))), T.sq(T.mul(T.z, 1 / size))))
        c = T.mix(T.step(T.tex('ShaderNodeTexNoise', 9.0 / size).outputs['Fac'], .3, .75), lin(iris, .8), lin(iris, 1.08))
        c = T.mix(T.step(r, .3, .9), lin(iris, 1.25), c)  # lighter round the pupil, as real irises are
        c = T.mix(T.step(pr, pupil_r + .06, pupil_r - .02), c, lin(colour))
        c = T.mix(T.step(r, .78, .95), c, lin(ring))
        if glow: T.emit(c, glow)
    T.set(Base_Color=c, Roughness=.25, Coat_Weight=1.0, Coat_Roughness=.02, Specular_IOR_Level=.7)
    return T.mat


def hair(name, colour, rough=.32, root=.68, tip=1.1, coat=.1, rest=False):
    """Strands of fur. colour(T) paints them by position, the same way as the skins; roots are darker, tips lighter."""
    T = Tree(name, 'ShaderNodeBsdfHairPrincipled', rest); T.bsdf.parametrization = 'COLOR'
    info = T.n.new('ShaderNodeHairInfo'); along = T.step(info.outputs['Intercept'], 0.0, .75)
    base = colour(T); shade = T.n.new('ShaderNodeMixRGB'); shade.blend_type = 'MULTIPLY'; shade.inputs[0].default_value = 1.0
    T.put(shade.inputs[1], base); T.put(shade.inputs[2], T.mix(along, (root, root, root, 1), (tip, tip, tip, 1)))
    T.set(Color=shade.outputs[0], Roughness=rough, Radial_Roughness=.6, Coat=coat, Random_Roughness=.25, IOR=1.55)
    return T.mat


def paw(z, y=-.1, w=1.05, d=.88, h=1.0, toes=4, spread=.6, toe=.36, toe_y=-.45, toe_z=-.7):
    """A round paw at the end of a limb, with a row of toe bumps along its bottom front."""
    out = [((0, y, z), (w, d, h))]
    for i in range(toes):
        x = -spread + 2 * spread * i / max(1, toes - 1); out.append(((x, y + toe_y, z + toe_z), (toe, toe * .85, toe * .95)))
    return out


def claws(z, y=-.2, n=3, spread=.55, length=1.3, r=.17, curl=.5):
    """Long hooked claws hanging from a paw, as a sloth's are."""
    out = []
    for i in range(n):
        x = -spread + 2 * spread * i / max(1, n - 1)
        out += cone((x, y, z), (x * 1.1, y - curl, z - length), r, r * .15, 1.0, .04, bend=(0, -curl * .6, 0))
    return out


def ring(c, rx, ry, r, n=72, wobble=0.0, tilt=0.0):
    """Balls round a loop: a collar, a cuff or a rim, once melted. c is the middle, the loop lies flat (in x and y)."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        out.append(((c[0] + rx * math.sin(a), c[1] + ry * math.cos(a), c[2] + wobble * math.sin(2 * a) + tilt * math.sin(a)), (r, r, r * .92)))
    return out


def cone(base, tip, r0, r1=.0, flat=1.0, step=.06, bend=(0, 0, 0)):
    """A tapering horn, ear or claw from base to tip, bowed a little by `bend` in the middle."""
    a, b, k = Vector(base), Vector(tip), Vector(bend); n = max(3, int((b - a).length / step) + 1)
    out = []
    for i in range(n):
        t = i / (n - 1); r = r0 + (r1 - r0) * t
        out.append((a.lerp(b, t) + k * 4 * t * (1 - t), (r, r * flat, r)))
    return out


# ---------------------------------------------------------------- shapes
def ellipsoids(name, shapes, material, voxel=.06, smooth=10, rings=40):
    """Soft shapes melted into one skin, the way clay is pressed together."""
    # One ball, copied and stretched for every shape. Adding balls one by one to a growing mesh slows down badly.
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=rings, v_segments=rings // 2, radius=1)
    ball = [v.co.copy() for v in bm.verts]; bm.verts.index_update(); rims = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    verts, faces = [], []
    for c, r, *turn in shapes:
        m = Matrix.Translation(Vector(c)) @ Matrix.Rotation(turn[0] if turn else 0, 4, 'Y') @ Matrix.Diagonal((r[0], r[1], r[2], 1))
        start = len(verts); verts += [m @ v for v in ball]; faces += [[start + i for i in f] for f in rims]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    rm = o.modifiers.new('melt', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel; rm.use_smooth_shade = True
    if smooth:
        sm = o.modifiers.new('soften', 'SMOOTH'); sm.factor = .55; sm.iterations = smooth
    o.data.materials.append(material)
    return o


def lathe(name, width, z0, z1, depth, material, n=128, rings=160, bend=None, subdiv=1):
    """A smooth shape turned round its upright axis, like a pot on a wheel: width(z) is its half-width at each height
    from z0 up to z1, depth how deep it is front to back. One skin, so glass and cloth show no seams or rings.
    bend(x, z) may move a point down, for a scalloped hem."""
    bm = bmesh.new(); rows = []
    for i in range(rings + 1):
        z = z0 + (z1 - z0) * (1 - math.cos(math.pi * i / rings)) / 2  # rows closer together at the top and bottom, where it turns
        w = max(.02, width(z))
        rows.append([bm.verts.new((w * math.cos(2 * math.pi * j / n), w * depth * math.sin(2 * math.pi * j / n), z)) for j in range(n)])
    for a, b in zip(rows, rows[1:]):
        for j in range(n): bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    for row, z in ((rows[0], z0), (rows[-1], z1)):
        mid = bm.verts.new((0, 0, z))
        for j in range(n): bm.faces.new((mid, row[(j + 1) % n], row[j]))
    if bend:
        for v in bm.verts: v.co.z -= bend(v.co.x, v.co.z)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    if subdiv:
        sd = o.modifiers.new('smooth', 'SUBSURF'); sd.levels = sd.render_levels = subdiv
    o.data.materials.append(material)
    return o


def sphere(name, c, r, material):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=r); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); o.location = c; o.data.materials.append(material)
    return o


def capsule(a, b, ra, rb, step=.12, flat=1.0):
    """Spheres along a line, from radius ra to rb: a tapered limb once melted."""
    a, b = Vector(a), Vector(b); n = max(2, int((b - a).length / step) + 1)
    return [(a.lerp(b, i / (n - 1)), (r, r * flat, r)) for i in range(n) for r in [ra + (rb - ra) * i / (n - 1)]]


def ease(points, t):
    """The value at t on a smooth curve through (t, value) points."""
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            s = (t - t0) / (t1 - t0); return v0 + (v1 - v0) * s * s * (3 - 2 * s)
    return points[-1][1]


def along(length, profile, step=.1):
    """Spheres hanging down from the joint, as thick as the profile says at each point: a limb with some muscle once melted."""
    n = max(2, int(length / step) + 1)
    return [((0, 0, -length * i / (n - 1)), (r, r * .92, r)) for i in range(n) for r in [ease(profile, i / (n - 1))]]


def toes(palm, count, spread, length, width, pad, curl=14):
    """Gecko toes splayed from the palm, curling outwards a little, each widening at the tip into a flat sticky pad."""
    out = []
    for i in range(count):
        a = -spread / 2 + spread * i / (count - 1)
        t1, t2 = math.radians(a), math.radians(a + curl * (a > 0) - curl * (a < 0))
        d1, d2 = Vector((math.sin(t1), 0, -math.cos(t1))), Vector((math.sin(t2), 0, -math.cos(t2)))
        p0 = Vector(palm) + d1 * .3; p1 = p0 + d1 * length * .55; p2 = p1 + d2 * length * .45
        out += capsule(p0, p1, width * 1.15, width, .05) + capsule(p1, p2, width, width * .85, .05)
        out.append((p2 + d2 * pad * .25, (pad, pad * .5, pad * .72), -t2))
    return out


def front(T, depth): return T.step(T.y, -depth + .6, -depth - .4)


def tail_shape(length, base, tip, step=.1):
    """A straight tail hanging from 0, 0, tapering from base to tip and rounded off at the end. The app bends it along the tail's curve."""
    return along(length, [(0, base), (.15, base), (1, tip)], step) + [((0, 0, -length), (tip, tip * .92, tip))]


def bake(o):
    """Makes a melted shape final: its modifiers are gone and its points are there to work with."""
    if not o.modifiers: return o
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old); return o


def points(me):
    co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); return co.reshape(-1, 3).astype(float)


def melt(name, shapes, voxel=.09, smooth=8, rings=28):
    """Soft shapes melted into one skin. Gives back its points and its faces (four corners each), and leaves no object behind."""
    o = bake(ellipsoids(name, shapes, bpy.data.materials.new('tmp'), voxel, smooth, rings)); me = o.data; co = points(me)
    f = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', f); n = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', n)
    if not (n == 4).all(): raise SystemExit('melt expects quads only')
    f = f.reshape(-1, 4); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    # Only the biggest island is the body. Anything else would be a stray crumb.
    group = np.arange(len(co))
    while True:
        low = group[f].min(1); new = group.copy(); [np.minimum.at(new, f[:, k], low) for k in range(4)]
        if (new == group).all(): break
        group = new
    ids, count = np.unique(group, return_counts=True); keep = group == ids[count.argmax()]
    if not keep.all(): print('CRUMBS dropped:', int((~keep).sum()), 'points')
    index = np.cumsum(keep) - 1; return co[keep], index[f[keep[f].all(1)]]


def paint(o, name, value, kind='FLOAT', domain='POINT'):
    """Numbers on every point (or strand) that a material can read by name."""
    a = o.data.attributes.get(name) or o.data.attributes.new(name, kind, domain); v = np.asarray(value, 'f4')
    a.data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'value', v.ravel()); return a


def attr(T, name):
    """What paint() wrote, inside a material."""
    a = T.n.new('ShaderNodeAttribute'); a.attribute_name = name; return a.outputs['Fac']


def mesh(name, co, faces, material=None):
    me = bpy.data.meshes.new(name); me.from_pydata([], [], []); co = np.asarray(co, 'f4'); faces = np.asarray(faces)
    me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel()); k = faces.shape[1]; me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.ravel().astype('i4'))
    me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(0, faces.size, k, dtype='i4')); me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool)); me.update(calc_edges=True)
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    if material: me.materials.append(material)
    return o


def move(o, co):
    o.data.vertices.foreach_set('co', np.asarray(co, 'f4').ravel()); o.data.update()


# ---------------------------------------------------------------- the camera
def frame(x, y, w, h, ppu):
    """Looks at a window of w by h units round (x, y), y up. Gives back its left and top edge, y pointing down as Drift has it."""
    CAM.location = (x, -80, y); CAM.data.ortho_scale = max(w, h); S.render.resolution_x, S.render.resolution_y = round(w * ppu), round(h * ppu); return x - w / 2, -(y + h / 2)


def shoot(path, samples):
    S.cycles.samples = samples; S.render.use_persistent_data = True; S.render.filepath = path; bpy.ops.render.render(write_still=True)
