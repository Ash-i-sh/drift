"""Fern the Sprout: a round, waxy green seedling with a paler patch where the light falls, two baby leaves on top,
pink cheeks, and two real leaves, with their veins, for hands.
Run: blender --background --factory-startup --python build/real/fern.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('fern')
GREEN, LIGHT, DEEP, INK, BLUSH, LEAF = '#86d66f', '#bdf08f', '#4f9f4a', '#23401f', '#ff9dbb', '#6cc35a'
EYES = ((-2.0, -.5), (2.0, -.5))


def plant(T, base=GREEN):
    """Waxy plant skin: tiny cells, a little lighter at their middles."""
    cells = T.tex('ShaderNodeTexVoronoi', 9.0)
    c = T.mix(T.step(cells.outputs['Distance'], .45, .2), lin(base, .9), lin(base, 1.06))
    return T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.0).outputs['Fac'], .35, .7), c, lin(base, .95))


def head_parts():
    bulb = ellipsoids('bulb', [((0, .4, -1.2), (5.5, 4.6, 4.3)), ((0, .4, 1.0), (4.6, 3.9, 2.6)), ((0, .4, 2.6), (1.1, 1.0, 1.2))], plain('b', GREEN), voxel=.05)

    def skin(T):
        c = plant(T)
        c = T.mix(T.mul(T.spot(-3.2, 1.6, 1.8, 1.0), .65), c, lin(LIGHT))  # where the light falls
        c = T.mix(T.step(T.z, -4.0, -5.3), c, lin(DEEP))
        T.mirror()
        c = T.mix(T.mul(T.spot(4.0, -2.0, .85, .45), .75), c, lin(BLUSH))
        arc = T.add(-3.2, T.mul(T.sq(T.x), .3))
        mouth = T.mul(T.mul(T.step(T.abs(T.sub(T.z, arc)), .14, .06), T.step(T.x, 1.2, .95)), T.step(T.y, -3.0, -4.2))
        return T.mix(mouth, c, lin(INK))
    T = Tree('sprout skin'); T.bump(T.tex('ShaderNodeTexVoronoi', 9.0).outputs['Distance'], .15, .02)
    T.set(Base_Color=skin(T), Roughness=.35, Coat_Weight=.5, Coat_Roughness=.15, Subsurface_Weight=.35, Subsurface_Radius=(.6, 1.0, .4), Subsurface_Scale=.3)
    bulb.data.materials[0] = T.mat
    baby = []
    for side in (-1, 1):
        a = math.radians(38 * side)
        for i in range(24):
            t = i / 23; w = 1.25 * math.sin(math.pi * min(1, t * 1.05)) + .1
            baby.append(((side * .4 + math.sin(a) * 3.0 * t, .4 - .6 * math.sin(math.pi * t), 3.4 + math.cos(a) * 3.0 * t), (w, .28, w * .8)))
    sprouts = ellipsoids('baby leaves', baby, leaf_material('baby leaf', DEEP), voxel=.03, smooth=5)
    eyes = [sphere(f'eye {i}', (x, surface(bulb, x, z) + .38, z), .72, glossy_eye(INK, size=.72)) for i, (x, z) in enumerate(EYES)]
    return [bulb, sprouts], eyes


def leaf_material(name, colour):
    """A leaf: a pale midrib, side veins running out to the edge, and light shining through it."""
    T = Tree(name)
    mid = T.step(T.abs(T.x), .12, .05)
    side = T.tex('ShaderNodeTexWave', 2.2, wave_type='BANDS', bands_direction='Z')
    warp = T.n.new('ShaderNodeCombineXYZ'); T.put(warp.inputs[0], T.x); T.put(warp.inputs[1], T.y); T.put(warp.inputs[2], T.add(T.z, T.mul(T.abs(T.x), .9)))
    T.t.links.new(warp.outputs[0], side.inputs['Vector'])
    veins = T.math('MAXIMUM', mid, T.mul(T.step(side.outputs['Fac'], .1, .03), .7))
    c = T.mix(veins, plant(T, colour), lin(LIGHT, .95))
    T.bump(veins, -.3, .03)
    T.set(Base_Color=c, Roughness=.38, Coat_Weight=.4, Coat_Roughness=.2, Subsurface_Weight=.4, Subsurface_Radius=(.5, 1.0, .3), Subsurface_Scale=.2)
    return T.mat


def leaf():
    shape = []
    for i in range(60):
        t = i / 59; w = 1.75 * math.sin(math.pi * t ** .8) * (1 - .25 * t) + .08
        shape.append(((0, -.25 * math.sin(math.pi * t), -.2 - 7.3 * t), (w, .2, .22)))
    stalk = capsule((0, 0, 0), (0, 0, -.8), .22, .2)
    return [ellipsoids('leaf', shape + stalk, leaf_material('leaf', LEAF), voxel=.03, smooth=4)]


figure(head_parts, lambda eyes: lids(eyes, DEEP, INK, fuzz=.1), {'leaf': leaf}, {'leaf': 7.6})
