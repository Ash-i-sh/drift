"""Pinned clipboard items survive a restart, in a file only this user can open. The clipboard is a stand-in."""
import os,sys;os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,'app')
import native;native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False);native.keypress=lambda:[]
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
from drift import *
import tempfile,clips,report
from PySide6.QtTest import QTest
from PySide6.QtGui import QImage,QColor
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None
class Board(QObject):
    dataChanged=Signal()
    def __init__(self):super().__init__();self.words,self.picture,self.seq='',QImage(),0
    def text(self):return self.words
    def image(self):return QImage(self.picture)
    def setText(self,text):self.copy(text)
    def setImage(self,image):self.copy('',image)
    def copy(self,text='',image=QImage()):self.words,self.picture=text,image;self.seq+=1;self.dataChanged.emit()
app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.TemporaryDirectory();spot=Path(d.name);file=spot/'pins.dat'
board=Board();app.clipboard=lambda:board
clips.QApplication=type('Stand',(),{'clipboard':staticmethod(lambda:board)})
native.clip_seq=lambda:board.seq;native.has_format=lambda name:False;native.clip_marker=lambda name:None;native.clip_source=lambda:'SnippingTool.exe'
noted=[];report.caught=lambda ex,where='',trace=True:noted.append(where)
(spot/'c.json').write_text(json.dumps(dict(character='None',pet=False,season='Off',clipboard=True,claude=False,themeSync=False,updates='Off',motion=False,media=False,sensors=False,hotkey=False,downloads=False)))
def start():
    h=Hub(app,spot/'c.json');QTest.qWait(200);until(lambda:h.pins.ready);return h
def stop(h):
    h.cleanup();[a.hide() for a in h.windows.values()];board.dataChanged.disconnect(h.clip)
def until(done,seconds=6):
    """Saving happens in the background within about a second."""
    for _ in range(seconds*20):
        if done():break
        QTest.qWait(50)
    return done()
def rows(h):return [(r[0],r[2]) for r in h.clips]
red=QImage(40,30,QImage.Format_RGB32);red.fill(QColor(230,40,40))

h=start();board.copy('keep this address');QTest.qWait(60);board.copy('passing text');QTest.qWait(60);board.copy(image=red);QTest.qWait(60)
i=h.current()
for want in ('keep this address','Screenshot'):
    j=next(n for n,r in enumerate(h.clips) if r[0].startswith(want));i.showpanel('Clipboard');i.activate(f'row:pin:Clipboard:{j}')
check('two items are pinned',sum(r[2] for r in h.clips)==2,rows(h))
check('they are saved without waiting for the exit',until(file.exists))
check('the file does not show the text',not WIN or b'keep this address' not in file.read_bytes())
stop(h);h=start()
check('both are back after a restart',[r[2] for r in h.clips]==[True,True] and any(r[0]=='keep this address' for r in h.clips),rows(h))
check('what was not pinned is gone',not any(r[0]=='passing text' for r in h.clips))
pic=next((r for r in h.clips if clips.picture(r)),None)
check('the picture is whole',pic is not None and pic[3].image().size()==red.size() and pic[3].image().pixelColor(5,5).red()>200 and pic[0].startswith('Screenshot') and not pic[3].thumb.isNull())
board.copy(image=red);QTest.qWait(60);check('copying the same picture does not double it',len(h.clips)==2 and h.clips[0][2],rows(h))

# Pinned a moment before quitting.
board.copy('last second');QTest.qWait(60);next(r for r in h.clips if r[0]=='last second')[2]=True;stop(h);h=start()
check('a pin right before quitting is kept',any(r[0]=='last second' for r in h.clips),rows(h))

# Taking pins away again.
for r in h.clips:
    if r[0]=='last second':r[2]=False
