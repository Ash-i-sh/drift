"""Operate the cast picker and record every selectable action, including classic tricks."""
from PySide6.QtCore import Qt,QPointF
from PySide6.QtTest import QTest
from pathlib import Path
import random,sys,traceback

if __name__ == '__main__':
    import subprocess
    root = Path(__file__).resolve().parents[1]
    sys.exit(subprocess.call([sys.executable, '-B', 'build/engineer_preview.py', '--cast', '--check'], cwd=root))

from stories import SLOTS
from suit_director import BEHAVIOURS,profile


def exercise(app,w):
    random.seed(14)
    w.timer.stop()
    w.tour.setChecked(False)
    count=0
    for idx,key in enumerate(w.order):
        w.cast.setCurrentIndex(idx)
        assert w.t.actor.id==key
        if key!='iron-man':assert set(SLOTS)<=w.items.keys()
        w.behaviour.setCurrentIndex(idx%4)
        w.zoom.click()
        for j in range(w.faces.count()):
            w.faces.setCurrentIndex(j)
            w.step(.016)
            w.grab()
        w.faces.setCurrentIndex(0)
        w.zoom.click()
        if key!='iron-man':
            w.pixel.click()
            assert w.t.actor.parts is None
            w.step(.016)
            w.grab()
            w.pixel.click()
        for k,it in w.items.items():
            w.picker.setCurrentItem(it)
            w.replay.click()
            try:
                assert w.t.key==k
                for j in range(940):
                    w.step(1/30)
                    if j%65==0:w.grab()
                    if j==114 and k=='festival' and key=='pam-beesly':
                        w.grab().save('dist/motion-lab/cast-studio.png')
                    if w.t.done:break
                assert w.t.done
                count+=1
            except Exception:
                print('FAIL',key,k,flush=True)
                traceback.print_exc()
                raise
        w.drop.click()
        for j in range(240):w.step(1/30)
        assert w.t.stage.hero.mode=='rope',key
        w.rope.click()
        s=w.t.stage
        pt=QPointF(s.hero.x*w.canvas.zoom,s.hero.y*w.canvas.zoom).toPoint()
        QTest.mousePress(w.canvas,Qt.LeftButton,pos=pt)
        assert s.grab is s.hero,key
        QTest.mouseRelease(w.canvas,Qt.LeftButton,pos=pt)
        app.processEvents()
        print('OK',key,count,flush=True)
    w.rotate.click()
    for _ in range(350):w.step(1/30)
    assert w.t.actor.id==w.order[0]
    for idx,key in enumerate(w.order):
        assert profile(w.t.hub.o,key)['behaviour']==BEHAVIOURS[idx%4]
    print('Cast Studio',count,'actions, all portrait modes, free play and profiles passed.')
