"""Moko's own actions. moves.py runs this in its own room, so everything defined there is at hand. Every action begins and
ends in the first picture of `hang` (rope) or `idle` (floor). Times are in seconds, so the pace can be judged.

    act-tongue    a small fly, a long wait, the tongue
    act-lick      licks his own eye clean
    act-colour    his skin turns sky blue, then sand, then green again, from the tip of the tail to the head
    act-stretch   down on all fours, a stretch from the nose to the tip of the tail, a yawn
    land          not an action: he comes down, the knees take it, he bounces once and stands (the app plays it after a fall)"""
import numpy as np, heapq
S.cycles.device = open(os.path.join(os.path.dirname(HERE), 'device.txt')).read().strip()      # the pictures are the same, only the time differs

skin_o = next(o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys)
smooth = lambda q: (lambda k: k * k * (3 - 2 * k))(min(1., max(0., q)))


def path(keys, t):
    """A value through (time, value) points with soft starts and stops. Not a loop: it stands still before and after."""
    if t <= keys[0][0]: return keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if t <= b: return u + (v - u) * smooth((t - a) / max(1e-6, b - a))
    return keys[-1][1]


def flow(keys, t):
    """The same without stops on the way: a curve that runs through its points (Catmull-Rom), for things that fly."""
    if t <= keys[0][0]: return keys[0][1].copy()
    for i, ((a, p), (b, q)) in enumerate(zip(keys, keys[1:])):
        if t <= b:
            o, r = keys[max(0, i - 1)], keys[min(len(keys) - 1, i + 2)]; h = b - a; u = (t - a) / h; m0 = (q - o[1]) / max(1e-6, b - o[0]) * h; m1 = (r[1] - p) / max(1e-6, r[0] - a) * h
            return p * (2 * u ** 3 - 3 * u * u + 1) + m0 * (u ** 3 - 2 * u * u + u) + q * (3 * u * u - 2 * u ** 3) + m1 * (u ** 3 - u * u)
    return keys[-1][1].copy()


def bump(t, a, b, c, d): return path([(a, 0.), (b, 1.), (c, 1.), (d, 0.)], t)
def ring(s, hz, damp): return 0. if s <= 0 else math.exp(-damp * s) * math.sin(TAU * hz * s)      # a knock that dies away
def ease_all(a, b, k): return {n: (a[n] if n not in b else tuple(lerp(u, v, k) for u, v in zip(a[n], b[n])) if isinstance(a[n], tuple) else lerp(a[n], b[n], k)) for n in a}


# ---------------------------------------------------------------- cheeks that can be full
CHEEKS = 3
def cheeks():
    n = len(skin_o.data.vertices); co = np.empty(n * 3); skin_o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    for side, s in (('L', 1), ('R', -1)):
        # a ball that grows inside the cheek and pushes the skin out: round, with soft edges, and not at the lips
        c = np.array((3.6 * s, -.9, HZ - .75)); v = co - c; d = np.linalg.norm(v, axis=1); r, k = 2.95, 1.1; h = np.clip(k - np.abs(d - r), 0, None) / k; new = np.maximum(d, r) + h * h * k / 4; q = np.clip((np.abs(co[:, 0]) * (np.sign(co[:, 0]) == s) - 2.9) / 1.3, 0, 1); q = q * q * (3 - 2 * q) * (d < r + k)
        key = skin_o.data.shape_keys.key_blocks.get('cheek.' + side) or skin_o.shape_key_add(name='cheek.' + side, from_mix=False); key.data.foreach_set('co', (co + (q * (new / np.maximum(d, .3) - 1))[:, None] * v).ravel()); key.slider_max = 2.; key.value = 0
    skin_o.data['cheeks'] = CHEEKS; skin_o.data.update()


KNOWN and skin_o.data.get('cheeks') == CHEEKS or cheeks(); keys = skin_o.data.shape_keys.key_blocks


def face(jaw=0., lids=0., squint=0., eye=(0., 3.), frown=0.):
    """As in moves.py. lids and eye may also be a pair, (left, right): one for each eye."""
    fk('jaw', rx(jaw)); mouth.value = frown; bpy.data.objects['tongue'].hide_render = jaw < 4 or frown > .2
    for i, n in enumerate('LR'):
        l = lids[i] if isinstance(lids, tuple) else lids; e = eye[i] if isinstance(eye[0], tuple) else eye
        fk('lid.' + n, rx(-50 + squint + (105 - squint) * min(1, l))); fk('eye.' + n, rz(e[0]) @ rx(e[1]))


GLINTS = {o.name: (o, o.scale.copy()) for o in bpy.data.objects if o.name.startswith('glint')}
def shine(k, only='LR'):
    for n, (o, s) in GLINTS.items(): o.scale = s * (k if n[-1] in only else 1.)


