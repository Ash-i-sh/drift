"""Zoomed frames side by side, and how much each frame differs from the one before (a pop shows as a spike)."""
import os, sys
os.environ['QT_QPA_PLATFORM'] = 'offscreen'; os.environ['QT_QPA_FONTDIR'] = 'C:/Windows/Fonts'
from PySide6.QtGui import QImage, QPainter, QColor, QGuiApplication
from PySide6.QtCore import Qt
app = QGuiApplication([])
def flat(im):
    o = QImage(im.size(), QImage.Format_RGB32); o.fill(QColor('#4a7fb5')); p = QPainter(o); p.drawImage(0, 0, im); p.end(); return o
for d in sys.argv[2].split(','):
    fs = sorted(f for f in os.listdir(d) if f.endswith('.png')); ims = [flat(QImage(os.path.join(d, f))) for f in fs]; b = [bytes(i.constBits()) for i in ims]
    diff = [sum(abs(x - y) for x, y in zip(b[i][1::16], b[i - 1][1::16])) / (len(b[i]) / 16) for i in range(len(b))]
    print(d, 'loop seam %.2f' % diff[0], 'others', ' '.join('%.1f' % v for v in diff[1:]))
pick = sys.argv[3].split(','); s = QImage(680 * len(pick), 800, QImage.Format_RGB32); s.fill(QColor('#4a7fb5')); p = QPainter(s); p.setRenderHint(QPainter.SmoothPixmapTransform)
for i, f in enumerate(pick): p.drawImage(680 * i, 0, QImage(f).scaled(680, 800, Qt.KeepAspectRatio, Qt.SmoothTransformation))
p.end(); s.save(sys.argv[1])
