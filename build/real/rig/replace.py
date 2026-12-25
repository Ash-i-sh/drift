"""Puts newly rendered rows of Moko in the place of the old ones and leaves everything else in his folder as it is.

    python build/real/rig/replace.py RENDERS PARTS row ...      RENDERS from moves.py (render); PARTS is characters/moko/parts

It also measures the run: a foot on the floor must go back exactly as fast as the floor goes by, or he slides."""
import os,sys,json;os.environ['QT_QPA_PLATFORM']='offscreen'
from pathlib import Path
from PySide6.QtCore import Qt,QRect
from PySide6.QtGui import QImage,QGuiApplication
app=QGuiApplication([]);src,out=map(Path,sys.argv[1:3]);rows=sys.argv[3:];SIDE,DOWN=-4.6,2.5;QUALITY=88;HANG=dict(climb=26.);LOOP=4.6*5.2;FOOT=9.85
def crop(image,name):
    """The part of a picture that has anything in it, and it must not touch the edge."""
    i=image.convertToFormat(QImage.Format_Alpha8);w,h,step=i.width(),i.height(),i.bytesPerLine();data=bytes(i.constBits());full=[y for y in range(h) if max(data[y*step:y*step+w])>4];y0,y1=full[0],full[-1]
    band=[data[y*step:y*step+w] for y in range(y0,y1+1)];cols=[x for x in range(w) if max(r[x] for r in band)>4];x0,x1=cols[0],cols[-1]
    if x0==0 or y0==0 or x1==w-1 or y1==h-1:raise SystemExit(f'{name} is cut off at the edge')
    x0,y0=max(0,x0-1),max(0,y0-1);return QRect(x0,y0,min(w-1,x1+1)-x0+1,min(h-1,y1+1)-y0+1)
def soles(i,x,y,z):
    """Where the picture touches the floor: from left to right, in body units, or nothing in the air."""
    a=i.convertToFormat(QImage.Format_Alpha8);w,h,step=a.width(),a.height(),a.bytesPerLine();data=bytes(a.constBits());low=round((FOOT-.35-y)*z);seen=[n for n in range(w) if any(data[r*step+n]>150 for r in range(max(0,low),h))];return (x+seen[0]/z,x+seen[-1]/z) if seen else None
doc=json.loads((out/'parts.json').read_text('utf-8'))
for name in rows:
    d=json.loads((src/f'{name}.json').read_text());rope=d['kind']=='rope';z=d['ppu'];kind=doc['motion'][name];floor=[]
    for key in kind:doc['parts'].pop(key);(out/f'{key}.webp').unlink()
    doc['pace'][name]=d['fps'];doc['motion'][name]=[]
    for n,at in enumerate(d['frames']):
        key=f'{name}-{n:02d}';i=QImage(str(src/f'{key}.png'))
        if i.isNull():raise SystemExit(f'{key} is missing')
        r=crop(i,key);i=i.copy(r);x,y,w,h=d['left']+r.x()/z,d['top']+r.y()/z,r.width()/z,r.height()/z;at=dict(at)
        if rope:
            i=i.flipped(Qt.Horizontal) if hasattr(i,'flipped') else i.mirrored(True,False);x=-(x+w)+SIDE;y+=DOWN
            at={k:(-v if k=='head-a' else -v+SIDE if k.endswith('-x') else v+DOWN) for k,v in at.items()};at['slack']=HANG.get(name,3.)
        else:floor.append(soles(i,x,y,z))
        i.save(str(out/f'{key}.webp'),'WEBP',QUALITY);doc['parts'][key]={'box':[round(v,4) for v in (x,y,w,h)],**{k:round(v,3) for k,v in at.items()}};doc['motion'][name].append(key)
    print(f'{name}: {len(kind)} pictures before, {len(doc["motion"][name])} now')
    if name=='walk':
        want=LOOP/len(floor);steps=[(a[0]-b[0],a[1]-b[1]) for a,b in zip(floor,floor[1:]) if a and b and abs(a[0]-b[0])<4];print(f'the floor goes by {want:.2f} units a picture, the heel on it',' '.join(f'{v:.2f}' for v,_ in steps),'| the toes',' '.join(f'{v:.2f}' for _,v in steps),f'| in the air {sum(a is None for a in floor)} of {len(floor)}')
(out/'parts.json').write_text(json.dumps(doc,separators=(',',':')),'utf-8')