# ---------------------------------------------------------------- the tongue: one wet ribbon, its shape made anew for every picture
RINGS, ROUND = 56, 18
def wet():
    m = bpy.data.materials.new('wet tongue'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; tc = t.nodes.new('ShaderNodeTexCoord'); n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5.5; t.links.new(tc.outputs['Object'], n.inputs['Vector'])
    v = t.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 6.; t.links.new(tc.outputs['Object'], v.inputs['Vector']); r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.62, .09, .14, 1), (.86, .24, .30, 1); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .3, .7
    t.links.new(n.outputs['Fac'], r.inputs['Fac']); t.links.new(r.outputs['Color'], b.inputs['Base Color']); u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .35; u.inputs['Distance'].default_value = .05; u.invert = True; t.links.new(v.outputs['Distance'], u.inputs['Height']); t.links.new(u.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = .32; b.inputs['Coat Weight'].default_value = .8; b.inputs['Coat Roughness'].default_value = .08; b.inputs['Subsurface Weight'].default_value = .25; b.inputs['Subsurface Radius'].default_value = (1., .35, .25); b.inputs['Subsurface Scale'].default_value = .25; return m


def ribbon():
    faces = [(i * ROUND + j, i * ROUND + (j + 1) % ROUND, (i + 1) * ROUND + (j + 1) % ROUND, (i + 1) * ROUND + j) for i in range(RINGS - 1) for j in range(ROUND)] + [tuple(range(ROUND))[::-1], tuple(range((RINGS - 1) * ROUND, RINGS * ROUND))]
    me = bpy.data.meshes.new('long tongue'); me.from_pydata([(0, 0, 0)] * (RINGS * ROUND), [], faces); me.polygons.foreach_set('use_smooth', [True] * len(faces)); o = bpy.data.objects.new('long tongue', me); S.collection.objects.link(o); me.materials.append(wet()); o.hide_render = True; return o


LONG = thing('long tongue', ribbon)
for _n in bpy.data.materials['wet tongue'].node_tree.nodes:
    if _n.type == 'BSDF_PRINCIPLED':
        for _k, _v in (('Roughness', .24), ('Coat Weight', 1.), ('Coat Roughness', .05), ('Subsurface Weight', .3)): _n.inputs[_k].default_value = _v
    elif _n.type == 'BUMP': _n.inputs['Strength'].default_value = .2
def lay(points, wide, thick, faceto):
    """Lays the tongue along the points: how wide and thick it is at u (0 root, 1 tip), and which way its flat side looks."""
    n = len(points); vs = []
    for i in range(RINGS):
        u = 1 - (1 - i / (RINGS - 1)) ** 1.35; x = u * (n - 1); j = min(n - 2, int(x)); p = points[j].lerp(points[j + 1], x - j); a, b = points[max(0, j - 1)], points[min(n - 1, j + 2)]
        t = (b - a).normalized(); f = faceto(u) if callable(faceto) else faceto; side = t.cross(f).normalized(); up = side.cross(t).normalized(); w, h = wide(u), thick(u)
        for k in range(ROUND): c = TAU * k / ROUND; cu, sn = math.cos(c), math.sin(c); vs.append(p + side * (w * cu) + up * (h * sn * (1 - .25 * (sn > 0) * (1 - cu * cu))))      # a shallow furrow along the middle
    LONG.data.vertices.foreach_set('co', [c for v in vs for c in v]); LONG.data.update(); LONG.matrix_world = Matrix(); LONG.hide_render = False; bpy.data.objects['tongue'].hide_render = True


def cut(points, share):
    """The first part of a line of points: so a tongue slides out of the mouth and back in."""
    far = [0.]
    for a, b in zip(points, points[1:]): far.append(far[-1] + (b - a).length)
    n = len(points); out = []
    for k in range(n):
        w = far[-1] * share * k / (n - 1); j = next((i for i in range(1, n) if far[i] >= w), n - 1); out.append(points[j - 1].lerp(points[j], (w - far[j - 1]) / max(1e-6, far[j] - far[j - 1])))
    return out


def tipped(u, r, cap=.07): return r * math.sqrt(max(0., 1 - max(0., (u - 1 + cap) / cap) ** 2))      # a round end; cap is the share of the length it takes


# ---------------------------------------------------------------- the fly
def fly_parts():
    blue = paint('fly', '#2f62c9', .22, .9); b = blue.node_tree.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = .55
    one = Quaternion(); body = solid('fly', [blue, paint('fly eye', '#d8322c', .2, .9), paint('fly leg', '#1c2233', .5, 0)],
        [('ball', 0, (.72, 0, -.05), (.86, .62, .6), one), ('ball', 0, (-.2, 0, .1), (.62, .6, .62), one), ('ball', 1, (-.86, -.26, .16), (.36, .38, .4), one), ('ball', 1, (-.86, .26, .16), (.36, .38, .4), one)]
        + [('bead', 2, (x + .1 * j, s * (.3 + .12 * j), -.45 - .16 * j), (.09, .09, .12), one) for x in (-.45, -.1, .3) for s in (-1, 1) for j in range(4)])
    m = bpy.data.materials.new('wing'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.80, .90, 1., 1); b.inputs['Roughness'].default_value = .15; b.inputs['Alpha'].default_value = .5; b.inputs['Emission Color'].default_value = (.75, .87, 1., 1); b.inputs['Emission Strength'].default_value = .35; b.inputs['Coat Weight'].default_value = 1.
    return body, [solid(f'wing{i}', [m], [('ball', 0, (.55, 0, 1.0), (.46, .05, 1.05), ry(16))]) for i in range(4)]


FLY, WINGS = (bpy.data.objects['fly'], [bpy.data.objects[f'wing{i}'] for i in range(4)]) if KNOWN else fly_parts()
def bright(name, colour, glow, **more):      # it is 7 pixels long and has to be seen on a dark desktop too
    b = bpy.data.materials[name].node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = b.inputs['Emission Color'].default_value = (*colour, 1); b.inputs['Emission Strength'].default_value = glow
    for k, v in more.items(): b.inputs[k].default_value = v
bright('fly', (.07, .27, .92), .16, Metallic=.35); bright('fly eye', (.95, .10, .05), .25); bright('wing', (.72, .85, 1.), .55, Alpha=.62)
def put_fly(pos, turn, i, size=1., folded=0.):
    """At pos, its nose along turn (a quaternion). The wings are in two places at once: that is how a buzzing wing looks."""
    M = Matrix.Translation(pos) @ turn.to_matrix().to_4x4() @ Matrix.Scale(size, 4); FLY.matrix_world = M; FLY.hide_render = False
    for j, w in enumerate(WINGS):
        s = 1 if j % 2 else -1; a = lerp(28 + 62 * ((j // 2 + i * .62) % 1), 66, folded); w.matrix_world = M @ (Matrix.Translation(V(-.1, .22 * s, .45)) @ rx(-s * a).to_matrix().to_4x4()); w.hide_render = False


# ---------------------------------------------------------------- colour that runs through the skin
def distances():
    """How far every point of the skin is from the tip of the tail, along the skin."""
    kept = os.path.join(HERE, 'along.npy'); n = len(skin_o.data.vertices)
    if os.path.exists(kept) and len(a := np.load(kept)) == n: return a
    co = np.empty(n * 3); skin_o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); ed = np.empty(len(skin_o.data.edges) * 2, dtype=int); skin_o.data.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2); l = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1)
    both = np.concatenate([ed, ed[:, ::-1]]); ll = np.concatenate([l, l]); o = np.argsort(both[:, 0], kind='stable'); both, ll = both[o], ll[o]; first = np.searchsorted(both[:, 0], np.arange(n + 1)); nb, ll, first = both[:, 1].tolist(), ll.tolist(), first.tolist()
    tip = np.array(B['tail6'].tail_local); start = int(np.argmin(np.linalg.norm(co - tip, axis=1))); far = [1e9] * n; far[start] = 0.; q = [(0., start)]
    while q:
        d, i = heapq.heappop(q)
        if d > far[i]: continue
        for k in range(first[i], first[i + 1]):
            j = nb[k]; e = d + ll[k]
            if e < far[j]: far[j] = e; heapq.heappush(q, (e, j))
    a = np.array(far); a[a > 1e8] = 0; np.save(kept, a.astype('f4')); return a


ALONG = distances(); FAR = float(ALONG.max()) + 8
if not KNOWN: at = skin_o.data.attributes.new('along', 'FLOAT', 'POINT'); at.data.foreach_set('value', ALONG.astype('f'))
FRONTS = []
def colourful(mat, along=None):
    """Three waves over the finished colour of a skin: sky, sand, and home again. Only what is green changes; belly, eyes and mouth stay."""
    t = mat.node_tree; N, L = t.nodes, t.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); s = b.inputs['Base Color']; c = s.links[0].from_socket
    def put(sock, v): L.new(v, sock) if hasattr(v, 'is_output') else setattr(sock, 'default_value', v)
    def m(op, x, y=0.): n = N.new('ShaderNodeMath'); n.operation = op; put(n.inputs[0], x); put(n.inputs[1], y); return n.outputs[0]
    def step(v, x, y): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; put(n.inputs['Value'], v); n.inputs['From Min'].default_value = x; n.inputs['From Max'].default_value = y; return n.outputs['Result']
    def mix(f, x, y): n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; i = [k for k in n.inputs if k.enabled]; put(i[0], f); put(i[1], x); put(i[2], y); return [k for k in n.outputs if k.enabled][0]
    def ramp(v, *stops):
        n = N.new('ShaderNodeValToRGB'); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for k, (p, h) in zip(e, stops): k.position = p; k.color = tuple((((int(h[i:i + 2], 16) / 255) + .055) / 1.055) ** 2.4 for i in (1, 3, 5)) + (1.,)
        put(n.inputs[0], v); return n.outputs['Color']
    bw = N.new('ShaderNodeRGBToBW'); L.new(c, bw.inputs[0]); lum = bw.outputs[0]; sep = N.new('ShaderNodeSeparateColor'); L.new(c, sep.inputs[0]); green = step(m('SUBTRACT', sep.outputs[1], sep.outputs[0]), .03, .16)
    sky = ramp(lum, (0., '#0c2c52'), (.24, '#2a74c4'), (.52, '#58b0f7'), (.85, '#dff2ff')); sand = ramp(lum, (0., '#46290f'), (.24, '#a86f34'), (.52, '#e6b46a'), (.85, '#fff0d2'))
    if along is None:
        a = N.new('ShaderNodeAttribute'); a.attribute_name = 'along'; along = a.outputs['Fac']; v = next(n for n in N if n.type == 'TEX_VORONOI' and n.inputs['Scale'].default_value > 7); j = N.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'], j.inputs[0])
        w = N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = .55; L.new(v.inputs['Vector'].links[0].from_socket, w.inputs['Vector']); along = m('ADD', along, m('ADD', m('MULTIPLY', j.outputs[0], 1.9), m('MULTIPLY', w.outputs['Fac'], 4.)))      # scale by scale, and not in a straight line
    now = c; sky, sand = mix(green, c, sky), mix(green, c, sand)
    for i, to in enumerate((sky, sand, c)):
        f = N.new('ShaderNodeValue'); f.outputs[0].default_value = -50.; f.name = f'wave{i}'; d = m('SUBTRACT', f.outputs[0], along); now = mix(step(d, -.5, .7), now, to)
        glow = m('MULTIPLY', m('MULTIPLY', step(d, -.7, .4), step(d, 3.2, .6)), green); now = mix(m('MULTIPLY', glow, .55), now, (1., .97, .80, 1.))      # the scales light up as the wave goes through
    L.new(now, s)


