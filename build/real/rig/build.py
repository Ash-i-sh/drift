"""Moko as ONE skinned body with a skeleton. Writes moko_rig.blend beside this file.
Run: blender --background --factory-startup --python build.py"""
import sys, os, math, time
sys.dont_write_bytecode = True  # leave the project folder untouched
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bpy
from mathutils import Vector, Matrix, Quaternion
from kit import *
T0 = time.time()
GREEN, DEEP, CREAM, INK, ORANGE = '#5fd3a6', '#3ba883', '#f4f1d8', '#20302c', '#ff8a4c'
K, HZ = .94, 11.05                     # head scale and height
DZ = HZ - 11.65
FAT = 1.12                             # limbs, a little rounder than the first try
UP, LOW, PALM = 5.0, 5.0, .75         # arm
TH, SH, SOLE = 4.1, 4.3, .75          # leg
SHOULDER, HIP = Vector((2.7, .1, 5.2)), Vector((1.95, .1, .9))
A1, A2, L1, L2 = 80, 100, 40, 8       # resting angles from straight down, a little bent so the joints know which way to fold
d = lambda a: Vector((math.sin(math.radians(a)), 0, -math.cos(math.radians(a))))


def turn(shapes, angle, at, side):
    """Shapes made hanging down from 0, swung `angle` out to one side and moved to a joint."""
    out = []; m = Matrix.Rotation(-math.radians(angle) * side, 3, 'Y')
    for c, r, *t in shapes: out.append((m @ Vector(c) + at, r, (t[0] if t else 0) - math.radians(angle) * side))
    return out


def digits(palm, count, spread, length, width, pad, curl=10):
    """Long toes with round tips: the shapes, and the joints for their bones."""
    shapes, bones = [], []
    for i in range(count):
        a = -spread / 2 + spread * i / (count - 1); t1 = math.radians(a); t2 = math.radians(a + curl * ((a > 1) - (a < -1)))
        n = length * (1.0 if abs(a) < 50 else .9)
        e1, e2 = Vector((math.sin(t1), 0, -math.cos(t1))), Vector((math.sin(t2), 0, -math.cos(t2)))
        p0 = Vector(palm) + e1 * .35; p1 = p0 + e1 * n * .55; p2 = p1 + e2 * n * .45
        shapes += capsule(p0, p1, width * 1.25, width, .05) + capsule(p1, p2, width, width * .92, .05)
        shapes.append((p2 + e2 * pad * .2, (pad, pad * .72, pad * .9), -t2)); bones.append((p0, p1, p2 + e2 * pad * .7))
    return shapes, bones


# ------------------------------------------------ one body
at = lambda c: (c[0] * K, c[1] * K, c[2] * K + HZ)
rr = lambda r: tuple(v * K for v in r)
raw = [((0, .4, .5), (5.9, 4.4, 3.5)), ((0, -.4, -1.3), (5.95, 4.2, 2.8)), ((-3.6, .4, 2.55), (2.65, 2.75, 2.6)), ((3.6, .4, 2.55), (2.65, 2.75, 2.6)),
       ((-4.5, -.2, -1.2), (1.55, 2.0, 1.6)), ((4.5, -.2, -1.2), (1.55, 2.0, 1.6))]
for s in (-1, 1):
    for i in range(40):
        a = 2 * math.pi * i / 40; x, z = 3.6 * s + 1.72 * math.cos(a), 2.25 + 1.72 * math.sin(a)
        q = 1 - ((x - 3.6 * s) / 2.65) ** 2 - ((z - 2.55) / 2.6) ** 2
        if q > 0: raw.append(((x, .4 - 2.75 * math.sqrt(q) + .12, z), (.34, .34, .34)))
