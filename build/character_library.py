"""Build the downloadable character catalog from Drift's own data and art."""
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0,'app')
from character_library import ID, allowed, MAX_FILES, MAX_UNPACKED, MAX_ZIP


def read_actor(folder):
    manifest=folder/'character.json'
    actor=json.loads(manifest.read_text('utf-8-sig'))
    if actor['id']!=folder.name or not ID.fullmatch(actor['id']):
        raise ValueError(f'{folder}: id must match its folder name')
    return actor


def write_pack(library, actor, files):
    key,version=actor['id'],actor['version']
    if len(files)>MAX_FILES or sum(len(data) for _,data in files)>MAX_UNPACKED:
        raise ValueError(f'{key}: character artwork exceeds the download limit')
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for name,data in files:
            if not allowed(name):
                raise ValueError(f'Unexpected file {key}/{name}')
            entry=zipfile.ZipInfo(name,(2026,1,1,0,0,0))
            entry.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(entry,data.replace(b'\r\n',b'\n') if name.endswith('.json') else data)
    payload=output.getvalue()
    if len(payload)>MAX_ZIP:
        raise ValueError(f'{key}: compressed download exceeds the limit')
    sha=hashlib.sha256(payload).hexdigest()
    filename=f'{key}-{version}-{sha[:12]}.zip'
    (library/filename).write_bytes(payload)
    return dict(id=key,name=actor['name'],collection=actor.get('collection','Drift originals'),
                version=version,size=len(payload),sha256=sha,file='library/'+filename)


def build(root,originals=None):
    library=root/'library'
    library.mkdir(exist_ok=True)
    actors={folder.name:read_actor(folder) for folder in sorted(root.iterdir())
            if (folder/'character.json').is_file()}
    rows=[]
    for key,actor in actors.items():
        folder=root/key
        files=[('character.json',(folder/'character.json').read_bytes())]
        if actor.get('parts')=='parts':
            files.extend((file.relative_to(folder).as_posix(),file.read_bytes())
                         for file in sorted((folder/'parts').iterdir()) if file.is_file())
        rows.append(write_pack(library,actor,files))
    for key in originals or ():
        actor=actors.get(key)
        if not actor or actor.get('parts')!='parts':
            raise ValueError(f'{key}: a pixel alternate needs an original with rendered parts')
        pixel=dict(actor,id=key+'-pixel',collection='Pixel originals')
        if pixel['id'] in actors or not ID.fullmatch(pixel['id']):
            raise ValueError(f"{pixel['id']}: invalid or occupied variant ID")
        pixel.pop('parts')
        pixel.pop('partner',None)
        # The seasonal theme points to the original ID. A downloaded sprite is selectable at any time.
        pixel['guest']=False
        manifest=(json.dumps(pixel,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
        rows.append(write_pack(library,pixel,[('character.json',manifest)]))
    rows.sort(key=lambda row:row['id'])
    (root/'library.json').write_text(json.dumps({'characters':rows},indent=2)+'\n',
                                     encoding='utf-8',newline='\n')
    return rows


if __name__=='__main__':
    starter=Path('build/starter-characters.json')
    originals=json.loads(starter.read_bytes()) if starter.is_file() else ()
    print('Packed',len(build(Path('characters'),originals)),'downloadable characters')
