"""Build One Piece data-only downloads from the published Straw Hats sprite ZIPs.

To update the crew, download the individual ZIPs from the straw-hats-v1
release and run python build/character_library.py --crew dist/straw-hats-v1.
Ordinary catalogue rebuilds use only the checked-in archives and pictures.
"""
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

PINS = Path('build/crew.json')
ROLES = {
    'Luffy': 'Captain', 'Zoro': 'Swordsman', 'Sanji': 'Cook', 'Nami': 'Navigator',
    'Usopp': 'Sniper', 'Chopper': 'Doctor', 'Robin': 'Archaeologist',
    'Franky': 'Shipwright', 'Brook': 'Musician', 'Jinbe': 'Helmsman',
}


def draw_preview(source, output):
    """Match the 240 by 300 catalogue cards, using the original full-resolution idle pose."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter
    from community_sprites import read_frame, visible_bounds

    with zipfile.ZipFile(source) as z:
        idle, = [k for k in z.namelist() if Path(k).name == 'shime1.png']
        image = read_frame(z.read(idle))
    left, top, right, bottom = visible_bounds(image)
    art = image.copy(left, top, right-left, bottom-top)
    art = art.scaled(216, 276, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    card = QImage(240, 300, QImage.Format_ARGB32_Premultiplied)
    card.fill(0)
    with QPainter(card) as painter:
        painter.drawImage((240-art.width())//2, (300-art.height())//2, art)
    if not card.save(str(output), 'WEBP', 94):
        raise OSError(f'Could not save {output}')


def convert(source, root, previews, write_pack, pictures):
    """Reuse the same checks, sprite alignment and action parser as the in-app importer."""
    import community_sprites

    pins = {}
    previews.mkdir(parents=True, exist_ok=True)
    for name, role in ROLES.items():
        key = name.lower()
        archive = source / (name + '.zip')
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            imported, = community_sprites.install(archive, work)
            folder = work / imported
            actor = json.loads((folder/'character.json').read_bytes())
            info = json.loads((folder/'parts/parts.json').read_bytes())
            if not info.get('clips') or not info.get('motion', {}).get('idle'):
                raise ValueError(f'{name} needs an idle pose and timed actions')
            routine = next(iter(info['clips'].values()))['title']
            actor.update(id=key, name=name, version=1, collection='One Piece', role=role, routine=routine)
            files = [('character.json', json.dumps(actor, ensure_ascii=False).encode('utf8'))]
            files.extend(('parts/'+p.name, p.read_bytes()) for p in sorted((folder/'parts').iterdir()))
            row = write_pack(root/'library', actor, files, set())
        draw_preview(archive, previews / f'{key}-real.webp')
        shot = pictures(root, key, previews)['real']
        pins[key] = dict(version=row['version'], sha256=row['sha256'], preview=shot['sha256'])
        print(f"{name} · {len(info['clips'])} actions · {row['size']:,} bytes")
    PINS.write_text(json.dumps(pins, indent=2)+'\n', encoding='utf-8', newline='\n')


def crew_rows(root):
    """Pin content hashes so rebuilding the catalogue never needs the source sprite ZIPs."""
    def checked(path, digest):
        data = (root/path).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'Damaged companion asset {path}')
        return dict(file=path, size=len(data), sha256=digest)

    pins = json.loads(PINS.read_bytes())
    rows = []
    for name in ROLES:
        key = name.lower()
        pin = pins[key]
        version, pack, shot = pin['version'], pin['sha256'], pin['preview']
        file = checked(f'library/{key}-{version}-{pack[:12]}.zip', pack)
        preview = checked(f'library/previews/{key}-real-{shot[:12]}.webp', shot)
        rows.append(dict(id=key, name=name, collection='One Piece', version=version,
                         **file, look='real', previews={'real': preview}))
    return rows
