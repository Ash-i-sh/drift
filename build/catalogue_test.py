"""Verify the character catalogue: pixel originals built in, looks, migration from 1.3.0, downloads and removal."""
import io
import json
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

sys.path[:0]=['app','build']
import bundle
import character_library
import packs
import report
from PySide6.QtTest import QTest
from film import Film, finish

source=Path('characters').resolve()
rows=character_library.catalog((source/'catalogue.json').read_bytes())
starters=json.loads(Path('build/starter-characters.json').read_bytes())

# The app ships the originals as pixel art, with the catalogue and its pictures.
names={name for name,_ in bundle.code()}
assert not any(name.startswith(f'characters/{key}/parts/') for key in starters for name in names)
assert all(f'characters/{key}/character.json' in names for key in starters)
assert {f'characters/{shot["file"]}' for row in rows.values() for shot in row['previews'].values()}<=names
assert 'characters/catalogue.json' in names


def app_folder(root):
    """A copy of the app's characters folder as the bundle builds it."""
    root.mkdir()
    for key in starters:
        shutil.copytree(source/key,root/key,ignore=shutil.ignore_patterns('parts'))
    shutil.copy2(source/'catalogue.json',root/'catalogue.json')
    shutil.copytree(source/'library'/'previews',root/'library'/'previews')
    (root/'starter.json').write_text(json.dumps(starters),encoding='utf-8')
    return root


def old_pixel_pack(user,key='moko'):
    """The pixel alternate a 1.3.0 user may have downloaded."""
    data=subprocess.run(['git','show',f'1c60015:characters/library/{key}-pixel-1-c96cd1b8b052.zip'],capture_output=True,check=True).stdout
    with zipfile.ZipFile(io.BytesIO(data)) as archive:archive.extractall(user/f'{key}-pixel')


