"""Shared Blender tools for Drift's realistic characters. Each character has its own script beside this one.

Run:  blender --background --factory-startup --python build/real/<id>.py [-- part ...]
The pictures go to characters/<id>/parts, or to the folder in OUT. Naming parts renders only those, for a quick look; the
others keep their pictures and boxes. SAMPLES=32 in the environment renders faster and noisier.
Every size is in Drift's body units, the grid the pixel parts use: x to the right, Blender z up (Drift y points down),
and the camera looks at the front. Each part is modelled at its own joint, rendered alone with a clear background,
and written as <part>.png with its box in parts.json, so the app can place it without any guessing."""
import bpy, bmesh, math, json, os, sys
from mathutils import Vector, Matrix

ONLY = set(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def start(who):
    """Where this character's pictures go."""
    global OUT, WHO
    WHO = who; OUT = os.path.abspath(os.environ.get('OUT') or os.path.join(ROOT, 'characters', who, 'parts')); os.makedirs(OUT, exist_ok=True)
PPU = 34  # pixels per body unit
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
for kind in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = kind; prefs.refresh_devices()
        if any(d.type == kind for d in prefs.devices): break
    except TypeError:
        pass
for d in prefs.devices: d.use = d.type != 'CPU'
S.cycles.device = 'GPU' if any(d.use for d in prefs.devices) else 'CPU'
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
            # A limb that bends: positions where the shape was before bending, kept in two UV maps (see rest_uv), so a
            # paw stays cream however the arm is bent. Fur reads them from the skin it grows from.
            xz, y = self.n.new('ShaderNodeUVMap'), self.n.new('ShaderNodeUVMap'); xz.uv_map, y.uv_map = 'rest xz', 'rest y'
            a, b = self.n.new('ShaderNodeSeparateXYZ'), self.n.new('ShaderNodeSeparateXYZ')
            self.t.links.new(xz.outputs[0], a.inputs[0]); self.t.links.new(y.outputs[0], b.inputs[0])
            self.x, self.z, self.y = a.outputs[0], a.outputs[1], b.outputs[0]
            c = self.n.new('ShaderNodeCombineXYZ')
            for s, v in zip(c.inputs, (self.x, self.y, self.z)): self.t.links.new(v, s)
            self.obj = c.outputs[0]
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


def bake(o):
    """Makes the melted shape final, so fur can be painted onto its points."""
    if o.get('baked') or not o.modifiers: return o
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old); o['baked'] = True
    return o


def group(o, name, fn):
    """A weight from 0 to 1 on every point of the shape, worked out from its position."""
    g = o.vertex_groups.new(name=name); w = {}
    for v in o.data.vertices: w.setdefault(round(max(0.0, min(1.0, fn(v.co))), 2), []).append(v.index)
    for k, idx in w.items():
        if k > 0: g.add(idx, k, 'REPLACE')
    return name


def surface(o, x, z, y0=-60.0):
    """How far forward the front of a shape is at (x, z): where something can sit on it."""
    bake(o); hit, at, *_ = o.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)))
    return at.y if hit else 0.0


