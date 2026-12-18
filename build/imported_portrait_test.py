"""Check opt-in portrait animation through the real sprite importer without a user profile."""
import json
import os
from pathlib import Path
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtWidgets import QApplication

from cast import Character, portrait
from community_sprites import install, visible_bounds


def fixture(root):
    folder=root/'Portrait'
    folder.mkdir()
    for n,ink in enumerate(('#778899','#319ad6','#f26134'),1):
        img=QImage(96,72,QImage.Format_RGBA8888)
        img.fill(0)
        with QPainter(img) as p:
            p.fillRect(4,4,88,64,QColor(ink))
        assert img.save(str(folder/f'shime{n}.png'))
    data=dict(version=1,actions=[dict(id='wave',title='Wave hello',frames=[[1,250]])])
    for dedicated in (False,True):
        if dedicated:data['portrait']=[2,3]
        (folder/'drift-actions.json').write_text(json.dumps(data),'utf8')
        key,=install(folder,root/'imports')
        yield Character(root/'imports'/key)


def draw(look,kinds=(),t=1,phase=1,turn=0,pitch=0,hat='None'):
    image=QImage(220,220,QImage.Format_RGBA8888)
    image.fill(0)
    with QPainter(image) as p:
        portrait(p,look,110,160,8,phase,turn,kinds,t,options=dict(suit_pitch=pitch,hat=hat))
        assert p.transform().isIdentity()
    return image


if __name__=='__main__':
    app=QApplication([])
    with tempfile.TemporaryDirectory() as tmp:
        legacy,current=fixture(Path(tmp))
        assert draw(legacy)==draw(legacy,['nap'],turn=1,hat='Crown')
        assert draw(current).pixelColor(110,110).name()=='#319ad6'
        assert draw(current,t=6.1).pixelColor(110,110).name()=='#f26134'
        assert draw(current,['nap']).pixelColor(110,110).name()=='#f26134'
        assert draw(current,t=.7)!=draw(current,t=1.7)
        assert visible_bounds(draw(current,turn=-1))[0]<visible_bounds(draw(current,turn=1))[0]
        assert visible_bounds(draw(current,pitch=-1))[1]<visible_bounds(draw(current,pitch=1))[1]
        for k in ('music','calls','nap','focus','code','happy','holiday'):
            assert draw(current,[k])!=draw(current), k
            assert draw(current,[k],phase=0)==draw(current,[k],phase=0,t=6.1,turn=-1,pitch=1), k
        assert draw(current,['music'],t=.8)!=draw(current,['music'],t=1.2)
        for hat in ('Beanie','Wizard','Crown'):
            assert visible_bounds(draw(current,hat=hat))[1]<visible_bounds(draw(current))[1]
    print('Open, shut, sleep, pitch, gaze, props, hats, reduced motion and legacy portrait passed.')