body = [(at(c), rr(r)) for c, r in raw]
body += [((0, .1, 2.8), (3.8, 3.0, 3.75)), ((0, -.55, 2.0), (3.5, 3.0, 2.9)), ((0, .1, 5.2), (3.0, 2.3, 2.0))]     # belly, chest
body += capsule((0, .2, 5.6), (0, .3, 9.0 + DZ), 2.15, 2.5, .15)                                                           # neck, melting into the head
J = {}; tips = []
for s, n in ((1, 'L'), (-1, 'R')):
    sh = Vector((SHOULDER.x * s, SHOULDER.y, SHOULDER.z)); el = sh + Vector((d(A1).x * s, 0, d(A1).z)) * UP
    body += [((2.0 * s, .1, 5.15), (1.45, 1.45, 1.35))]
    body += turn(along(UP, [(q, v * FAT) for q, v in ((0, 1.12), (.3, 1.05), (.75, .84), (1, .8))]), A1, sh, s)
    hand, fb = digits((0, 0, -LOW - PALM), 5, 124, 1.95, .29, .47)
    body += turn(along(LOW + .2, [(q, v * FAT) for q, v in ((0, .8), (.15, .88), (.55, .76), (.9, .56), (1, .55))]) + [((0, 0, -LOW - PALM), (.8, .56, .74))] + hand, A2, el, s)
    m = Matrix.Rotation(-math.radians(A2) * s, 3, 'Y'); w = m @ Vector((0, 0, -LOW)) + el
    J['arm' + n] = (sh, el, w, m @ Vector((0, 0, -LOW - PALM - .3)) + el); J['fingers' + n] = [[m @ p + el for p in b] for b in fb]; tips += [b[2] for b in J['fingers' + n]]
    hp = Vector((HIP.x * s, HIP.y, HIP.z)); kn = hp + Vector((d(L1).x * s, 0, d(L1).z)) * TH
    body += turn(along(TH, [(q, v * FAT) for q, v in ((0, 1.6), (.35, 1.4), (.8, 1.0), (1, .94))]), L1, hp, s)
    foot, tb = digits((0, 0, -SH - SOLE), 5, 140, 1.95, .32, .52)
    body += turn(along(SH + .2, [(q, v * FAT) for q, v in ((0, .94), (.2, 1.0), (.6, .78), (.92, .62), (1, .6))]) + [((0, 0, -SH - SOLE), (.92, .64, .8))] + foot, L2, kn, s)
    m = Matrix.Rotation(-math.radians(L2) * s, 3, 'Y'); w = m @ Vector((0, 0, -SH)) + kn
    J['leg' + n] = (hp, kn, w, m @ Vector((0, 0, -SH - SOLE - .3)) + kn); J['toes' + n] = [[m @ p + kn for p in b] for b in tb]; tips += [b[2] for b in J['toes' + n]]
# The tail leaves the back and points down and away, clear of the legs, so nothing melts together by accident.
TB, TD, TL, TN = Vector((0, 1.2, 1.0)), Vector((0, .82, -.57)).normalized(), 12.0, 7
body += [(TB + TD * TL * i / 150, (r, r, r)) for i in range(151) for r in [ease([(0, 1.75), (.15, 1.35), (.6, .8), (1, .42)], i / 150)]]

