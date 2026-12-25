"""One command for one character:

    python build.py ME/me.json ME/out [row row ...] [--half] [--jobs 4]

Makes the rows of whole pictures and the parts.json that Drift reads ("living": 1). ME/moves.py holds the character's own
moves. --half is for drafts: half the size, quick files. Needs numpy and Pillow."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ.setdefault(k,'1')
import sys,json,time,shutil,math
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from actor import Cast,Actor,ROLES
from cut import blur,find,load
from rig import direction,segmap
from things import where
import moves
PPU=7.5;LEFT,TOP_,WIDE,HIGH=-31.,-35.,62.,50.;QUALITY=90

def plan(cast):
    if not hasattr(cast,'plan'):
        cast.own=moves.own(cast.path);cast.plan=moves.table(cast.d,cast.own);cast.props.own.update(getattr(cast.own,'PROPS',{}))
    return cast.plan
def painting(cast,what,rope=False,twin=True):
    """The name of the painting for a row: a role or a name. Rope rows are worked out looking left, floor rows looking right:
    a painting that looks the other way is taken as its mirror image ("twin": false in the painting forbids it)."""
    n=cast.d.get('roles',{}).get(what,ROLES.get(what,what))
    if n not in cast.p:n=cast.d.get('roles',{}).get('rope' if rope else 'floor',ROLES['rope' if rope else 'floor'])
    if n not in cast.p:raise SystemExit(f'no painting for "{what}": name one under "roles" in the description, there are {", ".join(cast.p)}')
    if twin and n[-1]!='~' and cast.p[n].d.get('twin',True) and cast.p[n].faces_left()!=bool(rope):n+='~'
    return n
class Dangle:
    """Things that hang in a hand and swing by themselves: "dangle": (beats a second, damping) in a thing."""
    def __init__(self):self.s={}
    def step(self,A,J,ex,dt,shown=False):
        for z,*rest in ex.get('things',()):
            t=rest[0]
            if not isinstance(t,dict) or 'dangle' not in t:continue
            f,q=t['dangle'];k=t.get('id',t['prop']);p=where(A,J,ex,t)[0];o=self.s.setdefault(k,[p,np.zeros(2),0.,0.]);v=(p-o[0])/dt if dt else np.zeros(2);a=np.clip((v-o[1])/dt,-900,900) if dt else np.zeros(2);w=2*math.pi*f;o[3]+=(-w*w*o[2]-2*q*w*o[3]+a[0]/3.2)*dt;o[2]=max(-1.3,min(1.3,o[2]+o[3]*dt));o[0],o[1]=p,v
            if shown:t['swung']=math.degrees(o[2])
def frames(cast,name):
    """The joints of every picture of a row, with the loose parts settled into the loop. A move may change the painting on the way:
    ex["painting"] names it, the joints it gives are then those of that painting."""
    what,fn,n,fps,loop,rope,*nominal=plan(cast)[name];base=painting(cast,what,rope or name=='drag');A=cast.actor(base);cast.rope_row=rope;out=[]
    def at(t):
        J,ex=fn(A,t);B=cast.actor(painting(cast,ex['painting'],rope or name=='drag') if ex.get('painting') else base);return B,J,ex
    def settle(B,J,ex,wind=None):
        e={**ex,'wind':wind} if wind else ex;B.swing.reset(J,e);an=B.swing.anchors(J,e)
        for _ in range(500):B.swing.step(an,ex,1/180)
    if not loop:
        for i in range(n):B,J,ex=at(i/(n-1));settle(B,J,ex);B.swing.put(J,ex);out.append((B,J,ex))
        return out,(n,fps,rope)
    round_=loop==1;seconds=nominal[0] if nominal else n/max(fps,1);slow=min(1.,n/seconds/15) if round_ else 1.;sub=max(1,round(seconds*200/n));dt=seconds/(n*sub);many=n*sub if round_ else (n-1)*sub+1;track=[]
    for i in range(many):B,J,ex=at(i/(n*sub) if round_ else i/(many-1));ex.setdefault('stiff',slow);track.append((B,J,ex,B.swing.anchors(J,ex)))
    if loop==2:settle(*track[0][:3],dict(ribbon=55,earring=50,bun=8,sash=-14,hair=30,cape=60,coat=30,scarf=50))   # from a fall: the loose parts start where the air has pushed them
    else:settle(*track[0][:3])
    turns=max(3,math.ceil(4/seconds)) if round_ else 1;swing=Dangle();now=track[0][0]
    for r in range(turns):
        for i,(B,J,ex,an) in enumerate(track):
            if r==turns-1 and i%sub==0:K=dict(J);now.swing.put(K,ex);swing.step(B,J,ex,0,True);out.append((B,K,ex))
            if not round_ and i==many-1:break
            C,J2,ex2,an2=track[(i+1)%many]
            if C is not now:C.swing.reset(J2,ex2);C.swing.take(now.swing);now=C
            now.swing.step(an2,ex2,dt);swing.step(C,J2,ex2,dt)
            if loop==3 and (q:=(i/many-.80)/.2)>0:now.swing.calm(min(1.,9*dt*q*q*6))   # an action comes to rest before the next row begins
    return out,(n,fps,rope)

def crop(a):
    m=a[...,3]>.012;ys,xs=np.nonzero(m.any(1))[0],np.nonzero(m.any(0))[0]
    if not len(ys):raise ValueError('an empty picture')
    return max(0,xs[0]-1),max(0,ys[0]-1),min(a.shape[1],xs[-1]+2),min(a.shape[0],ys[-1]+2)
def finish(c,sharp=True):
    """Back to plain colour and cover, 8 bit, with a trace of the sharpness that bending takes."""
    a=np.clip(c[...,3:],0,1);a=np.where(a<.03,0,a);col=c[...,:3]
    if sharp:k=.28*a**3;col=col+k*(col-blur(col,.7))   # nothing is sharpened at the outline: that would draw a light ring
    return np.concatenate([np.clip(col,0,a)/np.maximum(a,1e-3),a],-1)
def image(a):return Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8),'RGBA')
def anchors(A,J,ex,rope):
    p=A.p;a,b=p.J['head'],p.J['crown'];c=p.unit(p.d['dome'][:2]) if 'dome' in p.d else (a+b)/2
    M,t=segmap(a,b,J['head'],J['crown']);h=M@c+t;lean=math.degrees(math.atan2(M[1,0]-M[0,1],M[0,0]+M[1,1]));hand=ex.get('carry') or (A.free if rope else 'f')
    if 'ha.'+hand not in J:hand='n' if 'ha.n' in J else 'f'
    q=(J['wr.'+hand]*.35+J['ha.'+hand]*.65) if 'ha.'+hand in J else J['chest'];return dict(head=(h[0],h[1]),lean=lean,carry=tuple(q),shoulder=tuple(J['sh.'+hand]) if 'sh.'+hand in J else tuple(J['chest']))
def stills(cast,name,only):
    """Single pictures without any swinging: every loose part hangs where it wants to be. For a quick look at a pose."""
    what,fn,n,fps,loop,rope,*_=plan(cast)[name];base=painting(cast,what,rope or name=='drag');cast.rope_row=rope;out=[None]*n
    for i in only if only is not None else range(n):
        t=i/n if loop==1 else i/(n-1);J,ex=fn(cast.actor(base),t);B=cast.actor(painting(cast,ex['painting'],rope or name=='drag') if ex.get('painting') else base);B.swing.reset(J,ex);B.swing.put(J,ex);out[i]=(B,J,ex)
    return out,(n,fps,rope)
def draw(cast,name,only=None,ppu=None,still=False):
    """The pictures of a row: [(cropped picture, what parts.json says about it)], and the pace."""
    ppu=ppu or cast.d.get('ppu',PPU);rope_=cast.d['rope'];rows,(n,fps,rope)=stills(cast,name,only) if still else frames(cast,name);out=[];size=(int(WIDE*ppu),int(HIGH*ppu));org=np.array([LEFT,TOP_]);z=cast.p[next(iter(cast.p))].k
    for i,row_ in enumerate(rows):
        if row_ is None or only is not None and i not in only:continue
        A,J,ex=row_
        c=A.draw(J,ex,size,ppu,org);x0,y0,x1,y1=crop(c);edge=x0<=1 or y0<=1 or x1>=size[0]-1 or y1>=size[1]-1;im=image(finish(c[y0:y1,x0:x1],ppu>5));at=anchors(A,J,ex,rope);x,y,w,h=LEFT+x0/ppu,TOP_+y0/ppu,(x1-x0)/ppu,(y1-y0)/ppu;m=1
        if rope or A.left:im=im.transpose(Image.FLIP_LEFT_RIGHT);x=-(x+w);m=-1
        e=dict(box=[round(v,4) for v in (x,y,w,h)]);far=lambda v:max(-31.9,min(31.9,float(v)))
        e.update({'head-x':m*at['head'][0],'head-y':at['head'][1],'head-a':m*at['lean'],'carry-x':far(m*at['carry'][0]),'carry-y':far(at['carry'][1]),'shoulder-x':m*at['shoulder'][0],'shoulder-y':at['shoulder'][1]})
        if rope:e.update({'grip-x':m*A.grip[0],'grip-y':A.grip[1],'slack':rope_.get('slack_climb',26.) if name=='climb' else rope_.get('slack',3.)})
        if edge:print(f'{name}-{i:02d} is cut off at the edge of the canvas ({LEFT} to {LEFT+WIDE}, {TOP_} to {TOP_+HIGH} units)',flush=True)
        out.append((i,im,{k:(v if k=='box' else round(float(v),3)) for k,v in e.items()}))
    return out,fps
CASTS={}
def open_cast(desc):
    if desc not in CASTS:CASTS[desc]=Cast(desc);plan(CASTS[desc])
    return CASTS[desc]
def make_row(job):
    """One row of pictures. Runs in a process of its own."""
    desc,out,name,half=job;t1=time.time();cast=open_cast(desc);got,fps=draw(cast,name,ppu=cast.d.get('ppu',PPU)/(2 if half else 1));parts={}
    for old in Path(out).glob(f'{name}-[0-9][0-9].webp'):old.unlink()
    for i,im,e in got:key=f'{name}-{i:02d}';im.save(Path(out)/f'{key}.webp',quality=QUALITY,method=0 if half else int(os.environ.get('WEBP_METHOD','4')),alpha_quality=100);parts[key]=e
    return name,fps,parts,time.time()-t1
def make(desc,out,only=(),half=False,jobs=4):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);t0=time.time();cast=open_cast(desc);d=cast.d;rows=plan(cast);print(f'cut {time.time()-t0:.1f} s',flush=True)
    for n in only:
        if n not in rows:raise SystemExit(f'no row called {n}: there are {", ".join(rows)}')
    file=out/'parts.json';doc=json.loads(file.read_text('utf-8')) if file.exists() else dict(living=1,upright=True,pace={},motion={},parts={})
    doc.update(cycle=getattr(cast.own,'CYCLE',moves.CYCLE));names=sorted(only or rows,key=lambda n:-rows[n][2])
    if not only:doc.update(pace={},motion={},parts={})
    old=json.loads((Path(d['source'])/'parts.json').read_text('utf-8'))['parts']
    for k in ('head','head-shut'):
        if k in old:f=find(d['source'],k);a=np.asarray(Image.open(f).convert('RGBA')).copy();a[a[...,3]<3]=0;Image.fromarray(a).save(out/f'{k}.png');doc['parts'][k]=dict(box=old[k]['box'])
    acts={**d.get('acts',{}),**getattr(cast.own,'ACTS',{})};done={}
    from multiprocessing import Pool
    with Pool(min(jobs,len(names))) as pool:
        for name,fps,parts,took in pool.imap_unordered(make_row,[(desc,str(out),n,half) for n in names]):done[name]=(fps,parts);print(f'{name} {len(parts)} pictures {took:.1f} s',flush=True)
    for name,(fps,parts) in done.items():
        for k in [k for k in doc['parts'] if k[:-3]==name and k[-3]=='-' and k[-2:].isdigit()]:del doc['parts'][k]
        doc['pace'][name]=fps;doc['motion'][name]=list(parts);doc['parts'].update(parts)
    order=[n for n in rows if n in doc['motion']]+[n for n in doc['motion'] if n not in rows];doc['motion']={n:doc['motion'][n] for n in order if n in rows};doc['pace']={n:doc['pace'][n] for n in doc['motion']};doc['acts']={k:v for k,v in acts.items() if k in doc['motion']}
    if signed:=getattr(cast.own,'SIGNED',d.get('signed')):doc['signed']=list(signed)   # activities whose notes or drops are in the pictures already
    also={**d.get('also',{}),**getattr(cast.own,'ALSO',{})}   # the same pictures under a second name: a word of a story, say
    for k,v in also.items():
        if v in doc['motion'] and k not in rows:doc['motion'][k]=doc['motion'][v];doc['pace'][k]=doc['pace'][v]
    if missing:=[k for k in rows if k.startswith('act-') and k not in acts]:print('these actions have no title yet (ACTS in moves.py):',', '.join(missing))
    file.write_text(json.dumps(doc,separators=(',',':')),'utf-8');used={k for v in doc['motion'].values() for k in v};total=sum(f.stat().st_size for f in out.iterdir());px=sum(v['box'][2]*v['box'][3] for v in doc['parts'].values())*d.get('ppu',PPU)**2
    far=max((max(abs(b[0]),abs(b[1]),abs(b[0]+b[2]),abs(b[1]+b[3])),k) for k,b in ((k,doc['parts'][k]['box']) for k in used))
    print(f'{len(doc["parts"])} pictures, {len(doc["motion"])} rows, {px/1e6:.1f} million pixels, {total/1e6:.2f} MB, farthest corner {far[0]:.1f} units ({far[1]}; the app redraws 30), {time.time()-t0:.0f} s')
if __name__=='__main__':
    a=sys.argv[1:];half='--half' in a;jobs=int(a[a.index('--jobs')+1]) if '--jobs' in a else 4
    if '--jobs' in a:i=a.index('--jobs');del a[i:i+2]
    a=[v for v in a if v!='--half']
    if len(a)<2:sys.exit(__doc__)
    make(a[0],a[1],a[2:],half,jobs)
