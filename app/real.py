"""Realistic characters: a rendered picture for each body part, moved by the same springs as the pixel ones.

A character opts in with "parts": "<folder>" in character.json. The folder holds <part>.png and parts.json, which gives
each picture's box in body units (the pixel grid). An arm or a leg is one whole limb, rendered from a 3D model with a
skeleton at every bend of its elbow or knee ("limbs" in parts.json): the app turns the picture of the right bend to the
shoulder's angle, so a limb bends as one piece of flesh, with the very angles kinds.limb uses for its lines. The top of
each limb fades into the body, so it grows out of it instead of being pinned on. The scripts in build/real make them."""
import json,math,re
from collections.abc import Mapping
from collections import OrderedDict
from PySide6.QtCore import QPointF,QRectF,Qt
from PySide6.QtGui import QBrush,QColor,QImage,QImageReader,QLinearGradient,QPainter,QPainterPath,QTransform
def affine(src,dst,turn=False):
    """The even stretch that takes three picture points to three points of the curve, or None if it would turn the
    picture over (unless turn allows it, as a folding wing does) or squash it flat."""
    (u0,v0),(u1,v1),(u2,v2)=src;x0,y0=dst[0].x(),dst[0].y();x1,y1=dst[1].x(),dst[1].y();x2,y2=dst[2].x(),dst[2].y()
    det=(u1-u0)*(v2-v0)-(u2-u0)*(v1-v0);out=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
    if abs(det)<1e-9 or abs(out)<1e-9 or (out*det<=1e-9 and not turn):return None
    m11=((x1-x0)*(v2-v0)-(x2-x0)*(v1-v0))/det;m21=((x2-x0)*(u1-u0)-(x1-x0)*(u2-u0))/det
    m12=((y1-y0)*(v2-v0)-(y2-y0)*(v1-v0))/det;m22=((y2-y0)*(u1-u0)-(y1-y0)*(u2-u0))/det
    return QTransform(m11,m12,m21,m22,x0-m11*u0-m21*v0,y0-m12*u0-m22*v0)
def triangle(q):
    path=QPainterPath(q[0]);path.lineTo(q[1]);path.lineTo(q[2]);path.closeSubpath();return path
class SpriteImages(Mapping):
    """Keep portraits ready, but decode long sprite sequences only as they play."""
    def __init__(self,folder,keys,keep=12,ready=None):
        self.keep=keep
        self.files={k:next((f for f in (folder/f'{k}.webp',folder/f'{k}.png') if f.is_file()),folder/f'{k}.png') for k in keys}
        if any(not path.is_file() for path in self.files.values()):
            raise ValueError('A sprite picture is missing')
        self.frames=OrderedDict()
        self.portraits={k:QImage(str(self.files[k])) for k in ('head','head-shut')};self.portraits.update(ready or {})   # and what came on a sheet
        if any(i.isNull() for i in self.portraits.values()):
            raise ValueError('A sprite portrait is missing')
    def __iter__(self):return iter({**self.files,**self.portraits})
    def __len__(self):return len({**self.files,**self.portraits})
    def __contains__(self,key):return key in self.files or key in self.portraits
    def __getitem__(self,key):
        if key in self.portraits:return self.portraits[key]
        if key in self.frames:
            self.frames.move_to_end(key)
            return self.frames[key]
        image=QImage(str(self.files[key]))
        # A visitor may be finishing a scene while its download is removed.
        if image.isNull():return self.portraits['head']
        self.frames[key]=image
        if len(self.frames)>self.keep:self.frames.popitem(last=False)
        return image


