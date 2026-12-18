"""Catalog and data-only downloads for optional Companion characters."""
import hashlib
import io
import json
import re
import shutil
import struct
import tempfile
import zipfile
from pathlib import Path

import updates

ID = re.compile(r'[a-z0-9-]{1,40}')
MAX_ZIP = 20_000_000
MAX_FILES = 164
MAX_UNPACKED = 36_000_000
MAX_PICTURE = 400_000
LOOKS = ('pixel', 'real')
# Catalogues before the Characters page (Drift 1.3.0) have no format and list pixel originals as separate rows.
FORMAT = 2

# Older installations can have downloaded copies outside the application directory.
# Hide those IDs even offline and leave the user's files and imports intact.
RETIRED = frozenset(('c-3po','darth-vader','doc-brown','hare','kinako','mosso',
                     'nyx','orbit','rattle','ruyi','yoda','spider-man'))


def retired(key):
    return isinstance(key,str) and key.removesuffix('-pixel') in RETIRED


def catalog(data):
    out = {}
    document = json.loads(data)
    if not isinstance(document,dict) or not isinstance(document.get('characters'),list):
        raise ValueError('Invalid character catalog.')
    if type(document.get('format')) is not int or document['format'] < FORMAT:
        raise ValueError('The character catalogue is from an older Drift.')
    # Keep the newer timed sprite format out of the list read by 1.5.x clients.
    companions = document.get('companions', [])
    if not isinstance(companions, list):
        raise ValueError('Invalid companion catalog.')
    for row in (document['characters'][:200] + companions[:200])[:200]:
        if not isinstance(row,dict):
            continue
        key, digest = row.get('id', ''), row.get('sha256', '')
        if not isinstance(key, str) or not ID.fullmatch(key) or retired(key) or key in out:
            continue
        version, size = row.get('version'), row.get('size')
        if type(version) is not int or version < 1 or type(size) is not int or not 0 < size <= MAX_ZIP:
            continue
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
            continue
        file = f'library/{key}-{version}-{digest[:12]}.zip'
        if row.get('file') != file:
            continue
        out[key] = dict(id=key, name=str(row.get('name') or key)[:40],
                        collection=str(row.get('collection') or 'Drift originals')[:40],
                        version=version, size=size, digest=digest, file=file,
                        look='real' if row.get('look')=='real' else 'pixel',
                        previews=pictures(key, row.get('previews')))
    return out


def pictures(key, shots):
    """The catalogue pictures of a row, one per look. Any malformed entry drops them all."""
    out = {}
    if not isinstance(shots, dict):
        return out
    for look, shot in shots.items():
        if look not in LOOKS or not isinstance(shot, dict):
            return {}
        file, size, digest = shot.get('file'), shot.get('size'), shot.get('sha256')
        if (not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest)
                or type(size) is not int or not 0 < size <= MAX_PICTURE
                or file != f'library/previews/{key}-{look}-{digest[:12]}.webp'):
            return {}
        out[look] = dict(file=file, size=size, digest=digest)
    return out


def preview(repo, row, look, bundled, cache, online=True):
    """The verified bytes of a catalogue picture: from the app, else the cache, else GitHub. None when it cannot be had.
    With online off only the app and the cache are read, so it is safe on the window's thread."""
    shot = row.get('previews', {}).get(look)
    if not shot:
        return None
    good = lambda data: data is not None and len(data) == shot['size'] and hashlib.sha256(data).hexdigest() == shot['digest']
    for folder in (bundled, cache):
        try:
            data = (Path(folder) / shot['file']).read_bytes()
        except OSError:
            continue
        if good(data):
            return data
    if not online:
        return None
    try:
        data = updates.fetch(address(repo) + shot['file'], shot['size'])
    except Exception:
        return None
    if not good(data):
        return None
    try:
        target = Path(cache) / shot['file']
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    except OSError:
        pass
    return data


def address(repo):
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', repo):
        raise ValueError('The character library has no configured GitHub repository.')
    return f'https://raw.githubusercontent.com/{repo}/HEAD/characters/'


def refresh(repo):
    return catalog(updates.fetch(address(repo) + 'catalogue.json', 400_000))


def allowed(filename):
    return (filename in {'character.json', 'parts/parts.json'} or
            re.fullmatch(r'parts/[a-z0-9-]{1,40}\.png', filename) and
            Path(filename).stem not in {'con','aux','prn','nul',*(f'com{i}' for i in range(1,10)),*(f'lpt{i}' for i in range(1,10))})


def remove(root, key):
    """Delete a downloaded character folder. Only a real folder directly inside the library is touched."""
    if not ID.fullmatch(key):
        return False
    folder = Path(root) / key
    if not folder.is_dir() or folder.is_symlink() or folder.resolve().parent != Path(root).resolve():
        return False
    shutil.rmtree(folder)
    return True


def install(repo, row, root):
    data = updates.fetch(address(repo) + row['file'], row['size'])
    key = row['id']
    if not ID.fullmatch(key) or len(data) != row['size'] or hashlib.sha256(data).hexdigest() != row['digest']:
        raise ValueError('The character download does not match its checksum.')
    root.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as archive, tempfile.TemporaryDirectory(dir=root, prefix='.character-') as tmp:
        work = Path(tmp)
        staged = work / 'new'
        files = updates.members(archive, MAX_FILES, MAX_UNPACKED)
        if any(not allowed(item.filename) for item in files):
            raise ValueError('Unexpected file in the character pack.')
        names = [item.filename for item in files]
        if len(set(names)) != len(names) or 'character.json' not in names:
            raise ValueError('The character pack is incomplete.')
        manifest = json.loads(archive.read('character.json'))
        if manifest.get('id') != key or manifest.get('version') != row['version']:
            raise ValueError('The character pack has the wrong identity.')
        if manifest.get('parts'):
            if manifest['parts'] != 'parts' or 'parts/parts.json' not in names:
                raise ValueError('The character pack has no render metadata.')
            parts = json.loads(archive.read('parts/parts.json')).get('parts', {})
            if not {'head', 'head-shut'} <= parts.keys() or any(f'parts/{part}.png' not in names for part in parts):
                raise ValueError('The character pack has missing artwork.')
        pixels=0
        for item in files:
            target = staged / item.filename
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(item) as source, target.open('xb') as output:
                if target.suffix=='.png':
                    header=source.read(24)
                    if len(header)!=24 or header[:8]!=b'\x89PNG\r\n\x1a\n':
                        raise ValueError('The character pack has an invalid picture.')
                    length, kind, width, height=struct.unpack('>I4sII',header[8:])
                    pixels+=width*height
                    if length!=13 or kind!=b'IHDR' or not (0<width<=2048 and 0<height<=2048) or pixels>20_000_000:
                        raise ValueError('The character pictures exceed the size limit.')
                    output.write(header)
                shutil.copyfileobj(source, output)
        target = root / key
        old = root / ('.'+key+'.previous')
        if any(path.is_symlink() or path.resolve().parent!=root.resolve() for path in (target,old)):
            raise ValueError('The character folder points outside the library.')
        if old.exists() and not target.exists():
            old.rename(target)
        if old.exists():
            shutil.rmtree(old)
        if target.exists():
            target.rename(old)
        try:
            staged.rename(target)
        except OSError:
            if old.exists():
                old.rename(target)
            raise
        if old.exists():
            shutil.rmtree(old,ignore_errors=True)
    return key
