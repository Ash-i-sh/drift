"""Frame-exact recordings of the real app. Time is virtual, so every frame is 1/60 s apart on any computer.

    from film import Film
    f=Film(size=(640,400),backdrop='website/assets/dusk.jpg')
    f.record('home.mp4');f.run(.5);f.open('Home');f.run(1.2);f.cut()"""
import sys;sys.path.insert(0,'app')
import time,datetime
class Clock:
    base=time.time();at=0.
real=time.time,time.perf_counter
from drift import *
import native
# The window in front, the volume and the clicks of this computer must not reach a recording or a test.
native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False)
native.volume=lambda delta:(42,False)
native.keypress=lambda:[]
import psutil
psutil.cpu_percent=lambda *a,**k:12.   # A busy computer makes characters act too hot.
from PySide6.QtSvg import QSvgRenderer
import tempfile,subprocess
from PySide6.QtGui import QFontDatabase,QImage
app=QApplication.instance() or QApplication([]);app.setQuitOnLastWindowClosed(False)
if sys.platform=='win32' and app.platformName()=='offscreen':
    fonts=Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'
    for name in ('segoeui.ttf','segoeuib.ttf','seguisb.ttf','consola.ttf'):
        file=fonts/name
        if file.is_file():
            QFontDatabase.addApplicationFont(str(file))
    ui_font=QFont('Segoe UI')
    if not all(QFontMetricsF(ui_font).inFont(letter) for letter in 'Aa09'):
        raise RuntimeError('Segoe UI glyphs are unavailable to the recording process')
    app.setFont(ui_font)
plain=Overlay.__init__
def hidden(self):
    plain(self);self.setAttribute(Qt.WA_DontShowOnScreen)
Overlay.__init__=hidden
class Now(datetime.datetime):
    @classmethod
    def now(cls,tz=None):return cls.fromtimestamp(Clock.base+Clock.at,tz)
def freeze(stamp=None):
    """Swap the clocks for virtual ones."""
    Clock.base=stamp or real[0]()
    time.time=lambda:Clock.base+Clock.at
    time.perf_counter=lambda:100+Clock.at
    time.monotonic=lambda:100+Clock.at
    datetime.datetime=Now
real_sleep=time.sleep
MORNING=datetime.datetime(2026,12,14,10,9,12).timestamp()
pointer=QSvgRenderer((Path(os.environ.get('DRIFT_TOOLS','toolchain'))/'icons/assets/fill/cursor-fill.svg').read_bytes().replace(b'currentColor',b'#ffffff'))
outline=QSvgRenderer((Path(os.environ.get('DRIFT_TOOLS','toolchain'))/'icons/assets/fill/cursor-fill.svg').read_bytes().replace(b'currentColor',b'#101014'))
def listed(panel):
    out=[];walk=lambda menu:[walk(a.menu()) if a.menu() else out.append(a.text()) for a in menu.actions() if a.text()];menu=panel.trick_menu();walk(menu);return out
def trick(panel,name):
    """An entry of the All tricks menu, played like a click on it."""
    found={}
    def walk(menu):
        for a in menu.actions():
            if a.menu():walk(a.menu())
            elif a.isEnabled():found[a.text()]=a
    menu=panel.trick_menu();walk(menu);found[name].trigger();return found

def finish(code=0):
    """Leave without tearing Qt down widget by widget, which can fail after hundreds of test stages."""
    import os;sys.stdout.flush();os._exit(int(code))
