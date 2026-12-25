"""Effects painted by numpy, soft, lit from the upper left like the paintings. Every one is a plain function:
    fx.steam(C, at=(x, y), t=.3, seed=2)
C is the canvas; places and lengths are body units, y runs down, angles are degrees with 0 to the right and 90 down.
t runs from 0 to 1. "Round" effects (steam, flame, notes, petals with loops=1) begin where they end, so they fit a loop.
"Once" effects (burst, dust, sparks with once=True, flash, ring) are over at t=1. In a move they are written as a thing:
    ex['things'].append(('front', fx.steam, dict(at=(3, -9), t=t)))
A glow is only a soft colour: it cannot make the desktop behind it lighter. So give bright things a clear shape too."""
import math
import numpy as np
from clay import noise
TAU=2*math.pi;R=math.radians
sm=lambda x:max(0.,min(1.,x))**2*(3-2*max(0.,min(1.,x)))
soft=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def rnd(seed,n,*more):
    """n rows of even random numbers, always the same for the same seed."""
    return np.random.default_rng([int(seed)&0xffffff,*[int(m) for m in more]]).random((n,8))
def mixc(a,b,k):return tuple(x+(y-x)*k for x,y in zip(a,b))
def ramp(stops,v):
    """A field of colours: stops [(value, (r,g,b)), ...]."""
    xs=[s[0] for s in stops];return np.stack([np.interp(v,xs,[s[1][i] for s in stops]) for i in range(3)],-1)
def bounds(pts,rim):p=np.array([q[:2] for q in pts],float);return (*(p.min(0)-rim),*(p.max(0)+rim))

# ---- simple marks ------------------------------------------------------------------------------------------------
def blob(C,x,y,rx,ry=None,colour=(255,255,255),alpha=1.,angle=0.,edge=.35):
    """A round spot; edge is how much of it is soft, 1 a mere haze."""
    ry=ry or rx;m=max(rx,ry)*1.05+.2;w=C.window(x-m,y-m,x+m,y+m)
    if not w:return
    x0,y0,X,Y=w;c,s=math.cos(R(angle)),math.sin(R(angle));d=np.hypot((c*(X-x)+s*(Y-y))/rx,(-s*(X-x)+c*(Y-y))/ry);C.paint(soft((1-d)/max(edge,.02))*alpha,colour,x0,y0)
def stroke(C,pts,width,colour,alpha=1.,edge=.35):
    """A line through points, its width one number or one for each point."""
    pts=[tuple(p[:2]) for p in pts];ws=list(width) if isinstance(width,(list,tuple,np.ndarray)) else [width]*len(pts);w=C.window(*bounds(pts,max(ws)+.3))
    if not w or len(pts)<2:return
    x0,y0,X,Y=w;best=np.full(X.shape,-9.,np.float32)
    for (ax,ay),(bx,by),r0,r1 in zip(pts,pts[1:],ws,ws[1:]):
        dx,dy=bx-ax,by-ay;l=dx*dx+dy*dy or 1e-9;t=np.clip(((X-ax)*dx+(Y-ay)*dy)/l,0,1);r=np.maximum(r0+(r1-r0)*t,.02);best=np.maximum(best,(1-np.hypot(X-ax-dx*t,Y-ay-dy*t)/r)*np.minimum(1,r*C.ppu))
    C.paint(soft(best/max(edge,.02))*alpha,colour,x0,y0)
def glow(C,at,r=3.,colour=(255,190,90),alpha=.5,pts=None):
    """A soft light round a point, or along points."""
    pts=pts or [at];w=C.window(*bounds(pts,r*1.7))
    if not w:return
    x0,y0,X,Y=w;D=np.zeros(X.shape,np.float32)
    for p in pts:D=np.maximum(D,np.exp(-((X-p[0])**2+(Y-p[1])**2)/(r*r*.42)))
    C.paint(D*alpha,colour,x0,y0)
