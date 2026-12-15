"""Verify the catalog tabs and download a pixel alternate through Companion settings."""
import json
import os
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path[:0]=['app','build']
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont,QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QTabBar
import character_library
import packs
from controls import Choice,Press
from film import Film,app,finish

studio=Path('characters').resolve()
download_set=character_library.catalog((studio/'library.json').read_bytes())
starter=json.loads(Path('build/starter-characters.json').read_bytes())
pixel={key for key,row in download_set.items() if row['collection']=='Pixel originals'}
assert len(starter)==16 and pixel=={key+'-pixel' for key in starter}
assert len(download_set)==56
calls=[]

for name in ('segoeui.ttf','seguisb.ttf','segoeuib.ttf'):
    QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+name)
app.setFont(QFont('Segoe UI',10))

with TemporaryDirectory() as temp:
    root=Path(temp)
    for name in starter:
        shutil.copytree(studio/name,root/name)
    shutil.copyfile(studio/'library.json',root/'library.json')
    shutil.copyfile('build/starter-characters.json',root/'starter.json')
    packs.CAST=root
    f=Film(season='Off',themeSync=False,updates='Off',claude=False)
    h=f.h
    assert set(h.packs.cast)==set(starter) and h.packs.cast['moko'].parts
    raw=character_library.address('Vijay-Janarthanan/drift')
    def fetch(url,limit):
        assert url.startswith(raw)
        name=url[len(raw):]
        calls.append(name)
        data=(studio/name).read_bytes()
        assert len(data)<=limit
        return data
    character_library.updates.fetch=fetch
    h.settings('Companion')
    pref=h.pref
    tabs=next(x for x in pref.findChildren(QTabBar) if x.accessibleName()=='Download collections')
    selector=next(x for x in pref.findChildren(Choice) if x.accessibleName()=='Downloadable character')
    character=next(x for x in pref.findChildren(Choice) if x.accessibleName()=='Character')
    download=next(x for x in pref.findChildren(Press) if x.text=='Download')
    assert 'moko' not in dict(selector.choices)
    names={tabs.tabData(i):i for i in range(tabs.count())}
    assert names['Pixel originals']==1 and 'The Office' in names and 'Friends' in names
    tabs.setCurrentIndex(names['Pixel originals'])
    assert {name for name,_ in selector.choices if name}==pixel
    selector.setCurrentIndex(next(i for i,(key,_) in enumerate(selector.choices) if key=='moko-pixel'))
    assert download.isEnabled()
    scroll=pref.stack.currentWidget()
    scroll.ensureWidgetVisible(download,ymargin=148)
    QTest.qWait(30)
    if screenshot:=os.environ.get('DRIFT_LIBRARY_SCREENSHOT'):
        assert pref.grab().save(screenshot)
    QTest.mouseClick(download,Qt.LeftButton)
    for i in range(800):
        if not h.packs.library_job:
            break
        QTest.qWait(10)
    assert not h.packs.library_job and calls==[download_set['moko-pixel']['file']],calls
    assert h.packs.cast['moko'].parts
    assert h.packs.cast['moko-pixel'].parts is None
    assert h.packs.cast['moko-pixel'].body==h.packs.cast['moko'].body
    assert h.packs.cast['moko-pixel'].tricks==h.packs.cast['moko'].tricks
    assert 'moko-pixel' not in dict(selector.choices)
    character.setCurrentIndex(next(i for i,(key,_) in enumerate(character.choices) if key=='moko-pixel'))
    assert character.currentText()=='Moko (Pixel)'
    assert h.o['character']=='moko-pixel' and h.cast.stage and h.cast.stage.c.id=='moko-pixel'
    tabs.setCurrentIndex(names['The Office'])
    assert {key for key,_ in selector.choices if key}=={key for key,row in download_set.items()
                                                      if row['collection']=='The Office'}
    f.close()
print('16 rendered originals, 16 pixel alternates, six franchise tabs, and the individual pixel download passed.',flush=True)
finish()
