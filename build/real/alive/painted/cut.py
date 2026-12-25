"""Cuts one painting into the few layers that have to pass over each other, and paints in what they hid.

Nothing is cut by hand along an outline. The description file gives joints and a few strokes; every pixel goes to the
stroke it reaches first when colour edges are hard to cross. Hidden areas are mirrored along the limb, smoothed, or
painted from the rest of the same painting."""
import hashlib,heapq,json,math,os,pickle
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
CUTS=b'3'   # raise it when the cutting itself changes: what has been cut is kept by this, the description and the painting
LIMBS={'arm':('sh','el','wr','ha'),'leg':('hip','kn','an','to')}
BONES={'arm':('upper','fore','hand'),'leg':('thigh','shin','foot')}
def find(folder,name):
    """The file of a picture: a path, or a name in the folder of the character with .png or .webp."""
    for f in (Path(name),Path(folder)/name,Path(folder)/f'{name}.png',Path(folder)/f'{name}.webp'):
        if f.is_file():return f
    raise FileNotFoundError(f'no picture {name} in {folder}')

def load(path):
    a=np.asarray(Image.open(path).convert('RGBA'),np.float32)/255
    a=a.copy();a[a[...,3]<.024]=0;return a

def blur(a,s):
    if s<=0:return a
    r=int(math.ceil(s*3));k=np.exp(-.5*(np.arange(-r,r+1)/s)**2);k=(k/k.sum()).astype(np.float32);out=a
    for ax in (0,1):
        pad=[(0,0)]*a.ndim;pad[ax]=(r,r);b=np.pad(out,pad,'edge');n=out.shape[ax];acc=0
        for i,w in enumerate(k):acc=acc+w*np.take(b,np.arange(i,i+n),axis=ax)
        out=acc
    return out

def main_piece(m):
    """Only the pieces of a mask that are at least an eighth of the largest: crumbs of a neighbour do not go along with a limb."""
    left=set(zip(*np.nonzero(m)));pieces=[]
    while left:
        q=[left.pop()];got=[q[0]]
        while q:
            y,x=q.pop()
            for v in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
                if v in left:left.remove(v);q.append(v);got.append(v)
        pieces.append(got)
    out=np.zeros_like(m);big=max(map(len,pieces),default=0)
    for g in pieces:
        if len(g)*8>=big:ys,xs=zip(*g);out[list(ys),list(xs)]=True
    return out

def polygon(shape,pts,grow=0):
    im=Image.new('L',(shape[1]*4,shape[0]*4));ImageDraw.Draw(im).polygon([(x*4+2,y*4+2) for x,y in pts],fill=255)
    m=np.asarray(im.resize((shape[1],shape[0]),Image.BOX),np.float32)/255
    return m

def dilate(m,n):
    m=m.copy()
    for i in range(n):
        q=m.copy();q[1:]|=m[:-1];q[:-1]|=m[1:];q[:,1:]|=m[:,:-1];q[:,:-1]|=m[:,1:]
        if i%2:q[1:,1:]|=m[:-1,:-1];q[:-1,:-1]|=m[1:,1:];q[1:,:-1]|=m[:-1,1:];q[:-1,1:]|=m[1:,:-1]
        m=q
    return m

def line(pts):
    out=[]
    for (x,y),(u,v) in zip(pts,pts[1:]):
        n=max(1,int(max(abs(u-x),abs(v-y))));out+=[(x+(u-x)*i/n,y+(v-y)*i/n) for i in range(n+1)]
    return out

