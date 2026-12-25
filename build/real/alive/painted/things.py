"""The canvas a picture is put together on, and things: pictures with a pivot that a hand holds, a head wears, or that are
free in the air. Lengths are body units, y runs down. Pictures are colour times cover, as floats."""
import math
from pathlib import Path
import numpy as np
from PIL import Image
from cut import blur,polygon,load,find
import pantry
R=math.radians

class Canvas:
    def __init__(self,size,ppu,org):self.W,self.H=size;self.ppu=ppu;self.org=np.array(org,float);self.a=np.zeros((self.H,self.W,4),np.float32)
    def over(self,c,x=0,y=0):
        """Lays a patch (colour times cover) over what is there, its corner at pixel x, y."""
        h,w=c.shape[:2];x0,y0=max(0,x),max(0,y);x1,y1=min(self.W,x+w),min(self.H,y+h)
        if x1<=x0 or y1<=y0:return
        c=c[y0-y:y1-y,x0-x:x1-x];d=self.a[y0:y1,x0:x1];d*=1-c[...,3:];d+=c
    def window(self,x0,y0,x1,y1):
        """The pixels of a part of the picture: their corner, and where each one is, in units."""
        a=np.floor((np.array([x0,y0])-self.org)*self.ppu).astype(int);b=np.ceil((np.array([x1,y1])-self.org)*self.ppu).astype(int);a=np.clip(a,0,[self.W,self.H]);b=np.clip(b,0,[self.W,self.H])
        if (b<=a).any():return None
        X,Y=np.meshgrid((np.arange(a[0],b[0])+.5)/self.ppu+self.org[0],(np.arange(a[1],b[1])+.5)/self.ppu+self.org[1]);return a[0],a[1],X.astype(np.float32),Y.astype(np.float32)
    def paint(self,cover,colour,x,y):
        """A cover (0 to 1) in one colour or in a field of colours (0 to 255)."""
        c=np.asarray(colour,np.float32)/255;c=np.broadcast_to(c,(*cover.shape,3));k=np.clip(cover,0,1)[...,None].astype(np.float32);self.over(np.concatenate([np.clip(c,0,1)*k,k],-1),x,y)
    def shade(self,cover,x,y,colour=(24,12,20)):
        """Darkens only what is already painted: the shadow a thing throws on the body."""
        h,w=cover.shape;x0,y0=max(0,x),max(0,y);x1,y1=min(self.W,x+w),min(self.H,y+h)
        if x1<=x0 or y1<=y0:return
        k=np.clip(cover[y0-y:y1-y,x0-x:x1-x],0,1)[...,None];d=self.a[y0:y1,x0:x1];d[...,:3]=d[...,:3]*(1-k)+np.asarray(colour,np.float32)/255*k*d[...,3:]

