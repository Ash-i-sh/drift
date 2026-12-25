"""Every move of the skinned Moko, without a rope: Drift draws its own.

    blender --background --factory-startup --python moves.py -- stills OUT clip:t clip:t ...    quick looks
    blender --background --factory-startup --python moves.py -- render OUT clip clip ...        the real pictures
    blender --background --factory-startup --python moves.py -- anchors OUT clip clip ...       only the points, in seconds
    blender --background --factory-startup --python moves.py -- fill OUT clip ...               goes on after a stop
    blender --background --factory-startup --python moves.py -- head OUT                        his face for the notch

Each picture comes with its anchors in <clip>.json, in body units with y pointing down as Drift has it: where the fist
holds the rope (grip), the free hand (carry), and where the head is and how it leans (head-x, head-y, head-a), so hats,
headphones and food land on him. Everything loose (tail, legs, idle arm, scarf) follows what the body did a moment ago,
further back the further out it sits. That delay is what makes it read as one soft body.
Rope moves are made holding on with his left hand and mirrored when packed, so his free hand is on the side he faces."""
import bpy, bmesh, json, math, os, sys, time
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); MODE, OUT, *WANT = sys.argv[sys.argv.index('--') + 1:]
READY = os.path.join(HERE, 'moko_acts.blend'); KNOWN = os.path.exists(READY) and MODE != 'prepare'   # everything below that is slow to make, made once
bpy.ops.wm.open_mainfile(filepath=READY if KNOWN else os.path.join(HERE, 'moko_rig.blend'))
S = bpy.context.scene; rig = bpy.data.objects['moko rig']; P = rig.pose.bones; B = rig.data.bones
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = kind; prefs.refresh_devices()
        if any(d.type == kind for d in prefs.devices): break
    except TypeError: pass
for d in prefs.devices: d.use = d.type != 'CPU'
S.cycles.device = 'GPU'
ARM, GZ, HZ, K = 10.0, 18.5, 11.05, .94
R = math.radians; TAU = 2 * math.pi
rest = {b.name: b.matrix_local.to_quaternion() for b in B}
sin = lambda t, lag=0, h=1: math.sin(TAU * (t * h - lag))
rx, ry, rz = (lambda a: Quaternion((1, 0, 0), R(a))), (lambda a: Quaternion((0, 1, 0), R(a))), (lambda a: Quaternion((0, 0, 1), R(a)))
V = lambda *a: Vector(a)
lerp = lambda a, b, k: a + (b - a) * k
update = lambda: bpy.context.view_layer.update()
head = lambda b: P[b].head.copy()


def curve(keys, t):
    """A looping value through (time, value) points with soft starts and stops."""
    t %= 1; keys = sorted((a % 1, v) for a, v in keys); ks = [(keys[-1][0] - 1, keys[-1][1])] + keys + [(keys[0][0] + 1, keys[0][1])]
    for (a, u), (b, v) in zip(ks, ks[1:]):
        if a <= t <= b: q = (t - a) / max(1e-6, b - a); return u + (v - u) * q * q * (3 - 2 * q)


def blink(t, *at): return max(curve([(a - .045, 0), (a, 1), (a + .015, 1), (a + .08, 0)], t) for a in at) if at else 0


def fk(name, q, stretch=1.0, plump=1.0):
    """Turns a bone by q, given in the body's own axes (x right, y back, z up), carried by its parent."""
    r = rest[name]; P[name].rotation_quaternion = r.inverted() @ q @ r; k = plump / math.sqrt(stretch); P[name].scale = (k, stretch, k)


def place(name, pos, q): P[name].matrix = Matrix.Translation(pos) @ (q @ rest[name]).to_matrix().to_4x4()
def point(name, pos): P[name].matrix = Matrix.Translation(pos) @ rest[name].to_matrix().to_4x4()
def follow(n, limb, k): P[limb + n].constraints['Copy Rotation'].influence = k


def curl(limb, n, bends):
    """Curls each finger or toe towards the palm: bends is a pair (first joint, second joint) for each of the five."""
    for i, (a, b) in enumerate(bends):
        for j, deg in (('a', a), ('b', b)):
            k = f'{limb}{i}{j}.{n}'; e = (B[k].tail_local - B[k].head_local).normalized(); fk(k, Quaternion(e.cross(Vector((0, -1, 0))).normalized(), R(deg)))


GRIP = [(78, 95), (66, 84), (72, 92), (66, 84), (78, 95)]; LOOSE = [(12, 22), (10, 20), (10, 18), (12, 20), (16, 24)]
OPEN = [(-10, 4), (-12, 2), (-12, 2), (-12, 2), (-10, 4)]; PINCH = [(44, 58), (40, 52), (36, 46), (46, 60), (58, 70)]; TOES = [(66, 78), (54, 66), (58, 70), (54, 66), (66, 78)]; FLAT = [(4, 6)] * 5
mixb = lambda a, b, k: [(lerp(u[0], v[0], k), lerp(u[1], v[1], k)) for u, v in zip(a, b)]
wave5 = lambda base, t, lag, a=9: [(u + a * sin(t, lag + .03 * i), v + 1.3 * a * sin(t, lag + .06 + .03 * i)) for i, (u, v) in enumerate(base)]


T0 = time.time()
mouth = next(o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys).data.shape_keys.key_blocks['frown']
def face(jaw=0., lids=0., squint=0., eye=(0., 3.), frown=0.):
    fk('jaw', rx(jaw)); mouth.value = frown; bpy.data.objects['tongue'].hide_render = jaw < 4 or frown > .2
    for n in 'LR': fk('lid.' + n, rx(-50 + squint + (105 - squint) * min(1, lids))); fk('eye.' + n, rz(eye[0]) @ rx(eye[1]))


def tail(bend, lift): [fk(f'tail{i}', ry(bend(i)) @ rx(lift(i))) for i in range(7)]


