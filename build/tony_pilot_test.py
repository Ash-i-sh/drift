"""Exercise the pilot in the v6 renderer and export a matched fitting preview."""
import os
from math import dist
from pathlib import Path
import sys

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0] = ['app','build']
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter, QRadialGradient
from PySide6.QtWidgets import QApplication
from armour import ORIGIN, UNIT, pin
from armour_preview import Preview
from suit_show import Scene, attach, module_for
import suit_pilot

OUT = Path('dist/preview/iron-man/tony')


def picture(rig,helmet=1.,assembly=None,glove=1.,scale=2,pen=Qt.NoPen):
    scene = rig.scene
    scene.helmet,scene.assembly,scene.glove = helmet,assembly,glove
    rig.stamp = None
    image = QImage(round(200*scale),round(278*scale),QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(pen)
        p.translate(100*scale,19*scale)
        p.scale(scale/UNIT,scale/UNIT)
        p.translate(0,ORIGIN[1]*UNIT)
        rig.draw(p)
    return image


def check_nod(rig):
    # With the shoulders still, a nod should not swing the head sideways.
    for assembly in (0,None):
        centres = []
        for nod in (-12,0,12):
            rig.scene.nod = nod
            image = picture(rig,helmet=0,assembly=assembly)
            row = [x for x in range(image.width()) if image.pixelColor(x,100).alpha()>200]
            centres.append((row[0]+row[-1])/2)
            # Centreline from the jaw through the collar.
            assert all(image.pixelColor(200,y).alpha()>230 for y in range(183,211))
        assert max(centres)-min(centres) <= 2, centres
    rig.scene.nod = 0


def check_shoulder_fit(rig):
    # Both arms must reach their original sockets before the first cap
    # locks. Moving the shoulders must never shorten the sleeves.
    widths = []
    for step in range(35,66):
        picture(rig,assembly=step/100,scale=1)
        widths.append(dist(rig.arms[-1][0],rig.arms[1][0]))
        for root,_,elbow,_,wrist,_,_ in rig.arms.values():
            assert abs(dist(root,elbow)-24)<1e-6
            assert abs(dist(elbow,wrist)-25)<1e-6
    assert widths[0] < widths[-1]-10
    assert all(0 <= b-a < 1 for a,b in zip(widths,widths[1:]))
    fitted = rig.arms
    picture(rig)
    assert fitted == rig.arms


def check_arms(rig):
    # Check both armholes in torso space as the shoulders lift and turn.
    scene = rig.scene
    for lift,lean in ((15,0),(29,2),(41,0),(57,0),(64,-6),(64,6)):
        scene.lean = lean
        scene.right = (lift,lift+6,lift+10)
        scene.left = tuple(-v for v in scene.right)
        for assembly in (0,None):
            image = picture(rig,assembly=assembly)
            # Compare a preview with a pen to the stage, which disables it.
            assert image == picture(rig,assembly=assembly,pen=Qt.green)
            for side,(root,_,elbow,_,wrist,_,_) in rig.arms.items():
                points = [root,elbow,wrist]
                # Probe all the way across the join below the shoulder cap.
                y = 107 if assembly == 0 else 103
                points.extend(pin((84+side*d,y),rig.lean) for d in range(26,39))
                for x,y in points:
                    pixel = image.pixelColor(round(2*(100+x-ORIGIN[0])),round(2*(19+y)))
                    assert pixel.alpha() > 220, (lift,lean,side,assembly,x,y,pixel.alpha())


def review(stage):
    stage.hero.face = 1
    stage.hero.armour.float.snap(1)
    stage.clock = .37
    rig = stage.hero.armour
    scene = Scene(stage,'time_check',module_for('time_check'))
    attach(stage,scene)
    scene.t = stage.clock
    closed = picture(rig)
    assert not suit_pilot.fitting.cache_info().currsize
    bare = picture(rig,helmet=0)
    assert suit_pilot.fitting.cache_info().currsize
    civilian = picture(rig,assembly=0)
    # Removing the helmet must leave the chest, arms and legs untouched.
    assert closed.copy(0,0,400,200) != bare.copy(0,0,400,200)
    assert closed.copy(0,220,400,336) == bare.copy(0,220,400,336)
    assert bare.copy(0,0,400,180) == civilian.copy(0,0,400,180)
    assert bare.copy(0,220,400,336) != civilian.copy(0,220,400,336)
    assert closed == picture(rig)
    assert closed != picture(rig,glove=0)
    for scale in (.42,1.,2.,3.):
        scene.nod = 12
        stages = [picture(rig,assembly=t,scale=scale) for t in (0,.3,.65,.9,1)]
        assert all(a!=b for a,b in zip(stages,stages[1:]))
        assert stages[0]==picture(rig,assembly=0,scale=scale)

    check_nod(rig)
    check_shoulder_fit(rig)
    check_arms(rig)
    sheet = QImage(1200,556,QImage.Format_ARGB32_Premultiplied)
    with QPainter(sheet) as p:
        light = QRadialGradient(600,240,694)
        light.setColorAt(0,QColor('#617489'))
        light.setColorAt(1,QColor('#253244'))
        p.fillRect(sheet.rect(),light)
        for i,image in enumerate((closed,bare,civilian)):
            p.drawImage(i*400,0,image)
    OUT.mkdir(parents=True,exist_ok=True)
    assert sheet.save(str(OUT/'Tony-fitting.png'))
    assert sheet.copy(0,0,800,556).save(str(OUT/'Tony-helmet.png'))
    print('Helmet, glove, civilian and assembly poses passed at four scales. Head alignment and both arms passed in the tested poses.')


if __name__=='__main__':
    app = QApplication([])
    window = Preview()
    window.timer.stop()
    review(window.canvas.stage)
