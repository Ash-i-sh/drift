"""Exercise imported navigation scenes and cached weather using only local test tiles."""
import json
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication
from cast import Character
from community_sprites import install
from navigator_stage import NavigatorScene, forecast
from preview_player import Preview
from sprite_clips import NAVIGATOR_EFFECTS


def fixture(root):
    folder=root/'Navigator'
    folder.mkdir()
    # The guest artists may use any pose, including poses outside the clip itself.
    tile=QImage(48,48,QImage.Format_RGBA8888)
    for n in range(1,97):
        tile.fill(QColor.fromHsv(43*n%360,175,220))
        assert tile.save(str(folder/f'shime{n}.png'))
    actions=[dict(id=kind,title=kind,effect=kind,cue=2,
                  frames=[[1,1200],[1,1200],[2,1200],[2,1200],[1,1200]])
             for kind in NAVIGATOR_EFFECTS]
    data=dict(version=1,actions=actions,anchors={'2':dict(foot=[24,48],carry=[6,18])},
              poses=dict(idle=[1],front=[21],side=[22],walk=list(range(13,21)),map=[63],echo=[28,32]))
    (folder/'drift-actions.json').write_text(json.dumps(data),'utf8')
    key,=install(folder,root/'actors')
    return Character(root/'actors'/key)


def check_weather():
    def no_fetch():
        raise AssertionError('Forecast playback must not request a weather update.')

    studio=SimpleNamespace(weather=None,fetch_weather=no_fetch)
    hub=SimpleNamespace(o={'city':'Test city'},studio=studio)
    assert forecast(hub) is None
    studio.weather={'now':None}
    assert forecast(hub) is None
    for code,day,wind,expected in ((0,1,4,'sun'),(3,1,4,'cloud'),(61,1,4,'rain'),
                                   (71,1,4,'snow'),(95,1,4,'storm'),(0,1,65,'wind'),
                                   (0,0,4,'night')):
        studio.weather={'now':dict(weather_code=code,is_day=day,wind_speed_10m=wind)}
        assert forecast(hub)==expected,(code,day,wind,expected)
    # An explicit preview takes priority even when a cached reading is available.
    hub.forecast_preview='sun'
    assert forecast(hub)=='sun'
    del hub.forecast_preview
    hub.o['city']=''
    assert forecast(hub) is None  # A stale cache cannot turn weather back on.
    offline=SimpleNamespace(o={})
    assert forecast(offline) is None
    for condition in ('sun','cloud','rain','snow','wind','storm'):
        offline.forecast_preview=condition
        assert forecast(offline)==condition,condition


def until(stage,condition):
    for _ in range(18*60):
        if condition():
            return
        stage.advance(1/60)
    raise AssertionError((stage.lasttrick,stage.clock,stage.hero.mode))


def check(actor,with_crew):
    def visitor(*actions):
        return SimpleNamespace(parts=actor.parts,unit=actor.unit,
                               clips=dict.fromkeys('clip-'+key for key in actions))

    if with_crew:
        sanji=visitor('dinner','ifrit')
        luffy=visitor('pistol','lunch')
        zoro=visitor('crosscut','vortex')
        actor.guest_actors=(zoro,sanji,luffy)  # Resolve roles independently of ZIP order.
    else:
        sanji=luffy=zoro=None
        actor.guest_actors=()
    window=Preview(actor,check=True)
    stage=window.stage
    body=stage.hero
    stage.left,stage.right,stage.floor=0,1000,718
    stage.anchor=lambda:(970 if with_crew else 270,37)
    stage.next=float('inf')
    window.zoom(2 if with_crew else 1)
    image=QImage(1000,720,QImage.Format_ARGB32_Premultiplied)
    try:
        assert 'clip-forecast' in actor.clips and window.hub.forecast_preview=='rain'
        if with_crew:
            window.hub.forecast_preview='storm'
        else:
            # An independently imported character with only one matching clip
            # cannot stand in for the corresponding visitor.
            window.hub.packs.cast={'partial':visitor('dinner','pistol','vortex')}
        for kind in NAVIGATOR_EFFECTS:
            stage.gx,stage.gy=stage.anchor()
            stage.gy+=stage.want
            stage.gvx=stage.gvy=0.
            stage.len.snap(stage.want)
            stage.join()
            stage.hang()
            assert stage.perform('clip-'+kind),kind
            until(stage,lambda:stage.clip_effect)
            scene=stage.clip_effect
            assert isinstance(scene,NavigatorScene) and scene.kind==kind,kind
            assert scene.sanji is sanji and scene.luffy is luffy and scene.zoro is zoro,kind
            assert scene.side==(-1 if with_crew else 1),(kind,scene.side)
            for at in (-.51,0.,.42,1.26):
                until(stage,lambda:stage.clock>=scene.time+at)
                assert body.mode=='show' and scene.bounds().contains(body.x,body.y),(kind,at)
                if at==0:
                    assert body.clip_frame==scene.cue,kind
                image.fill(Qt.transparent)
                with QPainter(image) as p:
                    stage.paint(p)
                    assert p.worldTransform().isIdentity() and p.opacity()==1 and not p.hasClipping()
                # Some effects hide or offset the body. Check the registered
                # scene region in that case instead of requiring a centre pixel.
                if not image.pixelColor(round(body.x),round(body.y)).alpha():
                    area=scene.bounds().toAlignedRect().intersected(image.rect())
                    assert not area.isEmpty(),(kind,at)
                    region=image.copy(area)
                    assert any(bytes(region.constBits())[3::4]),(kind,at)
            until(stage,lambda:not stage.performing)
            assert body.mode=='rope' and not body.hidden and not body.clip_frame and not stage.clip_effect,kind
    finally:
        window.close()


if __name__=='__main__':
    app=QApplication([])
    random.seed(923)
    check_weather()
    with TemporaryDirectory() as temp:
        actor=fixture(Path(temp))
        check(actor,False)
        check(actor,True)
    print(f'{len(NAVIGATOR_EFFECTS)} navigator scenes passed solo and with mirrored crew, cached and offline weather passed')