def segment(rgba,seeds):
    """Every solid pixel to the seed that is nearest when colour edges count as distance."""
    h,w=rgba.shape[:2];solid=rgba[...,3]>.02;c=blur(rgba[...,:3]*rgba[...,3:],.5);names=list(seeds)
    dist=np.full((h,w),1e9);lab=np.full((h,w),-1,np.int16);heap=[]
    for i,n in enumerate(names):
        for x,y in seeds[n]:
            x,y=int(round(x)),int(round(y))
            if 0<=x<w and 0<=y<h and solid[y,x]:dist[y,x]=0;lab[y,x]=i;heapq.heappush(heap,(0.,y,x))
    C=c.tolist();S=solid.tolist();D=dist.tolist();L=lab.tolist()
    while heap:
        d,y,x=heapq.heappop(heap)
        if d>D[y][x]:continue
        a=C[y][x]
        for dy,dx,s in ((0,1,1.),(1,0,1.),(0,-1,1.),(-1,0,1.),(1,1,1.42),(1,-1,1.42),(-1,1,1.42),(-1,-1,1.42)):
            v,u=y+dy,x+dx
            if 0<=v<h and 0<=u<w and S[v][u]:
                b=C[v][u];e=(a[0]-b[0])**2+(a[1]-b[1])**2+(a[2]-b[2])**2
                n=d+s*(.04+3*math.sqrt(e))
                if n<D[v][u]:D[v][u]=n;L[v][u]=L[y][x];heapq.heappush(heap,(n,v,u))
    lab=np.array(L)
    for _ in range(2):   # take off single pixels that stick out
        votes=np.stack([blur((lab==i).astype(np.float32),.9) for i in range(len(names))]);best=votes.argmax(0);lab=np.where(solid,best,-1)
    return {n:lab==i for i,n in enumerate(names)}

def smooth_fill(rgb,known,hole):
    """The hole takes the colours of its rim, evenly."""
    out=rgb.copy();ys,xs=np.nonzero(hole)
    if not len(ys):return out
    k=(known&~hole);w=k.astype(np.float32);acc=blur(rgb*w[...,None],6);ww=blur(w,6)[...,None];first=acc/np.maximum(ww,1e-4);out[hole]=first[hole]
    area=known|hole
    for _ in range(300):
        s=np.zeros_like(out);n=np.zeros(out.shape[:2],np.float32)
        for ax,d in ((0,1),(0,-1),(1,1),(1,-1)):
            m=np.roll(area,d,ax);s+=np.roll(out,d,ax)*m[...,None];n+=m
        new=s/np.maximum(n,1)[...,None];out[hole]=new[hole]
    return out

def patch_fill(rgb,known,hole,size=9,seed=3,only=None):
    """Paints the hole with small pieces of the same painting, from the rim inward, each fitted to what is there already."""
    r=size//2;out=rgb.copy();h,w=hole.shape;known=known&~hole;todo=hole.copy();keep=~hole
    if not todo.any():return out
    out[~known]=0
    P=lambda a,y,x:a[y-r:y+r+1,x-r:x+r+1]
    good=known.astype(np.uint8);c=np.cumsum(np.cumsum(np.pad(good,((1,0),(1,0))),0),1)
    full=np.zeros((h,w),bool);full[r:h-r,r:w-r]=(c[size:,size:]-c[:-size,size:]-c[size:,:-size]+c[:-size,:-size])[:h-2*r,:w-2*r]==size*size
    cy,cx=np.nonzero(full)
    ty,tx=np.nonzero(todo);near=(cy>ty.min()-50)&(cy<ty.max()+50)
    if only is not None:near=only[cy,cx]
    cy,cx=cy[near],cx[near]
    if len(cy)<20:return smooth_fill(rgb,known,hole)
    if len(cy)>5000:i=np.random.default_rng(seed).choice(len(cy),5000,False);cy,cx=cy[i],cx[i]
    lib=np.stack([P(out,y,x) for y,x in zip(cy,cx)]).reshape(len(cy),-1).astype(np.float32);conf=known.astype(np.float32)
    while todo.any():
        rim=todo&dilate(~todo&(conf>0),1);ys,xs=np.nonzero(rim)
        if not len(ys):break
        g=blur(out.mean(-1),.8);best=(-1,0,0)
        for y,x in zip(ys,xs):
            if y<r or x<r or y>=h-r or x>=w-r:continue
            m=P(conf,y,x);v=m.sum()/m.size;q=P(g,y,x)[m>0];s=v*(.05+q.std() if len(q) else .05)
            if s>best[0]:best=(s,y,x)
        s,y,x=best
        if s<0:out=smooth_fill(out,~todo&(conf>0),todo);break
        m=(P(conf,y,x)>0);mm=np.repeat(m[...,None],3,-1).reshape(-1).astype(np.float32);t=P(out,y,x).reshape(-1)
        d=((lib-t)**2*mm).sum(1)/mm.sum()+((cy-y)/60.)**2*.02+((cx-x)/120.)**2*.02;j=int(d.argmin());piece=lib[j].reshape(size,size,3)
        t=P(todo,y,x);o=P(out,y,x);o[t]=piece[t];q=P(conf,y,x);q[t]=m.mean()*.95;t[:]=False
    out[keep]=rgb[keep];return out

