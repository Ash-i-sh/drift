"""Exercise the shipwright pack, cross-display bridge and desktop reaction gates."""
import json
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication
from cast import Cast
from doctor_stage_test import fixture, race, start, until
from preview_player import Preview
from sprite_clips import CYBORG_EFFECTS, EFFECTS
from sprite_crossing import Crossing


def paint(stage):
    image=QImage(stage.size(),QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as painter:
        stage.paint(painter)
        assert painter.worldTransform().isIdentity() and not painter.hasClipping()
        assert painter.opacity()==1
    return image


def check(actor,guests):
    from cyborg_stage import CyborgScene
    actor.guest_actors=guests
    actor.guest_actor=guests[4] if guests else None
    w=Preview(actor,check=True)
    try:
        s=w.stage
        assert not s.sprite_cues
        s.next=float('inf')
        w.zoom(2 if guests else 1)
        assert w.titles['climb']=='Crew rope race'
        race(s,(guests[0],guests[4]) if guests else ())
        # No desktop or preview sync calls here, exercise the single-display path.
        for kind in CYBORG_EFFECTS:
            scene=start(s,kind)
            assert isinstance(scene,CyborgScene),kind
            found=(scene.usopp,scene.nami,scene.zoro,scene.sanji,scene.luffy,scene.chopper,scene.robin)
            assert found==(guests or (None,)*7)
            for at in (-1.,0.,.52,1.05,1.59,2.25,2.96,3.79):
                until(s,lambda:s.clock>=scene.time+at)
                assert s.hero.mode=='show' and scene.bounds().contains(s.hero.x,s.hero.y),kind
                assert not s.hero.hidden and not scene.remote
                if kind=='skybridge' and at==1.59:
                    assert scene.dx>130 and scene.dy<-25
                paint(s)
            until(s,lambda:not s.performing)
            assert s.hero.mode=='rope' and s.rope and not s.hero.hidden and not s.clip_effect
            assert s.hero.scale.v==1.
    finally:
        w.close()


def crossing(actor):
    screens=QApplication.screens()
    assert len(screens)==2
    for home,other in (screens,screens[::-1]):
        w=Preview(actor,check=True)
        try:
            s=w.stage
            s.next=float('inf')
            w.scr=home
            w.position()
            s.crossing=trip=Crossing(w,stage=s)
            s.h.windows={'home':w,'other':SimpleNamespace(scr=other,isVisible=lambda:True)}
            scene=start(s,'skybridge')
            until(s,lambda:s.clock>=scene.time+1.49)
            assert trip.guest and trip.guest.isVisible() and trip.guest.scr==other
            assert trip.guest.testAttribute(Qt.WA_TransparentForMouseEvents)
            assert other.availableGeometry().contains(trip.guest.geometry())
            side=1 if other.geometry().center().x()>home.geometry().center().x() else -1
            assert trip.guest.side==scene.side==side
            assert scene.remote and s.hero.hidden and scene.bounds().contains(s.hero.x,s.hero.y)
            guest=trip.guest.grab().toImage()
            # The hero has crossed the seam. Only the bridge remains on the home screen.
            x=round(106*scene.k)
            if side<0:x=guest.width()-x
            region=guest.copy(x-27,guest.height()-round(100*scene.k),54,round(56*scene.k))
            region=region.convertToFormat(QImage.Format_ARGB32)
            assert any(bytes(region.constBits())[3::4])
            paint(s)
            # Hide the destination mid-visit. The owner must immediately draw on the local deck.
            other_window=s.h.windows.pop('other')
            s.advance(1/60)
            assert not s.hero.hidden and not scene.remote and not trip.guest
            assert 0<s.hero.x<s.right
            s.h.windows['other']=other_window
            s.advance(1/60)
            assert s.hero.hidden and scene.remote and trip.guest
            until(s,lambda:s.clock>=scene.time+3.37)
            assert not s.hero.hidden and s.hero.face==-side
            until(s,lambda:not s.performing)
            assert s.hero.mode=='rope' and s.rope and not trip.guest and not s.clip_effect
        finally:
            w.close()


def reactions(actor):
    # Reuse Cast.sync in place of an OS poller. The preview on its own is offline.
    w=Preview(actor,check=True)
    h=w.hub
    h.windows={1:w}
    h.battery=SimpleNamespace(percent=80,power_plugged=False)
    h.suit_delivery=4
    h.o.update(character=actor.id,sceneFrequency='Manual only',power=True,media=True,downloads=True,
               motion=True,react=True,guests=False)
    h.packs.cast={actor.id:actor}
    track={'playing':False}
    h.studio=SimpleNamespace(song=lambda:track)
    h.idle=0
    h.quiet=False
    h.pet_on=lambda:True
    cast=Cast(h)
    cast.place=lambda:w
    try:
        cast.sync()
        s=cast.stage
        s.timer.stop()
        s.next=float('inf')
        assert s.sprite_cues and s.crossing and not s.performing
        for _ in range(90):s.advance(1/60)

        def trigger(key):
            cast.sync()
            assert s.performing and s.lasttrick=='clip-'+key,key
            until(s,lambda:not s.performing)
            cast.sync()
            assert not s.performing and not s.sprite_cues.pending

        track['playing']=True
        trigger('speakers')
        track['playing']=False
        cast.sync()
        track['playing']=True
        cast.sync()
        assert not s.performing  # rapid resume is coalesced
        h.battery.percent=15
        trigger('colacell')
        s.pending_trick='wave'
        h.suit_delivery+=1
        cast.sync()
        assert s.pending_trick=='wave' and not s.performing
        s.pending_trick=None
        trigger('delivery')

        s.clock+=45
        for option in ('downloads','react'):
            h.o[option]=False
            h.suit_delivery+=1
            cast.sync()
            h.o[option]=True
            cast.sync()
            assert not s.performing
        for name,value in (('quiet',True),('idle',181),('calm',lambda:True),('pet_on',lambda:False)):
            old=getattr(h,name)
            setattr(h,name,value)
            h.suit_delivery+=1
            cast.sync()
            setattr(h,name,old)
            cast.sync()
            assert not s.performing and not s.sprite_cues.pending
    finally:
        cast.stop()
        w.close()


if __name__=='__main__':
    assert len(CYBORG_EFFECTS)==25 and all(EFFECTS.count(k)==1 for k in CYBORG_EFFECTS)
    random.seed(372)
    with TemporaryDirectory(dir='.') as temp:
        root=Path(temp)
        screens=[dict(name='Home',x=0,y=0,width=1280,height=800),
                 dict(name='Visit',x=-1920,y=-140,width=1920,height=1080)]
        cfg=root/'screens.json'
        cfg.write_text(json.dumps({'screens':screens}))
        cfg=cfg.resolve().relative_to(Path.cwd().resolve()).as_posix()
        app=QApplication(['Drift','-platform','offscreen:configfile='+cfg])
        actor=fixture(root,lead='Shipwright',effects=CYBORG_EFFECTS,
                      guests={'Chopper':('monster','guardpoint'),'Robin':('seis','demonio')})
        guests=actor.guest_actors
        assert len(guests)==7 and actor.guest_actor.name=='Luffy'
        check(actor,())
        check(actor,guests)
        crossing(actor)
        reactions(actor)
    print('Shipwright routines passed solo and with seven guests, both bridge directions and desktop reactions passed')
