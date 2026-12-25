"""Contact sheet of a finished pack: every row, some pictures of each, on light and dark.   python sheet.py ME/characters/me/parts sheet.png"""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
def letters(size):
    for name in ('segoeui.ttf','Helvetica.ttc','DejaVuSans.ttf'):
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    return ImageFont.load_default(size)
pack=Path(sys.argv[1]);d=json.loads((pack/'parts.json').read_text());Z=3.6;N=14;font=letters(15);cell=(112,166);rows=list(d['motion'].items());W=130+N*cell[0];sheet=Image.new('RGB',(W,len(rows)*cell[1]),(236,238,242));dr=ImageDraw.Draw(sheet)
for r,(name,keys) in enumerate(rows):
    y=r*cell[1];dark=r%2
    if dark:dr.rectangle([0,y,W,y+cell[1]],fill=(27,31,40))
    ink=(210,216,228) if dark else (50,56,70);dr.text((10,y+60),name,font=font,fill=ink);dr.text((10,y+80),f'{len(keys)} pictures',font=font,fill=ink)
    pick=[keys[round(i*(len(keys)-1)/(N-1))] for i in range(N)] if len(keys)>N else keys
    for i,k in enumerate(pick):
        b=d['parts'][k]['box'];im=Image.open(pack/f'{k}.webp').convert('RGBA');im=im.resize((max(1,round(b[2]*Z)),max(1,round(b[3]*Z))),Image.LANCZOS);rope='grip-y' in d['parts'][k];top=y+8+24.8*Z+(-8 if rope or name=='drag' else 28);sheet.paste(im,(round(130+i*cell[0]+cell[0]/2+b[0]*Z),round(top+b[1]*Z)),im)
sheet.save(sys.argv[2]);print(sheet.size)
