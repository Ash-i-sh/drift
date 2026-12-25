"""Puts Moko's own actions into his finished folder and checks them (see app/living.py).

    python rig/pack.py RENDERS OLD NEW      RENDERS from moves.py (render, fill); OLD the folder characters/moko as it is now; NEW the folder to write

Every picture that is there already is copied as it is, byte for byte. The new ones go the same way his others went:
cropped, saved as WebP, on the rope mirrored, so the free hand is on the side he faces, and moved so that his middle
stays where it is when he lets go. Nothing is deleted but pictures of an earlier try whose name begins with act- or land-."""
import json, os, shutil, sys
os.environ['QT_QPA_PLATFORM'] = 'offscreen'; sys.dont_write_bytecode = True
from pathlib import Path
from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QImage, QGuiApplication, QPainter
app = QGuiApplication([]); src, old, new = map(Path, sys.argv[1:4]); SIDE, DOWN = -4.6, 2.5; QUALITY = 88; FOOT = 9.85; wrong = []
ACTS = {'act-tongue': dict(title='Catch a fly', place='rope', times=1, big=False), 'act-lick': dict(title='Lick an eye clean', place='rope', times=1, big=False),
        'land': None,      # not an action: the app plays it once when he comes down
        'act-colour': dict(title='Change colour', place='rope', times=1, big=False), 'act-stretch': dict(title='Stretch and yawn', place='floor', times=1, big=False)}


def crop(image, name):
    """The part of a picture that has anything in it. It must not touch the edge. Also how far down the solid part goes."""
    i = image.convertToFormat(QImage.Format_Alpha8); w, h, step = i.width(), i.height(), i.bytesPerLine(); data = bytes(i.constBits()); rows = [y for y in range(h) if max(data[y * step:y * step + w]) > 4]; y0, y1 = rows[0], rows[-1]
    band = [data[y * step:y * step + w] for y in range(y0, y1 + 1)]; cols = [x for x in range(w) if max(r[x] for r in band) > 4]; x0, x1 = cols[0], cols[-1]
    if x0 == 0 or y0 == 0 or x1 == w - 1 or y1 == h - 1: wrong.append(f'{name}: cut off at the edge {(x0, y0, x1, y1)} of {(w, h)}')
    solid = [y for y in range(y0, y1 + 1) if max(data[y * step:y * step + w]) > 150]; x0, y0 = max(0, x0 - 1), max(0, y0 - 1); return QRect(x0, y0, min(w - 1, x1 + 1) - x0 + 1, min(h - 1, y1 + 1) - y0 + 1), solid[-1] + 1


def seen(folder, box, key, n=240, z=4.):
    """A picture where the app draws it, small and on grey, to compare two of them."""
    o = QImage(n, n, QImage.Format_RGB32); o.fill(0x808080); p = QPainter(o); p.setRenderHint(QPainter.SmoothPixmapTransform); x, y, w, h = box; from PySide6.QtCore import QRectF; p.drawImage(QRectF(n / 2 + x * z, n / 2 + y * z, w * z, h * z), QImage(str(folder / f'{key}.webp'))); p.end(); return bytes(o.constBits())
def apart(a, b): return (sum((x - y) ** 2 for x, y in zip(a[1::4], b[1::4])) / (len(a) / 4)) ** .5


out = new / 'parts'; out.mkdir(parents=True, exist_ok=True); same = 0
for f in (old / 'parts').iterdir():
    if f.is_file(): shutil.copyfile(f, out / f.name); same += 1
