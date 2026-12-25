"""Gloop the Slime: a wobbly drop of clear green jelly, glowing where the light comes through, with a few bubbles
inside, and a face of shiny black eyes, pink cheeks and a little smile.
Run: blender --background --factory-startup --python build/real/gloop.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('gloop'); S.cycles.film_transparent_glass = True
GREEN, LIGHT, DEEP, INK, BLUSH = '#57cf8d', '#a6f3c4', '#2f8f5f', '#17402f', '#ff9dbb'
# kinds.slime: the drop is 7.2 wide each way, its top 6.5 up, its bottom at the foot, 5.2 down.
EYES = ((-2.5, 1.1), (2.5, 1.1))


def width(z):
    """How wide the drop is at height z: a soft dome on a flat, spreading bottom."""
    if z > 0: return 7.35 * math.sqrt(max(0.0, 1 - (z / 6.5) ** 2.2))
    return 7.35 + .35 * math.sin(math.pi * min(1, -z / 4.4)) - (1.3 * ((-z - 4.0) / 1.2) ** 2 if z < -4.0 else 0)


def jelly():
    drop = lathe('jelly', width, -5.2, 6.5, .72, plain('j', GREEN))
    T = Tree('jelly')
    c = T.mix(T.step(T.z, -5.0, 5.5), lin(DEEP, 1.1), lin(LIGHT))
    T.set(Base_Color=c, Roughness=.2, Coat_Weight=.7, Coat_Roughness=.12, Transmission_Weight=.4, IOR=1.33,
          Subsurface_Weight=.6, Subsurface_Radius=(.4, 1.0, .6), Subsurface_Scale=1.2)
    drop.data.materials[0] = T.mat
    B = Tree('bubble'); B.set(Base_Color=lin('#ffffff'), Roughness=.0, Transmission_Weight=1.0, IOR=1.0, Coat_Weight=.6)
    bubbles = [sphere(f'bubble {i}', (x, 1.5, z), r, B.mat) for i, (x, z, r) in enumerate(((4.2, -1.6, .9), (-4.6, -2.2, .6), (2.6, 3.4, .55), (-1.8, -3.8, .4)))]
    return [drop] + bubbles


def head_parts():
    front = lambda x, z: -.72 * width(z) * math.sqrt(max(0.0, 1 - (x / max(.3, width(z))) ** 2))
    eyes = [sphere(f'eye {i}', (x, front(x, z) + .25, z), .78, glossy_eye(INK, size=.78)) for i, (x, z) in enumerate(EYES)]
    for e in eyes: e.scale = (1.0, .55, 1.15)
    arc = [(x, -1.35 + .28 * x * x) for x in [i * .1 - 1.1 for i in range(23)]]
    mouth = ellipsoids('mouth', [((x, front(x, z) - .05, z), (.15, .12, .15)) for x, z in arc], plain('mouth', INK, rough=.3, coat=.6), voxel=.02, smooth=2)
    T = Tree('blush'); T.set(Base_Color=lin(BLUSH), Roughness=.4, Alpha=.55, Subsurface_Weight=.3)
    cheeks = ellipsoids('cheeks', [((x, front(x, -.9) - .02, -.9), (.95, .12, .6)) for x in (-4.0, 4.0)], T.mat, voxel=.03, smooth=4)
    return [mouth, cheeks], eyes


def shut(eyes):
    m = plain('shut', DEEP, rough=.4)
    for e in eyes: e.data.materials[0] = m; e.scale = (1.0, .4, .22)


figure(head_parts, shut, {'jelly': jelly})
