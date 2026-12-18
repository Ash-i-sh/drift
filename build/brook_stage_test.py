"""Verify the musician's crew, single-soul crossing and desktop event gates."""
import json
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
from cast import Cast
from cyborg_stage_test import paint
from doctor_stage_test import fixture, race, start, until
from preview_player import Preview
from sprite_clips import BROOK_EFFECTS, EFFECTS
from sprite_crossing import Crossing


def check(actor,guests):
    from brook_stage import BrookScene
    actor.guest_actors=guests
    actor.guest_actor=guests[4] if guests else None
    w=Preview(actor,check=True)
    try:
        s=w.stage
        assert not s.sprite_cues
        s.next=float('inf')
        w.zoom(2 if guests else 1)
        assert w.titles['climb']=='Crew rope race'
        race(s,(guests[4],guests[5]) if guests else ())
        for kind in BROOK_EFFECTS:
            scene=start(s,kind)
            assert isinstance(scene,BrookScene),kind
            found=(scene.usopp,scene.nami,scene.zoro,scene.sanji,
                   scene.luffy,scene.chopper,scene.robin,scene.franky)
            assert found==(guests or (None,)*8)
            for at in (-1.,0.,.52,1.05,1.59,2.25,2.96,3.79):
                until(s,lambda:s.clock>=scene.time+at)
                assert s.hero.mode=='show' and scene.bounds().contains(s.hero.x,s.hero.y),kind
                assert not s.hero.hidden and not scene.remote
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
            scene=start(s,'ghostvisit')
            until(s,lambda:s.clock>=scene.time+1.83)
            assert trip.guest and trip.guest.isVisible() and trip.guest.scr==other
            assert trip.guest.testAttribute(Qt.WA_TransparentForMouseEvents)
            assert other.availableGeometry().contains(trip.guest.geometry())
            side=1 if other.geometry().center().x()>home.geometry().center().x() else -1
            assert trip.guest.side==scene.side==side
            assert scene.remote and not s.hero.hidden and s.hero.x==scene.x
            with patch.object(scene,'ghost',wraps=scene.ghost) as ghost:
                paint(s)
                assert not ghost.called  # Brook himself remains on this screen.
                guest=trip.guest.grab().toImage().convertToFormat(QImage.Format_ARGB32)
                assert ghost.call_count==1 and any(bytes(guest.constBits())[3::4])
                # Hiding a destination mid-visit must immediately move the soul home.
                other_window=s.h.windows.pop('other')
                s.advance(1/60)
                assert not s.hero.hidden and not scene.remote and not trip.guest
                paint(s)
                assert ghost.call_count==2
                s.h.windows['other']=other_window
                s.advance(1/60)
                assert not s.hero.hidden and scene.remote and trip.guest
                until(s,lambda:s.clock>=scene.time+3.55)
                paint(s)
                assert ghost.call_count==3 and not s.hero.hidden
                until(s,lambda:s.clock>=scene.time+3.94)
                paint(s)
                assert ghost.call_count==3 and not trip.guest
            until(s,lambda:not s.performing)
            assert s.hero.mode=='rope' and s.rope and not trip.guest and not s.clip_effect
            # Interrupt the trip by pulling the unattended body.
            scene=start(s,'ghostvisit')
            until(s,lambda:s.clock>=scene.time+1.65)
            assert trip.guest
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
    h.windows={1:w}
    h.battery=SimpleNamespace(percent=80,power_plugged=False)
    h.timer=SimpleNamespace(until=0,label='Focus')
    h.o.update(character=actor.id,sceneFrequency='Manual only',power=True,media=True,
               motion=True,react=True,guests=False,chill='Automatic')
    h.packs.cast={actor.id:actor}
    track={'playing':False}
    h.studio=SimpleNamespace(song=lambda:track)
    h.idle=0
    h.quiet=h.full=False
    h.calm=lambda:h.full or h.o['chill']=='Always' or (h.timer.until and h.timer.label!='Break')
    h.pet_on=lambda:True
    cast=Cast(h)
    cast.place=lambda:w
    clock=SimpleNamespace(tm_hour=23,tm_min=59)
    try:
        with patch('cyborg_cues.localtime',return_value=clock):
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
            trigger('soulking')
            track['playing']=False
            cast.sync()
            track['playing']=True
            cast.sync()
            assert not s.performing  # rapid resume is coalesced
            h.battery.percent=15
            trigger('scatterbones')
            h.battery.power_plugged=True
            trigger('rebuild')
            s.pending_trick='wave'
            clock.tm_hour=clock.tm_min=0
            cast.sync()
            assert s.pending_trick=='wave' and not s.performing
            s.pending_trick=None
            trigger('midnightshow')
            h.timer.until=1
            h.timer.label='Break'
            cast.sync()
            assert not s.performing
            h.timer.label='Focus'
            trigger('serenade')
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
            for option,value in (('media',False),('motion',False),('react',False),('chill','Always')):
                old=h.o[option]
                track['playing']=False
                cast.sync()
                h.o[option]=value
                track['playing']=True
                cast.sync()
                h.o[option]=old
                cast.sync()
                assert not s.performing and not s.sprite_cues.pending
            h.o['power']=False
            h.battery.power_plugged=False
            cast.sync()
            assert not s.performing and not s.sprite_cues.pending
    finally:
        cast.stop()
        w.close()


if __name__=='__main__':
    assert len(BROOK_EFFECTS)==25 and all(EFFECTS.count(k)==1 for k in BROOK_EFFECTS)
    random.seed(731)
    with TemporaryDirectory(dir='.') as temp:
        root=Path(temp)
        screens=[dict(name='Home',x=0,y=0,width=1280,height=800),
                 dict(name='Visit',x=-1920,y=-140,width=1920,height=1080)]
        cfg=root/'screens.json'
        cfg.write_text(json.dumps({'screens':screens}))
        app=QApplication(['Drift','-platform','offscreen:configfile='+cfg.resolve().relative_to(Path.cwd().resolve()).as_posix()])
        actor=fixture(root,lead='Musician',effects=BROOK_EFFECTS,
                      guests={'Chopper':('monster','guardpoint'),'Robin':('seis','demonio'),
                              'Franky':('superpose','strongright')})
        guests=actor.guest_actors
        assert len(guests)==8 and actor.guest_actor.name=='Luffy'
        check(actor,())
        check(actor,guests)
        crossing(actor)
        reactions(actor)
    print('Musician routines passed solo and with eight guests, both spirit visits and desktop reactions passed.')
