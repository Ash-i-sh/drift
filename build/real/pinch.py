"""Pinch the Crab: a glossy orange-red shell with a paler sheen, small bumps and a cheerful face, two black eyes on
stalks, jointed legs, and two big claws whose fingers open and snap.
Run: blender --background --factory-startup --python build/real/pinch.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('pinch')
SHELL, LIGHT, DEEP, INK, ARM, CLAW = '#ff7a4d', '#ffab85', '#d9572c', '#3a1a12', '#e8663a', '#ff7a4d'


def shell(name, base=SHELL, rest=False):
    """Crab shell: glossy, freckled with tiny bumps, paler on top."""
    def colour(T):
        dots = T.tex('ShaderNodeTexVoronoi', 5.0)
        bump = T.step(dots.outputs['Distance'], .25, .1)
        c = T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.4).outputs['Fac'], .35, .7), lin(base, .9), lin(base, 1.05))
        return T.mix(T.mul(bump, .5), c, lin(LIGHT))
    T = Tree(name, rest=rest); T.bump(T.tex('ShaderNodeTexVoronoi', 5.0).outputs['Distance'], -.25, .03)
    T.set(Base_Color=colour(T), Roughness=.28, Coat_Weight=.8, Coat_Roughness=.1, Subsurface_Weight=.1, Subsurface_Radius=(1.0, .4, .3), Subsurface_Scale=.2)
    return T.mat


def head_parts():
    body = ellipsoids('shell', [((0, .3, -.4), (6.4, 3.8, 3.6)), ((0, .5, .6), (5.6, 3.4, 2.8))]
                      + [((s * 6.1, .0, -.2), (.6, .55, .5)) for s in (-1, 1)], shell('shell'), voxel=.05)
    T = Tree('shell face')
    dots = T.tex('ShaderNodeTexVoronoi', 5.0)
    c = T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.4).outputs['Fac'], .35, .7), lin(SHELL, .9), lin(SHELL, 1.05))
    c = T.mix(T.mul(T.step(dots.outputs['Distance'], .25, .1), .5), c, lin(LIGHT))
    c = T.mix(T.mul(T.spot(-3.0, 2.0, 2.4, 1.2), .6), c, lin(LIGHT))
    c = T.mix(T.step(T.z, -2.6, -3.8), c, lin(DEEP))
    T.mirror()
    dot = T.mul(T.spot(2.0, -1.9, .42, .08), T.step(T.y, -2.0, -3.2))
    arc = T.add(-3.0, T.mul(T.sq(T.x), .28))
    mouth = T.mul(T.mul(T.step(T.abs(T.sub(T.z, arc)), .14, .06), T.step(T.x, 1.15, .9)), T.step(T.y, -2.0, -3.2))
    c = T.mix(T.math('MAXIMUM', dot, mouth), c, lin(INK))
    T.bump(dots.outputs['Distance'], -.25, .03)
    T.set(Base_Color=c, Roughness=.28, Coat_Weight=.8, Coat_Roughness=.1)
    body.data.materials[0] = T.mat
    stalks = ellipsoids('stalks', [s for x in (-3.0, 3.0) for s in cone((x, .6, 2.6), (x * 1.12, .2, 3.6), .38, .3, 1.0, .05)], shell('stalk', DEEP), voxel=.03, smooth=3)
    eyes = [sphere(f'eye {i}', (x * 1.15, .1, 3.75), .82, glossy_eye(INK, size=.82)) for i, x in enumerate((-3.0, 3.0))]
    return [body, stalks], eyes


def segment(name, length, r0, r1, colour, tip=False):
    end = cone((0, 0, -length + .6), (0, -.15, -length - .5), r1, .05, 1.0, .04) if tip else [((0, 0, -length), (r1 * 1.25,) * 3)]
    return [straight(name, length, [(0, r0), (.15, r0 * 1.12), (.85, r1 * 1.05), (1, r1)], shell(name, colour), voxel=.03, smooth=4, end=end)]


def claw():
    palm = [((0, 0, -.3), (2.2, 1.6, 1.9)), ((-.3, -.1, .9), (1.7, 1.3, 1.2))]
    fixed = [((-.9 - .25 * t, -.2, 1.4 + 2.2 * t), ((.75 - .5 * t),) * 3) for t in [i / 30 for i in range(31)]]
    return [ellipsoids('claw', palm + fixed, shell('claw', CLAW), voxel=.035, smooth=5)]


def finger():
    pts = [((.55 + .35 * math.sin(t * 2.2), -.2, 1.0 + 2.35 * t), ((.68 - .48 * t),) * 3) for t in [i / 30 for i in range(31)]]
    return [ellipsoids('finger', pts, shell('finger', CLAW), voxel=.035, smooth=5)]


figure(head_parts, lambda eyes: lids(eyes, DEEP, INK, fuzz=.1),
       {'leg-upper': lambda: segment('leg-upper', 3.4, .5, .42, DEEP), 'leg-lower': lambda: segment('leg-lower', 3.4, .42, .3, DEEP, True),
        'arm': lambda: segment('arm', 4.6, .75, .62, ARM), 'claw': claw, 'finger': finger},
       {'leg-upper': 3.4, 'leg-lower': 3.4, 'arm': 4.6}, extra={'finger': {'hx': .55, 'hy': -1.0}})
