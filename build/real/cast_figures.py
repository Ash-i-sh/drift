"""Render Drift's collectible figures with the existing hanging-character rig.

Run from the Drift root:
    blender -b --python build/real/cast_figures.py -- batman lupe
With no names, render the complete set. Images and rig boxes go to characters.
"""
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import kit as rig
import bpy
from mathutils import Vector


ARMOR = {
    'batman': ('#20262e', '#344247', '#d8a847', .28),
    'iron-man': ('#922b32', '#d5a749', '#9cf2ff', .74),
    'spider-man': ('#a32936', '#263d68', '#f0ecdf', .08),
}
SPECIAL = ('lupe',)
CAST = tuple(ARMOR) + SPECIAL
MAT = {}


def surface(color, metal=0., rough=.46, texture=.10, light=0.):
    key = color, metal, rough, texture, light
    if key not in MAT:
        shader = rig.Tree(color)
        shader.set(Base_Color=rig.lin(color), Metallic=metal, Roughness=rough,
                   Coat_Weight=.18 if metal else .09)
        if texture:
            noise = shader.tex('ShaderNodeTexNoise', 18).outputs['Fac']
            shader.bump(noise, texture, .018)
        if light:
            shader.emit(rig.lin(color), light)
        MAT[key] = shader.mat
    return MAT[key]


def oval(name, at, scale, coat, angle=0):
    mesh = rig.sphere(name, at, 1., coat)
    mesh.scale = scale
    mesh.rotation_euler[1] = math.radians(angle)
    return mesh


def tile(name, at, extent, coat, bevel=.18):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    part = bpy.context.object
    part.name = name
    part.dimensions = extent
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rounding = part.modifiers.new('Rounded edges', 'BEVEL')
    rounding.width = bevel
    rounding.segments = 3
    part.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    part.data.materials.append(coat)
    return part


def rod(name, a, b, width, coat):
    a, b = Vector(a), Vector(b)
    chord = b-a
    part = oval(name, (a+b)/2, (width, width, chord.length/2+width*.5), coat)
    part.rotation_mode = 'QUATERNION'
    part.rotation_quaternion = chord.to_track_quat('Z', 'Y')
    return part


def close_eyes(eyes):
    for mesh in eyes:
        mesh.scale.z *= .16


def hoodie(top, accent):
    main, trim = surface(top, texture=.25), surface(accent, texture=.19)
    pale = surface('#ddd5c8', texture=.16)
    mesh = [oval('chest',(0,0,3.45),(3.73,1.91,3.37),main),
            oval('waist',(0,.03,1.29),(2.69,1.62,1.63),main)]
    mesh.append(oval('collar',(0,-1.01,5.76),(2.44,1.08,.56),trim))
    for x in (-.65,.65):
        mesh.append(rod('drawstring',(x,-1.82,5.65),(x*.85,-1.98,3.55),.10,pale))
    return mesh


def limb_pack(top, palm, trousers, shoe='#25232a', metal=0., broad=1.):
    def pair(name,length,reach,radius,outer,tip):
        coat = surface(outer, metal, .47, .22)
        cuff = surface(tip, metal*.65, .39)
        upper = rig.along(length, [(0,radius),(0.4,radius), (1,radius*.80)], step=.47)
        lower = rig.along(reach, [(0,radius*.83),(.43,radius*.83),(1,radius*.61)], step=.45)
        body = rig.limb(name,(length,upper),(reach,lower),coat,band=.78,voxel=.18,smooth=2)
        if name == 'arm':
            hand = oval('fitted glove or palm', (0,-.08,-length-reach+.11),(.86*broad,.68,1.10),cuff)
        else:
            hand = oval('shoe',(0,-.55,-length-reach+.03),(1.05*broad,1.42,.74),cuff)
        return [body,rig.attach(hand,body)]
    return pair('arm',4.2,4.6,.97*broad,top,palm),pair('leg',4.4,4.6,1.10*broad,trousers,shoe),None


