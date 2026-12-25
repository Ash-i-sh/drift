"""Things made of numbers instead of a picture file: soft shapes with a height, lit from the upper left like the paintings.
    c=Clay(6,4); c.ball(0,0,2.6,1.5,(222,150,84)); c.score([(-2,0),(2,0)],.16); return c.done(pivot=(0,1))
Lengths in units, the middle of the canvas is 0,0, colours 0 to 255. What is made later lies on top."""
import math
import numpy as np
from cut import blur
def noise(X,Y,seed=0,size=1.):
    """Soft even noise between 0 and 1."""
    x,y=np.asarray(X,float)/size,np.asarray(Y,float)/size;i,j=np.floor(x).astype(np.int64),np.floor(y).astype(np.int64);f,g=x-i,y-j;f=f*f*(3-2*f);g=g*g*(3-2*g)
    def h(a,b):n=(a*374761393+b*668265263+seed*974711)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;return ((n^(n>>16))&0xffff)/65535.
    return (h(i,j)*(1-f)+h(i+1,j)*f)*(1-g)+(h(i,j+1)*(1-f)+h(i+1,j+1)*f)*g
class Clay:
    def __init__(self,w,h,ppu=26):
        self.ppu=ppu;W,H=int(w*ppu),int(h*ppu);self.X,self.Y=np.meshgrid((np.arange(W)+.5)/ppu-w/2,(np.arange(H)+.5)/ppu-h/2);self.w,self.h_=w,h
        self.a=np.zeros((H,W));self.h=np.zeros((H,W));self.c=np.zeros((H,W,3));self.gloss=np.zeros((H,W))
    def lay(self,sd,height,colour,gloss=.25,alpha=1.):
        """sd: how far inside a pixel is, in units."""
        k=np.clip(sd*self.ppu+.5,0,1)*alpha;col=np.asarray(colour,float)/255;self.c=self.c*(1-k[...,None])+col*k[...,None];self.h=self.h*(1-k)+height*k;self.gloss=self.gloss*(1-k)+gloss*k;self.a=self.a+k*(1-self.a);self.last=k;return self
    def ball(self,x,y,rx,ry=None,colour=(200,120,80),angle=0.,up=1.,base=0.,gloss=.25):
        ry=ry or rx;c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle));u,v=self.X-x,self.Y-y;u,v=(c*u+s*v)/rx,(-s*u+c*v)/ry;d=np.hypot(u,v);return self.lay((1-d)*min(rx,ry),base+up*min(rx,ry)*np.sqrt(np.clip(1-d*d,0,1)),colour,gloss)
    def rod(self,pts,r,colour=(200,120,80),up=1.,base=0.,gloss=.25):
        """A round stick through points, r one radius or one for each point."""
        r=list(r) if isinstance(r,(list,tuple)) else [r]*len(pts);best=np.full(self.a.shape,-9.);height=np.zeros(self.a.shape)
        for (x0,y0),(x1,y1),r0,r1 in zip(pts,pts[1:],r,r[1:]):
            dx,dy=x1-x0,y1-y0;l=dx*dx+dy*dy or 1e-9;t=np.clip(((self.X-x0)*dx+(self.Y-y0)*dy)/l,0,1);q=r0+(r1-r0)*t;d=np.hypot(self.X-x0-dx*t,self.Y-y0-dy*t);sd=q-d;m=sd>best;best=np.where(m,sd,best);height=np.where(m,base+up*np.sqrt(np.clip(q*q-d*d,0,None)),height)
        return self.lay(best,height,colour,gloss)
    def slab(self,poly,colour=(200,120,80),thick=.4,edge=.25,base=0.,gloss=.2):
        """A flat piece with a rounded rim."""
        n=len(poly);ins=np.zeros(self.a.shape,bool);d=np.full(self.a.shape,9.)
        for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1]):
            dx,dy=x1-x0,y1-y0;l=dx*dx+dy*dy or 1e-9;t=np.clip(((self.X-x0)*dx+(self.Y-y0)*dy)/l,0,1);d=np.minimum(d,np.hypot(self.X-x0-dx*t,self.Y-y0-dy*t));ins^=((y0>self.Y)!=(y1>self.Y))&(self.X<x0+dx*(self.Y-y0)/(dy or 1e-9))
        sd=np.where(ins,d,-d);q=np.clip(sd/edge,0,1);return self.lay(sd,base+thick*np.sqrt(1-(1-q)**2),colour,gloss)
    def score(self,pts,width=.12,deep=.5,dark=.35,colour=None):
        """A groove, or with a colour a painted line. Only on what is already there."""
        d=np.full(self.a.shape,9.)
        for (x0,y0),(x1,y1) in zip(pts,pts[1:]):dx,dy=x1-x0,y1-y0;l=dx*dx+dy*dy or 1e-9;t=np.clip(((self.X-x0)*dx+(self.Y-y0)*dy)/l,0,1);d=np.minimum(d,np.hypot(self.X-x0-dx*t,self.Y-y0-dy*t))
        k=np.clip(1-(d/width)**2,0,1)*(self.a>.5)
        if colour is None:self.h-=k*width*deep;self.c*=(1-k*dark)[...,None]
        else:q=np.clip((width-d)*self.ppu+.5,0,1)*(self.a>.5);self.c=self.c*(1-q[...,None])+np.asarray(colour,float)/255*q[...,None];self.h+=q*width*.25*deep
        return self
    def grain(self,colour,amount=.4,size=.3,seed=1,rough=.05,where=None):
        """Spots of another colour and a rough skin, on everything so far or only on the last piece (where='last')."""
        n=noise(self.X,self.Y,seed,size)*.65+noise(self.X,self.Y,seed+7,size*.45)*.35;k=np.clip((n-.5)*3+.0,0,1)*amount*(self.last if where=='last' else 1);self.c=self.c*(1-k[...,None])+np.asarray(colour,float)/255*k[...,None];self.h+=(n-.5)*rough*(self.last if where=='last' else self.a>.5);return self
    def cut(self,x,y,rx,ry=None,angle=0.):
        """Takes a round bite out."""
        ry=ry or rx;c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle));u,v=self.X-x,self.Y-y;d=np.hypot((c*u+s*v)/rx,(-s*u+c*v)/ry);self.a*=np.clip((d-1)*min(rx,ry)*self.ppu+.5,0,1);k=np.clip(1-(d-1)*min(rx,ry)/.18,0,1)*(d>1);self.h-=k*.12;return self
    def done(self,pivot=(0.,0.),dark=(.42,.30,.38),rim=.5,shine=1.):
        """Light, shadow in the grooves, a darker rim. Gives what the tool wants: picture, pixels a unit, pivot in pixels."""
        z=self.ppu;h=blur((self.h*(self.a>.02)).astype(np.float32),.8);gy,gx=np.gradient(h*z);n=1/np.sqrt(gx*gx+gy*gy+1);L=np.array([-.46,-.66,.60]);lit=np.clip((-gx*L[0]-gy*L[1]+L[2])*n,0,1);H=L+np.array([0,0,1.]);H=H/np.linalg.norm(H);sp=np.clip((-gx*H[0]-gy*H[1]+H[2])*n,0,1)**34
        cave=np.clip((blur(h,.22*z)-h)*2.2,0,.6);l=(.30+.86*lit)*(1-cave);d=np.asarray(dark);col=self.c*(d+(1-d)*np.clip(l,0,1)[...,None])*(.72+.42*np.clip(l,0,1.2))[...,None]+(sp*self.gloss*shine)[...,None]*np.array([1.,.97,.9])
        e=np.clip(blur(self.a.astype(np.float32),.07*z+.5)*2-1,0,1);col*=(1-rim*(1-e)**2)[...,None];return np.concatenate([np.clip(col,0,1),self.a[...,None]],-1).astype(np.float32),z,((pivot[0]+self.w/2)*z,(pivot[1]+self.h_/2)*z)
