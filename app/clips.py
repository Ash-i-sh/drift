"""Pictures in the clipboard history. Each one stays in memory as a PNG, a tenth of its raw size, with a small preview for the row."""
import hashlib
from PySide6.QtCore import QBuffer,QByteArray,QIODevice,Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
SHOTS=('snip','screenclip','screenshot','sharex','greenshot','lightshot','flameshot')
class Picture:
    def __init__(self,image,key,source=''):
        self.key=key
        self.png=QByteArray();buf=QBuffer(self.png);buf.open(QIODevice.WriteOnly);image.save(buf,'PNG');buf.close()
        self.thumb=image.scaled(96,56,Qt.KeepAspectRatioByExpanding,Qt.SmoothTransformation)
        kind='Screenshot' if any(a in source.lower() for a in SHOTS) else 'Picture'
        self.label=f'{kind}  {image.width()} × {image.height()}'
    def image(self):return QImage.fromData(self.png,'PNG')
def take(image,source='',rows=()):
    """The picture to keep: the same one from the list when it is already there, a new one, or None for an empty or enormous image."""
    if image.isNull() or image.width()*image.height()>40_000_000:return None
    image=image.convertToFormat(QImage.Format_ARGB32);k=hashlib.blake2b(bytes(image.constBits()),digest_size=16).hexdigest()
    return next((r[3] for r in rows if picture(r) and r[3].key==k),None) or Picture(image,k,source)
def picture(row):return len(row)>3 and isinstance(row[3],Picture)
def key(row):return row[3].key if picture(row) else row[0]
def put(row):
    """Back onto the clipboard, as a picture or as text."""
    board=QApplication.clipboard()
    if picture(row):board.setImage(row[3].image())
    else:board.setText(row[0])