def shape(C,kind,x,y,size=1.,angle=0.,colour=(230,60,90),alpha=1.,turn=1.):
    """A small solid sign: heart, star, drop, leaf, petal, coin, bubble, note, pair, spark, flake, tooth. turn (-1 to 1) flips it like a leaf in the air."""
    from clay import Clay
    m=size*1.35;w=C.window(x-m,y-m,x+m,y+m)
    if not w:return
    x0,y0,X,Y=w;c,s=math.cos(R(angle)),math.sin(R(angle));wide=max(.16,abs(turn));u,v=(c*(X-x)+s*(Y-y))/size/wide,(-s*(X-x)+c*(Y-y))/size;px=1/(size*C.ppu);col=np.array(colour,float);hi=.5
    if kind=='heart':
        a=np.abs(u)*1.08;b=-v*1.02+.12;sd=np.where(a+b>1,.36-np.hypot(a-.5,b-.5)/1.38,np.minimum(.5,.0+(1-(a+(1-b)*.62))*.42));sd=np.where((b<.5)&(a+b<=1),np.minimum((b+.78-a*1.28)*.55,.4),sd)
    elif kind in ('star','spark','flake'):
        n=dict(star=5,spark=4,flake=6)[kind];th=np.arctan2(v,u)+math.pi/2;r=np.hypot(u,v);k=np.abs(((th/TAU*n)%1)-.5)*2;inner=dict(star=.45,spark=.13,flake=.2)[kind];sd=(inner+(1-inner)*k**dict(star=1.25,spark=4.,flake=5.)[kind]-r)*.5
    elif kind=='drop':r=np.hypot(u,(v-.28));t=np.clip((v+1)/1.2,0,1);sd=np.where(v>.15,.55-r,.55*t**.9*1.-np.abs(u))*.8
    elif kind in ('leaf','petal'):q=np.clip((v+1)/2,0,1);sd=(.62 if kind=='petal' else .42)*np.sin(math.pi*q**(.62 if kind=='petal' else .8))*np.where(np.abs(v)<1,1,0)-np.abs(u)-np.where(np.abs(v)>=1,.3,0)
    elif kind in ('note','pair'):
        head=lambda hx,hy:1-np.hypot((c0:=(u-hx)*.94-(v-hy)*.34)/.32,((u-hx)*.34+(v-hy)*.94)/.23)
        stem=lambda sx,a_,b_:np.minimum(.075-np.abs(u-sx),np.minimum(v-a_,b_-v))
        if kind=='note':sd=np.maximum(np.maximum(head(-.12,.68)*.25,stem(.15,-.92,.66)),.13-np.abs((v+.62)-(u-.15)*.9)-np.where((u<.15)|(u>.62),.3,0))
        else:sd=np.maximum.reduce([head(-.58,.62)*.25,head(.42,.46)*.25,stem(-.32,-.74,.6),stem(.68,-.9,.44),np.where((u>-.39)&(u<.75),.13-np.abs(v+.80-(-.16*(u+.32))),-.3)])
    elif kind=='tooth':sd=.5-np.maximum(np.abs(u),np.abs(v))
    else:sd=1-np.hypot(u,v)
    k=np.clip(sd/px*.9+.5,0,1);q=np.clip(sd/.34,0,1);light=np.clip(.62-.42*(u*wide*c-v*s)*.7-.55*v+.12*q,0,1.35)*(.72+.28*q)
    if kind=='bubble':
        rim=np.clip(1-np.abs(np.hypot(u,v)-.9)/.13,0,1);hot=np.exp(-((u+.4)**2+(v+.45)**2)/.03)+.5*np.exp(-((u-.35)**2+(v-.5)**2)/.05);C.paint(np.clip(.16*k+.62*rim*k+.9*hot*k,0,1)*alpha,np.clip(col+(255-col)*np.clip(hot+.35*(u<0),0,1)[...,None],0,255),x0,y0);return
    f=col*(light[...,None])
    if kind=='coin':ring=np.clip(1-np.abs(np.hypot(u,v)-.72)/.08,0,1);f=f*(1-.35*ring[...,None]);hi=.9
    if kind in ('heart','coin','drop','star'):f=f+(255-f)*(np.exp(-((u+.32)**2+(v+.36)**2)/.035)*hi)[...,None]
    if kind=='spark':f=np.broadcast_to(col,f.shape)   # light itself: no shaded side
    if kind in ('petal','leaf'):f=col*np.clip(.80+.34*light,0,1.12)[...,None]*(1-.22*np.clip(1-np.abs(u)/.07,0,1)*(np.abs(v)<.7))[...,None];f=f if turn>0 else f*.86
    C.paint(k*alpha,np.clip(f,0,255),x0,y0)

