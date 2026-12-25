"""Snowman: three balls of packed, sparkling snow, coal buttons, eyes and smile, a blue knitted beanie with a pale
cuff, twig arms and a carrot nose. head-bare is the head without the beanie, for when he wears another hat.
Run: blender --background --factory-startup --python build/real/snowman.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('snowman')
SNOW, SHADE, COAL, BLUE, CUFF, CARROT, TWIG = '#f7fbff', '#d5e4f2', '#2c3240', '#4f7fd6', '#dbe8fb', '#ff9440', '#7a5136'


def snow(name):
    """Packed snow: lumpy, with a blue shade inside and tiny glints."""
    T = Tree(name)
    lumps = T.tex('ShaderNodeTexNoise', 1.4); grain = T.tex('ShaderNodeTexNoise', 14.0)
    T.bump(T.add(lumps.outputs['Fac'], T.mul(grain.outputs['Fac'], .4)), .55, .1)
    glint = T.tex('ShaderNodeTexVoronoi', 22.0)
    T.set(Base_Color=T.mix(T.step(lumps.outputs['Fac'], .35, .7), lin(SHADE), lin(SNOW)), Roughness=.5,
          Subsurface_Weight=.6, Subsurface_Radius=(.6, .8, 1.0), Subsurface_Scale=.8, Specular_IOR_Level=.6, Coat_Weight=T.step(glint.outputs['Distance'], .1, .04))
    return T.mat


def coal(name, shapes):
    return ellipsoids(name, shapes, plain(name, COAL, rough=.7, bump=.5, bump_scale=18), voxel=.03, smooth=2)


def lumps(c, r, n=7, seed=0):
    """A few round lumps on a ball, so it is not a perfect sphere."""
    out = [(c, (r, r * .96, r))]
    for i in range(n):
        a = 2.4 * i + seed; b = math.acos(1 - 2 * ((i * .618 + seed) % 1))
        out.append(((c[0] + r * .5 * math.sin(b) * math.cos(a), c[1] + r * .5 * math.sin(b) * math.sin(a), c[2] + r * .5 * math.cos(b)), (r * .54,) * 3))  # bulges a few percent: packed by hand, still round
    return out


def base():
    return [ellipsoids('base', lumps((0, 0, 0), 7.0, 9, .3), snow('base'), voxel=.07, smooth=8)]


def middle():
    ball = ellipsoids('middle', lumps((0, 0, 9.0), 5.5, 8, 1.1), snow('middle'), voxel=.06, smooth=8)
    buttons = coal('buttons', [((1.2, surface(ball, 1.2, z) + .25, z), (.62, .45, .6)) for z in (10.4, 7.4, 4.4)])
    return [ball, buttons]


def head(hat=True):
    face = ellipsoids('face', [((0, 0, -.4), (4.4, 4.0, 3.3))], snow('face'), voxel=.05, smooth=8)
    objs = [face]
    eyes = [coal(f'eye {i}', [((x, surface(face, x, .5) + .2, .5), (.55, .4, .6))]) for i, x in enumerate((-2.0, 2.0))]
    objs.append(coal('smile', [((x, surface(face, x, z) + .18, z), (.42, .32, .42)) for x, z in ((-2.0, -1.5), (-1.0, -2.4), (0, -2.6), (1.0, -2.4), (2.0, -1.5))]))
    if hat:
        k = Tree('beanie'); rib = k.tex('ShaderNodeTexWave', 2.6, wave_type='BANDS', bands_direction='X').outputs['Fac']
        k.bump(T_add(k, rib, k.tex('ShaderNodeTexNoise', 18).outputs['Fac']), .6, .08)
        k.set(Base_Color=k.mix(k.step(rib, .3, .7), lin(BLUE, .85), lin(BLUE)), Roughness=.8, Sheen_Weight=.8, Sheen_Roughness=.5)
        objs.append(ellipsoids('beanie', [((0, 0, 2.6), (3.9, 3.6, 3.2))], k.mat, voxel=.05, smooth=6))
        c = Tree('cuff'); crib = c.tex('ShaderNodeTexWave', 3.0, wave_type='BANDS', bands_direction='X').outputs['Fac']
        c.bump(crib, .6, .08); c.set(Base_Color=c.mix(c.step(crib, .3, .7), lin(CUFF, .9), lin(CUFF)), Roughness=.8, Sheen_Weight=.8)
        objs.append(ellipsoids('cuff', ring((0, 0, 2.5), 4.0, 3.7, .7, n=90), c.mat, voxel=.05, smooth=5))
        pom = ellipsoids('pompom', [((0, .2, 5.7), (1.1, 1.0, 1.0))], plain('pom', CUFF), voxel=.04, smooth=4)
        fur(pom, lambda T: lin(CUFF), length=.35, count=900, children=10, comb=(0, 0, 0), clump=.2)
        objs.append(pom)
    return objs, eyes


def T_add(T, a, b): return T.add(a, T.mul(b, .3))


def shut(eyes):
    m = plain('closed', '#c9d8e6', rough=.6)
    for e in eyes: e.data.materials[0] = m; e.scale = (1.1, .6, .35)


def twig():
    stick = cone((0, 0, 0), (0, 0, -7.5), .32, .18, 1.0, .05, bend=(.25, 0, 0))
    for t in (-.6, .6):
        stick += cone((0, 0, -7.4), (2 * math.sin(t), 0, -7.4 - 2 * math.cos(t)), .17, .06, 1.0, .04)
    stick += cone((0, 0, -4.0), (-1.1, 0, -5.4), .14, .05, 1.0, .04)
    T = Tree('bark'); T.bump(T.tex('ShaderNodeTexWave', 3.0, wave_type='BANDS', bands_direction='X').outputs['Fac'], .4, .05)
    T.set(Base_Color=T.mix(T.step(T.tex('ShaderNodeTexNoise', 4.0).outputs['Fac'], .3, .7), lin(TWIG, .75), lin(TWIG)), Roughness=.85)
    return [ellipsoids('twig', stick, T.mat, voxel=.03, smooth=3)]


def nose():
    shape = cone((.2, 0, 0), (5.0, -.2, 0), 1.15, .12, 1.0, .05)
    T = Tree('carrot'); rings = T.tex('ShaderNodeTexWave', 1.8, wave_type='BANDS', bands_direction='X').outputs['Fac']
    T.bump(T.step(rings, .1, .03), -.4, .05)
    T.set(Base_Color=T.mix(T.step(rings, .1, .03), lin(CARROT), lin(CARROT, .8)), Roughness=.45, Subsurface_Weight=.25, Subsurface_Radius=(1.0, .5, .2), Subsurface_Scale=.2)
    return [ellipsoids('carrot', shape, T.mat, voxel=.03, smooth=4)]


boxes = {}
for k, hat in (('head', True), ('head-bare', False)):
    if not ONLY or ONLY & {k, k + '-shut'}:
        objs, eyes = head(hat)
        boxes[k] = render(k, objs + eyes, only=False)
        shut(eyes)
        boxes[k + '-shut'] = render(k + '-shut', objs + eyes, only=False)
for k, fn in (('base', base), ('middle', middle), ('twig', twig), ('nose', nose)):
    if not ONLY or k in ONLY: boxes[k] = render(k, fn())
finish(boxes, {'twig': 7.5})
