"""Turns the rendered rows into a finished character folder, checks it, and says what is wrong.
    make.py pack <who>      reads dist/alive/<who>/renders and <who>/pack.json, writes dist/alive/characters/<who>
pack.json: {"foot": 5.8, "cycle": 7.0, "bodyVersion": 2, "upright": true, "jumps": ["pose-cheer"], "fade": [-10.8, -8.6]}
    foot = kinds.FOOT of its body, cycle = how much rope one loop of `climb` takes in, jumps = floor rows that may leave the floor,
    reach = [10, 110], the angles from the first to the last picture of `aim`, when they are others than these,
    acts = {"act-name": {"title": "What people read", "place": "floor" or "rope", "big": false, "times": 1}} for actions of his own, each with a row of that name,
    fade = only for a body that grows out of its rope: from the first height to the second the picture comes in from nothing"""
import json, os, shutil, sys
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); import where; where.fonts()
from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QImage, QGuiApplication
from PIL import Image, ImageChops, ImageStat
from PySide6.QtGui import QPainter, QLinearGradient, QColor
app = QGuiApplication([]); who = sys.argv[1]; src = where.WORK / who / 'renders'; cfg = json.loads((where.KIT / who / 'pack.json').read_text()); home = where.WORK / 'characters' / who; out = home / 'parts'; OLD = where.CHARACTERS / who; wrong = []
LONE = {'sway', 'aim', 'land'}      # rows that do not close


def crop(image, name, soft=4):
    """The part of a picture that has anything in it. It must not touch the edge of the window it was taken through."""
    i = image.convertToFormat(QImage.Format_Alpha8); w, h, step = i.width(), i.height(), i.bytesPerLine(); data = bytes(i.constBits()); rows = [y for y in range(h) if max(data[y * step:y * step + w]) > soft]; y0, y1 = rows[0], rows[-1]
    band = [data[y * step:y * step + w] for y in range(y0, y1 + 1)]; cols = [x for x in range(w) if max(r[x] for r in band) > soft]; x0, x1 = cols[0], cols[-1]
    if x0 == 0 or y0 == 0 or x1 == w - 1 or y1 == h - 1: wrong.append(f'{name}: cut off at the edge of its window')
    solid = [y for y in range(y0, y1 + 1) if max(data[y * step:y * step + w]) > 150]; x0, y0 = max(0, x0 - 1), max(0, y0 - 1); return QRect(x0, y0, min(w - 1, x1 + 1) - x0 + 1, min(h - 1, y1 + 1) - y0 + 1), solid[-1] + 1


def fade(image, d, z):
    """Lets the top of a rope picture run out into the rope: nothing at the first height, all of him from the second one on."""
    i = image.convertToFormat(QImage.Format_ARGB32_Premultiplied); a, b = ((y - d['top']) * z for y in cfg['fade']); g = QLinearGradient(0, a, 0, b); [g.setColorAt(k / 8, QColor(0, 0, 0, round(255 * (k / 8) ** 2 * (3 - k / 4)))) for k in range(9)]; p = QPainter(i); p.setCompositionMode(QPainter.CompositionMode_DestinationIn); p.fillRect(i.rect(), g); p.end(); return i.convertToFormat(QImage.Format_ARGB32)


out.mkdir(parents=True, exist_ok=True); made = set(); doc = dict(living=1, upright=cfg.get("upright", True), cycle=cfg['cycle'], pace={}, motion={}, parts={}); pixels = 0; doc.update({k: cfg[k] for k in ('reach', 'scale', 'eyes', 'acts', 'signed') if k in cfg}); heads = json.loads((src / 'heads.json').read_text()); one = 'ppu' in heads; tell = []
for name in (['head', 'head-shut', 'headphones'] if one else list(heads)):
    h = heads if one else heads[name]; i = QImage(str(src / f'{name}.png')); r, _ = crop(i, name); z = h['ppu']; i.copy(r).save(str(out / f'{name}.png')); made.add(f'{name}.png'); doc['parts'][name] = dict(box=[round(v, 4) for v in (h['left'] + r.x() / z, h['top'] + r.y() / z, r.width() / z, r.height() / z)]); pixels += r.width() * r.height()