# ---- clouds: steam, dust, mist --------------------------------------------------------------------------------------
def cloud(C,puffs,light=(250,250,252),dark=(176,186,204),alpha=.7,rough=.5,seed=1,thick=1.5):
    """Many soft puffs (x, y, radius, how dense) as one body of vapour with a bright and a shaded side."""
    puffs=[p for p in puffs if p[3]>.01]
    if not puffs:return
    r=max(p[2] for p in puffs);w=C.window(*bounds(puffs,r*1.5+.4))
    if not w:return
    x0,y0,X,Y=w;D=np.zeros(X.shape,np.float32);U=np.zeros(X.shape,np.float32)
    for x,y,r,a in puffs:q=np.exp(-((X-x)**2+(Y-y)**2)/(r*r*.5))*a;D+=q;U+=q*((X-x)*.55+(Y-y)*.8)/r
    if rough:n=noise(X,Y,seed,1.3)*.6+noise(X,Y,seed+3,.6)*.4;D=D*(1-rough+rough*2*n)
    k=np.clip(1-np.exp(-D*thick)-.04,0,1);side=np.clip(.5-U/np.maximum(D,.02)*.85,0,1)[...,None];C.paint(soft(k*1.12)*alpha,np.asarray(dark)*(1-side)+np.asarray(light)*side,x0,y0)
def steam(C,at,t,seed=1,tall=8.,wide=1.5,n=8,alpha=.85,loops=1,drift=1.2,light=(255,255,255),dark=(150,162,188),strength=1.):
    """Rises, sways and thins out. at may be a function of the time: then every puff starts where the source was."""
    z=rnd(seed,n);puffs=[]
    for i in range(n):
        u=(t*loops+i/n+.35/n*z[i,0])%1;b=t-u/loops;x,y=at(b%1) if callable(at) else at;puffs.append((x+drift*math.sin(TAU*(u*.8+z[i,1]*.35))*u+(z[i,2]-.5)*wide*.6,y-tall*u**.85,wide*(.32+.85*u),strength*sm(u/.12)*(1-sm((u-.35)/.65))))
    cloud(C,puffs,light,dark,alpha,.55,seed)
def dust(C,at,t,seed=1,wide=5.,tall=1.8,n=9,alpha=.8,light=(222,206,180),dark=(138,118,98),both=True):
    """Once: thrown up at the feet, runs out along the floor and is gone. at: the floor under them."""
    if not 0<t<1:return
    z=rnd(seed,n);puffs=[]
    for i in range(n):s=(1 if i%2 else -1) if both else 1;e=1-(1-t)**2.4;d=wide*(.35+.65*z[i,0])*e;puffs.append((at[0]+s*d,at[1]-.35-tall*z[i,1]*e*(1-.35*t),(.45+.8*z[i,2])*(.55+.9*t),(1-t)**1.3))
    cloud(C,puffs,light,dark,alpha,.6,seed)
def burst(C,at,t,seed=1,r=5.,n=12,alpha=.85,light=(255,255,255),dark=(158,170,198)):
    """Once: a puff in all directions, as when something appears."""
    if not 0<t<1:return
    z=rnd(seed,n);e=1-(1-t)**3;cloud(C,[(at[0]+math.cos(TAU*(i+z[i,0]*.7)/n)*r*e*(.6+.4*z[i,1]),at[1]+math.sin(TAU*(i+z[i,0]*.7)/n)*r*e*(.6+.4*z[i,1]),r*.26*(.6+t),(1-t)**1.2) for i in range(n)],light,dark,alpha,.5,seed)

# ---- things that fly -----------------------------------------------------------------------------------------------
HOT=[(0.,(120,26,10)),(.35,(240,96,20)),(.7,(255,196,70)),(1.,(255,250,214))]
def sparks(C,at,t,seed=1,n=16,speed=11.,aim=-90.,spread=70.,fall=20.,life=.45,once=False,colours=HOT,size=.15,seconds=1.):
    """Hot grains that fly off, fall and go dark. A stream that fits a loop, or once=True for one shower at t=0."""
    z=rnd(seed,n)
    for i in range(n):
        u=(t-0.)/life if once else ((t+z[i,0])%1)/life
        if not 0<=u<=1 or once and z[i,0]*.12>u:continue
        a=R(aim+(z[i,1]-.5)*2*spread);v=speed*(.45+.55*z[i,2]);b=(t-u*life)%1;x,y=at(b) if callable(at) else at;T=u*life*seconds
        def p(s):s=max(0,s);return x+math.cos(a)*v*s,y+math.sin(a)*v*s+fall*s*s/2
        c=ramp(colours,np.array([1-u]))[0];q=p(T);o=p(T-.05-.03*z[i,3]);stroke(C,[o,q],[size*.3,size*(1.15-.6*u)],c,1-u**3,.5);blob(C,*q,size*2.6,colour=c,alpha=.28*(1-u),edge=1.)
