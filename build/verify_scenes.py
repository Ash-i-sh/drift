"""Exercise pack scenes, crossovers, and display scheduling."""
from pathlib import Path
import sys
sys.path[:0]=['app','build']

from film import Film, finish, QPainter, QImage, QColor
from cast_scenes import SCENES, FREQUENCIES, SCENE_POOL_ALL, SCENE_POOL_PACKS, SCENE_POOL_CROSSOVERS, SCENE_POOL_CLASSIC
from controls import Choice, Press
from PySide6.QtCore import Qt

f=Film(size=(850,520),updates='Off',themeSync=False,claude=False)
h=f.h
director=h.cast.scenes
h.quiet=False
h.idle=0
h.o.update(chill='Never',sceneFrequency='Manual only',sceneDialogue=True)
views=list(h.windows.values())
assert views
for island in views:
    island.show()
    island.o['positions']={}
target=views[-1]
h.o['sceneDisplay']='screen:'+target.name

for key,script in SCENES.items():
    assert not director.start(key)
    scene=director.window
    assert scene.i is target
    assert scene.windowFlags() & Qt.WindowTransparentForInput
    spoke=set()
    during_pass=False
    for tick in range(2700):
        scene.advance(1/60)
        if scene.bubble:
            spoke.add(scene.bubble.actor.c.id)
            area=scene.bubble.box()
            assert area.left()>0 and area.right()<scene.width()
            assert area.bottom()<scene.height()
        if not during_pass and scene.beat_index<len(script.beats) and scene.beat_index>=0:
            beat=script.beats[scene.beat_index]
            during_pass=beat.receiver and scene.item and scene.clock-scene.beat_started>1.45
        if scene.done:break
    assert spoke==set(script.actors), (key,spoke)
    assert scene.done and scene.beat_index>=len(script.beats)-1, (key,tick)
    assert bool(during_pass)==any(b.receiver for b in script.beats), (key,'prop handoff')
    director.sync()
    assert director.window is None
    print(key,'all speakers, finished',round(scene.clock,1),'handoff',bool(during_pass))

for pool, expected in (
    (SCENE_POOL_ALL,set(SCENES)),
    (SCENE_POOL_PACKS,{k for k,s in SCENES.items() if not s.crossover}),
    (SCENE_POOL_CROSSOVERS,{k for k,s in SCENES.items() if s.crossover}),
    (SCENE_POOL_CLASSIC,{'blue-candy','breakfast'}),
):
    h.o['scenePack']=pool
    director.last=''
    visited=[]
    for count in range(len(expected)):
        director.last=director.choose()
        visited.append(director.last)
    assert set(visited)==expected,(pool,visited)
    assert director.choose()==visited[0]

h.o.update(scenePack='Match the theme',season='desert-night')
h.packs.refresh(True)
assert director.choose()=='blue-candy'
h.o['season']='coffeehouse'
h.packs.refresh(True)
assert director.choose()=='breakfast'
for key in ('desert-night','coffeehouse','rainy-rooftops'):
    pack=h.packs.all[key]
    assert pack.colors and pack.hang and pack.fall and pack.art
    h.o['season']=key
    h.packs.refresh(True)
    h.o['themeEffects']=False
    assert target.deco.fall is None and h.packs.now is pack
    h.o['themeEffects']=True
    assert target.deco.fall is pack.fall

h.o['sceneFrequency']='Every 5 minutes'
next_due=10+FREQUENCIES['Every 5 minutes']
director.sync(10)
assert director.next_at==next_due
director.sync(309.5)
assert director.window is None
h.quiet=True
director.sync(next_due)
assert director.window is None and director.next_at==next_due+30
h.quiet=False
h.o['sceneDisplay']='screen:disconnected-test'
director.sync(next_due+30)
assert director.window is None
h.o['sceneDisplay']='screen:'+target.name
director.sync(next_due+60)
assert director.window and director.window.i is target
target.hide()
director.sync(next_due+61)
assert director.window is None and director.target() is None
target.show()
director.stop()
h.o['sceneFrequency']='Manual only'
h.settings('Companion')
panel=h.pref
find=lambda k:next(c for c in panel.findChildren(Choice) if any(a==k for a,_ in c.choices))
freq=find('Manual only')
freq.setCurrentIndex(next(j for j,a in enumerate(freq.choices) if a[0]=='Every hour'))
assert h.o['sceneFrequency']=='Every hour'
play=next(b for b in panel.findChildren(Press) if b.text=='Play scene')
play.clicked.emit()
assert director.window and director.window.script.title=='The candy test'
stop=next(b for b in panel.findChildren(Press) if b.text=='Stop')
stop.clicked.emit()
assert director.window is None
manual=next(c for c in panel.findChildren(Choice) if c.accessibleName()=='Choose a scene to play')
manual.setCurrentIndex(next(j for j,a in enumerate(manual.choices) if a[0]=='parking-citation'))
play.clicked.emit()
assert director.window and director.window.script.title=='Visitor parking'
stop.clicked.emit()
assert director.window is None
print('Settings, interrupted visits, theme choices and display routing passed on',len(views),'displays.')
f.close()
finish()
