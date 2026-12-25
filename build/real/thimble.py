"""Thimble the Spider: a round, velvety purple spider with a paler tuft, two big shiny eyes and two little ones above
them, pink cheeks and a small smile, on eight furry legs with orange tips.
Run: blender --background --factory-startup --python build/real/thimble.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('thimble'); soft_rim(.5)
BODY, LIGHT, INK, BLUSH, LEG, FOOT = '#6c58a6', '#9a84d6', '#241c3a', '#ff9dbb', '#8571c2', '#ffc46b'
EYES = ((-2.5, 0.0), (2.5, 0.0))


def velvet(T, base=BODY):
    return T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.6).outputs['Fac'], .3, .72), lin(base, .85), lin(base, 1.12))


def head_parts():
    body = ellipsoids('body', [((0, .4, .1), (5.4, 4.6, 4.3)), ((0, .9, 1.4), (4.6, 4.0, 3.2))], plain('b', BODY), voxel=.05)

    def coat(T):
        c = T.mix(T.mul(T.spot(-2.4, 3.1, 1.9, 1.1), .8), velvet(T), lin(LIGHT))
        T.mirror()
        c = T.mix(T.mul(T.spot(4.0, -2.0, .85, .45), .7), c, lin(BLUSH))
        arc = T.add(-3.05, T.mul(T.sq(T.x), .3))
        mouth = T.mul(T.mul(T.step(T.abs(T.sub(T.z, arc)), .13, .055), T.step(T.x, 1.15, .9)), T.step(T.y, -3.0, -4.2))
        return T.mix(mouth, c, lin(INK))

    def bare(v):
        if v.y > -1.5: return 1.0
        d = min(math.hypot(abs(v.x) - 2.5, v.z) / 1.25, math.hypot(abs(v.x) - .9, v.z - 2.1) / .55, math.hypot(v.x / 1.4, (v.z + 3.0) / .5))
        return max(0.0, min(1.0, (d - .85) / .3))
    fur(body, coat, length=.32, count=9000, children=14, thick=.024, comb=(0, .2, -.35), clump=.25, rough=.1, density=bare)
    eyes = []
    for i, (x, z) in enumerate(EYES):
        e = sphere(f'eye {i}', (x, surface(body, x, z) + .55, z), 1.15, glossy_eye(INK, iris='#fbf8ff', pupil_r=.52, ring='#d8d0ee', size=1.15))
        e.rotation_euler.z = math.radians(-22 if x < 0 else 22)  # looking in a little, as the drawing does
        eyes.append(e)
    little = [sphere(f'little eye {i}', (x, surface(body, x, 2.1) + .2, 2.1), .4, glossy_eye(INK, size=.4)) for i, x in enumerate((-.9, .9))]
    return [body] + little, eyes


def leg(name, length, r0, r1, foot=False):
    o = straight(name, length, [(0, r0), (.08, r0 * 1.1), (.5, (r0 + r1) / 2), (1, r1)], plain(name, LEG), end=[((0, 0, -length), (r1 * 1.15,) * 3)])
    tip = -length + 1.4 if foot else -99

    def colour(T):
        c = velvet(T, LEG)
        c = T.mix(T.mul(T.step(T.abs(T.add(T.z, .25)), .3, .15), .5), c, lin(INK))  # a darker band at the joint
        return T.mix(T.step(T.z, tip + .4, tip - .4), c, lin(FOOT))
    fur(o, colour, length=.24, count=1800, children=10, thick=.022, comb=(0, .1, -.7), clump=.3)
    return [o]


figure(head_parts, lambda eyes: lids(eyes, BODY, INK, fuzz=.3),
       {'leg-upper': lambda: leg('leg-upper', 5.2, .62, .5), 'leg-lower': lambda: leg('leg-lower', 5.2, .5, .42, True)},
       {'leg-upper': 5.2, 'leg-lower': 5.2})