def petals(C,at,t,seed=1,n=12,aim=0.,spread=28.,reach=11.,fall=5.,life=.7,size=.75,colours=((250,140,18),(255,176,40),(236,104,10)),once=False,kind='petal',flutter=1.1,turns=2.,start=.14):
    """Petals, leaves or paper that are blown away and sail down. once=True: all of them at t=0 to `start`."""
    z=rnd(seed,n);out=[]
    for i in range(n):
        b=z[i,0]*start if once else z[i,0];u=(t-b)/life if once else ((t-b)%1)/life
        if not 0<u<1:continue
        x,y=at(b) if callable(at) else at;a=R(aim+(z[i,1]-.5)*2*spread);d=reach*(.45+.55*z[i,2])*(1-(1-u)**2.2);w=TAU*(turns*u*(.7+.6*z[i,4])+z[i,3]);x2=x+math.cos(a)*d+flutter*u*math.sin(w);y2=y+math.sin(a)*d+fall*u*u*(.6+.8*z[i,5])+.35*flutter*u*math.cos(w*1.3)
        shape(C,kind,x2,y2,size*(.7+.5*z[i,6])*sm(u/.08)*(1-.4*sm((u-.75)/.25)),math.degrees(w)*.9+z[i,1]*360,colours[i%len(colours)],1-sm((u-.72)/.28),(1 if math.cos(w*1.7+i)>0 else -1)*(.42+.58*abs(math.cos(w*1.7+i))));out.append((x2,y2))
    return out
def crumbs(C,at,t,seed=1,n=7,reach=2.6,fall=7.,size=.34,colours=((232,186,120),(206,146,82),(246,214,160)),aim=-90.,spread=80.):
    """Once: bits that jump off a bite, a hit or a break and fall."""
    if not 0<t<1:return
    for i,z in enumerate(rnd(seed,n)):
        a=R(aim+(z[0]-.5)*2*spread);d=reach*(.35+.65*z[1])*t**.8;blob(C,at[0]+math.cos(a)*d,at[1]+math.sin(a)*d*.8+fall*t*t*(.5+.6*z[2]),size*(.5+.6*z[3]),size*(.4+.5*z[4]),colours[i%len(colours)],1-sm((t-.7)/.3),z[5]*180,.4)
def notes(C,at,t,seed=1,n=3,tall=9.,drift=2.4,size=1.25,colours=((92,108,232),(236,92,140),(40,176,140)),loops=1):
    """Notes that rise swaying, one after the other."""
    z=rnd(seed,n)
    for i in range(n):u=(t*loops+i/n)%1;w=TAU*(u*1.1+z[i,0]);shape(C,'pair' if i%3==1 else 'note',at[0]+drift*(u*.9*(1 if i%2 else -.6)+.35*math.sin(w)),at[1]-tall*u,size*sm(u/.14)*(1-.25*u),14*math.sin(w),colours[i%len(colours)],1-sm((u-.7)/.3))
def rain(C,at,t,seed=1,n=8,kind='heart',tall=8.,wide=5.,size=.9,colours=((235,60,90),),loops=1,up=True):
    """Signs (hearts, stars, coins, bubbles) that rise or come down over a width, round and round."""
    z=rnd(seed,n)
    for i in range(n):u=(t*loops+z[i,0])%1;w=TAU*(u+z[i,1]);shape(C,kind,at[0]+(z[i,2]-.5)*wide+.6*math.sin(w),at[1]+(-tall*u if up else tall*u),size*(.6+.5*z[i,3])*sm(u/.14),12*math.sin(w) if kind!='coin' else 0,colours[i%len(colours)],1-sm((u-.7)/.3),math.cos(w*2) if kind=='coin' else 1.)

