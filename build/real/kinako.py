"""Kinako the Shiba: ginger fur with cream cheeks, muzzle, chest and paws, a red collar and a curled tail.
Run: blender --background --factory-startup --python build/real/kinako.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('kinako'); soft_rim()
GINGER, DEEP, CREAM, PINK, NOSE, EYE, RED = '#e39a4f', '#c57a36', '#fff3df', '#ffb7a8', '#2a1d17', '#2b1d15', '#e5566d'
EYES = ((-3.0, -.35), (3.0, -.35))


def ginger(T, cream=None):
    """Ginger fur, darker along the top, cream wherever `cream(T)` says."""
    c = T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.2).outputs['Fac'], .35, .7), lin(GINGER, .9), lin(GINGER, 1.05))
    if cream is not None: c = T.mix(cream(T), c, lin(CREAM))
    return c


def head_parts():
    head = ellipsoids('head', [((0, .9, 1.0), (5.0, 4.3, 4.1)), ((0, -1.2, .2), (4.1, 3.0, 3.3)),
                               ((-3.3, -.5, -1.5), (2.35, 2.7, 2.3)), ((3.3, -.5, -1.5), (2.35, 2.7, 2.3)),
                               ((0, -2.9, -2.1), (2.1, 2.3, 1.55)), ((0, -1.8, -3.3), (2.3, 2.3, 1.45))], plain('h', GINGER))
    nose_y = surface(head, 0, -1.75)
    eye_y = [surface(head, x, z) for x, z in EYES]

    def face(T):
        T.mirror()
        line = T.add(-1.55, T.mul(T.step(T.x, 2.3, 4.1), 1.05))  # the cream comes up the cheeks, not between the eyes
        cream = T.step(T.sub(T.z, line), .35, -.25)
        cream = T.math('MAXIMUM', cream, T.mul(T.spot(3.85, 1.0, .38, .25), .8))  # the cream "eyebrow" spots shibas have
        c = ginger(T, cream=lambda T: cream)
        c = T.mix(T.mul(T.step(T.z, 1.5, 5.0), .35), c, lin(DEEP))
        rim = T.mul(T.spot(3.0, -.35, 1.0, .18), T.step(T.y, -2.0, -2.6))  # dark lids round each eye
        c = T.mix(T.mul(rim, .75), c, lin('#5a3a26'))
        mouth = T.add(-3.72, T.mul(T.sq(T.sub(T.x, .72)), .5))
        lip = T.mul(T.mul(T.step(T.abs(T.sub(T.z, mouth)), .16, .07), T.step(T.x, 1.65, 1.35)), T.step(T.y, -3.3, -3.9))
        groove = T.mul(T.mul(T.step(T.x, .12, .05), T.step(T.z, -2.5, -2.75)), T.mul(T.step(T.z, -3.85, -3.65), T.step(T.y, -3.6, -4.2)))
        return T.mix(T.math('MAXIMUM', lip, groove), c, lin('#3a2418'))

    def bare(v):  # no fur on the eyes or the nose
        if v.y > -1.0: return 1.0
        d = min(math.hypot(abs(v.x) - 3.0, v.z + .35) / 1.1, math.hypot(v.x / 1.25, (v.z + 1.75) / .85))
        return max(0.0, min(1.0, (d - .85) / .3))

    def short(v):  # short on the muzzle, longest on the cheeks
        if v.y < -3.2 and abs(v.x) < 2.4: return .45
        return .62 + .38 * max(0.0, min(1.0, (abs(v.x) - 2.6) / 1.5)) * max(0.0, min(1.0, (.5 - v.z) / 2))
    fur(head, face, length=.5, count=9000, children=16, thick=.03, comb=(0, .35, -.5), density=bare, longer=short)
    def nostrils(T):
        T.mirror(); return T.mix(T.mul(T.spot(.38, -1.8, .17, .07, sx=1.3), T.step(T.y, nose_y - .5, nose_y - .8)), lin(NOSE), lin('#0d0806'))
    nose = ellipsoids('nose', [((0, nose_y - .25, -1.72), (.95, .62, .62)), ((0, nose_y - .1, -2.05), (.55, .5, .45))],
                      plain('nose', nostrils, rough=.3, coat=.7, bump=.25, bump_scale=22), voxel=.03, smooth=4)
    eyes = [sphere(f'eye {i}', (x, y + .32, z), .86, glossy_eye('#0c0705', iris='#3b2112', pupil_r=.55, ring='#120a06')) for i, ((x, z), y) in enumerate(zip(EYES, eye_y))]
    ears = ellipsoids('ears', [s for side in (-1, 1) for s in cone((3.9 * side, .9, 2.6), (5.05 * side, 1.0, 5.35), 1.65, .12, .42)
                               + cone((3.0 * side, .9, 3.1), (4.95 * side, 1.0, 5.3), 1.0, .1, .42)], plain('e', GINGER), voxel=.05, smooth=6)
    fur(ears, lambda T: T.mix(T.mul(T.step(T.z, 3.5, 5.4), .5), ginger(T), lin(DEEP)), length=.22, count=2500, children=10,
        comb=(0, 0, .7), density=lambda v: 1.0 if v.y > .55 else .25, name='ear')
    inner = ellipsoids('inner ears', [s for side in (-1, 1) for s in cone((4.05 * side, .15, 3.05), (4.85 * side, .3, 4.9), .95, .08, .3)],
                       plain('inner ear', lambda T: T.mix(T.step(T.z, 3.3, 4.6), lin('#e9897e'), lin(PINK)), rough=.6, sheen=.35, sss=.3, bump=.2, bump_scale=14), voxel=.04, smooth=6)
    fur(inner, lambda T: lin(CREAM), length=.32, count=260, children=8, comb=(0, -.4, .9), name='ear tuft', density=lambda v: 1.0 if v.z < 3.55 else 0.0)
    return [head, nose, ears, inner], eyes


def lids(eyes):
    def crease(T): return T.mul(T.step(T.abs(T.add(T.z, .02)), .09, .035), T.step(T.y, -.2, -.6))
    T = Tree('lid'); T.set(Base_Color=T.mix(crease(T), lin('#a8642c'), lin('#2a1a10')), Roughness=.7, Sheen_Weight=.8)
    for e in eyes: e.data.materials[0] = T.mat; e.scale = (1.06, 1.06, 1.06)


def torso_parts():
    body = ellipsoids('torso', [((0, 0, 3.3), (3.5, 2.8, 3.9)), ((0, -.45, 2.3), (3.0, 2.5, 2.7))], plain('t', GINGER))

    def colour(T):
        chest = T.mul(T.step(T.abs(T.x), 2.4, 1.6), T.step(T.y, -1.0, -1.9))
        return ginger(T, cream=lambda T: chest)
    fur(body, colour, length=.42, count=6000, children=14, comb=(0, .2, -.6))
    collar = ellipsoids('collar', ring((0, -.25, 6.25), 2.55, 2.12, .4, wobble=.06), plain('collar', RED, rough=.42, coat=.35, bump=.12, bump_scale=30), voxel=.04, smooth=4)
    tag = ellipsoids('tag', [((0, -2.75, 5.55), (.5, .14, .5))], plain('tag', '#e8b84a', rough=.22, metal=1.0), voxel=.03, smooth=3)
    return [body, collar, tag]


LEN = {'tail': 11.0}


def paw_colour(start):
    return lambda T: ginger(T, cream=lambda T: T.step(T.z, start + .3, start - .3))


def limb_parts():
    beans = lambda z, y, w: [((x, y, z), (.36, .3, .34)) for x in (-w, -w / 3, w / 3, w)]
    arm = limb('arm', (4.2, along(4.2, [(0, 1.1), (.3, 1.12), (.8, .92), (1, .88)])),
               (4.6, along(4.0, [(0, .9), (.2, .92), (.6, .8), (1, .78)]) + [((0, -.1, -4.55), (1.08, .88, 1.0))] + beans(-5.25, -.45, .6)), plain('a', GINGER))
    fur(arm, paw_colour(-4.2 - 3.7), length=.34, count=3600, children=12, comb=(0, .15, -.8))
    leg = limb('leg', (4.4, along(4.4, [(0, 1.35), (.35, 1.36), (.8, 1.05), (1, .98)])),
               (4.6, along(4.0, [(0, 1.0), (.25, 1.02), (.65, .86), (1, .82)]) + [((0, -.35, -4.7), (1.22, 1.15, .92))] + beans(-5.35, -.95, .7)), plain('c', GINGER))
    fur(leg, paw_colour(-4.4 - 3.8), length=.34, count=4200, children=12, comb=(0, .15, -.8))
    tail = ellipsoids('tail', tail_shape(11.0, .85, .6), plain('tl', GINGER), voxel=.05, smooth=8)
    fur(tail, lambda T: T.mix(T.mul(T.step(T.x, -.2, .9), T.step(T.z, -2.0, -4.0)), ginger(T), lin(CREAM)), length=.62, count=3000, children=14, comb=(0, .1, -1.1), clump=.3, rough=.09)
    return arm, leg, tail


boxes = {}
head, eyes = head_parts()
boxes['head'] = render('head', head + eyes)
lids(eyes)
boxes['head-shut'] = render('head-shut', head + eyes)
boxes['torso'] = render('torso', torso_parts())
arm, leg, tail = limb_parts(); limbs = {}
for name, o, fade in (('arm', arm, (-1.2, .8)), ('leg', leg, (-1.4, .9))):
    b, limbs[name] = render_limb(name, [o], fade); boxes.update(b)
boxes['tail'] = render('tail', [tail])
finish(boxes, LEN, limbs=limbs)
