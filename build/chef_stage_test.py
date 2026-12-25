"""Check imported cooking and kick scenes without any downloaded character packs."""
import json
import math
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication
from cast import Character
from chef_stage import ChefScene
from community_sprites import install
from preview_player import Preview
from sprite_clips import CHEF_EFFECTS


def fixture(root):
    folder=root/'Kitchen'
    folder.mkdir()
    # Give the optional diners a full set of poses, using only plain tiles.
    image=QImage(48,48,QImage.Format_RGBA8888)
    for n in range(1,97):
        image.fill(QColor.fromHsv(31*n%360,180,220))
        assert image.save(str(folder/f'shime{n}.png'))
    actions=[dict(id=k,title=k,effect=k,cue=2,
                  frames=[[1,1200],[1,1200],[2,1200],[2,1200],[1,1200]]) for k in CHEF_EFFECTS]
    doc=dict(version=1,anchors={'2':dict(foot=[24,48],carry=[6,29])},actions=actions)
    (folder/'drift-actions.json').write_text(json.dumps(doc),'utf8')
    key,=install(folder,root/'actors')
    return Character(root/'actors'/key)


def until(stage,condition):
    for _ in range(16*60):
        if condition():
            return
        stage.advance(1/60)
    raise AssertionError((stage.lasttrick,stage.clock,stage.hero.mode))


def check(actor,guests):
    actor.guest_actors=guests
    window=Preview(actor,check=True)
    stage=window.stage
    body=stage.hero
    stage.left,stage.right,stage.floor=0,1000,718
    stage.anchor=lambda:(780 if guests else 270,37)
    stage.gx,stage.gy=stage.anchor()
    stage.join()
    stage.next=float('inf')
    window.zoom(2 if guests else 1)
    image=QImage(1000,720,QImage.Format_ARGB32_Premultiplied)
    contacts={'rivals':(47,-47),'ifrit':(52,-47),'trio':(72,-63)}
    try:
        for kind in CHEF_EFFECTS:
            assert stage.perform('clip-'+kind),kind
            until(stage,lambda:stage.clip_effect)
            scene=stage.clip_effect
            assert isinstance(scene,ChefScene) and scene.kind==kind
            assert (scene.luffy,scene.zoro)==(guests or (None,None))
            for at in (-.51,0.,1.26):
                until(stage,lambda:stage.clock>=scene.time+at)
                assert body.mode=='show' and scene.bounds().contains(body.x,body.y),kind
                if at==0 and kind in contacts:
                    # Compare the actual painted carry point in screen space, including mirroring.
                    assert body.clip_frame==scene.cue and scene.side==(-1 if guests else 1)
                    x,y=contacts[kind]
                    target=(scene.x+x*scene.side*scene.k,scene.y+y*scene.k)
                    assert math.dist(body.hand(),target)<1.2,(kind,body.hand(),target)   # he breathes, so not to the last hair
                if at==0 and kind=='skywalk':
                    assert body.y<stage.floor/2
                image.fill(Qt.transparent)
                with QPainter(image) as p:
                    stage.paint(p)
                    assert p.worldTransform().isIdentity() and p.opacity()==1
                assert image.pixelColor(round(body.x),round(body.y)).alpha(),(kind,at)
            until(stage,lambda:not stage.performing)
            assert body.mode=='rope' and not body.hidden and not body.clip_frame and not stage.clip_effect
    finally:
        window.close()


if __name__=='__main__':
    app=QApplication([])
    random.seed(610)
    with TemporaryDirectory() as temp:
        chef=fixture(Path(temp))
        check(chef,())
        captain=SimpleNamespace(parts=chef.parts,unit=chef.unit,clips={'clip-pistol','clip-lunch'})
        swordsman=SimpleNamespace(parts=chef.parts,unit=chef.unit,clips={'clip-crosscut','clip-vortex'})
        check(chef,(captain,swordsman))
    print('Chef scenes, mirrored kick targets, optional guests and rope recovery passed')