# ---- fire, water, ice, lightning -------------------------------------------------------------------------------------
FIRE=[(0.,(150,24,8)),(.3,(232,70,14)),(.55,(255,142,30)),(.78,(255,214,92)),(1.,(255,252,226))]
BLUEFIRE=[(0.,(16,40,150)),(.3,(24,96,226)),(.55,(70,170,255)),(.78,(170,226,255)),(1.,(250,254,255))]
def flame(C,pts,t,seed=1,size=1.5,tall=4.5,n=16,rate=3,blow=(0.,-1.),stops=FIRE,alpha=.95,power=1.):
    """Fire along a limb: tongues start on the line through pts, run up (or where blow points) and pinch off. rate: whole
    rounds in a loop. Lay it once under and once over the limb with another seed and less alpha, and the limb burns."""
    pts=[np.array(p[:2],float) for p in pts];pts=pts if len(pts)>1 else pts*2;z=rnd(seed,n);b=np.array(blow,float);b/=max(1e-6,np.hypot(*b));side=np.array([-b[1],b[0]]);seg=[np.hypot(*(q-p)) for p,q in zip(pts,pts[1:])];total=sum(seg) or 1e-6;w=C.window(*(np.min(pts,0)-tall*1.3-size),*(np.max(pts,0)+tall*1.3+size))
    if not w or power<=0:return
    x0,y0,X,Y=w;D=np.zeros(X.shape,np.float32)
    def on(k):
        d=k*total
        for p,q,l in zip(pts,pts[1:],seg):
            if d<=l or q is pts[-1]:return p+(q-p)*min(1.,d/(l or 1e-6))
            d-=l
    for i in range(n):
        u=(t*rate+z[i,0])%1;o=on((i+z[i,1])/n);up=tall*(.55+.6*z[i,2])*power;c=o+b*up*u**.8+side*(.55*size*math.sin(TAU*(u*1.2+z[i,3]))*u+(z[i,4]-.5)*size*.5);r=size*(.62+.4*z[i,5])*(1-.72*u)*power**.5;dx,dy=X-c[0],Y-c[1];a=dx*b[0]+dy*b[1];s=dx*side[0]+dy*side[1];long=np.where(a>0,1.9,1.05);D+=np.exp(-((a/(r*long))**2+(s/(r*(1-.35*np.clip(a/r,0,1.4))))**2)*1.5)*(1-u)**.7
    D*=.86+.28*noise(X-b[0]*t*tall*rate*2,Y-b[1]*t*tall*rate*2,seed,.8);k=soft((D-.16)/.30);C.paint(k*alpha*np.clip(.55+D*.6,0,1),ramp(stops,np.clip((D-.12)/1.35,0,1)),x0,y0)
def water(C,blobs,t=0.,seed=1,deep=(22,104,184),pale=(150,222,250),alpha=.88,wobble=.12,hold=1.):
    """Water that holds together: round lumps (x, y, radius) run into each other as one body with a skin, a bright edge and a light in it."""
    blobs=[b for b in blobs if b[2]>.05]
    if not blobs:return
    z=rnd(seed,len(blobs));m=max(b[2] for b in blobs);w=C.window(*bounds(blobs,m*1.6))
    if not w:return
    x0,y0,X,Y=w;F=np.zeros(X.shape,np.float32)
    for (x,y,r),q in zip(blobs,z):
        a=np.arctan2(Y-y,X-x);r2=r*(1+wobble*np.sin(3*a+TAU*(t+q[0]))*.6+wobble*np.sin(2*a-TAU*(t*2+q[1]))*.5);d2=((X-x)**2+(Y-y)**2)/np.maximum(r2*r2,1e-4);F+=np.exp(-d2*1.15*hold)
    F0=math.exp(-1.15);e=F-F0;gy,gx=np.gradient(F);g=np.hypot(gx,gy)*C.ppu+1e-3;k=np.clip(e/(g/C.ppu)*.8+.5,0,1);h=np.sqrt(np.clip(e/(1-F0),0,1));hy,hx=np.gradient(h*m*C.ppu*.8);nz=1/np.sqrt(hx*hx+hy*hy+1);lit=np.clip((hx*.46+hy*.66)*nz*1.+.5,0,1);wave=noise(X+t*2.*0+math.sin(TAU*t)*.5,Y+math.cos(TAU*t)*.5,seed,1.1)
    col=ramp([(0.,deep),(.55,mixc(deep,pale,.55)),(1.,pale)],np.clip(1-lit*.75-.25*h+.25*(wave-.5),0,1));rim=np.clip(1-e/.16,0,1)*k;hot=np.clip((.34-lit)*4,0,1)*h**.4*(h<.93);foam=np.clip((wave-.62)*6,0,1)*.35
    col=col+(255-col)*np.clip(.72*rim*(lit<.62)+.85*hot+foam,0,1)[...,None];C.paint(k*np.clip(alpha*(.74+.26*(1-h))+.3*hot+.2*rim,0,1),np.clip(col,0,255),x0,y0)
