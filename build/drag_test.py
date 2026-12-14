"""Deterministic mouse and simulation checks for the character rope."""
import os
import random
import sys
from contextlib import contextmanager

os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path[:0]=['app','build']

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication
from cast import Stage
from film import Clock, Film, finish


def send(stage,event,x,y):
    point=QPointF(x,y)
    button=Qt.NoButton if event==QEvent.MouseMove else Qt.LeftButton
    held=Qt.NoButton if event==QEvent.MouseButtonRelease else Qt.LeftButton
    QApplication.sendEvent(stage,QMouseEvent(event,point,point,button,held,Qt.NoModifier))


def step(stage,count=1,dt=1/60):
    for _ in range(count):
        Clock.at+=dt
        stage.advance(dt)


@contextmanager
def actor(film,name,seed):
    random.seed(seed)
    stage=Stage(film.h,film.i,film.h.packs.cast[name])
    stage.setGeometry(0,0,1000,720)
    stage.left,stage.right,stage.floor=0,1000,718
    stage.anchor=lambda:(465.,37.)
    stage.gx,stage.gy=stage.anchor()
    stage.join()
    stage.next=float('inf')
    stage.begin(iter([1000]))
    step(stage,180)
    yield stage
    stage.deleteLater()


def grab(stage):
    body=stage.hero
    send(stage,QEvent.MouseButtonPress,body.x,body.y)
    assert stage.grab is body,'the character should be grabbable while on the rope'
    return body.x,body.y


def test(film,seed):
    with actor(film,'moko',seed) as stage:
        # Start an actual large trick, so it has props and sets the performing flag.
        assert stage.perform('villain')
        step(stage,3)
        assert stage.performing and stage.foes
        x,y=grab(stage)
        assert not stage.foes and not stage.performing,'a grab should interrupt a hanging trick'

        for j in range(12):
            send(stage,QEvent.MouseMove,x+14*j,y+3*j)
            step(stage)
        assert stage.hero.x>x+65,('drag should follow the cursor',stage.hero.x,x)
        assert stage.hero.mode=='rope'
        send(stage,QEvent.MouseButtonRelease,x+164,y+34)
        assert stage.gvx>80,'a quick release should keep horizontal momentum'
        step(stage,600)
        assert stage.hero.mode=='rope' and abs(stage.hero.x-stage.anchor()[0])<65
        x,y=grab(stage)
        step(stage,2)
        send(stage,QEvent.MouseButtonRelease,x,y)
        assert stage.performing,'a short tap should still wave'

    with actor(film,'darth-vader',seed) as stage:
        x,y=grab(stage)
        # A far pull reaches near the floor. Holding still must not apply gravity.
        send(stage,QEvent.MouseMove,x+250,y+460)
        assert stage.hero.mode=='air'
        held=(stage.hero.x,stage.hero.y)
        step(stage,75)
        assert (stage.hero.x,stage.hero.y)==held and stage.hero.mode=='air'
        send(stage,QEvent.MouseButtonRelease,x+250,y+460)
        assert abs(stage.hero.vx)<1 and abs(stage.hero.vy)<1,'an old pointer sample should not cause a throw'
        step(stage,1000)
        assert stage.hero.mode=='rope','the detached character should climb back to the notch'
        assert not stage.foes and stage.grab is None

    with actor(film,'r2-d2',seed) as stage:
        x,y=grab(stage)
        # On slow frames the release can arrive before Qt sends another move.
        step(stage,1,1/24)
        send(stage,QEvent.MouseButtonRelease,x+250,y+440)
        assert stage.hero.mode=='air','a hard pull delivered on release should detach'
        step(stage,1200)
        assert stage.hero.mode=='rope'


film=Film(size=(1000,720),season='Off',updates='Off',themeSync=False,claude=False)
for seed in range(6):
    test(film,seed)
print('All six runs passed. Grab during a trick, swing, tap, hard pull, hold, release and recovery.')
film.close()
finish()
