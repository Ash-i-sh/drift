"""Rattle the Skeleton: a friendly skeleton of old ivory bone, with deep eye sockets lit by small green glowing pupils,
a row of square teeth, a ribcage, a little pelvis and bony hands and feet. The bones are rigid; only the joints turn.
Run: blender --background --factory-startup --python build/real/rattle.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('rattle')
BONE, SHADE, SOCKET, GLOW, FOOT = '#f5f1e4', '#e4dcc6', '#2a2438', '#9dff6a', '#e6dfca'
EYES = ((-3.0, .5), (3.0, .5))


def bone(name, rest=False, base=BONE):
    """Old bone: ivory with darker, porous patches and a soft waxy glow."""
    def colour(T):
        n = T.tex('ShaderNodeTexNoise', 1.6).outputs['Fac']
        return T.mix(T.mul(T.step(n, .45, .8), .7), lin(base), lin(SHADE))
    return plain(name, colour, rough=.55, sss=.2, bump=.25, bump_scale=16, rest=rest)


def head_parts():
    skull = ellipsoids('skull', [((0, .6, 1.4), (5.1, 4.5, 3.9)), ((-3.2, -.9, -.9), (1.9, 1.8, 1.5)), ((3.2, -.9, -.9), (1.9, 1.8, 1.5)),
                                 ((0, -1.5, -1.9), (2.6, 2.2, 1.6)), ((0, -1.3, -3.4), (2.9, 2.0, 1.0)), ((0, -.9, -4.1), (2.6, 1.9, .8))],
                         bone('s'), voxel=.05)
    eye_y = [surface(skull, x, z) for x, z in EYES]

    def paint(T):
        T.mirror(); n = T.tex('ShaderNodeTexNoise', 1.6).outputs['Fac']
        c = T.mix(T.mul(T.step(n, .45, .8), .7), lin(BONE), lin(SHADE))
        c = T.mix(T.mul(T.spot(3.0, .5, 1.12, .16), T.step(T.y, -1.2, -2.6)), lin(SHADE, .8), c)
        c = T.mix(T.mul(T.spot(3.0, .5, 1.0, .1), T.step(T.y, -1.2, -2.6)), c, lin(SOCKET))  # eye sockets, with a shaded rim
        c = T.mix(T.step(T.dist(.28, -1.55, sx=.55, sz=1.0), .55, .4), c, lin(SOCKET))  # nose
        c = T.mix(T.mul(T.step(T.abs(T.add(T.z, 3.0)), .5, .35), T.step(T.x, 2.6, 2.3)), c, lin(SOCKET, .9))  # behind the teeth
        return c
    T = Tree('skull paint'); c = paint(T)
    T.bump(T.tex('ShaderNodeTexNoise', 16).outputs['Fac'], .25, .03)
    T.set(Base_Color=c, Roughness=.55, Subsurface_Weight=.2, Subsurface_Radius=(1.0, .5, .35), Subsurface_Scale=.25)
    skull.data.materials[0] = T.mat
    teeth = ellipsoids('teeth', [((x * .72, surface(skull, x * .72, -3.0) + .12, -3.0), (.31, .3, .46)) for x in range(-3, 4)], bone('t', base='#fbf8ee'), voxel=.025, smooth=4)
    glow = Tree('glow'); glow.set(Base_Color=lin(GLOW), Roughness=.2, Coat_Weight=1.0); glow.emit(lin(GLOW), 7.0)
    eyes = [sphere(f'pupil {i}', (x, y + .2, z), .45, glow.mat) for i, ((x, z), y) in enumerate(zip(EYES, eye_y))]
    return [skull, teeth], eyes


def shut(eyes):
    dark = plain('dark socket', SOCKET, rough=.8)
    for e in eyes: e.data.materials[0] = dark; e.scale = (.7, .7, .7)


def torso_parts():
    shapes = [((0, .9, z), (.62, .55, .4)) for z in (6.6, 5.9, 5.2, 4.5, 3.8, 3.1, 2.4, 1.7)]  # spine
    shapes += capsule((-3.4, .2, 6.0), (3.4, .2, 6.0), .36, .36) + [((s * 3.5, .2, 5.95), (.72, .7, .7)) for s in (-1, 1)]  # collarbones
    for z, rx in ((5.1, 2.9), (4.0, 3.1), (2.9, 2.7)):
        # each rib curves round from the spine and dips down to the breastbone at the front
        shapes += [((rx * math.sin(a), .3 - 1.9 * math.cos(a), z - .75 * max(0.0, math.cos(a))), (.27, .27, .25)) for a in [math.radians(d) for d in range(-120, 121, 3)]]
    shapes += capsule((0, -1.75, 5.5), (0, -1.6, 2.6), .38, .3)  # breastbone
    shapes += [((s * 1.35, .1, .7), (1.35, .9, .95)) for s in (-1, 1)] + [((0, .3, .9), (.9, .7, .7))]  # pelvis
    return [ellipsoids('ribcage', shapes, bone('r'), voxel=.04, smooth=5)]


def hand(z):
    out = [((0, 0, z), (.62, .28, .46))]
    for i, x in enumerate((-.42, -.14, .14, .42)):
        k = 1 - abs(x) * .4
        out += capsule((x, 0, z - .35), (x * 1.1, -.05, z - .9 * k), .13, .12) + [((x * 1.1, -.05, z - .95 * k), (.15, .15, .15))]
        out += capsule((x * 1.1, -.05, z - .95 * k), (x * 1.15, -.15, z - 1.4 * k), .11, .09)
    return out + capsule((.55, -.05, z - .1), (.95, -.2, z - .6), .13, .1)


def limb_parts():
    arm = limb('arm', (4.2, [((0, 0, 0), (.75, .7, .75))] + capsule((0, 0, -.3), (0, 0, -3.9), .36, .32) + [((0, 0, -4.15), (.55, .5, .45))]),
               (4.6, capsule((-.2, 0, -.2), (-.2, 0, -3.5), .2, .17) + capsule((.22, 0, -.1), (.22, 0, -3.5), .22, .18)
                + [((0, 0, -3.65), (.42, .3, .3))] + hand(-3.95)), bone('a', True), band=.3, voxel=.035, smooth=4)
    leg = limb('leg', (4.4, [((0, 0, 0), (.85, .8, .85))] + capsule((0, 0, -.3), (0, 0, -4.1), .46, .4) + [((0, 0, -4.35), (.68, .62, .5))]),
               (4.6, capsule((-.18, 0, -.2), (-.18, 0, -4.0), .32, .26) + capsule((.3, .05, -.3), (.3, .05, -4.0), .17, .15)
                + [((0, .15, -4.3), (.45, .5, .38))] + capsule((0, 0, -4.5), (0, -1.2, -4.65), .4, .3)
                + [((x, -1.45, -4.7), (.16, .2, .15)) for x in (-.33, -.11, .11, .33)]), bone('l', True, FOOT), band=.3, voxel=.035, smooth=4)
    return arm, leg, None


climber(head_parts, shut, torso_parts, limb_parts, fades=((0, 0), (0, 0)))