def splash(C,at,t,seed=1,n=12,reach=6.,aim=-90.,spread=70.,fall=9.,size=.5,**k):
    """Once: drops thrown out of a body of water."""
    if not 0<t<1:return
    z=rnd(seed,n);e=t;water(C,[(at[0]+math.cos(R(aim+(q[0]-.5)*2*spread))*reach*(.4+.6*q[1])*e,at[1]+math.sin(R(aim+(q[0]-.5)*2*spread))*reach*(.4+.6*q[1])*e+fall*e*e*.6,size*(.5+.7*q[2])*(1-t**2)) for q in z],t,seed,**k)
def lightning(C,a,b,seed=1,width=.26,rough=.22,branches=2,colour=(120,170,255),core=(255,255,255),alpha=1.,glows=.35):
    """A bolt from a to b. Give it another seed every one or two pictures and it lives."""
    g=np.random.default_rng([int(seed)&0xffffff,5])
    def bolt(p,q,depth,amp):
        pts=[np.array(p,float),np.array(q,float)]
        for _ in range(depth):
            out=[pts[0]]
            for u,v in zip(pts,pts[1:]):d=v-u;n=np.array([-d[1],d[0]]);out+=[(u+v)/2+n*(g.random()-.5)*2*amp,v]
            pts=out
        return pts
    main=bolt(a,b,4,rough);lines=[(main,width)]
    for _ in range(branches):
        i=int(g.integers(3,len(main)-3));d=main[min(i+3,len(main)-1)]-main[i];m=R((g.random()-.5)*90+math.copysign(24,g.random()-.5));d=np.array([math.cos(m)*d[0]-math.sin(m)*d[1],math.sin(m)*d[0]+math.cos(m)*d[1]])*(1.2+g.random());lines.append((bolt(main[i],main[i]+d,3,rough),width*.55))
    for pts,w in lines:
        n=len(pts);ws=[w*(1-.35*i/n) if pts is main else w*(1-i/n)+.03 for i in range(n)];stroke(C,pts,[v*4.5 for v in ws],colour,glows*alpha,1.);stroke(C,pts,[v*1.7 for v in ws],colour,.95*alpha,.5);stroke(C,pts,[max(.06,v*.8) for v in ws],core,alpha,.5)
def frost(C,a,b,t,seed=1,n=16,size=1.,alpha=.95,colour=(176,226,250),mist=True):
    """Ice that grows along a line from a to b: t is how far it has come. Shards on both sides, a pale breath round it."""
    if t<=0:return
    a,b=np.array(a,float),np.array(b,float);d=b-a;l=np.hypot(*d) or 1e-6;u=d/l;v=np.array([-u[1],u[0]]);z=rnd(seed,n)
    if mist:cloud(C,[(*(a+d*k),size*1.15,.36*sm((t-k)*5)) for k in np.linspace(0,1,7) if k<=t],(240,250,255),(170,205,235),.55*alpha,.5,seed)
    stroke(C,[a,a+d*min(1,t)],size*.16,(236,250,255),alpha*.8,.6)
    for i in range(n):
        k=(i+z[i,0])/n;g=sm((t-k)*6)
        if g<=0:continue
        s=1 if i%2 else -1;c=a+d*k;e=c+(v*s*(.55+.75*z[i,1])+u*(.3+.6*z[i,2]))*size*g;m=(c+e)/2;w=.17*size*g;stroke(C,[c,m,e],[w*1.25,w,.02],mixc(colour,(90,150,210),.35),alpha,.3);stroke(C,[c-u*.04,m-u*.04-v*s*.02,e],[w*.6,w*.5,.02],(244,252,255),alpha*.9,.5)
