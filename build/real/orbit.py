"""Orbit the Astronaut: a white space helmet with a dark glass visor, a friendly face of glowing cyan lights behind the
glass, orange lamps at the ears and a grey neck ring; a padded white suit with a chest panel, orange gloves, grey
boots and a grey backpack.
Run: blender --background --factory-startup --python build/real/orbit.py [-- part ...]"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
start('orbit')
SHELL, GREY, VISOR, BLUE, ORANGE, LED, RED, SUIT, LEG, BOOT = '#f3f6fb', '#b9c4d8', '#27345c', '#6f93e8', '#ff8a4c', '#c9f6ff', '#ff5d6c', '#eef2f8', '#dfe6f0', '#8b98b4'


def fabric(name, colour, rest=False, quilt=0.0):
    """Thick, slightly glossy suit cloth, with soft quilted seams when quilt > 0."""
    T = Tree(name, rest=rest)
    folds = T.tex('ShaderNodeTexNoise', 2.2).outputs['Fac']
    h = T.mul(folds, .6)
    if quilt:
        seams = T.tex('ShaderNodeTexWave', quilt, wave_type='BANDS', bands_direction='Z').outputs['Fac']
        h = T.add(h, T.mul(T.step(seams, .1, .25), .5))
    T.bump(h, .35, .06)
    T.set(Base_Color=T.mix(T.step(folds, .3, .7), lin(colour, .9), lin(colour)), Roughness=.62, Sheen_Weight=.5, Sheen_Roughness=.35, Coat_Weight=.1)
    return T.mat


def head_parts():
    shell = ellipsoids('helmet', [((0, .5, .6), (6.3, 5.6, 5.6))], plain('shell', SHELL, rough=.28, coat=.8, bump=.02, bump_scale=6), voxel=.05)
    visor_y = surface(shell, 0, .2)
    V = Tree('visor')  # dark tinted glass: the lights catch in it, nothing painted on
    V.set(Base_Color=V.mix(V.step(V.z, -3, 3), lin(VISOR, .6), lin(VISOR, .95)), Roughness=.12, Coat_Weight=1.0, Coat_Roughness=.02, Specular_IOR_Level=.6)
    visor = ellipsoids('visor', [((0, visor_y + 3.8, .1), (4.75, 4.2, 3.9))], V.mat, voxel=.04)
    loop = [(4.55 * math.cos(a), .1 + 3.72 * math.sin(a)) for a in [i * math.pi / 60 for i in range(120)]]
    rim = ellipsoids('visor rim', [((x, surface(shell, x, z) + .15, z), (.36, .4, .36)) for x, z in loop], plain('rim', GREY, rough=.35, metal=.6), voxel=.04, smooth=4)
    led = Tree('led'); led.set(Base_Color=lin('#7fe9ff'), Roughness=.3); led.emit(lin('#7fe9ff'), 3.0)
    eyes = [ellipsoids(f'led eye {i}', capsule((x, surface(visor, x, 1.0) + .12, 1.0), (x, surface(visor, x, -.05) + .12, -.05), .42, .42), led.mat, voxel=.03, smooth=3)
            for i, x in enumerate((-1.0, 2.0))]
    mouth = ellipsoids('led mouth', [((x * .5, surface(visor, x * .5, -2.0 + .12 * x * x) + .1, -2.0 + .12 * x * x), (.36, .25, .3)) for x in (-2, -1, 0, 1, 2)],
                       led.mat, voxel=.03, smooth=3)
    lamp = Tree('lamp'); lamp.set(Base_Color=lin(ORANGE), Roughness=.25, Coat_Weight=1.0); lamp.emit(lin(ORANGE), 2.5)
    lamps = ellipsoids('ear lamps', [((s * 6.25, .3, -.5), (.55, 1.0, 1.35)) for s in (-1, 1)], lamp.mat, voxel=.04, smooth=4)
    collar = ellipsoids('neck ring', ring((0, .4, -4.3), 4.9, 4.2, .75, n=90) + ring((0, .4, -5.0), 4.5, 3.9, .6, n=90),
                        plain('collar', GREY, rough=.3, metal=.7, bump=.03, bump_scale=30), voxel=.05, smooth=6)
    return [shell, visor, rim, lamps, collar], eyes + [mouth]


def shut(eyes):
    off = plain('led off', VISOR, rough=.1, coat=1.0)
    for e in eyes: e.data.materials[0] = off


def torso_parts():
    body = ellipsoids('suit', [((0, 0, 3.5), (3.6, 2.8, 3.8)), ((0, -.3, 2.4), (3.3, 2.6, 2.7))], fabric('suit', SUIT, quilt=1.4), voxel=.05)
    front = surface(body, 0, 4.4)
    panel = ellipsoids('panel', [((0, front + .25, 4.4), (2.7, .55, 1.05))], plain('panel', GREY, rough=.35, metal=.4), voxel=.03, smooth=4)
    py = surface(panel, 0, 4.4)
    b = Tree('button'); b.set(Base_Color=lin(RED), Roughness=.2, Coat_Weight=1.0); b.emit(lin(RED), 1.5)
    s = Tree('light'); s.set(Base_Color=lin(BLUE), Roughness=.2, Coat_Weight=1.0); s.emit(lin(BLUE), 2.0)
    red = sphere('button', (-1.5, py - .05, 4.4), .42, b.mat); blue = sphere('light', (1.5, py - .05, 4.4), .36, s.mat)
    belt = ellipsoids('belt', ring((0, -.2, .75), 3.2, 2.5, .45, n=80), plain('belt', GREY, rough=.4, metal=.3), voxel=.04, smooth=4)
    return [body, panel, red, blue, belt]


def pack():
    box = ellipsoids('pack', capsule((-3.6, 2.2, 6.4), (-3.6, 2.2, .7), 1.9, 1.9, flat=.75) + [((-3.6, 1.0, 3.5), (1.6, 1.2, 2.6))],
                     plain('pack', BOOT, rough=.4, metal=.35, bump=.04, bump_scale=8), voxel=.05)
    vents = ellipsoids('vents', [((-3.6, surface(box, -3.6, z) + .08, z), (1.2, .15, .12)) for z in (5.0, 4.5, 4.0)], plain('vent', '#5d6a86', rough=.5), voxel=.03, smooth=3)
    return [box, vents]


def limb_parts():
    def glove(z):
        return [((0, -.05, z), (.95, .78, .85)), ((-.85, -.25, z + .15), (.35, .32, .55))] + [((x, -.2, z - .75), (.27, .25, .4)) for x in (-.45, 0, .45)]
    arm = limb('arm', (4.2, along(4.2, [(0, 1.15), (.3, 1.12), (.8, .95), (1, .9)])),
               (4.6, along(3.6, [(0, .9), (.2, .92), (.7, .85), (1, 1.0)]) + [((0, 0, -3.6), (1.05, 1.0, .4))] + glove(-4.35)), fabric('sleeve', SUIT, True, 1.6))
    cuffs = Tree('glove', rest=True)
    cuffs.set(Base_Color=cuffs.mix(cuffs.step(cuffs.z, -4.2 - 3.45, -4.2 - 3.65), lin(SUIT), lin(ORANGE)), Roughness=.45, Coat_Weight=.3, Sheen_Weight=.3)
    arm.data.materials[0] = cuffs.mat
    leg = limb('leg', (4.4, along(4.4, [(0, 1.4), (.35, 1.38), (.8, 1.12), (1, 1.05)])),
               (4.6, along(3.4, [(0, 1.05), (.25, 1.06), (.7, 1.0), (1, 1.1)]) + [((0, -.3, -4.0), (1.25, 1.5, .9)), ((0, -.35, -4.65), (1.3, 1.6, .35))]), fabric('trousers', LEG, True, 1.6))
    boots = Tree('boot', rest=True)
    boots.set(Base_Color=boots.mix(boots.step(boots.z, -4.4 - 3.3, -4.4 - 3.5), lin(LEG), boots.mix(boots.step(boots.z, -4.4 - 4.45, -4.4 - 4.55), lin(BOOT), lin('#5d6a86'))), Roughness=.5, Coat_Weight=.2)
    leg.data.materials[0] = boots.mat
    return arm, leg, None


climber(head_parts, shut, torso_parts, limb_parts, fades=((-1.3, .7), (-1.4, .8)), more={'pack': pack})
