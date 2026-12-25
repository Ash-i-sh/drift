"""Two loops for the skinned Moko. Run: blender --background --factory-startup --python anim.py -- hang|climb [preview] [every=N]
Every free part (head, tail, legs, idle arm, scarf ends, rope end) is driven by where the body WAS a few frames ago,
further back the further out it sits. That delay is what makes it read as one soft body."""
import bpy, math, os, sys, time, json
from mathutils import Vector, Matrix, Quaternion, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); ARGS = sys.argv[sys.argv.index('--') + 1:]
CLIP = ARGS[0]; PREVIEW = 'preview' in ARGS; EVERY = next((int(a[6:]) for a in ARGS if a.startswith('every=')), 1)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'moko_rig.blend'))
S = bpy.context.scene; rig = bpy.data.objects['moko rig']; P = rig.pose.bones; B = rig.data.bones
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = kind; prefs.refresh_devices()
        if any(d.type == kind for d in prefs.devices): break
    except TypeError: pass
for d in prefs.devices: d.use = d.type != 'CPU'
S.cycles.device = 'GPU'
N = {'hang': 36, 'climb': 32}[CLIP]; ARM = 10.0
R = math.radians; TAU = 2 * math.pi
rest = {b.name: b.matrix_local.to_quaternion() for b in B}
sin = lambda t, lag=0, h=1: math.sin(TAU * (t * h - lag))
rx, ry, rz = (lambda a: Quaternion((1, 0, 0), R(a))), (lambda a: Quaternion((0, 1, 0), R(a))), (lambda a: Quaternion((0, 0, 1), R(a)))


def curve(keys, t):
    """A looping value through (time, value) points with soft starts and stops."""
    t %= 1; keys = sorted((a % 1, v) for a, v in keys); ks = [(keys[-1][0] - 1, keys[-1][1])] + keys + [(keys[0][0] + 1, keys[0][1])]
    for (a, u), (b, v) in zip(ks, ks[1:]):
        if a <= t <= b: q = (t - a) / (b - a); return u + (v - u) * q * q * (3 - 2 * q)


def fk(name, q, stretch=1.0):
    """Turns a bone by q, given in the body's own axes (x right, y back, z up), carried by its parent."""
    r = rest[name]; P[name].rotation_quaternion = r.inverted() @ q @ r; k = 1 / math.sqrt(stretch); P[name].scale = (k, stretch, k)


def place(name, pos, q):
    P[name].matrix = Matrix.Translation(pos) @ (q @ rest[name]).to_matrix().to_4x4()


def point(name, pos):
    P[name].matrix = Matrix.Translation(pos) @ rest[name].to_matrix().to_4x4()


def curl(limb, n, bends):
    """Curls each finger or toe towards the palm: bends is a pair (first joint, second joint) for each of the five."""
    for i, (a, b) in enumerate(bends):
        for j, deg in (('a', a), ('b', b)):
            k = f'{limb}{i}{j}.{n}'; e = (B[k].tail_local - B[k].head_local).normalized(); fk(k, Quaternion(e.cross(Vector((0, -1, 0))).normalized(), R(deg)))


GRIP = [(78, 95), (62, 80), (14, 22), (62, 80), (78, 95)]; LOOSE = [(12, 22), (10, 20), (10, 18), (12, 20), (16, 24)]; OPEN = [(-10, 4), (-12, 2), (-12, 2), (-12, 2), (-10, 4)]
mixb = lambda a, b, k: [(u[0] + (v[0] - u[0]) * k, u[1] + (v[1] - u[1]) * k) for u, v in zip(a, b)]


def lids(amount, squint=0.0):
    """0 open, 1 shut."""
    for n in 'LR': fk('lid.' + n, rx(-50 + squint + (105 - squint) * amount))


