"""A character that is one body, as a download: this Drift gets the new one, an older Drift keeps the one it can draw, and a copy from before is replaced.

    toolchain/py/python.exe build/body_pack_test.py"""
import hashlib,io,json,shutil,struct,sys,tempfile,zipfile
from pathlib import Path
sys.path[:0]=['app','build']
import character_library as L,packs
from PySide6.QtTest import QTest
from film import Film,finish
SOURCE=Path('characters').resolve();text=(SOURCE/'catalogue.json').read_bytes();doc=json.loads(text);rows=L.catalog(text)
# What an older Drift reads: it knows no bodies, and keeps of each such character the one it can draw.
older=json.loads(text);bodies=older.pop('bodies');before=L.catalog(json.dumps(older).encode());assert 'moko' in [r['id'] for r in bodies] and len({r['id'] for r in bodies})==len(bodies)
for b in bodies:
    was=before[b['id']];assert was['version']<b['version']==rows[b['id']]['version'] and was['look']=='real' and (SOURCE/was['file']).stat().st_size==was['size'],(was,b)
    with zipfile.ZipFile(SOURCE/was['file']) as z:assert 'parts/parts.json' not in z.namelist() or 'living' not in json.loads(z.read('parts/parts.json')),b['id']
    with zipfile.ZipFile(SOURCE/b['file']) as z:made=json.loads(z.read('parts/parts.json'));assert (made.get('living')==1 or made.get('between')) and json.loads(z.read('character.json'))['version']==b['version'],b['id']
was=before['moko'];assert was['version']==1
with zipfile.ZipFile(SOURCE/was['file']) as z:assert all(n.endswith(('.png','.json')) for n in z.namelist())
assert [r['id'] for r in doc['characters']].count('moko')==1
new=rows['moko'];assert new['version']==3 and new['look']=='real' and set(new['previews'])=={'pixel','real'} and new['size']<7_000_000,new
def fetch(url,limit):
    data=(SOURCE/url.split('/characters/',1)[1]).read_bytes();assert len(data)<=limit;return data
L.updates.fetch=fetch
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    # Somebody with 1.6.2: the pixel Moko in the app, the realistic one of then as a download, and in use.
    cast=Path(t)/'characters';(cast/'moko').mkdir(parents=True);shutil.copy(SOURCE/'moko/character.json',cast/'moko');(cast/'starter.json').write_text('["moko"]');(cast/'catalogue.json').write_bytes(text)
    packs.CAST=cast;f=Film(season='Off',themeSync=False,updates='Off',claude=False,character='moko');p=f.h.packs;assert p.cast['moko'].rendered is None
    L.install('a/b',was,p.actors);p.load_cast();a=p.cast['moko'];assert a.rendered is not None and not a.parts.living,'the old download is lost'
    assert next(e for e in p.entries() if e['id']=='moko')['state']=='update';assert p.update_outdated()==['moko']
    import film as F;began=F.real[1]()
    for _ in range(6000):
        if not p.library_job and not p.queue:break
        QTest.qWait(10)
    print(f'replaced after {F.real[1]()-began:.1f} s');a=p.cast['moko'];assert a.version==3 and a.parts.living and {'hang','climb','sway','music','walk'}<=a.parts.motion.keys(),(p.library_status,a.version)
    e=next(e for e in p.entries() if e['id']=='moko');assert e['state']=='ready' and e['look']=='real' and e['have']=={'pixel','real'},e
    p.remove_download('moko');assert p.cast['moko'].rendered is None and f.h.o['character']=='moko';f.close()
# The crew has no folder in the project, only archives. A finished folder becomes an archive and a row, both pinned by their checksums.
import importlib.util
spec=importlib.util.spec_from_file_location('library_build','build/character_library.py');B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
with tempfile.TemporaryDirectory() as t:
    root=Path(t);(root/'library').mkdir();pins=root/'pins.json';shots=root/'shots';shots.mkdir();one=root/'made/luffy';shutil.copytree(SOURCE/'moko',one)
    one.joinpath('character.json').write_text(json.dumps({**json.loads((one/'character.json').read_bytes()),'id':'luffy','name':'Luffy','collection':'One Piece','version':1,'bodyVersion':2}),'utf8')
    shutil.copy(SOURCE/new['previews']['real']['file'],shots/'luffy-real.webp')
    assert B.crew_bodies(root,pins)==[];row=B.pack_body(root,one,shots,pins);assert B.crew_bodies(root,pins)==[row] and row['version']==2 and row['collection']=='One Piece' and set(row['previews'])=={'real'},row
    assert B.pack_body(root,one,shots,pins)==row and B.crew_bodies(root,pins)==[row],'the same folder twice is one row'
    both=L.catalog(json.dumps({'format':doc['format'],'characters':[],'companions':[r for r in doc['companions'] if r['id']=='luffy'],'bodies':[row]}).encode());assert both['luffy']['version']==2,both
    (root/row['file']).write_bytes(b'not the archive')
    try:B.crew_bodies(root,pins)
    except ValueError:pass
    else:raise AssertionError('a damaged archive was accepted')
    p=one/'parts/parts.json';d=json.loads(p.read_bytes());d.pop('living');p.write_text(json.dumps(d))
    try:B.pack_body(root,one,shots,pins)
    except ValueError:pass
    else:raise AssertionError('a figure without a living body is no body')
    # Timed scenes with painted ways between their poses go the same way: an older Drift takes no more than 164 pictures.
    k=list(d['parts'])[:3];p.write_text(json.dumps({**d,'clips':{'clip-one':dict(frames=k,times=[0,200,400],duration=600)},'between':{f'{k[0]}>{k[1]}':[k[2]]}}));smooth=B.pack_body(root,one,shots,pins);assert smooth['version']==2 and B.crew_bodies(root,pins)==[smooth],smooth