def reflect(tex,alpha,cut,tip,length,band=12.,half=30.):
    """Runs a limb on past the place where it goes under something, by mirroring a short band of it there."""
    h,w=alpha.shape;c=np.array(cut,float);d=c-np.array(tip,float);d/=np.hypot(*d);n=np.array([-d[1],d[0]])
    at=lambda s,t:alpha[min(h-1,max(0,int(round(c[1]+d[1]*s+n[1]*t)))),min(w-1,max(0,int(round(c[0]+d[0]*s+n[0]*t))))]
    ends=[]
    for way in (-1,1):
        t=0
        while t<half and max(at(-2,way*(t+1)),at(-2-band/2,way*(t+1)))>.4:t+=1
        ends.append(way*t)
    yy,xx=np.mgrid[0:h,0:w];sx,sy=xx-c[0],yy-c[1];s=sx*d[0]+sy*d[1];t=sx*n[0]+sy*n[1]
    m=(s>-1.5)&(s<length)&(t>ends[0]-1.5)&(t<ends[1]+1.5);ys,xs=np.nonzero(m);ss=s[m];k=np.abs(((ss+band)%(2*band))-band)
    px=np.clip(np.round(xs-d[0]*(ss+k+2)).astype(int),0,w-1);py=np.clip(np.round(ys-d[1]*(ss+k+2)).astype(int),0,h-1)
    out=tex.copy();a=alpha.copy();got=alpha[py,px];keep=got>a[ys,xs]
    out[ys[keep],xs[keep]]=tex[py[keep],px[keep]];a[ys[keep],xs[keep]]=got[keep];return out,a

def clean(rgb,own,other):
    """Along the line where a limb touches something else its rim may carry the other colour. Such pixels take the limb's own."""
    near=own&dilate(other,2);inside=own&~dilate(~own,2)
    if inside.sum()<60:return rgb
    v=rgb[inside];mu=v.mean(0);cov=np.cov(v.T)+np.eye(3)*4e-4;q=rgb[near]-mu;far=np.einsum('ij,jk,ik->i',q,np.linalg.inv(cov),q)>9
    hole=np.zeros_like(own);ys,xs=np.nonzero(near);hole[ys[far],xs[far]]=True;return smooth_fill(rgb,own&~hole,hole)

