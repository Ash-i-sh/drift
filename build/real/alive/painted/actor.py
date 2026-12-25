"""Puts the layers of one painting (and limbs lent by others), the things in the hands and the effects together for a
moment of a move."""
import math
import numpy as np
from cut import blur,polygon,open_character
from rig import *
from things import Canvas,Props,draw_thing

def ellipse(p,e,pts):
    """Points of the painting in the round of an eye: 1 is the edge, y runs down the face."""
    cx,cy,rx,ry,a=e;q=(pts-np.array([cx,cy]))@rot(a);return q/np.array([-rx if p.d.get('turned') else rx,ry])
def soft(x):x=np.clip(x,0,1);return x*x*(3-2*x)

class Cast:
    """All paintings of a character and their skins, made when first needed."""
    def __init__(self,path,pool=None):self.path=path;self.d,self.p=open_character(path,pool);self.skins={};self.faces={};self.props=Props(self);self.actors={}
    def skin(self,n,layer):
        if (n,layer) not in self.skins:self.skins[n,layer]=Skin(self.p[n],layer)
        return self.skins[n,layer]
    def actor(self,n):
        if n not in self.actors:self.actors[n]=Actor(self,n)
        return self.actors[n]
    def behind(self,n,layer):
        """The layer seen from behind; where nothing is said about it, it is the front once more."""
        k=(n,layer,'behind')
        if k not in self.faces:
            p=self.p[n];s=self.skin(n,layer);t=p.behind.get('body' if layer=='over' else layer);self.faces[k]=s.tex[''] if t is None else s.enlarge(t,s.alpha)
        return self.faces[k]
    def face(self,n,lids,mouth):
        """The painting with its eyelids down (0, .5 or 1) and the mouth of another painting."""
        k=(n,lids,mouth)
        if k in self.faces:return self.faces[k]
        p=self.p[n];s=self.skin(n,'head' if 'head' in p.d['order'] else 'body')
        if mouth is not None and (mouth not in self.p or 'mouth' not in self.p[mouth].d or 'mouth' not in p.d):mouth=None
        pair=lids if isinstance(lids,tuple) else (lids,lids);skin=p.d.get('lid')   # (near, far): one eye may be shut alone
        if 'eyes' not in p.d or 'lids_from' not in self.d and not skin:pair=(0,0)
        lids=max(pair)
        if not lids and mouth in (None,n):self.faces[k]=s.tex[''];return self.faces[k]
        tex=s.flat.copy();al=s.alpha;h,w=al.shape;yy,xx=np.mgrid[0:h,0:w];pts=np.stack([xx+.5,yy+.5],-1).reshape(-1,2)
        def take(src,q):
            r=src.rgba;x=np.clip(q[:,0]-.5,0,r.shape[1]-1.01);y=np.clip(q[:,1]-.5,0,r.shape[0]-1.01);i,j=y.astype(int),x.astype(int);f,g=(y-i)[:,None],(x-j)[:,None];return (r[i,j]*(1-f)*(1-g)+r[i,j+1]*(1-f)*g+r[i+1,j]*f*(1-g)+r[i+1,j+1]*f*g)[:,:3]
        if mouth not in (None,n):
            src=self.p[mouth];f=lambda q:np.array([q.d['eyes']['near'][:2],q.d['eyes']['far'][:2],*q.d['mouth']],float);a,b=f(p),f(src);X=np.concatenate([a,np.ones((len(a),1))],1);M=np.linalg.lstsq(X,b,rcond=None)[0]
            l,r=np.array(p.d['mouth'],float);z=p.d.get('mouth_size',[.66,11.5]);c=(l+r)/2;c=c+np.array([1.,4.5]);ang=math.degrees(math.atan2(r[1]-l[1],r[0]-l[0]));q=ellipse(p,(c[0],c[1],np.hypot(*(r-l))*z[0],z[1],ang),pts);k_=soft((1-np.hypot(*q.T))/.28);m=k_>0
            tex.reshape(-1,3)[m]=tex.reshape(-1,3)[m]*(1-k_[m,None])+take(src,np.concatenate([pts[m],np.ones((m.sum(),1))],1)@M)*k_[m,None]
        if lids:
            src=None if skin else self.p[self.d['lids_from']]
            for side,lids in zip(('near','far'),pair):
                if not lids or side not in p.d['eyes'] or src and side not in src.d['eyes']:continue
                if not src:   # no painting shows him with shut eyes: the lid is the skin of a place named in "lid", with a lash line at its edge
                    e=p.d['eyes'][side];q=ellipse(p,e,pts);col=tex[(polygon(al.shape,skin['from'])>.5)&(al>.5)].mean(0);lash=np.array(skin.get('lash',(38,24,22)))/255;edge=(.62 if lids==1 else -.05)+.30*(1-np.clip(q[:,0],-1,1)**2);inside=soft((1.02-np.hypot(*q.T))/.10);cov=inside*soft((edge-q[:,1])/.08+.5);w=skin.get('width',.16);line=inside*soft((w-np.abs(q[:,1]-edge))/.07+.3)
                    base=col*(1.04-.16*np.clip(q[:,1]*.5+.5,0,1)[:,None]-.10*np.clip(np.abs(q[:,:1]),0,1)**3);t_=tex.reshape(-1,3);t_[:]=t_*(1-cov[:,None])+base*cov[:,None];t_[:]=t_*(1-line[:,None])+lash*line[:,None];continue
                e,g=p.d['eyes'][side],src.d['eyes'][side];q=ellipse(p,e,pts);rad=np.hypot(*q.T);lash=.62 if side=='near' else .66
                up=(1-lids)*1.02;y=q[:,1]+up;k_=soft((.99-rad)/.10)
                if lids<1:k_=k_*soft((lash-y)/.07+.5)
                m=k_>0;Q=np.stack([q[m,0],np.maximum(y[m],-.98) if lids==1 else np.clip(y[m],-.95,1)],1)*np.array(g[2:4]);Q=Q@rot(g[4]).T+np.array(g[:2])
                tex.reshape(-1,3)[m]=tex.reshape(-1,3)[m]*(1-k_[m,None])+take(src,Q)*k_[m,None]
        self.faces[k]=s.enlarge(tex,al);return self.faces[k]