def recolour():
    co = np.empty(len(skin_o.data.vertices) * 3); skin_o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); eyes_at = float(np.median(ALONG[np.linalg.norm(co - np.array((3.6 * K, 1.2, HZ + 3.6 * K)), axis=1) < 1.2])) + 2.9
    for m in {s.material for o in bpy.data.objects if o.type == 'MESH' for s in o.material_slots if s.material}:
        if m.name.startswith('moko skin'): colourful(m)
        elif m.name.startswith('lid'): colourful(m, eyes_at)
    print('ALONG', round(FAR, 1), 'eyes', round(eyes_at, 1), 'hand', round(float(ALONG[np.linalg.norm(co - np.array(B['hand.R'].tail_local), axis=1) < 1.].mean()), 1))


KNOWN or recolour()
FRONTS = [(int(n.name[4]), n.outputs[0]) for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.name.startswith('wave')]
def waves(*at):
    """Where each wave is: 0 not begun, 1 all through."""
    for i, s in FRONTS: s.default_value = lerp(-3., FAR, at[i]) if at and at[i] > 0 else -50.


def plain_again():
    """Before every picture: nothing in the air, nothing on the skin."""
    LONG.hide_render = FLY.hide_render = True; waves(); shine(1.)
    for w in WINGS: w.hide_render = True
    for n in 'LR': keys['cheek.' + n].value = 0


# ---------------------------------------------------------------- on the rope
WHERE = lambda b: P[b].matrix @ B[b].matrix_local.inverted()
def own_rope(fn, long, after=None):
    """An action on the rope. fn(s) gives what differs from hanging about at s seconds; it must be nothing at both ends."""
    def pose(t):
        plain_again(); hanging(t, lambda u: fn((u % 1) * long)); update()
        if after: after(t * long, t)
    return pose


REST = base(0.)
def aim_at(target, frm, roll):
    """How far the head has to turn and nod to face a point, for a body that leans by roll."""
    d = ry(-roll) @ (target - frm); return math.degrees(math.atan2(d.x, -d.y)), math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y)))


HOVER = V(-19.4, -13.5, 10.2); SHOT = 2.0; IN = SHOT + .58      # when the tongue leaves the mouth, and when it is back in it
FLIGHT = [(-.1, V(-23.5, -4, 21)), (.13, V(-20.5, -8, 18.4)), (.37, V(-14.5, -12, 18.8)), (.60, V(-17.0, -13, 14.6)), (.80, V(-20.0, -12, 9.8)), (.98, V(-17.4, -13, 5.2)), (1.17, V(-14.6, -14, 4.4)), (1.35, V(-17.2, -14, 7.6)), (1.52, HOVER + V(.5, 0, .5)), (1.64, HOVER), (9, HOVER)]
def fly_at(s): calm = path([(1.42, 1.), (1.68, .35)], s); return flow(FLIGHT, s) + V(.32 * math.sin(TAU * 3.1 * s), .2 * math.sin(TAU * 2.3 * s), .42 * math.sin(TAU * 4.1 * s + 1)) * calm