def helmet(key, main, accent, light, metal):
    shell, panel = surface(main,metal,.36),surface(accent,metal,.36)
    glass = surface(light,rough=.20,light=.16 if key=='iron-man' else 0.)
    shadow = surface('#1d1c21',rough=.39)
    mesh = [oval('helmet base',(0,0,.02),(3.87,2.75,4.43),shell)]
    eyes = []
    if key == 'spider-man':
        for side in (-1,1):
            mesh.append(oval('lens surround',(side*1.43,-2.58,.88),(1.48,.56,.96),shadow,side*-38))
            eyes.append(oval('eye lens',(side*1.43,-2.98,.92),(1.26,.33,.72),glass,side*-38))
        for i in range(7):
            angle = math.tau*i/7
            pts=[]
            for z in range(7):
                t = (z-3)*.34
                pts.append((3.92*math.cos(angle)*math.cos(t),2.77*math.sin(angle)*math.cos(t),4.45*math.sin(t)))
            mesh += [rod('raised suit seam', a,b,.045,shadow) for a,b in zip(pts,pts[1:])]
    elif key == 'iron-man':
        mesh.extend([oval('alloy faceplate',(0,-1.63,-.30),(3.18,1.29,3.35),panel),
                     tile('chin plate',(0,-2.45,-2.38),(3.43,.78,1.0),panel,.30)])
        for side in (-1,1):
            mesh.append(oval('temple plate',(side*3.46,-.37,.16),(.80,1.23,1.18),shell))
            eyes.append(tile('slotted light',(side*1.48,-2.77,.55),(1.72,.48,.47),glass,.16))
    else:
        jaw = surface('#af8067')
        mesh.append(oval('lower face',(0,-1.46,-2.40),(2.60,1.42,1.37),jaw))
        for side in (-1,1):
            mesh.append(rod('cowl ear',(side*2.87,.01,1.9),(side*3.08,.08,5.84),.47,shell))
            eyes.append(oval('mask eye',(side*1.45,-2.36,.55),(.94,.45,.42),glass,side*15))
    return mesh,eyes


def armor_torso(key, main, accent, light, metal):
    shell, panel = surface(main,metal,.40),surface(accent,metal,.39)
    mesh = [oval('cuirass',(0,0,3.45),(3.55,2.02,3.39),shell),
            oval('waist armor',(0,.12,1.37),(2.47,1.68,1.56),panel)]
    if key == 'iron-man':
        mesh.append(oval('chest inset',(0,-1.60,4.01),(1.23,.66,1.22),panel))
        mesh.append(oval('reactor',(0,-2.21,4.05),(.80,.25,.82),surface(light,light=.8)))
    if key in ('batman','spider-man'):
        badge = panel if key=='spider-man' else surface(light,metal=.22)
        mesh.append(oval('chest emblem',(0,-1.86,4.03),(1.38,.24,.43),badge))
        if key == 'spider-man':
            for x in (-1.,1.):
                for z in (3.66,4.15,4.62):
                    mesh.append(rod('emblem legs',(0,-2.0,4.04),(x,-2.03,z),.075,badge))
        else:
            mesh.append(tile('utility belt',(0,-1.07,1.45),(4.86,1.74,.67),badge,.24))
    return mesh


def lupe_head():
    fur, light, nose = surface('#76808b',texture=.36),surface('#ccc8b3',texture=.32),surface('#2a2732',rough=.28)
    head=[oval('wolf head',(0,.17,-.25),(3.65,2.68,3.60),fur),
          oval('cream muzzle',(0,-1.57,-1.34),(2.35,1.56,1.56),light),
          oval('nose',(0,-2.98,-.97),(.88,.68,.45),nose)]
    eyes=[]
    for side in (-1,1):
        head.append(oval('pointed ear',(side*2.59,.0,3.11),(1.14,1.0,1.91),fur,side*22))
        head.append(oval('ear lining',(side*2.73,-.73,3.14),(.67,.47,1.22),nose,side*22))
        for n in range(3):
            head.append(oval('cheek tuft',(side*(2.25+n*.32),-.2,-1.36-n*.24),
                             (.85,.91,.56),light,side*15))
        eyes.append(oval('golden eye',(side*1.55,-2.14,.27),(.67,.53,.65),surface('#dfb552',rough=.21)))
        eyes.append(oval('pupil',(side*1.55,-2.58,.24),(.235,.26,.46),nose))
    return head,eyes


def render(key):
    if key in ARMOR:
        main,accent,light,metal = ARMOR[key]
        rig.climber(lambda:helmet(key,main,accent,light,metal),close_eyes,
                    lambda:armor_torso(key,main,accent,light,metal),
                    lambda:limb_pack(main,accent,accent,main,metal,1.06))
    elif key=='lupe':
        rig.climber(lupe_head,close_eyes,lambda:hoodie('#6d7785','#9b4e4e'),
                    lambda:limb_pack('#76808b','#c4c2b2','#626c76','#c4c2b2'))


if __name__=='__main__':
    requested = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else CAST
    rig.ONLY = set()
    rig.PPU = int(os.environ.get('DRIFT_RENDER_SCALE', '14'))
    rig.BENDS = list(range(0,151,15))
    rig.S.render.use_persistent_data = True
    if engine := os.environ.get('DRIFT_RENDER_ENGINE'):
        rig.S.render.engine = engine
    for key in requested:
        if key not in CAST:
            raise SystemExit(f'Unknown figure {key}')
        rig.start(key)
        render(key)
        for item in list(rig.S.objects):
            if item.type in ('MESH','ARMATURE'):
                bpy.data.objects.remove(item, do_unlink=True)
        print(f'FIGURE DONE {key}', flush=True)
