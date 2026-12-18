"""Run every downloadable crew action in Drift's desktop stage, without the standalone player."""
import json
import os
from pathlib import Path
import random
import sys
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
import character_library
from film import Film, finish, app, real_sleep
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from sprite_adventures import crew_member
from rope_race import crew


ROUTINES=dict(luffy=12,zoro=12,sanji=18,nami=19,usopp=20,chopper=20,robin=20,franky=25,brook=25,jinbe=25)
ROOT=Path('characters')


def local_fetch(url, limit):
    prefix=character_library.address(character_library.updates.channel()[1])
    assert url.startswith(prefix),url
    data=(ROOT/url[len(prefix):]).read_bytes()
    assert len(data)<=limit
    return data


def wait_for_downloads(packs):
    for _ in range(12000):
        if not packs.library_job and not packs.queue:return
        app.processEvents()
        real_sleep(.01)
    raise AssertionError((packs.library_status,packs.queue))


def play(stage, action, guests):
    assert stage.request_trick(action), (stage.c.name,action)
    captured=False
    visitors=0
    for _ in range(1800):
        stage.advance(1/60)
        visitors=max(visitors,len(stage.visitors))
        effect=stage.clip_effect
        if effect and not captured and stage.clock>=effect.time:
            for key in ROUTINES:
                attr=('guest' if key=='luffy' and stage.c.id=='zoro' else
                      'navigator' if key=='nami' and stage.c.id=='sanji' else key)
                actor=getattr(effect,attr,None)
                if actor is not None:
                    assert actor is stage.h.packs.cast[key],(action,attr)
                    guests.add(key)
            picture=QImage(stage.size(),QImage.Format_ARGB32_Premultiplied)
            picture.fill(Qt.transparent)
            with QPainter(picture) as p:stage.paint(p)
            assert any(bytes(picture.constBits())[3::4]),action
            captured=True
        if not stage.performing:break
    assert not stage.performing and not stage.clip_effect and not stage.hero.hidden,action
    assert stage.hero.mode=='rope' and stage.rope and not stage.visitors,action
    if action in stage.c.clips and 'effect' in stage.c.clips[action]:assert captured,action
    return visitors


def run(h):
    packs=h.packs
    def cards():
        return {e['id']:e for e in packs.entries() if e['collection']=='One Piece'}
    assert cards().keys()==ROUTINES.keys()
    assert all(e['state']=='download' for e in cards().values())
    # Start with just one real download. The all-crew ship also works solo.
    packs.use('jinbe')
    wait_for_downloads(packs)
    assert h.o['character']=='jinbe',packs.library_status
    stage=h.cast.stage
    stage.timer.stop()
    guests=set()
    play(stage,'clip-fullsail',guests)
    assert not guests and not crew(stage)
    packs.install_characters(list(ROUTINES))
    wait_for_downloads(packs)
    assert all(e['state']=='ready' for e in cards().values()),packs.library_status
    assert json.loads(h.path.read_text())['character']=='jinbe'
    packs.load_cast()
    h.cast.sync()
    stage=h.cast.stage
    stage.timer.stop()
    # A previous manual import should never shadow a downloaded crew member.
    fake=type('Duplicate',(),dict(parts=packs.cast['luffy'].parts,clips=packs.cast['luffy'].clips))()
    with patch.object(packs,'cast',{'import-duplicate':fake,**packs.cast}):
        assert crew_member(stage,'luffy') is packs.cast['luffy']
        assert crew(stage)==(packs.cast['luffy'],packs.cast['brook'])
    for key,count in ROUTINES.items():
        packs.use(key)
        stage=h.cast.stage
        stage.timer.stop()
        actor=stage.c
        assert actor.id==key and len(actor.clips)==count and actor.parts and actor.body=='sprite'
        assert actor.parts.extra['head']['dedicated']==1 and cards()[key]['in_use']
        guests=set()
        for action in actor.clips:play(stage,action,guests)
        expected=set(list(ROUTINES)[:list(ROUTINES).index(key)])
        if key=='sanji':expected.add('nami')
        assert guests==expected,(key,guests,expected)
        play(stage,'climb',guests)
        assert play(stage,'cast_visit',guests)==1
        assert play(stage,'cast_ensemble',guests)==5
        print(f'{actor.name}: {count} actions, {len(guests)} guest matches, climb, visit and group passed.')
    packs.remove_download('luffy')
    h.cast.sync()
    assert cards()['luffy']['state']=='download'
    assert crew_member(h.cast.stage,'luffy') is None
    guests=set()
    play(h.cast.stage,'clip-fullsail',guests)
    assert len(guests)==8 and 'luffy' not in guests


if __name__=='__main__':
    random.seed(190)
    film=Film(season='Off',themeSync=False,updates='Off',claude=False)
    try:
        with patch.object(character_library.updates,'fetch',local_fetch):
            run(film.h)
    finally:
        film.h.pool.shutdown(wait=True)
        film.close()
    print('All 196 timed actions, partial downloads, reload and removal passed.')
    finish()
