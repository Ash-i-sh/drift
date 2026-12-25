"""One body for a painting: joints, bones with smooth weights over the whole surface, soft chains with mass, and the
drawing of a bent picture. Lengths are body units (one unit is `scale` screen pixels in Drift), y runs down."""
import heapq,math,pickle
import numpy as np
from PIL import Image
from cut import dilate,blur,store,LIMBS
SKIN=2   # raise it when the way weights are made changes: they are kept beside the cuts
TREE=dict(root=('waist','hip.n','hip.f'),waist=('chest',),chest=('neck','sh.n','sh.f'),neck=('head',),head=('crown',));CHILD=dict(TREE)
for _s in 'nf':CHILD.update({'sh.'+_s:('el.'+_s,),'el.'+_s:('wr.'+_s,),'wr.'+_s:('ha.'+_s,),'hip.'+_s:('kn.'+_s,),'kn.'+_s:('an.'+_s,),'an.'+_s:('to.'+_s,)})
SPINE=dict(hips=('root','waist'),belly=('waist','chest'),ribs=('chest','neck'),neck=('neck','head'),head=('head','crown'))
RADIUS=dict(hips=1.6,belly=1.4,ribs=1.6,neck=.5,head=5.2,clav=.5,upper=.8,fore=.8,hand=.9,thigh=.9,shin=.8,foot=.9)
# How each kind of loose thing swings: beats a second, damping, how much it keeps hanging by weight, how much a bend runs on
KIND=dict(ribbon=(1.9,.34,.8,.5),earring=(2.7,.24,1.,.4),bun=(4.2,.4,0.,.2),sash=(1.8,.36,.7,.5),skirt=(1.9,.34,.35,.5),cape=(1.2,.3,.6,.55),hair=(2.4,.28,.4,.5),coat=(1.8,.38,.5,.4),
    sleeve=(2.2,.36,.5,.45),strap=(2.1,.32,.8,.5),scarf=(1.7,.3,.5,.55),beard=(2.6,.36,.5,.3),braid=(1.9,.26,.9,.5),hat=(3.4,.42,0.,.2),jaw=(5.,.5,0.,.1),ear=(3.6,.3,0.,.3),blade=(2.4,.2,1.,.2),stiff=(6.,.6,0.,.2),bag=(1.45,.3,.85,.25),brim=(3.6,.3,0.,.35),curls=(1.9,.27,.45,.5))
CLOTH=('skirt','cape','coat','sleeve')   # rows of chains that hold on to each other
R=math.radians
def rot(a):c,s=math.cos(R(a)),math.sin(R(a));return np.array([[c,-s],[s,c]])
def limb_bones(kind,side):
    a=LIMBS[kind];names=('upper','fore','hand') if kind=='arm' else ('thigh','shin','foot')
    return {f'{n}.{side}':(f'{p}.{side}',f'{q}.{side}') for n,p,q in zip(names,a,a[1:])}
def under(j):
    out=[]
    for c in CHILD.get(j,()):out+=[c]+under(c)
    return out
UNDER={j:under(j) for j in CHILD}
def turn(J,at,deg,keep=()):
    """Everything that hangs on this joint turns round it."""
    if not deg:return
    m=rot(deg);c=J[at]
    for k in UNDER[at]:
        if k in J and k not in keep:J[k]=c+m@(J[k]-c)
def move(J,names,dx,dy):
    v=np.array([dx,dy])
    for n in names:
        if n in J:J[n]=J[n]+v
def segmap(a,b,p,q,wide=1.):
    """The affine map that takes the bone a-b to p-q and leaves its width alone."""
    d=b-a;l=math.hypot(*d) or 1e-6;u=d/l;e=q-p;m=math.hypot(*e) or 1e-6;v=e/m;n=np.array([-u[1],u[0]]);o=np.array([-v[1],v[0]])
    A=(m/l)*np.outer(v,u)+wide*np.outer(o,n);return A,p-A@a