def fur(o, colour, length=.4, count=4000, children=14, thick=.028, comb=(0, .25, -.45), clump=.35, rough=.07, kink=0.0,
        randlen=.35, seed=1, skin_tone=.45, name=None, density=None, longer=None):
    """Grows real fur from a shape: strands up to `length` long, combed along `comb`, coloured by colour(T).
    density(point) and longer(point) give 0 to 1: bare places such as round the eyes, and shorter fur.
    The skin underneath gets the same colours, darker, so thin spots never show bare."""
    bake(o); rest = bool(o.get('rig'))
    T = Tree((name or o.name) + ' skin', rest=rest); c = colour(T)
    dim = T.n.new('ShaderNodeMixRGB'); dim.blend_type = 'MULTIPLY'; dim.inputs[0].default_value = 1.0
    T.put(dim.inputs[1], c); dim.inputs[2].default_value = (skin_tone, skin_tone, skin_tone, 1)
    T.set(Base_Color=dim.outputs[0], Roughness=.9, Sheen_Weight=.6)
    if o.data.materials: o.data.materials[0] = T.mat
    else: o.data.materials.append(T.mat)
    strands = hair((name or o.name) + ' fur', colour, rest=rest); o.data.materials.append(strands)
    o.modifiers.new('fur', 'PARTICLE_SYSTEM'); ps = o.particle_systems[-1]; ps.seed = seed; s = ps.settings
    # A strand grows for 4 time units at its starting speed: out from the skin plus the comb, scaled to the length asked for.
    k = length / (4 * math.sqrt(1 + sum(c * c for c in comb)))
    s.type = 'HAIR'; s.count = count; s.use_advanced_hair = True; s.emit_from = 'FACE'
    s.use_modifier_stack = True; s.normal_factor = k; s.object_align_factor = [c * k for c in comb]; s.length_random = randlen
    s.material_slot = strands.name; s.render_step = 3; s.display_step = 2
    s.root_radius = thick; s.tip_radius = thick * .2; s.radius_scale = 1.0; s.use_close_tip = True
    s.child_type = 'INTERPOLATED'; s.rendered_child_count = children; s.child_percent = 2
    s.clump_factor = clump; s.clump_shape = -.2; s.roughness_1 = rough; s.roughness_1_size = .6; s.roughness_2 = rough * .6
    s.roughness_endpoint = rough * .4; s.child_length = 1.0; s.child_length_threshold = .2
    if kink: s.kink = 'CURL'; s.kink_amplitude = kink; s.kink_frequency = 2.0
    if density: ps.vertex_group_density = group(o, 'density', density)
    if longer: ps.vertex_group_length = group(o, 'length', longer)
    o['fur'] = length
    return o


def lids(eyes, colour, line='#2a1a10', name='lid', fuzz=.8):
    """Closed eyes: each eye becomes a lid of the face's colour with a dark line where the lashes meet."""
    T = Tree(name); crease = T.mul(T.step(T.abs(T.add(T.z, .02)), .09, .035), T.step(T.y, -.2, -.6))
    T.set(Base_Color=T.mix(crease, lin(colour), lin(line)), Roughness=.7, Sheen_Weight=fuzz)
    for e in eyes: e.data.materials[0] = T.mat; e.scale = (1.06, 1.06, 1.06)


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


def tube(name, mat, length=1.0, r=1.0, segments=64):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=segments, radius1=r, radius2=r, depth=length, matrix=Matrix.Translation((0, 0, -length / 2)))
    bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); o.data.materials.append(mat); return o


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


# ---------------------------------------------------------------- limbs that bend
def rest_uv(o):
    """Keeps every point's resting position in two UV maps, for materials made with Tree(rest=True)."""
    me = o.data; xz, y = me.uv_layers.new(name='rest xz'), me.uv_layers.new(name='rest y')
    idx = [0] * len(me.loops); me.loops.foreach_get('vertex_index', idx); co = [v.co for v in me.vertices]
    xz.data.foreach_set('uv', [c for i in idx for c in (co[i].x, co[i].z)])
    y.data.foreach_set('uv', [c for i in idx for c in (co[i].y, 0.0)])


def shift(shapes, dz):
    """The same shapes, moved down by dz."""
    return [((c[0], c[1], c[2] - dz), r, *rest) for c, r, *rest in shapes]