class Picture:
    """One thing: its picture in several sizes, how many of its pixels make a unit, and the point it turns about."""
    def __init__(self,rgba,ppu,pivot):
        a=np.asarray(rgba,np.float32);a=np.concatenate([a[...,:3]*a[...,3:],a[...,3:]],-1);self.levels=[(np.pad(a,((2,2),(2,2),(0,0))),ppu,(pivot[0]+2,pivot[1]+2))]
        while min(self.levels[-1][0].shape[:2])>24:
            t,z,(x,y)=self.levels[-1];h,w=t.shape[0]//2*2,t.shape[1]//2*2;t=t[:h,:w];self.levels.append(((t[::2,::2]+t[1::2,::2]+t[::2,1::2]+t[1::2,1::2])/4,z/2,(x/2,y/2)))
    def draw(self,C,at,angle=0.,size=1.,flip=False,squash=(1.,1.),alpha=1.,shade=.3,light=None):
        """light: a colour the thing is dyed with, with its strength: ((r,g,b),.3)."""
        if size<=.01 or alpha<=.01:return
        want=C.ppu*1.7/size;t,z,(px,py)=min(self.levels,key=lambda l:abs(math.log(l[1]/want)) if l[1]>=want*.7 else 9);h,w=t.shape[:2];sx,sy=size*squash[0]*(-1 if flip else 1),size*squash[1]
        c,s=math.cos(R(angle)),math.sin(R(angle));cor=[((x-px)/z*sx,(y-py)/z*sy) for x in (0,w) for y in (0,h)];cor=[(at[0]+c*x-s*y,at[1]+s*x+c*y) for x,y in cor];xs,ys=zip(*cor);win=C.window(min(xs)-.6,min(ys)-.6,max(xs)+.6,max(ys)+.6)
        if not win:return
        x0,y0,X,Y=win;acc=0;q=.25/C.ppu
        for dx in (-q,q):
            for dy in (-q,q):
                u,v=X+dx-at[0],Y+dy-at[1];a,b=(c*u+s*v)/sx*z+px-.5,(-s*u+c*v)/sy*z+py-.5;i,j=np.floor(b).astype(int),np.floor(a).astype(int);f,g=(b-i)[...,None],(a-j)[...,None];ok=((i>=0)&(j>=0)&(i<h-1)&(j<w-1))[...,None];i=np.clip(i,0,h-2);j=np.clip(j,0,w-2)
                acc=acc+(t[i,j]*(1-f)*(1-g)+t[i,j+1]*(1-f)*g+t[i+1,j]*f*(1-g)+t[i+1,j+1]*f*g)*ok
        acc=(acc/4*alpha).astype(np.float32)
        if light:col,k=light;acc[...,:3]=acc[...,:3]*(1-k)+np.asarray(col,np.float32)/255*k*acc[...,3:]
        if shade:m=int(round(.35*C.ppu));C.shade(blur(np.pad(acc[...,3],3),max(.6,.16*C.ppu))*shade,x0-3+m//2,y0-3+m)
        C.over(acc,x0,y0)

class Props:
    """The things of one character: "props" in the description, and PROPS in its moves.py."""
    def __init__(self,cast):self.cast=cast;self.own={};self.done={}
    def get(self,name):
        if name in self.done:return self.done[name]
        if name in self.own:q=Picture(*self.own[name]())
        elif (o:=self.cast.d.get('props',{}).get(name)) is not None:
            d=self.cast.d;pic=o['picture'];p=self.cast.p.get(pic);home=Path(self.cast.path).parent;a=p.rgba.copy() if p is not None else load(home/pic if (home/pic).is_file() else find(d['source'],pic));h,w=a.shape[:2]
            if 'poly' in o:a[...,3]*=np.clip(blur(polygon((h,w),o['poly']),.5)*1.1,0,1)
            for e in o.get('erase',()):a[...,3]*=1-polygon((h,w),e)
            ys,xs=np.nonzero(a[...,3]>.03);x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
            if 'tall' in o:ppu=(y1-y0)/o['tall']
            elif 'ppu' in o:ppu=o['ppu']
            elif p is not None:ppu=p.ppu
            else:raise ValueError(f'prop {name}: say how tall it is in units ("tall")')
            v=o.get('pivot',[(x0+x1)/2,(y0+y1)/2]);q=Picture(a[y0:y1,x0:x1],ppu,(v[0]-x0,v[1]-y0));q.angle=o.get('angle',0.)
        elif name in pantry.THINGS:q=Picture(*pantry.THINGS[name]())
        else:raise ValueError(f'no prop called {name}: it is neither in PROPS of moves.py nor in "props" of the description nor in pantry.py')
        q.angle=getattr(q,'angle',0.);self.done[name]=q;return q

def where(A,J,ex,t):
    """The place and the angle of a thing: in a hand, on a bone, or free."""
    off=np.array(t.get('off',(0.,0.)),float);a=t.get('angle',0.)
    if 'hand' in t:
        s=t['hand'];wr,ha=J['wr.'+s],J['ha.'+s];d=ha-wr;turn=math.degrees(math.atan2(-d[0],d[1]));p=wr+d*t.get('grip',.6);m=R(turn);c,q=math.cos(m),math.sin(m)
        if t.get('level'):return p+off,a
        return p+np.array([c*off[0]-q*off[1],q*off[0]+c*off[1]]),turn+a
    if 'on' in t:
        M,b=A.swing.bone(J,t['on']);v=A.p.unit(t['point']) if 'point' in t else A.p.J[t.get('joint','head')]
        if t['on']=='head':v=v+A.swing.bulge([v],['head'])[0]*np.array([ex.get('yaw',0),ex.get('nod',0)])
        return M@(v+off)+b,math.degrees(math.atan2(M[1,0]-M[0,1],M[0,0]+M[1,1]))+a
    return np.array(t['at'],float)+off,a
def draw_thing(C,A,J,ex,what,kw=None):
    if callable(what):what(C,**(kw or {}));return
    t=what;p,a=where(A,J,ex,t);q=A.cast.props.get(t['prop'])
    if ex.get('squash') and ('hand' in t or 'on' in t):
        from actor import pressed
        p=pressed(p,ex['squash'])
    q.draw(C,p,a+q.angle+t.get('swung',0.),t.get('size',1.)*A.k**t.get('grow',1),t.get('flip',False),t.get('squash',(1.,1.)),t.get('alpha',1.),t.get('shade',.3),t.get('light'))
