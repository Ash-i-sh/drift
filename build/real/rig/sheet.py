"""Contact sheet: 8 evenly spaced frames on mid blue. python sheet.py <frames folder> <title> <out.png>"""
import os, sys
os.environ['QT_QPA_PLATFORM'] = 'offscreen'; os.environ['QT_QPA_FONTDIR'] = 'C:/Windows/Fonts'
from PySide6.QtGui import QImage, QPainter, QColor, QFont, QGuiApplication
from PySide6.QtCore import Qt, QRectF
app = QGuiApplication([]); d, title, out = sys.argv[1:4]; fs = sorted(f for f in os.listdir(d) if f.endswith('.png'))
pick = [fs[round(i * len(fs) / 8)] for i in range(8)]; ims = [QImage(os.path.join(d, f)) for f in pick]; w, h = ims[0].width(), ims[0].height()
s = QImage(4 * w, 2 * (h + 26) + 34, QImage.Format_RGB32); s.fill(QColor('#4a7fb5')); p = QPainter(s); p.setPen(QColor('white')); p.setFont(QFont('Segoe UI', 13, QFont.Bold))
p.drawText(QRectF(10, 4, 4 * w - 20, 28), Qt.AlignLeft, title); p.setFont(QFont('Segoe UI', 11))
for i, (f, im) in enumerate(zip(pick, ims)):
    x, y = i % 4 * w, 34 + i // 4 * (h + 26); p.drawImage(x, y, im); p.drawText(QRectF(x, y + h, w, 24), Qt.AlignCenter, 'frame ' + f[:-4]); p.setPen(QColor(255, 255, 255, 60)); p.drawRect(x, y, w, h + 26); p.setPen(QColor('white'))
p.end(); s.save(out); print(out, s.width(), s.height())
