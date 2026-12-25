"""Clothes for the living bodies: the same pixel pattern, cut from soft cloth instead of squares.

Every hat, scarf and pair of glasses is a small pixel pattern. On a body with fur or skin the squares look stuck on, so
here the pattern gets round edges, light from the upper left and a little weave. It is worked out once for a piece and kept."""
import math
from functools import lru_cache
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QColor,QImage,QPainter
Z=8          # dots to one pixel of the pattern, for a hat
PAD=2        # empty pixels around it
def dots(w,h):
    """Larger patterns get fewer dots to a pixel: sewing one takes about a twentieth of a second at most, once."""
    return next((z for most,z in ((160,Z),(300,6),(700,4)) if w*h<=most),3)
@lru_cache(None)
def kernel(sigma,reach,Z):
    """How much each pixel of the pattern counts for the dots inside one pixel."""
    out=[]
    for d in range(Z):
        c=(d+.5)/Z-.5;e=lambda v:.5*(1+math.erf(v/sigma/math.sqrt(2)));out.append([e(n+.5-c)-e(n-.5-c) for n in range(-reach,reach+1)])
    return out
def spread(grid,w,h,ks,reach,Z):
    """A field of the pattern, blurred and enlarged: first along the rows, then down."""
    long=[]
    for y in range(h):
        row=grid[y];line=[]
        if any(row):
            for x in range(w):
                near=[row[x+n] if 0<=x+n<w else 0. for n in range(-reach,reach+1)]
                line+=[sum(a*b for a,b in zip(k,near)) for k in ks] if any(near) else [0.]*Z
        else:line=None
        long.append(line)
    out=[]
    for y in range(h):
        rows=[(n+reach,long[y+n]) for n in range(-reach,reach+1) if 0<=y+n<h and long[y+n]]
        for k in ks:out.append([sum(k[n]*r[x] for n,r in rows) for x in range(w*Z)] if rows else [0.]*(w*Z))
    return out
def grain(x,y):
    """The weave: the same for every piece, and never a pattern the eye can follow."""
    n=(x*374761393+y*668265263)&0xffffffff;n=(n^n>>13)*1274126177&0xffffffff;return ((n^n>>16)&255)/255-.5
def clear(rows,colors):
    """The letters that stand for clear glass: nearly white, with a frame all around."""
    at=lambda x,y:rows[y][x] if 0<=y<len(rows) and 0<=x<len(rows[y]) and colors.get(rows[y][x]) else None
    open_={r for y,row in enumerate(rows) for x,r in enumerate(row) if None in (at(x-1,y),at(x+1,y),at(x,y-1),at(x,y+1))}
    return {k for k in {k for r in rows for k in r} if k not in open_ and colors.get(k) and min(QColor(colors[k]).getRgb()[:3])>225}
def sew(rows,colors,face=False,weave=1.,z=None):
    """The piece as a picture, z dots to a pixel and PAD pixels wider on every side."""
    Z=z or globals()['Z'];FINE,WIDE=kernel(.52,2,Z),kernel(1.25,4,Z);step=max(1,round(Z/4))
    w=max(map(len,rows),default=0);h=len(rows)
    if not w:return None
    tone={k:QColor(c) for k in {k for r in rows for k in r} if (c:=colors.get(k))};W,H=w+2*PAD,h+2*PAD
    at=lambda x,y:rows[y][x] if 0<=y<h and 0<=x<len(rows[y]) and rows[y][x] in tone else None
    cells=[[at(x-PAD,y-PAD) for x in range(W)] for y in range(H)];full=[[1. if k else 0. for k in r] for r in cells]
    shape=spread(full,W,H,FINE,2,Z);hill=spread(full,W,H,WIDE,4,Z);parts=[(c,spread([[1. if q==k else 0. for q in r] for r in cells],W,H,FINE,2,Z)) for k,c in tone.items()]
    glass=clear(rows,colors) if face else ();thin=[.34 if k in glass else 1. for k in tone];rgb=[(c.redF(),c.greenF(),c.blueF()) for c,_ in parts];fields=[f for _,f in parts]
    out=QImage(W*Z,H*Z,QImage.Format_ARGB32);out.fill(0);many=len(fields);wide,high=W*Z,H*Z
    for y in range(high):
        sy=shape[y];hy=hill[y];up=hill[max(0,y-step)];down=hill[min(high-1,y+step)];rowsf=[f[y] for f in fields]
        for x in range(wide):
            s=sy[x]
            if s<.36:continue
            best=second=0.;who=0
            for n in range(many):
                v=rowsf[n][x]
                if v>best:second=best;best=v;who=n
                elif v>second:second=v
            alpha=min(1.,(s-.36)/.12)*thin[who];gx=hy[min(wide-1,x+step)]-hy[max(0,x-step)];gy=down[x]-up[x]
            light=1+1.15*(gx*.62+gy*.95)                        # it swells towards the middle, lit from the upper left
            light*=1-.30*max(0.,1-(s-.36)/.34)**2                 # the turned edge
            light*=1-.16*max(0.,1-(best-second)/.30) if second else 1.   # a seam where two colours meet
            light*=1+weave*(.09*grain(x*4//Z,y*4//Z)+.035*math.sin((x+y)*7.2/Z))
            r,g,b=rgb[who];shine=max(0.,light-1.10)*.55;light=max(.45,min(1.25,light));full_=lambda v:int(255*max(0.,min(1.,v*light+shine)))
            if r+g+b<.45:r,g,b=r+.05,g+.05,b+.06                  # black cloth still shows its folds
            out.setPixel(x,y,int(alpha*255)<<24|full_(r)<<16|full_(g)<<8|full_(b))
    return out.convertToFormat(QImage.Format_ARGB32_Premultiplied)
def lay(p,piece,x,y,face=False):
    """Draw a piece of an outfit where its pixels would be."""
    put(p,piece['rows'],piece['colors'],x,y,piece.setdefault('store',{}),face)
def toy(p,sprite):
    """A loose thing, a ball or a berry: as round as cloth, but smooth."""
    put(p,sprite.rows,sprite.colors,sprite.x,sprite.y,sprite.store,weave=.25)
def put(p,rows,colors,x,y,store,face=False,weave=1.):
    im=store.get('cloth')
    if im is None:im=store['cloth']=sew(rows,colors,face,weave,dots(max(map(len,rows),default=0),len(rows)))
    if im is None:return
    Z=im.width()//(max(map(len,rows))+2*PAD)
    scale=math.sqrt(abs(p.combinedTransform().determinant()));size=max(1,min(Z,math.ceil(scale)))
    small=store.get(('cloth',size))
    if small is None:
        small=im if size==Z else im.scaled(im.width()*size//Z,im.height()*size//Z,Qt.IgnoreAspectRatio,Qt.SmoothTransformation);store['cloth',size]=small
    p.save();p.setRenderHint(QPainter.SmoothPixmapTransform);p.drawImage(QRectF(x-PAD,y-PAD,im.width()/Z,im.height()/Z),small,QRectF(small.rect()));p.restore()
