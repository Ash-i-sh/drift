"""Record dialogue scenes and the three new themes with Drift's renderer."""
import argparse
import sys
from pathlib import Path
sys.path[:0]=['app','build']

from film import Film, QImage,QColor,QPainter,finish
from cast_scenes import SceneWindow,SCENES
from art import label,col,rect

class DirectorFilm(Film):
    scene=None
    title=''
    subtitle=''
    def step(self):
        super().step()
        if self.scene:
            self.scene.advance(1/self.fps)
    def paint(self,p,z,i,x):
        if self.scene:
            p.save()
            p.scale(z,z)
            self.scene.paint_scene(p)
            rect(p,20,480,255,62,14,col('#10151f',.91),col('#b9d3e6',.24))
            label(p,34,487,227,27,self.title,18,col('#ffffff'),True)
            label(p,34,514,227,19,self.subtitle,12,col('#c4d2e7'))
            p.restore()
        super().paint(p,z,i,x)

def themes(out, f):
    sheet=QImage(840,800,QImage.Format_RGB32)
    sheet.fill(QColor('#080c13'))
    painter=QPainter(sheet)
    film=f.h
    for j,key in enumerate(('desert-night','coffeehouse','rainy-rooftops')):
        film.o['season']=key
        film.packs.refresh(True)
        f.open('Home')
        f.i.inside=True
        f.run(.95,False)
        capture=f.shot()
        y=j*262
        painter.drawImage(0,y,capture.copy(30,0,840,248))
        p=f.h.packs.all[key]
        rect(painter,18,y+175,149,58,10,col('#080d14',.88))
        label(painter,29,y+184,128,22,p.name,16,col('#ffffff'),True)
        for k,c in enumerate((p.colors[0],p.glow,p.colors[3])):
            rect(painter,30+k*27,y+211,21,8,4,col(c))
    painter.end()
    assert sheet.save(str(out/'Drift-scene-themes.png'))

parser=argparse.ArgumentParser()
parser.add_argument('--preview',type=Path,default=Path('dist/preview'))
args=parser.parse_args()
args.preview.mkdir(parents=True,exist_ok=True)
f=DirectorFilm(size=(900,560),zoom=1,fps=28,focus=450,backdrop='website/assets/alpine.jpg',
               season='Off',updates='Off',themeSync=False,claude=False)
f.h.quiet=False
f.h.o.update(sceneDialogue=True,glow=False)
f.h.expression=lambda *args:''
f.seen=0
themes(args.preview,f)
f.i.inside=False
f.open('')
base=Path('website/assets/cast')
output=base/'visits.mp4'
f.record(output,crf=23)
for key,look in (('blue-candy','desert-night'),('breakfast','coffeehouse')):
    f.h.o['season']=look
    f.h.packs.refresh(True)
    script=SCENES[key]
    stage=SceneWindow(f.h,f.i,script)
    stage.left,stage.right,stage.floor=0,900,560
    stage.anchor=lambda:(f.focus,f.i.ht-2.)
    f.scene=stage
    f.title,f.subtitle=script.title,script.collection
    # Show the opening and save room for the handoff in each scene.
    f.run(8.4)
    while stage.beat_index<(3 if key=='blue-candy' else 2):
        f.step()
    f.run(7.2)
    stage.deleteLater()
f.cut()
from record import poster
poster(output,5.9)
f.close()
finish()
