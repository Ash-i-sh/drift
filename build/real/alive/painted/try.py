"""A quick look at some pictures without making a pack: one strip, on light or dark.

    python try.py ME/me.json LOOK.png [zoom=8] [cols=8] [dark] [real] row[:0-12 or :0,4,8 or :*3] ...

zoom is pixels a unit (3 is about the size on the desktop at 100 percent, 8 enlarged). *3 takes every third picture.
"still" draws single pictures one after the other without any swinging: seconds, for the pose alone.
The red line is the rope or the floor. "real" adds the same strip at desktop size on light and dark below."""
import os,sys
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ.setdefault(k,'1')
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from PIL import Image,ImageDraw
import build
def piece(job):
    desc,name,only,zoom,still=job;got,fps=build.draw(build.open_cast(desc),name,only,zoom,still);return [(f'{name}-{i:02d}',im,e) for i,im,e in got]
def main():
    desc,out,*rest=sys.argv[1:];zoom,cols,dark,real,still=8.,8,False,False,False;rows=[]
    for a in rest:
        if a.startswith('zoom='):zoom=float(a[5:])
        elif a.startswith('cols='):cols=int(a[5:])
        elif a=='dark':dark=True
        elif a=='real':real=True
        elif a=='still':still=True
        else:rows.append(a)
    cast=build.open_cast(desc);jobs=[]
    for r in rows:
        name,_,sel=r.partition(':')
        if name not in cast.plan:sys.exit(f'no row called {name}: there are {", ".join(cast.plan)}')
        n=cast.plan[name][2];ids=list(range(n)) if not sel else list(range(0,n,int(sel[1:]))) if sel[0]=='*' else list(range(int(sel.split('-')[0]),min(n,int(sel.split('-')[1])+1))) if '-' in sel else [int(v) for v in sel.split(',')]
        parts=1 if still else min(4,max(1,len(ids)//5));jobs+=[(desc,name,ids[k*len(ids)//parts:(k+1)*len(ids)//parts],zoom,still) for k in range(parts)]
    if still:got=[piece(j) for j in jobs]
    else:
        from multiprocessing import Pool
        with Pool(min(4,len(jobs))) as pool:got=pool.map(piece,jobs,1)
    lines=[]
    for name in dict.fromkeys(j[1] for j in jobs):
        row=[q for j,g in zip(jobs,got) if j[1]==name for q in g]
        for k in range(0,len(row),cols):lines.append(row[k:k+cols])
    def sheet(z,bg,ink):
        W=H=0;hs=[];ims=[]
        for line in lines:
            bs=[e['box'] for *_,e in line];x0,x1,y0,y1=min(b[0] for b in bs),max(b[0]+b[2] for b in bs),min(b[1] for b in bs),max(b[1]+b[3] for b in bs);w,h=int((x1-x0)*z)+8,int((y1-y0)*z)+(16 if z>5 else 6);o=Image.new('RGB',(w*len(line),h),bg);d=ImageDraw.Draw(o);top=14 if z>5 else 3
            for i,(k,im,e) in enumerate(line):
                b=e['box'];im=im if abs(z-zoom)<1e-6 else im.resize((max(1,round(b[2]*z)),max(1,round(b[3]*z))),Image.LANCZOS)
                if 'grip-x' in e:gx=i*w+4+(e['grip-x']-x0)*z;d.line((gx,0,gx,top+(e['grip-y']+(e['slack'] if e['slack']>9 else 0)-y0)*z),fill=(220,60,60))
                else:fy=top+(cast.d['foot']-y0)*z;d.line((i*w,fy,i*w+w,fy),fill=(220,60,60))
                o.paste(im,(i*w+4+round((b[0]-x0)*z),top+round((b[1]-y0)*z)),im)
                if z>5:d.text((i*w+3,1),k,fill=ink)
            ims.append(o);W=max(W,o.width);H+=o.height
        s=Image.new('RGB',(W,H),bg);y=0
        for o in ims:s.paste(o,(0,y));y+=o.height
        return s
    light,night=((232,234,238),(90,90,100)),((26,30,40),(150,160,180));s=sheet(zoom,*(night if dark else light))
    if real:a,b=sheet(3.1,*light),sheet(3.1,*night);o=Image.new('RGB',(max(s.width,a.width),s.height+a.height+b.height),(128,128,128));o.paste(s,(0,0));o.paste(a,(0,s.height));o.paste(b,(0,s.height+a.height));s=o
    s.save(out);print(s.size)
if __name__=='__main__':main()
