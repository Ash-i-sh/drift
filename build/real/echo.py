"""Echo the Bat: a soft purple bat with big pointed ears, pink inside, a paler tuft on the brow, round shiny eyes, a
little snub nose and two tiny fangs; thin wings of stretched skin over long finger bones, and small clawed feet.
Run: blender --background --factory-startup --python build/real/echo.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('echo'); soft_rim(.45)
FUR, LIGHT, PINK, INK, NOSE, BONE, SKIN = '#7a67a8', '#a592d4', '#ffb0c8', '#241c3a', '#4c3e70', '#4c3e70', '#9c7fc4'
EYES = ((-2.5, -1.0), (2.5, -1.0))
# The open wing, as kinds.bat draws it at full stretch: shoulder, the bend of the arm, elbow, tip, the three lower points.
WING = dict(S=(2, -2.4), C=(4.6, -4.2), E=(8, -5.4), T=(16, -3.5), L0=(12, 2.6), L1=(7.6, 4.4), L2=(1.2, 4.6))


def soft(T, base=FUR):
    return T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.6).outputs['Fac'], .3, .72), lin(base, .86), lin(base, 1.1))


def head_parts():
    head = ellipsoids('head', [((0, .4, -1.2), (5.2, 4.3, 3.7)), ((0, -2.3, -2.7), (1.7, 1.3, 1.1)), ((0, .4, .6), (4.0, 3.5, 2.6))], plain('h', FUR), voxel=.05)

    def face(T):
        c = T.mix(T.mul(T.spot(-1.0, 1.0, 1.6, .9), .8), soft(T), lin(LIGHT))
        T.mirror()
        c = T.mix(T.mul(T.mul(T.step(T.x, 1.15, .9), T.step(T.abs(T.add(T.z, 3.55)), .2, .1)), T.step(T.y, -2.0, -3.4)), c, lin(INK))
        return c

    def bare(v):
        if v.y > -1.0: return 1.0
        d = min(math.hypot(abs(v.x) - 2.5, v.z + 1.0) / 1.2, math.hypot(v.x / .9, (v.z + 2.5) / .6), math.hypot(v.x / 1.4, (v.z + 3.55) / .4))
        return max(0.0, min(1.0, (d - .85) / .3))
    fur(head, face, length=.4, count=9000, children=14, thick=.024, comb=(0, .3, -.4), density=bare)
    ears = ellipsoids('ears', [s for side in (-1, 1) for s in cone((3.2 * side, .7, .9), (5.0 * side, .9, 5.2), 1.75, .1, .3, .05, bend=(-.2 * side, 0, 0))],
                      plain('ear', FUR, rough=.5, sheen=.4, sss=.3), voxel=.035, smooth=5)
    inner = ellipsoids('inner ears', [s for side in (-1, 1) for s in cone((3.35 * side, .35, 1.4), (4.85 * side, .5, 4.7), 1.15, .1, .2, .05, bend=(-.2 * side, 0, 0))],
                       plain('inner ear', lambda T: T.mix(T.step(T.z, 2.0, 4.0), lin('#f094b4'), lin(PINK)), rough=.5, sheen=.2, sss=.5, bump=.15, bump_scale=10), voxel=.03, smooth=5)
    fur(ears, lambda T: soft(T), length=.2, count=1600, children=8, comb=(0, 0, .6), density=lambda v: 1.0 if v.y > .8 else 0.0, name='ear')
    ny = surface(head, 0, -2.5)
    nose = ellipsoids('nose', [((0, ny - .15, -2.5), (.7, .4, .45))] + [((s * .3, ny - .45, -2.55), (.2, .15, .17)) for s in (-1, 1)],
                      plain('nose', NOSE, rough=.35, coat=.5, bump=.1, bump_scale=20), voxel=.02, smooth=3)
    fangs = ellipsoids('fangs', [s for x in (-1.15, 1.15) for s in cone((x, surface(head, x, -3.4) + .05, -3.35), (x * .95, surface(head, x, -3.4) - .05, -4.1), .2, .04, .8, .03)],
                       plain('fang', '#ffffff', rough=.2, coat=.8), voxel=.02, smooth=2)
    eyes = []
    for i, (x, z) in enumerate(EYES):
        e = sphere(f'eye {i}', (x, surface(head, x, z) + .45, z), .95, glossy_eye(INK, iris='#fbf8ff', pupil_r=.55, ring='#d6cdef', size=.95))
        e.rotation_euler.z = math.radians(-20 if x < 0 else 20); eyes.append(e)
    return [head, ears, inner, nose, fangs], eyes


def quad(a, c, b, n=16):
    return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * c[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * c[1] + t * t * b[1]) for t in [i / n for i in range(n)]]


def wing():
    W = WING; out = quad(W['S'], W['C'], W['E']) + [W['E']] + [(W['E'][0] + (W['T'][0] - W['E'][0]) * t, W['E'][1] + (W['T'][1] - W['E'][1]) * t) for t in [i / 12 for i in range(1, 12)]]
    last = W['T']
    for q in (W['L0'], W['L1'], W['L2']):
        out += quad(last, ((last[0] + q[0]) / 2, (last[1] + q[1]) / 2 - 1.7), q); last = q
    out += [(W['L2'][0] + (W['S'][0] - W['L2'][0]) * t, W['L2'][1] + (W['S'][1] - W['L2'][1]) * t) for t in [i / 8 for i in range(8)]]
    me = bpy.data.meshes.new('membrane'); bm = bmesh.new()
    vs = [bm.verts.new((x, 0, -y)) for x, y in out]
    for a, b in zip(vs, vs[1:] + vs[:1]): bm.edges.new((a, b))
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges[:])
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('membrane', me); S.collection.objects.link(o)
    sol = o.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = .1; sol.offset = 0
    T = Tree('wing skin')
    wrinkle = T.tex('ShaderNodeTexWave', 1.6, wave_type='BANDS', bands_direction='X')
    T.bump(T.add(T.mul(wrinkle.outputs['Fac'], .5), T.tex('ShaderNodeTexNoise', 6).outputs['Fac']), .2, .03)
    T.set(Base_Color=T.mix(T.step(T.tex('ShaderNodeTexNoise', 1.5).outputs['Fac'], .3, .7), lin(SKIN, .88), lin(SKIN, 1.05)), Roughness=.45, Sheen_Weight=.3,
          Subsurface_Weight=.6, Subsurface_Radius=(1.0, .5, .8), Subsurface_Scale=.3, Coat_Weight=.15)
    o.data.materials.append(T.mat)
    p = lambda k: (W[k][0], -.15, -W[k][1])
    bones = capsule(p('S'), (4.6, -.15, 4.2), .55, .45) + capsule((4.6, -.15, 4.2), p('E'), .45, .38) + capsule(p('E'), p('T'), .32, .14)
    for k in ('L0', 'L1'): bones += capsule(p('E'), p(k), .28, .12)
    bones += cone(p('E'), (8.3, -.2, 6.4), .3, .05, 1.0, .04)  # the thumb claw
    arm = ellipsoids('wing bones', bones, plain('bone', BONE, rough=.45, sheen=.3, sss=.2, bump=.1, bump_scale=14), voxel=.04, smooth=4)
    return [o, arm]


def foot():
    toes = [s for x in (-.35, 0, .35) for s in cone((x, -.1, -.2), (x * 1.3, -.4, -1.4), .22, .06, 1.0, .03, bend=(0, -.25, 0))]
    return [ellipsoids('foot', [((0, 0, .3), (.75, .65, .8))] + toes, plain('foot', NOSE, rough=.4, sheen=.3, bump=.1, bump_scale=16), voxel=.025, smooth=3)]


figure(head_parts, lambda eyes: lids(eyes, FUR, INK, fuzz=.25), {'wing': wing, 'foot': foot})