def tongue_catch(s):
    on = bump(s, .12, .42, 3.30, 3.88); eyes_on = bump(s, .06, .16, 3.4, 3.8); coil = bump(s, 1.48, 1.80, SHOT - .07, SHOT + .02); shot = path([(SHOT - .05, 0.), (SHOT + .03, 1.), (IN - .10, 1.), (IN + .16, 0.)], s); back = ring(s - IN + .06, 1.7, 2.6)
    still = 1 - bump(s, 1.5, 1.68, SHOT - .1, SHOT + .05); b = base(s / 4.); roll = -26.; tug = ring(s - SHOT - .10, 5.3, 5.5)
    ty, tn = aim_at(fly_at(max(0, s - .10)), V(-6.8, -2., 11.4), roll); ey, en = aim_at(fly_at(s + .03), V(-6.8, -2., 11.4), roll); us = path([(IN - .04, 0.), (IN + .16, 1.)], s); ty, tn, ey, en = (lerp(v, w, us) for v, w in zip((ty, tn, ey, en), (4., 3., 3., 3.)))
    look = lerp(b['look'], (.72 - .13 * shot * (1 - us)) * ty, on); nod = lerp(b['nod'], .62 * tn, on); glad = bump(s, 3.44, 3.54, 3.74, 3.94); chew = bump(s, IN + .02, IN + .12, 3.20, 3.28); beat = TAU * 3.4 * (s - IN - .02); c = chew * math.sin(beat); side = chew * math.sin(beat / 2); gulp = bump(s, 3.24, 3.32, 3.38, 3.50)
    twist = lerp(b['twist'], -16, on * (1 - gulp * .4)) - 8 * coil; glance = max(-22, min(15, .8 * (ey - 1.1 * look - twist) + 7 * on))      # what head and body do not turn is left to the eyes; a little towards us, or the pupils go out of sight
    early = b['lids'] if s < .3 else 0.; lids = max(early, bump(s, 1.20, 1.25, 1.28, 1.36), bump(s, IN + .14, IN + .24, 3.42, 3.52), .10 * smooth((s - 3.7) / .3)); wide_open = bump(s, .08, .18, 1.4, 1.6) + shot + .6 * glad      # he enjoys it with his eyes shut, and then looks at us
    return dict(lean=b['lean'] + on * (2 * math.sin(TAU * .8 * s)) * still + 14 * coil - 14 * shot + 10 * back + 1.6 * tug, twist=twist + 5 * side, stretch=b['stretch'] - .04 * coil + .035 * shot - .03 * gulp, breath=b['breath'] * still,
                reach=lerp(.955, .965, on) - .080 * coil + .02 * shot - .025 * back - .012 * chew * (1 + math.cos(beat)), look=look + 7 * side, nod=nod - 3 * coil + 4 * shot + 5 * c + 11 * gulp - 7 * glad, tilt=lerp(b['tilt'], 9, on) + 3 * back + 6 * side + 4 * glad, shrug=b['shrug'] + 14 * coil - 10 * shot + 12 * gulp + 5 * glad,
                jaw=5 * bump(s, .3, .5, 1.3, 1.55) + path([(SHOT - .10, 0.), (SHOT - .02, 25.), (IN - .06, 22.), (IN + .03, 0.)], s) + chew * (5.5 + 5.5 * math.sin(beat - .6)) + 15 * glad, lids=min(1, lids), squint=-9 * min(1, wide_open) * (1 - coil) + 20 * coil,
                eye=tuple(lerp(u, v, eyes_on) for u, v in zip(b['eye'], (glance, max(-18, min(20, 3 + en - .62 * tn))))), hip=b['hip'] - 8 * coil + 10 * shot - 6 * back - 5 * side, legs=b['legs'] - 16 * coil + 22 * shot - 16 * back + 6 * side, tail=10 * coil - 14 * shot + 12 * back + 10 * glad * math.sin(TAU * 2.4 * s),
                kick=.35 * still + .02 + .5 * glad, quiver=coil * math.sin(TAU * 5.3 * s), free=(on * (1 - .5 * gulp), V(-2.2, -4.6, -6.8).lerp(V(-5.2, -.5, -5.6), max(coil, shot)) + V(-1.2, -1.2, 2.2) * chew + V(.6, -1.5, 1.4) * gulp, ry(40 + 34 * shot + 12 * c)), fingers=mixb(wave5(LOOSE, s / 4., .42, 6), OPEN, max(coil, shot)))


def tongue_after(s, t):
    H = WHERE('head'); J_ = WHERE('jaw'); i = round(t * 64); full = bump(s, IN - .04, IN + .06, 3.24, 3.34); sway_ = math.sin(TAU * 1.7 * (s - IN - .02)); keys['cheek.R'].value = full * (.85 + .25 * sway_); keys['cheek.L'].value = full * (.85 - .25 * sway_)
    glad = bump(s, 3.46, 3.58, 3.74, 3.94); shine(1 + .7 * glad)
    out = path([(SHOT, 0.), (SHOT + .11, 1.), (SHOT + .40, 1.), (IN, 0.)], s) if SHOT < s < IN else 0.; caught = s >= SHOT + .095; at_ = fly_at(s); root = J_ @ V(0, -1.0, HZ - 2.42 * K); lip = J_ @ V(0, -4.1, HZ - 2.36 * K + .42); tip = at_
    if out > .02:
        goal = fly_at(SHOT + .10); hum = math.exp(-5. * max(0, s - SHOT - .1)) * (1 if i % 2 else -1) * (s > SHOT + .1); over = 1 + .07 * bump(s, SHOT + .06, SHOT + .11, SHOT + .13, SHOT + .22); tip = lip.lerp(goal, out * over); slack = (max(0., 1 - out) * (1.6 if caught else .5) + .14) * min(1., 2.2 * out); pts = [root.lerp(lip, k / 6) for k in range(6)]; way = tip - lip; side = way.cross(V(0, 1, 0)).normalized(); tip = tip + side * .35 * hum
        for k in range(41): u = k / 40; pts.append(lip + way * u + side * (slack * math.sin(math.pi * u) * math.sin(TAU * (1.1 * u + (.15 if not caught else .55))) - .5 * math.sin(math.pi * u) * out + hum * (.35 * u * u + .55 * math.sin(TAU * u))))
        flat = 1.25 if caught else 1.; long_ = way.length + 3; cap = min(.4, 1.1 / long_); lay(pts, lambda u: tipped(u, path([(0, .9), (.25, .72), (.62, .60), (.84, .76), (.95, 1.08 * flat), (1, 1.08 * flat)], u), cap), lambda u: tipped(u, path([(0, .5), (.3, .46), (.7, .44), (.92, .74), (1, .74)], u), cap), V(0, -.35, 1))
    if not caught: put_fly(at_, rz(-20 + 26 * math.sin(TAU * .9 * s)) @ ry(10 * math.sin(TAU * 1.3 * s)), i, lerp(.35, 1.45, smooth(s / .4)))
    elif out > .1: put_fly(tip + V(0, -.55, .1), rz(-20) @ ry(35 + 14 * (1 if i % 2 else -1) * (s < IN - .15)), i, 1.4, .0 if i % 2 else .8)      # it still beats its wings, until he pulls


