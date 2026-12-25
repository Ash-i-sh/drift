"""Sizes of each loop as PNG and WebP at 400 and 200 px tall, one picture per frame and as one atlas per loop."""
import os, sys, time
os.environ['QT_QPA_PLATFORM'] = 'offscreen'; os.environ['QT_QPA_FONTDIR'] = 'C:/Windows/Fonts'
from PySide6.QtGui import QImage, QImageReader, QPainter, QGuiApplication
from PySide6.QtCore import Qt, QBuffer, QByteArray, QRect
app = QGuiApplication([])
def size(im, fmt, q=-1):
    a = QByteArray(); b = QBuffer(a); b.open(QBuffer.WriteOnly); assert im.save(b, fmt, q); return a.size(), a
def tight(ims):  # the box all frames share, as an app would crop them
    r = None
    for im in ims:
        a = im.convertToFormat(QImage.Format_Alpha8); w, h = a.width(), a.height(); rows = [bytes(a.constScanLine(y))[:w] for y in range(h)]
        ys = [y for y, v in enumerate(rows) if any(v)]; xs = [x for x in range(w) if any(v[x] for v in rows)]
        q = QRect(xs[0], ys[0], xs[-1] - xs[0] + 1, ys[-1] - ys[0] + 1); r = q if r is None else r.united(q)
    return r
tot = {}
for c in ('hang', 'climb'):
    d = 'frames_' + c; full = [QImage(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith('.png')]; n = len(full); print(c, n, 'frames,', full[0].width(), 'x', full[0].height(), 'shared box', tight(full).getRect())
    for h in (400, 200):
        ims = full if h == 400 else [i.scaledToHeight(h, Qt.SmoothTransformation) for i in full]; w = ims[0].width()
        cols = 6; at = QImage(w * cols, h * -(-n // cols), QImage.Format_ARGB32); at.fill(0); p = QPainter(at); [p.drawImage(i % cols * w, i // cols * h, im) for i, im in enumerate(ims)]; p.end()
        row = {'png': sum(size(i, 'PNG')[0] for i in ims), 'webp q80': sum(size(i, 'WEBP', 80)[0] for i in ims), 'webp q90': sum(size(i, 'WEBP', 90)[0] for i in ims), 'webp lossless': sum(size(i, 'WEBP', 100)[0] for i in ims), 'atlas webp q80': size(at, 'WEBP', 80)[0]}
        blobs = [size(i, 'WEBP', 80)[1] for i in ims]; t = time.time(); [QImage.fromData(b, 'WEBP') for b in blobs]; dec = (time.time() - t) / n * 1000
        print(' ', h, 'px:', ', '.join(f'{k} {v / 1024:.0f} KB' for k, v in row.items()), '| decode %.1f ms a frame, %.1f MB in memory' % (dec, n * w * h * 4 / 1048576))
        for k, v in row.items(): tot.setdefault((h, k), []).append(v / n)
print('12 loops of 32 frames, average of the two:')
for (h, k), v in tot.items(): print(f'  {h} px {k}: {sum(v) / len(v) * 32 * 12 / 1048576:.2f} MB')
