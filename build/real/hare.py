"""Hazel the Moon Rabbit: soft white fur with a lilac shade, long ears pink inside, pink cheeks and nose, and a gold
crescent moon on her brow and on a chain at her chest.
Run: blender --background --factory-startup --python build/real/hare.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('hare'); soft_rim(.35)
WHITE, LILAC, PINK, EYE, GOLD = '#f7f5ff', '#d3cff0', '#ffb7cf', '#37305a', '#f2c45a'
EYES = ((-3.0, -2.0), (3.0, -2.0))


def white(T, shade=None):
    c = T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.6).outputs['Fac'], .35, .7), lin(WHITE, .9), lin(WHITE))
    return c if shade is None else T.mix(shade, c, lin(LILAC))


def crescent(c, r, thick, name, a0=35, a1=325, step=4):
    """A crescent moon in gold: balls round an arc, fattest in the middle, opening to the right."""
    shapes = []
    for a in range(a0, a1 + 1, step):
        k = math.sin(math.pi * (a - a0) / (a1 - a0)); t = math.radians(a)
        shapes.append(((c[0] + r * math.cos(t), c[1], c[2] + r * math.sin(t)), (thick * (.25 + .75 * k),) * 2 + (thick * (.25 + .75 * k),)))
    return ellipsoids(name, shapes, plain(name, GOLD, rough=.22, metal=1.0, bump=.05, bump_scale=40), voxel=.025, smooth=3)


def head_parts():
    head = ellipsoids('head', [((0, .8, -.6), (5.3, 4.6, 4.7)), ((-3.0, -.6, -2.6), (2.7, 2.9, 2.4)), ((3.0, -.6, -2.6), (2.7, 2.9, 2.4)),
                               ((0, -3.0, -3.1), (1.7, 1.6, 1.3)), ((-.7, -3.55, -3.45), (.95, .8, .8)), ((.7, -3.55, -3.45), (.95, .8, .8)),
                               ((0, -1.2, -4.6), (2.2, 2.2, 1.2))], plain('h', WHITE))
    nose_y = surface(head, 0, -3.15); eye_y = [surface(head, x, z) for x, z in EYES]; brow_y = surface(head, 0, .5)

    def face(T):
        T.mirror()
        c = white(T, T.mul(T.step(T.z, -3.4, -5.6), .45))
        c = T.mix(T.mul(T.spot(4.85, -2.6, .75, .45), .55), c, lin(PINK))  # blush
        stem = T.mul(T.mul(T.step(T.x, .1, .04), T.step(T.z, -3.35, -3.55)), T.mul(T.step(T.z, -4.35, -4.15), T.step(T.y, -3.3, -3.9)))
        arc = T.add(-4.62, T.mul(T.sq(T.sub(T.x, .55)), .55))
        lip = T.mul(T.mul(T.step(T.abs(T.sub(T.z, arc)), .13, .055), T.step(T.x, 1.15, .95)), T.step(T.y, -3.0, -3.7))
        return T.mix(T.mul(T.math('MAXIMUM', stem, lip), .85), c, lin('#6b5a7a'))

    def bare(v):
        if v.y > -1.0: return 1.0
        d = min(math.hypot(abs(v.x) - 3.0, v.z + 2.0) / 1.15, math.hypot(v.x / .9, (v.z + 3.1) / .6))
        return max(0.0, min(1.0, (d - .85) / .3))

    def short(v):
        if v.y < -3.0 and abs(v.x) < 2.0: return .45
        return .7 + .3 * max(0.0, min(1.0, (abs(v.x) - 2.5) / 2))
    fur(head, face, length=.55, count=10000, children=16, thick=.028, comb=(0, .35, -.45), density=bare, longer=short)
    nose = ellipsoids('nose', [((0, nose_y - .2, -3.1), (.62, .36, .4)), ((0, nose_y - .12, -3.38), (.3, .3, .26))],
                      plain('nose', PINK, rough=.35, coat=.5, sss=.3, bump=.15, bump_scale=25), voxel=.025, smooth=4)
    eyes = [sphere(f'eye {i}', (x, y + .34, z), .92, glossy_eye('#0b0812', iris='#3d2f5e', pupil_r=.56, ring='#120d1c', size=.92)) for i, ((x, z), y) in enumerate(zip(EYES, eye_y))]
    ears = ellipsoids('ears', [s for side in (-1, 1) for s in cone((2.6 * side, 1.0, 2.6), (3.45 * side, 1.2, 6.6), 1.25, 1.05, .36)
                               + [((3.5 * side, 1.2, 6.75), (1.05, .38, 1.15))]], plain('e', WHITE), voxel=.045, smooth=6)
    fur(ears, lambda T: white(T), length=.3, count=3000, children=12, comb=(0, 0, .6), density=lambda v: 1.0 if v.y > 1.05 else .2, name='ear')
    inner = ellipsoids('inner ears', [s for side in (-1, 1) for s in cone((2.75 * side, .5, 3.6), (3.45 * side, .72, 6.4), .72, .62, .25)
                                      + [((3.48 * side, .72, 6.5), (.6, .25, .72))]],
                       plain('inner ear', lambda T: T.mix(T.step(T.z, 3.8, 5.5), lin('#e9839f'), lin('#f6a7bf')), rough=.55, sheen=.12, sss=.5, bump=.12, bump_scale=14), voxel=.035, smooth=6)
    fur(inner, lambda T: lin(WHITE), length=.25, count=250, children=8, comb=(0, -.3, .9), name='ear tuft', density=lambda v: 1.0 if v.z < 4.0 else 0.0)
    moon = crescent((0, brow_y - .35, .55), .42, .16, 'brow moon')
    return [head, nose, ears, inner, moon], eyes


def torso_parts():
    body = ellipsoids('torso', [((0, 0, 3.4), (3.4, 2.8, 3.8)), ((0, -.4, 2.3), (3.0, 2.5, 2.7))], plain('t', WHITE))
    fur(body, lambda T: white(T, T.mul(T.step(T.z, 1.2, -.4), .4)), length=.48, count=7000, children=14, comb=(0, .2, -.6))
    chest_y = surface(body, -.4, 4.0)
    moon = crescent((-.4, chest_y - .45, 4.0), 1.25, .36, 'chest moon', a0=40, a1=320)
    def drape(x0):  # from the neck down to the moon's loop, hanging in a soft curve over the fur
        pts = [(x0 + (-.4 - x0) * t, 6.55 - 1.2 * t - .25 * math.sin(math.pi * t)) for t in [i / 40 for i in range(41)]]
        return [((x, surface(body, x, z) - .45, z), (.07, .07, .07)) for x, z in pts]
    chain = ellipsoids('chain', drape(-2.3) + drape(1.5), plain('chain', GOLD, rough=.25, metal=1.0), voxel=.02, smooth=2)
    return [body, moon, chain]


def limb_parts():
    arm = limb('arm', (4.2, along(4.2, [(0, 1.1), (.3, 1.12), (.8, .9), (1, .86)])),
               (4.6, along(4.0, [(0, .88), (.2, .9), (.6, .78), (1, .76)]) + paw(-4.5, w=1.0, d=.85, h=.95, toe=.32, toe_z=-.65)), plain('a', WHITE))
    fur(arm, lambda T: white(T), length=.4, count=3800, children=12, comb=(0, .15, -.8))
    leg = limb('leg', (4.4, along(4.4, [(0, 1.4), (.35, 1.42), (.8, 1.08), (1, .98)])),
               (4.6, along(4.0, [(0, 1.0), (.25, 1.02), (.65, .84), (1, .8)]) + [((0, -.9, -4.75), (1.1, 1.8, .82))]
                + [((x, -2.5, -4.95), (.36, .4, .32)) for x in (-.55, 0, .55)]), plain('c', WHITE))
    fur(leg, lambda T: T.mix(T.mul(T.step(T.z, -7.5, -6.0), .5), white(T), lin('#e6e2fa')), length=.4, count=4400, children=12, comb=(0, .15, -.8))
    return arm, leg, None


climber(head_parts, lambda eyes: lids(eyes, '#cdc8de', '#5a4d70'), torso_parts, limb_parts)
