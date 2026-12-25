"""Draw the catalogue picture of every character, the way Drift itself draws them.

    python build/catalogue_previews.py        writes build/previews/<id>-<look>.webp

Every character with rendered parts gets a 'real' picture; the originals that ship with the app
(build/starter-characters.json) also get a 'pixel' one. Run build/character_library.py afterwards:
it names the pictures by their checksum and lists them in characters/catalogue.json."""
import json,random,sys
from pathlib import Path
sys.path[:0]=['app','build']
from film import Film,QImage,QPainter,finish
from cast import Stage
from PySide6.QtCore import Qt,QRect

WIDTH,HEIGHT,MARGIN=240,300,12
OUT=Path('build/previews')


def pose(stage):
    """A calm moment: hanging on the rope, or standing for packs with their own standing pictures."""
    hero=stage.hero
    for _ in range(120):stage.advance(1/60)
    if hero.c.parts and hero.c.parts.motion.get('idle'):
        hero.mode='air';hero.y=stage.floor-120;hero.vx=hero.vy=0
        for _ in range(150):stage.advance(1/60)
    return hero


def crop(image):
    """The smallest rectangle holding every visible pixel."""
    alpha=image.convertToFormat(QImage.Format_Alpha8);line=alpha.bytesPerLine();bits=bytes(alpha.constBits())
    width,height=alpha.width(),alpha.height()
    rows=[y for y in range(height) if any(bits[y*line:y*line+width])]
    if not rows:raise ValueError('nothing was drawn')
    cols=[x for x in range(width) if any(bits[y*line+x] for y in range(rows[0],rows[-1]+1,2))]
    return image.copy(QRect(cols[0],rows[0],cols[-1]-cols[0]+1,rows[-1]-rows[0]+1))


def render(film,look):
    """The character of a Film-loaded look in its catalogue pose, centred on a transparent 240 x 300 picture."""
    random.seed(3)
    stage=Stage(film.h,film.i,look);hero=pose(stage)
    big=QImage(1600,1600,QImage.Format_ARGB32_Premultiplied);big.fill(0)
    painter=QPainter(big);painter.setRenderHint(QPainter.Antialiasing);painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.translate(800,800);painter.scale(6,6)
    # Drift turns the whole scene over for climbers that hang head down; the picture turns them back.
    if look.body=='climber' and not look.upright:painter.rotate(180)
    painter.translate(-hero.x,-hero.y);hero.draw(painter);painter.end();stage.deleteLater()
    picture=crop(big).scaled(WIDTH-2*MARGIN,HEIGHT-2*MARGIN,Qt.KeepAspectRatio,Qt.SmoothTransformation)
    out=QImage(WIDTH,HEIGHT,QImage.Format_ARGB32_Premultiplied);out.fill(0)
    painter=QPainter(out);painter.drawImage((WIDTH-picture.width())//2,(HEIGHT-picture.height())//2,picture);painter.end()
    return out


def main():
    starters=set(json.loads(Path('build/starter-characters.json').read_bytes()))
    miniatures=json.loads(Path("build/miniatures.json").read_bytes())
    film=Film(size=(620,300),season="Off",themeSync=False,updates="Off",claude=False);OUT.mkdir(parents=True,exist_ok=True);count=0
    for key,look in sorted(film.h.packs.cast.items()):
        if not (Path('characters')/key/'character.json').is_file():continue
        if key not in starters and key not in miniatures:continue
        rendered=look.parts
        shots=(['real'] if rendered else [])+(['pixel'] if key in starters else [])
        for kind in shots:
            look.parts=rendered if kind=='real' else None
            if key in miniatures and not (look.parts and look.parts.living):
                picture=look.parts.raw[miniatures[key]].scaled(WIDTH-2*MARGIN,HEIGHT-2*MARGIN,Qt.KeepAspectRatio,Qt.SmoothTransformation)
                preview=QImage(WIDTH,HEIGHT,QImage.Format_ARGB32_Premultiplied)
                preview.fill(0)
                painter=QPainter(preview)
                painter.drawImage((WIDTH-picture.width())//2,(HEIGHT-picture.height())//2,picture)
                painter.end()
            else:
                preview=render(film,look)
            if not preview.save(str(OUT/f'{key}-{kind}.webp'),'WEBP',88):
                raise OSError(f'could not save {key}-{kind}.webp')
            count+=1
        look.parts=rendered
    print('Drew',count,'catalogue pictures')
    finish()


if __name__=='__main__':main()
