"""Pictures for the way from one painted pose to the next.

    PYTHON build/real/alive/ways.py PARTS [--rows a,b] [--loops a,b] [--longer walk,climb] [--clips] [--daily] [--skip a>b,c>d] [--one a>b] [--tall 224] [--jobs 4]

PARTS is the `parts` folder of a character. PYTHON needs numpy and Pillow; the one inside Blender will do.
One smooth field moves the whole of picture A towards picture B, so nothing is cut out and nothing is pinned on. It is
right at a quarter and at three quarters of the way. Half way a limb that changes sides would be a ghost, so there is no
such picture. `--rows` play once, `--loops` go round, and both keep their pictures: the new ones go into `between` of
parts.json and Drift shows them after a cut, 40 ms each. `--longer` puts them into the row itself, for a walk or a climb
that follows the ground or the rope. `--clips` does every cut of the timed scenes, `--daily` every
row that is there and the changes from one to the next: letting go, landing, getting up, setting off. `--one` leaves out the second picture
of a pair, `--skip` the whole pair. A run starts anew every time: what an earlier one made is taken out first."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ.setdefault(k,'1')
import argparse,json,math,sys,time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image
STEPS=(.25,.75)
PREFIX='way-'

def blur(a,s):
    r=max(1,int(3*s));k=np.exp(-.5*(np.arange(-r,r+1)/s)**2).astype(np.float32);k/=k.sum()
    for ax in (0,1):
        p=[(0,0)]*a.ndim;p[ax]=(r,r);b=np.pad(a,p,mode='edge');n=a.shape[ax];out=np.zeros_like(a)
        for i,w in enumerate(k):out+=w*(b[i:i+n] if ax==0 else b[:,i:i+n])
        a=out
    return a
def sample(a,y,x):
    """The picture at any place, clear outside."""
    h,w=a.shape[:2];y0=np.floor(y).astype(np.int32);x0=np.floor(x).astype(np.int32);fy=(y-y0)[...,None];fx=(x-x0)[...,None]
    def g(yy,xx):
        ok=(yy>=0)&(yy<h)&(xx>=0)&(xx<w);return a[np.clip(yy,0,h-1),np.clip(xx,0,w-1)]*ok[...,None]
    return (g(y0,x0)*(1-fx)+g(y0,x0+1)*fx)*(1-fy)+(g(y0+1,x0)*(1-fx)+g(y0+1,x0+1)*fx)*fy
def half(a):
    h,w=a.shape[0]//2*2,a.shape[1]//2*2;a=a[:h,:w];return (a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])/4
def register(A,B,levels=4,its=70,sig=2.2):
    """Half of the way from A to B, at every point of the picture in the middle, found from coarse to fine."""
    w=np.array([1,1,1,1.2],np.float32);pa=[A*w];pb=[B*w]
    for _ in range(levels-1):pa.append(half(pa[-1]));pb.append(half(pb[-1]))
    u=None
    for a,b in zip(pa[::-1],pb[::-1]):
        h,W=a.shape[:2];Y,X=np.mgrid[:h,:W].astype(np.float32)
        u=np.zeros((h,W,2),np.float32) if u is None else 2*sample(u,np.clip((Y+.5)/2-.5,0,u.shape[0]-1.001),np.clip((X+.5)/2-.5,0,u.shape[1]-1.001))
        a=blur(a,.7);b=blur(b,.7)
        for i in range(its):
            aw=sample(a,Y-u[...,0],X-u[...,1]);bw=sample(b,Y+u[...,0],X+u[...,1]);d=aw-bw;m=(aw+bw)/2
            gy=np.zeros_like(m);gx=np.zeros_like(m);gy[1:-1]=(m[2:]-m[:-2])/2;gx[:,1:-1]=(m[:,2:]-m[:,:-2])/2
            num=np.stack([(d*gy).sum(-1),(d*gx).sum(-1)],-1);den=(gy**2+gx**2).sum(-1)+.35*(d**2).sum(-1)+1e-3
            du=np.clip(num/den[...,None],-1.2,1.2);u=blur(u+blur(du,1.1)*.9,sig*.55 if i%2 else .6)
    return u
def between(A,B,u,t):
    h,w=A.shape[:2];Y,X=np.mgrid[:h,:w].astype(np.float32)
    a=sample(A,Y-2*t*u[...,0],X-2*t*u[...,1]);b=sample(B,Y+2*(1-t)*u[...,0],X+2*(1-t)*u[...,1]);k=float(np.clip((t-.38)/.24,0,1));k=k*k*(3-2*k);return a*(1-k)+b*k

def load(folder,doc,key):
    for name,frames in (doc.get('sheets') or {}).items():
        if key in frames:x,y,w,h=frames[key]['rect'];return Image.open(folder/f'{name}.png').convert('RGBA').crop((x,y,x+w,y+h)),frames[key]
    f=next(f for f in (folder/f'{key}.webp',folder/f'{key}.png') if f.is_file());return Image.open(f).convert('RGBA'),doc['parts'][key]
def pair(job):
    """The pictures between two others, with their boxes and points."""
    folder,a,b,names,ppu=job;folder=Path(folder);doc=json.loads((folder/'parts.json').read_text('utf8'));A,B=load(folder,doc,a),load(folder,doc,b);boxes=[q[1]['box'] for q in (A,B)]
    m=1.;x0,y0=min(q[0] for q in boxes)-m,min(q[1] for q in boxes)-m;W=math.ceil((max(q[0]+q[2] for q in boxes)+m-x0)*ppu/8)*8;H=math.ceil((max(q[1]+q[3] for q in boxes)+m-y0)*ppu/8)*8;ims=[]
    for im,spec in (A,B):
        x,y,w,h=spec['box'];a_=np.asarray(im,np.float32)/255;a_=np.concatenate([a_[...,:3]*a_[...,3:],a_[...,3:]],-1);a_[a_[...,3]<2.5/255]=0   # some have a veil of nearly clear pixels
        s=im.width/w;k=max(1,int(s/ppu));Y,X=np.mgrid[:H,:W].astype(np.float32);acc=0   # shrink with an average over the pixels that fall together
        for j in range(k):
            for i in range(k):acc=acc+sample(a_,((Y+(j+.5)/k)/ppu+y0-y)*im.height/h-.5,((X+(i+.5)/k)/ppu+x0-x)*s-.5)
        ims.append(acc/(k*k))
    u=register(*ims);out={};pa,pb=A[1],B[1]
    for name,t in names:
        c=np.clip(between(ims[0],ims[1],u,t),0,1);al=c[...,3];al=np.where(al<.012,0,al);yy,xx=np.nonzero(al>0);y1,y2,x1,x2=yy.min(),yy.max()+1,xx.min(),xx.max()+1
        rgb=np.where(al[...,None]>0,c[...,:3]/np.maximum(al[...,None],1e-4),0);im=Image.fromarray((np.concatenate([np.clip(rgb,0,1),al[...,None]],-1)[y1:y2,x1:x2]*255+.5).astype(np.uint8),'RGBA');im.save(folder/f'{name}.webp',quality=88,method=5,alpha_quality=95)
        spec={k:round(pa[k]+(pb[k]-pa[k])*t,3) for k in pa if k in pb and k.endswith(('-x','-y','-a')) and isinstance(pa[k],(int,float)) and isinstance(pb[k],(int,float))}
        out[name]=dict(box=[round(x0+x1/ppu,3),round(y0+y1/ppu,3),round((x2-x1)/ppu,3),round((y2-y1)/ppu,3)],**spec)
    return a,b,out
def clean(doc,folder):
    old=[k for k in doc['parts'] if k.startswith(PREFIX)]
    for k in old:
        del doc['parts'][k]
        for f in (folder/f'{k}.webp',folder/f'{k}.png'):f.unlink(missing_ok=True)
    doc['motion']={k:[n for n in v if not n.startswith(PREFIX)] for k,v in doc.get('motion',{}).items()};doc.pop('between',None)
def clip_pairs(doc):
    clips=doc.get('clips') or {};rows=clips.values() if isinstance(clips,dict) else clips
    for c in rows:
        frames=[(q if isinstance(q,str) else q.get('frame') or q.get('key') if isinstance(q,dict) else f'frame-{q[0]:02}' if isinstance(q[0],int) else q[0]) for q in c['frames']]
        frames=[f'frame-{q:02}' if isinstance(q,int) else q for q in frames]
        for a,b in zip(frames,frames[1:]):
            if a!=b:yield a,b
ONCE=('land','greet','drag');ROUND=('hang','climb');GOES=('walk',)      # rows that play once, go round, or follow the ground
JOINS=('hang>drag','drag>hang','hang>air','drag>air','air>hang','air>land','land>idle','idle>walk','side>walk','front>walk','idle>side','side>idle','idle>front','front>idle','front>side','side>front','idle>crouch','crouch>idle','idle>sit','sit>idle','idle>puzzled','puzzled>idle')
def daily(row):
    """The changes of picture that come between two rows, from the last of one to the first of the next."""
    for j in (*JOINS,*(() if row.get('land') else ('air>idle',))):
        a,b=j.split('>')
        if row.get(a) and row.get(b) and row[a][-1]!=row[b][0]:yield row[a][-1],row[b][0]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('parts');ap.add_argument('--clips',action='store_true');ap.add_argument('--daily',action='store_true');ap.add_argument('--tall',type=int,default=224);ap.add_argument('--jobs',type=int,default=4)
    for k in ('rows','loops','longer','skip','one'):ap.add_argument('--'+k,default='')
    o=ap.parse_args();folder=Path(o.parts);file=folder/'parts.json';doc=json.loads(file.read_text('utf8'));clean(doc,folder);row=doc['motion'];split=lambda s:[k for k in s.split(',') if k];skip=set(split(o.skip));one=set(split(o.one));pairs={}
    if o.daily:
        for name,kinds in (('rows',ONCE),('loops',ROUND),('longer',GOES)):setattr(o,name,','.join(dict.fromkeys([*split(getattr(o,name)),*(k for k in kinds if len(set(row.get(k,())))>1)])))
        joins=list(daily(row));pairs.update({q:1 for q in joins})
    for k in split(o.rows):pairs.update({q:1 for q in zip(row[k],row[k][1:])})
    for k in split(o.loops)+split(o.longer):pairs.update({q:1 for q in zip(row[k],[*row[k][1:],row[k][0]])})
    if o.clips:pairs.update({q:1 for q in clip_pairs(doc)})
    pairs=[q for q in pairs if q[0]!=q[1] and '>'.join(q) not in skip];tall=max(load(folder,doc,a)[1]['box'][3] for a,_ in pairs);ppu=o.tall/tall;jobs=[];file.write_text(json.dumps(doc,indent=1),'utf8')
    for n,(a,b) in enumerate(pairs):jobs.append((str(folder),a,b,[(f'{PREFIX}{n:03d}-{"ab"[j]}',t) for j,t in enumerate(STEPS) if j==0 or '>'.join((a,b)) not in one],ppu))
    at=time.time();done={}
    with Pool(o.jobs) as pool:
        for a,b,out in pool.imap_unordered(pair,jobs):done[a,b]=out;print(f'{len(done)}/{len(jobs)} {a} > {b}',flush=True)
    for a,b in pairs:doc['parts'].update(done[a,b])
    longer=split(o.longer);inside={q for k in longer for q in zip(row[k],[*row[k][1:],row[k][0]])}
    for k in longer:row[k]=[n for q in zip(row[k],[*row[k][1:],row[k][0]]) for n in (q[0],*sorted(done.get(q,())))]
    other={q for k in split(o.rows)+split(o.loops) for q in zip(row[k],[*row[k][1:],row[k][0]])}|(set(clip_pairs(doc)) if o.clips else set())|(set(joins) if o.daily else set())
    doc['between']={'>'.join(q):sorted(done[q]) for q in pairs if q in other or q not in inside}
    if not doc['between']:del doc['between']
    file.write_text(json.dumps(doc,indent=1),'utf8');print(f'{len(pairs)} ways, {sum(len(v) for v in done.values())} pictures, {time.time()-at:.0f} s, {len(doc["parts"])} in all')
if __name__=='__main__':main()