doc = json.loads((old / 'parts/parts.json').read_text('utf-8')); doc['acts'] = {}; made = set(); LANDS = []
for name, act in ACTS.items():
    if not (src / f'{name}.json').is_file(): wrong.append(f'{name}: not rendered'); continue
    d = json.loads((src / f'{name}.json').read_text()); rope = d['kind'] == 'rope'; z = d['ppu']; row = []; soles = []; grips = set(); looks = []
    for n, at in enumerate(d['frames']):
        key = f'{name}-{n:02d}'; i = QImage(str(src / f'{key}.png'))
        if i.isNull(): wrong.append(f'{key}: the picture is missing'); continue
        r, low = crop(i, key); i = i.copy(r); x, y, w, h = d['left'] + r.x() / z, d['top'] + r.y() / z, r.width() / z, r.height() / z; at = dict(at); soles.append(d['top'] + low / z)
        if rope:
            i = i.flipped(Qt.Horizontal) if hasattr(i, 'flipped') else i.mirrored(True, False); x = -(x + w) + SIDE; y += DOWN
            at = {k: (-v if k == 'head-a' else -v + SIDE if k.endswith('-x') else v + DOWN) for k, v in at.items()}; at['slack'] = 3.; grips.add((round(at['grip-x'], 2), round(at['grip-y'], 2)))
        i.save(str(out / f'{key}.webp'), 'WEBP', QUALITY); made.add(f'{key}.webp'); box = [round(v, 4) for v in (x, y, w, h)]; doc['parts'][key] = {'box': box, **{k: round(v, 3) for k, v in at.items()}}; row.append(key); looks.append(seen(out, box, key))
        if max(abs(box[0]), abs(box[1]), abs(box[0] + box[2]), abs(box[1] + box[3])) > 30: wrong.append(f'{key}: reaches further than 30 units from the middle')
        if any(abs(v) > 32 for k, v in at.items() if k[-2:] in ('-x', '-y')): wrong.append(f'{key}: a point further than 32 units away')
    if not row: continue
    if name == 'land': LANDS = soles
    doc['motion'][name] = row; doc['pace'][name] = d['fps']; steps = [apart(a, b) for a, b in zip(looks, looks[1:])]; home = 'hang-00' if rope else 'idle-00'
    if act: doc['acts'][name] = act
    k = seen(out, doc['parts'][home]['box'], home)
    print(f'{name:12s} {len(row)} pictures at {d["fps"]:g}, {len(row) / d["fps"]:.1f} s, steps {min(steps):.1f} to {max(steps):.1f}, first to {home} {apart(looks[0], k):.1f}, last to {home} {apart(looks[-1], k):.1f}' + ('' if rope else f', soles {min(soles):.2f} to {max(soles):.2f}'))
    if len(grips) > 1: wrong.append(f'{name}: the grip moves')
    if act and apart(looks[0], k) > 6 or apart(looks[-1], k) > 8: wrong.append(f'{name}: does not begin and end in {home}')
    if act and not rope and (max(soles) - FOOT > .35 or FOOT - min(soles) > .35): wrong.append(f'{name}: the lowest point is not on the floor')
if 'land' in doc['motion'] and max(abs(v) for v in [soles_ - FOOT for soles_ in LANDS]) > 1.: wrong.append('land: too far from the floor')
for f in [*out.glob('act-*.webp'), *out.glob('land-*.webp')]:
    if f.name not in made: f.unlink()
(out / 'parts.json').write_text(json.dumps(doc, separators=(',', ':'))); c = (old / 'character.json').read_text('utf-8'); was = json.loads(c)['bodyVersion']; (new / 'character.json').write_text(c.replace(f'"bodyVersion": {was}', f'"bodyVersion": {was + 1}'), 'utf-8', newline='\n')
pixels = 0; big = 0
for f in out.iterdir():
    if f.suffix in ('.webp', '.png'): i = QImage(str(f)); pixels += i.width() * i.height(); big = max(big, f.stat().st_size)
import io, zipfile
b = io.BytesIO()
with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as zf:
    for f in sorted([new / 'character.json', *out.iterdir()]): zf.write(f, f.relative_to(new).as_posix())
files = len(list(out.iterdir())) - 1; print(f'{files} pictures ({same - 1} as they were), {len(doc["motion"])} rows, {pixels / 1e6:.2f} million pixels, zip {len(b.getvalue()) / 1e6:.2f} MB, largest picture {big / 1e3:.0f} KB, bodyVersion {was + 1}')
if files >= 700: wrong.append('700 pictures or more')
if pixels > 30e6: wrong.append('more than 30 million pixels')
if len(b.getvalue()) > 18e6: wrong.append('more than 18 MB')
if big > 400e3: wrong.append('a picture over 400 KB')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'app')); import real; p = real.Parts(out); print('the app reads it: living', p.living, 'rows', len(p.motion), 'own', {k: v['title'] for k, v in p.own.items()})
print('NOTHING WRONG' if not wrong else 'WRONG:\n  ' + '\n  '.join(wrong[:40]))
