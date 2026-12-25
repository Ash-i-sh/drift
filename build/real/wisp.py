"""Wisp the Shy Ghost: an old soft bedsheet, pale mint fading to sea green at its wavy hem, with soft folds and two
sewn-on patches; a face of dark shiny eyes, pink cheeks and a small mouth; little rounded cloth hands.
Run: blender --background --factory-startup --python build/real/wisp.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('wisp')
TOP, HEM, INK, BLUSH, ORANGE, BLUE, THREAD = '#e9fbf4', '#b9e6da', '#3a3557', '#ffb0c8', '#ffb98a', '#9fb0ff', '#4a4463'
EYES = ((-2.5, 3.0), (2.5, 3.0))


def cloth(name, top=TOP, bottom=HEM, folds=True):
    T = Tree(name)
    c = T.mix(T.step(T.z, 5.0, -8.0), lin(top), lin(bottom))
    weave = T.tex('ShaderNodeTexWave', 26.0, wave_type='BANDS', bands_direction='X').outputs['Fac']
    h = T.mul(weave, .15)
    if folds:
        warp = T.n.new('ShaderNodeCombineXYZ'); T.put(warp.inputs[0], T.add(T.x, T.mul(T.z, .12))); T.put(warp.inputs[1], T.y); T.put(warp.inputs[2], T.z)
        f = T.n.new('ShaderNodeTexWave'); f.wave_type = 'BANDS'; f.bands_direction = 'X'; f.inputs['Scale'].default_value = .55; f.inputs['Distortion'].default_value = 2.0
        T.t.links.new(warp.outputs[0], f.inputs['Vector'])
        h = T.add(h, T.mul(f.outputs['Fac'], T.step(T.z, 2.0, -6.0)))
    T.bump(h, .5, .12)
    T.set(Base_Color=c, Roughness=.75, Sheen_Weight=.6, Sheen_Roughness=.4, Subsurface_Weight=.35, Subsurface_Radius=(.8, 1.0, .9), Subsurface_Scale=.4)
    return T.mat


def sheet():
    def width(z):  # a round dome over sides that flare a little towards the hem
        return 7.4 * math.sqrt(max(0.0, 1 - ((z + .6) / 8.0) ** 2)) if z > -.6 else 7.4 + .25 * (-z - .6) / 7
    def hem(x, z):  # three tongues hang lower than the dips between them, as the drawn sheet's hem does
        return (.2 + 1.2 * (.5 + .5 * math.cos(2 * math.pi * (x - 6.17) / 4.93))) * min(1.0, max(0.0, (-4.6 - z) / 3.0))
    body = lathe('sheet', width, -7.6, 7.4, 4.6 / 7.4, cloth('sheet'), bend=hem)
    patches = []
    for (x, y, r, colour) in ((4.2, 2.8, 12, ORANGE), (-4.6, 4.0, -9, BLUE)):
        z = -y; f = surface(body, x, z) - .05
        p = ellipsoids(f'patch {colour}', [((0, 0, 0), (1.55, .08, 1.45))], cloth(f'patch {colour}', colour, colour, False), voxel=.02, smooth=2)
        st = ellipsoids(f'stitches {colour}', [((n * 1.1, -.08, s * 1.25), (.12, .05, .32)) for n in (-1, 0, 1) for s in (-1, 1)], plain('thread', THREAD, rough=.7), voxel=.015, smooth=1)
        for o in (p, st): o.location = (x, f, z); o.rotation_euler.y = math.radians(r)
        patches += [p, st]
    return [body] + patches


def head_parts():
    front = -4.6
    eyes = [sphere(f'eye {i}', (x, front - .05, z), .95, glossy_eye(INK, size=.95)) for i, (x, z) in enumerate(EYES)]
    for e in eyes: e.scale = (.95, .4, 1.25)
    arc = [(x, .05 + .3 * x * x) for x in [i * .1 - 1.0 for i in range(21)]]
    mouth = ellipsoids('mouth', [((x, front - .1, z), (.14, .1, .14)) for x, z in arc], plain('mouth', INK, rough=.4), voxel=.02, smooth=2)
    T = Tree('blush'); T.set(Base_Color=lin(BLUSH), Roughness=.6, Alpha=.6, Sheen_Weight=.5)
    cheeks = ellipsoids('cheeks', [((x, front - .02, 1.0), (1.05, .08, .6)) for x in (-3.5, 3.5)], T.mat, voxel=.03, smooth=4)
    return [mouth, cheeks], eyes


def shut(eyes):
    m = plain('shut', INK, rough=.5)
    for e in eyes: e.data.materials[0] = m; e.scale = (.95, .3, .2)


def hand():
    return [ellipsoids('hand', [((0, 0, 0), (1.75, 1.3, 1.95))], cloth('hand', TOP, TOP, False), voxel=.04, smooth=6)]


figure(head_parts, shut, {'sheet': sheet, 'hand': hand})