def rope(length_up, length_down, name='rope'):
    """A three-strand cord. It looks the same every 1.0 units, so it can run through the hands and loop."""
    verts, faces, seg, ring = [], [], 14, 10
    for s in range(3):
        n = int((length_up + length_down) * seg / 1.5)
        for i in range(n + 1):
            z = -length_down + (length_up + length_down) * i / n; a = TAU * (z / 3 + s / 3)
            c = Vector((.17 * math.cos(a), .17 * math.sin(a), z)); t = Vector((-.17 * TAU / 3 * math.sin(a), .17 * TAU / 3 * math.cos(a), 1)).normalized(); u = t.cross(Vector((0, 1, 0))).normalized(); v = t.cross(u)
            for j in range(ring): verts.append(c + (u * math.cos(TAU * j / ring) + v * math.sin(TAU * j / ring)) * .2)
            if i:
                o = len(verts) - 2 * ring; faces += [(o + j, o + (j + 1) % ring, o + ring + (j + 1) % ring, o + ring + j) for j in range(ring)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.polygons.foreach_set('use_smooth', [True] * len(faces))
    m = bpy.data.materials.new('cord'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (1.0, .78, .55, 1); b.inputs['Roughness'].default_value = .8; b.inputs['Sheen Weight'].default_value = .5
    me.materials.append(m); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o


def key(f):
    for b in P:
        b.keyframe_insert('location', frame=f); b.keyframe_insert('rotation_quaternion', frame=f); b.keyframe_insert('scale', frame=f)


def follow(n, limb, k):
    P[limb + n].constraints['Copy Rotation'].influence = k


update = lambda: bpy.context.view_layer.update()
head = lambda b: P[b].head.copy()
sample = lambda rows, t: (lambda x: rows[int(x) % N].lerp(rows[(int(x) + 1) % N], x - int(x)))((t % 1) * N)
frames = []

if CLIP == 'hang':
    # He holds on with his left hand (on our right). The rope swings, the body swings after it, the rest after that.
    follow('R', 'hand.', 0); follow('L', 'foot.', 0); follow('R', 'foot.', 0)
    PIVOT = Vector((0, 0, 58)); GZ = 18.5
    swing = lambda t: 2.6 * sin(t)                      # the rope's angle
    lean = lambda t: -27 + 8.5 * sin(t, .10)            # the body, a little later and further
    twist = lambda t: 13 * sin(t, .20) + 6
    grip = lambda t: PIVOT + Vector((math.sin(R(swing(t))), 0, -math.cos(R(swing(t))))) * (PIVOT.z - GZ)
    turnkeys = [(.04, -24), (.30, -22), (.52, 27), (.84, 25)]
    gaze = lambda t: curve(turnkeys, t)
    def trunk(t):
        s = 1 + .035 * math.cos(2 * TAU * (t - .12))    # longest as he passes the lowest point
        q = ry(lean(t)) @ rz(twist(t)); place('root', Vector((0, 0, 1)), q)
        fk('pelvis', ry(7 * sin(t, .20)) @ rx(-4), s); fk('spine', ry(1 - 4 * sin(t, .15)), s); fk('chest', ry(1 - 4 * sin(t, .12)) @ rz(-4 * sin(t, .1)), 1 + .02 * sin(t, .2, 2))
        fk('clav.L', ry(-24 - 4 * sin(t, .05))); fk('clav.R', ry(-7 + 4 * sin(t, .3)))
        fk('neck', ry(-5 - 4 * sin(t, .22)) @ rz(.35 * gaze(t)), 1 + .03 * math.cos(2 * TAU * (t - .16)))
        fk('head', ry(9 - 5 * sin(t, .28)) @ rx(-3 + 3 * sin(t, .3, 2)) @ rz(.75 * gaze(t)), 1 - .02 * math.cos(2 * TAU * (t - .24)))
        up = ry(swing(t) * .5 + 9 + 3 * sin(t, .04)) @ Vector((0, 0, 1)); wrist = grip(t) + Vector((0, .62, -.85))
        update(); fix = wrist - up * ARM * (.955 + .03 * math.cos(2 * TAU * (t - .10))) - head('uparm.L')
        P['root'].matrix = Matrix.Translation(fix) @ P['root'].matrix; update()
        place('hand.ik.L', wrist, ry(swing(t)) @ ry(-80)); point('elbow.L', wrist + Vector((7, 3, -6)))
    rows = []
    for f in range(N):
        t = f / N; trunk(t); rows.append({b: head(b) for b in ('uparm.R', 'thigh.L', 'thigh.R')})
    past = lambda b, t: sample([r[b] for r in rows], t)
    cord = rope(45, 2.7); cr = bpy.data.armatures.new('rope rig'); cro = bpy.data.objects.new('rope rig', cr); S.collection.objects.link(cro)
    bpy.context.view_layer.objects.active = cro; bpy.ops.object.mode_set(mode='EDIT')
    LINK = [0, -.6, -1.1, -1.6, -2.1, -2.7]; e = cr.edit_bones.new('up'); e.head, e.tail = (0, 0, 45), (0, 0, 0)
    for i in range(5):
        q = cr.edit_bones.new(f'end{i}'); q.head, q.tail = (0, 0, LINK[i]), (0, 0, LINK[i + 1]); q.parent = e; q.use_connect = True; e = q
    bpy.ops.object.mode_set(mode='OBJECT'); groups = [cord.vertex_groups.new(name=n) for n in ['up'] + [f'end{i}' for i in range(5)]]
    mids = [.3] + [(LINK[i] + LINK[i + 1]) / 2 for i in range(5)]
    for v in cord.data.vertices:
        z = v.co.z; i = next((i for i in range(5) if z > mids[i + 1]), 5); k = 1.0 if i == 5 or z > .3 else (z - mids[i + 1]) / (mids[i] - mids[i + 1])
        i = 0 if z > .3 else i
        groups[i].add([v.index], k, 'REPLACE')
        if k < 1: groups[i + 1].add([v.index], 1 - k, 'REPLACE')
    m = cord.modifiers.new('rig', 'ARMATURE'); m.object = cro
    CP = cro.pose.bones; CR = {b.name: b.matrix_local.to_quaternion() for b in cr.bones}
    for b in CP: b.rotation_mode = 'QUATERNION'
    def pose(t):
        trunk(t); g = grip(t); q = ry(-swing(t))
        CP['up'].matrix = Matrix.Translation(g) @ q.to_matrix().to_4x4() @ cr.bones['up'].matrix_local
        for i in range(5): CP[f'end{i}'].rotation_quaternion = CR[f'end{i}'].inverted() @ ry((4 + 2 * i) * sin(t, .16 + .07 * i) - 6) @ CR[f'end{i}']
        curl('finger', 'L', GRIP)
        # the idle arm: where it would hang from the shoulder of a moment ago
        a = 10 * sin(t, .26); point('hand.ik.R', past('uparm.R', t - .09) + ry(17 + a) @ Vector((-.6, -1.9, -8.3 + .3 * sin(t, .3, 2)))); point('elbow.R', head('uparm.R') + Vector((-7, 5, -4)))
        fk('hand.R', ry(-14 * sin(t, .36)) @ rx(8 * sin(t, .4))); curl('finger', 'R', [(u + 9 * sin(t, .42 + .03 * i), v + 12 * sin(t, .48 + .03 * i)) for i, (u, v) in enumerate(LOOSE)])
        for n, s, off, lag in (('L', 1, (3.0, -1.6, -6.3), .13), ('R', -1, (-3.3, -2.4, -5.6), .17)):
            o = Vector(off) + Vector((.5 * sin(t, lag), .5 * sin(t, lag + .2), .75 * sin(t, lag + .15 + (.0 if s > 0 else .12))))
            hipq = ry(lean(t - lag) * .8 - 6 * sin(t, lag + .05)); point('foot.ik.' + n, past('thigh.' + n, t - lag * .6) + hipq @ o); point('knee.' + n, head('thigh.' + n) + ry(lean(t)) @ Vector((8 * s, -7, -1)))
            fk('foot.' + n, ry(-12 * sin(t, lag + .2) + 8 * s) @ rx(10 + 9 * sin(t, lag + .24))); curl('toe', n, [(u + 10 * sin(t, lag + .3 + .03 * i), v + 10 * sin(t, lag + .36 + .03 * i)) for i, (u, v) in enumerate(LOOSE)])
        for i in range(7): fk(f'tail{i}', ry((3.5 + 1.8 * i) * sin(t, .20 + .055 * i) + (18 if i == 0 else 9 if i < 4 else -20)) @ rx(-20 if i == 0 else -9 if i < 3 else 3))
        for i in range(2):
            fk(f'scarf{i}a', ry(19 + 13 * sin(t, .24 + .05 * i) - 3 * i) @ rx(-5 - 4 * sin(t, .3, 2))); fk(f'scarf{i}b', ry(4 + 16 * sin(t, .33 + .05 * i)) @ rx(-3 - 5 * sin(t, .4, 2)))
        eye = curve([(a - .07, v) for a, v in turnkeys], t) - .55 * gaze(t)
        for n in 'LR': fk('eye.' + n, rz(1.1 * eye) @ rx(3))
        lids(max(curve([(.36, 0), (.41, 1), (.44, 1), (.51, 0)], t), curve([(.88, 0), (.93, 1), (.95, 1), (.99, 0)], t)), 6)
    VIEW = dict(size=(340, 400), scale=36, at=(-3.6, 5.6))
else:
    # Hand over hand up the cord. He stays in the picture and the cord runs down past him, pull by pull.
    V, YAW, PALM = 8.0, 44, Vector((0, .62, -.85)); DUTY = .62
    face = rz(YAW); slide = lambda t: V * (t + .75 / (2 * TAU) * math.sin(2 * TAU * (t - .06)))
    cordat = face @ Vector((1.8, -5.2, 0))
    def hold(t, at0, top):
        """Height of a hand or foot and how far it is off the cord (0 holding, 1 mid-reach). It takes hold at at0."""
        u = (t - at0) % 1; low = top - (slide(at0 + DUTY) - slide(at0))
        if u <= DUTY: return top - (slide(at0 + u) - slide(at0)), 0.0
        q = (u - DUTY) / (1 - DUTY); e = q * q * (3 - 2 * q); return low + (top - low) * e + .5 * math.sin(math.pi * q), math.sin(math.pi * q)
    HAND, FOOT = {'L': .0, 'R': .5}, {'L': .56, 'R': .06}
    def trunk(t):
        s = 1 + .07 * sin(t, .20, 2); w = sin(t, -.19); bob = .75 * sin(t, .14, 2)    # w: +1 while the left hand is high
        q = face @ ry(-3.0 * w) @ rx(-3 + 4 * sin(t, .1, 2)); place('root', Vector((0, 0, 1 + bob)), q)
        fk('pelvis', ry(8 * w) @ rz(-7 * w), s); fk('spine', ry(-7 * w) @ rz(4 * w) @ rx(-3), s); fk('chest', ry(-9 * w) @ rz(9 * w) @ rx(-2 - 3 * sin(t, .2, 2)), 1 + .03 * sin(t, .26, 2))
        fk('clav.L', ry(-13 * w - 4)); fk('clav.R', ry(-13 * w + 4))
        z = sin(t, -.10); fk('neck', ry(-7 + 6 * z) @ rx(-5 - 3 * sin(t, .3, 2)) @ rz(-12), 1 + .05 * sin(t, .27, 2)); fk('head', ry(5 * sin(t, -.04)) @ rx(-5 - 4 * sin(t, .36, 2)) @ rz(-15 + 6 * z), 1 - .03 * sin(t, .36, 2)); update()
    rows = []
    for f in range(N): trunk(f / N); rows.append({b: head(b) for b in ('thigh.L', 'thigh.R')})
    cord = rope(24, 24)
    def pose(t):
        trunk(t); sway = .22 * sin(t, .05); cord.location = cordat + Vector((sway, 0, 6 - (slide(t) - slide(0)) % 1.0))
        for n, s in (('L', 1), ('R', -1)):
            z, off = hold(t, HAND[n], 12.0); p = Vector((cordat.x + sway, cordat.y, z)) + face @ (PALM + Vector((s * (.12 + 1.5 * off), 1.5 * off, 0)))
            place('hand.ik.' + n, p, face @ rz(-14 * s * off) @ rx(-26 * off) @ ry(-80 * s)); point('elbow.' + n, head('uparm.' + n) + face @ Vector((5 * s, 1, -7)))
            curl('finger', n, mixb(GRIP, OPEN, min(1, 1.5 * off)))
            z, off = hold(t, FOOT[n], -.8); p = Vector((cordat.x + sway, cordat.y, z)) + face @ Vector((s * (.35 + 1.3 * off), .72 + 1.3 * off, .85))
            place('foot.ik.' + n, p, face @ rz(16 * s) @ rx(24 * off)); point('knee.' + n, head('thigh.' + n) + face @ Vector((8 * s, -5, 3)))
            curl('toe', n, mixb([(66, 78), (54, 66), (16, 22), (54, 66), (66, 78)], OPEN, min(1, 1.5 * off)))
        for i in range(7): fk(f'tail{i}', rz((4 + 1.6 * i) * sin(t, .10 + .06 * i)) @ rx((-16 if i == 0 else -5 if i < 3 else 9) + (2 + i) * .9 * sin(t, .3 + .05 * i, 2)))
        for i in range(2): fk(f'scarf{i}a', ry(9 * sin(t, .1 + .05 * i)) @ rx(-8 - 8 * sin(t, .38, 2))); fk(f'scarf{i}b', ry(9 * sin(t, .2 + .05 * i)) @ rx(-4 - 10 * sin(t, .5, 2)))
        for n in 'LR': fk('eye.' + n, rz(8 + 6 * sin(t, -.12)) @ rx(-10 - 5 * sin(t, .3, 2)))
        lids(curve([(.60, 0), (.66, 1), (.69, 1), (.77, 0)], t), 4)
    VIEW = dict(size=(340, 400), scale=33.5, at=(-.6, 4.6))

t0 = time.time()
for f in range(N): pose(f / N); key(f + 1); [frames.append((f, cord.location.copy()))]
if CLIP == 'hang':
    for f in range(N):
        pose(f / N)
        for b in CP: b.keyframe_insert('location', frame=f + 1); b.keyframe_insert('rotation_quaternion', frame=f + 1)
else:
    for f, l in frames: cord.location = l; cord.keyframe_insert('location', frame=f + 1)
S.frame_start, S.frame_end = 1, N; print('POSED %.1fs' % (time.time() - t0))
cam = S.camera; cam.rotation_euler = (R(90), 0, 0); cam.location = (VIEW['at'][0], -80, VIEW['at'][1]); w, h = VIEW['size']; cam.data.ortho_scale = VIEW['scale'] * max(w, h) / h
S.render.resolution_x, S.render.resolution_y = w, h; S.cycles.samples = 12 if PREVIEW else 96; S.cycles.use_denoising = True; S.render.use_persistent_data = True
out = os.path.join(HERE, ('preview_' if PREVIEW else 'frames_') + CLIP); os.makedirs(out, exist_ok=True)
for old in os.listdir(out): os.remove(os.path.join(out, old))
if not PREVIEW: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, f'moko_{CLIP}.blend'), compress=True)
took = []; far = 0
for f in range(0, N, EVERY):
    S.frame_set(f + 1); t = time.time()
    if CLIP == 'hang': far = max(far, (P['forearm.L'].tail - P['hand.ik.L'].head).length)
    else: far = max(far, *((P[a + n].tail - P[b + n].head).length for n in 'LR' for a, b in (('forearm.', 'hand.ik.'), ('shin.', 'foot.ik.'))))
    S.render.filepath = os.path.join(out, f'{f:03d}.png'); bpy.ops.render.render(write_still=True); took.append(time.time() - t)
print('RENDERED', len(took), 'first %.2fs, others %.2fs each' % (took[0], sum(took[1:]) / max(1, len(took) - 1)), 'worst slip from grip %.2f' % far)
