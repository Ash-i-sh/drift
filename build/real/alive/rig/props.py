"""Things the characters hold or wear: headphones, a berry, a pad. Made once, shown where a move puts them."""
from body import *


def paintwork(name, color, rough=.35, coat=.4, glow=0.):
    T = Tree(name); c = lin(color); T.set(Base_Color=c, Roughness=rough, Coat_Weight=coat, Coat_Roughness=.1)
    if glow: T.emit(c, glow)
    return T.mat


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
        m = Matrix(np.asarray(turn).tolist())
        for v in bm.verts: v.co = m @ v.co + Vector([float(x) for x in pos])
        for f in bm.faces: f.material_index = mat; f.smooth = True
        one_ = bpy.data.meshes.new('one'); bm.to_mesh(one_); bm.free(); whole.from_mesh(one_); bpy.data.meshes.remove(one_)
    me = bpy.data.meshes.new(name); whole.to_mesh(me); whole.free(); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); [me.materials.append(m) for m in mats]; o.hide_render = True; return o


class Prop:
    def hide(self): self.o.hide_render = True
    def pose(self, at, turn=one, size=1.): self.o.hide_render = False; self.o.matrix_world = matrix(at, turn, size)


class Phones(Prop):
    """Headphones for a head `half` units wide at the ears and `high` tall above them. They sit on a Lump and go with it."""
    def __init__(self, half, z=0., high=5., middle=(0, 0, 0), cup=1.9, y=0.):
        c = np.asarray(middle, float); shapes = []; x = half
        for s in (1, -1): shapes += [('disc', 1, (s * (x + .05), y, z - .6), (cup, cup, .5), ry(90)), ('disc', 0, (s * (x + .75), y, z - .6), (cup * .93, cup * .93, .45), ry(90)), ('disc', 2, (s * (x + 1.22), y, z - .6), (cup * .52, cup * .52, .1), ry(90))]
        for i in range(261): a = math.pi * i / 260; shapes.append(('bead', 0, (math.cos(a) * (x + .75), y, z - .6 + math.sin(a) ** .8 * (high - z + .9)), (.36, .62, .36), one))
        self.o = solid('headphones', [paintwork('band', '#5b6cf0'), paintwork('cushion', '#262b45', .7, 0), paintwork('ring', '#c9d2ff', .25)], shapes); self.c = c
    def pose(self, lump, size=1.):
        s = lump.stretch; k = 1 / math.sqrt(s); at = lump(self.c); m = np.asarray(lump.turn) * np.array((k, k, s)); q = np.eye(4); q[:3, :3] = m * size; q[:3, 3] = at; self.o.hide_render = False; self.o.matrix_world = Matrix(q.tolist())


class Berry(Prop):
    def __init__(self, size=1.):
        k = size; self.o = solid('berry', [paintwork('berry', '#e8405c', .28, .8), paintwork('leaf', '#5da63f', .6, .1)], [('ball', 0, (0, 0, 0), (1.15 * k, 1.15 * k, 1.2 * k), one)] + [('ball', 1, (.55 * k * math.cos(a), .55 * k * math.sin(a), 1.08 * k), (.62 * k, .26 * k, .12 * k), rz(math.degrees(a)) @ ry(18)) for a in (0, 1.26, 2.51, 3.77, 5.03)])


class Pad(Prop):
    """A small tablet whose glowing side looks at the character; its back, with a mark on it, looks at you."""
    def __init__(self, size=1.):
        k = size; self.o = solid('pad', [paintwork('pad', '#3b4468', .32, .6), paintwork('screen', '#cfe6ff', .2, .3, .55), paintwork('mark', '#85e6ca', .4, .3, .15)], [('card', 0, (0, 0, 0), (2.9 * k, .2, 2.1 * k), one), ('card', 1, (0, .2, 0), (2.6 * k, .03, 1.8 * k), one), ('disc', 2, (0, -.21, .1), (.5 * k, .5 * k, .04), rx(90))])