# ---------------------------------------------------------------- he licks his own eye, as geckos do
EYE_R = V(-3.6 * K, -.95 * K, HZ + 2.25 * K); X0, Z0, STEP = -7., HZ - 4.5, .1
def relief():
    """How far to the front the face reaches, on a grid over his right half, with the eye in it. In the head's own place at rest."""
    kept = os.path.join(HERE, 'front.npy')
    if os.path.exists(kept): return np.load(kept)
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([v.co.copy() for v in skin_o.data.vertices], [tuple(p.vertices) for p in skin_o.data.polygons]); g = np.full((90, 105), 2.)
    for i in range(90):
        for j in range(105):
            x, z = X0 + i * STEP, Z0 + j * STEP; hit = tree.ray_cast(V(x, -30, z), V(0, 1, 0))[0]; y = hit.y if hit else 2.; q = (1.9 * 1.1 * K) ** 2 - (x - EYE_R.x) ** 2 - (z - EYE_R.z) ** 2; g[i, j] = min(y, EYE_R.y - math.sqrt(q)) if q > 0 else y
    np.save(kept, g); return g


RELIEF = relief()
def front(x, z):
    a, b = min(88.9, max(0, (x - X0) / STEP)), min(103.9, max(0, (z - Z0) / STEP)); i, j = int(a), int(b); a -= i; b -= j; g = RELIEF
    return float((g[i, j] * (1 - a) + g[i + 1, j] * a) * (1 - b) + (g[i, j + 1] * (1 - a) + g[i + 1, j + 1] * a) * b)


LICK = 3.8
# where the tip is: beside the mouth, then round the outside of the eye, over it and off at the top (x and z from the middle of the head)
STROKES = [(.66, V(-2.3, 0, -1.7)), (.86, V(-3.7, 0, -1.4)), (1.02, V(-4.9, 0, -.4)), (1.18, V(-4.7, 0, 1.2)), (1.34, V(-4.2, 0, 3.0)), (1.50, V(-3.5, 0, 4.1)), (1.62, V(-2.2, 0, 3.2)), (1.76, V(-2.6, 0, .4)), (1.90, V(-4.4, 0, .5)), (2.03, V(-4.25, 0, 2.7)), (2.18, V(-3.5, 0, 4.1)), (2.31, V(-2.2, 0, 2.6)), (2.45, V(-2.2, 0, -.2)), (2.60, V(-2.0, 0, -1.7))]
def eye_lick(s):
    itch = bump(s, .10, .22, .55, .75); on = bump(s, .30, .75, 2.5, 3.0); stroke = bump(s, .85, 1.0, 1.55, 1.75) + bump(s, 1.78, 1.92, 2.25, 2.45); happy = bump(s, 2.72, 2.95, 3.25, 3.72); b = base(s / LICK); m = max(on, happy, itch)
    up = flow([(a, v) for a, v in STROKES], s) if .66 < s < 2.6 else V(0, 0, 0); push = .5 * math.sin(TAU * 1.05 * (s - .9)) * on; twitch = max(bump(s, .10, .15, .17, .24), bump(s, .28, .33, .35, .42), bump(s, .48, .53, .56, .66)); shut = bump(s, 2.56, 2.64, 2.72, 2.84); nap_ = .16 * bump(s, 3.0, 3.15, 3.3, 3.55)
    own = b['lids'] * (1 - m) if s < 1 else .10 * smooth((s - 3.5) / .3); left = max(own, .75 * twitch * .5, .86 * bump(s, .8, .95, 2.35, 2.5), shut, nap_); right = max(own, twitch, shut, nap_)
    return dict(lean=b['lean'] + 5 * on + 2.5 * push - 3 * happy, look=lerp(b['look'], 13, on) if s < 2.6 else lerp(b['look'], lerp(6, 13, on), max(on, happy)), nod=lerp(b['nod'], -9 - 4 * push, on) + 3 * itch - 5 * happy, tilt=lerp(b['tilt'], -4 + 7 * push, on) - 5 * itch + 6 * happy, twist=lerp(b['twist'], 9, on),
                shrug=b['shrug'] + 9 * on + 4 * push - 8 * happy, jaw=path([(.5, 0.), (.72, 11.), (2.45, 10.), (2.66, 0.)], s) + 9 * bump(s, 2.76, 2.92, 3.2, 3.5), lids=(min(1, left), min(1, right)), squint=lerp(0, -9, max(bump(s, .75, .9, 2.4, 2.55), bump(s, 2.76, 2.84, 2.98, 3.2))),
                eye=((lerp(b['eye'][0], -9, on) + 0., lerp(b['eye'][1], -10, on)), (lerp(b['eye'][0], 8 * math.sin(TAU * .95 * s), on), lerp(b['eye'][1], -7, on))), reach=.955 - .02 * on + .012 * push, stretch=b['stretch'] + .02 * happy, legs=b['legs'] + 6 * push + 5 * ring(s - 2.7, 1.6, 2.4), hip=b['hip'] - 4 * push,
                tail=9 * push + 8 * ring(s - 2.7, 1.4, 2.), kick=.35 + .5 * happy, free=(max(on, happy), V(-3.0, -3.4, -7.4) + V(-.8, 0, 1.6) * push, ry(30 + 14 * push)), fingers=mixb(wave5(LOOSE, s / LICK, .42, 6), GRIP, .45 * on * (.6 + .4 * push)))