def snow(C,at,t,seed=1,n=10,wide=8.,tall=10.,size=.42,colour=(232,246,255),loops=1):
    """Flakes that come down and sway."""
    z=rnd(seed,n)
    for i in range(n):u=(t*loops+z[i,0])%1;w=TAU*(u*1.4+z[i,1]);shape(C,'flake',at[0]+(z[i,2]-.5)*wide+.7*math.sin(w),at[1]+tall*u,size*(.7+.7*z[i,3]),z[i,4]*60+90*u,colour,sm(u/.12)*(1-sm((u-.75)/.25)))

# ---- speed -----------------------------------------------------------------------------------------------------------
def flash(C,at,r,a0,a1,t=.3,width=1.5,colour=(255,255,255),edge=(150,205,255),alpha=1.,oval=1.,tilt=0.):
    """Once: the trace of a blade or a kick from angle a0 to a1 round a point. It runs out from behind, and is gone at t=1."""
    if not 0<=t<1:return
    e=1-(1-min(1.,t/.35))**2;tail=sm((t-.2)/.8);n=26;A=[a0+(a1-a0)*(tail+(e-tail)*i/n) for i in range(n+1)];c,s=math.cos(R(tilt)),math.sin(R(tilt));pts=[(at[0]+c*r*math.cos(R(a))-s*r*oval*math.sin(R(a)),at[1]+s*r*math.cos(R(a))+c*r*oval*math.sin(R(a))) for a in A];ws=[width*(i/n)**.75*(1-.75*max(0.,(i/n-.86)/.14))*(1-.55*t)+.02 for i in range(n+1)];k=alpha*(1-sm((t-.45)/.55))
    stroke(C,pts,[w*1.25 for w in ws],edge,k*.55,1.);stroke(C,pts,ws,edge,k*.9,.6);stroke(C,pts,[w*.55 for w in ws],colour,k,.5)
def glint(C,at,size=2.,t=.5,colour=(255,255,255),edge=(170,215,255),angle=0.):
    """Once: a star of light on metal, large in the middle of its time."""
    k=math.sin(math.pi*max(0.,min(1.,t)))
    if k<=0:return
    glow(C,at,size*.7*k,edge,.55*k);shape(C,'spark',*at,size*1.05*k,angle+20*t,edge,.9);shape(C,'spark',*at,size*.72*k,angle+20*t,colour,1.)
def speed(C,at,aim=180.,length=9.,spread=7.,n=7,seed=1,colour=(255,255,255),edge=(92,108,142),alpha=.85,width=.2):
    """Lines behind something fast; aim is where they run out to. Another seed every picture."""
    z=rnd(seed,n);d=np.array([math.cos(R(aim)),math.sin(R(aim))]);v=np.array([-d[1],d[0]])
    for i in range(n):
        o=np.array(at,float)+v*spread*((i+.5+(z[i,0]-.5)*.7)/n-.5)+d*z[i,1]*length*.35;e=o+d*length*(.35+.65*z[i,2]);m=o+(e-o)*.25;w=width*(.7+.6*z[i,3])
        stroke(C,[o,m,e],[w*1.1,w*1.9,.04],edge,alpha*.75,.9);stroke(C,[o,m,e],[w*.4,w*.8,.02],colour,alpha,.6)
def ring(C,at,t,r=6.,width=.7,colour=(255,255,255),edge=(96,142,208),oval=.32,alpha=.9):
    """Once: a wave that runs out along the floor or through the air."""
    if not 0<t<1:return
    e=1-(1-t)**2;pts=[(at[0]+math.cos(a)*r*e,at[1]+math.sin(a)*r*e*oval) for a in np.linspace(0,TAU,49)];w=width*(1-t)+.03;stroke(C,pts,w*1.7,edge,alpha*.85*(1-t)**.8,.9);stroke(C,pts,w,colour,alpha*(1-t)**.7,.6)
def shock(C,at,t,r=5.,n=9,seed=1,colour=(255,255,255),edge=(250,160,40),width=.42):
    """Once: short strokes all round a hit."""
    if not 0<t<1:return
    z=rnd(seed,n);e=1-(1-t)**2.5
    for i in range(n):a=TAU*(i+.4*z[i,0])/n;d=np.array([math.cos(a),math.sin(a)]);p=np.array(at,float)+d*r*(.32+.5*e);q=np.array(at,float)+d*r*(.42+.62*e)*(.85+.3*z[i,1]);stroke(C,[p,q],[width*(1-t),.04],edge,1-t,.5);stroke(C,[p,q],[width*.5*(1-t),.03],colour,1-t,.5)
