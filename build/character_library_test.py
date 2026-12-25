"""Verify a slim install, on-demand retrieval and scenes with optional actors."""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path[:0] = ['app','build']
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
import character_library
import packs
import stories
from controls import Choice, Press
from catalogue import CharacterCard
from crew_library import crew_rows
from cast import Character
from film import Film, finish, trick, listed


source=Path('characters').resolve()
catalog_path=source/'catalogue.json'
from character_library import catalog
rows=catalog(catalog_path.read_bytes())
config=Path('build/starter-characters.json')
originals=set(json.loads(config.read_bytes())) if config.is_file() else set()
crew=crew_rows(source)
crew_ids={row['id'] for row in crew}
assert len(crew_ids)==10 and crew==json.loads(catalog_path.read_bytes())['companions']
old_keys=originals|set(json.loads(Path('build/miniatures.json').read_bytes()))
assert not old_keys & crew_ids
assert set(rows)==old_keys|crew_ids
# Desktop releases before 1.6 read 'characters' only. Avoid offering them unsupported sprites.
old=json.loads(catalog_path.read_bytes())
del old['companions'],old['bodies']
assert set(catalog(json.dumps(old).encode()))==old_keys
with tempfile.TemporaryDirectory() as tmp:
    def read_asset(url,limit):
        archive=source/url.split('/characters/',1)[1]
        data=archive.read_bytes()
        assert len(data)<=limit
        return data
    saved_fetch=character_library.updates.fetch
    character_library.updates.fetch=read_asset
    try:
        clips=frames=0
        for key in sorted(crew_ids):
            row=rows[key]
            assert row['look']=='real' and set(row['previews'])=={'real'},key
            assert character_library.install('Vijay-Janarthanan/drift',row,Path(tmp))==key
            actor=Character(Path(tmp)/key)
            assert actor.id==key and actor.collection=='One Piece' and actor.body=='sprite',key
            assert actor.parts.motion['idle'] and actor.clips and actor.parts.can('head','head-shut'),key
            assert actor.role and actor.role!='Imported sprite',key
            clips+=len(actor.clips)
            frames+=sum(k.startswith('frame-') for k in actor.parts.box)
        assert (clips,frames)==(196,930),(clips,frames)
    finally:
        character_library.updates.fetch=saved_fetch
assert set(stories.PACKS)<=set(rows),sorted(set(stories.PACKS)-set(rows))
assert not any(key.endswith('-pixel') for key in rows)
assert all((source/row['file']).stat().st_size==row['size'] for row in rows.values())
for key in originals:
    assert rows[key]['look']=='real' and set(rows[key]['previews'])=={'pixel','real'},key
assert rows['batman']['look']=='real' and set(rows['batman']['previews'])=={'real'}
for row in rows.values():
    for shot in row['previews'].values():
        data=(source/shot['file']).read_bytes()
        assert len(data)==shot['size'] and hashlib.sha256(data).hexdigest()==shot['digest'],shot['file']
        assert QImage.fromData(data).width()>=200,shot['file']
broken=json.loads(catalog_path.read_bytes())
newer={r['id'] for r in broken['bodies']};plain=next(r for r in broken['characters'] if r['id'] not in newer)   # the others are read from their newer row
plain['previews']={'real':{'file':'../x.webp','size':1,'sha256':'0'*64}}
assert catalog(json.dumps(broken).encode())[plain['id']]['previews']=={}
# A catalogue from before the Characters page (no format) is refused rather than mixed in.
try:catalog(json.dumps({'characters':broken['characters']}).encode())
except ValueError:pass
else:raise AssertionError('accepted a 1.3.0 catalogue')
# Previews come from the app first, then the cache, then GitHub; any failure gives None.
with tempfile.TemporaryDirectory() as tmp:
    bundled,cache=Path(tmp)/'app',Path(tmp)/'cache'
    row=rows['batman'];shot=row['previews']['real'];data=(source/shot['file']).read_bytes()
    def never(url,limit):raise AssertionError('fetched although the picture ships with the app')
    def offline(url,limit):raise OSError('offline')
    def online(url,limit):return data
    character_library.updates.fetch=offline
    assert character_library.preview('Vijay-Janarthanan/drift',row,'real',bundled,cache) is None
    character_library.updates.fetch=online
    assert character_library.preview('Vijay-Janarthanan/drift',row,'real',bundled,cache)==data
    assert (cache/shot['file']).read_bytes()==data
    character_library.updates.fetch=never
    assert character_library.preview('Vijay-Janarthanan/drift',row,'real',bundled,cache)==data
    (bundled/shot['file']).parent.mkdir(parents=True);(bundled/shot['file']).write_bytes(data);shutil.rmtree(cache)
    assert character_library.preview('Vijay-Janarthanan/drift',row,'real',bundled,cache)==data
    (cache/shot['file']).parent.mkdir(parents=True);(cache/shot['file']).write_bytes(b'tampered');(bundled/shot['file']).unlink()
    character_library.updates.fetch=offline
    assert character_library.preview('Vijay-Janarthanan/drift',row,'real',bundled,cache) is None
    assert character_library.preview('Vijay-Janarthanan/drift',row,'pixel',bundled,cache) is None
    # The window's own lookups never wait on the network.
    character_library.updates.fetch=never
    assert character_library.preview('Vijay-Janarthanan/drift',row,'real',bundled,cache,online=False) is None