AT=dict(root='hips',waist='belly',chest='ribs')   # a joint said where a bone is meant
class Painting:
    """One painting: joints and boxes in body units, and its layers from back to front."""
    def __init__(self,name,d,folder,box):
        self.name=name;self.folder=str(folder);self.d=d=json.loads(json.dumps(d));d['order']=list(dict.fromkeys(d['order']));self.rgba=load(find(folder,d.get('picture',name)));h,w=self.rgba.shape[:2];z=d.get('scale',1.);self.ppu=w/box[2]/z;self.org=np.array([box[0]+box[2]*(1-z)/2,box[1]+box[3]*(1-z)],float);self.size=(w,h);self.box=box   # a painting that was drawn too small grows from its soles
        self.layers={};self.cut();self.back()
        if 'mirror_head' in d:self.mirror_head(*d['mirror_head'])
        self.J={k:self.unit(v) for k,v in d['joints'].items()}
    def shift(self,by):
        self.org=self.org+np.asarray(by,float);self.J={k:self.unit(v) for k,v in self.d['joints'].items()}
    def twin(self,name):
        """The same painting seen in a mirror, with everything that is said about it. Near and far keep their names."""
        q=object.__new__(Painting);w,h=self.size;q.name=name;q.folder=self.folder;q.size=self.size;q.ppu=self.ppu;q.org=np.array([-(self.org[0]+w/self.ppu),self.org[1]]);q.box=[-self.box[0]-self.box[2],*self.box[1:]]
        q.rgba=self.rgba[:,::-1];q.labels={k:v[:,::-1] for k,v in self.labels.items()};q.layers={k:(t[:,::-1],a[:,::-1]) for k,(t,a) in self.layers.items()};q.behind={k:t[:,::-1] for k,t in self.behind.items()};d=q.d=json.loads(json.dumps(self.d));f=lambda v:[w-v[0],*v[1:]];d['joints']={k:f(v) for k,v in d['joints'].items()}
        for c in d.get('chains',{}).values():c['pts']=[f(v) for v in c['pts']]
        for c in [d.get('skirt'),*d.get('cloths',{}).values()]:
            if c:c['top']=[f(v) for v in c['top']];c['hem']=[f(v) for v in c['hem']]
        for c in d.get('pieces',{}).values():c['pivot'],c['tip']=f(c['pivot']),f(c['tip'])
        if 'eyes' in d:d['eyes']={k:[w-x,y,rx,ry,-an] for k,(x,y,rx,ry,an) in d['eyes'].items()}
        for k in ('iris','mouth'):
            if k in d:d[k]=[f(v) for v in d[k]]
        if 'points' in d:d['points']={n:f(v) for n,v in d['points'].items()}
        if 'dome' in d:d['dome']=f(d['dome'])
        if 'sole' in d:d['sole']={k:[f(v) for v in s] for k,s in d['sole'].items()}
        d['turned']=not d.get('turned',False);q.J={k:q.unit(v) for k,v in d['joints'].items()};q.keep,q.id,q.k,q.key=self.keep,self.id,self.k,self.key+'m';return q
    def faces_left(self):return bool(self.d.get('turned',False))!=(self.d.get('looks')=='left')
    def mirror_head(self,at,down=0.):
        """The head looks the other way: its layer is turned over at a line through the neck, with everything that is said about it."""
        d=self.d=json.loads(json.dumps(self.d));w,h=self.size;wide=max(w,int(2*at)+2);grow=lambda a:np.pad(a,((0,0),(0,wide-w))+((0,0),)*(a.ndim-2));self.rgba=grow(self.rgba);self.labels={k:grow(v) for k,v in self.labels.items()}
        self.layers={k:(grow(t),grow(a)) for k,(t,a) in self.layers.items()};n=int(round(2*at));x=n-1-np.arange(wide);ok=(x>=0)&(x<wide);t,a=self.layers['head'];T,A=np.zeros_like(t),np.zeros_like(a);T[:,ok]=t[:,x[ok]];A[:,ok]=a[:,x[ok]];self.layers['head']=(T,A)
        self.size=(wide,h);f=lambda q:[n-q[0],q[1]];neck=d['joints']['head'];d['joints']['crown']=f(d['joints']['crown']);d['joints']['head']=f(neck)
        for c in d.get('chains',{}).values():
            if c['at']=='head':c['pts']=[f(q) for q in c['pts']]
        d['eyes']={} if 'eyes' not in d else {k:[n-x_,y,rx,ry,-an] for k,(x_,y,rx,ry,an) in d['eyes'].items()};d['turned']=True
        for k in ('iris',):
            if k in d:d[k]=[[n-q[0],*q[1:]] for q in d[k]]
        d['dome']=[n-d['dome'][0],*d['dome'][1:]]
        for c in d.get('pieces',{}).values():
            if c.get('at','head')=='head':c['pivot'],c['tip']=f(c['pivot']),f(c['tip'])
        if 'mouth' in d:d['mouth']=[f(q) for q in d['mouth']]
    def unit(self,p):return np.asarray(p,float)/self.ppu+self.org
    def home(self,at,layer=None):
        """The layer a loose part is painted on: what it says itself, else the one of the bone it hangs on."""
        if layer:return layer
        order=self.d['order']
        if at=='head':return 'head' if 'head' in order else 'body'
        for kind,names in BONES.items():
            for s in 'nf':
                if at in [f'{n}.{s}' for n in names] and f'{kind}.{s}' in order:return f'{kind}.{s}'
        return at if at in order else 'body'
    def chains(self):
        """Name, points in units, kind, the bone it hangs on and its layer. A skirt is a row of chains from the waist to the hem;
        "cloths" are more of them: a cape, a coat, a sleeve. Each has a name of its own."""
        out=[(n,[self.unit(q) for q in c['pts']],c['kind'],AT.get(c['at'],c['at']),self.home(c['at'],c.get('layer'))) for n,c in self.d.get('chains',{}).items()]
        cloths={**({'skirt':self.d['skirt']} if self.d.get('skirt') else {}),**self.d.get('cloths',{})}
        for name,s in cloths.items():
            a,b=(self.unit(q) for q in s['top']);m=len(s['hem'])-1;at=s.get('at','hips');at=AT.get(at,at);k_=s.get('rows',3)
            for i,h in enumerate(s['hem']):
                t=a+(b-a)*i/m;h=self.unit(h);out.append((f'{name}{i}',[t+(h-t)*k/k_ for k in range(k_+1)],s.get('kind',name if name in ('skirt','cape','coat') else 'skirt'),at,self.home(at,s.get('layer'))))
        return out
    def kind(self,name):return next((c[2] for c in self.chains() if c[0]==name),'')
    def pieces(self):
        """Stiff parts that turn about a pivot: a jaw, a hat, a visor. Name: pivot, tip, bone, layer, radius."""
        return {n:(self.unit(c['pivot']),self.unit(c['tip']),c.get('at','head'),n if n in self.d['order'] else self.home(c.get('at','head'),c.get('layer')),c.get('radius',1.2)) for n,c in self.d.get('pieces',{}).items()}
    def back(self):
        """What the body and the head look like from behind, for a full turn: the same painting with the places named in "back"
        painted over. "back": {"head": [{"poly": [...], "from": [...]}], "body": [...]}."""
        self.behind={}
        for n,fills in self.d.get('back',{}).items():
            tex,al=self.layers[n];tex=tex.copy();a=self.rgba.shape[:2]
            for f in fills:
                hole=dilate(polygon(a,f['poly'])>.5,1)&(al>.02);src=polygon(a,f['from'])>.5
                tex=patch_fill(tex,(al>.6)&~hole,hole,size=f.get('size',11),only=src) if f.get('how','patch')=='patch' else smooth_fill(tex,(al>.6)&src&~hole,hole)
                if f.get('shade',1.)!=1.:m=blur(hole.astype(np.float32),2.)[...,None];tex=tex*(1-m*(1-f['shade']))
            self.behind[n]=tex
    def cut(self):
        d=self.d;im=self.rgba
        for poly in d.get('erase',()):im[...,3]*=1-polygon(im.shape[:2],poly)
        im[im[...,3]<3/255]=0;order=d['order'];j=d['joints'];seeds={n:[] for n in order if n!='over'}
        for n in seeds:
            kind,_,side=n.partition('.')
            if kind in LIMBS:
                chain=[j[f'{k}.{side}'] for k in LIMBS[kind]];start=1 if kind=='arm' else 2
                if d.get('extend',{}).get(n):chain=[d['extend'][n][0]]+chain[start:]
                else:chain=chain[start:]
                seeds[n]+=line(chain)
            for s in d.get('strokes',{}).get(n,()):seeds[n]+=line(s)
        for n,v in seeds.items():
            if not v and not d.get('areas',{}).get(n):print(f'{self.name}: layer {n} has no stroke, it will be empty')
        for n,polys in d.get('areas',{}).items():   # what surely belongs to a layer, as patches; one that is named later wins
            for poly in polys:
                ys,xs=np.nonzero(polygon(im.shape[:2],poly)>.5);got=set(zip(xs.tolist(),ys.tolist()))
                for k in seeds:seeds[k]=[q for q in seeds[k] if (int(round(q[0])),int(round(q[1]))) not in got]
                seeds[n]+=list(got)
        self.labels=lab={n:m if n in d.get('crumbs',()) else main_piece(m) for n,m in segment(im,seeds).items()};a=im[...,3];rgb=im[...,:3].copy();solid=a>.02
        rgb=np.where((a>.02)[...,None],rgb,smooth_fill(rgb,a>.5,dilate(solid,4)&(a<=.5)))
        for n in order:
            if n=='over':
                m=np.minimum(polygon(a.shape,d['over']),lab['body']);self.layers[n]=(rgb,a*blur(m.astype(np.float32),.6));continue
            above=np.zeros_like(solid)
            for m in order[order.index(n)+1:]:
                if m!='over':above|=lab[m]
            other=np.zeros_like(solid)
            for m in lab:
                if m!=n:other|=lab[m]
            tex=clean(rgb,lab[n],other) if n not in ('body','head') else rgb;done=np.zeros_like(solid);m=blur(lab[n].astype(np.float32),.6);al=a*np.clip(m*1.15,0,1);seen=lab[n]
            for f in d.get('share',{}).get(n,()):   # pixels of a neighbour that this layer has as well, running out softly: both sides of a joint show the same cloth or skin
                q=polygon(a.shape,f['poly'])*solid;w=f.get('soft',.6);al=np.maximum(al,a*np.clip(blur(q.astype(np.float32),w)*(1.15 if w<1 else 1.),0,1));seen=seen|(q>.5)
                if n not in ('body','head'):tex=np.where((q>.02)[...,None]&~lab[n][...,None],rgb,tex)
            for poly,w in d.get('feather',{}).get(n,()):   # where a layer lies over a neighbour of the same stuff its edge is a slow one
                q=blur(polygon(a.shape,poly),1.);al=al*(1-q)+a*np.clip(blur(seen.astype(np.float32),w)*2-1,0,1)*q
            for f in d.get('stamp',{}).get(n,()):tex,al=self.stamp(tex,al,f,above);seen=seen|(al>.5)
            for f in d.get('fill',{}).get(n,()):
                f=f if isinstance(f,dict) else {'poly':f};poly=polygon(a.shape,f['poly']);rim_=f.get('rim',2);own=(seen&~dilate(above,rim_))|done
                hole=((poly>.5)&~seen)|(dilate(above,rim_)&seen&~done&(poly>.3));how=f.get('how','patch' if n in ('body','head') else 'smooth')
                if how=='patch':tex=patch_fill(tex,own,hole,only=polygon(a.shape,f['from'])>.5 if 'from' in f else None)
                else:
                    tex=smooth_fill(tex,own,hole);tex[hole]*=f.get('shade',1.)
                    if n not in ('body','head'):   # a limb is round: it darkens towards its edge, as the painted ones do
                        rim=np.clip((blur((poly>.5).astype(np.float32),2.2)-.5)*2.6,0,1);tex[hole]*=(.5+.5*rim[hole])[:,None]
                done|=hole;al=np.maximum(al,blur(((poly>.5)|seen).astype(np.float32),.6)*poly);seen=seen|hole
            if n in d.get('extend',{}):
                cutp,length,*band=d['extend'][n];kind,_,side=n.partition('.');tip=j[('el.' if kind=='arm' else 'an.')+side];tex,al=reflect(tex,al,cutp,tip,length,*band)
            for poly in d.get('retouch',{}).get(n,()):q=polygon(a.shape,poly)>.5;tex=smooth_fill(tex,(al>.5)&~q,q)
            for f in d.get('paint',{}).get(n,()):   # a strip that no painting shows, such as the far cheek beside an arm: the colour of a named spot
                col=np.array(f['color'],np.float32)/255 if 'color' in f else tex[(polygon(a.shape,f['from'])>.5)&(al>.5)].mean(0);m=blur(polygon(a.shape,f['poly']),f.get('soft',.5))[...,None];tex=tex*(1-m)+col*f.get('shade',1.)*m;al=np.maximum(al,m[...,0])
            for poly in d.get('trim',{}).get(n,()):al=al*(1-blur(polygon(a.shape,poly),.35))
            self.layers[n]=(tex,al)

    def stamp(self,tex,al,f,above):
        """A hidden part taken from another painting that shows it, laid under what is seen here ("show": true lays it wherever nothing is yet)."""
        src=load(find(self.folder,f['picture']));src[...,3]*=polygon(src.shape[:2],f['cut']);h,w=al.shape;yy,xx=np.mgrid[0:h,0:w];z=f.get('size',1.);t=math.radians(f.get('angle',0.));u,v=(xx-f['to'][0])/z,(yy-f['to'][1])/z;x,y=math.cos(t)*u+math.sin(t)*v,-math.sin(t)*u+math.cos(t)*v;x=(-x if f.get('flip') else x)+f['pivot'][0];y=y+f['pivot'][1]
        ok=(x>=0)&(y>=0)&(x<src.shape[1]-1.01)&(y<src.shape[0]-1.01);x=np.clip(x,0,src.shape[1]-1.01);y=np.clip(y,0,src.shape[0]-1.01);i,k=y.astype(int),x.astype(int);u,v=(y-i)[...,None],(x-k)[...,None];pre=np.concatenate([src[...,:3]*src[...,3:],src[...,3:]],-1)
        g=(pre[i,k]*(1-u)*(1-v)+pre[i,k+1]*(1-u)*v+pre[i+1,k]*u*(1-v)+pre[i+1,k+1]*u*v)*ok[...,None]*np.array([f.get('shade',1.)]*3+[1.])
        if not f.get('show'):g=g*blur(dilate(above,1).astype(np.float32),.5)[...,None]
        total=al[...,None]+g[...,3:]*(1-al[...,None]);return np.where(total>1e-3,(tex*al[...,None]+g[...,:3]*(1-al[...,None]))/np.maximum(total,1e-3),tex).astype(np.float32),total[...,0].astype(np.float32)

