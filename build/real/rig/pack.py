"""Turns the rendered moves into the parts folder of a character that is one body (see app/living.py).

    python build/real/rig/pack.py RENDERS PARTS      RENDERS from moves.py (render, anchors, head); PARTS is written anew

Pictures are cropped and saved as WebP. Moves on the rope are mirrored, so the free hand is on the side he faces, and
moved so that his middle stays where it is when he lets go."""
import os,sys,json,shutil;os.environ['QT_QPA_PLATFORM']='offscreen'
from pathlib import Path
from PySide6.QtCore import Qt,QRect
from PySide6.QtGui import QImage,QGuiApplication
app=QGuiApplication([]);src,out=map(Path,sys.argv[1:3]);SIDE,DOWN=-4.6,2.5;CYCLE=7.6/.62;QUALITY=88
HANG=dict(climb=26.)   # how far the rope runs on below the fist
def crop(image,name):
    """The part of a picture that has anything in it, and it must not touch the edge."""
    i=image.convertToFormat(QImage.Format_Alpha8);w,h,step=i.width(),i.height(),i.bytesPerLine();data=bytes(i.constBits());rows=[y for y in range(h) if max(data[y*step:y*step+w])>4];y0,y1=rows[0],rows[-1]
    band=[data[y*step:y*step+w] for y in range(y0,y1+1)];cols=[x for x in range(w) if max(r[x] for r in band)>4];x0,x1=cols[0],cols[-1]
    if x0==0 or y0==0 or x1==w-1 or y1==h-1:print('CUT OFF at the edge:',name,(x0,y0,x1,y1),(w,h))
    x0,y0=max(0,x0-1),max(0,y0-1);return QRect(x0,y0,min(w-1,x1+1)-x0+1,min(h-1,y1+1)-y0+1)
if out.exists():
    if not (out/'parts.json').is_file():raise SystemExit(f'{out} is not a parts folder')
    shutil.rmtree(out)
out.mkdir(parents=True);doc=dict(living=1,upright=True,cycle=round(CYCLE,3),pace={},motion={},parts={});pixels=0
heads=json.loads((src/'heads.json').read_text())
for name in ('head','head-shut','headphones'):
    i=QImage(str(src/f'{name}.png'));r=crop(i,name);z=heads['ppu'];i.copy(r).save(str(out/f'{name}.png'));doc['parts'][name]=dict(box=[round(heads['left']+r.x()/z,4),round(heads['top']+r.y()/z,4),round(r.width()/z,4),round(r.height()/z,4)]);pixels+=r.width()*r.height()
for f in sorted(src.glob('*.json')):
    if f.name=='heads.json':continue
    d=json.loads(f.read_text());name=f.stem;doc['pace'][name]=d['fps'];doc['motion'][name]=[];rope=d['kind']=='rope';z=d['ppu']
    for n,at in enumerate(d['frames']):
        key=f'{name}-{n:02d}';i=QImage(str(src/f'{key}.png'))
        if i.isNull():raise SystemExit(f'{key} is missing')
        r=crop(i,key);i=i.copy(r);x,y,w,h=d['left']+r.x()/z,d['top']+r.y()/z,r.width()/z,r.height()/z;at=dict(at)
        if rope:
            i=i.flipped(Qt.Horizontal) if hasattr(i,'flipped') else i.mirrored(True,False);x=-(x+w)+SIDE;y+=DOWN
            at={k:(-v if k=='head-a' else -v+SIDE if k.endswith('-x') else v+DOWN) for k,v in at.items()};at['slack']=HANG.get(name,3.)
        i.save(str(out/f'{key}.webp'),'WEBP',QUALITY);doc['parts'][key]={'box':[round(v,4) for v in (x,y,w,h)],**{k:round(v,3) for k,v in at.items()}};doc['motion'][name].append(key);pixels+=r.width()*r.height()
(out/'parts.json').write_text(json.dumps(doc,separators=(',',':')))
size=sum(f.stat().st_size for f in out.iterdir());print(f'{len(doc["parts"])} pictures, {len(doc["motion"])} moves, {pixels/1e6:.1f} million pixels, {size/1e6:.2f} MB')