def reach(J,kind,side,to,side_bend=None,stretch=1.04):
    """Bends a limb so that its wrist or ankle is at a point, with the elbow or knee on the side where it was."""
    a,b,c=(f'{n}.{side}' for n in LIMBS[kind][:3]);s=J[a];l1=math.hypot(*(J[b]-s));l2=math.hypot(*(J[c]-J[b]));to=np.asarray(to,float);d=to-s;r=math.hypot(*d)
    x,y=J[b]-s,J[c]-s;side_=np.sign(y[0]*x[1]-y[1]*x[0]) if side_bend is None else side_bend
    full=l1+l2
    if r>full*.998:k=min(r/(full*.998),stretch);l1*=k;l2*=k
    r2=min(r,(l1+l2)*.9995);u=d/max(r,1e-6);cosa=max(-1,min(1,(l1*l1+r2*r2-l2*l2)/(2*l1*r2)));h=l1*cosa;w=l1*math.sqrt(max(0,1-cosa*cosa));n=np.array([-u[1],u[0]])
    J[b]=s+u*h+n*w*(side_ or 1);J[c]=to
def limb(J,kind,side,rest,angles,at=None):
    """A limb by the directions of its three bones: 0 is down, 90 to the left, 180 up."""
    names=[f'{n}.{side}' for n in LIMBS[kind]];p=J[names[0]] if at is None else at;J[names[0]]=p
    for a,b,g in zip(names,names[1:],angles):
        l=math.hypot(*(rest[b]-rest[a]));p=p+l*np.array([-math.sin(R(g)),math.cos(R(g))]);J[b]=p
def direction(J,a,b):d=J[b]-J[a];return math.degrees(math.atan2(-d[0],d[1]))

