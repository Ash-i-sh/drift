"""Pictures in the clipboard history. Each one stays in memory as a PNG, a tenth of its raw size, with a small preview for the row.
Pinned rows are also kept between runs."""
import base64,hashlib,json,shutil,threading,time
from pathlib import Path
import bridge,report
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
    @classmethod
    def stored(cls,png,key,label):
        """A picture from the file of pinned rows."""
        a=cls.__new__(cls);a.key,a.png,a.label=str(key),QByteArray(png),str(label);image=a.image()
        if image.isNull():raise ValueError('Damaged picture')
        a.thumb=image.scaled(96,56,Qt.KeepAspectRatioByExpanding,Qt.SmoothTransformation);return a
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
class Pins:
    """Pinned rows between runs, in a file only this user can open. Reading and writing happen in the background."""
    ROOM=60_000_000;WAITS=(0,.2,.6,1.5)
    def __init__(self,path,pool,full=lambda n:None):
        self.path=Path(path);self.pool=pool;self.lock=threading.Lock();self.ready=False;self.mark=None
        self.wanted=((),0);self.done=0;self.full=full;self.left=set();self.cleared=False
    def load(self):
        """The rows of the last run, or None while the file cannot be read. Runs on a worker thread."""
        for wait in self.WAITS:
            time.sleep(wait)
            try:
                # unseal answers a file in use and a damaged one the same way, so look at the file itself around it.
                self.path.read_bytes();text=bridge.unseal(self.path);self.path.read_bytes();break
            except FileNotFoundError:return []
            except OSError as ex:held=ex
        else:report.caught(held,'pinned clipboard items',False);return None
        rows=[];bad=None
        try:
            for a in json.loads(text):
                try:
                    pic=[Picture.stored(base64.b64decode(a['png']),a['key'],a['text'])] if 'png' in a else []
                    rows.append([str(a['text']),float(a['time']),True,*pic])
                except Exception as ex:bad=ex
        except Exception as ex:bad=ex
        if bad:
            # Keep a copy, because the next save writes only what could be read.
            report.caught(bad,'pinned clipboard items',False)
            try:shutil.copyfile(self.path,self.path.with_name(time.strftime('pins.unreadable-%Y%m%d-%H%M%S.dat')))
            except OSError as ex:report.caught(ex,'pinned clipboard items',False);return None
        return rows
    def forget(self):
        """The user cleared the history, so the copies of damaged files go as well, and rows not read yet stay away."""
        self.cleared=not self.ready
        for a in self.path.parent.glob('pins.unreadable*.dat'):
            try:a.unlink()
            except OSError:pass
    def merge(self,stored,rows):
        """Rows of the last run join the ones copied since the start."""
        if self.cleared:stored=[]
        self.ready=True;have={key(r) for r in stored}
        rows=stored+[r for r in rows if key(r) not in have];rows.sort(key=lambda r:not r[2]);return rows
    def save(self,rows):
        """Called often. Writes only when the pinned rows are different ones."""
        if not self.ready:return
        pinned=[tuple(r) for r in rows if r[2]];mark=tuple(key(r) for r in pinned)
        if mark==self.mark:return
        self.mark=mark;room=self.ROOM;keep=[];left=set()
        for r in pinned:
            size=r[3].png.size() if picture(r) else 0
            if size>room:left.add(key(r));continue
            room-=size;keep.append(r)
        if left-self.left:self.full(len(left-self.left))
        self.left=left;self.wanted=(keep,self.wanted[1]+1)
        try:self.pool.submit(self.write,*self.wanted)
        except RuntimeError:pass
    def write(self,pinned,turn):
        with self.lock:
            if turn<=self.done:return
            out=[]
            for r in pinned:
                row=dict(text=r[0],time=r[1])
                if picture(r):
                    row.update(key=r[3].key,png=base64.b64encode(bytes(r[3].png)).decode())
                out.append(row)
            try:bridge.seal(json.dumps(out) if out else '',self.path);self.done=turn
            except Exception as ex:report.caught(ex,'pinned clipboard items')
    def close(self,rows):
        """The last chance before Drift quits."""
        self.save(rows);self.write(*self.wanted)
