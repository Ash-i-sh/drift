"""Pictures side by side, enlarged and at the size they have on the desktop.
    python sheet.py OUT.png COLUMNS ZOOM SCALE FOLDER [name part ...]      ZOOM 1 = as rendered; SCALE = the scale in character.json, for the small copies (0 = none)"""
import os, sys
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen'); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import where; where.fonts()
from PySide6.QtGui import QImage, QPainter, QColor, QFont, QGuiApplication
from PySide6.QtCore import Qt, QRectF
app = QGuiApplication([]); out, cols, zoom, scale, folder, *want = sys.argv[1:]; cols = int(cols); zoom = float(zoom); scale = float(scale); ppu = float(os.environ.get('PPU', 10))
names = sorted(f for f in os.listdir(folder) if f.endswith('.png') and (not want or any(w in f for w in want))); ims = [QImage(os.path.join(folder, f)) for f in names]; w, h = max(i.width() for i in ims) * zoom, max(i.height() for i in ims) * zoom; small = scale / ppu; strip = max(i.height() for i in ims) * small if scale else 0
rows = -(-len(ims) // cols); s = QImage(round(cols * w), round(rows * (h + 14 + strip)), QImage.Format_RGB32); s.fill(QColor('#5a88b8')); p = QPainter(s); p.setRenderHint(QPainter.SmoothPixmapTransform); p.setFont(QFont('Segoe UI', 8)); p.setPen(QColor('white'))
for n, (f, i) in enumerate(zip(names, ims)):
    x, y = n % cols * w, n // cols * (h + 14 + strip); p.drawImage(QRectF(x, y, i.width() * zoom, i.height() * zoom), i.scaled(round(i.width() * zoom), round(i.height() * zoom), Qt.KeepAspectRatio, Qt.SmoothTransformation) if zoom < 1 else i); p.drawText(QRectF(x + 3, y + h + strip, w, 13), Qt.AlignLeft, f[:-4])
    if scale:
        j = i.scaled(max(1, round(i.width() * small)), max(1, round(i.height() * small)), Qt.KeepAspectRatio, Qt.SmoothTransformation); half = w / 2
        for k, c in enumerate(('#f3f4f7', '#14161c')): p.fillRect(QRectF(x + k * half, y + h, half - 1, strip), QColor(c)); p.drawImage(round(x + k * half + (half - j.width()) / 2), round(y + h), j)
p.end(); s.save(out); print(out, s.width(), s.height())