def cut_one(job):
    path,n=job;d,doc,keep=describe(path);p=d['paintings'][n];file=p.get('picture',n);f=find(d['source'],file);key=hashlib.sha1(CUTS+json.dumps(p,sort_keys=True).encode()+f.read_bytes()).hexdigest()[:16];g=keep/f"{d['id']}-{n}-{key}.pickle"
    if g.exists():
        try:return pickle.loads(g.read_bytes())
        except Exception:pass
    box=p.get('box') or doc[Path(file).stem]['box'];q=Painting(n,p,d['source'],box);q.key=key;store(g,q);return q
def store(file,thing):
    """Written beside and moved into place, so that two processes never read half a file."""
    tmp=file.with_name(f'{file.name}.{os.getpid()}');tmp.write_bytes(pickle.dumps(thing,4))
    try:os.replace(tmp,file)
    except OSError:tmp.unlink(missing_ok=True)
def describe(path):
    d=json.loads(Path(path).read_text('utf-8'))
    if not Path(d['source']).is_absolute():d['source']=str((Path(path).parent/d['source']).resolve())
    doc=json.loads((Path(d['source'])/'parts.json').read_text('utf-8'));parts=dict(doc['parts'])
    keep=Path(path).parent/'cut';keep.mkdir(exist_ok=True);return d,parts,keep
