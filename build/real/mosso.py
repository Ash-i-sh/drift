"""Mosso the Sloth: shaggy tan fur with a lighter crown, a cream face mask, dark brown patches round his eyes, a
broad dark nose, a gentle smile and long hooked claws. His arms are long (reach 1.35); his legs are not.
Run: blender --background --factory-startup --python build/real/mosso.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('mosso'); soft_rim(.4)
FUR, LIGHT, MASK, PATCH, INK, NOSE, CLAW = '#a88867', '#c5a682', '#f1e2c8', '#7a5d45', '#2d2119', '#4a3628', '#3b2e24'
EYES = ((-3.0, -1.0), (3.0, -1.0))
REACH = 1.35


def shaggy(T, base=FUR):
    """Coarse, uneven fur: streaks of lighter and darker hair, as a sloth's is."""
    streak = T.tex('ShaderNodeTexWave', 1.6, wave_type='BANDS', bands_direction='Z').outputs['Fac']
    c = T.mix(T.step(T.tex('ShaderNodeTexNoise', 1.8).outputs['Fac'], .32, .72), lin(base, .82), lin(base, 1.12))
    return T.mix(T.mul(T.step(streak, .55, .9), .35), c, lin(LIGHT))


def head_parts():
    head = ellipsoids('head', [((0, .8, .3), (5.6, 4.6, 4.6)), ((-3.3, -.4, -1.6), (2.6, 2.7, 2.5)), ((3.3, -.4, -1.6), (2.6, 2.7, 2.5)),
                               ((0, -2.7, -2.2), (2.3, 1.7, 1.6)), ((0, -1.6, -3.6), (2.4, 2.0, 1.2))], plain('h', FUR))
    nose_y = surface(head, 0, -2.0); eye_y = [surface(head, x, z) for x, z in EYES]

    def face(T):
        T.mirror(); c = shaggy(T)
        c = T.mix(T.step(T.z, 3.2, 4.6), c, lin(LIGHT))  # lighter crown
        mask = T.mul(T.step(T.dist(0, -1.4, sx=4.6, sz=3.6), 1.05, .9), T.step(T.y, -1.2, -2.2))
        c = T.mix(mask, c, T.mix(T.step(T.tex('ShaderNodeTexNoise', 3.0).outputs['Fac'], .4, .7), lin(MASK, .92), lin(MASK)))
        # the long dark patch that runs from each eye back towards the cheek
        patch = T.step(T.dist(3.2, -1.15, sx=2.1, sz=.95), 1.0, .78)
        c = T.mix(T.mul(patch, T.step(T.y, -.8, -1.8)), c, lin(PATCH))
        arc = T.add(-3.25, T.mul(T.sq(T.x), .28))
        smile = T.mul(T.mul(T.step(T.abs(T.sub(T.z, arc)), .14, .06), T.step(T.x, 1.5, 1.25)), T.step(T.y, -2.6, -3.4))
        return T.mix(T.mul(smile, .9), c, lin(INK))

    def bare(v):
        if v.y > -1.0: return 1.0
        d = min(math.hypot(abs(v.x) - 3.0, v.z + 1.0) / 1.0, math.hypot(v.x / 1.3, (v.z + 2.0) / .7))
        return max(0.0, min(1.0, (d - .85) / .3))

    def length(v):
        if v.y < -1.6 and abs(v.x) < 4.0 and v.z < .5: return .38  # short velvet on the mask
        return 1.0 if v.z > 2.5 or abs(v.x) > 4.5 else .75
    fur(head, face, length=.7, count=9000, children=14, thick=.034, comb=(0, .45, -.6), clump=.5, rough=.14, kink=.0,
        density=bare, longer=length)
    nose = ellipsoids('nose', [((0, nose_y - .25, -2.0), (1.25, .55, .62)), ((-.42, nose_y - .5, -2.12), (.24, .2, .2)), ((.42, nose_y - .5, -2.12), (.24, .2, .2))],
                      plain('nose', NOSE, rough=.32, coat=.45, bump=.18, bump_scale=24), voxel=.025, smooth=4)
    eyes = [sphere(f'eye {i}', (x, y + .32, z), .78, glossy_eye('#120c08', iris='#3a281b', pupil_r=.6, ring='#0d0806', size=.78)) for i, ((x, z), y) in enumerate(zip(EYES, eye_y))]
    return [head, nose], eyes


def torso_parts():
    body = ellipsoids('torso', [((0, 0, 3.6), (3.7, 2.9, 4.0)), ((0, -.4, 2.4), (3.3, 2.6, 2.9))], plain('t', FUR))
    fur(body, lambda T: T.mix(T.mul(T.step(T.dist(0, 3.4, sx=2.0, sz=3.2), 1.0, .7), T.step(T.y, -1.0, -2.0)), shaggy(T), lin('#c9ad8a')),
        length=.75, count=6500, children=14, thick=.034, comb=(0, .25, -.9), clump=.5, rough=.14)
    return [body]


def limb_parts():
    r = REACH
    hand = paw(-4.5 * r, w=.95, d=.8, h=.85, toes=3, toe=.3, toe_z=-.55) + claws(-4.7 * r, n=3, spread=.5, length=1.5, curl=.6)
    arm = limb('arm', (4.2 * r, along(4.2 * r, [(0, 1.05), (.3, 1.05), (.8, .85), (1, .82)])),
               (4.6 * r, along(4.2 * r, [(0, .82), (.2, .84), (.7, .7), (1, .68)]) + hand[:4]), plain('a', FUR))
    fur(arm, lambda T: T.mix(T.step(T.z, -4.2 * r - 3.4 * r, -4.2 * r - 4.2 * r), shaggy(T), lin(PATCH)),
        length=.75, count=4200, children=12, thick=.034, comb=(0, .1, -1.0), clump=.5, rough=.14)
    leg = limb('leg', (4.4, along(4.4, [(0, 1.3), (.35, 1.3), (.8, 1.0), (1, .95)])),
               (4.6, along(4.0, [(0, .95), (.25, .96), (.7, .8), (1, .76)]) + paw(-4.55, y=-.3, w=1.05, d=.95, h=.8, toes=3, toe=.32, toe_y=-.55)), plain('c', FUR))
    fur(leg, lambda T: T.mix(T.step(T.z, -4.4 - 3.3, -4.4 - 4.0), shaggy(T), lin(PATCH)),
        length=.75, count=4800, children=12, thick=.034, comb=(0, .1, -1.0), clump=.5, rough=.14)
    out = []
    for name, o, z, n, l in (('arm', arm, -(4.2 + 4.6) * r, 3, 1.6), ('leg', leg, -(4.4 + 4.6), 2, 1.25)):
        cl = ellipsoids(f'{name} claws', claws(z, y=-.35, n=n, spread=.5 if n == 3 else .4, length=l, curl=.6),
                        plain(f'{name} claw', CLAW, rough=.3, coat=.4, bump=.1, bump_scale=30), voxel=.03, smooth=3)
        attach(cl, o); out.append([o, cl])
    return out[0], out[1], None


climber(head_parts, lambda eyes: lids(eyes, PATCH, INK), torso_parts, limb_parts, fades=((-1.3, .9), (-1.5, 1.0)))