def lick_after(s, t):
    H = WHERE('head'); shine(1 + 1.0 * bump(s, 2.80, 2.92, 3.02, 3.4), 'R'); shine_l = 1 + .5 * bump(s, 2.80, 2.92, 3.02, 3.4)
    for n, (o, sc) in GLINTS.items():
        if n[-1] == 'L': o.scale = sc * shine_l
    keep = path([(.62, .2), (.86, 1.), (2.36, 1.), (2.60, .2)], s)
    if keep < .9: return      # shorter than that it is only a stub on the lip
    tip = flow(STROKES, s) * K; J_ = H.inverted() @ WHERE('jaw'); root = J_ @ V(-.3, -1.2, HZ - 2.42 * K); lip = J_ @ V(-.75, -3.75, HZ - 2.36 * K + .34); a = V(lip.x, 0, lip.z - HZ + .12); pts = [root.lerp(lip, k / 5) for k in range(5)];
    mid = (a + tip) / 2 + V(-.16 * abs(tip.z - a.z), 0, 0) * (1 if tip.x < -2.4 else .3); rise = min(1., max(0., (-tip.x - 2.9) / .6)) * min(1., max(0., (1.6 - tip.z) / 1.6)); mid.z += 1.5 * rise; row = []      # over the upper lip, never along the lower one, which would cut it in two
    for k in range(37):
        u = k / 36; p = a * (1 - u) ** 2 + mid * 2 * u * (1 - u) + tip * u * u; row.append(V(p.x, front(p.x, p.z + HZ) - .30 - .3 * rise * math.sin(math.pi * u), p.z + HZ))
    ys = [p.y for p in row]
    for _ in range(7): ys = [min(ys[k], (ys[max(0, k - 1)] + ys[k] + ys[min(36, k + 1)]) / 3) for k in range(37)]      # it is stretched over the hollows, not pressed into them
    pts += [V(p.x, y, p.z) for p, y in zip(row, ys)]; 
    for _ in range(4): pts = [pts[0]] + [(pts[k - 1] + pts[k] * 2 + pts[k + 1]) / 4 for k in range(1, len(pts) - 1)] + [pts[-1]]
    pts = [H @ p for p in cut(pts, keep)]; f = (H.to_3x3() @ V(0, -1, 0)).normalized(); long_ = sum((b - a).length for a, b in zip(pts, pts[1:])); cap = min(.45, 1.25 / max(.5, long_))
    lay(pts, lambda u: tipped(u, path([(0, .72), (.3, .70), (.62, .98), (.85, 1.14), (1, 1.08)], u) * (.84 + .16 * min(1., long_ / 5.5)), cap), lambda u: tipped(u, .36, cap), f)


# ---------------------------------------------------------------- his skin takes on other colours
COLOUR = 4.4
def colour_change(s):
    b = base(s / COLOUR); wind = bump(s, .06, .34, .55, .95); pop = bump(s, .95, 1.12, 1.35, 1.7); see = bump(s, 1.10, 1.50, 3.02, 3.50); wow = bump(s, 2.44, 2.56, 2.86, 3.1); grin = bump(s, 2.90, 3.10, 3.55, 3.95); m = max(wind, pop, see, grin)
    shimmy = lambda lag: bump(s, .45 + lag, .7 + lag, 1.0 + lag, 1.3 + lag) * math.sin(TAU * 2.6 * (s - lag)) + .6 * bump(s, 3.25 + lag, 3.4 + lag, 3.7 + lag, 4.05 + lag) * math.sin(TAU * 2.6 * (s - lag))
    turn = path([(1.55, 0.), (1.80, 1.), (2.20, 1.), (2.45, 0.)], s); eyes = max(wind * (1 - bump(s, .98, 1.04, 9, 10)), 0); bow = see * (1 - grin)
    return dict(lean=b['lean'] + 4 * wind - 3 * pop + 4.5 * shimmy(.12) + 3 * bow, hip=b['hip'] - 5 * wind + 9 * shimmy(0), twist=lerp(b['twist'], -4, see) + 7 * shimmy(.16), reach=.955 - .075 * wind + .015 * pop - .02 * wow, stretch=b['stretch'] - .03 * wind + .035 * pop, shrug=b['shrug'] + 17 * wind - 6 * pop + 7 * wow + 5 * bow,
                look=lerp(lerp(lerp(b['look'], 0, wind), -25 - 4 * turn, see), 8, grin), nod=lerp(b['nod'], 9, wind) - 9 * pop + 25 * bow - 13 * wow - 6 * grin, tilt=lerp(b['tilt'], 2, wind) + 5 * shimmy(.3) + (4 + 9 * turn) * bow + 4 * grin,
                eye=(lerp(lerp(b['eye'][0], -4, see), 4, grin), lerp(lerp(b['eye'][1], 19, see), 0, grin)), lids=min(1, max(b['lids'] * (1 - m) if s < 1 else 0., .98 * eyes, bump(s, 2.18, 2.23, 2.25, 2.33), .10 * smooth((s - 4.1) / .3))), squint=-11 * max(pop, wow, .6 * see, .7 * grin), frown=.0,
                jaw=8 * pop + 14 * wow + 13 * grin + 3 * see, legs=b['legs'] + 8 * shimmy(.05) - 7 * wind, tail=16 * shimmy(-.1) - 10 * wind + 7 * see * math.sin(TAU * .9 * s), kick=.35 + .6 * pop, free=(max(see, .6 * wind), V(-1.2, -4.2, -7.0).lerp(V(-5.3, -6.0, .5), see) + V(-.6, .4, 1.6) * wow, rz(-62 * turn) @ ry(60 + 42 * see - 10 * wow)),
                fingers=[(u + 11 * see * math.sin(TAU * 1.7 * (s - .05 * i)) , v) for i, (u, v) in enumerate(mixb(mixb(wave5(LOOSE, s / COLOUR, .42, 6), GRIP, .8 * wind), OPEN, see))])


def steady(s, *keys):
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if s < b: return max(0., u + (v - u) * (s - a) / (b - a)) if s > a else u
    return 1.
def colour_after(s, t): waves(steady(s, (.42, 0.), (.74, .42), (1.52, 1.)), steady(s, (1.84, 0.), (2.14, .42), (2.92, 1.)), steady(s, (3.04, 0.), (3.32, .42), (4.06, 1.)))      # quick along the tail, slower through body, arms and head


# ---------------------------------------------------------------- a long stretch on the floor
def aim_hand(n, along, palm):
    """Turns a hand so that the fingers point one way and the palm looks another."""
    a = (B['hand.' + n].tail_local - B['hand.' + n].head_local).normalized(); p = V(0, -1, 0); one = Matrix((a, p, a.cross(p))).transposed(); x = along.normalized(); y = (palm - x * palm.dot(x)).normalized(); two = Matrix((x, y, x.cross(y))).transposed(); return (two @ one.transposed()).to_quaternion()


