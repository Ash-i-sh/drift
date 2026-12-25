"""Sundae the Ice Cream: a scoop of strawberry ice cream with little red berry bits, a swirl of whipped cream and a
glossy cherry on top, melting into drips round its bottom; it sits in a crisp waffle cone.
Run: blender --background --factory-startup --python build/real/sundae.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('sundae')
PINK, LIGHT, INK, BLUSH, WAFFLE, TOAST, CHERRY, CREAM = '#ffa3bb', '#ffd0dc', '#4a2233', '#ff7396', '#eab870', '#c98f4a', '#e8364f', '#fff6ea'
EYES = ((-3.0, -1.5), (3.0, -1.5))


def head_parts():
    rim = [((x, -.6 + .3 * math.cos(x), -4.2 + .2 * math.sin(x * 1.7)), (.8, .8, .75)) for x in [i * .55 - 5.2 for i in range(20)]]
    drips = []
    for x, l in ((-3.9, 1.0), (1.4, 1.3), (3.6, .7)):
        drips += capsule((x, -1.9, -4.4), (x, -2.2, -4.4 - l), .42, .34)
    scoop = ellipsoids('scoop', [((0, .4, -.2), (6.3, 5.0, 4.6)), ((0, .2, 1.8), (5.2, 4.2, 2.8))] + rim + drips, plain('s', PINK), voxel=.05)

    def ice(T):
        T.mirror()
        n = T.tex('ShaderNodeTexNoise', 3.2).outputs['Fac']
        c = T.mix(T.step(n, .35, .7), lin(PINK, .9), lin(PINK, 1.05))
        cells = T.tex('ShaderNodeTexVoronoi', 2.6)
        bits = T.mul(T.step(T.red(cells.outputs['Color']), .86, .9), T.step(cells.outputs['Distance'], .3, .18))
        c = T.mix(bits, c, lin(CHERRY, .8))
        c = T.mix(T.mul(T.spot(4.9, -3.0, .9, .45), .7), c, lin(BLUSH))
        arc = T.add(-3.35, T.mul(T.sq(T.x), .25))
        mouth = T.mul(T.mul(T.step(T.abs(T.sub(T.z, arc)), .2, .1), T.step(T.x, 1.3, 1.05)), T.step(T.y, -2.5, -3.5))
        return T.mix(mouth, c, lin(INK))
    T = Tree('ice cream')
    rough = T.tex('ShaderNodeTexNoise', 7.0)
    T.bump(T.add(rough.outputs['Fac'], T.mul(T.tex('ShaderNodeTexVoronoi', 2.6).outputs['Distance'], .4)), .45, .05)
    T.set(Base_Color=ice(T), Roughness=.42, Subsurface_Weight=.35, Subsurface_Radius=(1.0, .45, .45), Subsurface_Scale=.3, Coat_Weight=.25, Coat_Roughness=.2)
    scoop.data.materials[0] = T.mat
    top = surface(scoop, 1.2, 3.0)
    swirl = []
    for i in range(70):
        t = i / 69; a = t * 3.2 * math.tau; r = 2.1 * (1 - t) + .25
        swirl.append(((1.2 + r * math.cos(a) * .9, top + 1.2 + r * math.sin(a) * .7, 2.7 + t * 2.4), (.62 * (1 - .55 * t) + .2,) * 3))
    cream = ellipsoids('cream', swirl, plain('cream', CREAM, rough=.38, sss=.35, sheen=.3, bump=.12, bump_scale=10), voxel=.04, smooth=6)
    berry = sphere('cherry', (.5, top + .9, 5.4), 1.0, plain('cherry', CHERRY, rough=.12, coat=1.0, sss=.25))
    stem = ellipsoids('stem', cone((.5, top + 1.0, 6.2), (1.3, top + 1.2, 7.8), .14, .1, 1.0, .04, bend=(-.3, 0, .2)), plain('stem', '#6b8f3a', rough=.5), voxel=.02, smooth=2)
    eyes = [sphere(f'eye {i}', (x, surface(scoop, x, z) + .4, z), .78, glossy_eye(INK, size=.78)) for i, (x, z) in enumerate(EYES)]
    return [scoop, cream, berry, stem], eyes


def cone_parts():
    shape = [((0, 0, z), (max(.3, 5.1 * (z + 8.7) / 8.8), max(.3, 5.1 * (z + 8.7) / 8.8) * .55, .25)) for z in [.1 - i * .1 for i in range(88)]]  # open at the top: the scoop sits in it
    rim = ring((0, 0, .45), 5.25, 2.95, .55, n=100)
    T = Tree('waffle')
    d1 = T.tex('ShaderNodeTexWave', 1.0, wave_type='BANDS', bands_direction='DIAGONAL').outputs['Fac']
    d2 = T.n.new('ShaderNodeTexWave'); d2.wave_type = 'BANDS'; d2.bands_direction = 'DIAGONAL'; d2.inputs['Scale'].default_value = 1.0
    flip = T.n.new('ShaderNodeCombineXYZ'); T.put(flip.inputs[0], T.mul(T.x, -1.0)); T.put(flip.inputs[1], T.y); T.put(flip.inputs[2], T.z)
    T.t.links.new(flip.outputs[0], d2.inputs['Vector'])
    grid = T.math('MAXIMUM', T.step(d1, .2, .06), T.step(d2.outputs['Fac'], .2, .06))
    toast = T.tex('ShaderNodeTexNoise', 3.0).outputs['Fac']
    c = T.mix(grid, T.mix(T.step(toast, .3, .75), lin(WAFFLE, .92), lin(WAFFLE, 1.06)), lin(TOAST))
    T.bump(T.sub(1.0, grid), .5, .08)
    T.set(Base_Color=c, Roughness=.7, Sheen_Weight=.15)
    body = ellipsoids('cone', shape + rim, T.mat, voxel=.05, smooth=5)
    return [body]


figure(head_parts, lambda eyes: lids(eyes, '#e07f9a', INK, fuzz=.2), {'torso': cone_parts})
