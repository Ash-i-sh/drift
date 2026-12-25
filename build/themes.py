"""Pack the seasonal looks for hosting, or preview them.

    python build/themes.py            write the theme index and packs
    python build/themes.py preview    render every theme to dist/preview/themes.png"""
import sys;sys.path.insert(0,'app')
from pathlib import Path
import json,hashlib,zipfile,re
def pack(kind,main,read,allowed):
    """Zip every folder of one kind and write its index."""
    root=Path(kind);(root/'packs').mkdir(exist_ok=True);index=root/'index.json';rows=[];old={a['id']:a for a in json.loads(index.read_text())[kind]} if index.exists() else {}
    for f in sorted(root.glob('*/'+main)):
        a=read(f.parent);files=sorted(p for p in f.parent.iterdir() if p.suffix.lower() in allowed);file=root/'packs'/f'{a.id}-{a.version}.zip'
        if a.id!=f.parent.name:raise SystemExit(f'{f}: the id must match the folder name')
        with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED) as z:
            for p in files:
                item=zipfile.ZipInfo(p.name,(2026,1,1,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;z.writestr(item,p.read_bytes().replace(b'\r\n',b'\n') if p.suffix in ('.json','.svg') else p.read_bytes())
        data=file.read_bytes();sha=hashlib.sha256(data).hexdigest();was=old.get(a.id)
        if was and was['version']==a.version and was['sha256']!=sha:raise SystemExit(f'{a.name} changed. Raise "version" in {f} so people receive it.')
        rows.append(dict(id=a.id,name=a.name,version=a.version,file=f'packs/{file.name}',sha256=sha,size=len(data)));print(a.name,a.version,f'{len(data)/1024:.1f} KB')
    keep={Path(a['file']).name for a in rows}
    for p in (root/'packs').glob('*.zip'):
        if p.name not in keep:p.unlink()
    index.write_text(json.dumps({kind:rows},indent=1)+'\n','utf8',newline='\n')
def both():
    from PySide6.QtGui import QGuiApplication
    app=QGuiApplication.instance() or QGuiApplication([])
    from packs import Pack,KIND
    # characters/index.json serves pre-catalogue clients with older pixel-only manifests.
    # The current character archives are produced by build/character_library.py.
    pack('themes','theme.json',Pack,KIND)
def preview():
    sys.path.insert(0,'build')
    from film import Film,QImage,QPainter,QColor,Clock,dt
    f=Film(size=(620,300),season='Off',character='moko');h,i=f.h,f.i;shots=[]
    for k in h.packs.all:
        h.o['season']=k;h.packs.refresh(True);i.showpanel('');f.run(1.5,False);shots.append(f.shot('#5d7590'))
        h.studio.forced=True;i.showpanel('Home');i.leaveAt=0;f.run(.28,False);shots.append(f.shot('#5d7590'));f.run(1.4,False);shots.append(f.shot('#5d7590'));i.deco.celebrate();f.run(.5,False);shots.append(f.shot('#5d7590'));f.run(2.5,False)
    sheet=QImage(4*1240,len(shots)//4*600,QImage.Format_RGB32);p=QPainter(sheet)
    for j,s in enumerate(shots):p.drawImage(j%4*1240,j//4*600,s)
    p.end();Path('dist/preview').mkdir(parents=True,exist_ok=True);sheet.scaledToWidth(2480,).save('dist/preview/themes.png');f.close()
preview() if 'preview' in sys.argv else both()