stop(h);h=start();check('an unpinned item does not come back',not any(r[0]=='last second' for r in h.clips) and len(h.clips)==2,rows(h))
i=h.current();i.showpanel('Clipboard');i.activate('Clear history');check('Clear history also clears the file',until(lambda:not file.exists()) and not h.clips)
board.copy('again');QTest.qWait(60);h.clips[0][2]=True;there=until(file.exists)
h.change('clipboard',False);check('switching the history off removes the file',there and until(lambda:not file.exists()),there)
stop(h);file.write_bytes(b'left over');h=start();check('and a leftover file while it is off',until(lambda:not file.exists()) and not h.clips)

# Damage and size limits cost one item at most.
h.change('clipboard',True);board.copy('good one');QTest.qWait(60);board.copy(image=red);QTest.qWait(60)
for r in h.clips:r[2]=True
stop(h);stored=json.loads(clips.bridge.unseal(file))
for r in stored:
    if 'png' in r:r['png']='AAAA'
clips.bridge.seal(json.dumps(stored),file);h=start()
check('one damaged picture leaves the others alone',[r[0] for r in h.clips]==['good one'],rows(h))
check('and a copy of the file is kept',len(list(spot.glob('pins.unreadable*')))==1)
h.pins.ROOM=200;told=[];h.pins.full=told.append
big=QImage(90,90,QImage.Format_RGB32)
for x in range(90):
    for y in range(90):big.setPixelColor(x,y,QColor((x*37+y*91)%256,(x*x+y)%256,(x*y*7)%256))
board.copy(image=red);QTest.qWait(60);board.copy(image=big);QTest.qWait(60)
for r in h.clips:r[2]=True
h.pins.save(h.clips);h.pins.save(h.clips);size=next(r[3].png.size() for r in h.clips if '90 ×' in r[0])
check('a picture that is too large is announced once',size>200 and told==[1],(size,told))
stop(h);h=start();names=[r[0] for r in h.clips]
check('and does not push out the smaller ones',len(names)==2 and 'good one' in names,names)

# Another program holds the file while Drift starts.
if WIN:
    import ctypes
    k=ctypes.WinDLL('kernel32');k.CreateFileW.restype=ctypes.c_void_p;k.CloseHandle.argtypes=[ctypes.c_void_p]
    stop(h);whole=file.read_bytes();hold=k.CreateFileW(str(file),0x80000000,0,None,3,0,None)
    clips.Pins.WAITS=(0,.05);h=Hub(app,spot/'c.json');h.pins.again=700;QTest.qWait(1600);h.pins.save(h.clips);QTest.qWait(200);k.CloseHandle(hold)
    check('a locked file is left alone',file.exists() and file.read_bytes()==whole)
    until(lambda:h.pins.ready);check('and read once it is free',len(h.clips)==2,rows(h))
    stop(h);hold=k.CreateFileW(str(file),0x80000000,0,None,3,0,None);h=Hub(app,spot/'c.json');h.pins.again=700;QTest.qWait(400)
    h.current().activate('Clear history');k.CloseHandle(hold);until(lambda:h.pins.ready)
    check('a history cleared in the meantime stays cleared',not h.clips and until(lambda:not file.exists()),rows(h))
    board.copy('one more');QTest.qWait(60);h.clips[0][2]=True;until(file.exists)
i=h.current();i.showpanel('Clipboard');i.activate('Clear history');check('Clear history also removes the kept copy',until(lambda:not list(spot.glob('pins*'))),[a.name for a in spot.glob('pins*')])
h.change('clipboard',False)

# A file that cannot be opened is put aside, not overwritten.
h.change('clipboard',True);stop(h);file.write_bytes(b'not ours');n=len(noted);h=start()
check('an unreadable file does not stop Drift',h.clips==[] and len(noted)==n+1,noted)
board.copy('new');QTest.qWait(60);h.clips[0][2]=True;until(file.exists)
check('it is put aside',any(a.read_bytes()==b'not ours' for a in spot.glob('pins*') if a!=file) and file.exists(),[a.name for a in spot.glob('pins*')])
stop(h);print('Pinned items are kept' if not bad else f'{len(bad)} failed',flush=True);os._exit(bool(bad))