def sheet_frames(folder,sheets,parts):
    """Additional poses packed together. Older versions keep their standalone pictures."""
    if not isinstance(sheets,dict) or len(sheets)>2:
        raise ValueError('Invalid picture sheet count')
    result={}
    remaining=8_000_000
    for name,frames in sheets.items():
        if not re.fullmatch(r'[a-z0-9-]{1,40}',name) or not isinstance(frames,dict) or len(frames)>32:
            raise ValueError('Invalid picture sheet')
        reader=QImageReader(str(folder/f'{name}.png'),b'png')
        size=reader.size()
        if size.isEmpty() or max(size.width(),size.height())>2048:
            raise ValueError('Invalid picture sheet size')
        image=reader.read()
        if image.isNull():raise ValueError('Missing picture sheet')
        for key,spec in frames.items():
            if key in parts or not re.fullmatch(r'[a-z0-9-]{1,40}',key) or not isinstance(spec,dict):
                raise ValueError('Invalid sheet frame')
            rect=spec.get('rect')
            if not isinstance(rect,list) or len(rect)!=4 or not all(type(n) is int for n in rect):
                raise ValueError('Missing sheet frame bounds')
            x,y,w,h=rect
            remaining-=w*h
            if min(x,y)<0 or min(w,h)<=0 or x+w>image.width() or y+h>image.height() or remaining<0:
                raise ValueError('Invalid sheet frame bounds')
            parts[key]=spec
            result[key]=image.copy(x,y,w,h)
    return result