with tempfile.TemporaryDirectory() as tmp:
    built=Path(tmp)/'characters'
    built.mkdir()
    for starter in ('moko','wisp'):
        shutil.copytree(source/starter,built/starter)
    shutil.copy2(catalog_path,built/'catalogue.json')
    (built/'starter.json').write_text('["moko","wisp"]',encoding='utf-8')
    packs.CAST=built
    film=Film(season='Off',themeSync=False,updates='Off',claude=False)
    hub=film.h
    assert set(hub.packs.cast)=={'moko','wisp'}
    assert hub.packs.starters==['moko','wisp']
    prefix=character_library.address('Vijay-Janarthanan/drift')
    requests=[]
    def local_fetch(url,limit):
        assert url.startswith(prefix)
        name=url.removeprefix(prefix)
        assert name=='catalogue.json' or name in {row['file'] for row in rows.values()}
        requests.append(name)
        data=(source/name).read_bytes()
        assert len(data)<=limit
        return data
    character_library.updates.fetch=local_fetch
    hub.quiet=False
    hub.o['chill']='Never'
    hub.settings('Companion')
    panel=hub.pref

    def click(name):
        button=next(widget for widget in panel.findChildren(Press) if widget.text==name)
        panel.stack.currentWidget().ensureWidgetVisible(button)
        assert button.isEnabled(),name
        QTest.mouseClick(button,Qt.LeftButton)
        for _ in range(1200):
            if not hub.packs.library_job:break
            QTest.qWait(20)
        assert not hub.packs.library_job,(hub.packs.library_status,requests)

    def select(name,key):
        control=next(widget for widget in panel.findChildren(Choice) if widget.accessibleName()==name)
        control.setCurrentIndex(next(i for i,(value,_) in enumerate(control.choices) if value==key))

    assert requests==[]
    def wait():
        for _ in range(9000):   # unpacking takes long on a busy computer
            if not hub.packs.library_job and not hub.packs.queue:break
            QTest.qWait(20)
        assert not hub.packs.library_job,(hub.packs.library_status,requests)
    card=next(c for c in panel.findChildren(CharacterCard) if c.accessibleName()=='Batman')
    assert card.entry['state']=='download'
    card.chosen.emit('batman',card.entry['look']);wait()
    assert requests==[rows['batman']['file']]
    assert hub.packs.cast['batman'].parts.can('head','idle','hang','stride-a','stride-b','offer')
    assert hub.o['character']=='batman' and card.caption()=='In use'
    if hub.cast.stage:hub.cast.stage.timer.stop()
    # Others of the same collection can only be asked once they are here.
    assert not any(a.startswith('Invite') or a=='Gather the cast' for a in listed(panel)),list(listed(panel))
    hub.packs.install_characters(['iron-man','superman']);wait()
    for key in ('iron-man','batman','superman'):
        assert hub.packs.cast[key].parts is not None and requests.count(rows[key]['file'])==1,key
    assert hub.o['character']=='batman'
    stage=hub.cast.stage;stage.timer.stop()
    for name,guests in (('Invite '+hub.packs.cast[hub.packs.cast['batman'].partner].name,1),('Gather the cast',2)):
        trick(panel,name)
        for _ in range(2400):
            stage.advance(1/60)
            if len(stage.visitors)==guests:break
        assert len(stage.visitors)==guests,name
        for _ in range(2400):
            if not stage.performing:break
            stage.advance(1/60)
        assert not stage.performing and not stage.visitors,name
    # The first visit to the Characters page in a session checks GitHub once.
    count=len(requests)
    panel.nav.select(panel.catalogue_index);wait()
    panel.nav.select(0);panel.nav.select(panel.catalogue_index);wait()
    assert requests[count:]==['catalogue.json'],requests[count:]
    bad={**rows['batman'],'digest':'0'*64}
    try:
        character_library.install('Vijay-Janarthanan/drift',bad,hub.packs.actors)
    except ValueError:
        assert (hub.packs.actors/'batman/parts/parts.json').is_file()
    else:
        raise AssertionError('Corrupted pack was accepted')
    # Unpacking hundreds of pictures goes on while the notch draws without a pause. It once took a minute, because every small step waited for the drawing.
    import threading
    from PySide6.QtCore import QElapsedTimer   # the film's own clock stands still
    from PySide6.QtGui import QPainter,QColor,QRadialGradient
    paper=QImage(900,700,QImage.Format_ARGB32_Premultiplied);took=[];watch=QElapsedTimer();watch.start()
    def unpack(where):
        start=watch.elapsed();character_library.install('Vijay-Janarthanan/drift',rows['moko'],where);took.append((watch.elapsed()-start)/1000)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as spare:
        unpack(Path(spare)/'alone');worker=threading.Thread(target=unpack,args=(Path(spare)/'busy',),daemon=True);start=watch.elapsed();worker.start()
        while len(took)<2 and watch.elapsed()-start<40000:
            p=QPainter(paper);p.setRenderHint(QPainter.Antialiasing)
            for i in range(12):
                light=QRadialGradient(450,350,300);light.setColorAt(0,QColor(20*i,90,90,40));p.fillRect(paper.rect(),light);sum(range(200))
            p.end()
        assert len(took)==2 and took[1]<max(8.,10*took[0]),('unpacking starves while the notch draws',took)
        worker.join(5)
    film.close()
print('Slim install downloaded only selected characters, loaded rendered parts, and played a visit.')
finish()