# ---------------------------------------------------------------- what he uses
def paint(name, color, rough=.35, coat=.4, glow=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c = tuple(((int(color[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(color[i:i + 2], 16) > 10 else int(color[i:i + 2], 16) / 3294.6 for i in (1, 3, 5)) + (1,)
    b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = glow; return m


def solid(name, mats, shapes):
    """One thing made of round shapes and rounded blocks: (kind, material, place, size, turn)."""
    whole = bmesh.new()
    for kind, mat, pos, size, turn in shapes:
        bm = bmesh.new()
        if kind == 'ball': bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1)
        elif kind == 'bead': bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1)
        elif kind == 'disc': bmesh.ops.create_cone(bm, cap_ends=True, segments=56, radius1=1, radius2=1, depth=2)
        else: bmesh.ops.create_cube(bm, size=2)
        for v in bm.verts: v.co = Vector([a * b for a, b in zip(v.co, size)])
        if kind == 'card': bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 1e-4], offset=.75, segments=8, affect='EDGES', profile=.5)
        if kind not in ('ball', 'bead'): e = [e for e in bm.edges if e.calc_face_angle(0) > 1]; bmesh.ops.bevel(bm, geom=e, offset=min(size) * .55, segments=5, affect='EDGES', profile=.6)
        for v in bm.verts: v.co = turn @ v.co + Vector(pos)
        for f in bm.faces: f.material_index = mat; f.smooth = True
        one = bpy.data.meshes.new('one'); bm.to_mesh(one); bm.free(); whole.from_mesh(one); bpy.data.meshes.remove(one)
    me = bpy.data.meshes.new(name); whole.to_mesh(me); whole.free(); o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    o.hide_render = True; return o


def headphones():
    """Cups against his cheeks, the band over the head behind the eyes. Made on the head in its rest pose."""
    skin = next(o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys); one = Quaternion(); cast = lambda a, b: skin.data and Vector(skin.ray_cast(a, b)[1])
    cy, cz = -.5, HZ + .35; x = cast(V(20, cy, cz), V(-1, 0, 0)).x - .12; top = HZ + 4.75 * K; rim = x + .55; shapes = []
    for s in (1, -1): shapes += [('disc', 1, (s * (x + .1), cy, cz), (2.15, 2.15, .55), ry(90)), ('disc', 0, (s * (x + .85), cy, cz), (2.0, 2.0, .5), ry(90)), ('disc', 2, (s * (x + 1.36), cy, cz), (1.15, 1.15, .1), ry(90))]
    n = 260
    for i in range(n + 1): a = math.pi * i / n; shapes.append(('bead', 0, (math.cos(a) * (rim + .35), cy + 2.0 * math.sin(a), cz + math.sin(a) ** .7 * (top - cz)), (.4, .7, .4), one))
    return solid('headphones', [paint('band', '#5b6cf0'), paint('cushion', '#262b45', .7, 0), paint('ring', '#c9d2ff', .25)], shapes)


thing = lambda name, make: bpy.data.objects.get(name) if KNOWN else make()
PHONES = thing('headphones', headphones); print('PHONES %.1fs' % (time.time() - T0), flush=True)
BERRY = thing('berry', lambda: solid('berry', [paint('berry', '#e8405c', .28, .8), paint('leaf', '#5da63f', .6, .1)], [('ball', 0, (0, 0, 0), (1.15, 1.15, 1.2), Quaternion())] + [('ball', 1, (.55 * math.cos(a), .55 * math.sin(a), 1.08), (.62, .26, .12), rz(math.degrees(a)) @ ry(18)) for a in (0, 1.26, 2.51, 3.77, 5.03)]))
PAD = thing('pad', lambda: solid('pad', [paint('pad', '#3b4468', .32, .6), paint('screen', '#cfe6ff', .2, .3, .55), paint('mark', '#85e6ca', .4, .3, .15)], [('card', 0, (0, 0, 0), (2.75, .2, 3.5), Quaternion()), ('card', 1, (0, .2, 0), (2.45, .03, 3.15), Quaternion()), ('disc', 2, (0, -.21, .1), (.55, .55, .04), rx(90))]))
def dress(name, t):
    """Puts what the move needs into his hand or on his head, after he has been posed."""
    for o in (PHONES, BERRY, PAD): o.hide_render = True
    update(); H = P['head'].matrix @ B['head'].matrix_local.inverted(); f = P['hand.R']; palm = f.head.lerp(P['finger2a.R'].tail, .95)
    if name == 'music': PHONES.hide_render = False; PHONES.matrix_world = H
    if name == 'eat':
        k = 1. if t < .30 else 0. if t < .84 else min(1, (t - .84) / .12); BERRY.hide_render = k < .05; BERRY.matrix_world = Matrix.Translation(palm + V(.25, -.55, .75)) @ ry(12).to_matrix().to_4x4() @ Matrix.Scale(max(.01, k), 4)
    if name == 'work': PAD.hide_render = False; PAD.matrix_world = Matrix.Translation(palm + V(1.5, .55, 1.9)) @ (rz(-14) @ rx(24) @ ry(-7)).to_matrix().to_4x4()


# ---------------------------------------------------------------- on the rope
def base(t):
    """Hanging and breathing: a slow sway of a few degrees, a look to each side."""
    look = curve([(.06, -17), (.34, -15), (.54, 15), (.86, 13)], t)
    return dict(lean=-33 + 3.2 * sin(t, .10), twist=5 + 6 * sin(t, .20), pitch=0., stretch=1 + .012 * math.cos(TAU * (t - .12)), breath=sin(t, .1, 2), arm=11., reach=.955,
                hip=7 + 4 * sin(t, .2), nod=2.5 * sin(t, .3, 2), tilt=5 - 2.5 * sin(t, .28), look=look, shrug=-7 + 3 * sin(t, .3), jaw=0., lids=blink(t, .42, .93), squint=0.,
                eye=(.5 * curve([(.0, -17), (.28, -15), (.48, 15), (.8, 13)], t), 3.), hand=None, elbow=V(-7, 5, -4), fist=ry(-8 * sin(t, .36)), fingers=wave5(LOOSE, t, .42, 6),
                legs=3.5 * sin(t, .13), kick=.35, tail=0., frown=0.)


def hanging(t, fn):
    at = lambda u: {**base(u), **fn(u)}; o = at(t); late = lambda k, lag: at(t - lag)[k]
    follow('R', 'hand.', 0); follow('L', 'foot.', 0); follow('R', 'foot.', 0); s = o['stretch']
    place('root', V(0, 0, 1), ry(o['lean']) @ rz(o['twist']) @ rx(o['pitch']))
    fk('pelvis', ry(o['hip']) @ rx(-4), s, 1.13); fk('spine', ry(2 - .4 * o['hip']) @ rx(-.8 * o['breath']), s, 1.17 + .01 * o['breath']); fk('chest', ry(1 - .3 * o['hip']) @ rx(-1.2 * o['breath']), 1 + .015 * o['breath'], 1.08)
    fk('clav.L', ry(-24)); fk('clav.R', ry(o['shrug'])); fk('neck', ry(.45 * o['tilt']) @ rx(.4 * o['nod']) @ rz(.35 * o['look']))
    fk('head', ry(.55 * o['tilt']) @ rx(.6 * o['nod']) @ rz(.75 * o['look']))
    wrist = V(0, .62, GZ - .85); update(); fix = wrist - ry(o['arm']) @ V(0, 0, 1) * ARM * o['reach'] - head('uparm.L')
    P['root'].matrix = Matrix.Translation(fix) @ P['root'].matrix; update()
    place('hand.ik.L', wrist, ry(-80)); point('elbow.L', wrist + V(7, 3, -6)); curl('finger', 'L', GRIP)
    sh = head('uparm.R'); lag = .09
    to = sh + ry(.35 * (late('lean', lag) + 33) * 1.6) @ V(-1.2, -1.9, -8.2) if o['hand'] is None else o['hand'](sh, P['head'].matrix @ B['head'].matrix_local.inverted())
    point('elbow.R', sh + o['elbow']); point('hand.ik.R', to) if o['hand'] is None else place('hand.ik.R', to, o['fist'])
    fk('hand.R', o['fist']) if o['hand'] is None else fk('hand.R', ry(0)); follow('R', 'hand.', 0 if o['hand'] is None else 1); curl('finger', 'R', o['fingers'])
    for n, side, off, lag in (('L', 1, V(3.2, -1.8, -6.2), .13), ('R', -1, V(-3.1, -2.6, -5.4), .17)):
        swing = late('lean', lag) * .8 + late('legs', lag); k = o['kick']; o2 = off + V(.5 * k * sin(t, lag), .8 * k * sin(t, lag + .2), 1.5 * k * sin(t, lag + .15 + (.12 if side < 0 else 0)))
        point('foot.ik.' + n, head('thigh.' + n) + ry(swing) @ o2); point('knee.' + n, head('thigh.' + n) + ry(o['lean']) @ V(8 * side, -7, -1))
        fk('foot.' + n, ry(-8 * k * sin(t, lag + .2) + 8 * side) @ rx(10 + 9 * k * sin(t, lag + .24))); curl('toe', n, wave5(LOOSE, t, lag + .3, 8 * k))
    drift = late('lean', .2) + 33 + late('legs', .2) + o['tail']
    if 'free' in o:   # his own actions (acts.py): the free hand goes to a place of its own, as far as k says
        k, off, q = o['free']; follow('R', 'hand.', k); place('hand.ik.R', to.lerp(sh + off, k), q); curl('finger', 'R', o['fingers'])
    tail(lambda i: (2.2 + 1.1 * i) * sin(t, .20 + .055 * i) + drift * (.25 + .07 * i) + (16 if i == 0 else 8 if i < 4 else -20) + (0 if i < 4 else 9 + 5 * (i - 4)) * o.get('quiver', 0), lambda i: -20 if i == 0 else -9 if i < 3 else 3)
    for i in range(2): fk(f'scarf{i}a', ry(24 + 5 * sin(t, .24 + .05 * i) - 3 * i + .7 * drift) @ rx(-5 - 3 * sin(t, .3, 2))); fk(f'scarf{i}b', ry(4 + 7 * sin(t, .33 + .05 * i) + .5 * drift) @ rx(-3 - 4 * sin(t, .4, 2)))
    face(o['jaw'], o['lids'], o['squint'], o['eye'], o['frown'])


still = lambda look=0., pitch=3.: dict(look=look, eye=(.6 * look, pitch))
def free(x, y, z): return lambda sh, H: sh + V(x, y, z)
def at_head(x, y, z): return lambda sh, H: H @ V(x * K, y * K, HZ + z * K)


def sway(t):
    """Not a loop: t runs from trailing far left (0) to far right (1) of a rope that pulls away."""
    s = 2 * t - 1; k = abs(s)
    return dict(lean=-33 + 15 * s, twist=5 + 12 * s, breath=0, stretch=1 + .03 * k, hip=7 + 11 * s, nod=-3 * k, tilt=5 - 9 * s, **still(-14 * s), shrug=-7 + 8 * s, lids=0, jaw=5 * max(0, k - .4),
                fist=ry(0), fingers=mixb(LOOSE, OPEN, k), legs=9 * s, kick=.0, tail=16 * s)


def greet(t):
    w = sin(t, 0, 3)
    return dict(**still(9, 0), tilt=8 + 2.5 * sin(t, .1, 3), nod=-3, jaw=9 + 5 * sin(t, .1, 3), lids=blink(t, .8), hand=free(-8.3 + 1.5 * w, -2.6, 2.5 - .3 * abs(w)), elbow=V(-5, 3, -8),
                fist=ry(104 + 22 * w), fingers=wave5(OPEN, t, .1, 4), shrug=4, kick=.8)


def music(t):
    """Two beats a loop: he sings, dips on each beat and drums the air with his free hand."""
    beat = abs(math.sin(TAU * t)); side = sin(t, .02)
    return dict(lean=-33 + 5 * side, hip=7 - 9 * side, twist=5 + 9 * side, stretch=1.03 - .05 * beat, reach=.965 - .06 * (1 - beat), nod=8 * (1 - beat) - 3, tilt=5 + 9 * side, look=10 * side, eye=(4 * side, 0),
                jaw=curve([(0, 17), (.13, 5), (.25, 15), (.38, 3), (.5, 19), (.66, 8), (.78, 14), (.9, 2)], t), lids=.0 + 1.0 * curve([(.3, 0), (.38, 1), (.62, 1), (.7, 0)], t), squint=6,
                hand=free(-7.0 - .8 * side, -3.8, -1.6 + 2.6 * (1 - beat)), elbow=V(-7, 4, -5), fist=ry(62 + 16 * beat), fingers=wave5(LOOSE, t, .1, 10), shrug=-2 + 7 * (1 - beat), legs=9 * side, kick=1.2)


def eat(t):
    """Up to the mouth, a bite, three chews, and down for the next one."""
    up = curve([(.0, 0), (.2, 1), (.34, 1), (.52, 0), (.9, 0)], t); chew = max(0, curve([(.36, 0), (.42, 1), (.88, 1), (.97, 0)], t)) * abs(math.sin(TAU * 3.0 * t))
    return dict(**still(4, 6 - 8 * up), nod=5 - 7 * up, tilt=6, lids=max(blink(t, .62), .25 * curve([(.4, 0), (.5, 1), (.8, 1), (.95, 0)], t)), jaw=16 * curve([(.08, 0), (.2, 1), (.3, 1), (.36, 0), (.95, 0)], t) + 5.5 * chew,
                hand=lambda sh, H: (sh + V(-3.2, -5.2, -3.6)).lerp(H @ V(-3.1 * K, -5.6 * K, HZ - 4.0 * K), up), elbow=V(-7, 2, -6), fist=ry(lerp(70, 140, up)) @ rx(-20), fingers=PINCH, shrug=-7 + 6 * up)


def nap(t):
    """Fast asleep: the head has sunk, only the breath moves."""
    b = sin(t, .1)
    return dict(lean=-35 + 1.2 * sin(t, .2), hip=5 + 1.5 * b, twist=3, breath=1.7 * b, stretch=1 + .02 * b, reach=.985, nod=19 - 3.5 * b, tilt=12 + 1.5 * b, look=6, eye=(0, 12), lids=1, frown=.42, jaw=1.5 + 1.5 * b, shrug=-12 + 2 * b, kick=.18, fingers=wave5(LOOSE, t, .3, 3))


def work(t):
    """Reading what is on his pad: two lines a loop, now and then a small nod."""
    line = curve([(.0, -1), (.38, 1), (.47, -1), (.86, 1), (.96, -1)], t); nod = curve([(.45, 0), (.53, 1), (.62, 0)], t); s = sin(t, .1)
    return dict(lean=-33 + 1.6 * s, nod=9 + 5 * nod, tilt=6, look=-5 + 4 * line, eye=(8 * line - 3, 13), lids=max(blink(t, .42), .1), jaw=0, frown=.0, squint=8, hand=free(-2.3 + .15 * s, -5.6, -6.0 + .3 * s), elbow=V(-7, 2, -5),
                fist=ry(84), fingers=[(30, 40)] * 4 + [(20, 30)], kick=.35)


def cheer(t):
    """Two pumps of the fist with the whole body behind them."""
    up = .5 - .5 * math.cos(TAU * 2 * t); late = .5 - .5 * math.cos(TAU * 2 * (t - .07))
    return dict(lean=-33 + 4 * sin(t, .1, 2), hip=7 - 8 * late, stretch=.97 + .06 * up, reach=.93 + .04 * up, nod=-8 * up, tilt=4 + 4 * sin(t, .1), look=4, eye=(0, -4), jaw=9 + 11 * up, lids=.0, squint=-4,
                hand=lambda sh, H: sh + V(-6.4, -3.4, -1.4).lerp(V(-8.6, -2.2, 3.4), up), elbow=V(-7, 3, -5), fist=ry(lerp(70, 116, up)), fingers=mixb(GRIP, PINCH, .2), shrug=8 * up, legs=10 * sin(t, .1, 2), kick=2.2)


def worried(t):
    """Cold, scared or nearly out of battery: shoulders up, knees together, a shiver through all of him."""
    j = math.sin(TAU * 7 * t) * (.6 + .4 * sin(t, .1)); dart = curve([(.05, -1), (.38, -1), (.48, 1), (.9, 1)], t)
    return dict(lean=-32 + .9 * j, hip=9 + 1.2 * j, twist=5 + 1.5 * j, reach=.925, nod=5 + .8 * j, tilt=3 + 1.4 * j, look=9 * dart, eye=(13 * dart, 1), jaw=3 + 1.5 * j, frown=.95, squint=-8, lids=blink(t, .43),
                hand=at_head(-4.6 + .1 * j, -5.0, -4.4), elbow=V(-6, -1, -7), fist=ry(122), fingers=PINCH, shrug=15, kick=.3, legs=3 + 1.2 * j)


def aim(t):
    """Not a loop: the free arm points from low (0) to high (1), 10 to 110 degrees from straight down, and he looks along it."""
    a = lerp(10, 110, t); d = V(-math.sin(R(a)), -.22, -math.cos(R(a))).normalized() * 9.7
    return dict(**still(-22, lerp(12, -9, t)), tilt=lerp(1, 9, t), nod=lerp(7, -6, t), breath=0, lids=0, squint=8, hand=lambda sh, H: sh + d, elbow=V(-6, 4, lerp(-3, -9, t)), fist=ry(a), fingers=mixb(FLAT, OPEN, .5), shrug=lerp(-12, 12, t), legs=lerp(-5, 5, t), kick=0)


def climb(t):
    """Hand over hand, seen from the side: the rope is in front of him, so nothing of him ever hides it."""
    DUTY, TOP, PULL = .62, GZ - .4, 7.6; turn = rz(58); BODY = V(-6.7, 3.6, 0); run = lambda u: PULL / DUTY * (u + .55 / (2 * TAU) * math.sin(2 * TAU * (u - .06)))
    def hold(at0, top):
        u = (t - at0) % 1; low = top - (run(at0 + DUTY) - run(at0))
        if u <= DUTY: return top - (run(at0 + u) - run(at0)), 0.
        q = (u - DUTY) / (1 - DUTY); e = q * q * (3 - 2 * q); return low + (top - low) * e + .5 * math.sin(math.pi * q), math.sin(math.pi * q)
    w = sin(t, -.19); follow('R', 'hand.', 1); follow('L', 'foot.', 1); follow('R', 'foot.', 1)   # w: +1 while the left hand is high
    place('root', BODY + V(.35 * sin(t, .1, 2), 0, 5.6 + .8 * sin(t, .14, 2)), turn @ ry(-3 * w) @ rx(-5 + 4 * sin(t, .1, 2)))
    fk('pelvis', ry(9 * w) @ rz(-7 * w), 1 + .06 * sin(t, .2, 2), 1.08); fk('spine', ry(-6 * w) @ rz(5 * w), 1 + .05 * sin(t, .2, 2), 1.1); fk('chest', ry(-7 * w) @ rz(10 * w)); fk('clav.L', ry(-10 * w - 4)); fk('clav.R', ry(-10 * w + 4))
    fk('neck', ry(-3 * w) @ rx(-5) @ rz(-10)); fk('head', ry(4 * w) @ rx(-7 - 3 * sin(t, .36, 2)) @ rz(-17 + 5 * w)); update()
    for n, s, at0, foot0 in (('L', 1, .0, .56), ('R', -1, .5, .06)):
        z, off = hold(at0, TOP); p = V(0, 0, z) + turn @ V(s * (.12 + 1.5 * off), .62 + 1.5 * off, -.85)
        place('hand.ik.' + n, p, turn @ rx(-24 * off) @ ry(-80 * s)); point('elbow.' + n, head('uparm.' + n) + turn @ V(5 * s, 1, -7)); curl('finger', n, mixb(GRIP, OPEN, min(1, 1.5 * off)))
        z, off = hold(foot0, 4.4); point('knee.' + n, head('thigh.' + n) + turn @ V(8 * s, -6, 3)); place('foot.ik.' + n, V(0, 0, z) + turn @ V(s * (.35 + 1.3 * off), .72 + 1.3 * off, .85), turn @ rz(16 * s) @ rx(24 * off)); curl('toe', n, mixb(TOES, OPEN, min(1, 1.5 * off)))
    tail(lambda i: (4 + 1.6 * i) * sin(t, .10 + .06 * i) + (12 if i == 0 else 5 if i < 4 else -12), lambda i: -14 if i == 0 else -5 if i < 3 else 4)
    for i in range(2): fk(f'scarf{i}a', ry(9 * sin(t, .1 + .05 * i)) @ rx(-8 - 6 * sin(t, .38, 2))); fk(f'scarf{i}b', ry(9 * sin(t, .2 + .05 * i)) @ rx(-4 - 7 * sin(t, .5, 2)))
    face(3, 0, 4, (6 + 5 * w, -10))      # no blink: the row goes round and round on a long way up, and he would blink at the same place each time


def dangling(t, wild):
    """Lifted by the pointer, or falling: arms and legs paddle, the tail streams."""
    follow('L', 'hand.', 0); follow('R', 'hand.', 0); follow('L', 'foot.', 0); follow('R', 'foot.', 0); s = sin(t)
    place('root', V(0, 0, 1), ry(5 * wild * s) @ rx(-6 * wild)); fk('pelvis', ry(-7 * wild * sin(t, .1)), 1, 1.05); fk('spine', ry(5 * wild * sin(t, .1)), 1, 1.07); fk('chest', ry(5 * wild * s)); fk('clav.L', ry(-14 * wild)); fk('clav.R', ry(14 * wild))
    fk('neck', ry(-4 * s) @ rx(4)); fk('head', ry(-6 * wild * sin(t, .12)) @ rx(2 + 3 * sin(t, .2, 2)) @ rz(8 * sin(t, .05))); update()
    for n, side, ph in (('L', 1, 0), ('R', -1, .5)):
        a = lerp(62, 118, wild) + lerp(12, 30, wild) * sin(t, ph); sh = head('uparm.' + n); point('elbow.' + n, sh + V(6 * side, 6, -4)); point('hand.ik.' + n, sh + V(side * math.sin(R(a)), -.25, -math.cos(R(a))) * 8.4); fk('hand.' + n, ry(-side * 16 * sin(t, ph + .15))); curl('finger', n, wave5(OPEN, t, ph, 9))
        th = head('thigh.' + n); k = lerp(.6, 1.3, wild); point('knee.' + n, th + V(6 * side, -8, 1)); point('foot.ik.' + n, th + V(side * (2.2 + 1.2 * wild), -2.4 - 1.6 * k * sin(t, ph + .25), -6.6 + 1.5 * k * sin(t, ph))); fk('foot.' + n, ry(6 * side) @ rx(14 * sin(t, ph + .1))); curl('toe', n, wave5(OPEN, t, ph + .2, 10))
    tail(lambda i: (5 + 2.6 * i) * wild * sin(t, .1 + .07 * i) + (8 if i < 3 else -6), lambda i: (-16 if i == 0 else -4) * (1 - wild) + (13 if i < 4 else 6) * wild)
    for i in range(2): fk(f'scarf{i}a', ry(14 * sin(t, .1 + .1 * i)) @ rx(-8 - 58 * wild - 12 * sin(t, .2, 2))); fk(f'scarf{i}b', ry(16 * sin(t, .2 + .1 * i)) @ rx(-6 - 30 * wild - 14 * sin(t, .35, 2)))
    face(lerp(5, 17, wild) + 3 * sin(t, .1, 2), 0, -8, (7 * sin(t, .05), 6))


# ---------------------------------------------------------------- on the floor
SOLE = -8.65    # where the feet stand; packed so that this is Drift's floor
def grounded(t, yaw=0., crouch=0., lean=0., pitch=0., bob=0., hip=0., nod=0., tilt=0., look=0., arms=None, fingers=(LOOSE, LOOSE), fists=None, feet=None, jaw=0., lids=0., squint=0., eye=(0, 3), shrug=0., wag=1., lift=0., wide=2.9, press=1.):
    """Standing on both feet. arms: a place for each hand (left, right) from its shoulder; feet: (forward, up) for each foot."""
    turn = rz(yaw); [follow(n, k, 1) for n in 'LR' for k in ('hand.', 'foot.')]
    place('root', V(0, 0, 1 - 1.0 - crouch + bob) + turn @ V(0, .35 * crouch, 0), turn @ ry(lean) @ rx(pitch)); br = sin(t, .1, 2)
    fk('pelvis', ry(hip), 1 * press, 1.05); fk('spine', ry(-.5 * hip) @ rx(-.7 * br), (1 + .008 * br) * press, 1.07); fk('chest', ry(-.5 * hip) @ rx(-1.1 * br), (1 + .012 * br) * press); fk('clav.L', ry(-shrug)); fk('clav.R', ry(shrug))
    fk('neck', ry(.45 * tilt) @ rx(.4 * nod) @ rz(.4 * look)); fk('head', ry(.55 * tilt) @ rx(.6 * nod) @ rz(.7 * look)); update()
    arms = arms or (V(3.3, -1.2, -7.6), V(-3.3, -1.2, -7.6)); fists = fists or (ry(-6), ry(6)); feet = feet or ((0, 0), (0, 0)); hang = (rest['hand.ik.L'], rest['hand.ik.R'])
    for i, (n, s) in enumerate((('L', 1), ('R', -1))):
        sh = head('uparm.' + n); point('elbow.' + n, sh + turn @ V(7 * s, 6, -3)); place('hand.ik.' + n, sh + turn @ arms[i], turn @ ry(-80 * s if arms[i].z < 0 else 0) @ ry(0) @ fists[i] if False else turn @ fists[i]); curl('finger', n, fingers[i])
        f, up = feet[i]; point('knee.' + n, head('thigh.' + n) + turn @ V(6 * s, -9, 2)); place('foot.ik.' + n, V(0, 0, SOLE + 1.0 + up) + turn @ V(wide * s, -f - .2, 0), turn @ rz(16 * s) @ rx(-66 + 9 * min(2.5, up))); curl('toe', n, FLAT)
    tail(lambda i: wag * (3.5 + 1.8 * i) * sin(t, .15 + .055 * i) + (22 if i == 0 else 13 if i < 4 else -16), lambda i: (10 if i == 0 else 7 if i < 4 else -3) + lift)
    for i in range(2): fk(f'scarf{i}a', ry(4 * sin(t, .24 + .05 * i)) @ rx(-5 - pitch * .6 - 2 * br)); fk(f'scarf{i}b', ry(5 * sin(t, .33 + .05 * i)) @ rx(-3 - 2 * br))
    face(jaw, lids, squint, eye)


DOWN = (ry(74), ry(-74))   # a hanging hand: the arm in the rest pose points sideways
def idle(t):
    look = curve([(.06, -14), (.34, -12), (.54, 13), (.86, 11)], t); w = sin(t, .05)
    grounded(t, hip=2.5 * w, lean=-1.2 * w, tilt=2 * w, look=look, eye=(.6 * curve([(.0, -14), (.28, -12), (.48, 13), (.8, 11)], t), 3), lids=blink(t, .42, .93), fists=DOWN, fingers=(wave5(LOOSE, t, .1, 4), wave5(LOOSE, t, .3, 4)),
             arms=(V(2.7, -1.4, -7.9 + .15 * sin(t, .1, 2)), V(-2.7, -1.4, -7.9 + .15 * sin(t, .1, 2))))


def run(t):
    """Two steps a loop, seen a little from the side he runs to. Drift moves him on by 4.6 * 5.2 = 23.92 units in one loop, so a planted foot goes back by exactly that much, or he slides. Between two steps he is in the air."""
    YAW, DUTY = 60, .32; stride = 23.92 / math.sin(R(YAW)); far = stride * DUTY / 2; swing = -stride * (1 - DUTY) * .4
    def leg(ph):
        u = (t + ph) % 1
        if u < DUTY: return far - stride * u, 0.
        q = (u - DUTY) / (1 - DUTY); e = q * q * (3 - 2 * q); return far * (2 * e - 1) + swing * (q * (1 - q) ** 2 - q * q * (1 - q)), 3.6 * math.sin(math.pi * q) ** .9 * (1.2 - .45 * q)
    a = sin(t, -.21); arm = lambda s, k: V(s * 3.0, -1.6 - 4.6 * k, -5.0 + 1.6 * abs(k))
    grounded(t, yaw=YAW, crouch=1.2, pitch=15, bob=1.05 * sin(t, .57, 2), hip=6 * sin(t, -.18), nod=-13 + 3 * sin(t, .72, 2), tilt=3 * a, look=-14, feet=(leg(0), leg(.5)), arms=(arm(1, -a), arm(-1, a)), fists=(ry(30), ry(-30)), fingers=(PINCH, PINCH), jaw=8 + 3 * sin(t, .62, 2), wag=1.3, lift=9, wide=1.6, eye=(-6, 2))


def cheerup(t):
    up = .5 - .5 * math.cos(TAU * 2 * t)
    grounded(t, crouch=1.3 * (1 - up), bob=0, nod=-7 * up, tilt=4 * sin(t), arms=(V(6.0, -2.6, 5.2 + 1.6 * up), V(-6.0, -2.6, 5.2 + 1.6 * up)), fists=(ry(-52), ry(52)), fingers=(OPEN, OPEN), shrug=16, jaw=10 + 10 * up, squint=-4, eye=(0, -3), lids=0)


POSES = {
    'crouch': dict(crouch=3.4, pitch=16, nod=-14, arms=(V(3.4, -4.6, -6.0), V(-3.4, -4.6, -6.0)), fists=DOWN, wide=3.6),
    'reach': dict(yaw=22, lean=5, look=12, nod=-9, tilt=8, arms=(V(4.6, -2.8, 7.6), V(-3.0, -1.2, -7.4)), fists=(ry(-66), ry(-74)), fingers=(OPEN, LOOSE), shrug=10, jaw=5, eye=(6, -9)),
    'punch': dict(yaw=52, lean=0, pitch=12, nod=-9, arms=(V(1.0, -9.3, .4), V(-3.6, -2.0, -3.4)), fists=(rz(-80), ry(-20)), fingers=(GRIP, GRIP), feet=((-2.6, 0), (3.2, 0)), jaw=12, squint=22, crouch=1.4),
    'wind': dict(yaw=46, pitch=-9, nod=4, arms=(V(5.0, 5.2, 1.5), V(-2.0, -6.8, -1.0)), fists=(rz(50), rz(80)), fingers=(GRIP, OPEN), feet=((3.0, 0), (-2.4, 0)), jaw=3, squint=22, crouch=1.0),
    'offer': dict(yaw=20, look=4, tilt=4, arms=(V(4.6, -7.4, -2.2), V(-2.9, -1.4, -7.6)), fists=(rz(-50) @ rx(-40), ry(-74)), fingers=(FLAT, LOOSE), jaw=6, eye=(4, 5)),
    'sneak': dict(yaw=46, crouch=2.8, pitch=20, nod=-20, arms=(V(2.6, -6.0, -2.6), V(-2.6, -4.2, -3.8)), fists=(ry(20) @ rx(-40), ry(-20) @ rx(-40)), fingers=(LOOSE, LOOSE), feet=((3.2, 1.2), (-2.4, 0)), squint=18, eye=(9, 2)),
}

# name: (kind, pictures, pictures a second, pose(t))   kind: rope = holds the rope and is mirrored when packed
rope = lambda fn: (lambda t: hanging(t, fn))
CLIPS = {
    'hang': ('rope', 40, 11, rope(lambda t: {})), 'sway': ('rope', 13, 0, rope(sway)), 'aim': ('rope', 10, 0, rope(aim)), 'greeting': ('rope', 20, 15, rope(greet)), 'music': ('rope', 28, 25, rope(music)),
    'eat': ('rope', 28, 12, rope(eat)), 'nap': ('rope', 20, 6, rope(nap)), 'work': ('rope', 28, 12, rope(work)), 'cheer': ('rope', 20, 16, rope(cheer)), 'worried': ('rope', 28, 14, rope(worried)),
    'climb': ('rope', 20, 20, climb), 'drag': ('free', 16, 14, lambda t: dangling(t, .25)), 'air': ('free', 14, 18, lambda t: dangling(t, 1.)),
    'idle': ('floor', 28, 8, idle), 'walk': ('floor', 24, 0, run), 'pose-cheer': ('floor', 14, 14, cheerup),
    **{'pose-' + k: ('floor', 1, 0, (lambda v: lambda t: grounded(0, **{'arms': None, **v}))(v)) for k, v in POSES.items()},
}
exec(compile(open(os.path.join(HERE, 'acts.py'), encoding='utf-8').read(), 'acts.py', 'exec'), globals()); CLIPS.update(ACTS)   # what only he does
SPREAD = {'sway', 'aim', 'land'}   # first and last picture are the two ends, not neighbours in a loop
moment = lambda name, i: i / (CLIPS[name][1] - 1) if name in SPREAD else i / CLIPS[name][1]


def anchors(kind):
    """Where Drift needs to know him, in body units: x to the right, y down."""
    update(); H = P['head'].matrix @ B['head'].matrix_local.inverted(); c = H @ V(0, -2.0, HZ); up = H.to_3x3() @ V(0, 0, 1); floor = (-9.4 - SOLE) if kind == 'floor' else 0
    n = 'R' if kind == 'rope' else 'L'; f = P['hand.' + n]; palm = f.head.lerp(P[f'finger2a.{n}'].tail, .8)
    out = {'head-x': c.x, 'head-y': -c.z - floor, 'head-a': math.degrees(math.atan2(up.x, up.z)), 'carry-x': palm.x, 'carry-y': -palm.z - floor}
    sh = P['uparm.' + n].head; out.update({'shoulder-x': sh.x, 'shoulder-y': -sh.z - floor})
    if kind == 'rope': out.update({'grip-x': 0., 'grip-y': -GZ + .2})
    return {k: round(v, 3) for k, v in out.items()}


cam = S.camera; cam.rotation_euler = (R(90), 0, 0); S.cycles.use_denoising = True; S.render.use_persistent_data = True; os.makedirs(OUT, exist_ok=True)
def view(kind, ppu, name=''):
    x, y, w, h = VIEWS.get(name) or {'rope': (-3.6, 4.6, 34, 36), 'free': (0, 2.6, 30, 34), 'floor': (0, 4.4, 32, 30)}[kind]; cam.location = (x, -80, y); cam.data.ortho_scale = max(w, h); S.render.resolution_x, S.render.resolution_y = round(w * ppu), round(h * ppu); return x - w / 2, -(y + h / 2)


T0 = time.time()
# Posing asks for the skeleton many times. The skin does not have to follow each time: hidden here, it is still in every picture.
for o in bpy.data.objects:
    if o.type == 'MESH' and MODE != 'head': o.hide_viewport = True
if MODE == 'prepare':
    bpy.ops.wm.save_as_mainfile(filepath=READY, compress=False); print('PREPARED')
elif MODE == 'stills':
    KNOWN or bpy.ops.wm.save_as_mainfile(filepath=READY, compress=False)
    # Works through what is asked for and through the lines of todo.txt, which may grow meanwhile. acts.py is read again when it has changed. It ends when nothing is left.
    TODO = os.path.join(os.path.dirname(HERE), 'todo.txt'); i = 0; KNOWN = True; ACTS_PY = os.path.join(HERE, 'acts.py'); stamp = os.path.getmtime(ACTS_PY); LOW = int(os.environ.get('SAMPLES', 10)); FINE = float(os.environ.get('PPU', 10))
    lines = lambda: [w for l in open(TODO, encoding='utf-8') for w in l.split('#')[0].split()] if os.path.exists(TODO) else WANT
    while i < len(lines()):
        spec = lines()[i]; i += 1; t1 = time.time()
        if os.path.getmtime(ACTS_PY) != stamp:
            stamp = os.path.getmtime(ACTS_PY); plain_again()
            try: exec(compile(open(ACTS_PY, encoding='utf-8').read(), 'acts.py', 'exec'), globals()); CLIPS.update(ACTS); print('READ AGAIN', flush=True)
            except Exception as e: print('acts.py is broken, going on with the old one:', repr(e), flush=True)
        try:
            name, t = spec.split(':'); kind, n_, fps_, pose = CLIPS[name]; t = float(t[:-1]) * fps_ / n_ if t[-1] == 's' else float(t); S.cycles.samples = LOW; pose(t); dress(name, t); view(kind, FINE, name)
            t2 = time.time(); S.render.filepath = os.path.join(OUT, f'{i:02d}-{name}-{t * n_ / (fps_ or 1):.2f}.png'); bpy.ops.render.render(write_still=True); print('%s posed %.1fs rendered %.1fs' % (spec, t2 - t1, time.time() - t2), flush=True)
        except Exception as e: print('BROKEN', spec, repr(e), flush=True)
    WANT = lines()
    print('STILLS %d in %.0fs' % (len(WANT), time.time() - T0))
elif MODE == 'work':
    # Works through jobs.txt, which may grow meanwhile: "Q row 3 7 9" quick looks into looks2, "F row 0-63" real pictures into OUT, "J row" the anchors.
    # Quick looks go first. acts.py and device.txt are read again when they have changed. It ends when nothing has been left to do for a while, or at END.
    HOME = os.path.dirname(HERE); JOBS = os.path.join(HOME, 'jobs.txt'); ACTS_PY = os.path.join(HERE, 'acts.py'); DEV = os.path.join(HOME, 'device.txt'); stamp = os.path.getmtime(ACTS_PY); PPU = 8; done = set(); idle_since = None
    def todo():
        for ln, l in enumerate(open(JOBS, encoding='utf-8')):
            w = l.split('#')[0].split()
            if not w: continue
            if w[0] == 'J' or w[0] == 'END': yield w[0], w[1] if len(w) > 1 else '', -1, ln; continue
            for x in w[2:]:
                a, _, b = x.partition('-')
                for i in range(int(a), int(b or a) + 1): yield w[0], w[1], i, ln
    while True:
        left = [j for j in todo() if j not in done]
        if not left:
            idle_since = idle_since or time.time()
            if time.time() - idle_since > 240: break
            time.sleep(1); continue
        idle_since = None; job = min(left, key=lambda j: 'QJFE'.index(j[0][0])); kind_, name, i, ln = job; done.add(job)
        if kind_ == 'END': break
        if os.path.getmtime(ACTS_PY) != stamp:
            stamp = os.path.getmtime(ACTS_PY)
            try: plain_again(); exec(compile(open(ACTS_PY, encoding='utf-8').read(), 'acts.py', 'exec'), globals()); CLIPS.update(ACTS); print('READ AGAIN', flush=True)
            except Exception as e: print('acts.py is broken, going on with what there is:', repr(e), flush=True)
        try:
            S.cycles.device = open(DEV).read().strip(); kind, n, fps, pose = CLIPS[name]; left_, top_ = view(kind, PPU, name); t1 = time.time()
            if kind_ == 'J':
                doc = dict(kind=kind, fps=fps, ppu=PPU, left=left_, top=top_ + ((-9.4 - SOLE) * -1 if kind == 'floor' else 0), frames=[]); slip = 0
                for i in range(n):
                    pose(moment(name, i)); doc['frames'].append(anchors(kind))
                    if kind == 'rope': slip = max(slip, (P['forearm.L'].tail - P['hand.ik.L'].head).length)
                json.dump(doc, open(os.path.join(OUT, name + '.json'), 'w')); print('POINTS %s %d, slip %.2f, %.0fs' % (name, n, slip, time.time() - t1), flush=True); continue
            pose(moment(name, i)); dress(name, moment(name, i)); S.cycles.samples = 72 if kind_ == 'F' else 12; S.render.filepath = os.path.join(OUT if kind_ == 'F' else os.path.join(HOME, 'looks2'), f'{name}-{i:02d}.png')
            bpy.ops.render.render(write_still=True); print('%s %s %d in %.1fs' % (kind_, name, i, time.time() - t1), flush=True)
        except Exception as e: print('BROKEN', job, repr(e), flush=True)
    print('WORK DONE %d in %.0fs' % (len(done), time.time() - T0), flush=True)
elif MODE == 'head':
    # The head alone: the skin above the throat, cut where the chin hides it. Same size and middle as the head hats are drawn for.
    skin = next(o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys); PPU = 26
    for n in P: n.rotation_quaternion = (1, 0, 0, 0)
    for lid, name in ((0, 'head'), (1, 'head-shut')):
        face(0, lid, 0, (0, 2)); update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(skin.evaluated_get(dg)); bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < HZ - 3.9 or v.co.z < HZ - 2.7 and math.hypot(v.co.x, v.co.y - .6) < 3.3], context='VERTS'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('head only', me); S.collection.objects.link(o)
        for x in bpy.data.objects:
            if x.type == 'MESH': x.hide_render = not (x is o or x.name.startswith(('eye', 'lid', 'glint')))
        w, h = 14.5, 13.0; cam.location = (0, -80, HZ + .4); cam.data.ortho_scale = w; S.render.resolution_x, S.render.resolution_y = round(w * PPU), round(h * PPU); S.cycles.samples = 96
        S.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
        if not lid:
            # The headphones for this face: his head only hides what is behind it.
            for x in bpy.data.objects:
                if x.type == 'MESH' and not x.hide_render: x.is_holdout = True
            PHONES.hide_render = False; PHONES.matrix_world = Matrix(); S.render.filepath = os.path.join(OUT, 'headphones.png'); bpy.ops.render.render(write_still=True); PHONES.hide_render = True
            for x in bpy.data.objects: x.is_holdout = False
        bpy.data.objects.remove(o)
    json.dump(dict(left=-w / 2 / K, top=-(.4 + h / 2) / K, ppu=PPU * K), open(os.path.join(OUT, 'heads.json'), 'w')); print('HEADS')
else:
    S.cycles.samples = 72; PPU = 8
    for name in WANT:
        kind, n, fps, pose = CLIPS[name]; left, top = view(kind, PPU, name); doc = dict(kind=kind, fps=fps, ppu=PPU, left=left, top=top + ((-9.4 - SOLE) * -1 if kind == 'floor' else 0), frames=[]); t0 = time.time(); slip = 0
        for i in range(n):
            pose(moment(name, i)); dress(name, moment(name, i)); doc['frames'].append(anchors(kind)); S.render.filepath = os.path.join(OUT, f'{name}-{i:02d}.png'); (MODE == 'render' or MODE == 'fill' and not os.path.exists(S.render.filepath)) and bpy.ops.render.render(write_still=True)
            if kind == 'rope' and name != 'climb': slip = max(slip, (P['forearm.L'].tail - P['hand.ik.L'].head).length)
        json.dump(doc, open(os.path.join(OUT, name + '.json'), 'w')); print('CLIP %s %d pictures, %.2fs each, slip %.2f' % (name, n, (time.time() - t0) / n, slip), flush=True)