class Film:
    def __init__(self,size=(1180,300),zoom=2,stamp=MORNING,fps=60,backdrop=None,focus=None,**options):
        self.tmp=tempfile.TemporaryDirectory();(Path(self.tmp.name)/'c.json').write_text(json.dumps(dict(character='None',pet=False,season='Off')));self.h=h=Hub(app,Path(self.tmp.name)/'c.json')
        h.relay.listen(False);h.hotkey and h.hotkey.set(False)
        h.o.update(**{**dict(hover=False,claude=True,water=3,season='Off',character='None',pet=True,version=h.updater.version),**options});h.packs.refresh(True)
        for _ in range(30):app.processEvents();real_sleep(.05)
        h.pulse.stop();h.tray.hide();h.relay.items.clear()
        self.all=list(h.windows.values());self.i=i=self.all[0]
        for a in self.all[1:]:a.hide()
        freeze(stamp);self.fps=fps;self.size=size;self.zoom=zoom;self.frames=[];self.pipe=None;self.count=0
        self.focus=size[0]/2 if focus is None else focus
        self.at=[size[0]*.5,size[1]*.8];self.seen=0.;self.show=0.;self.dip=Spring(0,.004);self.held=''
        self.wall=None
        if backdrop:self.wall=self.cover(QImage(str(backdrop)),size[0]*zoom,size[1]*zoom)
        i.lively=i.changed=0;h.track={};h.vol=42;h.system=h.stats;i.refresh();i.frame.stop()
    @staticmethod
    def cover(im,w,h,y=.5):
        s=im.scaled(round(w),round(h),Qt.KeepAspectRatioByExpanding,Qt.SmoothTransformation)
        return s.copy((s.width()-round(w))//2,round((s.height()-round(h))*y),round(w),round(h)).convertToFormat(QImage.Format_RGB32)
    # recording
    def record(self,path,alpha=False,gop=None,crf=20):
        """Start writing frames. With alpha the picture is stacked above its matte, which every browser can play."""
        w,h=(round(v*self.zoom) for v in self.size);Path(path).parent.mkdir(parents=True,exist_ok=True);self.count=0;self.alpha=alpha
        if Path(path).suffix=='.webp':
            # Send the original opaque Qt frames directly to WebP. The alpha matte is only for the website.
            self.path=path
            self.pipe=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr0',
                '-s',f'{w}x{h}','-r',str(self.fps),'-i','-','-vf','scale=1272:-2:flags=lanczos,format=bgra',
                '-c:v','libwebp_anim','-lossless','1','-compression_level','4','-loop','0','-an',str(path)],stdin=subprocess.PIPE)
            return
        mix='[0:v]split[a][b];[a]format=gbrp[c];[b]alphaextract,format=gbrp[m];[c][m]vstack,' if alpha else '[0:v]'
        self.pipe=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgra' if alpha else 'bgr0','-s',f'{w}x{h}','-r',str(self.fps),'-i','-',
            '-filter_complex',mix+'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf',str(crf),'-g',str(gop or 60),
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart','-an',str(path)],stdin=subprocess.PIPE)
        self.path=path
    def cut(self):
        self.pipe.stdin.close()
        if self.pipe.wait():raise RuntimeError(f'Could not encode {self.path}')
        self.pipe=None;print(Path(self.path).name,f'{self.count/self.fps:.2f}s',Path(self.path).stat().st_size//1024,'KB',flush=True)
    @property
    def now(self):return round(self.count/self.fps,4)
    def step(self):
        Clock.at+=1/self.fps
        for i in self.all:
            i.last=time.perf_counter()-1/self.fps
            if i is self.i:self.point()
            self.h.relay.tick(time.time(),i.near);i.animate();i.frame.stop()
        self.dip.step(1/self.fps,'pop');self.show+=(self.seen-self.show)*.14
    def point(self):
        """Feed the drawn pointer to the notch, so hovers and presses are the real ones."""
        i=self.i
        if self.seen<.5:
            i.near=False
            if i.inside and not i.panel:i.inside=False;i.refresh()
            if i.hot:i.hot=''
            return
        x=self.at[0]-self.focus+i.w/2;pt=QPointF(x,self.at[1]);inside=0<=x<=i.w and 0<=self.at[1]<=i.ht
        if inside!=i.inside:i.inside=inside;i.refresh()
        r=i.sigrect() if i.sig else None;i.near=bool(r and i.sigOn and r.contains(pt))
        key=next((k for q,k in reversed(list(i.items)+(i.sigitems() if i.sig and i.sigOn else [])) if q.contains(pt)),'base')
        if key!=i.hot:i.hot=key;i.wake()
    def spot(self,key):
        """Centre of a control, in stage coordinates."""
        i=self.i;r=next(q for q,k in list(i.items)+(i.sigitems() if i.sig else []) if k==key or k.endswith(key))
        return r.center().x()-i.w/2+self.focus,r.center().y()
    def glide(self,to,seconds=.5,bow=10,keep=True):
        """Move the pointer like a hand does: ease in and out along a slight arc."""
        a=self.at[:];b=self.spot(to) if isinstance(to,str) else to;n=max(1,round(seconds*self.fps))
        for j in range(1,n+1):
            k=j/n;e=k*k*k*(10-15*k+6*k*k);self.at=[lerp(a[0],b[0],e),lerp(a[1],b[1],e)+bow*math.sin(math.pi*e)];self.run(1/self.fps,keep)
    def tap(self,key=None,act=None,keep=True):
        """Press and release. Runs the same action a real click does."""
        i=self.i;k=key or i.hot;full=next((a for q,a in list(i.items)+(i.sigitems() if i.sig else []) if a==k or a.endswith(k)),k)
        self.dip.to=1.;i.pressed=full;i.wake();self.run(.1,keep);i.pressed='';self.dip.to=0.
        act() if act else i.activate(full,self.at[0]-self.focus+i.w/2);i.leaveAt=0
    def open(self,v,i=None):i=i or self.i;i.showpanel(v);i.leaveAt=0
    def shot(self,back=None):
        """One frame, notch centred at the top."""
        i=self.i;W,H=self.size;z=self.zoom
        im=QImage(round(W*z),round(H*z),QImage.Format_RGB32 if self.wall else QImage.Format_ARGB32_Premultiplied)
        if self.wall is None:im.fill(QColor(back) if back else Qt.transparent)
        p=QPainter(im);p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.wall is not None:p.drawImage(0,0,self.wall)
        self.paint(p,z,i,self.focus);self.arrow(p,z);p.end();return im
    def paint(self,p,z,i,x):
        p.save();p.scale(z,z);keep,i.zoom=i.zoom,1;p.translate(x-i.w/2,0);i.shell(p);i.zoom=keep;p.restore()
    def arrow(self,p,z):
        if self.show<.02:return
        p.save();p.scale(z,z);p.setOpacity(min(1,self.show));p.translate(*self.at);k=1-.14*self.dip.v;p.scale(k,k)
        outline.render(p,QRectF(-5.6,-4.6,29,29));pointer.render(p,QRectF(-4,-3,26,26));p.restore()
    def run(self,seconds,keep=True,back=None):
        for _ in range(round(seconds*self.fps)):
            self.step();im=self.shot(back)
            if not keep:continue
            self.count+=1
            if self.pipe:self.pipe.stdin.write(bytes(im.constBits()))
            else:self.frames.append(im)
    def still(self,path,quality=-1):Path(path).parent.mkdir(parents=True,exist_ok=True);self.shot().save(str(path),quality=quality)
    def strip(self,path,every=4,cols=4,back='#5d7590'):
        pick=self.frames[::every];w,h=self.size;rows=math.ceil(len(pick)/cols)
        sheet=QImage(cols*w,rows*h,QImage.Format_RGB32);sheet.fill(QColor(back));p=QPainter(sheet);p.setRenderHint(QPainter.SmoothPixmapTransform)
        for j,im in enumerate(pick):
            p.drawImage(QRectF(j%cols*w,j//cols*h,w-6,h-6),im,QRectF(0,0,(w-6)*self.zoom,(h-6)*self.zoom))
            p.setPen(QColor('white'));p.drawText(j%cols*w+8,j//cols*h+h-14,f'{j*every/self.fps*1000:.0f} ms')
        p.end();Path(path).parent.mkdir(parents=True,exist_ok=True);sheet.save(str(path))
    def close(self):self.h.cleanup();self.tmp.cleanup()
