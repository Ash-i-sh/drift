"""Exercise the flower routines and display handoff using portable test ZIPs."""
import json
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication
from doctor_stage_test import fixture, race, start, until
from preview_player import Preview
from sprite_clips import EFFECTS, FLEUR_EFFECTS
from sprite_crossing import Crossing


def interrupt(stage):
    scene=start(stage,'demonio')
    body=stage.hero
    until(stage,lambda:stage.clock>=scene.time+1.45)
    assert body.mode=='show' and body.scale.v>1.5
    point=QPointF(body.x,body.y)
    mouse=SimpleNamespace(button=lambda:Qt.LeftButton,position=lambda:point,globalPosition=lambda:point)
    stage.mousePressEvent(mouse)
    assert stage.grab is body and body.mode=='air'
    assert not stage.clip_effect and not stage.performing and not body.clip_frame
    assert not body.hidden and body.scale.v==body.scale.to==1.
    stage.mouseReleaseEvent(mouse)
    until(stage,lambda:body.mode=='rope')
    assert stage.rope and not stage.grab


def check(actor,guests):
    from fleur_stage import FleurScene
    actor.guest_actors=guests
    actor.guest_actor=guests[-2] if guests else None
    window=Preview(actor,check=True)
    stage=window.stage
    body=stage.hero
    stage.left,stage.right,stage.floor=0,1280,798
    stage.anchor=lambda:(1180 if guests else 270,37)
    stage.next=float('inf')
    window.zoom(2 if guests else 1)
    image=QImage(1280,800,QImage.Format_ARGB32_Premultiplied)
    partial=SimpleNamespace(parts=actor.parts,clips={'clip-guardpoint','clip-dinner','clip-thunder'})
    window.hub.packs.cast={'partial':partial}
    try:
        assert window.titles['climb']=='Crew rope race'
        race(stage,guests[-2:])
        for kind in FLEUR_EFFECTS:
            scene=start(stage,kind)
            assert isinstance(scene,FleurScene) and len(scene.arm.pivots)==12,(kind,type(scene))
            found=(scene.usopp,scene.nami,scene.zoro,scene.sanji,scene.luffy,scene.chopper)
            assert found==(guests or (None,)*6),kind
            assert scene.side==(-1 if guests else 1),(kind,scene.side)
            for at in (-1.5,-.36,.0,.64,1.45,2.1,3.7):
                until(stage,lambda:stage.clock>=scene.time+at)
                assert body.mode=='show' and scene.bounds().contains(body.x,body.y),(kind,at)
                if at==0:
                    assert body.clip_frame==scene.cue,kind
                if kind=='demonio' and at==1.45:
                    assert body.scale.v>1.5,body.scale.v
                if kind=='petaljump' and .4<at<2.85:
                    assert scene.dx>100 and not body.hidden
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
            if guests and kind=='headpats':
                actor.guest_actors=()
                window.hub.packs.cast.update({g.id:g for g in guests})
        interrupt(stage)
    finally:
        window.close()


def cross(actor):
    """Exercise the desktop's enabled-display policy in both directions."""
    screens=QApplication.screens()
    assert len(screens)==2
    for home,other in (screens,screens[::-1]):
        window=Preview(actor,check=True)
        try:
            stage=window.stage
            stage.next=float('inf')
            window.scr=home
            window.position()
            stage.crossing=travel=Crossing(window,stage=stage)
            guest=SimpleNamespace(scr=other,isVisible=lambda:True)
            stage.h.windows={'home':window,'other':guest}
            scene=start(stage,'petaljump')
            until(stage,lambda:stage.clock>scene.time+.99)
            assert travel.guest and travel.guest.isVisible() and travel.guest.scr==other
            assert other.availableGeometry().contains(travel.guest.geometry())
            assert travel.guest.testAttribute(Qt.WA_TransparentForMouseEvents)
            assert stage.hero.hidden and scene.remote
            for at in (1.,1.3,1.95,2.3):
                until(stage,lambda:stage.clock>=scene.time+at)
                image=travel.guest.grab().toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
                assert image.pixelColor(image.width()//2,image.height()-round(10*stage.hero.u)).alpha()>210
            # Disabling the destination during the visit restores the local fallback.
            stage.h.windows.pop('other')
            stage.advance(1/60)
            assert not travel.guest and not scene.remote and not stage.hero.hidden
            stage.h.windows['other']=guest
            stage.advance(1/60)
            assert travel.guest and scene.remote and stage.hero.hidden
            until(stage,lambda:stage.clock>scene.time+3.22)
            assert not travel.guest and not stage.hero.hidden
            until(stage,lambda:not stage.performing)
            assert stage.hero.mode=='rope' and stage.rope and not stage.clip_effect
        finally:
            window.close()


if __name__=='__main__':
    assert len(FLEUR_EFFECTS)==20 and all(EFFECTS.count(k)==1 for k in FLEUR_EFFECTS)
    random.seed(161)
    with TemporaryDirectory(dir='.') as temp:
        root=Path(temp)
        screens=[dict(name='Home',x=0,y=0,width=1280,height=800),
                 dict(name='Guest',x=-1920,y=-140,width=1920,height=1080)]
        cfg=root/'screens.json'
        cfg.write_text(json.dumps({'screens':screens}))
        # Qt splits platform options on colons, including the drive prefix on Windows.
        app=QApplication(['Drift','-platform','offscreen:configfile='+cfg.resolve().relative_to(Path.cwd().resolve()).as_posix()])
        actor=fixture(root,lead='Archaeologist',effects=FLEUR_EFFECTS,guests={'Chopper':('monster','guardpoint')})
        guests=actor.guest_actors
        assert len(guests)==6 and actor.guest_actor.name=='Luffy'
        check(actor,())
        check(actor,guests)
        cross(actor)
    print(f'{len(FLEUR_EFFECTS)} flower scenes passed solo and with six visitors, both display crossings passed')
