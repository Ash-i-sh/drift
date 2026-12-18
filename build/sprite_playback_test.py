"""Exercise imported actions using the real stage, clock, settings and pointer."""
import json
import math
import os
from pathlib import Path
import random
import sys

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from PySide6.QtCore import QPointF, Qt, QEvent
from PySide6.QtGui import QImage,QColor,QMouseEvent,QPainter
from PySide6.QtTest import QTest
from film import Film,Clock,finish
from cast import Stage
from controls import Choice,Press
from community_sprites import install
from kinds import sprite_frame

def imported(h):
    folder=h.path.parent/'Pilot'
    folder.mkdir()
    for index in (1,2,3,4,9):
        im=QImage(48,48,QImage.Format_RGBA8888)
        im.fill(QColor.fromHsv(index*31,210,230))
        assert im.save(str(folder/f'shime{index}.png'))
    (folder/'drift-actions.json').write_text(json.dumps(dict(
        version=1,anchors={'4':dict(foot=[24,48],grip=[19,3]),
                           '2':dict(foot=[24,48],carry=[6,13])},
        actions=[dict(id='signal',title='Signal flag',frames=[[1,94],[2,216],[3,90],[2,60],[1,90]]),
                 dict(id='leap',title='Leap',frames=[[2,180],[9,300],[1,240]])])),encoding='utf8')
    actors=install(folder,h.packs.actors)
    h.packs.library_result('character-import',actors,None)
    key,=actors
    return key

def advance(stage,dt):
    Clock.at+=dt
    stage.advance(dt)

def until(s,test,dt=1/60):
    for _ in range(round(16/dt)):
        advance(s,dt)
        if test():return
    raise AssertionError((s.clock,s.hero.mode,s.hero.clip_frame,s.performing))

def check(f,actor,hz,face):
    s=Stage(f.h,f.i,actor)
    s.setGeometry(0,0,1000,720)
    s.anchor=lambda:(500.,37.)
    s.left,s.right,s.floor=0,1000,718
    s.gx,s.gy=s.anchor()
    s.join()
    s.next=float('inf')
    s.begin(iter([1000]))
    b=s.hero
    b.face=face
    dt=1/hz
    for _ in range(hz*2):advance(s,dt)
    assert b.art_point('grip')==(2.5,-12.5)
    tip=b.picture_transform().map(QPointF(*b.art_point('grip')))
    assert math.dist((tip.x(),tip.y()),(s.gx,s.gy))<1e-5
    assert not s.perform('clip-unknown')
    assert s.perform('clip-signal')
    until(s,lambda:b.clip_frame,dt)
    began=s.clock
    seq=[]
    while b.clip_frame:
        elapsed=s.clock-began
        want=next(n for n,t in [(1,.094),(2,.31),(3,.4),(2,.46),(1,.55)] if elapsed<t-1e-7)
        assert sprite_frame(b)==f'frame-{want:02}',(hz,elapsed,want,b.clip_frame)
        if not seq or want!=seq[-1]:seq.append(want)
        if want==2:
            assert b.art_point('carry')==(9,-7.5)
            assert math.isclose(b.hand()[0]-b.x,9*b.u*face,abs_tol=.001)
        foot=b.picture_transform().map(QPointF(0,b.foot))
        assert abs(foot.y()-s.floor)<.001,(hz,foot.y())
        advance(s,dt)
    assert seq==[1,2,3,2,1] and .55-1e-6<=s.clock-began<.55+dt+1e-6
    until(s,lambda:not s.performing,dt)
    assert b.mode=='rope' and not b.clip_frame
    assert s.perform('clip-leap')
    until(s,lambda:b.clip_frame,dt)
    for event in (QEvent.MouseButtonPress,QEvent.MouseButtonRelease):
        down=event==QEvent.MouseButtonPress
        pt=QPointF(b.x,b.y)
        f.h.app.sendEvent(s,QMouseEvent(event,pt,pt,Qt.LeftButton,Qt.LeftButton if down else Qt.NoButton,Qt.NoModifier))
        assert not b.clip_frame and not s.performing
        if down:assert s.grab is b
    until(s,lambda:b.mode=='rope',dt)
    s.deleteLater()
    print('Anchors, timing, interruption and return passed',hz,face)