for f in sorted(src.glob('*.json')):
    if f.name == 'heads.json': continue
    d = json.loads(f.read_text()); name = f.stem; doc['pace'][name] = d['fps']; doc['motion'][name] = []; z = d['ppu']; grips = []; soles = []; small = []
    for n, at in enumerate(d['frames']):
        key = f'{name}-{n:02d}'; i = QImage(str(src / f'{key}.png'))
        if i.isNull(): wrong.append(f'{key}: the picture is missing'); continue
        if d['kind'] == 'rope' and 'fade' in cfg: i = fade(i, d, z)
        r, low = crop(i, key); soles.append(d['top'] + low / z); box = [d['left'] + r.x() / z, d['top'] + r.y() / z, r.width() / z, r.height() / z]; i.copy(r).save(str(out / f'{key}.webp'), 'WEBP', 88); made.add(f'{key}.webp')
        doc['parts'][key] = {'box': [round(v, 4) for v in box], **at}; doc['motion'][name].append(key); pixels += r.width() * r.height()
        if max(abs(box[0]), abs(box[1]), abs(box[0] + box[2]), abs(box[1] + box[3])) > 30: wrong.append(f'{key}: reaches further than 30 units from the middle')
        if any(abs(v) > 32 for k, v in at.items() if k[-2:] in ('-x', '-y')): wrong.append(f'{key}: a point further than 32 units away')
        if d['kind'] == 'rope':
            if 'grip-x' not in at: wrong.append(f'{key}: no grip')
            else: grips.append((at['grip-x'], at['grip-y']))
        p = Image.open(src / f'{key}.png').convert('RGBA'); back = Image.new('RGBA', p.size, '#808080'); back.alpha_composite(p); small.append(back.convert('L').resize((p.width // 3, p.height // 3)))
    if grips and max(max(abs(a - b) for a, b in zip(g, grips[0])) for g in grips) > .15: wrong.append(f'{name}: the grip moves, he would jump on the rope')
    if d['kind'] == 'floor' and name not in cfg.get('jumps', ()) and name != 'land' and max(abs(s - cfg['foot']) for s in soles) > .35: wrong.append(f'{name}: soles between {min(soles):.2f} and {max(soles):.2f}, the floor is at {cfg["foot"]}')
    step = [ImageStat.Stat(ImageChops.difference(a, b)).rms[0] for a, b in zip(small, small[1:])]; seam = 0 if name in LONE or len(small) < 3 else ImageStat.Stat(ImageChops.difference(small[-1], small[0])).rms[0]; tell.append('%-12s %2d @%-5g steps %.1f to %.1f%s' % (name, len(small), d['fps'], min(step), max(step), '' if name in LONE else ', last to first %.1f' % seam))
    if seam > 1.35 * max(step): wrong.append(f'{name}: a jump where the loop closes')
for f in out.iterdir():
    if f.name not in made and f.suffix in ('.webp', '.png'): f.unlink()      # pictures of an earlier try, in this folder only
(out / 'parts.json').write_text(json.dumps(doc, separators=(',', ':'))); c = json.loads((OLD / 'character.json').read_text('utf-8-sig')); c['parts'] = 'parts'; c['bodyVersion'] = cfg.get('bodyVersion', c['version'] + 1); (home / 'character.json').write_text(json.dumps(c, ensure_ascii=False, indent=1) + '\n', 'utf-8')
size = sum(f.stat().st_size for f in out.iterdir()); print('\n'.join(tell)); print(f'{len(doc["parts"])} pictures, {len(doc["motion"])} rows, {pixels / 1e6:.1f} million pixels, {size / 1e6:.2f} MB')
if len(doc['parts']) > 720: wrong.append('more than 720 pictures')
if pixels > 32e6: wrong.append('more than 32 million pixels')
if size > 18e6: wrong.append('more than 18 MB')
for r in ('hang', 'idle', 'sway', 'climb', 'aim', 'greeting', 'cheer', 'worried', 'music', 'work', 'eat', 'nap', 'drag', 'air', 'walk', 'land', 'pose-cheer', 'pose-offer', 'pose-reach', 'pose-punch', 'pose-wind', 'pose-crouch', 'pose-sneak'):
    if r not in doc['motion']: wrong.append(f'row {r} is missing')
sys.path.insert(0, str(where.APP)); sys.dont_write_bytecode = True; import real; p = real.Parts(out); print('the app reads it: living', p.living, 'rows', len(p.motion)); print('NOTHING WRONG' if not wrong else 'WRONG:\n  ' + '\n  '.join(wrong[:40]))
