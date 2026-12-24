"""Bake the approved fitting for Drift's existing 240-unit pilot skeleton.

Run python build/tony/bake.py from the project root. Only this build step
needs NumPy and ModernGL. The app reads the resulting sheet with Qt.
"""
import json
from math import atan2, degrees, hypot
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QPainter, QPainterPath

from fitting import contour
from motion import about, apply, hand_point, pose
from preview import CAMERA, Studio

OUT = Path('app/tony-pilot')
SCALE = 4


def bake():
    studio = Studio(*CAMERA)
    # The camera is centred on the original reference coordinates.
    origin = QPointF(543-CAMERA[0]/2,720-CAMERA[1]/2)
    atlas = QImage(176*SCALE,236*SCALE,QImage.Format_ARGB32_Premultiplied)
    atlas.fill(Qt.transparent)
    slots = {}

    def surface(name, key=None, time=0, head_pose=None):
        def matches(layer,bones):
            return layer in name and (key is None or key in bones)
        rgba = next(studio.render(time,matches,head_pose))
        return QImage(rgba,*CAMERA,QImage.Format_RGBA8888_Premultiplied).copy()

    def part(name, image, slot, source, scale, angle=0, mask=None):
        # Normalise to a vertical bone. The actor restores the joint's
        # rotation at runtime. Negative space at the ends hides the joins.
        x,y,w,h,px,py = slot
        slots[name] = slot
        with QPainter(atlas) as p:
            p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            p.scale(SCALE,SCALE)
            p.setClipRect(QRectF(x,y,w,h))
            p.translate(x+px,y+py)
            if mask is not None:
                p.setClipPath(mask,Qt.IntersectClip)
            p.scale(*scale)
            p.rotate(angle)
            p.translate(-source[0],-source[1])
            p.drawImage(origin,image)

    def bone(name,image,slot,root,end,length,width,mask=None):
        x,y = end[0]-root[0],end[1]-root[1]
        part(name,image,slot,root,(width,length/hypot(x,y)),degrees(atan2(x,y)),mask)

    # The reference looks to one side. Level the pupils and turn the
    # sculpt towards the camera about the bridge of the nose.
    straight = about((520,143,52),roll=5,yaw=12,pitch=-1.5)
    part('head',surface({'head'},head_pose=straight),(0,0,72,84,36,82),(520,260),(.382,.348))
    suit = surface({'torso'})
    # Keep the shirt, tie and lapels continuous. Allow the tops of the
    # sleeves to overlap the rotating shoulder under the jacket.
    neck = contour((-10,-13),(10,-13),(8.25,-4,9.8,0),(0,4),
                   (-9.8,0),(-8.25,-4,-10,-13))
    part('neck',suit,(1,214,25,21,12.5,16),(554,251),(.59,.64),mask=neck)
    # Follow the shirt opening so the upper edge of the coat never
    # leaves a horizontal cut across the skin below the chin.
    coat = contour((-13,-61.5),(-9.3,-61),(-.3,-57.35),(7,-60.6),
                   (13,-61.5),(39,-53),(36,-32),(38,11),
                   (25,15),(0,14),(-25,15),(-38,11),(-36,-32),(-39,-53),(-13,-61.5))
    part('coat',suit,(73,0,102,98,51,80),(541,670),(.202,.145),mask=coat)
    bones = pose(0)
    for side,tag,col in ((-1,'L',0),(1,'R',32)):
        hip = apply(bones['leg',side],(540+side*78,779,0))
        knee = apply(bones['shin',side],(535+side*108,1037,40))
        ankle = (535+side*147,1340)
        leg = QPainterPath()
        leg.addRoundedRect(QRectF(-12.5,-9,25,44),10,9)
        bone('thigh'+tag,suit,(col,89,31,50,15,10),hip,knee,30,.162,leg)
        leg = QPainterPath()
        leg.addRoundedRect(QRectF(-10,-7,20,34),8,6)
        bone('shin'+tag,suit,(col,140,31,40,15,10),knee,ankle,25,.166,leg)
        shoe = QPainterPath()
        shoe.addRoundedRect(QRectF(-12,-5,24,27),6,5)
        part('shoe'+tag,suit,(col,182,31,30,15+side*2,6),ankle,(.208,.23),mask=shoe)

    # Both sleeves use the same left-hand reference, mirrored by the pilot.
    shoulder = apply(bones['upper',-1],(402,358,0))
    elbow = apply(bones['forearm',-1],(292,477,9))
    wrist = apply(bones['cuff',-1],hand_point(-1,0,0))
    upper = contour((-10,3),(-10,-4,-7,-8,0,-8),(7,-8,10,-4,10,3),
                    (10,9,9,14,8.5,20),(9,26,7,31,0,31),
                    (-7,31,-9,28,-9,23),(-10,16,-10.4,8,-10,3))
    bone('sleeve',surface({'arm'},('upper',-1)),(65,101,36,47,18,11),
         shoulder,elbow,24,.25,upper)
    bone('cuff',surface({'arm'},('forearm',-1)),(102,101,32,46,16,11),
         elbow,wrist,25,.193)
    for i,time in enumerate((0,3.50,3.66,3.82,4.00,4.32)):
        palm = pose(time)['palm',-1]
        wrist = apply(palm,hand_point(-1,0,0))
        centre = apply(palm,hand_point(-1,60,0))
        skin = surface({'palm','thumb','digit'},('palm',-1),time)
        bone('hand'+str(i),skin,(65+31*(i%3),150+35*(i//3),30,34,15,6),
             wrist,centre,9.2,.174)

    if not atlas.save(str(OUT.with_suffix('.png'))):
        raise OSError(OUT)
    OUT.with_suffix('.json').write_text(json.dumps({'scale':SCALE,'parts':slots})+'\n','utf8')


if __name__=='__main__':
    bake()
