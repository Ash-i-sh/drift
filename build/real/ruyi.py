"""Ruyi the Lion Dancer: a lion dance head of glossy red lacquer with gold trims, big white-rimmed eyes, a jade horn,
a pink nose and mouth, a row of white teeth, and soft white fur round the face and beard; a red costume with gold
scales and white fur bands, gold fur sleeves with white paws, red fur trousers with gold paws, and a gold fur tail.
Run: blender --background --factory-startup --python build/real/ruyi.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('ruyi'); soft_rim(.6)
RED, GOLD, WHITE, INK, JADE, PINK = '#e5383b', '#ffcb47', '#fff8ea', '#2a1a1a', '#38b27a', '#ff8fa3'
EYES = ((-2.5, 1.0), (2.5, 1.0))


def lacquer(T):
    """Red lacquer with gold trims: brows over the eyes, bands round the cheeks and a line down the brow."""
    T.mirror()
    c = T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.0).outputs['Fac'], .35, .7), lin(RED, .85), lin(RED))
    brow = T.mul(T.step(T.abs(T.sub(T.dist(2.5, 1.0), 2.05)), .32, .2), T.step(T.z, 1.2, 1.6))
    cheek = T.step(T.abs(T.sub(T.dist(4.2, -.9, sx=1.0, sz=1.15), 2.15)), .3, .18)
    lip = T.step(T.abs(T.add(T.z, 2.55)), .32, .2)
    gold = T.math('MAXIMUM', T.math('MAXIMUM', brow, cheek), lip)
    return T.mix(gold, c, lin(GOLD))


def gilt(name):
    return plain(name, GOLD, rough=.22, metal=1.0, bump=.04, bump_scale=30)


def head_parts():
    face = ellipsoids('head', [((0, .8, 1.4), (6.0, 4.6, 4.4)), ((-4.0, -.7, -.9), (2.6, 2.7, 2.6)), ((4.0, -.7, -.9), (2.6, 2.7, 2.6)),
                               ((0, -2.6, -.9), (2.2, 1.9, 1.7)), ((0, -1.0, -3.2), (5.4, 2.6, 1.3)), ((0, -.6, -4.6), (4.6, 2.3, .9))], plain('h', RED), voxel=.05)
    T = Tree('lacquer'); T.bump(T.tex('ShaderNodeTexNoise', 5).outputs['Fac'], .06, .03)
    T.set(Base_Color=lacquer(T), Roughness=.25, Coat_Weight=1.0, Coat_Roughness=.05)
    face.data.materials[0] = T.mat
    eye_y = [surface(face, x, z) for x, z in EYES]
    rims = ellipsoids('eye rims', [((x + 1.55 * math.cos(a), y + .25, z + 1.55 * math.sin(a)), (.36, .36, .36)) for (x, z), y in zip(EYES, eye_y)
                                   for a in [i * math.pi / 30 for i in range(60)]], plain('eye rim', WHITE, rough=.4, coat=.6), voxel=.03, smooth=4)
    eyes = [sphere(f'eye {i}', (x, y + .55, z), 1.25, glossy_eye(INK, iris='#3a2420', pupil_r=.62, ring=INK, size=1.25)) for i, ((x, z), y) in enumerate(zip(EYES, eye_y))]
    top = surface(face, 0, 3.6)
    horn = ellipsoids('horn', cone((0, top + .4, 3.0), (0, top - .2, 4.9), .78, .3, 1.0, .05), plain('jade', JADE, rough=.18, coat=1.0, sss=.4), voxel=.03, smooth=4)
    nose_y = surface(face, 0, -.5)
    nose = ellipsoids('nose', [((0, nose_y - .35, -.5), (1.25, .75, .85)), ((0, nose_y - .2, -1.6), (1.6, .55, .5))], plain('pink', PINK, rough=.3, coat=.9, sss=.2), voxel=.03, smooth=4)
    teeth = ellipsoids('teeth', [((x * .9, surface(face, x * .9, -3.5) + .15, -3.5), (.34, .3, .5)) for x in range(-4, 5)], plain('teeth', WHITE, rough=.35, coat=.8), voxel=.03, smooth=4)
    ears = ellipsoids('ears', [s for side in (-1, 1) for s in [((5.2 * side, .9, 4.6), (1.3, .7, 1.2)), ((6.1 * side, .9, 5.4), (.55, .5, .6))]]
                      + [((0, .4, 5.4), (1.6, .6, .7))], gilt('ears'), voxel=.04, smooth=4)
    # soft white fur round the face and under the jaw, as a lion dance head has
    edge = [((6.3 * math.cos(a), .4, .2 + 4.2 * math.sin(a)), (1.0, 1.0, 1.0)) for a in [math.radians(d) for d in range(-150, -31, 6)] + [math.radians(d) for d in range(-30, 211, 8)] if math.sin(a) < .6]
    fringe = ellipsoids('fringe', edge + [((x, -.4, -5.4), (1.1, 1.2, .9)) for x in (-3.6, -1.8, 0, 1.8, 3.6)], plain('fr', WHITE), voxel=.06, smooth=6)
    fur(fringe, lambda T: T.mix(T.step(T.tex('ShaderNodeTexNoise', 3).outputs['Fac'], .3, .7), lin(WHITE, .9), lin(WHITE)), length=1.0, count=5000, children=12, thick=.03,
        comb=(0, -.2, -.9), clump=.55, rough=.12, kink=.0)
    return [face, rims, horn, nose, teeth, ears, fringe], eyes


def torso_parts():
    body = ellipsoids('costume', [((0, 0, 3.5), (3.6, 2.8, 3.8)), ((0, -.3, 2.4), (3.3, 2.6, 2.7))], plain('c', RED), voxel=.05)
    T = Tree('scales')
    cells = T.tex('ShaderNodeTexVoronoi', 4.5)
    edge = T.step(cells.outputs['Distance'], .38, .3)
    c = T.mix(T.mul(T.step(T.z, 4.2, 5.0), edge), lin(RED), lin(GOLD))
    T.bump(cells.outputs['Distance'], .3, .05)
    T.set(Base_Color=c, Roughness=.35, Coat_Weight=.6, Sheen_Weight=.3, Metallic=T.mul(T.mul(T.step(T.z, 4.2, 5.0), edge), .7))
    body.data.materials[0] = T.mat
    bands = ellipsoids('bands', ring((0, -.1, 3.4), 3.55, 2.75, .55, n=90) + ring((0, -.2, .6), 3.0, 2.4, .5, n=80), plain('b', WHITE), voxel=.05, smooth=5)
    fur(bands, lambda T: lin(WHITE), length=.5, count=3000, children=12, comb=(0, -.4, -.5), clump=.4)
    collar = ellipsoids('collar', ring((0, .1, 6.5), 2.6, 2.1, .5, n=80), gilt('collar'), voxel=.04, smooth=4)
    return [body, bands, collar]


def limb_parts():
    def socks(top, bottom, paw):
        return lambda T: T.mix(T.step(T.z, paw + .35, paw - .35), lin(top), lin(bottom))
    arm = limb('arm', (4.2, along(4.2, [(0, 1.15), (.3, 1.15), (.8, .95), (1, .9)])),
               (4.6, along(4.0, [(0, .9), (.2, .92), (.6, .82), (1, .8)]) + paw(-4.5, w=1.0, d=.85, h=.95, toe=.32, toe_z=-.65)), plain('a', GOLD))
    fur(arm, socks(GOLD, WHITE, -4.2 - 3.7), length=.45, count=3800, children=12, comb=(0, .15, -.8), clump=.4)
    leg = limb('leg', (4.4, along(4.4, [(0, 1.4), (.35, 1.42), (.8, 1.1), (1, 1.0)])),
               (4.6, along(4.0, [(0, 1.0), (.25, 1.02), (.65, .9), (1, .86)]) + paw(-4.7, y=-.3, w=1.1, d=1.05, h=.9, toe=.36, toe_y=-.6)), plain('l', RED))
    fur(leg, socks(RED, GOLD, -4.4 - 3.75), length=.45, count=4400, children=12, comb=(0, .15, -.8), clump=.4)
    tail = ellipsoids('tail', tail_shape(11.0, .7, .5), plain('tl', GOLD), voxel=.045, smooth=8)
    fur(tail, lambda T: T.mix(T.step(T.z, -8.5, -9.8), lin(GOLD), lin(WHITE)), length=.7, count=2800, children=14, comb=(0, .1, -1.1), clump=.45)
    return arm, leg, tail


climber(head_parts, lambda eyes: lids(eyes, RED, INK), torso_parts, limb_parts, {'tail': 11.0})