class Parts:
    def __init__(self,folder):
        doc=json.loads((folder/'parts.json').read_text('utf-8'));d=doc['parts']
        # One whole body in every picture (see living.py). It needs more of them than a body put together from parts.
        self.living=doc.get('living')==1;self.upright=self.living and doc.get('upright') is True
        ways=doc.get('between') if isinstance(doc.get('between'),dict) else {}   # pictures for the way from one pose to another: supple.py
        most,moves,long=(720,56,64) if self.living or ways else (160,24,32)
        d={k:v for k,v in list(d.items())[:most] if re.fullmatch(r'[a-z0-9-]{1,40}',k) and isinstance(v,dict)}
        if not {'head','head-shut'}<=d.keys():raise ValueError('A head picture is missing')
        sheets=sheet_frames(folder,doc.get('sheets',{}),d)
        self.box={k:QRectF(*(float(v) for v in d[k]['box'])) for k in d}
        self.length={k:max(.1,float(d[k].get('length',1))) for k in d}
        # Anything else a part says about itself, such as how wide a tail is at its base.
        self.extra={k:{a:float(b) for a,b in d[k].items() if a not in ('box','length') and isinstance(b,(int,float))} for k in d}
        # Clips reference validated local pictures only. They never supply executable trick names.
        self.clips={}
        if 'clips' in doc:
            from sprite_clips import validate
            self.clips=validate(doc['clips'],self.box)
        self.motion={}
        sequences=doc.get('motion')
        if isinstance(sequences,dict):
            for action,frames in list(sequences.items())[:moves]:
                if (re.fullmatch(r'[a-z][a-z-]{0,24}',action) and isinstance(frames,list)
                        and 0<len(frames)<=long and all(isinstance(k,str) and k in d for k in frames)):
                    self.motion[action]=tuple(frames)
        self.between={}
        for way,row in list(ways.items())[:400]:
            ends=tuple(str(way).split('>'))
            if len(ends)==2 and isinstance(row,list) and 0<len(row)<=4 and all(isinstance(k,str) and k in d for k in (*ends,*row)):self.between[ends]=tuple(row)
        number=lambda v,low,high,other:min(high,max(low,float(v))) if isinstance(v,(int,float)) and math.isfinite(v) else other
        self.pace={**dict.fromkeys(self.motion,10.),**{k:number(v,0.,60.,10.) for k,v in dict(doc.get('pace') or {}).items() if k in self.motion}};self.cycle=number(doc.get('cycle'),2.,60.,12.)
        self.painted=self.living and doc.get('face')=='painted'   # a figure painted elsewhere: the notch shows its face as it is
        span=doc.get('reach');self.span=(10.,110.)   # how far down and up the pictures of the aiming arm go, in degrees
        if isinstance(span,list) and len(span)==2:
            low,high=number(span[0],0.,170.,10.),number(span[1],10.,180.,110.)
            if high-low>=10:self.span=(low,high)
        self.eyes=number(doc.get('eyes'),-6.,6.,0.)   # how much lower the eyes are than in the pixel look, in body units: glasses sit there
        self.size=number(doc.get('scale'),1.5,5.,0.)   # pixels to a unit, when a living body needs another size than the pixel look
        self.signed=frozenset(k for k in doc['signed'][:24] if isinstance(k,str) and re.fullmatch(r'[a-z]{1,16}',k)) if isinstance(doc.get('signed'),list) else frozenset()   # activities whose signs (notes, drops of sweat) are in his pictures already
        self.own={}   # what only this character does: a row of its own, with a name people can read
        for key,act in list((doc.get('acts') if isinstance(doc.get('acts'),dict) else {}).items())[:12]:
            if not doc.get('limbs') and str(key).startswith('act-') and key in self.motion and isinstance(act,dict) and isinstance(act.get('title'),str) and act['title'].strip() and self.pace[key]>=1:
                self.own[key]=dict(title=act['title'].strip()[:40],place='floor' if act.get('place')=='floor' else 'rope',big=act.get('big') is True,times=int(number(act.get('times'),1,8,1)))
        self.breathing=frozenset(k for row,keys in self.motion.items() if row in ('rest','sway') or row in self.own for k in keys)   # his breath and his weight are painted in here: supple.py
        self.painted_in=self.breathing-(frozenset(self.motion.get('sway',()))-frozenset(self.motion.get('rest',())))   # dragged to the side he still breathes there
        self.neighbours=frozenset(pair for (a,b),row in self.between.items() for x,y in zip((a,*row),(*row,b)) for pair in ((x,y),(y,x)))   # neighbours: one follows the other without a fade
        self.home={k:self.motion[to][0] for row,to in (('walk','walk'),('sway','rest'),('rest','rest')) for k in self.motion.get(row,())} if 'rest' in self.motion else {}
        self.home.update((k,row[0]) for name,row in self.motion.items() if name.startswith('held-') for k in row)   # a way that starts in the first picture of the rest or of the walk is good for all of them
        self.slow=frozenset(k for name,row in self.motion.items() if name.startswith('held-') for k in row)   # a pose somebody holds for long: only the cloth moves, and one picture melts into the next
        if self.living and not {'hang','idle'}<=self.motion.keys():raise ValueError('A body needs a way to hang and to stand')
        if self.living:self.raw=SpriteImages(folder,d,96)
        elif self.clips and not sheets and not doc.get('limbs') and 'frame-01' in d:
            self.raw=SpriteImages(folder,d,48 if ways else 12)
        elif ways and not doc.get('limbs'):self.raw=SpriteImages(folder,[k for k in d if k not in sheets],64,sheets)
        else:
            self.raw={k:sheets[k] if k in sheets else QImage(str(folder/f'{k}.png')) for k in d}
            if any(i.isNull() for i in self.raw.values()):raise ValueError('A part picture is missing')
        self.rigs={}
        for k,r in dict(doc.get('limbs') or {}).items():
            step,count=int(r['step']),int(r['count'])
            if not (re.fullmatch(r'[a-z0-9-]{1,30}',k) and 1<=step<=90 and 1<=count<=40 and all(f'{k}-{n*step:03d}' in self.box for n in range(count))):continue
            self.rigs[k]=dict(step=step,count=count,upper=max(.1,float(r['upper'])))
            f0,f1=(float(v) for v in r.get('fade') or (0,0))
            if f1>f0:
                for n in range(count):self.fade(f'{k}-{n*step:03d}',f0,f1)
        self.cache={};self.shading=False
    def can(self,*names):
        """Whether every one of these parts has a picture, or a set of them for a limb that bends."""
        return all(k in self.box or k in self.rigs for k in names)
    def prop(self,name):
        key='prop-'+name
        if key in self.raw:return PropPicture(self,key)
    def way(self,a,b):
        """The pictures painted for the way from a to b."""
        return self.between.get((a,b)) or self.between.get((self.home.get(a,a),self.home.get(b,b)),())
    def point(self,part,name):
        attrs=self.extra.get(part,{})
        x,y=attrs.get(name+'-x'),attrs.get(name+'-y')
        if all(v is not None and math.isfinite(v) and abs(v)<=32 for v in (x,y)):
            return x,y
    def fade(self,k,f0,f1):
        """Clears the top of a limb softly, from fully clear at f0 to solid at f1 below its joint, so it blends into the body."""
        b=self.box[k];i=self.raw[k].convertToFormat(QImage.Format_ARGB32_Premultiplied);h=i.height()/b.height();g=QLinearGradient(0,(f0-b.y())*h,0,(f1-b.y())*h)
        g.setColorAt(0,QColor(0,0,0,0));g.setColorAt(1,QColor(0,0,0,255));q=QPainter(i);q.setCompositionMode(QPainter.CompositionMode_DestinationIn);q.fillRect(i.rect(),QBrush(g));q.end();self.raw[k]=i
    def image(self,k,px,dark):
        """The picture scaled close to the size it is drawn at, in small steps, so it stays sharp without shimmering."""
        raw=self.raw[k];w=max(8,min(raw.width(),math.ceil(px/6)*6));key=(k,w,dark);i=self.cache.get(key)
        if i is None:
            i=raw.scaledToWidth(w,Qt.SmoothTransformation).convertToFormat(QImage.Format_ARGB32_Premultiplied)
            if dark:
                # The far arm and leg sit in the body's shade.
                q=QPainter(i);q.setCompositionMode(QPainter.CompositionMode_SourceAtop);q.fillRect(i.rect(),QColor(8,26,30,60));q.end()
            if len(self.cache)>400:self.cache.clear()
            self.cache[key]=i
        return i
    def blur(self,k):
        """A soft dark copy of a part: the shade it throws. Made small and drawn large, which blurs it."""
        key=(k,'shade');i=self.cache.get(key)
        if i is None:
            b=self.box[k];i=self.raw[k].scaled(max(4,round(b.width()*2.2)),max(4,round(b.height()*2.2)),Qt.IgnoreAspectRatio,Qt.SmoothTransformation).convertToFormat(QImage.Format_ARGB32_Premultiplied)
            q=QPainter(i);q.setCompositionMode(QPainter.CompositionMode_SourceIn);q.fillRect(i.rect(),QColor(6,28,22));q.end();self.cache[key]=i
        return i
    def draw(self,p,k,dark=False):
        b=self.box[k]
        if self.shading:p.drawImage(b,self.blur(k));return
        t=p.transform();d=p.device();ratio=d.devicePixelRatioF() if d else 1.
        p.drawImage(b,self.image(k,b.width()*math.hypot(t.m11(),t.m12())*ratio,dark))
    def cast(self,p,draw,dx=.6,dy=.85,strength=.42):
        """The shade parts in front throw on what is already drawn behind them, and nowhere else. The light comes from the upper left, as in the renders."""
        p.save();p.setCompositionMode(QPainter.CompositionMode_SourceAtop);p.setOpacity(strength);p.translate(dx,dy);self.shading=True
        try:draw()
        finally:self.shading=False;p.restore()
    def bone(self,p,x,y,angle,length,k,dark=False):
        """One picture hanging from (x, y) at the rig's angle: 0 points down, 90 points along +x."""
        p.save();p.translate(x,y);p.rotate(-angle);p.scale(1,length/self.length[k]);self.draw(p,k,dark);p.restore()
    def limb(self,p,x,y,a,b,upper,k,dark=False):
        """A whole arm or leg from its shoulder or hip at (x, y): the upper part at angle a, the lower at angle b, the upper
        part `upper` long. The picture of the nearest bend is turned to a and sized to fit; a bend the other way is the
        same picture mirrored."""
        r=self.rigs[k];bend=(b-a+180)%360-180;n=min(r['count']-1,round(abs(bend)/r['step']));z=upper/r['upper']
        p.save();p.translate(x,y);p.rotate(-a);p.scale(-z if bend<0 else z,z);self.draw(p,f'{k}-{n*r["step"]:03d}',dark);p.restore()
    def bend(self,p,k,pts):
        """Bends a straight picture along a curve, its top at pts[0] and its bottom at pts[-1], slice by slice.
        Each slice is two triangles, each stretched evenly onto corners it shares with its neighbours, so the picture
        stays in one piece and nothing streaks however tight the curl."""
        b=self.box[k];t=p.transform();d=p.device();ratio=d.devicePixelRatioF() if d else 1.;i=self.image(k,b.width()*math.hypot(t.m11(),t.m12())*ratio,False)
        n=len(pts)-1;W,H=i.width(),i.height();rims=[]
        for j,q in enumerate(pts):
            # Square to the curve, judged over a few points either side, so a tight curl does not fan the slices out.
            a,c=pts[max(0,j-2)],pts[min(n,j+2)];dx,dy=c.x()-a.x(),c.y()-a.y();l=math.hypot(dx,dy) or 1;nx,ny=dy/l,-dx/l
            rims.append((QPointF(q.x()+nx*b.x(),q.y()+ny*b.x()),QPointF(q.x()+nx*b.right(),q.y()+ny*b.right())))
        aa=p.testRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.Antialiasing,False);p.setRenderHint(QPainter.SmoothPixmapTransform)
        for j in range(n):
            y0,y1=H*j/n,H*(j+1)/n;A,B,C,D=rims[j][0],rims[j][1],rims[j+1][1],rims[j+1][0]
            for src,dst in ((((0,y0),(W,y0),(0,y1)),(A,B,D)),(((W,y0),(W,y1),(0,y1)),(B,C,D))):
                m=affine(src,dst)
                if m is None:continue  # folded over on the inside of a curl: the neighbours cover it
                p.save();p.setTransform(t);p.setClipPath(triangle(dst),Qt.IntersectClip);p.setTransform(m*t)
                p.drawImage(QRectF(0,y0-1,W,y1-y0+2),i,QRectF(0,y0-1,W,y1-y0+2));p.restore()
        p.setRenderHint(QPainter.Antialiasing,aa)
    def warp(self,p,k,rest,now,tris,dark=False):
        """Stretches a picture so that its points `rest` (body units, where they are in the picture) land on `now`, one
        triangle at a time: a wing that opens and folds. A triangle may turn over, as the far side of a wing does."""
        b=self.box[k];t=p.transform();d=p.device();ratio=d.devicePixelRatioF() if d else 1.;i=self.image(k,b.width()*math.hypot(t.m11(),t.m12())*ratio,dark)
        W,H=i.width(),i.height();src=[((x-b.x())/b.width()*W,(y-b.y())/b.height()*H) for x,y in rest]
        aa=p.testRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.Antialiasing,False);p.setRenderHint(QPainter.SmoothPixmapTransform)
        for a,c,e in tris:
            q=(now[a],now[c],now[e]);m=affine((src[a],src[c],src[e]),q,True)
            if m is None:continue
            cx,cy=sum(v.x() for v in q)/3,sum(v.y() for v in q)/3
            grow=[QPointF(v.x()+(v.x()-cx)*.05,v.y()+(v.y()-cy)*.05) for v in q]  # a hair larger, so no seam shows between triangles
            p.save();p.setTransform(t);p.setClipPath(triangle(grow),Qt.IntersectClip);p.setTransform(m*t);p.drawImage(QRectF(0,0,W,H),i);p.restore()
        p.setRenderHint(QPainter.Antialiasing,aa)
    def segment(self,p,a,b,k,dark=False):
        """A straight picture from point a to point b, stretched to fit: a leg's segment, an arm, a stick."""
        dx,dy=b[0]-a[0],b[1]-a[1];self.bone(p,a[0],a[1],math.degrees(math.atan2(dx,dy)),math.hypot(dx,dy) or .01,k,dark)
    def tail(self,p,path,n=18):
        """The rendered tail, straight from base to tip, bent along the tail's curve."""
        self.bend(p,'tail',[path.pointAtPercent(j/n) for j in range(n+1)])
class PropPicture:
    """A held prop with a picture-space handle."""
    def __init__(self,parts,key):
        self.parts,self.key=parts,key
        rect=parts.box[key]
        self.x,self.y,self.w,self.h=rect.x(),rect.y(),rect.width(),rect.height()
        self.anchor=parts.point(key,'handle') or (rect.center().x(),rect.center().y())
    def point(self,name):return self.parts.point(self.key,name)
    def draw(self,p):
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        self.parts.draw(p,self.key)

class Picture:
    """A part's picture standing in for its pixel sprite, in the same place and at the same size: for a nose or a head
    that comes off and flies loose."""
    def __init__(self,parts,k,sprite):self.parts,self.k=parts,k;self.x,self.y,self.w,self.h=sprite.x,sprite.y,sprite.w,sprite.h
    def draw(self,p,swap=None):p.setRenderHint(QPainter.SmoothPixmapTransform);self.parts.draw(p,self.k)