# A character of the project whose moves got painted ways: the row for an older Drift stays the one it can draw.
import os
with tempfile.TemporaryDirectory() as t:
    root=Path(t)/'characters';root.mkdir();was=next(r for r in doc['characters'] if r['id']=='wisp');shutil.copytree(SOURCE/'wisp',root/'wisp');(root/'library').mkdir();shutil.copy(SOURCE/was['file'],root/'library')
    d=json.loads((root/'wisp/character.json').read_bytes());(root/'wisp/character.json').write_text(json.dumps({**d,'bodyVersion':d['version']+1}));p=root/'wisp/parts/parts.json';made=json.loads(p.read_bytes());k=list(made['parts'])[:3];p.write_text(json.dumps({**made,'between':{f'{k[0]}>{k[1]}':[k[2]]}}))
    read=Path.read_bytes;Path.read_bytes=lambda self:{'older-bodies.json':json.dumps([was]).encode(),'starter-characters.json':b'["wisp"]','miniatures.json':b'{}'}.get(self.name) or read(self);crew,B.crew_rows=B.crew_rows,lambda r:[];pins,B.crew_bodies=B.crew_bodies,lambda r:[]
    try:B.build(root);cat=json.loads(read(root/'catalogue.json'))
    finally:Path.read_bytes=read;B.crew_rows=crew;B.crew_bodies=pins
    assert cat['characters']==[was] and [(r['id'],r['version']) for r in cat['bodies']]==[('wisp',d['version']+1)],(cat['characters'],cat['bodies'])
for r in doc['characters']+doc['companions']:
    with zipfile.ZipFile(SOURCE/r['file']) as z:made=json.loads(z.read('parts/parts.json')) if 'parts/parts.json' in z.namelist() else {};assert not made.get('between') and made.get('living')!=1,r['id']
pinned=B.crew_bodies(SOURCE);assert [r for r in bodies if r['id'] in {p['id'] for p in pinned}]==pinned,'run build/character_library.py'
# Files that are not what they say are refused, and nothing is left behind.
def pack(change):
    with zipfile.ZipFile(SOURCE/new['file']) as z:files={n:z.read(n) for n in z.namelist()}
    change(files);b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for n,d in files.items():z.writestr(n,d)
    return b.getvalue()
def big(files):d=bytearray(files['parts/hang-00.webp']);assert d[12:16]==b'VP8X';d[24:30]=(4000).to_bytes(3,'little')*2;files['parts/hang-00.webp']=bytes(d)
bad=dict(no_picture=lambda f:f.update({'parts/hang-00.webp':b'RIFF0000WEBPnothing at all in here'}),too_large=big,twice=lambda f:f.update({'parts/hang-00.png':f['parts/head.png']}),missing=lambda f:f.pop('parts/hang-01.webp'),other=lambda f:f.update({'parts/run.exe':b'MZ'}))
for name,change in bad.items():
    data=pack(change);L.updates.fetch=lambda url,limit:data
    with tempfile.TemporaryDirectory() as t:
        try:L.install('a/b',{**new,'size':len(data),'digest':hashlib.sha256(data).hexdigest()},Path(t))
        except ValueError as ex:assert not (Path(t)/'moko').exists(),name;print('refused',name+':',ex)
        else:raise AssertionError(name+' was accepted')
# A figure with a living body and all its timed scenes has more pictures than Moko. There is an end to it all the same.
def each(side):
    def change(files):
        for n,d in list(files.items()):
            if n.endswith('.webp') and d[12:16]==b'VP8X':files[n]=d[:24]+(side-1).to_bytes(3,'little')*2+d[30:]
    return change
with zipfile.ZipFile(SOURCE/new['file']) as z:many=sum(n.endswith('.webp') for n in z.namelist())
for share,fits in ((.95,True),(1.05,False)):
    side=round((L.MAX_PIXELS*share/many)**.5);data=pack(each(side));L.updates.fetch=lambda url,limit:data
    with tempfile.TemporaryDirectory() as t:
        try:L.install('a/b',{**new,'size':len(data),'digest':hashlib.sha256(data).hexdigest()},Path(t));went=True
        except ValueError:went=False
    assert went is fits,(side,went)
print('One body, one download, and nobody loses the Moko they have');finish()
