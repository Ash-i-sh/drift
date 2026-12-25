"""Nyx the Void Cat: near-black purple fur flecked with pale star hairs, lilac paws and inner ears, big glowing lime
eyes with slit pupils, a pink nose and long whiskers.
Run: blender --background --factory-startup --python build/real/nyx.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('nyx')
VOID, DUSK, LILAC, LIME, PINK, STAR = '#2b2546', '#3a3260', '#7a68c4', '#c4ff6a', '#ff9dbb', '#e9e3ff'
EYES = ((-3.2, -.05), (3.2, -.05))


def void(T, base=VOID, stars=.0):
    """Dark fur with a violet sheen and, here and there, a pale hair like a star."""
    c = T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.4).outputs['Fac'], .3, .75), lin(base, .8), lin(base, 1.15))
    if stars:
        cell = T.tex('ShaderNodeTexVoronoi', 3.2, feature='F1')
        dot = T.mul(T.step(T.red(cell.outputs['Color']), .9, .93), T.step(cell.outputs['Distance'], .22, .1))
        c = T.mix(T.mul(dot, stars), c, lin(STAR))
    return c


def head_parts():
    head = ellipsoids('head', [((0, .8, .6), (5.3, 4.4, 4.1)), ((-3.4, -.4, -1.6), (2.4, 2.6, 2.2)), ((3.4, -.4, -1.6), (2.4, 2.6, 2.2)),
                               ((0, -3.0, -1.9), (1.5, 1.4, 1.1)), ((-.65, -3.4, -2.35), (.82, .72, .66)), ((.65, -3.4, -2.35), (.82, .72, .66)),
                               ((0, -1.8, -3.3), (1.7, 1.8, 1.1))], plain('h', VOID))
    nose_y = surface(head, 0, -1.85); eye_y = [surface(head, x, z) for x, z in EYES]; pad_y = surface(head, .9, -2.4)

    def face(T):
        T.mirror(); c = void(T, stars=.6)
        stem = T.mul(T.mul(T.step(T.x, .09, .035), T.step(T.z, -2.25, -2.45)), T.mul(T.step(T.z, -2.95, -2.75), T.step(T.y, -3.3, -3.9)))
        arc = T.add(-3.18, T.mul(T.sq(T.sub(T.x, .5)), .6))
        lip = T.mul(T.mul(T.step(T.abs(T.sub(T.z, arc)), .12, .05), T.step(T.x, 1.1, .9)), T.step(T.y, -3.0, -3.7))
        return T.mix(T.math('MAXIMUM', stem, lip), c, lin('#120e20'))

    def bare(v):
        if v.y > -1.0: return 1.0
        d = min(math.hypot(abs(v.x) - 3.2, v.z + .05) / 1.35, math.hypot(v.x / .7, (v.z + 1.85) / .5))
        return max(0.0, min(1.0, (d - .85) / .3))
    fur(head, face, length=.4, count=10000, children=16, thick=.026, comb=(0, .35, -.4), density=bare,
        longer=lambda v: .55 if v.y < -2.8 and abs(v.x) < 1.6 else (1.0 if abs(v.x) > 4.2 and v.z < -.5 else .8))
    nose = ellipsoids('nose', [((0, nose_y - .18, -1.82), (.55, .3, .32)), ((0, nose_y - .1, -2.05), (.26, .24, .22))],
                      plain('nose', PINK, rough=.35, coat=.5, sss=.3, bump=.12, bump_scale=25), voxel=.025, smooth=4)
    eyes = [sphere(f'eye {i}', (x, y + .48, z), 1.2, glossy_eye('#060804', iris='#b8f25a', pupil_r=.5, ring='#3d5a14', slit=.28, size=1.2, glow=.9))
            for i, ((x, z), y) in enumerate(zip(EYES, eye_y))]
    ears = ellipsoids('ears', [s for side in (-1, 1) for s in cone((3.9 * side, .9, 2.4), (5.0 * side, 1.0, 5.45), 1.6, .1, .4)
                               + cone((3.0 * side, .9, 2.9), (4.95 * side, 1.0, 5.4), 1.1, .1, .4)], plain('e', VOID), voxel=.045, smooth=6)
    fur(ears, lambda T: void(T), length=.22, count=2600, children=10, comb=(0, 0, .7), density=lambda v: 1.0 if v.y > .55 else .25, name='ear')
    inner = ellipsoids('inner ears', [s for side in (-1, 1) for s in cone((4.0 * side, .15, 2.95), (4.85 * side, .3, 4.95), .95, .08, .3)],
                       plain('inner ear', lambda T: T.mix(T.step(T.z, 3.2, 4.8), lin('#8f74d8'), lin('#b79bff')), rough=.6, sheen=.4, sss=.3, bump=.15, bump_scale=14), voxel=.035, smooth=6)
    fur(inner, lambda T: lin('#cfc4ee'), length=.3, count=240, children=8, comb=(0, -.4, .9), name='ear tuft', density=lambda v: 1.0 if v.z < 3.5 else 0.0)
    whisk = []
    for side in (-1, 1):
        for k, (dz, droop) in enumerate(((.25, .35), (-.05, .7), (-.35, 1.1))):
            a = (.95 * side, pad_y - .2, -2.3 + dz); b = (6.4 * side, pad_y + .6, -2.2 + dz * 3 - droop)
            whisk += cone(a, b, .045, .018, 1.0, .05, bend=(0, -.2, .35))
    whiskers = ellipsoids('whiskers', whisk, plain('whisker', '#ddd6f2', rough=.3, coat=.3, sss=.4), voxel=.018, smooth=2)
    return [head, nose, ears, inner, whiskers], eyes


def torso_parts():
    body = ellipsoids('torso', [((0, 0, 3.4), (3.3, 2.7, 3.8)), ((0, -.4, 2.3), (2.9, 2.4, 2.7))], plain('t', VOID))
    fur(body, lambda T: void(T, stars=1.0), length=.42, count=7000, children=14, comb=(0, .2, -.6))
    return [body]


def limb_parts():
    sock = lambda start: lambda T: T.mix(T.step(T.z, start + .35, start - .35), void(T, DUSK, .5), void(T, LILAC, .3))
    arm = limb('arm', (4.2, along(4.2, [(0, 1.0), (.3, 1.02), (.8, .82), (1, .78)])),
               (4.6, along(4.0, [(0, .78), (.2, .8), (.6, .7), (1, .68)]) + paw(-4.5, w=.95, d=.8, h=.9, toe=.3, toe_z=-.62)), plain('a', DUSK))
    fur(arm, sock(-4.2 - 3.6), length=.3, count=3600, children=12, comb=(0, .15, -.8))
    leg = limb('leg', (4.4, along(4.4, [(0, 1.25), (.35, 1.26), (.8, .98), (1, .9)])),
               (4.6, along(4.0, [(0, .92), (.25, .94), (.65, .8), (1, .76)]) + paw(-4.7, y=-.3, w=1.05, d=1.0, h=.85, toe=.33, toe_y=-.6)), plain('c', DUSK))
    fur(leg, sock(-4.4 - 3.7), length=.3, count=4200, children=12, comb=(0, .15, -.8))
    tail = ellipsoids('tail', tail_shape(12.0, .62, .42), plain('tl', DUSK), voxel=.045, smooth=8)
    fur(tail, lambda T: void(T, DUSK, .6), length=.42, count=2600, children=14, comb=(0, .1, -1.1), clump=.3)
    return arm, leg, tail


climber(head_parts, lambda eyes: lids(eyes, '#2f2850', '#0d0a18', fuzz=.2), torso_parts, limb_parts, {'tail': 12.0})
