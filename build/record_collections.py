"""Capture four character routines from the real Drift renderer."""
import sys
sys.path[:0]=['app','build']
from pathlib import Path

from record import Stunt, poster
from film import Clock,QImage,QPainter,QColor,finish
from art import label,col,rect
from PySide6.QtCore import Qt

OUTPUT=Path('website/assets/cast/collections.mp4')
OUTPUT.parent.mkdir(parents=True,exist_ok=True)
film=Stunt(size=(900,560),zoom=1,fps=30,focus=390,backdrop='website/assets/alpine.jpg',
           season='Off',updates='Off',themeSync=False,claude=False)
film.seen=0
film.h.expression=lambda *args:''
class Caption:
    title=''
    activity=''
caption=Caption()
shot=film.shot
def captioned(background=None):
    img=shot(background)
    painter=QPainter(img)
    painter.setRenderHint(QPainter.Antialiasing)
    rect(painter,20,474,297,66,16,col('#10131d',.90),col('#d2dce8',.26))
    label(painter,36,483,265,28,caption.title,19,QColor('#ffffff'),True)
    label(painter,36,511,265,18,caption.activity,13,QColor('#bdd9e8'))
    painter.end()
    return img
film.shot=captioned
film.record(OUTPUT,crf=24)
for name, routine, title, description, seconds in (
    ('spider-man','web_patrol','Spider-Man','Web patrol',4.7),
    ('iron-man','repulsor','Iron Man','Repulsor test',3.6),
    ('marty-mcfly','hoverboard','Marty McFly','Hoverboard run',4.2),
    ('monica-geller','cast_ensemble','Friends','The whole cast visits',4.5),
):
    caption.title,caption.activity=title,description
    if film.stage:film.stage.deleteLater()
    film.cast(name,3)
    film.run(.24)
    assert film.stage.perform(routine),name
    film.run(seconds)
film.cut()
poster(OUTPUT,15.07)
film.close()
finish()