def limb(name, upper, lower, material, band=.9, voxel=.05, smooth=8):
    """One continuous limb with a skeleton inside: `upper` hangs from the shoulder (0, 0, 0) down to the elbow at
    -upper_length, `lower` from the elbow on, both as shapes made at their own joint. Returns the shape and its rig.
    The skin is weighted smoothly across the elbow, so it bends as flesh does, not as two hinged pieces."""
    (l1, a), (l2, b) = upper, lower
    o = bake(ellipsoids(name, a + shift(b, l1), material, voxel, smooth)); rest_uv(o)
    rig = bpy.data.objects.new(name + ' rig', bpy.data.armatures.new(name + ' rig')); S.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    up = rig.data.edit_bones.new('upper'); up.head, up.tail = (0, 0, 0), (0, 0, -l1)
    lo = rig.data.edit_bones.new('lower'); lo.head, lo.tail = (0, 0, -l1), (0, 0, -l1 - l2); lo.parent = up; lo.use_connect = True
    bpy.ops.object.mode_set(mode='OBJECT')
    w = lambda v: max(0.0, min(1.0, (-l1 + band - v.z) / (2 * band)))
    ws = lambda v: w(v) * w(v) * (3 - 2 * w(v))
    group(o, 'lower', ws); group(o, 'upper', lambda v: 1 - ws(v))
    m = o.modifiers.new('rig', 'ARMATURE'); m.object = rig; m.use_vertex_groups = True; m.use_deform_preserve_volume = True
    o['rig'] = rig.name; o['upper'] = l1
    return o


def bend(o, degrees):
    """Bends the limb at its elbow: positive turns the lower part towards +x, as the app's angles do."""
    rig = bpy.data.objects[o['rig']]; pb = rig.pose.bones['lower']; pb.rotation_mode = 'XYZ'
    if 'axis' not in rig:
        for axis in (0, 2):  # find which of the bone's own axes swings it across the front, and which way
            pb.rotation_euler = [0, 0, 0]; pb.rotation_euler[axis] = math.radians(30); bpy.context.view_layer.update()
            tip = rig.matrix_world @ pb.tail
            if abs(tip.x) > .1: rig['axis'] = axis; rig['sign'] = 1 if tip.x > 0 else -1; break
    pb.rotation_euler = [0, 0, 0]; pb.rotation_euler[rig['axis']] = math.radians(degrees) * rig['sign']; bpy.context.view_layer.update()


def attach(o, limb, bone='lower'):
    """A hard piece, such as a claw, a glove or a bony hand, carried by one bone of a limb as it bends."""
    rig = bpy.data.objects[limb['rig']]; bpy.context.view_layer.update(); w = o.matrix_world.copy()
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone; bpy.context.view_layer.update(); o.matrix_world = w
    return o


BENDS = list(range(0, 151, 10))


def render_limb(name, objs, fade):
    """The limb at every bend in BENDS, each a picture of its own. Returns the boxes, and how the app should use them."""
    if ONLY and name not in ONLY: return {}, None
    out = {}
    for d in BENDS:
        for o in objs:
            if o.get('rig'): bend(o, d)
        out[f'{name}-{d:03d}'] = render(f'{name}-{d:03d}', objs, only=False)
    for o in objs:
        if o.get('rig'): bend(o, 0)
    return out, dict(step=BENDS[1] - BENDS[0], count=len(BENDS), upper=objs[0]['upper'], fade=list(fade))


# ---------------------------------------------------------------- render
def render(name, objs, margin=.3, only=True):
    """Only these objects, framed tightly, with the box they cover in body units (Drift's y points down)."""
    if only and ONLY and name not in ONLY: return None
    import time; t0 = time.time()
    for o in S.objects:
        if o.type == 'MESH': o.hide_render = o not in objs
    margin += max([o.get('fur', 0) for o in objs] + [0])
    dg = bpy.context.evaluated_depsgraph_get(); xs, zs = [], []
    for o in objs:
        for c in o.evaluated_get(dg).bound_box:
            w = o.matrix_world @ Vector(c); xs.append(w.x); zs.append(w.z)
    x0, z0 = min(xs) - margin, min(zs) - margin
    wpx, hpx = math.ceil((max(xs) + margin - x0) * PPU), math.ceil((max(zs) + margin - z0) * PPU)
    w, h = wpx / PPU, hpx / PPU
    S.render.resolution_x, S.render.resolution_y = wpx, hpx
    CAM.data.ortho_scale = max(w, h); CAM.location = (x0 + w / 2, -80, z0 + h / 2)
    t1 = time.time(); S.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    print('RENDERED', name, wpx, hpx, 'shape %.0fs, render %.0fs' % (t1 - t0, time.time() - t1), flush=True)
    return [round(x0, 4), round(-(z0 + h), 4), round(w, 4), round(h, 4)]


