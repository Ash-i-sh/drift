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
from film import Film,Clock,finish,trick,listed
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
            assert math.dist(b.art_point('carry'),(9,-7.5))<.5   # he breathes
            assert math.isclose(b.hand()[0]-b.x,9*b.u*face,abs_tol=.5*b.u)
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

def landing(f,actor):
    """After a fall he goes down into his knees and gets up, in his own pictures. A small hop does not need that."""
    s=Stage(f.h,f.i,actor)
    s.setGeometry(0,0,1000,720)
    s.anchor=lambda:(500.,37.)
    s.left,s.right,s.floor=0,1000,718
    s.gx,s.gy=s.anchor()
    s.join()
    s.next=float('inf')
    s.begin(iter([1000]))
    b=s.hero
    before=dict(actor.parts.motion)
    actor.parts.motion['land']=['frame-03','frame-03','frame-04']
    try:
        for _ in range(60):advance(s,1/60)
        s.release((40,-60))
        until(s,lambda:b.mode=='floor')
        came=s.clock
        seen=[]
        while s.clock-came<.6 and b.mode=='floor':
            key=sprite_frame(b)
            if not seen or seen[-1]!=key:seen.append(key)
            if key=='frame-04':last=s.clock-came
            advance(s,1/60)
        assert seen==['frame-03','frame-04','frame-01'],seen
        assert .2<last<.45,last
        # Thrown by hand, he runs home once he is up again.
        s.release((60,-60)) if b.mode=='rope' else None
        b.mode='air';b.vy=0.;b.y=s.floor-b.foot*b.u-120;b.landed=-9.;s.begin(s.life())
        until(s,lambda:b.mode=='floor');came=s.clock
        until(s,lambda:b.running);assert .3<s.clock-came<.6,s.clock-came
        b.running=False;b.vx=0.;s.begin(iter([1000]))
        b.landed=s.clock;b.clip_frame='frame-09'
        assert sprite_frame(b)=='frame-09'       # a scene somebody timed comes first
        b.clip_frame=None;b.running=True
        assert sprite_frame(b) not in ('frame-03','frame-04')
        b.running=False;b.mode='air';b.vy=20.;b.y=s.floor-b.foot*b.u-.2
        until(s,lambda:b.mode=='floor')
        assert sprite_frame(b)=='frame-01',sprite_frame(b)
    finally:
        actor.parts.motion.clear();actor.parts.motion.update(before)
    s.deleteLater()
    print('He lands on his feet and gets up')

def greeting(f,actor):
    """A greeting that stands on both feet is for the floor. On the rope he keeps to the pictures in which a hand holds on."""
    s=Stage(f.h,f.i,actor)
    s.setGeometry(0,0,1000,720)
    b=s.hero
    before=dict(actor.parts.motion)
    grip=actor.parts.point('frame-03','grip')
    where=actor.parts.point
    actor.parts.motion['greet']=['frame-04','frame-03','frame-04']
    actor.parts.point=lambda key,name:(6.,7.) if (key,name)==('frame-03','grip') else where(key,name)
    try:
        for mode,want in (('rope',['frame-04','frame-04']),('floor',['frame-04','frame-03','frame-04'])):
            b.mode=mode
            assert [sprite_frame(b) for _ in s.do_wave()]==want,mode
    finally:
        del actor.parts.point
        actor.parts.motion.clear();actor.parts.motion.update(before)
    assert actor.parts.point('frame-03','grip')==grip
    s.deleteLater()
    print('He greets with a hand on the rope')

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
    found=trick(panel,'Leap')
    assert {'Signal flag','Leap'}<=set(found)
    assert s.lasttrick=='clip-leap' and s.performing
    trick(panel,'Signal flag')
    assert s.pending_trick=='clip-signal'
    until(s,lambda:s.lasttrick=='clip-signal' and s.hero.clip_frame)
    until(s,lambda:not s.performing)
    h.packs.use('wisp')
    assert not {'Signal flag','Leap'}&set(listed(panel))
    print('Companion menu, queue and switching packs passed')

if __name__=='__main__':
    random.seed(159)
    f=Film(character='wisp',updates='Off',themeSync=False,claude=False)
    f.h.o['chill']='Never'
    key=imported(f.h)
    for hz in (30,60,120):
        for face in (-1,1):check(f,f.h.packs.cast[key],hz,face)
    landing(f,f.h.packs.cast[key])
    greeting(f,f.h.packs.cast[key])
    scenes(f,f.h.packs.cast[key])
    settings(f,key)
    f.close()
    finish()

