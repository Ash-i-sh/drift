"""Render both real stage paths at 60 fps and a separate full overlay recording."""
from pathlib import Path
import subprocess
import sys
sys.path[:0] = ['app','build']
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QFont, QPen, QRadialGradient
from film import QImage, QPainter, QColor, finish
from record import Stunt

FPS = 60
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('dist/motion-lab')
OUT.mkdir(parents=True, exist_ok=True)
SCENES = [('wave',138,'Wave'),('character_bit',234,'Diagnostics'),('repulsor',324,'Flight')]


def text(p,box,copy,size,colour,align=Qt.AlignCenter):
    font = QFont('Segoe UI')
    font.setPixelSize(size)
    font.setWeight(QFont.DemiBold)
    p.setPen(QColor(colour))
    p.setFont(font)
    p.drawText(QRectF(*box),align,copy)


def studio(index,title):
    image = QImage(1280,720,QImage.Format_RGB32)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        for j, label in enumerate(['Drift 1.4.1','Prototype']):
            x = j*640
            field = QRadialGradient(x+320,300,450)
            field.setColorAt(0,QColor('#303949'))
            field.setColorAt(.54,QColor('#1b2330'))
            field.setColorAt(1,QColor('#10151f'))
            p.fillRect(x,0,640,720,field)
            p.setPen(QPen(QColor('#303d50'),1))
            for i in range(4):
                for k in range(4):
                    p.drawPoint(x+584+9*i,30+9*k)
            text(p,(x,637,640,50),label,28,'#eef3fc' if j==0 else '#91e3ff')
        p.fillRect(639,0,2,720,QColor('#344052'))
        text(p,(34,22,162,40),f'0{index+1}    {title}',20,'#ccd8ed',Qt.AlignVCenter|Qt.AlignLeft)
    return image


def camera(frame,stage,x):
    # Lock on the centre of the helmet and feet to compare movement within the
    # silhouette. Use the wide shot to check the path through desktop space.
    h = stage.hero
    centre = 20 if h.armour or h.mode!='rope' else 41
    with QPainter(frame) as p:
        p.setClipRect(x,0,640,632)
        p.translate(x+320,282)
        p.scale(3.63,3.63)
        p.translate(-h.x,-h.y+centre)
        stage.paint(p)


def encoder(name,w,h):
    return subprocess.Popen([
        'ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr0',
        '-s',f'{w}x{h}','-r',str(FPS),'-i','-','-an',
        '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v','libx264','-threads','4','-crf','14','-preset','fast','-g','30',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-movflags','+faststart',str(OUT/name)
    ],stdin=subprocess.PIPE)


def render():
    film = Stunt(size=(680,360),zoom=2,fps=FPS,focus=340,backdrop='website/assets/alpine.jpg',
                 themeSync=False,season='Off',updates='Off',claude=False,codex=False)
    film.h.tops = lambda stage: []
    film.h.expression = lambda *args: ''
    film.h.quiet = False
    film.seen = 0
    film.h.o['sceneDialogue'] = False
    loop = subprocess.Popen([
        'ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr0','-s','1280x720',
        '-r','20','-i','-','-an','-vf','scale=768:432:flags=lanczos,format=bgra',
        '-c:v','libwebp_anim','-lossless','1','-compression_level','3','-loop','0',
        str(OUT/'Comparison.webp')],stdin=subprocess.PIPE)
    with loop, encoder('Comparison.mp4',1280,720) as close, encoder('In-Drift.mp4',1360,720) as wide:
        for index,(trick,count,title) in enumerate(SCENES):
            film.h.o['character'] = 'iron-man'
            film.cast('iron-man',11,88)
            old = film.stage
            old.timer.stop()
            old.hero.armour = None
            old.hang()
            film.stage = None
            film.h.o['character'] = 'iron-man'
            film.cast('iron-man',11,88)
            new = film.stage
            new.timer.stop()
            background = studio(index,title)
            for tick in range(count):
                if tick == 12:
                    for stage in (old,new):
                        if not stage.perform(trick):
                            raise RuntimeError(trick)
                old.advance(1/FPS)
                film.step()
                frame = background.copy()
                for j,stage in enumerate((old,new)):
                    camera(frame,stage,640*j)
                close.stdin.write(bytes(frame.constBits()))
                if tick%3==0:
                    loop.stdin.write(bytes(frame.constBits()))
                film.h.o['sceneDialogue'] = True
                desktop = film.shot()
                film.h.o['sceneDialogue'] = False
                wide.stdin.write(bytes(desktop.constBits()))
            for stage in (old,new):
                stage.deleteLater()
            film.stage = None
        for pipe in (close,wide,loop):
            pipe.stdin.close()
            if pipe.wait():
                raise RuntimeError('Video encoding failed')
    film.close()


if __name__ == '__main__':
    render()
    finish()
