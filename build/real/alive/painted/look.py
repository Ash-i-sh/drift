"""Single pictures side by side, large: python look.py PARTS OUT.png ZOOM [dark] key key ..."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw
folder,out,zoom,*keys=sys.argv[1:];zoom=float(zoom);bg=(232,234,238)
if keys[0]=='dark':keys.pop(0);bg=(28,30,38)
f=Path(folder);doc=json.loads((f/'parts.json').read_text())['parts'];ims=[]
for k in keys:
    b=doc[k]['box'];p=f/f'{k}.webp';i=Image.open(p if p.exists() else f/f'{k}.png').convert('RGBA');i=i.resize((round(b[2]*zoom),round(b[3]*zoom)),Image.LANCZOS);o=Image.new('RGB',(i.width+16,i.height+20),bg);o.paste(i,(8,16),i);ImageDraw.Draw(o).text((8,2),k,fill=(128,128,128));ims.append(o)
o=Image.new('RGB',(sum(i.width for i in ims),max(i.height for i in ims)),bg);x=0
for i in ims:o.paste(i,(x,0));x+=i.width
o.save(out);print(o.size)