skin_o = bake(ellipsoids('moko', body, bpy.data.materials.new('tmp'), voxel=.075, smooth=6, rings=28))
# A real mouth: a thin smiling cut with a hollow behind it. Shut, it is a line. When the jaw drops, he laughs.
smile = lambda x: HZ + K * (.075 * (x / K) ** 2 - 2.45)
WIDE = 3.15 * K
def hollow():
    vs, fs, n = [], [], 56
    for i in range(n + 1):
        x = -WIDE + 2 * WIDE * i / n; z = smile(x); q = max(.02, 1 - (x / WIDE) ** 2) ** .5; thin = .035 + .06 * q; deep = -3.2 + 1.9 * q * q; tall = .12 + .75 * q; mid = min(-2.9, deep - .3) if q > .4 else deep
        vs += [(x, -8, z + thin), (x, -2.95, z + thin), (x, deep, z + tall * .5), (x, deep, z - tall), (x, -2.95, z - thin), (x, -8, z - thin)]
        if i: a = 6 * (i - 1); fs += [(a + j, a + (j + 1) % 6, a + 6 + (j + 1) % 6, a + 6 + j) for j in range(6)]
    fs += [tuple(range(5, -1, -1)), tuple(range(6 * n, 6 * n + 6))]
    me = bpy.data.meshes.new('hollow'); me.from_pydata(vs, [], fs); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('hollow', me); S.collection.objects.link(o); m = bpy.data.materials.new('inside'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin('#7d2436', .55); b.inputs['Roughness'].default_value = .5; me.materials.append(m); return o
cut = hollow(); bo = skin_o.modifiers.new('mouth', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'; bo.object = cut; bo.material_mode = 'TRANSFER'
before = len(skin_o.data.vertices); skin_o['baked'] = False; del skin_o['baked']; bake(skin_o); bpy.data.objects.remove(cut); inside_mat = bpy.data.materials['inside']
for f in skin_o.data.polygons: f.use_smooth = True
print('MOUTH', before, '->', len(skin_o.data.vertices), [m.name for m in skin_o.data.materials])
rest_uv(skin_o)
# Only the biggest island is the body; anything else would be a stray crumb.
print('BODY', len(skin_o.data.vertices), 'points, %.0fs' % (time.time() - T0), flush=True)
pad = skin_o.data.attributes.new('pad', 'FLOAT', 'POINT')
import numpy as np
co = np.empty(len(skin_o.data.vertices) * 3); skin_o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
near = np.min([np.linalg.norm(co - np.array(t), axis=1) for t in tips], axis=0)
pad.data.foreach_set('value', np.clip((.62 - near) / .3, 0, 1).astype('f'))


def attr(T, name):
    a = T.n.new('ShaderNodeAttribute'); a.attribute_name = name; return a.outputs['Fac']


def body_skin():
    T = Tree('moko skin', rest=True); hz = T.mul(T.sub(T.z, HZ), 1 / K); hx = T.mul(T.x, 1 / K); ax = T.abs(T.x)
    cells = T.tex('ShaderNodeTexVoronoi', 7.5, feature='F1'); scales = T.step(cells.outputs['Distance'], .62, .08)
    lumps = T.step(T.tex('ShaderNodeTexVoronoi', 2.85, feature='F1').outputs['Distance'], .5, .1)
    big = T.tex('ShaderNodeTexNoise', 1.3).outputs['Fac']; mottle = T.tex('ShaderNodeTexNoise', 3.1).outputs['Fac']
    c = T.mix(T.step(big, .35, .7), lin(GREEN, .84), lin(GREEN, 1.03))
    c = T.mix(T.mul(T.step(mottle, .5, .68), .4), c, lin('#a3d98b'))
    c = T.mix(T.mul(T.step(T.y, -.5, 2.6), .55), c, lin(DEEP, .8))             # darker along the back and the tail
    c = T.mix(T.mul(T.step(T.tex('ShaderNodeTexNoise', 1.9).outputs['Fac'], .6, .7), .5), c, lin(DEEP, .62))
    for size, pick, tone, k in ((1.5, .8, lin('#2c7a60'), .75), (2.2, .84, lin('#d9f5e4'), .5)):
        cell = T.tex('ShaderNodeTexVoronoi', size, feature='F1')
        c = T.mix(T.mul(T.mul(T.step(T.red(cell.outputs['Color']), pick - .02, pick + .02), T.step(cell.outputs['Distance'], .3, .16)), k), c, tone)
    jaw = T.mul(T.step(T.sub(hz, T.sub(T.mul(T.sq(hx), .03), 2.2)), .3, -.3), T.step(T.y, .8, -.6))
    belly = T.mul(T.mul(T.step(ax, 3.0, 2.15), T.step(T.y, -.6, -1.6)), T.mul(T.step(T.z, -1.2, -.4), T.step(T.z, 8.4, 7.8)))
    head = T.step(T.z, 7.6 + DZ, 8.4 + DZ)
    c = T.mix(T.math('MAXIMUM', T.mul(jaw, head), belly), c, lin(CREAM, .96)); c = T.mix(T.mul(attr(T, 'pad'), .55), c, lin('#dcf2c8', .92))
    c = T.mix(T.mul(T.sub(1.0, scales), .16), c, lin(DEEP, .45))
    face = T.mul(T.step(T.y, -2.6, -3.3), head)
    line = T.sub(T.mul(T.sq(hx), .075), 2.45)
    mouth = T.mul(T.mul(T.step(T.abs(T.sub(hz, line)), .17, .07), T.step(T.abs(hx), 3.35, 2.9)), face)   # the lips darken towards the cut
    nose = T.mul(T.step(T.math('SQRT', T.add(T.sq(T.sub(T.abs(hx), .85)), T.sq(T.add(hz, .25)))), .28, .16), face)
    ink = T.math('MAXIMUM', mouth, nose); c = T.mix(ink, c, lin(INK))
    T.bump(T.sub(T.add(T.mul(scales, .7), T.mul(lumps, .5)), T.mul(ink, .8)), .4, .03)
    T.set(Base_Color=c, Roughness=T.add(.42, T.mul(T.sub(1.0, scales), .2)), Subsurface_Weight=.22, Subsurface_Radius=(.35, .9, .55), Subsurface_Scale=.22,
          Sheen_Weight=.3, Sheen_Roughness=.45, Coat_Weight=.08, Coat_Roughness=.4)
    return T.mat


def soft_knit():
    T = Tree('scarf wool', rest=True); rib = T.tex('ShaderNodeTexWave', 2.0, wave_type='BANDS', bands_direction='DIAGONAL').outputs['Fac']
    h = T.add(T.mul(rib, .6), T.add(T.mul(T.tex('ShaderNodeTexNoise', 22.0).outputs['Fac'], .25), T.mul(T.tex('ShaderNodeTexVoronoi', 7.0).outputs['Distance'], .3)))
    T.bump(h, .55, .06); T.set(Base_Color=T.mix(T.step(h, .2, .9), lin(ORANGE, .62), lin(ORANGE, 1.05)), Roughness=.85, Sheen_Weight=.9, Sheen_Roughness=.35, Subsurface_Weight=.05)
    return T.mat


skin_o.data.materials[0] = body_skin()
# ------------------------------------------------ eyes, lids, scarf
EYE = {n: Vector(at((3.6 * s, -.95, 2.25))) for s, n in ((1, 'L'), (-1, 'R'))}
em = eye_material(); lm = skin('lid', base='#56c79b', scale=7.5)
eyes, lids_ = {}, {}
def lash(T): return T.step(T.z, .2, .1)  # a dark edge, so a shut eye reads as shut
lm = skin('lid2', base='#4fbf94', scale=7.5, marks=(lash,))
for n, c in EYE.items():
    e = sphere('eye.' + n, c, 1.9, em); e.scale = (K,) * 3; eyes[n] = e
    l = sphere('lid.' + n, c, 1.9 * 1.045, lm); l.scale = (K,) * 3
    bm = bmesh.new(); bm.from_mesh(l.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(l.data); bm.free(); sol = l.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = .12; sol.offset = 1; lids_[n] = l
# A spark in each eye, where the window would shine. It stays put while the eye turns, and a shut lid covers it.
def glint(name, c, r):
    m = bpy.data.materials.get('glint') or bpy.data.materials.new('glint'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = 1.0
    o = sphere(name, c, r, m); o.scale = (1, .25, 1); return o
glints = []
for n, c in EYE.items():
    for i, (x, z, r) in enumerate(((-.62, .72, .3), (.5, -.55, .13))):
        y = -math.sqrt((1.9 * K) ** 2 - x * x - z * z) * 1.0; glints.append(glint(f'glint{i}.{n}', c + Vector((x, y, z)), r))
tongue = sphere('tongue', (0, -2.15, smile(0) - .4), 1.0, plain('tongue', '#e8748a', rough=.35, coat=.4, sss=.2)); tongue.scale = (1.3, 1.0, .3)
SZ = 6.45
loop = [((2.45 * math.sin(a), 2.2 * math.cos(a) + .1, SZ + .14 * math.sin(2 * a) + .12 * math.cos(a)), (.72, .72, .66)) for a in [2 * math.pi * i / 72 for i in range(72)]]
ends = [(Vector((.95, -2.5, SZ - .5)), Vector((1.6, -2.75, SZ - 1.9)), Vector((1.95, -2.85, SZ - 3.4)))]
ends += [(Vector((.65, -2.5, SZ - .55)), Vector((.55, -2.85, SZ - 1.7)), Vector((.45, -2.95, SZ - 2.8)))]
knot = [((.85, -2.4, SZ - .15), (.8, .55, .7))]
for a, b, c in ends: knot += capsule(a, b, .5, .52, .1, .42) + capsule(b, c, .52, .56, .1, .42)
scarf = bake(ellipsoids('scarf', loop + knot, bpy.data.materials.new('tmp2'), voxel=.07, smooth=5, rings=28)); rest_uv(scarf)
scarf.data.materials.clear(); scarf.data.materials.append(soft_knit())

# ------------------------------------------------ skeleton
arm = bpy.data.armatures.new('moko rig'); rig = bpy.data.objects.new('moko rig', arm); S.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); E = arm.edit_bones


def bone(name, a, b, parent=None, deform=True, connect=False, scale='FULL'):
    e = E.new(name); e.head, e.tail, e.roll, e.use_deform = a, b, 0, deform
    if parent: e.parent = E[parent]; e.use_connect = connect
    e.inherit_scale = scale; return e


bone('root', (0, 0, 1), (0, -2, 1), deform=False)
sp = [Vector(p) for p in ((0, .3, .9), (0, .3, 2.6), (0, .3, 4.3), (0, .3, 6.3), (0, .3, 8.4 + DZ), (0, .3, 14.8 + DZ))]
for i, (n, par) in enumerate((('pelvis', 'root'), ('spine', 'pelvis'), ('chest', 'spine'), ('neck', 'chest'), ('head', 'neck'))):
    bone(n, sp[i], sp[i + 1], par, connect=i > 0, scale='NONE' if n in ('neck', 'head', 'spine', 'chest') else 'FULL')
bone('jaw', (0, .4, HZ - 1.5), (0, -4.2, HZ - 2.6), 'head', scale='NONE')
for n in 'LR':
    for w, c in (('eye.', EYE[n]), ('lid.', EYE[n])): bone(w + n, c, c + Vector((0, 0, 1)), 'head', False)
    s = 1 if n == 'L' else -1; sh, el, wr, tip = J['arm' + n]
    bone('clav.' + n, (.7 * s, .1, 5.2), sh, 'chest', scale='NONE'); bone('uparm.' + n, sh, el, 'clav.' + n, connect=True, scale='NONE')
    bone('forearm.' + n, el, wr, 'uparm.' + n, connect=True); bone('hand.' + n, wr, tip, 'forearm.' + n, connect=True, scale='NONE')
    bone('hand.ik.' + n, wr, tip, None, False); bone('elbow.' + n, el + Vector((0, 0, -4)), el + Vector((0, 0, -5)), None, False)
    hp, kn, an, tip = J['leg' + n]
    bone('thigh.' + n, hp, kn, 'pelvis', scale='NONE'); bone('shin.' + n, kn, an, 'thigh.' + n, connect=True); bone('foot.' + n, an, tip, 'shin.' + n, connect=True, scale='NONE')
    bone('foot.ik.' + n, an, tip, None, False); bone('knee.' + n, kn + Vector((4 * s, 0, 0)), kn + Vector((5 * s, 0, 0)), None, False)
    for w, par in (('fingers', 'hand.'), ('toes', 'foot.')):
        for i, (a, b, c) in enumerate(J[w + n]):
            k = f'{w[:-1]}{i}'; bone(f'{k}a.{n}', a, b, par + n); bone(f'{k}b.{n}', b, c, f'{k}a.{n}', connect=True)
for i in range(TN): bone(f'tail{i}', TB + TD * TL * i / TN, TB + TD * TL * (i + 1) / TN, f'tail{i - 1}' if i else 'pelvis', connect=i > 0, scale='FULL' if i else 'NONE')
for i, (a, b, c) in enumerate(ends): bone(f'scarf{i}a', a, b, 'chest', False, scale='NONE'); bone(f'scarf{i}b', b, c, f'scarf{i}a', False, connect=True)
bpy.ops.object.mode_set(mode='OBJECT')

# ------------------------------------------------ weights: Blender's automatic ones, then the few places they get wrong
# They take most of the build's time, so they are kept in weights.npz until the body or the skeleton changes.
import hashlib
t = time.time(); KEPT = os.path.join(HERE, 'weights.npz'); bones_now = repr([(b.name, b.use_deform, [round(v, 4) for v in (*b.head_local, *b.tail_local)]) for b in arm.bones])
mark = hashlib.sha256(np.round(co, 4).tobytes() + bones_now.encode()).hexdigest(); kept = np.load(KEPT) if os.path.exists(KEPT) else None; same = kept is not None and str(kept['mark']) == mark
bpy.ops.object.select_all(action='DESELECT'); skin_o.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_NAME' if same else 'ARMATURE_AUTO'); print('WEIGHTS %.0fs' % (time.time() - t), 'kept' if same else 'new', flush=True)
names = [str(n) for n in kept['names']] if same else [g.name for g in skin_o.vertex_groups]; W = kept['raw'].astype(float) if same else np.zeros((len(co), len(names)))
if not same:
    for v in skin_o.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
raw = W.astype('f4').copy()
bare = W.sum(1) < 1e-4; print('POINTS WITHOUT WEIGHT', int(bare.sum()))
ix = {n: i for i, n in enumerate(names)}
ss = lambda v, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((v - a) / (b - a), 0, 1))
if bare.any():  # give stray points the weights of the nearest good one
    good = np.where(~bare)[0]
    from mathutils import kdtree
    kd = kdtree.KDTree(len(good)); [kd.insert(co[i], int(i)) for i in good]; kd.balance()
    for i in np.where(bare)[0]: W[i] = W[kd.find(co[i])[1]]
W /= W.sum(1, keepdims=True)
# The skull is stiff, or the skin would slide off the eyes: above the throat everything belongs to the head bone.
h = ss(co[:, 2], 7.4 + DZ, 8.9 + DZ) * (np.abs(co[:, 0]) < 7); onehot = np.zeros(len(names)); onehot[ix['head']] = 1
W = W * (1 - h[:, None]) + onehot * h[:, None]
# Limbs own only their own side, and fingers never pull on the forearm.
for i, n in enumerate(names):
    if n[-2:] in ('.L', '.R'): W[:, i] *= ss(co[:, 0] * (1 if n[-1] == 'L' else -1), -1.3, 1.1)  # fades out across the middle, no hard line
    if n[:4] in ('tail',): W[:, i] *= ss(co[:, 1], .2, 1.6)
# The belly belongs to the back, not to the legs and arms, or they pull a crease into it and pinch the waist.
core = 1 - ss(np.sqrt(((co - np.array((0, -.1, 2.9))) / np.array((3.9, 3.2, 3.9))) ** 2 @ np.ones(3)), 1.0, 1.42)
for i, n in enumerate(names):
    if n.split('.')[0] in ('thigh', 'shin', 'uparm', 'forearm', 'clav'): W[:, i] *= 1 - .9 * core
for n, z in (('pelvis', 1.0), ('spine', 3.4), ('chest', 5.6)): W[:, ix[n]] += .05 * core * np.exp(-((co[:, 2] - z) / 1.5) ** 2)
W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
# Relax the weights over the skin, so a bend spreads through the flesh and does not crease at one ring.
ed = np.empty(len(skin_o.data.edges) * 2, dtype=int); skin_o.data.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
deg = np.bincount(ed.ravel(), minlength=len(co))[:, None].astype(float); hold = (1 - ss(near, 1.6, 3.2))[:, None]  # hands and feet keep theirs sharp
def relax(W, ed, times, hold=None):
    """Every point takes the average of its neighbours, again and again. Only the bones in use and the points that move."""
    both = np.concatenate([ed, ed[:, ::-1]]); both = both[np.argsort(both[:, 0], kind='stable')]
    if hold is not None: both = both[hold[both[:, 0], 0] < 1]
    who, first, count = np.unique(both[:, 0], return_index=True, return_counts=True); nb = both[:, 1]; k = 0 if hold is None else hold[who].astype('f4')
    cols = np.where(W[np.unique(nb)].max(0) > 1e-5)[0]; X = W[:, cols].astype('f4')
    n = count[:, None].astype('f4'); parts = np.array_split(np.arange(len(cols)), max(1, (os.cpu_count() or 4) - 2))
    def some(c):   # numpy lets go of Python's lock, so the bones can be shared out over the processor
        Y = X[:, c].copy()
        for _ in range(times): Y[who] = Y[who] * k + np.add.reduceat(Y[nb], first, axis=0) / n * (1 - k)
        return c, Y
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(len(parts)) as pool:
        for c, Y in pool.map(some, [p for p in parts if len(p)]): X[:, c] = Y
    W[:, cols] = X; return W
t = time.time(); skill = hashlib.sha256(W.astype('f4').tobytes()).hexdigest(); calm = same and 'skill' in kept and str(kept['skill']) == skill; W = kept['soft'].astype(float) if calm else relax(W, ed, 110, hold); print('RELAX %.0fs' % (time.time() - t), flush=True)
if not calm: np.savez_compressed(KEPT, mark=mark, skill=skill, names=names, raw=raw, soft=W.astype('f4'))
# The jaw: everything under the smile, sharp at the lips and soft past their corners, fading into the throat.
hx, below = np.abs(co[:, 0]), HZ + K * (.075 * (co[:, 0] / K) ** 2 - 2.45) - co[:, 2]; soft = .02 + 1.5 * ss(hx, WIDE - .5, WIDE + .9)
j = np.where(below > soft, 1, np.where(below < -soft, 0, ss(below, -soft, soft))) * ss(-co[:, 1], -1.6, .8) * h
j *= 1 - ss(hx, .3 * WIDE, WIDE) * (1 - .55 * ss(below, 0, 1.7))   # the corners stay where they are, so the open mouth is round
W[:, ix['jaw']] = 0; W /= np.maximum(W.sum(1, keepdims=True), 1e-6); W *= (1 - j[:, None]); W[:, ix['jaw']] = j
order = np.argsort(-W, axis=1)[:, 10:]; np.put_along_axis(W, order, 0, axis=1); W /= W.sum(1, keepdims=True)
for g in list(skin_o.vertex_groups): skin_o.vertex_groups.remove(g)
def put(o, names, W):
    for i, n in enumerate(names):
        g = o.vertex_groups.new(name=n); w = np.round(W[:, i], 3); at = np.where(w > 0)[0]
        if not len(at): continue
        at = at[np.argsort(w[at], kind='stable')]; v, first = np.unique(w[at], return_index=True)
        for k, some in zip(v, np.split(at, first[1:])): g.add(some.tolist(), float(k), 'REPLACE')
put(skin_o, names, W)
m = skin_o.modifiers[0]; m.use_deform_preserve_volume = True
cs = skin_o.modifiers.new('flesh', 'CORRECTIVE_SMOOTH'); cs.factor = .5; cs.iterations = 12; cs.smooth_type = 'LENGTH_WEIGHTED'; cs.rest_source = 'ORCO'
# The lips are a sharp edge on purpose, so the smoothing leaves them alone.
lips = ss(np.abs(below), .3, .9) * (hx < WIDE + .8) + (hx >= WIDE + .8); lips = np.where(co[:, 1] < 0, np.minimum(lips, ss(np.abs(below + .4), .9, 1.5) * (hx < WIDE + .8) + (hx >= WIDE + .8)), 1)
put(skin_o, ['soft flesh'], lips[:, None]); cs.vertex_group = 'soft flesh'
# A mouth that can turn down: at 1 the smile is a frown, at about .55 a straight line.
bend = K * .135 * np.minimum(hx / K, 3.4) ** 2 * (1 - ss(np.abs(below), .7, 2.6)) * (1 - ss(hx, WIDE + .2, WIDE + 1.9)) * ss(-co[:, 1], 0, 1.6)
skin_o.shape_key_add(name='rest'); frown = skin_o.shape_key_add(name='frown'); moved = co.copy(); moved[:, 2] -= bend - .3 * bend.max() * (1 - ss(np.abs(below), .7, 2.6)) * (1 - ss(hx, WIDE + .2, WIDE + 1.9)) * ss(-co[:, 1], 0, 1.6)
frown.data.foreach_set('co', moved.ravel()); frown.value = 0

# The scarf copies the skin under it, so it never cuts in; its two ends hang on their own small bones.
sc = np.array([v.co for v in scarf.data.vertices]); kd = __import__('mathutils').kdtree.KDTree(len(co))
for i, p in enumerate(co): kd.insert(p, i)
kd.balance(); SW = np.array([W[kd.find(p)[1]] for p in sc]); limbs = [i for i, n in enumerate(names) if n.split('.')[0] in ('uparm', 'forearm', 'clav')]
SW[:, limbs] *= .35; SW[:, ix['head']] *= .5; SW /= SW.sum(1, keepdims=True); sn = names + ['scarf0a', 'scarf0b', 'scarf1a', 'scarf1b']; SW = np.hstack([SW, np.zeros((len(sc), 4))])
# neighbours share weights here too
ed2 = np.empty(len(scarf.data.edges) * 2, dtype=int); scarf.data.edges.foreach_get('vertices', ed2); ed2 = ed2.reshape(-1, 2); dg2 = np.bincount(ed2.ravel(), minlength=len(sc))[:, None].astype(float)
SW = relax(SW, ed2, 60)
def seg(p, a, b):
    a, b = np.array(a), np.array(b); t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(p - (a + t[:, None] * (b - a)), axis=1)
dist = np.stack([np.minimum(seg(sc, a, b), seg(sc, b, c)) for a, b, c in ends], 1); which = dist.argmin(1)
for i, (a, b, c) in enumerate(ends):
    mine = which == i; loose = ss(-sc[:, 2], -(a.z + .1), -(a.z - .7)) * (sc[:, 1] < -2.0) * mine; low = ss(-sc[:, 2], -(b.z + .5), -(b.z - .5))
    SW *= (1 - loose[:, None]); SW[:, len(names) + 2 * i] += loose * (1 - low); SW[:, len(names) + 2 * i + 1] += loose * low
put(scarf, sn, SW); scarf.parent = rig; m = scarf.modifiers.new('rig', 'ARMATURE'); m.object = rig; m.use_deform_preserve_volume = True
arm.bones['scarf0a'].use_deform = arm.bones['scarf0b'].use_deform = arm.bones['scarf1a'].use_deform = arm.bones['scarf1b'].use_deform = True


def carry(o, b):
    bpy.context.view_layer.update(); w = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = b; bpy.context.view_layer.update(); o.matrix_world = w


for n in 'LR': carry(eyes[n], 'eye.' + n); carry(lids_[n], 'lid.' + n)
for o in glints: carry(o, 'head')
carry(tongue, 'jaw')


# ------------------------------------------------ IK on both arms and both legs
def pole_angle(base, tip, pole):
    n = (tip.tail_local - base.head_local).cross(pole - base.head_local); axis = base.tail_local - base.head_local; v = n.cross(axis); u = base.matrix_local.col[0].to_3d().normalized()
    a = u.angle(v); return -a if u.cross(v).angle(axis) < 1 else a


P = rig.pose.bones
for n in 'LR':
    for a, b, h, ik, pl in (('uparm.', 'forearm.', 'hand.', 'hand.ik.', 'elbow.'), ('thigh.', 'shin.', 'foot.', 'foot.ik.', 'knee.')):
        c = P[b + n].constraints.new('IK'); c.target = c.pole_target = rig; c.subtarget = ik + n; c.pole_subtarget = pl + n; c.chain_count = 2; c.use_stretch = True
        c.pole_angle = pole_angle(arm.bones[a + n], arm.bones[b + n], arm.bones[pl + n].head_local)
        P[a + n].ik_stretch = P[b + n].ik_stretch = .06
        r = P[h + n].constraints.new('COPY_ROTATION'); r.target = rig; r.subtarget = ik + n
for b in P: b.rotation_mode = 'QUATERNION'
# How far the rest pose moves when IK switches on: should be nothing at all.
bpy.context.view_layer.update()
for n in 'LR':
    for b in ('forearm.', 'shin.'): print('IK REST ERROR', b + n, round((P[b + n].head - arm.bones[b + n].head_local).length, 3), round((P[b + n].tail - arm.bones[b + n].tail_local).length, 3))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'moko_rig.blend'), compress=True)
print('BUILT %.0fs, bones %d' % (time.time() - T0, len(arm.bones)))
# a quick look at the resting body
if 'look' in sys.argv: S.cycles.samples = 24
S.render.resolution_x, S.render.resolution_y = 700, 700; CAM.data.ortho_scale = 34
for nm, loc, rot in () if 'look' not in sys.argv else (('front', (0, -80, 4), (90, 0, 0)), ('side', (55, -58, 4), (90, 0, 43.5))):
    CAM.location = loc; CAM.rotation_euler = [math.radians(v) for v in rot]; S.render.filepath = os.path.join(HERE, f'rest_{nm}.png'); t = time.time(); bpy.ops.render.render(write_still=True); print('LOOK %.1fs' % (time.time() - t))
