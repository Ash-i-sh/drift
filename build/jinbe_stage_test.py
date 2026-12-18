"""Check water scenes, rebound, display routing and the helmsman's cue gates."""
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
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
from cast import Cast
from cyborg_stage_test import paint
from doctor_stage_test import fixture, race, start, until
from preview_player import Preview
from sprite_clips import JINBE_EFFECTS, EFFECTS
from sprite_crossing import Crossing


def check(actor,guests):
    from jinbe_stage import JinbeScene
    actor.guest_actors=guests
    actor.guest_actor=guests[4] if guests else None
    w=Preview(actor,check=True)
    try:
        s=w.stage
        assert actor.helmsman and not s.sprite_cues and w.titles['climb']=='Crew rope race'
        s.next=float('inf')
        w.zoom(2 if guests else 1)
        # Test rope stretch with no manual pull. One extra drop should generate one splash.
        for _ in range(210):s.advance(1/60)
        assert s.gy-s.anchor()[1]>s.want+7
        s.release((0,110))
        until(s,lambda:s.sea_landing)
        assert s.hero.vy<0 and s.hero.mode=='air'
        for _ in range(10):s.advance(1/60)
        paint(s)
        until(s,lambda:s.hero.mode=='rope' and not s.sea_landing)
        race(s,(guests[4],guests[8]) if guests else ())
        for kind in JINBE_EFFECTS:
            scene=start(s,kind)
            assert isinstance(scene,JinbeScene),kind
            found=(scene.usopp,scene.nami,scene.zoro,scene.sanji,
                   scene.luffy,scene.chopper,scene.robin,scene.franky,scene.brook)
            assert found==(guests or (None,)*9)
            for at in (-1.,0.,.52,1.05,1.59,2.25,2.96,3.79):
                until(s,lambda:s.clock>=scene.time+at)
                assert s.hero.mode=='show' and scene.bounds().contains(s.hero.x,s.hero.y),kind
                assert not s.hero.hidden and not scene.remote,kind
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
            scene=start(s,'deepdive')
            until(s,lambda:s.clock>=scene.time+1.83)
            assert trip.guest and trip.guest.isVisible() and trip.guest.scr==other
            assert trip.guest.testAttribute(Qt.WA_TransparentForMouseEvents)
            assert other.availableGeometry().contains(trip.guest.geometry())
            side=1 if other.geometry().center().x()>home.geometry().center().x() else -1
            assert trip.guest.side==scene.side==side
            assert scene.remote and s.hero.hidden and s.hero.x*side>scene.x*side
            guest=trip.guest.grab().toImage().convertToFormat(QImage.Format_ARGB32)
            assert any(bytes(guest.constBits())[3::4])
            # Mid-jump disconnect. Surface on the current screen immediately.
            other_window=s.h.windows.pop('other')
            s.advance(1/60)
            assert not s.hero.hidden and not scene.remote and not trip.guest
            assert 0<=s.hero.x<s.width()
            paint(s)
            s.h.windows['other']=other_window
            s.advance(1/60)
            assert s.hero.hidden and scene.remote and trip.guest
            until(s,lambda:s.clock>=scene.time+4.04)
            assert not s.hero.hidden and not trip.guest and s.hero.x==scene.x
            until(s,lambda:not s.performing)
            assert s.hero.mode=='rope' and s.rope and not trip.guest and not s.clip_effect
            # Grab him as he jumps into the pool, before he goes underwater.
            scene=start(s,'deepdive')
            until(s,lambda:s.clock>=scene.time-.17)
            assert trip.guest and not s.hero.hidden
            point=QPointF(s.hero.x,s.hero.y)
            mouse=SimpleNamespace(button=lambda:Qt.LeftButton,position=lambda:point)
            s.mousePressEvent(mouse)
            s.advance(1/60)
            assert s.grab is s.hero and not s.clip_effect and not trip.guest
            s.mouseReleaseEvent(mouse)
            until(s,lambda:s.hero.mode=='rope')
            assert s.rope and not s.grab and not s.hero.hidden
        finally:
            w.close()


def reactions(actor):
    w=Preview(actor,check=True)
    h=w.hub
    other=next(screen for screen in QApplication.screens() if screen!=w.scr)
    h.windows={1:w,2:SimpleNamespace(scr=other,isVisible=lambda:True)}
    pointer=w.scr
    h.app=SimpleNamespace(screenAt=lambda pos:pointer)
    h.battery=SimpleNamespace(percent=80,power_plugged=False)
    h.timer=SimpleNamespace(until=0,label='Focus')
    h.o.update(character=actor.id,sceneFrequency='Manual only',power=True,media=True,
               motion=True,react=True,guests=False,chill='Automatic')
    h.packs.cast={actor.id:actor}
    h.studio=SimpleNamespace(song=lambda:{'playing':False})
    h.idle=0
    h.quiet=h.full=False
    h.calm=lambda:h.full or h.o['chill']=='Always' or (h.timer.until and h.timer.label!='Break')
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

        h.battery.power_plugged=True
        s.pending_trick='wave'
        cast.sync()
        assert s.pending_trick=='wave' and not s.performing
        s.pending_trick=None
        trigger('hightide')
        pointer=other
        cast.sync()
        s.clock+=.8
        cast.sync()
        assert not s.performing
        s.clock+=.63
        trigger('deepdive')
        pointer=w.scr
        h.timer.until=1
        h.timer.label='Break'
        cast.sync()
        assert not s.performing
        h.timer.label='Focus'
        trigger('stillwater')
        h.timer.until=0
        s.clock+=45
        for name,value in (('quiet',True),('idle',181),('full',True),('pet_on',lambda:False)):
            old=getattr(h,name)
            cast.sync()
            setattr(h,name,value)
            h.timer.until=1
            cast.sync()
            setattr(h,name,old)
            cast.sync()
            assert not s.performing and not s.sprite_cues.pending
            h.timer.until=0
        for option,value in (('power',False),('motion',False),('react',False),('chill','Always')):
            old=h.o[option]
            h.battery.power_plugged=False
            cast.sync()
            h.o[option]=value
            h.battery.power_plugged=True
            cast.sync()
            h.o[option]=old
            cast.sync()
            assert not s.performing and not s.sprite_cues.pending
    finally:
        cast.stop()
        w.close()


if __name__=='__main__':
    assert len(JINBE_EFFECTS)==25 and all(EFFECTS.count(k)==1 for k in JINBE_EFFECTS)
    random.seed(731)
    with TemporaryDirectory(dir='.') as temp:
        root=Path(temp)
        screens=[dict(name='Home',x=0,y=0,width=1280,height=800),
                 dict(name='Visit',x=-1920,y=-140,width=1920,height=1080)]
        cfg=root/'screens.json'
        cfg.write_text(json.dumps({'screens':screens}))
        app=QApplication(['Drift','-platform','offscreen:configfile='+cfg.resolve().relative_to(Path.cwd().resolve()).as_posix()])
        actor=fixture(root,lead='Helmsman',effects=JINBE_EFFECTS,
                      guests={'Chopper':('monster','guardpoint'),'Robin':('seis','demonio'),
                              'Franky':('superpose','strongright'),'Brook':('soulking','ghostvisit')})
        guests=actor.guest_actors
        assert len(guests)==9 and actor.guest_actor.name=='Luffy'
        check(actor,())
        check(actor,guests)
        crossing(actor)
        reactions(actor)
    print('Helmsman routines passed solo and with nine guests, both dive directions and desktop reactions passed.')