def open_character(path,pool=None,only=None):
    """Reads the description and cuts the paintings. What has been cut before is taken from the folder `cut` beside it."""
    d,parts,keep=describe(path);names=[n for n in d['paintings'] if not only or n in only];jobs=[(str(path),n) for n in names];got=dict(zip(names,(pool.map if pool else map)(cut_one,jobs)))
    tall=d.get('tall') or parts.get(d['paintings'].get('idle',{}).get('picture','idle'),{'box':(0,0,0,32)})['box'][3]
    d.setdefault('timed',bool(json.loads((Path(d['source'])/'parts.json').read_text('utf-8')).get('clips')));who=Path(d['source']).parent/'character.json';d.setdefault('foot',10. if who.is_file() and json.loads(who.read_text('utf-8')).get('body')=='sprite' else 9.4)   # where the app has the floor
    k=max(.4,min(1.4,tall/32.))   # everything the common moves do is sized for a figure 32 units tall
    grips={n:parts[Path(d['paintings'][n].get('picture',n)).stem] for n in names if Path(d['paintings'][n].get('picture',n)).stem in parts};rope=d.setdefault('rope',{})
    if 'grip' not in rope:
        first=next((g for n in ('give','rope','hang',*grips) if (g:=grips.get(n)) and 'grip-x' in g),None);rope['grip']=[first['grip-x'],first['grip-y']] if first else [0.,-22.4*k]
    for n,q in got.items():
        q.keep,q.id,q.k=keep,d['id'],k;own=q.d.get('grip');own=q.unit(own) if own else np.array([grips[n]['grip-x'],grips[n]['grip-y']]) if 'grip-x' in grips.get(n,{}) else None
        if own is not None:q.shift(np.array(rope['grip'])-own)   # every fist on the rope is at the same place, whatever painting it is from
        if 'shift' in q.d:q.shift(q.d['shift'])
    return d,Paintings(got)