def finish(boxes, LEN, extra=None, limbs=None):
    """Writes parts.json. Parts not rendered this time keep their earlier pictures and boxes.
    limbs: for each bending limb, its step between bends, how many pictures, its upper length and the fade at its root."""
    old = os.path.join(OUT, 'parts.json'); prev = json.load(open(old, encoding='utf-8')) if ONLY and os.path.exists(old) else {}
    kept = prev.get('parts', {}); extra = extra or {}
    parts = {k: dict(box=v, **({'length': LEN[k]} if k in LEN else {}), **extra.get(k, {})) if v else kept[k] for k, v in boxes.items() if v or k in kept}
    for k, v in kept.items(): parts.setdefault(k, v)  # a part this run did not touch at all
    rigs = {k: v if v else prev.get('limbs', {}).get(k) for k, v in (limbs or {}).items()}
    rigs = {k: v for k, v in rigs.items() if v}
    for k in rigs:
        for n in range(rigs[k]['count']):
            key = f'{k}-{n * rigs[k]["step"]:03d}'
            if key not in parts and key in kept: parts[key] = kept[key]
    with open(os.path.join(OUT, 'parts.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(note=f'Rendered by build/real/{WHO}.py. Boxes are x, y, width, height in body units; limbs hang down from their joint at 0, 0, '
                            'one picture for every bend of the elbow or knee.', parts=parts, limbs=rigs), f, indent=1)
    print('PARTS DONE', len(parts))


def climber(head, shut, torso, limbs, LEN=None, fades=((-1.2, .8), (-1.4, .9)), more=None):
    """Renders a climbing character: head(), returning its shapes and its eyes; shut(eyes) closing them; torso(); and
    limbs(), returning the arm, the leg and the tail (or None), each a shape or a list whose first is the bending limb.
    more names any other parts, such as a backpack, each with a function giving its shapes."""
    boxes = {}
    for k, fn in (more or {}).items():
        if not ONLY or k in ONLY: boxes[k] = render(k, fn())
    objs, eyes = head()
    boxes['head'] = render('head', objs + eyes)
    shut(eyes)
    boxes['head-shut'] = render('head-shut', objs + eyes)
    boxes['torso'] = render('torso', torso())
    arm, leg, tail = limbs(); rigs = {}
    for name, o, fade in (('arm', arm, fades[0]), ('leg', leg, fades[1])):
        b, rigs[name] = render_limb(name, o if isinstance(o, list) else [o], fade); boxes.update(b)
    if tail: boxes['tail'] = render('tail', tail if isinstance(tail, list) else [tail])
    finish(boxes, LEN or {}, limbs=rigs)


def figure(head, shut, more=None, LEN=None, extra=None):
    """Renders a character that does not climb: its head (and head-shut), then each of `more`, a part name with a
    function giving its shapes. extra adds numbers to a part, such as where a claw's finger turns."""
    boxes = {}
    if not ONLY or ONLY & {'head', 'head-shut'}:
        objs, eyes = head()
        boxes['head'] = render('head', objs + eyes)
        shut(eyes)
        boxes['head-shut'] = render('head-shut', objs + eyes)
    for k, fn in (more or {}).items():
        if not ONLY or k in ONLY: boxes[k] = render(k, fn())
    finish(boxes, LEN or {}, extra=extra)


def straight(name, length, profile, material, voxel=.04, smooth=6, end=()):
    """A straight piece hanging down from 0, 0 for `length`, such as a leg segment, an arm or a twig."""
    return ellipsoids(name, along(length, profile) + list(end), material, voxel, smooth)
