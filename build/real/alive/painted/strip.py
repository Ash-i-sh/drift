"""Strips of finished rows: python strip.py PARTS OUT.png ZOOM row[:a-b] ..."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw
def strip(folder,rows,zoom,cols=99,bg=(232,234,238),guide=True):
    f=Path(folder);doc=json.loads((f/'parts.json').read_text());out=[]
    for r in rows:
        r,_,sel=r.partition(':');keys=doc['motion'][r]
        if sel:
            if ',' in sel or '-' not in sel:keys=[keys[int(i)] for i in sel.split(',')]
            else:a,b=sel.split('-');keys=keys[int(a):int(b)+1]
        bs=[doc['parts'][k]['box'] for k in keys];x0,x1=min(b[0] for b in bs),max(b[0]+b[2] for b in bs);y0,y1=min(b[1] for b in bs),max(b[1]+b[3] for b in bs);u=zoom;w,h=int((x1-x0)*u)+6,int((y1-y0)*u)+16
        for s in range(0,len(keys),cols):
            part=keys[s:s+cols];o=Image.new('RGB',(w*len(part),h),bg);d=ImageDraw.Draw(o)
            for i,k in enumerate(part):
                e=doc['parts'][k];b=e['box'];p=f/f'{k}.webp';im=Image.open(p if p.exists() else f/f'{k}.png').convert('RGBA');im=im.resize((max(1,round(b[2]*u)),max(1,round(b[3]*u))),Image.LANCZOS);X,Y=i*w+3+round((b[0]-x0)*u),14+round((b[1]-y0)*u);o.paste(im,(X,Y),im)
                if guide:
                    d.text((i*w+3,1),k,fill=(90,90,100))
                    if 'grip-x' in e:gx,gy=i*w+3+(e['grip-x']-x0)*u,14+(e['grip-y']-y0)*u;d.line((gx,14,gx,gy),fill=(255,0,0))
                    else:d.line((i*w,14+(9.4-y0)*u,i*w+w,14+(9.4-y0)*u),fill=(255,0,0))
            out.append(o)
    W=max(o.width for o in out);H=sum(o.height for o in out);S=Image.new('RGB',(W,H),bg);y=0
    for o in out:S.paste(o,(0,y));y+=o.height
    return S
if __name__=='__main__':
    folder,out,zoom,*rows=sys.argv[1:];cols=99
    if rows[0].startswith('cols='):cols=int(rows.pop(0)[5:])
    s=strip(folder,rows,float(zoom),cols);s.save(out);print(s.size)