STRETCH = 4.6
def stretch(t):
    s = t * STRETCH; plain_again(); idle(t); update()
    down = path([(.35, 0.), (1.05, 1.), (3.02, 1.), (3.72, 0.)], s); long = path([(.95, 0.), (1.55, .80), (2.62, 1.16), (3.08, 0.)], s) + .05 * bump(s, 1.5, 1.7, 2.4, 2.7) * math.sin(TAU * 1.1 * (s - 1.5)); yawn = path([(1.10, 0.), (1.50, .62), (2.02, 1.), (2.30, .92), (2.66, 0.)], s); wake = bump(s, .05, .3, .5, .9); shake = bump(s, 3.55, 3.75, 4.1, 4.45)
    if s < .04: return
    quiver = long * bump(s, 1.7, 2.0, 2.5, 2.8) * math.sin(TAU * 5.3 * s); wavy = down * bump(s, 1.0, 1.4, 2.5, 3.2); yaw = 64 * path([(.25, 0.), (.85, 1.), (3.25, 1.), (3.95, 0.)], s); T = rz(yaw); k = down; z0 = -.15 * k
    hands0 = {n: P['hand.ik.' + n].head.copy() for n in 'LR'}; hq0 = {n: P['hand.ik.' + n].matrix.to_quaternion() @ rest['hand.ik.' + n].inverted() for n in 'LR'}; b0 = sin(t, .1, 2); w = sin(t, .05)
    place('root', T @ V(0, 3.6 * k - .6 * long, 0) + V(0, 0, lerp(0, -.7, k) + .9 * long - .5 * wake), T @ ry(-1.2 * w * (1 - k)) @ rx(66 * k + 50 * long + 5 * wake))
    sh = lambda lag: shake * math.sin(TAU * 3.4 * (s - lag))
    fk('pelvis', ry(2.5 * w * (1 - k) + 7 * sh(0)) @ rx(-4 * long), 1 + .05 * long, 1.05); fk('spine', ry(-1.25 * w * (1 - k) - 5 * sh(.05)) @ rx(-9 * k - 12 * long - .7 * b0), 1 + .008 * b0 + .07 * long, 1.07); fk('chest', ry(-1.25 * w * (1 - k) - 6 * sh(.08)) @ rx(-8 * k - 13 * long - 1.1 * b0), 1 + .012 * b0 + .05 * long); fk('clav.L', ry(-14 * long)); fk('clav.R', ry(14 * long))
    look = curve([(.06, -14), (.34, -12), (.54, 13), (.86, 11)], t) * (1 - max(k, wake, shake))
    fk('neck', ry(.9 * w * (1 - k)) @ rx(-20 * k - 4 * long - 9 * yawn + 4 * wake) @ rz(.4 * look + 6 * sh(.12) - 5 * k - 11 * yawn), 1 + .06 * long); fk('head', ry(1.1 * w * (1 - k) + 5 * sh(.16)) @ ry(7 * yawn * math.sin(TAU * .55 * (s - 1.2))) @ rx(-22 * k - 4 * long - 13 * yawn + 7 * wake) @ rz(.7 * look - 16 * k - 24 * yawn + 9 * sh(.18))); update()
    for i, (n, sd) in enumerate((('L', 1), ('R', -1))):
        # the feet turn with him, one after the other; in the stretch one hand after the other walks a little further
        step = path([(.30 + .2 * i, 0.), (.60 + .2 * i, 1.), (3.25 + .3 * i, 1.), (3.6 + .3 * i, 0.)], s); lift = 1.6 * (bump(s, .30 + .2 * i, .43 + .2 * i, .47 + .2 * i, .6 + .2 * i) + bump(s, 3.25 + .3 * i, 3.4 + .3 * i, 3.45 + .3 * i, 3.6 + .3 * i)); Q = rz(64 * step)
        place('foot.ik.' + n, V(0, 0, SOLE + 1.0 + lift) + Q @ V(2.9 * sd, -.2 + 3.4 * step, 0), Q @ rz(16 * sd) @ rx(-66 + 9 * min(2.5, lift))); point('knee.' + n, head('thigh.' + n) + T @ V(6 * sd, -9, 2)); curl('toe', n, mixb(FLAT, [(15, 12), (20, 14), (22, 14), (20, 14), (15, 12)], long))
        d_ = path([(.45 + .12 * i, 0.), (1.0 + .12 * i, 1.), (3.0 + .1 * i, 1.), (3.5 + .1 * i, 0.)], s); far = path([(1.02 + .16 * i, 0.), (1.42 + .16 * i, .80), (1.86 + .24 * i, .80), (2.04 + .24 * i, 1.16), (2.72, 1.16), (3.08, 0.)], s); pat = .9 * bump(s, 1.86 + .24 * i, 1.93 + .24 * i, 1.97 + .24 * i, 2.04 + .24 * i); floor_ = T @ V((3.0 + .5 * far) * sd, -5.2 - 5.2 * far, 0) + V(0, 0, SOLE + .35 + pat); p = hands0[n].lerp(floor_, d_) + V(0, 0, 1.6 * math.sin(math.pi * d_)); q = hq0[n].slerp(aim_hand(n, T @ V(.12 * sd, -1, -.12), V(0, 0, -1)), d_)
        point('elbow.' + n, head('uparm.' + n) + T @ V(7 * sd, 6, lerp(-3, 5, d_))); place('hand.ik.' + n, p, q); curl('finger', n, mixb(wave5(LOOSE, t, .1 + .2 * i, 4), OPEN, max(d_ * .6, long)))
    for i in range(7):      # it swings sideways, and when he is down it is lifted, straight and trembling
        bend = ((3.5 + 1.8 * i) * sin(t, .15 + .055 * i) + (22 if i == 0 else 13 if i < 4 else -16)) * (1 - k); lift = (10 if i == 0 else 7 if i < 4 else -3) * (1 - k) + k * lerp((-6, -4, 2, 6, 8, 8, 8)[i], (-30, -18, -10, -3, 4, 9, 12)[i], long) + (1.4 + .7 * i) * quiver + (1.5 + 1.6 * i) * wavy * math.sin(TAU * .85 * s - .55 * i)
        fk(f'tail{i}', ry(bend) @ rx(lift) @ Quaternion((0, .57, .82), R((6 + 3 * i) * sh(.05 * i) + 7 * k * (1 - long) * math.sin(TAU * .8 * s - .6 * i))))
    for i in range(2): fk(f'scarf{i}a', ry(4 * sin(t, .24 + .05 * i) + 12 * sh(.15 + .05 * i)) @ rx(-5 - 62 * k)); fk(f'scarf{i}b', ry(5 * sin(t, .33 + .05 * i) + 14 * sh(.22 + .05 * i)) @ rx(-3 - 10 * k))
    face(34 * yawn + 5 * bump(s, 2.70, 2.78, 2.84, 2.95) + 9 * bump(s, 3.86, 4.0, 4.25, 4.5), min(1, max(.10 * smooth((s - 4.2) / .3), .10 * (1 - smooth(s / .2)), .55 * wake, bump(s, 1.22, 1.50, 2.50, 2.74), bump(s, 3.55, 3.65, 3.86, 3.96))), -8 * bump(s, 3.9, 4.0, 4.25, 4.5), (.6 * curve([(.0, -14), (.28, -12), (.48, 13), (.8, 11)], t) * (1 - max(k, wake)), 3))
    if yawn > .25:      # his tongue curls up at the tip, as in every good yawn
        update(); J_ = WHERE('jaw'); r_ = smooth((yawn - .25) / .5); a, b_, c_ = V(0, -.8, HZ - 2.7 * K), V(0, -3.3, HZ - 2.62 * K), V(0, -3.7, HZ - 2.62 * K + 1.9 * r_); pts = [J_ @ (a * (1 - u) ** 2 + b_ * 2.4 * u * (1 - u) * .8333 + c_ * u * u) for u in (k_ / 24 for k_ in range(25))]
        lay(pts, lambda u: tipped(u, path([(0, 1.5), (.6, 1.45), (1, 1.1)], u) * (.6 + .4 * r_), .34), lambda u: tipped(u, .42, .34), (J_.to_3x3() @ V(0, -.5, 1)).normalized())