class Paintings(dict):
    """The paintings by name. A name with ~ at the end is the same painting seen in a mirror, made when first asked for."""
    def __missing__(self,n):
        if n[-1:]=='~' and dict.__contains__(self,n[:-1]):q=self[n]=self[n[:-1]].twin(n);return q
        raise KeyError(f'no painting called {n}: there are {", ".join(k for k in self if k[-1:]!="~")}')
    def __contains__(self,n):return isinstance(n,str) and (dict.__contains__(self,n) or n[-1:]=='~' and dict.__contains__(self,n[:-1]))

def picture(tex,al,z,bg=(120,126,140)):
    o=(np.clip(tex,0,1)*al[...,None]+np.array(bg)/255*(1-al[...,None]));i=Image.fromarray((np.clip(o,0,1)*255).astype(np.uint8));return i.resize((i.width*z,i.height*z),Image.LANCZOS)

if __name__=='__main__':
    import sys;sys.path.insert(0,str(Path(__file__).parent));from cut import open_character
    only=[a for a in sys.argv[3:] if not a.isdigit()];d,ps=open_character(sys.argv[1],only=only);ZOOM=next((int(a) for a in sys.argv[3:] if a.isdigit()),6);Path(sys.argv[2]).mkdir(parents=True,exist_ok=True)
    for n,p in ps.items():
        if only and n not in only:continue
        z=ZOOM;w,h=p.size;rows=[picture(p.rgba[...,:3],p.rgba[...,3],z)]
        o=rows[0].copy();dr=ImageDraw.Draw(o,'RGBA');cols=[(255,60,60),(60,255,60),(80,120,255),(255,255,0),(255,0,255),(0,255,255)]
        for i,(k,m) in enumerate(p.labels.items()):
            c=np.zeros((h,w,4),np.uint8);c[m]=(*cols[i%6],70);q=Image.fromarray(c).resize((w*z,h*z),Image.NEAREST);o.paste(q,(0,0),q)
        dr=ImageDraw.Draw(o);J=p.d['joints']
        for a,b in (('root','waist'),('waist','chest'),('chest','neck'),('neck','head'),('head','crown'),*[(f'{x}.{s}',f'{y}.{s}') for s in 'nf' for x,y in (('sh','el'),('el','wr'),('wr','ha'),('hip','kn'),('kn','an'),('an','to'))]):
            if a in J and b in J:dr.line([J[a][0]*z,J[a][1]*z,J[b][0]*z,J[b][1]*z],fill='white',width=2);dr.ellipse([J[b][0]*z-4,J[b][1]*z-4,J[b][0]*z+4,J[b][1]*z+4],outline='white')
        for c in p.d.get('chains',{}).values():dr.line([v*z for q in c['pts'] for v in q],fill='yellow',width=2)
        for s in [p.d.get('skirt'),*p.d.get('cloths',{}).values()]:
            if s:dr.line([v*z for q in s['hem'] for v in q],fill='yellow',width=2);dr.line([v*z for q in s['top'] for v in q],fill='orange',width=2)
        for c in p.d.get('pieces',{}).values():dr.line([v*z for q in (c['pivot'],c['tip']) for v in q],fill='cyan',width=3)
        if 'dome' in p.d:cx,cy,rx,ry=(v*z for v in p.d['dome']);dr.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],outline='cyan')
        for cx,cy,rx,ry,an in p.d.get('eyes',{}).values():
            e=[(cx+rx*math.cos(t)*math.cos(math.radians(an))-ry*math.sin(t)*math.sin(math.radians(an)),cy+rx*math.cos(t)*math.sin(math.radians(an))+ry*math.sin(t)*math.cos(math.radians(an))) for t in np.linspace(0,2*math.pi,40)];dr.line([v*z for q in e for v in q],fill='white',width=1)
        rows.append(o);rows+=[picture(*p.layers[k],z) for k in p.d['order']]+[picture(t,p.layers[k][1],z) for k,t in p.behind.items()]
        W=sum(r.width+8 for r in rows);sheet=Image.new('RGB',(W,rows[0].height));x=0
        for r in rows:sheet.paste(r,(x,0));x+=r.width+8
        sheet.save(f'{sys.argv[2]}/cut-{n}.png');print(n,sheet.size)
