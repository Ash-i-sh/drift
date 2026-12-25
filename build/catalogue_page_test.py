"""Drive the Characters page: chips filter the grid, a card click downloads and uses, the look switch works."""
import json
import os
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path[:0]=['app','build']
from PySide6.QtCore import Qt,QPoint
from PySide6.QtGui import QFont,QFontDatabase,QFontMetricsF,QImage
from PySide6.QtTest import QTest
import catalogue
import character_library
import packs
from PySide6.QtWidgets import QWidget
from controls import Choice,Press,Switch
from film import Film,app,finish,trick,listed

source=Path('characters').resolve()
rows=character_library.catalog((source/'catalogue.json').read_bytes())
starters=json.loads(Path('build/starter-characters.json').read_bytes())
for name in ('segoeui.ttf','seguisb.ttf','segoeuib.ttf'):
    QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+name)
app.setFont(QFont('Segoe UI',10))

with TemporaryDirectory() as temp:
    root=Path(temp)/'app';root.mkdir()
    for key in starters:
        shutil.copytree(source/key,root/key,ignore=shutil.ignore_patterns('parts'))
    shutil.copy2(source/'catalogue.json',root/'catalogue.json')
    shutil.copytree(source/'library'/'previews',root/'library'/'previews')
    (root/'starter.json').write_text(json.dumps(starters),encoding='utf-8')
    packs.CAST=root
    prefix=character_library.address('Vijay-Janarthanan/drift')
    requests=[]
    def local(url,limit):
        name=url.removeprefix(prefix);requests.append(name)
        data=(source/name).read_bytes();assert len(data)<=limit;return data
    character_library.updates.fetch=local
    film=Film(season='Off',themeSync=False,updates='Off',claude=False)
    h=film.h
    def wait_idle():
        for _ in range(3000):
            if not h.packs.library_job and not h.packs.queue:return
            QTest.qWait(20)
        raise AssertionError(('still busy',h.packs.library_status,h.packs.queue))
    h.settings('Characters')
    pref=h.pref
    pref.resize(980,900)
    QTest.qWait(80)
    def click(widget,pos=None):
        """Scroll the widget into view first: test clicks land on whatever is under that spot in the window."""
        pref.stack.currentWidget().ensureWidgetVisible(widget,0,0);QTest.qWait(40)
        pos=pos or widget.rect().center()
        assert pref.childAt(widget.mapTo(pref,pos)) is widget,(widget.accessibleName(),pref.childAt(widget.mapTo(pref,pos)))
        QTest.mouseClick(widget,Qt.LeftButton,pos=pos);QTest.qWait(20)
    cards={card.accessibleName():card for card in pref.findChildren(catalogue.CharacterCard)}
    assert len(cards)==len(rows),sorted(set(row['name'] for row in rows.values())-set(cards))
    chips={chip.accessibleName():chip for chip in pref.findChildren(catalogue.Chip)}
    names=list(chips)
    assert names[:2]==['All','Drift originals'] and 'Superheroes' in chips,names
    assert 'catalogue.json' in requests
    # Messages sit above the grid, where a failed download can be seen.
    assert pref.catalogue_note.y()<pref.catalogue_flow.parentWidget().y()
    # Names fit their card; an original shows what its realistic look costs.
    for card in cards.values():
        assert QFontMetricsF(card.name_font()).horizontalAdvance(card.accessibleName())<=card.W-24,card.accessibleName()
    assert cards['Moko'].caption()==f"Realistic {rows['moko']['size']/1e6:.1f} MB",cards['Moko'].caption()

    # A chip filters the grid.
    click(chips['Superheroes'])
    shown=[card for card in cards.values() if card.isVisibleTo(pref)]
    assert shown and all(card.entry['collection']=='Superheroes' for card in shown),[c.accessibleName() for c in shown]
    assert {'Batman','Thor'}<={card.accessibleName() for card in shown}
    click(chips['All'])
    assert all(card.isVisibleTo(pref) for card in cards.values())

    if shot:=os.environ.get('DRIFT_CATALOGUE_SCREENSHOT'):
        pref.stack.currentWidget().verticalScrollBar().setValue(0)
        QTest.qWait(90)
        assert pref.grab().save(shot.replace('.png','-fresh.png'))
    # The crew can be installed in any order, with no manual ZIP import.
    click(chips['One Piece'])
    crew=[c for c in cards.values() if c.isVisibleTo(pref)]
    assert len(crew)==10 and all(c.picture and not c.picture.isNull() for c in crew)
    assert pref.crew_download.isVisible() and all(c.entry['state']=='download' for c in crew)
    click(cards['Jinbe'],QPoint(75,70))
    wait_idle()
    assert h.o['character']=='jinbe' and len(h.packs.cast['jinbe'].clips)==25
    click(pref.crew_download)
    wait_idle()
    assert all(c.entry['state']=='ready' for c in crew),h.packs.library_status
    assert h.o['character']=='jinbe' and not pref.crew_download.isVisible()
    assert all(requests.count(rows[c.entry['id']]['file'])==1 for c in crew)
    assert sum(len(h.packs.cast[c.entry['id']].clips) for c in crew)==196
    assert all(len(h.packs.cast[c.entry['id']].parts.raw.frames)<=12 for c in crew)
    pref.nav.select(next(i for i,(page,_) in enumerate(pref.nav.pages) if page=='Companion'))
    QTest.qWait(45)
    p=h.pref
    h.cast.stage.timer.stop()
    found=trick(p,next(clip['title'] for key,clip in h.packs.cast['jinbe'].clips.items() if key=='clip-fullsail'))
    assert any('Into the squall' in name for name in found) and 'Crew rope race' in found
    assert 'clip-fullsail' in (h.cast.stage.lasttrick,h.cast.stage.pending_trick)
    pref.nav.select(pref.catalogue_index)
    QTest.qWait(60)
    assert h.pref is pref
    cards['Brook'].remove()
    assert cards['Brook'].entry['state']=='download' and pref.crew_download.isVisible()
    assert h.o['character']=='jinbe'
    click(chips['All'])
    assert not pref.crew_download.isVisible()

    # Clicking a card that is not on the PC downloads it and makes it the companion.
    dancer=cards['Lupe the Sugar Skull']
    assert dancer.entry['state']=='download'
    click(dancer,QPoint(75,70))
    wait_idle()
    assert h.o['character']=='lupe',(h.o['character'],h.packs.library_status)
    assert dancer.entry['state']=='ready' and dancer.caption()=='In use'
    assert h.packs.cast['lupe'].parts.living and 'act-twirl' in h.packs.cast['lupe'].parts.motion   # Her body of one piece, not the older miniature.
    assert rows['lupe']['file'] in requests
    dancer.remove()
    batman=cards['Batman']
    assert batman.entry['state']=='download' and batman.caption().endswith('MB')
    click(batman,QPoint(75,70))
    wait_idle()
    assert h.o['character']=='batman',(h.o['character'],h.packs.library_status)
    assert batman.entry['state']=='ready' and batman.caption()=='In use'

    click(chips['Superheroes'])
    titan=cards['Thanos']
    assert titan.isVisibleTo(pref) and titan.entry['state']=='download'
    click(titan,QPoint(75,70))
    wait_idle()
    assert h.o['character']=='thanos' and titan.caption()=='In use'
    parts=h.packs.cast['thanos'].parts
    assert parts.can('idle','offer','react','snap') and parts.point('offer','carry')
    grip=parts.point('hang','grip')
    assert grip and all(parts.point(frame,'grip')==grip
                        for action in ('climb','greeting') for frame in parts.motion[action])
    monarch=cards['Doctor Doom']
    assert monarch.isVisibleTo(pref) and monarch.entry['state']=='download'
    click(monarch,QPoint(75,70))
    wait_idle()
    import doom
    assert h.o['character']==doom.ID and monarch.caption()=='In use'
    assert doom.ready(h.packs.cast[doom.ID])
    witch=cards['Scarlet Witch']
    assert witch.isVisibleTo(pref) and witch.entry['state']=='download'
    click(witch,QPoint(75,70))
    wait_idle()
    import scarlet
    assert h.o['character']==scarlet.ID and witch.caption()=='In use'
    assert scarlet.ready(h.packs.cast[scarlet.ID])
    sorcerer=cards['Doctor Strange']
    assert sorcerer.isVisibleTo(pref) and sorcerer.entry['state']=='download'
    click(sorcerer,QPoint(75,70))
    wait_idle()
    import strange
    assert h.o['character']==strange.ID and sorcerer.caption()=='In use'
    assert strange.ready(h.packs.cast[strange.ID])
    asgardian=cards['Thor']
    assert asgardian.isVisibleTo(pref) and asgardian.entry['state']=='download'
    click(asgardian,QPoint(75,70))
    wait_idle()
    import thor
    assert h.o['character']==thor.ID and asgardian.caption()=='In use'
    assert thor.ready(h.packs.cast[thor.ID])
    kryptonian=cards['Superman']
    assert kryptonian.isVisibleTo(pref) and kryptonian.entry['state']=='download'
    click(kryptonian,QPoint(75,70))
    wait_idle()
    import superman
    assert h.o['character']==superman.ID and kryptonian.caption()=='In use'
    assert superman.ready(h.packs.cast[superman.ID])
    spidey=cards['Spider-Man']
    assert spidey.isVisibleTo(pref) and spidey.entry['state']=='download'
    click(spidey,QPoint(75,70))
    wait_idle()
    assert h.o['character']=='spider-man-stark' and spidey.caption()=='In use'
    parts=h.packs.cast['spider-man-stark'].parts
    assert parts.can('head','head-shut','wall-a','wall-b','act','leap','react')
    assert parts.box['head']==parts.box['head-shut']
    grip=parts.point('hang','grip')
    assert grip and all(parts.point(frame,'grip')==grip
                        for action in ('climb','greeting','web-cast') for frame in parts.motion[action])
    assert parts.point('act','grip')==parts.point('act','carry') and parts.point('act','grip')
    assert parts.point('invert','ankle') and parts.point('web-cast','carry')
    assert all(parts.point(frame,'ankle')==parts.point('invert','ankle')
               for frame in parts.motion['invert-greeting'])
    assert parts.point('web-carry','carry')==parts.point('web-zip','carry')
    assert all(parts.point(frame,'grip') and parts.point(frame,'carry')
               for frame in ('web-snag','web-carry','web-zip','web-brace'))
    click(chips['All'])

    # An original switches to its realistic look, downloading it first.
    moko=cards['Moko']
    assert moko.entry['looks']==('pixel','real') and moko.entry['look']=='pixel',moko.entry
    click(moko,moko.segment('real').center().toPoint())
    wait_idle()
    assert h.o['character']=='moko' and h.packs.cast['moko'].parts is not None
    assert moko.entry['state']=='ready' and moko.entry['look']=='real' and moko.caption()=='In use'
    click(moko,moko.segment('pixel').center().toPoint())
    assert h.packs.cast['moko'].parts is None and moko.entry['look']=='pixel'

    # Removing the download from the card menu.
    assert 'Remove download' in moko.actions()
    moko.remove()
    assert not (h.packs.actors/'moko').exists() and cards['Moko'].entry['have']==frozenset({'pixel'})

    QTest.qWait(60)
    if shot:=os.environ.get('DRIFT_CATALOGUE_SCREENSHOT'):
        pref.stack.currentWidget().verticalScrollBar().setValue(0)
        QTest.qWait(30)
        assert pref.grab().save(shot)
        pref.stack.currentWidget().ensureWidgetVisible(cards['Moko'],0,40);QTest.qWait(30)
        assert pref.grab().save(shot.replace('.png','-originals.png'))

    # A broken picture still draws something.
    spare=catalogue.CharacterCard()
    spare.setEntry(dict(cards['Batman'].entry),QImage.fromData(b'not a picture'))
    image=spare.grab().toImage()
    assert image.pixelColor(75,75).alpha()>0 and not spare.failed
    spare.setEntry(dict(cards['Batman'].entry),None)
    spare.grab()
    assert not spare.failed and not any(card.failed for card in cards.values())

    # Companion points to the Characters page instead of its own pickers.
    h.settings('Companion')
    panel=h.pref
    assert not any(c.accessibleName() in ('Downloadable character','Character','Collection') for c in panel.findChildren(Choice))
    browse=next(b for b in panel.findChildren(Press) if b.text=='Change')
    browse.clicked.emit()
    assert panel.nav.at==next(j for j,(k,_) in enumerate(panel.nav.pages) if k=='Characters')
    # Hiding the character updates the cards at once.
    in_use=next(c for c in panel.findChildren(catalogue.CharacterCard) if c.entry['in_use'])
    next(row for row in panel.findChildren(QWidget) if getattr(row,'title',None) and row.title.text()=='Show companion').findChild(Switch).flip()
    assert h.o['character']=='None' and not in_use.entry['in_use']
    # No text points to the old Character library.
    assert 'Character library' not in Path('app/preferences.py').read_text('utf-8')
    film.close()
print('Characters page filters by collection, downloads on click, switches looks and removes downloads.')
finish()