# ---------------------------------------------------------------- he lands: the knees take it, the arms fly past, a small hop, and he stands
LAND = 14
def landing(t):
    plain_again(); s = t * (LAND - 1) / 20; z = lambda *k: path(list(k), s); w = sin(0, .05); air = lambda lag: path([(0, 12), (.08, 15), (.21, 1), (.37, 13), (.52, -3), (.65, 0)], s - lag)
    left = flow([(0, V(7.4, -2.1, 3.9)), (.06, V(7.7, -2.7, 1.2)), (.14, V(5.8, -4.4, -3.4)), (.23, V(4.6, -4.2, -4.4)), (.37, V(5.0, -1.6, -6.0)), (.52, V(2.4, -1.6, -7.9)), (.65, V(2.7, -1.4, -7.9 + .15 * sin(0, .1, 2)))], s); q = max(0, s - .02) if s < .6 else s
    right = flow([(0, V(-7.2, -2.1, 4.6)), (.07, V(-7.8, -2.4, 2.0)), (.16, V(-5.6, -4.8, -3.6)), (.25, V(-4.4, -4.6, -4.2)), (.39, V(-5.3, -1.5, -5.7)), (.53, V(-2.4, -1.6, -7.9)), (.65, V(-2.7, -1.4, -7.9 + .15 * sin(0, .1, 2)))], q)
    fist = z((0, -28), (.07, 6), (.18, 48), (.37, 52), (.52, 80), (.65, 74)); loose = [mixb(OPEN, wave5(LOOSE, 0, lag, 4), z((0, 0), (.24, .1), (.55, 1))) for lag in (.1, .3)]; hop = z((.27, 0), (.33, .7), (.37, .7), (.43, 0))
    grounded(0, crouch=z((0, .5), (.10, 4.0), (.17, 3.8), (.35, -.45), (.50, .45), (.65, 0)), press=z((0, 1.05), (.10, .89), (.17, .91), (.35, 1.06), (.50, .98), (.65, 1)), pitch=z((0, -3), (.10, 13), (.18, 18), (.36, -6), (.51, 2), (.65, 0)), bob=0., lean=lerp(1.5 * z((0, 1), (.4, 1), (.6, 0)), -1.2 * w, z((.3, 0), (.65, 1))),
             hip=2.5 * w * z((.3, 0), (.65, 1)), nod=z((0, 0), (.07, -8), (.17, 3), (.32, -14), (.48, 5), (.65, 0)), tilt=lerp(z((0, 0), (.17, 5), (.36, -4), (.5, 0)), 2 * w, z((.3, 0), (.65, 1))), look=-8.6 * z((.3, 0), (.65, 1)), arms=(left, right), fists=(ry(fist), ry(-fist)), fingers=loose,
             feet=((0, hop), (0, hop)), wide=z((0, 3.7), (.29, 3.7), (.42, 2.9)), jaw=z((0, 18), (.08, 12), (.14, 2), (.25, 2), (.38, 10), (.52, 4), (.65, 0)), lids=z((0, 0), (.04, .1), (.09, 1), (.20, 1), (.28, 0), (.5, 0), (.65, .09)), squint=z((0, -8), (.3, -8), (.5, 0)),
             eye=(.6 * -8.6 * z((.3, 0), (.65, 1)), 3), shrug=z((0, 14), (.12, -6), (.2, 9), (.36, -5), (.52, 1), (.65, 0)))
    tail(lambda i: (3.5 + 1.8 * i) * sin(0, .15 + .055 * i) + (22 if i == 0 else 13 if i < 4 else -16), lambda i: (10 if i == 0 else 7 if i < 4 else -3) + air(.012 * i) * (1.1 if i < 4 else .8))
    for i in range(2):
        g = path([(0, -62), (.08, -52), (.16, 3), (.34, -30), (.50, 3), (.65, 0)], s - .015 * i); h = path([(0, -34), (.10, -44), (.20, 6), (.38, -26), (.54, 4), (.65, 0)], s - .015 * i); br = sin(0, .1, 2)
        fk(f'scarf{i}a', ry(4 * sin(0, .24 + .05 * i)) @ rx(-5 - 2 * br + g)); fk(f'scarf{i}b', ry(5 * sin(0, .33 + .05 * i)) @ rx(-3 - 2 * br + h))


ACTS = {
    'act-tongue': ('rope', 64, 16, own_rope(tongue_catch, 4., tongue_after)), 'act-lick': ('rope', 57, 15, own_rope(eye_lick, LICK, lick_after)),
    'act-colour': ('rope', 64, 14.545, own_rope(colour_change, COLOUR, colour_after)), 'act-stretch': ('floor', 64, 13.913, stretch), 'land': ('floor', LAND, 20, landing),
}
VIEWS = {'act-tongue': (-6.6, 4.6, 42, 36), 'act-stretch': (1.5, 3.4, 40, 29), 'land': (0, 5.4, 34, 32)}
