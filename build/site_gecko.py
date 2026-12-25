"""Packs the pictures of the rendered Moko for the website: website/assets/gecko/, played by website/gecko.js.

    python build/site_gecko.py            write it anew from characters/moko/parts
    python build/site_gecko.py --check    only say whether it still fits the parts (exit code 1 if not)

Only the moves the page plays go along, at the size they were rendered (8 pixels to a body unit, which is about what a
screen of double density needs), in three sheets: the rope first, then what he does all the time, then the rest. A picture
of him hanging and his face come as small files of their own, so he is there before any sheet is."""
import hashlib,io,json,sys
from pathlib import Path
from PIL import Image
HOME=Path(__file__).resolve().parent.parent;SRC=HOME/'characters/moko/parts';OUT=HOME/'website/assets/gecko'
WIDE=2048;GAP=2;QUALITY=72;EDGE=60;MOST=1_200_000   # EDGE: how finely the soft outline is kept, a fifth of all bytes
# Every picture of these moves goes along: with every second one his tail would show twice while the page glides from one to the next.
SHEETS=(('rope',('hang','climb','sway')),('play',('music','eat','greeting')),('more',('work','cheer','nap','aim')))
STILL='hang-00'
def mark(doc):
    """What the sheets were made from, so --check can tell."""
    h=hashlib.sha256(Path(__file__).read_bytes().replace(b'\r',b''))
    for _,moves in SHEETS:
        for name in moves:
            for k in doc['motion'][name]:h.update(json.dumps(doc['parts'][k],sort_keys=True).encode());h.update((SRC/f'{k}.webp').read_bytes())
    h.update((SRC/'head.png').read_bytes());return h.hexdigest()[:16]
def webp(image,name):
    f=io.BytesIO();image.save(f,'WEBP',quality=QUALITY,method=6,alpha_quality=EDGE);(OUT/name).write_bytes(f.getvalue());return len(f.getvalue())
def pack(sizes):
    """Places on a sheet, tallest first, row by row, with a gap so no picture bleeds into its neighbour when it is drawn smaller."""
    x=y=GAP;row=0;at={}
    for k in sorted(sizes,key=lambda k:(-sizes[k][1],k)):
        w,h=sizes[k]
        if x+w+GAP>WIDE:x=GAP;y+=row+GAP;row=0
        at[k]=(x,y);x+=w+GAP;row=max(row,h)
    return at,y+row+GAP
def main():
    doc=json.loads((SRC/'parts.json').read_text('utf-8'))
    if doc.get('living')!=1:raise SystemExit('characters/moko/parts is not a body in one piece')
    now=mark(doc)
    if '--check' in sys.argv:
        old=json.loads((OUT/'moko.json').read_text('utf-8')).get('from') if (OUT/'moko.json').is_file() else ''
        print('fits the parts' if old==now else 'older than the parts: run python build/site_gecko.py');raise SystemExit(old!=now)
    OUT.mkdir(parents=True,exist_ok=True)
    for f in OUT.iterdir():f.unlink()
    box=lambda k:[round(v,3) for v in doc['parts'][k]['box']];total=0;moves={};mid=lambda row,a:round(sum(doc['parts'][k][a] for k in row)/len(row),2)
    out=dict(note='Written by build/site_gecko.py from characters/moko/parts.',cycle=doc['cycle'],sheets=[],moves=moves);grips=set()
    for n,(sheet,take) in enumerate(SHEETS):
        rows={m:doc['motion'][m] for m in take};pics={k:Image.open(SRC/f'{k}.webp').convert('RGBA') for row in rows.values() for k in row}
        at,high=pack({k:p.size for k,p in pics.items()});page=Image.new('RGBA',(WIDE,high))
        for k,p in pics.items():page.paste(p,at[k])
        total+=webp(page,f'{sheet}.webp');out['sheets'].append(f'{sheet}.webp')
        for m,row in rows.items():
            grips|={(doc['parts'][k]['grip-x'],doc['parts'][k]['grip-y']) for k in row}
            # Each picture: left, top, width and height on the sheet, then its box in body units from the fist.
            gx,gy=doc['parts'][row[0]]['grip-x'],doc['parts'][row[0]]['grip-y']
            moves[m]=dict(sheet=n,pace=doc['pace'][m],slack=doc['parts'][row[0]]['slack'],head=[round(mid(row,'head-x')-gx,2),round(mid(row,'head-y')-gy,2)],
                row=[[*at[k],*pics[k].size,round(box(k)[0]-gx,3),round(box(k)[1]-gy,3),*box(k)[2:]] for k in row])
    if len(grips)!=1:raise SystemExit(f'The fist must be at one place in every picture on the rope, not at {sorted(grips)}')
    gx,gy=next(iter(grips));p=Image.open(SRC/f'{STILL}.webp').convert('RGBA');total+=webp(p,'still.webp');b=box(STILL);out['still']=[0,0,*p.size,round(b[0]-gx,3),round(b[1]-gy,3),*b[2:]]
    face=Image.open(SRC/'head.png').convert('RGBA');side=max(face.size);sq=Image.new('RGBA',(side,side));sq.paste(face,((side-face.width)//2,(side-face.height)//2));total+=webp(sq.resize((96,96),Image.LANCZOS),'face.webp')
    out['from']=now;text=json.dumps(out,separators=(',',':'));(OUT/'moko.json').write_text(text,'utf-8',newline='\n');total+=len(text)
    for f in sorted(OUT.iterdir()):print(f'{f.name:12} {f.stat().st_size/1000:7.1f} KB')
    print(f'{sum(len(m["row"]) for m in moves.values())} pictures, {len(moves)} moves, {total/1000:.0f} KB in all')
    if total>MOST:raise SystemExit(f'More than {MOST/1000:.0f} KB')
if __name__=='__main__':main()