with tempfile.TemporaryDirectory() as tmp:
    packs.CAST=app_folder(Path(tmp)/'app')
    film=Film(season='Off',themeSync=False,updates='Off',claude=False)
    h=film.h
    user=h.packs.actors
    assert set(h.packs.cast)==set(starters),sorted(set(h.packs.cast)^set(starters))
    assert all(h.packs.cast[key].parts is None for key in starters)

    # Existing app data can contain optional 1.3 packs and alternate pixel downloads.
    for key in ('nyx','hare-pixel','darth-vader'):
        path=user/key
        path.mkdir(parents=True)
        old=json.loads((source/'moko/character.json').read_bytes())
        old['id']=key
        (path/'character.json').write_text(json.dumps(old),encoding='utf-8')
        h.o['character']=key
        h.packs.load_cast()
        assert key not in h.packs.cast and (path/'character.json').is_file()
        assert h.o['character']=='moko'

    # Whoever left Drift later is hidden too, also when an older catalogue still offers them. The choice is mended once, on the disk as well.
    def saves(run):
        count=[0];save=h.save
        def counted():count[0]+=1;return save()
        h.save=counted
        try:run()
        finally:h.save=save
        return count[0]
    left=('marty-mcfly','princess-leia','r2-d2','dwight-schrute','jim-halpert','michael-scott','pam-beesly','jesse-pinkman','saul-goodman','walter-white',
          'chandler-bing','joey-tribbiani','monica-geller','phoebe-buffay','rachel-green','ross-geller')
    older=subprocess.run(['git','show','22bd070:characters/catalogue.json'],capture_output=True,check=True).stdout   # Drift 1.6.2
    assert set(left)<={row['id'] for row in json.loads(older)['characters']} and not set(left)&set(character_library.catalog(older))
    saved_fetch=character_library.updates.fetch;asked=[]
    def olden(url,limit):asked.append(url.rsplit('/characters/',1)[1]);return older
    character_library.updates.fetch=olden
    # The short scenes left with their casts. What was saved about them does nothing, whatever it says.
    scenes=('breakfast','coffeehouse-reunion','blue-candy','staff-meeting','All visits','Match the theme','Alternate both','Crossovers only')
    wrong=[];caught=report.caught
    def noted(ex,where='',trace=True):wrong.append((where,ex));return caught(ex,where,trace)
    report.caught=noted
    for n,key in enumerate(left):
        path=user/key
        path.mkdir(parents=True)
        old=json.loads((source/'moko/character.json').read_bytes())
        old['id']=key;old['version']=1
        (path/'character.json').write_text(json.dumps(old),encoding='utf-8')
        h.o.update(character=key,scenePack=scenes[n%len(scenes)],sceneFrequency='Every 5 minutes',sceneDisplay='screen:gone',
                   looks={key:'real'},battleFoes={key:True},lastCharacter=key)
        assert saves(h.packs.load_cast)==1,key
        assert key not in h.packs.cast and (path/'character.json').is_file()
        assert h.o['character']==json.loads(h.path.read_text())['character']=='moko'
        assert saves(h.packs.load_cast)==0,'the choice was mended before'
        h.packs.refresh_library()
        for _ in range(3000):
            if not h.packs.library_job and not h.packs.queue:break
            QTest.qWait(20)
        assert asked==['catalogue.json']*(n+1) and not h.packs.wanted,asked
        assert not set(left)&{x['id'] for x in h.packs.entries()}
        # Settings that could be read only later bring such a choice as well.
        h.path.write_text(json.dumps({**h.o,'character':key}))
        h.known=False;h.start=json.loads(json.dumps(h.o))
        assert h.save() and h.o['character']==json.loads(h.path.read_text())['character']=='moko'
        h.start=None
        for _ in range(3):h.cast.sync()
        assert not wrong,wrong
    # Choices that exist stay as they are.
    for key in starters:
        h.o['character']=key
        assert saves(h.packs.load_cast)==0 and h.o['character']==key,key
    report.caught=caught
    for key in ('scenePack','sceneFrequency','sceneDisplay'):h.o.pop(key)
    h.o.update(character='moko',lastCharacter='',looks={},battleFoes={})
    character_library.updates.fetch=saved_fetch;h.packs.library=character_library.catalog((source/'catalogue.json').read_bytes())

    # Someone who used Moko (Pixel) in 1.3.0 ends up on Moko with the Pixel look.
    old_pixel_pack(user)
    h.packs.load_cast()
    assert 'moko-pixel' in h.packs.cast
    h.o['character']='moko-pixel'
    h.packs.migrate_pixel_variants()
    assert h.o['character']=='moko' and h.o['looks'].get('moko')=='pixel'
    assert not (user/'moko-pixel').exists() and 'moko-pixel' not in h.packs.cast

    # One entry per character, downloads in a queue, the last pick wins.
    prefix=character_library.address('Vijay-Janarthanan/drift')
    requests=[]
    def local(url,limit):
        name=url.removeprefix(prefix);requests.append(name)
        data=(source/name).read_bytes();assert len(data)<=limit;return data
    def offline(url,limit):raise OSError('offline')
    character_library.updates.fetch=local
    def wait_idle():
        for _ in range(3000):
            if not h.packs.library_job and not h.packs.queue:return
            QTest.qWait(20)
        raise AssertionError(('still busy',h.packs.library_status,h.packs.queue))
    def entry(key):return {x['id']:x for x in h.packs.entries()}[key]
    def install_old(key,version):
        manifest=json.loads((source/key/'character.json').read_text('utf-8'))
        manifest.pop('parts',None);manifest['version']=version
        (user/key).mkdir(parents=True);(user/key/'character.json').write_text(json.dumps(manifest),encoding='utf-8')
        h.packs.load_cast()
    e={x['id']:x for x in h.packs.entries()}
    assert set(e)==set(rows) and not any(key.endswith('-pixel') for key in e)
    assert e['moko']['looks']==('pixel','real') and e['moko']['have']==frozenset({'pixel'})
    assert e['moko']['look']=='pixel' and e['moko']['state']=='ready' and e['moko']['in_use']
    assert e['moko']['size']==rows['moko']['size'] and e['wisp']['collection']=='Drift originals'
    assert e['batman']['looks']==('real',) and e['batman']['state']=='download' and e['batman']['have']==frozenset()
    # An original with nothing downloaded shows its built-in pixel look, ready to use.
    assert e['echo']['look']=='pixel' and e['echo']['state']=='ready',e['echo']
    h.packs.use('moko','real')
    assert entry('moko')['state']=='working'
    h.packs.use('batman');h.packs.use('moko','real');wait_idle()
    assert h.o['character']=='moko' and h.packs.cast['moko'].parts is not None and 'moko' not in h.o['looks']
    assert requests.count(rows['batman']['file'])==1 and requests.count(rows['moko']['file'])==1,requests
    assert entry('moko')['have']==frozenset({'pixel','real'}) and entry('moko')['look']=='real'
    h.packs.use('moko','pixel')
    assert h.packs.cast['moko'].parts is None and h.o['looks']['moko']=='pixel' and entry('moko')['look']=='pixel'
    h.packs.use('moko','real')
    assert h.packs.cast['moko'].parts is not None and 'moko' not in h.o['looks']
    # Removing a download: an original keeps its pixel look, anyone else hands over to Moko.
    h.packs.remove_download('moko')
    assert h.o['character']=='moko' and h.packs.cast['moko'].parts is None and entry('moko')['have']==frozenset({'pixel'})
    h.packs.use('batman');wait_idle()
    assert h.o['character']=='batman' and entry('batman')['in_use'] and entry('batman')['state']=='ready'
    h.packs.remove_download('batman')
    assert h.o['character']=='moko' and 'batman' not in h.packs.cast and not (user/'batman').exists()
    assert entry('batman')['state']=='download'
    # An early download is replaced by the current version.
    install_old('thor',1)
    assert entry('thor')['state']=='update'
    assert h.packs.update_outdated()==['thor'];wait_idle()
    assert h.packs.cast['thor'].parts is not None and entry('thor')['state']=='ready'
    # A pick made while the catalogue check runs starts once the check is done.
    h.packs.refresh_library();assert h.packs.library_job=='character-catalog'
    h.packs.use('superman');wait_idle()
    assert h.o['character']=='superman' and entry('superman')['state']=='ready',h.packs.library_status
    # Offline: the old copy stays, the card goes back to download, nothing hangs.
    character_library.updates.fetch=offline
    install_old('spider-man-stark',2)
    h.packs.update_outdated();wait_idle()
    assert h.packs.cast['spider-man-stark'].version==2 and entry('spider-man-stark')['state']=='update'
    assert h.packs.library_status
    before=h.o['character']
    h.packs.use('iron-man');wait_idle()
    assert 'iron-man' not in h.packs.cast and entry('iron-man')['state']=='download' and h.o['character']==before
    # Start-up: with theme sync on, the catalogue is checked once and old downloads are replaced.
    character_library.updates.fetch=local;requests.clear()
    install_old('lupe',1)
    assert entry('lupe')['state']=='update' and entry('spider-man-stark')['state']=='update'
    h.packs.catalogue_checked=False;h.o['checkedAt']=h.updater.start+1  # no theme or app update check is due
    h.o['themeSync']=False;h.updater.tick(h.updater.start+1);wait_idle()
    assert requests==[],requests
    h.o['themeSync']=True;h.updater.tick(h.updater.start+1);wait_idle()
    for key in ('lupe','spider-man-stark'):
        assert h.packs.cast[key].parts is not None and requests.count(rows[key]['file'])==1,(key,requests)
    assert requests.count('catalogue.json')==1
    h.updater.tick(h.updater.start+2);wait_idle()
    assert requests.count('catalogue.json')==1
    # The 1.3.0 catalogue still on GitHub is refused; the bundled one stays, and the check can run again later.
    stale_catalogue=subprocess.run(['git','show','1c60015:characters/library.json'],capture_output=True,check=True).stdout
    def stale(url,limit):
        name=url.removeprefix(prefix);requests.append(name)
        return stale_catalogue if name=='catalogue.json' else (source/name).read_bytes()
    character_library.updates.fetch=stale
    h.packs.catalogue_checked=True;h.packs.refresh_library();wait_idle()
    assert not any(key.endswith('-pixel') for key in h.packs.library) and h.packs.library['moko']['look']=='real'
    assert 'Try again' not in h.packs.library_status and not h.packs.catalogue_checked,h.packs.library_status
    character_library.updates.fetch=local
    # Removing a download while no character hangs keeps the notch empty.
    h.change('pet',False);h.change('character','None')   # hidden, the way the settings do it
    h.packs.remove_download('thor')
    assert h.o['character']=='None'
    h.change('pet',True)
    # A Pixel pick made while Realistic downloads is the one that counts.
    h.packs.use('fern','real');h.packs.use('fern','pixel');wait_idle()
    assert h.o['character']=='fern' and h.packs.cast['fern'].parts is None and h.o['looks'].get('fern')=='pixel'
    # A card picked by hand goes ahead of background updates.
    for key in ('iron-man','batman','thanos'):install_old(key,1)
    h.packs.update_outdated()
    h.packs.use('doctor-strange');h.packs.use('scarlet-witch')
    assert h.packs.queue[:2]==['doctor-strange','scarlet-witch'],h.packs.queue
    wait_idle()
    assert h.o['character']=='scarlet-witch'
    # Someone on a realistic original in 1.3.0 gets that look back after the upgrade, once the catalogue is checked.
    h.o['version']='1.3.0';h.o['looks']={};h.change('character','moko')
    h.packs.restore=h.packs.upgrade_pick()
    assert h.packs.restore=='moko' and h.packs.cast['moko'].parts is None
    h.packs.refresh_library();wait_idle()
    assert h.o['character']=='moko' and h.packs.cast['moko'].parts is not None,h.packs.library_status
    h.o['looks']={'moko':'pixel'};assert h.packs.upgrade_pick() is None
    h.o['version']='';h.o['looks']={};assert h.packs.upgrade_pick() is None
    film.close()
print('Pixel originals ship with the app, 1.3.0 pixel picks move to the Pixel look, downloads queue, looks switch and removal falls back.')
finish()
