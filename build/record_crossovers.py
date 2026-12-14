"""Record the new cast and crossover scenes from the app."""
from pathlib import Path
import argparse
import sys
sys.path[:0]=['app','build']

from PySide6.QtCore import QRectF,Qt
from art import col, label, rect
from cast import Stage
from cast_scenes import SCENES, SceneWindow
from film import Film, QImage, QColor, QPainter, finish
from record import poster

ROOT=Path('website/assets/cast')


class CrossoverFilm(Film):
    scene=None
    def step(self):
        super().step()
        if self.scene:
            self.scene.advance(1/self.fps)
    def paint(self,p,z,i,x):
        if self.scene:
            p.save()
            p.scale(z,z)
            self.scene.paint_scene(p)
            rect(p,20,477,282,63,14,col('#0b111c',.94),col('#d4e3ef',.24))
            label(p,35,484,252,28,self.scene.script.title,19,col('#ffffff'),True)
            label(p,35,512,252,19,self.scene.script.collection,12,col(self.scene.script.color))
            p.restore()
        super().paint(p,z,i,x)


def cast_still(film, path):
    rows=(('The Office', ('michael-scott','dwight-schrute','jim-halpert','pam-beesly')),
          ('Star Wars', ('r2-d2','c-3po','princess-leia','yoda','darth-vader')))
    sheet=QImage(1100,560,QImage.Format_RGB32)
    sheet.fill(QColor('#0b121d'))
    painter=QPainter(sheet)
    painter.setRenderHint(QPainter.Antialiasing)
    for j,(group,actors) in enumerate(rows):
        y=280*j
        accent='#b6cff4' if j==0 else '#9cebe7'
        subtitle='Paper gliders, patrols and portraits' if j==0 else 'Rolling scans, holo-dispatches and levitation'
        label(painter,24,y+10,415,36,group,24,col('#edf3fa'),True)
        label(painter,24,y+46,520,25,subtitle,14,col('#a8b9cd'))
        card_width=(1060-10*(len(actors)-1))/len(actors)
        for pos,slug in enumerate(actors):
            look=film.h.packs.cast[slug]
            stage=Stage(film.h,film.i,look)
            stage.left,stage.right,stage.floor=0,680,460
            stage.anchor=lambda:(330,30)
            stage.gx,stage.gy=stage.anchor()
            stage.join()
            stage.begin(iter((1000,)))
            for _ in range(140):
                stage.advance(1/60)
            first=next(t for t in look.tricks if t not in ('wave','climb'))
            assert stage.perform(first)
            frame={'r2-d2':184,'jim-halpert':51,'darth-vader':67}.get(slug,82)
            for _ in range(frame):
                stage.advance(1/60)
            left=20+pos*(card_width+10)
            card=QRectF(left,y+80,card_width,183)
            rect(painter,card.x(),card.y(),card.width(),card.height(),12,col('#17263b' if j==0 else '#142e3a'))
            painter.save()
            painter.setClipRect(card)
            hero=stage.hero
            offset=19 if slug in ('r2-d2','princess-leia') else 0
            painter.translate(left+card_width*.50-hero.x,y+146-hero.y+offset)
            stage.paint(painter)
            painter.restore()
            rect(painter,left, y+201,card_width,62,8,col('#111c2b'))
            label(painter,left+12,y+207,card_width-24,24,look.name,15,col('#ffffff'),True)
            label(painter,left+12,y+230,card_width-24,20,look.routine,12,col(accent))
            stage.deleteLater()
    painter.end()
    assert sheet.save(str(path))


def capture(preview):
    preview.mkdir(parents=True,exist_ok=True)
    f=CrossoverFilm(size=(900,560),zoom=1,fps=28,focus=450,backdrop='website/assets/alpine.jpg',
                    season='Off',updates='Off',themeSync=False,claude=False)
    f.h.quiet=False
    f.h.expression=lambda *args:''
    f.seen=0
    cast_still(f,preview/'Drift-office-star-wars.png')
    file=ROOT/'crossovers.mp4'
    f.record(file,crf=23)
    for key,theme,beat,length in (
        ('staff-meeting','coffeehouse',0,6.0),
        ('rebel-relay','rainy-rooftops',0,6.5),
        ('parking-citation','desert-night',0,6.2),
        ('bench-test','rainy-rooftops',2,6.3),
        ('catering','coffeehouse',2,6.3),
    ):
        f.h.o['season']=theme
        f.h.packs.refresh(True)
        scene=SceneWindow(f.h,f.i,SCENES[key])
        f.scene=scene
        scene.left,scene.right,scene.floor=0,900,560
        scene.anchor=lambda:(f.focus,f.i.ht-2.)
        while scene.beat_index<beat:
            f.step()
        f.run(length)
        scene.deleteLater()
    f.cut()
    poster(file,15.29)
    f.close()


if __name__=='__main__':
    options=argparse.ArgumentParser()
    options.add_argument('--preview',type=Path,default=Path('dist/preview'))
    capture(options.parse_args().preview)
    finish()