def scenes(f,actor):
    """A press interrupts a live aerial action at the cursor, then gravity takes over."""
    s=Stage(f.h,f.i,actor)
    s.setGeometry(0,0,1000,720)
    s.anchor=lambda:(500.,37.)
    s.left,s.right,s.floor=0,1000,718
    s.gx,s.gy=s.anchor()
    s.join()
    s.next=float('inf')
    s.begin(iter([1000]))
    b=s.hero
    for _ in range(120):advance(s,1/60)
    before=actor.clips['clip-leap']
    try:
        from sprite_clips import SWORD_EFFECTS
        for effect in (*SWORD_EFFECTS,'balloon','barrage','resolve','angler','gust','treasure','rocket'):
            actor.clips['clip-leap']=dict(title='Practice',effect=effect,cue=2,
                frames=['frame-02']*5,ms=[1450,1450,1200,1200,1200])
            assert s.perform('clip-leap')
            until(s,lambda:s.clip_effect)
            scene=s.clip_effect
            assert scene.kind==effect
            for t in (-1.16,.04,.71):
                until(s,lambda:s.clock-scene.time>=t)
                assert b.mode=='show'
                image=QImage(1000,720,QImage.Format_ARGB32_Premultiplied)
                image.fill(Qt.transparent)
                with QPainter(image) as painter:
                    s.paint(painter)
            if effect=='rocket':
                assert b.y<s.floor/2
                pt=QPointF(b.x,b.y)
                for event in (QEvent.MouseButtonPress,QEvent.MouseButtonRelease):
                    down=event==QEvent.MouseButtonPress
                    f.h.app.sendEvent(s,QMouseEvent(event,pt,pt,Qt.LeftButton,Qt.LeftButton if down else Qt.NoButton,Qt.NoModifier))
                    assert not s.clip_effect and not b.clip_frame and not s.performing
                    assert math.dist((pt.x(),pt.y()),(b.x,b.y))<1
                assert b.mode=='air'
            until(s,lambda:b.mode=='rope' and not s.performing)
            assert not s.clip_effect and not b.clip_frame
    finally:
        actor.clips['clip-leap']=before
        s.deleteLater()
    print('Adventure and sword effects, prop drawing, mid-flight interruption and return passed')



def settings(f,key):
    h=f.h
    h.packs.use(key)
    s=h.cast.stage
    s.timer.stop()
    h.settings('Companion')
    panel=h.pref
    picker=next(a for a in panel.findChildren(Choice) if a.accessibleName()=='Pilot action')
    play=next(a for a in panel.findChildren(Press) if a.text=='Play action')
    assert picker.isVisible() and picker.choices==[('clip-signal','Signal flag'),('clip-leap','Leap')]
    picker.setCurrentIndex(1)
    panel.stack.currentWidget().ensureWidgetVisible(play)
    h.app.processEvents()
    QTest.mouseClick(play,Qt.LeftButton)
    assert s.lasttrick=='clip-leap' and s.performing
    picker.setCurrentIndex(0)
    QTest.mouseClick(play,Qt.LeftButton)
    assert s.pending_trick=='clip-signal'
    until(s,lambda:s.lasttrick=='clip-signal' and s.hero.clip_frame)
    until(s,lambda:not s.performing)
    h.packs.use('wisp')
    assert not play.isVisible() and not picker.isVisible()
    print('Companion picker, queue and switching packs passed')

if __name__=='__main__':
    random.seed(159)
    f=Film(character='wisp',updates='Off',themeSync=False,claude=False)
    f.h.o.update(chill='Never',sceneFrequency='Manual only')
    key=imported(f.h)
    for hz in (30,60,120):
        for face in (-1,1):check(f,f.h.packs.cast[key],hz,face)
    scenes(f,f.h.packs.cast[key])
    settings(f,key)
    f.close()
    finish()

