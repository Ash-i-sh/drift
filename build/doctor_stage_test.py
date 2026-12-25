"""Exercise the doctor's transformations and crew scenes using six local test packs."""
import json
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication
from preview_player import Preview, load_actor
from sprite_clips import DOCTOR_EFFECTS


def fixture(root, *, lead='Doctor', effects=DOCTOR_EFFECTS, guests=None):
    """Install the real ZIP format without relying on a particular artwork release."""
    def pack(name,actions):
        path=root/(name+'.zip')
        marks={str(n):dict(foot=[24,48],grip=[15,5],carry=[9,27]) for n in range(1,97)}
        poses=dict(idle=[1],front=[21],side=[22],walk=list(range(13,21)),hang=[5,8],climb=[5,7])
        doc=dict(version=1,actions=actions,anchors=marks,poses=poses)
        with ZipFile(path,'w') as z:
            z.writestr('drift-actions.json',json.dumps(doc))
            for n in range(1,97):
                z.writestr(f'shime{n}.png',tile)
        return path

    frame=QImage(48,48,QImage.Format_RGBA8888)
    frame.fill(QColor('#55b9d5'))
    assert frame.save(str(root/'tile.png'))
    tile=(root/'tile.png').read_bytes()
    actions=[]
    for kind in effects:
        frames=([[53,700],[54,650],[55,650],[56,650],[57,450],[59,350],[93,950],[1,600]]
                if kind=='monster' else [[3,1250],[4,1250],[2,1250],[1,1250]])
        actions.append(dict(id=kind,title=kind,effect=kind,cue=2,
                            frames=[[1,1250],[2,1250]]+frames))
    source=pack(lead,actions)
    roles={'Usopp':('kabuto','rubberlaunch'),'Nami':('smitten','thunder'),
           'Zoro':('crosscut','vortex'),'Sanji':('dinner','ifrit'),'Luffy':('pistol','lunch')}
    if guests:
        roles.update(guests)
    crew=[pack(name,[dict(id=k,title=k,frames=[[1,250]]) for k in keys])
          for name,keys in roles.items()]
    try:
        load_actor(source,crew+[source]*(10-len(crew)),root/'actors')
    except ValueError as err:
        assert 'nine' in str(err)
    else:
        raise AssertionError('The preview accepted more than nine visitors.')
    actor=load_actor(source,crew,root/'actors')
    assert len(actor.guest_actors)==len(crew) and actor.guest_actor.name=='Luffy'
    return actor


def until(stage,condition):
    for _ in range(22*60):
        if condition():
            return
        stage.advance(1/60)
    raise AssertionError((stage.lasttrick,stage.clock,stage.hero.mode))


def start(stage,kind):
    stage.gx,stage.gy=stage.anchor()
    stage.gy+=stage.want
    stage.gvx=stage.gvy=0.
    stage.len.snap(stage.want)
    stage.join()
    stage.hang()
    assert stage.perform('clip-'+kind),kind
    until(stage,lambda:stage.clip_effect)
    scene=stage.clip_effect
    assert scene.kind==kind,kind
    return scene


def interrupt(stage):
    scene=start(stage,'monster')
    body=stage.hero
    until(stage,lambda:stage.clock>=scene.time+1.45)
    assert body.mode=='show' and body.scale.v>1.35
    point=QPointF(body.x,body.y)
    mouse=SimpleNamespace(button=lambda:Qt.LeftButton,position=lambda:point,globalPosition=lambda:point)
    stage.mousePressEvent(mouse)
    assert stage.grab is body and body.mode=='air'
    assert not stage.clip_effect and not stage.performing and not body.clip_frame
    assert not body.hidden and body.scale.v==body.scale.to==1.
    # Throw the recovered patient. Check that the guard bounces and is released.
    from kinds import sprite_frame
    stage.throw=(430.,-621.)
    stage.mouseReleaseEvent(mouse)
    assert sprite_frame(body)=='frame-74' and body.bounce>.4
    until(stage,lambda:sprite_frame(body)=='frame-75')
    until(stage,lambda:body.mode=='rope')
    assert body.guard_start is None and body.bounce==body.c.rebound
    assert stage.rope and not stage.grab


def race(stage,expected):
    assert stage.perform('climb')
    until(stage,lambda:stage.clip_effect or not stage.performing)
    if expected:
        scene=stage.clip_effect
        assert scene.kind=='race'
        assert [r.parts for r in scene.runners]==[g.parts for g in expected]
        until(stage,lambda:not stage.performing)
    assert stage.hero.mode=='rope' and stage.pivot is None and not stage.clip_effect


def check(actor,guests):
    from doctor_stage import DoctorScene
    actor.guest_actors=guests
    window=Preview(actor,check=True)
    stage=window.stage
    body=stage.hero
    stage.left,stage.right,stage.floor=0,1280,798
    stage.anchor=lambda:(1180 if guests else 270,37)
    stage.next=float('inf')
    window.zoom(2 if guests else 1)
    image=QImage(1280,800,QImage.Format_ARGB32_Premultiplied)
    # A single matching action is insufficient to identify an installed guest.
    partial=SimpleNamespace(parts=actor.parts,clips={'clip-rubberlaunch','clip-dinner','clip-thunder'})
    window.hub.packs.cast={'partial':partial}
    try:
        assert window.titles['climb']=='Crew rope race'
        race(stage,(guests[-1],guests[0]) if guests else ())
        for kind in DOCTOR_EFFECTS:
            scene=start(stage,kind)
            assert isinstance(scene,DoctorScene)
            assert (scene.usopp,scene.nami,scene.zoro,scene.sanji,scene.luffy)==(guests or (None,)*5),kind
            assert scene.side==(-1 if guests else 1),(kind,scene.side)
            for at in (-1.5,-.36,0.,.64,1.45,2.1,3.7):
                until(stage,lambda:stage.clock>=scene.time+at)
                assert body.mode=='show' and scene.bounds().contains(body.x,body.y),(kind,at)
                if at==0:
                    assert body.clip_frame==scene.cue,kind
                if kind=='monster' and at==1.45:
                    assert body.scale.v>1.35,body.scale.v
                if kind=='monster' and at==3.7:
                    assert body.scale.v<1.,body.scale.v
                image.fill(Qt.transparent)
                with QPainter(image) as p:
                    stage.paint(p)
                    assert p.worldTransform().isIdentity() and p.opacity()==1 and not p.hasClipping()
                if not image.pixelColor(round(body.x),round(body.y)).alpha():
                    area=scene.bounds().toAlignedRect().intersected(image.rect())
                    assert not area.isEmpty(),(kind,at)
                    region=image.copy(area)
                    assert any(bytes(region.constBits())[3::4]),(kind,at)
            until(stage,lambda:not stage.performing)
            assert body.mode=='rope' and not body.hidden and not body.clip_frame and not stage.clip_effect,kind
            assert body.scale.v==body.scale.to==1.,kind
            if guests and kind=='ballthief':
                # The desktop discovers its cast in the installed library.
                actor.guest_actors=()
                window.hub.packs.cast.update({g.id:g for g in guests})
        interrupt(stage)
    finally:
        window.close()


if __name__=='__main__':
    app=QApplication([])
    random.seed(151)
    with TemporaryDirectory() as temp:
        actor=fixture(Path(temp))
        guests=actor.guest_actors
        actor.guest_actor=None
        check(actor,())
        actor.guest_actor=guests[-1]
        check(actor,guests)
    print(f'{len(DOCTOR_EFFECTS)} doctor scenes passed solo and with five visitors, Monster Point recovery passed')
