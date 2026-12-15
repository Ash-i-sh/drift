"""Verify a slim install, on-demand retrieval and scenes with optional actors."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path[:0] = ['app','build']
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
import character_library
import packs
from controls import Choice, Press
from film import Film, finish


source=Path('characters').resolve()
catalog_path=source/'library.json'
from character_library import catalog
rows=catalog(catalog_path.read_bytes())
config=Path('build/starter-characters.json')
originals=set(json.loads(config.read_bytes())) if config.is_file() else set()
assert set(rows)=={p.parent.name for p in source.glob('*/character.json')} | {key+'-pixel' for key in originals}
assert all((source/row['file']).stat().st_size==row['size'] for row in rows.values())
with tempfile.TemporaryDirectory() as tmp:
    built=Path(tmp)/'characters'
    built.mkdir()
    for starter in ('moko','wisp'):
        shutil.copytree(source/starter,built/starter)
    shutil.copy2(catalog_path,built/'library.json')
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
        assert name=='library.json' or name in {row['file'] for row in rows.values()}
        requests.append(name)
        data=(source/name).read_bytes()
        assert len(data)<=limit
        return data
    character_library.updates.fetch=local_fetch
    hub.quiet=False
    hub.o.update(chill='Never', sceneFrequency='Manual only')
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
    select('Downloadable character','dwight-schrute')
    click('Download')
    assert requests==[rows['dwight-schrute']['file']]
    assert hub.packs.cast['dwight-schrute'].parts.can('head','idle','rope-01','walk-01')
    select('Character','dwight-schrute')
    assert hub.o['character']=='dwight-schrute'
    if hub.cast.stage:hub.cast.stage.timer.stop()
    select('Choose a scene to play','staff-meeting')
    click('Download cast')
    for key in ('michael-scott','dwight-schrute','pam-beesly'):
        assert hub.packs.cast[key].parts is not None
    click('Play scene')
    assert hub.cast.scenes.window is not None
    click('Stop')
    assert hub.cast.scenes.window is None
    count=len(requests)
    click('Check GitHub')
    assert requests[count:]==['library.json']
    bad={**rows['dwight-schrute'],'digest':'0'*64}
    try:
        character_library.install('Vijay-Janarthanan/drift',bad,hub.packs.actors)
    except ValueError:
        assert (hub.packs.actors/'dwight-schrute/parts/parts.json').is_file()
    else:
        raise AssertionError('Corrupted pack was accepted')
    film.close()
print('Slim install downloaded only selected characters, loaded rendered parts, and played the optional scene.')
finish()
