"""Puts the finished character folder together and says what is wrong with it.

    python pack.py ME/me.json ME/out ME/characters/me [--ways auto|2|1|0] [--tall 192] [--jobs 4] [--check]

New rows and own actions out of ME/out; for a figure with timed scenes also all its old pictures, "clips", "sheets" and points as
they are; the painted face for the notch; character.json with the new bodyVersion; and pictures for the ways between the poses of
the timed scenes (build/real/alive/ways.py), as many as the limits allow. --check only looks at a folder that is finished."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ.setdefault(k,'1')
import sys,json,re,shutil,subprocess,collections,math
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
WAYS=Path(__file__).resolve().parents[1]/'ways.py';MOST,PIXELS,ZIP,ONE=700,30_000_000,18_000_000,400_000
def original(d):
    f=Path(d['source']).parent/'character.json'
    if f.is_file():return json.loads(f.read_text('utf-8'))
    raise SystemExit(f'no character.json beside {d["source"]}')
def file_of(folder,k):return next((f for f in (folder/f'{k}.webp',folder/f'{k}.png') if f.is_file()),None)
def cuts(clips):
    """Every change of picture in the timed scenes, and how often it comes."""
    n=collections.Counter()
    for c in clips.values():
        for a,b in zip(c['frames'],c['frames'][1:]):
            if a!=b:n[a,b]+=1
    return n
def build(desc,out,home,ways='auto',tall=192,jobs=4):
    from cut import describe,find
    d,_,_=describe(desc);src=Path(d['source']);old=json.loads((src/'parts.json').read_text('utf-8'));new=json.loads((Path(out)/'parts.json').read_text('utf-8'));home=Path(home);parts=home/'parts';parts.mkdir(parents=True,exist_ok=True)
    if (parts/'parts.json').is_file():   # what an earlier run put here and this one does not
        for k in json.loads((parts/'parts.json').read_text('utf-8'))['parts']:
            for f in (parts/f'{k}.webp',parts/f'{k}.png'):f.unlink(missing_ok=True)
    timed=bool(old.get('clips'));doc=dict(living=1,upright=d.get('upright',True),cycle=new['cycle'],face='painted' if d.get('notch','painted')=='painted' else 'drawn',pace=dict(new['pace']),motion=dict(new['motion']),parts={})
    if new.get('acts'):doc['acts']=new['acts']
    if new.get('signed'):doc['signed']=new['signed']
    for k,v in new['parts'].items():doc['parts'][k]=v;f=file_of(Path(out),k);shutil.copy(f,parts/f.name)
    keep=list(old['parts']) if timed else [k for k in d.get('keep',[]) if k in old['parts']]
    for k in keep:
        if k in ('head','head-shut'):doc['parts'][k]=old['parts'][k];continue   # with every point it has
        if k in doc['parts']:raise SystemExit(f'the old picture {k} and a new one have the same name')
        a=np.asarray(Image.open(find(src,k)).convert('RGBA')).copy();a[a[...,3]<3]=0;Image.fromarray(a).save(parts/f'{k}.webp',quality=92,method=4,alpha_quality=100,exact=False);doc['parts'][k]=old['parts'][k]
    if timed:
        doc['clips']=old['clips']
        for k,v in old.get('motion',{}).items():doc['motion'].setdefault(k,v)
        if 'sheets' in old:
            doc['sheets']=old['sheets']
            for n,frames in old['sheets'].items():   # the app wants a file of its own for every picture of a living body, so what is on a sheet is there once more
                shutil.copy(src/f'{n}.png',parts/f'{n}.png');im=Image.open(src/f'{n}.png').convert('RGBA')
                for k,v in frames.items():x,y,w,h=v['rect'];im.crop((x,y,x+w,y+h)).save(parts/f'{k}.webp',quality=92,method=4,alpha_quality=100)
    for k in ('reach',):
        if k in d:doc[k]=d[k]
    (parts/'parts.json').write_text(json.dumps(doc,separators=(',',':'),ensure_ascii=False),'utf-8')
    c=original(d);c.update(parts='parts',bodyVersion=int(c['version'])+1)
    if doc['upright']:c['upright']=True
    c.update(d.get('character',{}));(home/'character.json').write_text(json.dumps(c,indent=2,ensure_ascii=False)+'\n','utf-8')
    if timed and ways!='0':
        pairs=[p for p,_ in cuts(old['clips']).most_common()];never={tuple(v.split('>')) for v in d.get('ways',{}).get('skip',[])};single={tuple(v.split('>')) for v in d.get('ways',{}).get('one',[])};pairs=[p for p in pairs if p not in never][:400]
        room=MOST-len(doc['parts']);box=lambda k:doc['parts'][k]['box'] if k in doc['parts'] else next(f[k]['box'] for f in old.get('sheets',{}).values() if k in f)
        ppu=tall/max(box(k)[3] for p in pairs for k in p);area=sum(np.prod(Image.open(f).size) for f in parts.iterdir() if f.suffix in ('.webp','.png'));left=PIXELS*.985-area;two=[];one=[]
        cost=lambda p:(box(p[0])[2]*box(p[0])[3]+box(p[1])[2]*box(p[1])[3])/2*ppu*ppu*1.06
        for p in pairs:   # first one picture for as many cuts as there is room, then the second, the commonest cuts first
            if room>0 and left>cost(p):one.append(p);room-=1;left-=cost(p)
        if ways!='1':
            for p in one:
                if p not in single and room>0 and left>cost(p):two.append(p);room-=1;left-=cost(p)
        skip=[p for p in cuts(old['clips']) if p not in one];only=[p for p in one if p not in two];say=lambda ps:','.join('>'.join(p) for p in ps);print(f'ways: {len(two)} cuts with two pictures, {len(only)} with one, {len(skip)} with none',flush=True)
        if one:
            cmd=[sys.executable,str(WAYS),str(parts),'--clips','--tall',str(tall),'--jobs',str(jobs)]
            if skip:cmd+=['--skip',say(skip)]
            if only:cmd+=['--one',say(only)]
            r=subprocess.run(cmd,capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});print((r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr).strip() else '')
            if r.returncode:raise SystemExit(r.stderr[-1500:])
            f=parts/'parts.json';f.write_text(json.dumps(json.loads(f.read_text('utf-8')),separators=(',',':'),ensure_ascii=False),'utf-8')
def look(parts,k,e,z=6.):
    """A picture on a canvas of its own: 60 by 60 units, the middle of the body in the middle."""
    im=Image.open(file_of(parts,k)).convert('RGBA');x,y,w,h=e['box'];im=im.resize((max(1,round(w*z)),max(1,round(h*z))),Image.BILINEAR);o=Image.new('RGBA',(int(64*z),int(64*z)));o.paste(im,(round((x+32)*z),round((y+34)*z)));return np.asarray(o,np.float32)/255
def check(home,desc=None):
    home=Path(home);parts=home/'parts';doc=json.loads((parts/'parts.json').read_text('utf-8'));c=json.loads((home/'character.json').read_text('utf-8'));P,M=doc['parts'],doc['motion'];bad=[];note=[];foot=10. if c.get('body')=='sprite' else 9.4
    if c.get('bodyVersion')!=c['version']+1:bad.append(f'character.json: bodyVersion is {c.get("bodyVersion")}, it has to be {c["version"]+1}')
    if doc.get('living')!=1:bad.append('parts.json: "living" is not 1')
    inside={k for f in doc.get('sheets',{}).values() for k in f};files={f.stem for f in parts.iterdir() if f.suffix in ('.webp','.png')}
    for k in (*P,*inside):
        if not re.fullmatch(r'[a-z0-9-]{1,40}',k):bad.append(f'{k}: not a name for a picture')
        if not file_of(parts,k):bad.append(f'{k}: no file')
    for k in files-set(P)-set(doc.get('sheets',{}))-inside:bad.append(f'{k}: a file that parts.json does not name')
    size=px=0
    for f in parts.iterdir():
        n=f.stat().st_size;size+=n
        if f.suffix in ('.webp','.png'):
            w,h=Image.open(f).size;px+=w*h
            if n>ONE:bad.append(f'{f.name}: {n//1000} KB, a picture may have {ONE//1000}')
            if max(w,h)>2048:bad.append(f'{f.name}: {w} x {h}, no side may be longer than 2048')
    if len(P)>MOST:bad.append(f'{len(P)} pictures, {MOST} are allowed')
    if px>PIXELS:bad.append(f'{px/1e6:.1f} million pixels, {PIXELS/1e6:.0f} are allowed')
    if size>ZIP:bad.append(f'{size/1e6:.1f} MB, {ZIP/1e6:.0f} are allowed')
    if len(M)>56:bad.append(f'{len(M)} rows, 56 are allowed')
    for n in ('hang','idle'):
        if n not in M:bad.append(f'the row {n} is missing')
    fresh={n for n,row in M.items() if row and all(re.fullmatch(re.escape(n)+r'-\d\d',k) for k in row)}
    for n,row in M.items():
        if not re.fullmatch(r'[a-z][a-z-]{0,24}',n):bad.append(f'{n}: not a name for a row')
        if not 0<len(row)<=64:bad.append(f'{n}: {len(row)} pictures, 1 to 64 are allowed')
        for k in row:
            if k not in P:bad.append(f'{n}: there is no picture {k}')
    ref=[(P[k]['grip-x'],P[k]['grip-y']) for k in M.get('hang',[]) if 'grip-x' in P[k]];grip=ref[0] if ref else None
    for n in sorted(fresh):
        row=M[n];rope='grip-x' in P[row[0]]
        far=max(max(abs(v) for v in (b[0],b[1],b[0]+b[2],b[1]+b[3])) for b in (P[k]['box'] for k in row))
        if far>31.9:note.append(f'{n}: reaches {far:.1f} units from the middle; over 30 the app may leave traces while he turns')
        if rope:
            for k in row:
                e=P[k]
                if grip and math.hypot(e['grip-x']-grip[0],e['grip-y']-grip[1])>.02:bad.append(f'{k}: the grip is at {e["grip-x"]}, {e["grip-y"]} and not at {grip}');break
            if n!='climb':
                a=[look(parts,k,P[k]) for k in row[::max(1,len(row)//8)]];gx,gy=int((grip[0]+32)*6),int((grip[1]+34)*6);w=[q[gy-9:gy+10,gx-9:gx+10] for q in a];cover=min(q[...,3].max() for q in w);move_=max(np.abs(q-w[0]).mean() for q in w)
                if cover<.6:bad.append(f'{n}: nothing is painted where the fist should hold the rope')
                elif move_>.13:note.append(f'{n}: the picture at the grip changes ({move_:.2f}): does the fist stay on the rope?')
        elif n in ('idle','land','walk') or n.startswith('pose-') or doc.get('acts',{}).get(n,{}).get('place')=='floor':
            low=[P[k]['box'][1]+P[k]['box'][3]-foot for k in row];up=sum(v<-1. for v in low)
            if max(low)>1.4:bad.append(f'{n}: goes {max(low):.1f} units into the floor (walk: give the painting its "sole")')
            if n in ('idle','land','walk') and min(low)<-1.6:note.append(f'{n}: the lowest point is {-min(low):.1f} units above the floor in one picture (a hop?)')
            elif up==len(row):bad.append(f'{n}: never touches the floor')
    for n,a in doc.get('acts',{}).items():
        if n not in M or not n.startswith('act-'):bad.append(f'{n}: an action needs a row with its name, and the name begins with act-');continue
        if a.get('place') not in ('rope','floor'):bad.append(f'{n}: place is rope or floor')
        if not str(a.get('title','')).strip() or re.search('[\u2013\u2014]',a.get('title','')) or len(a['title'])>40:bad.append(f'{n}: needs a short title without a long dash')
        if not 1<=int(a.get('times',1))<=8:bad.append(f'{n}: times is 1 to 8')
        if (a.get('place')=='rope')!=('grip-x' in P[M[n][0]]):bad.append(f'{n}: says {a.get("place")}, but the pictures are for the other place')
        base=look(parts,M['hang' if a.get('place')=='rope' else 'idle'][0],P[M['hang' if a.get('place')=='rope' else 'idle'][0]])[...,3]>.5
        for k,where_ in ((M[n][0],'begins'),(M[n][-1],'ends')):
            q=look(parts,k,P[k])[...,3]>.5;same=(q&base).sum()/max(1,(q|base).sum())
            if same<.78:note.append(f'{n} {where_} far from the first picture of {"hang" if a.get("place")=="rope" else "idle"} ({same:.0%} the same shape)')
    if len(doc.get('acts',{}))>12:bad.append('more than 12 own actions')
    if c.get('body')=='sprite' and 'clips' not in doc:bad.append('the timed scenes ("clips") are gone')
    if desc:
        from cut import describe
        d,_,_=describe(desc);old=json.loads((Path(d['source'])/'parts.json').read_text('utf-8'))
        if old.get('clips'):
            if doc.get('clips')!=old['clips']:bad.append('the timed scenes are not what they were')
            for k,v in old['parts'].items():
                if k in ('head','head-shut'):continue
                if P.get(k)!=v:bad.append(f'{k}: the old picture or its points are not what they were')
            for k in old.get('motion',{}):
                if k not in M:bad.append(f'the old row {k} is gone')
    print(f'{c["name"]}: {len(P)} pictures, {len(M)} rows, {len(doc.get("acts",{}))} own actions, {len(doc.get("between",{}))} ways, {px/1e6:.1f} million pixels, {size/1e6:.1f} MB')
    for v in note:print('look at:',v)
    for v in bad:print('WRONG:',v)
    print('in order' if not bad else f'{len(bad)} things are wrong');return not bad
def main():
    a=sys.argv[1:];opt=lambda n,v:(a.pop(a.index(n)+1),a.remove(n))[0] if n in a else v
    ways,tall,jobs=opt('--ways','auto'),int(opt('--tall',192)),int(opt('--jobs',4));only='--check' in a;a=[v for v in a if v!='--check']
    if len(a)!=3:sys.exit(__doc__)
    if not only:build(*a,ways,tall,jobs)
    sys.exit(0 if check(a[2],a[0]) else 1)
if __name__=='__main__':main()
