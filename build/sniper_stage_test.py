"""Exercise imported slingshot scenes and grapple recovery without downloaded art."""
import json
from math import dist
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication
from cast import Character
from community_sprites import install
from preview_player import Preview
from sniper_stage import SniperScene
from sprite_clips import SNIPER_EFFECTS


def fixture(root):
    folder=root/'Slingshot'
    folder.mkdir()
    # Visitors can sample any pose in their own pack, even outside the active clip.
    tile=QImage(48,48,QImage.Format_RGBA8888)
    for n in range(1,97):
        tile.fill(QColor.fromHsv(n*47%360,182,231))
        assert tile.save(str(folder/f'shime{n}.png'))
    actions=[dict(id=kind,title=kind,effect=kind,cue=2,
                  frames=[[1,1250],[1,1250],[2,1200],[2,1450],[1,1450]])
             for kind in SNIPER_EFFECTS]
    anchors={'1':dict(foot=[24,48],grip=[7,16],carry=[40,18]),
             '2':dict(foot=[24,48],grip=[7,16],carry=[5,16])}
    data=dict(version=1,actions=actions,anchors=anchors,
              poses=dict(idle=[1],front=[21],side=[22],walk=list(range(13,21))))
    (folder/'drift-actions.json').write_text(json.dumps(data),'utf8')
    key,=install(folder,root/'actors')
    return Character(root/'actors'/key)


def until(stage,condition):
    for _ in range(18*60):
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
    assert isinstance(scene,SniperScene) and scene.kind==kind,kind
    return scene


def interrupt(stage):
    scene=start(stage,'grapple')
    body=stage.hero
    until(stage,lambda:stage.clock>scene.time and body.y<stage.floor-body.foot*body.u-15)
    assert stage.clip_effect is scene and body.mode=='show'
    point=QPointF(body.x,body.y)
    mouse=SimpleNamespace(button=lambda:Qt.LeftButton,position=lambda:point,globalPosition=lambda:point)
    stage.mousePressEvent(mouse)
    assert stage.grab is body and body.mode=='air'
    assert not stage.clip_effect and not stage.performing and not body.clip_frame
    assert not body.hidden and body.tilt.v==0.
    assert (QPointF(body.x,body.y)-point).manhattanLength()<1.
    stage.mouseReleaseEvent(mouse)
    assert stage.grab is None
    until(stage,lambda:body.mode=='rope')
    assert stage.rope and not stage.clip_effect and not body.hidden


def check(actor,with_crew):
    def visitor(*actions):
        return SimpleNamespace(parts=actor.parts,unit=actor.unit,
                               clips=dict.fromkeys('clip-'+k for k in actions))

    partial=visitor('dinner','pistol','vortex','thunder')
    crew=(visitor('dinner','ifrit'),visitor('pistol','lunch'),visitor('crosscut','vortex'),
          visitor('smitten','thunder')) if with_crew else (None,)*4
    actor.guest_actors=tuple(reversed(crew)) if with_crew else ()
    window=Preview(actor,check=True)
    stage=window.stage
    body=stage.hero
    stage.left,stage.right,stage.floor=0,1000,718
    stage.anchor=lambda:(970 if with_crew else 270,37)
    stage.next=float('inf')
    window.zoom(2 if with_crew else 1)
    image=QImage(1000,720,QImage.Format_ARGB32_Premultiplied)
    window.hub.packs.cast={'partial':partial}
    try:
        for kind in SNIPER_EFFECTS:
            scene=start(stage,kind)
            assert (scene.sanji,scene.luffy,scene.zoro,scene.nami)==crew,kind
            assert scene.side==(-1 if with_crew else 1),(kind,scene.side)
            for at in (-.53,0.,.06,.17,.73,1.62,2.37):
                until(stage,lambda:stage.clock>=scene.time+at)
                assert body.mode=='show' and scene.bounds().contains(body.x,body.y),(kind,at)
                if at==0:
                    assert body.clip_frame==scene.cue,kind
                    if kind=='kabuto':
                        # The pellet must leave the center of the registered fork.
                        x,y=scene.point('grip')
                        assert dist(scene.origin,(x+6,y-4))<.4,scene.origin   # he breathes, so not to the last hair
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
            if with_crew and kind=='kabuto':
                # Use the installed library instead of preview ZIPs for the remaining routines.
                actor.guest_actors=()
                window.hub.packs.cast.update(enumerate(crew))
        interrupt(stage)
    finally:
        window.close()


if __name__=='__main__':
    app=QApplication([])
    random.seed(127)
    with TemporaryDirectory() as temp:
        actor=fixture(Path(temp))
        check(actor,False)
        check(actor,True)
    print(f'{len(SNIPER_EFFECTS)} sniper scenes passed solo and with mirrored crew, grapple interruption passed')
