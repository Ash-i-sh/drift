"""Exercise the real island and the six robot routines offscreen from the repo root."""
import os
import sys
from hashlib import sha256
from types import SimpleNamespace

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
sys.path[:0] = ['app', 'build']
from PySide6.QtCore import QPoint, QCoreApplication, QEvent
from PySide6.QtGui import QImage, QPainter
from film import Film, finish
from cast import Stage, portrait
from suit_bot import DURATIONS
from suit_show import BOT


def start_stage(film, face=1):
    stage = Stage(film.h, film.i, film.h.cast.look)
    stage.timer.stop()
    stage.right, stage.floor = 940, 470
    stage.anchor = lambda: (480., 30.)
    stage.hero.face = face
    stage.gx, stage.gy = 480., 131.
    stage.len.snap(99)
    stage.join()
    stage.hang()
    return stage


def check_island(film):
    island = film.i
    stage = film.h.cast.stage = start_stage(film)
    island.refresh()
    island.frame.stop()
    centre = island.island().center()
    for dx, dy, gaze, pitch, mask in [(0, 0, 0, 0, 1), (-160, -300, -1, -1, 0), (150, 270, 1, 1, 0)]:
        island.follow_suit(centre+QPoint(dx, dy), 4)
        assert (island.suit_gaze.to, island.suit_pitch.to, island.suit_mask.to) == (gaze, pitch, mask)
        for _ in range(20):
            film.step()
        assert not film.shot().isNull()
    for slot, sign in [('left', -1), ('right', 1)]:
        original = island.o[slot]
        island.o[slot], island.o['center'] = 'Companion', original
        island.follow_suit(centre+QPoint(sign*round((island.w/2-34)*island.zoom), 0), 5)
        assert island.suit_mask.to == 1
        island.follow_suit(centre, 5)
        assert island.suit_mask.to == 0
        island.o[slot], island.o['center'] = original, 'Companion'
    pointer = centre+QPoint(63, 107)
    stage.grab = stage.hero
    island.follow_suit(pointer, 8)
    assert island.suit_prompt == 'pull'
    stage.grab = None
    island.follow_suit(pointer, 8.04)
    assert island.suit_prompt == 'throw'
    stage.performing = True
    island.follow_suit(pointer, 9)
    assert island.suit_prompt == 'peek'
    stage.suit_scene = SimpleNamespace(key='repair', helmet=1)
    island.follow_suit(pointer, 10)
    assert island.suit_prompt == 'weld'
    stage.suit_scene = None
    film.h.cast.stage = None
    stage.deleteLater()
    print('Live hover in all slots, pitch, yaw, pull, throw, peek and repair passed.')


def check_heads(actor):
    def frame(kind, phase, t=1.33):
        image = QImage(198, 198, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        with QPainter(image) as p:
            portrait(p, actor, 99, 160, 8, phase, .3, [kind], t, 1, None, {'suit_pitch': 1})
        return sha256(image.constBits()).digest()

    modes = 'faceplate scan weld shades holiday pull throw peek nap focus code music calls sun'.split()
    assert len({frame(mode, 1) for mode in modes}) == len(modes)
    for kind in modes:
        assert frame(kind, 0, 1) == frame(kind, 0, 2.2), kind
    assert frame('faceplate', 1, 1) != frame('faceplate', 1, 2)
    print(f'{len(modes)} distinct notch modes and reduced motion passed.')


def check_stories(film):
    assert DURATIONS.keys() == BOT.keys()
    image = QImage(400, 240, QImage.Format_ARGB32_Premultiplied)
    for hz in (30, 60, 120):
        for face in (-1, 1):
            for key in BOT:
                stage = start_stage(film, face)
                assert stage.perform(key)
                poses = set()
                for i in range(10*hz):
                    stage.advance(1/hz)
                    if i % (hz//10) == 0 and stage.suit_scene:
                        scene = stage.suit_scene
                        assert scene.key == key and stage.hero.face == face
                        if 0 <= scene.t < scene.duration:
                            poses.add(tuple(round(a, 2) for a in scene.right))
                        image.fill(0)
                        with QPainter(image) as p:
                            p.translate(200-stage.hero.x, 145-stage.hero.y)
                            stage.paint(p)
                    if not stage.performing:
                        break
                assert len(poses) > 5, (hz, face, key)
                assert stage.hero.mode == 'rope' and not stage.suit_scene and not stage.performing, (hz, face, key)
                stage.deleteLater()
        print(f'{hz} Hz, both directions, {len(BOT)} actions with pose changes and return to rope passed.')


if __name__ == '__main__':
    film = Film(size=(510, 360), zoom=2, themeSync=False, season='Off', updates='Off', claude=False, codex=False)
    film.h.o.update(character='iron-man', pet=True, pause=0, motion=True, outfit='None', react=True,
                    left='Time', center='Companion', right='Date')
    film.h.quiet = False
    try:
        check_island(film)
        check_heads(film.h.cast.look)
        check_stories(film)
    finally:
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        film.close()
    finish()