# What the common moves ask for, and the paintings of Lupe that show it. "roles" in the description name others.
ROLES={'rope':'give','floor':'idle','arm.low':'hang','arm.half':'give','arm.up':'wave','arm.hip':'listen','arm.tuck':'tuck','arm.cheer':'cheer','walk.n':'pass','walk.f':'step','mouth.wide':'wave','mouth.smile':'give','mouth.rest':'hang','mouth.shut':'listen'}
class Actor:
    """One painting with everything that can be moved about it."""
    def __init__(self,cast,base):
        self.cast=cast;self.base=base;self.p=cast.p[base];self.d=cast.d;self.swing=Swing(self.p);self.order=self.p.d['order'];self.k=self.p.k
        self.left=self.p.faces_left();self.chin=-1 if self.left else 1   # which way a head turns to bring the chin down
        self.knee=-1 if (base[-1:]=='~')!=(self.p.d.get('looks')=='left') else 1   # which way a shin folds back: a mirrored painting has mirrored legs
        self.ahead=-1 if self.left else 1                                 # where he looks: x grows or shrinks that way
        gx,gy=self.d['rope']['grip'];self.grip=np.array([-gx if base[-1:]=='~' else gx,gy]);J=self.p.J;hands=[s for s in 'fn' if 'ha.'+s in J]
        self.holds=self.p.d.get('holds') or (min(hands,key=lambda s:np.hypot(*(J['ha.'+s]-self.grip))) if hands else 'f');self.free='n' if self.holds=='f' else 'f'
    def fwd(self,a):
        """A direction said as 0 down, 90 straight ahead, 180 up, for limb(): there 90 is to the left."""
        return a if self.left else -a
    def like(self,J,swap=False):
        """The joints of this painting in the pose of another: its own bone lengths, the other's directions. For a change of the
        whole painting in the middle of a movement: A.on('act').like(J). swap: near and far limbs change places."""
        R_=self.p.J;K={k:v.copy() for k,v in R_.items()};K['root']=J['root'].copy();o=(lambda n:n[:-1]+('f' if n[-1]=='n' else 'n') if n[-2:] in ('.n','.f') else n) if swap else (lambda n:n);todo=['root']
        while todo:
            a=todo.pop()
            for b in TREE.get(a) or CHILD.get(a,()):
                if b not in R_:continue
                l=np.hypot(*(R_[b]-R_[a]));d=J[o(b)]-J[o(a)] if o(b) in J and o(a) in J else R_[b]-R_[a];K[b]=K[a]+d*(l/max(1e-6,np.hypot(*d)));todo.append(b)
        return K
    def on(self,n):
        """The same character in another painting."""
        return self.cast.actor(n)
    def role(self,what):
        """The painting that shows what a common move needs, or this one."""
        n=self.d.get('roles',{}).get(what,ROLES.get(what,what))
        if n not in self.cast.p:return self.base
        return n+'~' if self.base[-1:]=='~' and n[-1:]!='~' else n
    def lends(self,layer,what):
        """A painting that has this layer: the one of the role, else this one."""
        n=self.role(what);return n if layer in self.cast.p[n].d['order'] else self.base if layer in self.order else None
    def rest(self):return {k:v.copy() for k,v in self.p.J.items()}
    def of(self,n):return self.cast.p[n].J
    def draw(self,J,ex,size,ppu,org):
        """A picture (colour times cover) of the body at these joints."""
        C=Canvas(size,ppu,org);use={**self.p.d.get('lend',{}),**ex.get('use',{})};hide=ex.get('hide',());jobs=[];things=ex.get('things',());order=list(ex.get('order',self.order));at={}
        for z,*rest in things:at.setdefault(z,[]).append(rest)
        for z in at:
            if z not in ('back','front') and z.split(':')[1] not in order:raise ValueError(f'{z}: this painting has no such layer, only {order}')
        def whose(n):   # whose layer is shown: a painting, or (painting, layer) or (painting, layer, joints)
            u=use.get(n,self.base);u=(u,) if isinstance(u,str) else tuple(u);return (u+(n,J))[:3] if len(u)==1 else (u+(J,))[:3]
        add=lambda z:jobs.extend(('thing',*t) for t in at.get(z,()))
        add('back')
        for n in order:
            add('under:'+n)
            for job in ex.get('before',{}).get(n,()):jobs.append(job)
            if n not in hide:jobs.append(whose(n))
            for job in ex.get('after',{}).get(n,()):jobs.append(job)
            add('over:'+n)
        if ex.get('front'):jobs.append((*whose(ex['front']),'low'))   # forearm and hand once more, over the collar that covers the root of the arm
        for job in ex.get('last',()):jobs.append(job)
        add('front');flip=ex.get('flip');squash=ex.get('squash');keep=ex.get('keep',())
        for n,*job in jobs:
            if n=='thing':draw_thing(C,self,J,ex,*job);continue
            layer,joints,*part=job
            if layer not in self.cast.p[n].layers:continue
            s=self.cast.skin(n,layer);tri=s.tri
            if part and part[0]=='low':low=sum(s.W[:,i] for i,k in enumerate(s.names) if k.split('.')[0] in ('fore','hand'));tri=tri[(low[tri]>.55).all(1)]
            pos=s.pose(joints,ex);same=joints is J
            if flip is not None and same and layer not in keep:pos[:,0]=2*flip-pos[:,0]
            if squash:pos=pressed(pos,squash)
            su,(x,y)=raster((pos-org)*ppu,tri,s.uv,size,s.thin if len(tri)==len(s.tri) else 0);tex=s.tex[''];shift=None;kind=layer.split('.')[0]
            if layer==('head' if 'head' in self.cast.p[n].d['order'] else 'body'):
                q=self.cast.p[n];tex=self.cast.face(n,ex.get('lids',0),ex.get('mouth'));gx,gy=ex.get('gaze',(0,0));ir=q.d.get('iris')
                if ir and (gx or gy):
                    def shift(q,ir=ir):
                        d=np.zeros_like(q)
                        for x,y,r in ir:
                            z=((q[:,0]-x)**2+(q[:,1]-y)**2)/(r*1.12)**2;d+=np.exp(-z**3)[:,None]*np.array([gx,gy],np.float32)
                        return q-d
            round_=None
            if 'turn' in ex and same and layer in ('body','over','head'):
                a=ex.get('turn_head',ex['turn']) if layer=='head' else ex['turn'];late=ex.get('turn_low',0.);p=self.cast.p[n];y0,y1=((p.J['waist'][1]-p.org[1])*p.ppu,(p.J['to.n'][1]-p.org[1])*p.ppu) if 'to.n' in p.J else (0.,1e9);neck=(mix_(p.J['head'],p.J['neck'],p.d.get('turn_neck',.8))[1]-p.org[1])*p.ppu;up=ex.get('turn_head',ex['turn']) if 'head' not in p.d['order'] else ex['turn']
                blur_=ex.get('turn_blur',0.);blur_=blur_ if isinstance(blur_,tuple) else (blur_,blur_)   # degrees that go by in one picture: body, head
                def turned(y,a=a,late=late,y0=y0,y1=y1,neck=neck,up=up,layer=layer,blur_=blur_):
                    if layer=='head':return np.full(len(y),a),np.full(len(y),blur_[1])
                    k=np.clip((y-y0)/(y1-y0),0,1);h=np.clip((neck-y)/6+.5,0,1);return (a+late*k**1.3)*(1-h)+up*h,blur_[0]*(1-h)+blur_[1]*h
                round_=(self.cast.behind(n,layer),s.edges(),turned,flip is not None)
            C.over(sample(tex,su,s.Z,shift,round_)*(ex['fade'].get(layer,1.) if 'fade' in ex else 1.),x,y)
        if ex.get('smear'):   # a soft trail behind something fast, in body units: where it came from
            a=C.a;dx,dy=(v*ppu for v in ex['smear'][:2]);n=max(3,min(14,int(math.hypot(dx,dy)/3)));acc=np.zeros_like(a);W=0.
            for i in range(1,n+1):
                w=1-i/(n+1);x,y=int(round(dx*i/n)),int(round(dy*i/n));b=np.zeros_like(a);H_,W_=a.shape[:2];ys,yd=(slice(0,H_-y),slice(y,H_)) if y>=0 else (slice(-y,H_),slice(0,H_+y));xs,xd=(slice(0,W_-x),slice(x,W_)) if x>=0 else (slice(-x,W_),slice(0,W_+x));b[yd,xd]=a[ys,xs];acc+=b*w;W+=w
            t=acc/W*(ex['smear'][2] if len(ex['smear'])>2 else .55);C.a=a+t*(1-a[...,3:])
        return C.a
mix_=lambda a,b,k:a+(b-a)*k
def pressed(pos,squash):
    """Squash and stretch with the volume kept: (how much, middle, the height that stays)."""
    a,x,y=squash;k=max(.4,1-a);out=np.array(pos,float);w=1/math.sqrt(k);out[...,0]=x+(out[...,0]-x)*w;out[...,1]=y+(out[...,1]-y)*k;return out
def shown(at,ex):
    """Where a point of the skeleton is in the finished picture."""
    q=np.array(at,float)
    if ex.get('squash'):q=pressed(q,ex['squash'])
    return q