class Skin:
    """One layer of a painting as a fine net with smooth weights."""
    STEP=3
    def __init__(self,painting,layer):
        self.p=p=painting;self.layer=layer;tex,al=p.layers[layer];self.w,self.h=p.size;source='body' if layer=='over' else layer
        al0=p.layers[source][1] if layer=='over' else al
        self.bones=self.make_bones(source);file=p.keep/f'{p.id}-{p.name}-{source}-{p.key}-{SKIN}.skin' if p.keep else None;got=None
        if file and file.exists():
            try:got=pickle.loads(file.read_bytes())
            except Exception:pass
        if got:self.uv,self.v,self.tri,self.W,self.names,self.part=got
        else:
            self.net(al0)
            if file:store(file,(self.uv,self.v,self.tri,self.W,self.names,self.part))
        self.tex={'':self.enlarge(tex,al)};self.alpha=al;self.flat=tex;self.rows=None;c=np.clip(self.uv[self.tri].mean(1).astype(int),0,[al.shape[1]-1,al.shape[0]-1]);self.thin=blur(np.asarray(al,np.float32),.7)[c[:,1],c[:,0]]<.55   # triangles that are nearly empty
    Z=4
    def enlarge(self,tex,al):
        # Four times as large with a sharp filter, so that a bent picture stays as crisp as the painting. The cover is
        # enlarged without one: a sharp filter would leave a faint ring outside the outline. Then colour times cover.
        big=lambda c,how:np.asarray(Image.fromarray(c.astype(np.float32),'F').resize((c.shape[1]*self.Z,c.shape[0]*self.Z),how))
        a=np.clip(big(np.pad(al,2),Image.BILINEAR),0,1)[...,None];t=np.pad(tex,((2,2),(2,2),(0,0)),'edge');return np.concatenate([np.clip(np.stack([big(t[...,c],Image.LANCZOS) for c in range(3)],-1),0,1)*a,a],-1)
    def make_bones(self,layer):
        p=self.p;J=p.J;order=p.d['order'];kind,_,side=layer.partition('.');out={};self.hold={};size=p.d.get('radius',{})
        mine=p.d.get('bones',{}).get(layer)   # a layer that says itself what moves it: bones of the spine and loose parts by name
        if mine is not None:
            for n in mine:
                if n in SPINE:a,b=SPINE[n];out[n]=(J[a],J[b],size.get(n,RADIUS[n]*p.k),(a,b))
        elif kind in LIMBS:
            for n,(a,b) in limb_bones(kind,side).items():out[n]=(J[a],J[b],RADIUS[n.split('.')[0]]*p.k,(a,b))
        elif layer in ('body','head'):
            apart='head' in order   # the head is a layer of its own, over the neck
            for n,(a,b) in SPINE.items():
                if apart and (n=='head' and layer!='head' or layer=='head' and n not in ('head','neck')):continue
                if a in J and b in J:out[n]=(J[a],J[b],RADIUS[n]*p.k,(a,b))
            for s in 'nf' if layer!='head' else ():
                if f'sh.{s}' in J:out[f'clav.{s}']=(J['chest'],J[f'sh.{s}'],.5*p.k,('chest',f'sh.{s}'))
                for k in LIMBS:
                    if f'{k}.{s}' not in order and f'{LIMBS[k][0]}.{s}' in J:
                        for n,(a,b) in limb_bones(k,s).items():
                            if a in J and b in J:out[n]=(J[a],J[b],RADIUS[n.split('.')[0]]*p.k,(a,b))
        for n,pts,kind_,at,home in p.chains():
            if home!=layer and n not in (mine or ()):continue
            for i,(a,b) in enumerate(zip(pts,pts[1:])):out[f'{n}:{i}']=(a,b,size.get(n,(.9 if kind_ in CLOTH else 1.6 if kind_=='bun' else .45)*p.k),(f'{n}:{i}',f'{n}:{i+1}'));self.hold[f'{n}:{i}']=at
        for n,(a,b,at,home,r) in p.pieces().items():
            if home==layer:out[f'piece.{n}']=(a,b,r*p.k,(f'{n}:0',f'{n}:1'));self.hold[f'piece.{n}']=at
        tie=p.d.get('ties',{}).get(layer)
        if tie or not out:
            n=tie or 'ribs';a,b=SPINE[n] if n in SPINE else next(v[n] for k in LIMBS for s in 'nf' for v in [limb_bones(k,s)] if n in v);out[n]=(J[a],J[b],RADIUS[n.split('.')[0]]*p.k,(a,b))
        return out
    def net(self,al):
        s=self.STEP;p=self.p;mask=dilate(al>.02,4);h,w=mask.shape;gh,gw=h//s+3,w//s+3;pad=s
        X=np.arange(gw)*s-pad;Y=np.arange(gh)*s-pad;in_=lambda y,x:0<=y<h and 0<=x<w and mask[y,x]
        ok=np.zeros((gh,gw),bool);big=np.pad(mask,((pad,2*s+4),(pad,2*s+4)))
        for i in range(gh):
            for j in range(gw):ok[i,j]=big[max(0,i*s-1):i*s+2,max(0,j*s-1):j*s+2].any()
        cells=[(i,j) for i in range(gh-1) for j in range(gw-1) if ok[i:i+2,j:j+2].sum()>=3];used=np.zeros((gh,gw),bool)
        for i,j in cells:used[i:i+2,j:j+2]=True
        idx=np.full((gh,gw),-1);idx[used]=np.arange(used.sum());ii,jj=np.nonzero(used);self.uv=np.stack([X[jj],Y[ii]],1).astype(np.float32);self.v=(self.uv+.0)/p.ppu+p.org;tri=[]
        for i,j in cells:
            a,b,c,d=idx[i,j],idx[i,j+1],idx[i+1,j+1],idx[i+1,j];tri+=[(a,b,c),(a,c,d)] if (i+j)%2 else [(a,b,d),(b,c,d)]
        tri=np.array(tri);uv=np.clip(self.uv[tri].mean(1).astype(int),0,[w-1,h-1]);order=np.argsort(blur(np.asarray(al,np.float32),1.5)[uv[:,1],uv[:,0]],kind='stable')
        self.tri=tri[order];self.weigh(used,idx,ii,jj)   # solid parts last: where the net folds over itself nothing is cut out
    def weigh(self,used,idx,ii,jj):
        """Every point belongs to the bone it can reach first inside the silhouette; then the borders are spread like heat."""
        names=list(self.bones);n=len(ii);g=self.STEP/self.p.ppu;D=np.full(n,1e9);L=np.zeros(n,int);heap=[]
        for b,k in enumerate(names):
            a,e,r,_=self.bones[k];m=max(2,int(math.hypot(*(e-a))/(.5*g)))
            for t in np.linspace(0,1,m+1):
                q=a+(e-a)*t;d=np.hypot(*(self.v-q).T);
                for i in np.argsort(d)[:4]:
                    c=d[i]-r
                    if d[i]<2.2*g and c<D[i]:D[i]=c;L[i]=b;heapq.heappush(heap,(c,int(i)))
        near=[[] for _ in range(n)];gh,gw=used.shape
        for a in range(n):
            i,j=ii[a],jj[a]
            for di,dj in ((0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
                u,v=i+di,j+dj
                if 0<=u<gh and 0<=v<gw and used[u,v]:near[a].append((idx[u,v],g*math.hypot(di,dj)))
        while heap:
            d,a=heapq.heappop(heap)
            if d>D[a]:continue
            for b,c in near[a]:
                if d+c<D[b]:D[b]=d+c;L[b]=L[a];heapq.heappush(heap,(d+c,int(b)))
        A=np.zeros((n,n));H=1./np.maximum(D,np.where(np.array([k in self.hold and self.p.kind(k.split(':')[0]) in CLOTH for k in names])[L],1.5,.35))**2
        for a in range(n):
            for b,c in near[a]:
                if c<1.1*g:A[a,b]-=1/g**2;A[a,a]+=1/g**2
        A[np.arange(n),np.arange(n)]+=H;P=np.zeros((n,len(names)));P[np.arange(n),L]=H
        W=np.linalg.solve(A,P);W[W<.004]=0;self.W=W/W.sum(1,keepdims=True);self.names=names
        def share(*bones,hung=()):return sum((self.W[:,i] for i,x in enumerate(names) if x.split('.')[0] in bones or self.hold.get(x) in hung),np.zeros(n))
        self.part=dict(head=share('head')+sum((self.W[:,i] for i,x in enumerate(names) if x.startswith('piece.') and self.hold[x]=='head'),np.zeros(n)),ribs=share('ribs','belly','clav'),low=share('hips',hung=('hips',)))
    def pose(self,J,ex):
        """Where every point of the net goes."""
        v=self.v.copy();p=self.p;z=p.k
        deep=p.d.get('depth',{});on=self.layer in ('body','over','head')
        if on or self.layer in deep:
            if 'dome' in p.d and self.part['head'].any():
                c=p.unit(p.d['dome'][:2]);r=np.array(p.d['dome'][2:])/p.ppu;q=(v-c)/r;h=np.sqrt(np.clip(1-(q**2).sum(1),0,1))*self.part['head']*z*deep.get(self.layer,1.)   # hair behind the head goes the other way: -.5
                v[:,0]+=h*ex.get('yaw',0);v[:,1]+=h*ex.get('nod',0)
            jr=p.J;b=ex.get('breath',0.)*z;mid=jr['chest'];wide=ex.get('girth',3.2)*z;q=np.clip((v[:,0]-mid[0])/wide,-1,1);bulge=np.sin(q*math.pi/2)
            v[:,0]+=self.part['ribs']*(bulge*(.34*b+ex.get('puff',0.)*z)+np.sqrt(1-q*q)*ex.get('twist',0)*z);v[:,1]-=self.part['ribs']*.12*b
            q=np.clip((v[:,0]-jr['root'][0])/(7.5*z),-1,1);v[:,0]+=self.part['low']*np.sqrt(1-q*q)*ex.get('spin',0)*z
        out=np.zeros_like(v);wide=ex.get('wide',{})
        for i,k in enumerate(self.names):
            w=self.W[:,i]
            if not w.any():continue
            a,b,_,(m,n)=self.bones[k]
            if m not in J or n not in J:   # a loose part of a painting that only lends a limb goes along stiffly
                at=self.hold.get(k)
                a,b,_,(m,n)=self.bones.get(at,self.bones[k])
            if m in J and n in J:A,t=segmap(a,b,J[m],J[n],wide.get(k,wide.get(self.layer,1.)))
            else:A,t=np.eye(2),np.zeros(2)
            out+=w[:,None]*(v@A.T+t)
        if rub:=ex.get('rubber',{}).get(self.layer):
            # A limb pulled long like rubber hangs through or whips: how far, how many waves, where the wave is.
            amp,waves,phase=(*rub,0.,0.)[:3];kind,_,s_=self.layer.partition('.');a,b=J[f'{LIMBS[kind][0]}.{s_}'],J[f'{LIMBS[kind][2]}.{s_}'];d=b-a;l=math.hypot(*d) or 1.;u=d/l;s=np.clip((out-a)@u/l,0,1)
            out+=(np.sin(math.pi*s)*np.cos(2*math.pi*(waves*s+phase))*amp)[:,None]*np.array([-u[1],u[0]])
        return out
    def edges(self):
        """Middle and half width of every row of the layer, for turning it like something round."""
        if self.rows is None:
            al=self.alpha if self.layer!='over' else self.p.layers['body'][1];h,w=al.shape;m=al>.5;J=self.p.d['joints'];ax=[J[k] for k in ('root','waist','chest','neck','head','crown') if k in J];ys,xs=zip(*sorted((v[1],v[0]) for v in ax));c=np.interp(np.arange(h),ys,xs);l=np.zeros(h);r=np.zeros(h);ok=np.zeros(h,bool)
            for y in range(h):   # only the piece the spine runs through: ribbons and arms beside it do not go round with it
                on=np.nonzero(m[y])[0]
                if not len(on):continue
                cut=np.nonzero(np.diff(on)>2)[0];runs=list(zip(np.r_[on[0],on[cut+1]],np.r_[on[cut],on[-1]]));a,b=min(runs,key=lambda q:0 if q[0]<=c[y]<=q[1] else min(abs(q[0]-c[y]),abs(q[1]-c[y])));l[y],r[y],ok[y]=a,b+1,True
            if ok.any():
                y=np.arange(h);l=np.interp(y,y[ok],l[ok]);r=np.interp(y,y[ok],r[ok]);l,r=(blur(v[:,None].astype(np.float32),1.2)[:,0] for v in (l,r))
            self.rows=((l+r)/2,np.maximum(1.5,(r-l)/2+.6))
        return self.rows

def raster(pos,tri,uv,size,thin=0):
    """Which point of the painting each pixel shows, and where that patch lies on the canvas. pos in pixels of the canvas.
    thin: so many triangles at the start of the list are nearly empty; they are drawn before all others, so they cut no holes."""
    W,H=size;T=pos[tri];a=np.maximum(np.floor(T.reshape(-1,2).min(0)).astype(int)-1,0);e=np.minimum(np.ceil(T.reshape(-1,2).max(0)).astype(int)+2,[W,H])
    if (e<=a).any():return np.full((1,1,2),np.nan,np.float32),(0,0)
    T=T-a;w,h=e-a;lo=np.floor(T.min(1)-.5).astype(int);hi=np.ceil(T.max(1)+.5).astype(int);k=(hi-lo).max(1)+1;su=np.full((h,w,2),np.nan,np.float32);uvt=uv[tri]
    n_=thin if isinstance(thin,np.ndarray) else np.zeros(len(k),bool)
    for full,low,high in [(f,*b) for f in (False,True) for b in ((0,5),(5,8),(8,14),(14,40),(40,90),(90,240))]:
        every=np.nonzero((k>low)&(k<=high)&(n_!=full))[0];K=high
        for m in np.array_split(every,max(1,len(every)*K*K//4_000_000+1)) if len(every) else ():
            gy,gx=np.mgrid[0:K,0:K];x=lo[m,0][:,None]+gx.ravel()[None];y=lo[m,1][:,None]+gy.ravel()[None];t=T[m];a_,b,c=t[:,0],t[:,1],t[:,2]
            det=(b[:,0]-a_[:,0])*(c[:,1]-a_[:,1])-(c[:,0]-a_[:,0])*(b[:,1]-a_[:,1]);det=np.where(np.abs(det)<1e-6,1e-6,det)[:,None];px,py=x+.5-a_[:,:1],y+.5-a_[:,1:]
            u=(px*(c[:,1]-a_[:,1])[:,None]-(c[:,0]-a_[:,0])[:,None]*py)/det;v=((b[:,0]-a_[:,0])[:,None]*py-px*(b[:,1]-a_[:,1])[:,None])/det
            ok=(u>=-1e-3)&(v>=-1e-3)&(u+v<=1.001)&(x>=0)&(x<w)&(y>=0)&(y<h);r,q=np.nonzero(ok);U,V=u[r,q][:,None],v[r,q][:,None];z=uvt[m][r]
            su[y[r,q],x[r,q]]=z[:,0]*(1-U-V)+z[:,1]*U+z[:,2]*V
    return su,(int(a[0]),int(a[1]))
def look_up(tex,s,Z=4):
    """Colours at points of the painting. uv are painting coordinates where a pixel's middle is at +.5; the enlarged copy has a rim of two pixels."""
    x=(s[:,0]+2)*Z-.5;y=(s[:,1]+2)*Z-.5;h,w=tex.shape[:2];x=np.clip(x,0,w-1.01);y=np.clip(y,0,h-1.01);i,j=y.astype(int),x.astype(int);f,g=(y-i)[:,None],(x-j)[:,None]
    return tex[i,j]*(1-f)*(1-g)+tex[i,j+1]*(1-f)*g+tex[i+1,j]*f*(1-g)+tex[i+1,j+1]*f*g
_q=np.linspace(-math.pi/2,math.pi/2,181);ROUND=(_q,.4*np.sin(_q)+.6*_q/(math.pi/2))   # how far out a point of something round is seen; a true cylinder would draw its rim into streaks
def sample(tex,su,Z=4,shift=None,round_=None):
    """round_: (texture from behind, middle and half width of the rows, turn(row) in degrees, turned over)."""
    ok=~np.isnan(su[...,0]);out=np.zeros(su.shape[:2]+(4,),np.float32);s=su[ok]
    if not len(s):return out
    if round_:
        back,(mid,half),turned,over=round_;r=np.clip(s[:,1].astype(int),0,len(mid)-1);c,w=mid[r],half[r];q=np.clip((s[:,0]-c)/w,-.999,.999);far=np.interp(q,ROUND[1],ROUND[0]);outside=np.abs(s[:,0]-c)>w+.8;got=0.
        angle,fast=turned(r);parts=(-.375,-.125,.125,.375) if np.max(fast)>1 else (0.,)
        for part in parts:   # what goes by fast is seen at four moments in one picture
            at=(-far if over else far)-np.radians(angle+part*fast);at=(at+math.pi)%(2*math.pi)-math.pi;front=np.abs(at)<math.pi/2;bent=np.where(front,at,np.where(at>0,math.pi-at,-math.pi-at));s2=s.copy();s2[:,0]=np.where(outside,s[:,0],c+w*np.interp(bent,*ROUND));got=got+np.where((front|outside)[:,None],look_up(tex,shift(s2) if shift else s2,Z),look_up(back,s2,Z))/len(parts)
        # the outline stays the one of the painting, only what is on it goes round
        a=look_up(tex,s,Z)[:,3:];out[ok]=got/np.maximum(got[:,3:],.05)*a*np.minimum(1,got[:,3:]*20);return out
    if shift is not None:s=shift(s)
    out[ok]=look_up(tex,s,Z);return out

class Swing:
    """Every loose chain of a painting, with mass. The place it hangs on moves; it follows late and runs past.
    Points are complex numbers here, so turning is multiplying."""
    def __init__(self,p):
        self.p=p;self.c=p.chains();self.pieces=p.pieces();n=max([len(c[1]) for c in self.c],default=2);self.N=n
        if not self.c:self.c=[('none',[p.J['root'],p.J['root']+.01],'stiff','hips','body')]
        rest=np.array([[complex(*q) for q in c[1]]+[complex(*c[1][-1])]*(n-len(c[1])) for c in self.c]);self.rest=rest;K={**KIND,**{k:tuple(v) for k,v in p.d.get('kinds',{}).items()}}
        self.D=np.diff(rest,axis=1);self.L=np.abs(self.D);self.real=self.L>0;self.kinds=[c[2] for c in self.c];self.f,self.z,self.grav,self.run=np.array([K[k] for k in self.kinds]).T;self.names=[c[0] for c in self.c]
        self.sk=np.array([i for i,k in enumerate(self.kinds) if k in CLOTH],int);self.count=np.array([len(c[1]) for c in self.c]);cloth=[c[0].rstrip('0123456789') for c in self.c];self.cloth=cloth
        self.next=np.array([cloth[a]==cloth[b] for a,b in zip(self.sk,self.sk[1:])],bool)[:,None];self.hips=np.array([c[3]=='hips' and k in CLOTH for c,k in zip(self.c,self.kinds)],float)
        self.x=self.v=None;self.far=np.arange(n)[None]/np.maximum(self.count-1,1)[:,None];self.far=np.minimum(self.far,1.);self.round=self.bulge([c[1][0] for c in self.c],[c[3] for c in self.c])
    def bulge(self,pts,ats):
        """How far a point stands out from the round of the head: it goes along when the head turns."""
        if 'dome' not in self.p.d or not len(pts):return np.zeros(len(pts))
        d=self.p.d['dome'];c=self.p.unit(d[:2]);r=np.array(d[2:])/self.p.ppu;q=(np.array(pts)-c)/r;return np.sqrt(np.clip(1-(q**2).sum(1),0,1))*np.array([a=='head' for a in ats])*self.p.k
    def bone(self,J,at):
        """The map of the bone a loose part hangs on."""
        a,b=SPINE[at] if at in SPINE else next(v[at] for k in LIMBS for s in 'nf' for v in [limb_bones(k,s)] if at in v)
        return segmap(self.p.J[a],self.p.J[b],J[a],J[b])
    def anchors(self,J,ex):
        """Where each chain is tied and how far the bone it is tied to has turned."""
        root=np.empty(len(self.c),complex);th=np.empty(len(self.c));got={};out=ex.get('turned',{})
        for i,(name,pts,_,at,_) in enumerate(self.c):
            if at not in got:got[at]=self.bone(J,at)
            A,t=got[at];q=A@(pts[0]+self.round[i]*np.array([ex.get('yaw',0),ex.get('nod',0)]))+t;root[i]=complex(*q);th[i]=math.atan2(A[1,0]-A[0,1],A[0,0]+A[1,1])
        soft=np.array([dict(bun=.25,skirt=.8,earring=.6,hat=.15,jaw=0.,ear=.4,stiff=0.,blade=.2).get(k,1.) for k in self.kinds])
        w=ex.get('wind',0.);wind=np.array([w.get(n,w.get(b,w.get(k,w.get('all',0.)*s))) for n,b,k,s in zip(self.names,self.cloth,self.kinds,soft)]) if isinstance(w,dict) else w*soft
        wind=wind+np.array([out.get(n,out.get(k,0.)) for n,k in zip(self.names,self.kinds)]);shove=np.zeros_like(self.rest)
        for px,vec,wide in ex.get('push',()):shove+=(self.hips*np.exp(-((self.rest[:,-1].real-px)/wide)**2))[:,None]*complex(*vec)*self.far
        lift=ex.get('flare',0.)*self.p.k
        if lift:side=(self.rest[:,-1].real-self.p.J['root'][0])/(7.*self.p.k)*self.hips;shove+=(side*lift-1j*np.abs(side)*lift*.5)[:,None]*self.far
        for name,vec in ex.get('billow',{}).items():shove+=np.array([n==name or b==name or k==name for n,b,k in zip(self.names,self.cloth,self.kinds)],float)[:,None]*complex(*vec)*self.p.k*self.far
        return root,th,np.radians(wind),shove
    def goal(self,an,x):
        """Where each point wants to be: partly the painted shape hung on its anchor, partly the painted step from the point before it."""
        root,th,wind,shove=an;D=self.D*np.exp(1j*th*(1-self.grav))[:,None];g=np.empty_like(self.rest);g[:,0]=root
        for i in range(1,self.N):g[:,i]=g[:,i-1]+D[:,i-1]*np.exp(1j*wind*(.55+.45*self.far[:,i]))
        if x is None:return g+shove
        near=g.copy();near[:,1:]=x[:,:-1]+(g[:,1:]-g[:,:-1]);m=self.run[:,None];return g*(1-m)+near*m+shove
    def reset(self,J,ex):self.an=self.anchors(J,ex);self.g=self.x=self.goal(self.an,None);self.x=self.x.copy();self.v=np.zeros_like(self.x);self.off=np.zeros_like(self.x)
    def step(self,an,ex,dt):
        x,v=self.x,self.v;self.an=an;g=self.goal(an,x);w=(2*math.pi*self.f*ex.get('stiff',1.))[:,None]*(1.3-.55*self.far);back=np.concatenate([v[:,:1],v[:,:-1]],1);off=x-g;acc=w*w*(g-x)-2*self.z[:,None]*w*(v-.3*back)
        k=self.sk
        if len(k)>1:
            o=off[k];m=self.next;nb=np.zeros_like(o);cnt=np.zeros((len(k),1));nb[1:]+=o[:-1]*m;cnt[1:]+=m;nb[:-1]+=o[1:]*m;cnt[:-1]+=m;acc[k]+=w[k]**2*.5*np.where(cnt>0,nb/np.maximum(cnt,1)-o,0)
        # Free points on springs, so that a body bobbing up and down cannot make them whirl; their lengths are put right when shown.
        v=v+acc*dt;new=x+v*dt;v[:,0]=(g[:,0]-x[:,0])/dt;new[:,0]=g[:,0];self.v=v;self.x=new;self.g=g
    def shown(self):
        rest=self.goal(self.an,None);x=self.x;out=np.empty_like(x);out[:,0]=x[:,0];soft=np.array([.8 if k in CLOTH else .45 for k in self.kinds])
        for i in range(1,self.N):
            d=rest[:,i]-rest[:,i-1];e=(x[:,i]-rest[:,i])-(x[:,i-1]-rest[:,i-1]);e=e.real+1j*e.imag*soft;a=np.angle((d+e)*np.conj(d)+1e-12);a=np.radians(62)*np.tanh(a/np.radians(62));step=d*np.exp(1j*a);n=np.abs(step);out[:,i]=out[:,i-1]+np.where(self.real[:,i-1],step*self.L[:,i-1]/np.maximum(n,1e-9),0)
        return out
    def calm(self,k):
        """k of what is still swinging is taken out: 1 is a complete rest. An action comes back to the first picture this way."""
        rest=self.goal(self.an,None);self.x=self.x+(rest-self.x)*k;self.v=self.v*(1-k)
    def put(self,J,ex=None):
        for c,row in zip(self.c,self.shown()):
            for i in range(len(c[1])):J[f'{c[0]}:{i}']=np.array([row[i].real,row[i].imag])
        self.stiff(J,ex or {})
    def stiff(self,J,ex):
        """The stiff parts: ex["pieces"]={"jaw": {"turn": 12, "x": 0, "y": 0, "size": 1}}, or only the angle."""
        if not self.pieces:return
        r=self.bulge([v[0] for v in self.pieces.values()],[v[2] for v in self.pieces.values()])
        for (n,(a,b,at,_,_)),z in zip(self.pieces.items(),r):
            o=ex.get('pieces',{}).get(n,{});o=o if isinstance(o,dict) else dict(turn=o);A,t=self.bone(J,at);g=z*np.array([ex.get('yaw',0),ex.get('nod',0)]);p=A@(a+g+np.array([o.get('x',0.),o.get('y',0.)]))+t
            J[f'{n}:0']=p;J[f'{n}:1']=p+rot(o.get('turn',0.))@(A@(b-a))*o.get('size',1.)
    def take(self,old):
        """Another painting takes over: what hangs on it goes on swinging as it did on the one before."""
        for i,n in enumerate(self.names):
            if n in old.names:
                j=old.names.index(n);m,k=self.count[i],old.count[j]
                for q in range(1,m):u=min(k-1,max(1,round(q*(k-1)/(m-1))));self.x[i,q]+=old.x[j,u]-old.g[j,u];self.v[i,q]=old.v[j,u]
