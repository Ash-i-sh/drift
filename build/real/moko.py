"""Moko the gecko. Run: blender --background --factory-startup --python build/real/moko.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
start('moko')
GREEN, DEEP, CREAM, GOLD, INK, ORANGE, TAIL = '#5fd3a6', '#3ba883', '#f4f1d8', '#ffd35c', '#20302c', '#ff8a4c', '#4cc096'


# ---------------------------------------------------------------- the parts
def head_parts():
    def jaw(T):  # pale from the upper lip down
        line = T.add(T.mul(T.sq(T.x), .03), -2.2)
        return T.step(T.sub(T.z, line), .3, -.3)

    def mouth(T):
        line = T.add(T.mul(T.sq(T.x), .075), -2.45)
        thin = T.step(T.abs(T.sub(T.z, line)), .16, .06)
        return T.mul(T.mul(thin, T.step(T.abs(T.x), 2.9, 2.3)), front(T, 3.4))

    def nostrils(T):
        d = T.math('SQRT', T.add(T.sq(T.sub(T.abs(T.x), .85)), T.sq(T.add(T.z, .25))))
        return T.mul(T.step(d, .24, .14), front(T, 3.6))

    def freckles(T):
        d = T.math('SQRT', T.add(T.sq(T.sub(T.abs(T.x), 5.0)), T.sq(T.add(T.z, .3))))
        return T.mul(T.step(d, .9, .3), .0)

    shapes = [((0, .4, .5), (5.9, 4.4, 3.5)), ((0, -.4, -1.3), (5.95, 4.2, 2.8)),
              ((-3.6, .4, 2.55), (2.65, 2.75, 2.6)), ((3.6, .4, 2.55), (2.65, 2.75, 2.6)),
              ((-4.5, -.2, -1.2), (1.55, 2.0, 1.6)), ((4.5, -.2, -1.2), (1.55, 2.0, 1.6))]
    for side in (-1, 1):  # a raised rim of skin round each eye, lying on the bulge that holds it
        for i in range(40):
            a = 2 * math.pi * i / 40; x, z = 3.6 * side + 1.72 * math.cos(a), 2.25 + 1.72 * math.sin(a)
            q = 1 - ((x - 3.6 * side) / 2.65) ** 2 - ((z - 2.55) / 2.6) ** 2
            if q > 0: shapes.append(((x, .4 - 2.75 * math.sqrt(q) + .12, z), (.34, .34, .34)))
    head = ellipsoids('head', shapes, skin('head skin', pale=jaw, marks=(mouth, nostrils)))
    eyes = [sphere('eye L', (-3.6, -.95, 2.25), 1.9, eye_material()), sphere('eye R', (3.6, -.95, 2.25), 1.9, bpy.data.materials['eye'])]
    return head, eyes


def lid_material():
    def crease(T):
        return T.mul(T.step(T.abs(T.add(T.z, .05)), .14, .05), front(T, 1.6))
    return skin('lid', marks=(), grooves=(crease,))


def torso_parts():
    def belly(T):
        return T.mul(T.step(T.abs(T.x), 2.55, 1.85), T.step(T.y, -1.2, -2.2))
    body = ellipsoids('torso', [((0, 0, 3.3), (3.45, 2.75, 3.9)), ((0, -.45, 2.4), (2.9, 2.45, 2.7))], skin('torso skin', pale=belly))
    ring = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        ring.append(((2.55 * math.sin(a), 2.1 * math.cos(a) - .25, 6.0 + .12 * math.sin(2 * a)), (.78, .78, .72)))
    knot = [((1.05, -2.45, 5.6), (.8, .55, .7))] + capsule((1.25, -2.4, 5.25), (1.85, -2.6, 3.4), .6, .5, .1, .42) \
        + capsule((.8, -2.45, 5.15), (.65, -2.55, 3.8), .52, .46, .1, .42)
    scarf = ellipsoids('scarf', ring + knot, knit(), voxel=.05, smooth=6)
    return [body, scarf]


LEN = {'tail': 12.0}


def limb_parts():
    def pads(c, reach):
        """Paler sticky pads at the toe tips, with the fine ridges real gecko toes have across them."""
        def tips(T, start):  # only out at the toe tips, below the palm, never up the arm
            d = T.math('SQRT', T.add(T.sq(T.x), T.sq(T.sub(T.z, c))))
            return d, T.mul(T.step(d, reach - start, reach - start + .2), T.step(T.z, c - .1, c - .35))

        def f(T):
            return T.mul(tips(T, .2)[1], .62)

        def ridges(T):
            d, near = tips(T, .1)
            return T.mul(near, T.step(T.abs(T.sub(T.math('FRACT', T.mul(d, 7.0)), .5)), .3, .42))
        return f, ridges
    hand_pale, hand_ridges = pads(-4.2 - 4.5, 1.75)
    foot_pale, foot_ridges = pads(-4.4 - 4.65, 2.0)
    arm = limb('arm', (4.2, along(4.2, [(0, 1.02), (.3, 1.08), (.75, .84), (1, .8)])),
               (4.6, along(4.0, [(0, .8), (.15, .88), (.55, .76), (.9, .58), (1, .56)]) + [((0, -.05, -4.5), (.78, .58, .66))] + toes((0, -.05, -4.5), 5, 128, 1.5, .23, .4)),
               skin('arm skin', pale=hand_pale, grooves=(hand_ridges,), rest=True), voxel=.04, smooth=6)
    leg = limb('leg', (4.4, along(4.4, [(0, 1.3), (.35, 1.3), (.8, 1.0), (1, .94)])),
               (4.6, along(4.0, [(0, .94), (.2, 1.02), (.6, .8), (.92, .62), (1, .6)]) + [((0, -.15, -4.65), (.95, .7, .78))] + toes((0, -.12, -4.65), 5, 150, 1.75, .26, .46)),
               skin('leg skin', pale=foot_pale, grooves=(foot_ridges,), rest=True), voxel=.04, smooth=6)
    tail = ellipsoids('tail', tail_shape(12.0, 1.4, .5), skin('tail skin', base=TAIL), voxel=.05, smooth=8)
    return arm, leg, tail


boxes = {}
head, eyes = head_parts()
boxes['head'] = render('head', [head] + eyes)
lid = lid_material()
for e in eyes: e.data.materials[0] = lid
boxes['head-shut'] = render('head-shut', [head] + eyes)
boxes['torso'] = render('torso', torso_parts())
arm, leg, tail = limb_parts(); limbs = {}
for name, o, fade in (('arm', arm, (-1.1, .7)), ('leg', leg, (-1.3, .8))):
    b, limbs[name] = render_limb(name, [o], fade); boxes.update(b)
boxes['tail'] = render('tail', [tail])
finish(boxes, LEN, limbs=limbs)
