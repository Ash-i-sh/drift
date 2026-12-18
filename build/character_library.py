"""Build the downloadable character catalog from Drift's own data and art, with a picture of each look."""
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

sys.path[:0]=['app','build']
from crew_library import convert, crew_rows
from character_library import ID, allowed, FORMAT, MAX_FILES, MAX_UNPACKED, MAX_ZIP


def read_actor(folder):
    manifest=folder/'character.json'
    actor=json.loads(manifest.read_text('utf-8-sig'))
    if actor['id']!=folder.name or not ID.fullmatch(actor['id']):
        raise ValueError(f'{folder}: id must match its folder name')
    return actor


def write_pack(library, actor, files, starters):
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
    return dict(id=key,name=actor['name'],collection=actor.get('collection','Seasonal visitors' if actor.get('guest') and actor['id'] not in starters else 'Drift originals'),
                version=version,size=len(payload),sha256=sha,file='library/'+filename)


def pictures(root, key, source):
    """Name each catalogue picture of a character by its checksum and describe it for catalogue.json."""
    shots={}
    for look in ('pixel','real'):
        picture=source/f'{key}-{look}.webp'
        if not picture.is_file():continue
        data=picture.read_bytes()
        sha=hashlib.sha256(data).hexdigest()
        name=f'previews/{key}-{look}-{sha[:12]}.webp'
        target=root/'library'/name
        target.parent.mkdir(exist_ok=True)
        if not target.is_file():target.write_bytes(data)
        shots[look]=dict(file='library/'+name,size=len(data),sha256=sha)
    return shots


def build(root,previews=Path('build/previews'),crew=None):
    library=root/'library'
    library.mkdir(exist_ok=True)
    rows=[]
    starters=set(json.loads(Path('build/starter-characters.json').read_bytes()))
    expected=starters|set(json.loads(Path("build/miniatures.json").read_bytes()))
    for folder in sorted(root.iterdir()):
        if not (folder/'character.json').is_file():continue
        if folder.name not in expected:continue
        actor=read_actor(folder)
        files=[('character.json',(folder/'character.json').read_bytes())]
        if actor.get('parts')=='parts':
            files.extend((file.relative_to(folder).as_posix(),file.read_bytes())
                         for file in sorted((folder/'parts').iterdir()) if file.is_file())
        row=write_pack(library,actor,files,starters)
        row['look']='real' if actor.get('parts')=='parts' else 'pixel'
        row['previews']=pictures(root,actor['id'],previews)
        if 'real' not in row['previews']:raise ValueError(f"Rebuild catalogue previews for {folder.name}")
        rows.append(row)
    if expected!={r["id"] for r in rows}:raise ValueError("Missing characters")
    rows.sort(key=lambda row:row['id'])
    if crew is not None:
        convert(crew, root, previews, write_pack, pictures)
    # Pre-1.6 clients only read characters and cannot render timed sprite packs.
    companions=crew_rows(root)
    (root/'catalogue.json').write_text(json.dumps({'format':FORMAT,'characters':rows,'companions':companions},indent=2)+'\n',
                                     encoding='utf-8',newline='\n')
    return rows + companions


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--crew',type=Path,help='Refresh the One Piece packs from a folder of Straw Hats sprite ZIPs')
    print('Packed',len(build(Path('characters'),crew=cli.parse_args().crew)),'downloadable characters. Run build/catalogue_previews.py first for their pictures.')
