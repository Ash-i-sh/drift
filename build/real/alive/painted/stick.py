"""The skeleton only, in seconds and without the queue: does the pose tell the story?

    python stick.py ME/me.json LOOK.png [cols=12] row[:*2] ..."""
import os,sys,math
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');sys.dont_write_bytecode=True;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image,ImageDraw
import build
from things import where
desc,out,*rest=sys.argv[1:];cols=12;rows=[]
for a in rest:
    if a.startswith('cols='):cols=int(a[5:])
    else:rows.append(a)
cast=build.open_cast(desc);Z=5;W,H=34*Z,40*Z;cells=[]
for r in rows:
    name,_,sel=r.partition(':');what,fn,n,fps,loop,rope,*x=cast.plan[name];base=build.painting(cast,what,rope or name=='drag');step=int(sel[1:]) if sel[:1]=='*' else 1;line=[]
    for i in range(0,n,step):
        t=i/(n-1) if loop in (0,3) else i/n;A=cast.actor(base);cast.rope_row=rope;J,ex=fn(A,t);B=cast.actor(build.painting(cast,ex['painting'],rope)) if ex.get('painting') else A
        im=Image.new('RGB',(W,H),(236,238,242));d=ImageDraw.Draw(im);m=-1 if rope or B.left else 1;P=lambda p:(W/2+m*p[0]*Z,H-14*Z+p[1]*Z)
        if rope:gx=P(B.grip)[0];d.line((gx,0,gx,P(B.grip)[1]+(90 if name=='climb' else 12)),fill=(200,60,60),width=2)
        else:d.line((0,P((0,cast.d['foot']))[1],W,P((0,cast.d['foot']))[1]),fill=(200,60,60))
        for s,c in (('f',(120,130,160)),('n',(20,30,60))):
            for a,b in (('sh','el'),('el','wr'),('wr','ha'),('hip','kn'),('kn','an'),('an','to')):
                if f'{a}.{s}' in J and f'{b}.{s}' in J:d.line([*P(J[f'{a}.{s}']),*P(J[f'{b}.{s}'])],fill=c,width=5 if a in('sh','el') else 4)
        for a,b in (('root','waist'),('waist','chest'),('chest','neck'),('neck','head'),('sh.n','sh.f'),('hip.n','hip.f')):
            if a in J and b in J:d.line([*P(J[a]),*P(J[b])],fill=(170,40,90),width=6)
        a,b=J['head'],J['crown'];c=(a+b)/2;r=np.hypot(*(b-a))*.62;x,y=P(c);d.ellipse((x-r*Z,y-r*Z,x+r*Z,y+r*Z),outline=(170,40,90),width=3);f=c+np.array([B.ahead*(3+ex.get('yaw',0)*1.5)+ex.get('gaze',(0,0))[0]*.4,ex.get('nod',0)*2+ex.get('gaze',(0,0))[1]*.4]);x,y=P(f);d.ellipse((x-5,y-5,x+5,y+5),fill=(20,20,20))
        for z,*k in ex.get('things',()):
            if isinstance(k[0],dict):p,an=where(B,J,ex,k[0]);x,y=P(p);g=5+6*k[0].get('size',1.);d.rectangle((x-g,y-g,x+g,y+g),outline=(0,140,90),width=2);d.text((x-g,y+g),k[0]['prop'][:9],fill=(0,110,70))
            elif 'at' in k[1] and not callable(k[1]['at']):x,y=P(k[1]['at']);d.text((x,y),k[0].__name__,fill=(200,110,0))
        d.text((3,1),f'{name}-{i:02d}'+(f' {ex["painting"]}' if ex.get('painting') else ''),fill=(0,0,0));line.append(im)
    cells+=[line[k:k+cols] for k in range(0,len(line),cols)]
S=Image.new('RGB',(W*max(map(len,cells)),H*len(cells)),(236,238,242))
for j,l in enumerate(cells):
    for i,im in enumerate(l):S.paste(im,(i*W,j*H))
S.save(out);print(S.size)
