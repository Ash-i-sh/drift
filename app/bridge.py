"""Small doors into Windows and macOS for the everyday tools: keep awake, hide from recordings, device
batteries, reading text in a picture, PDF pages and iPhone photos. Nothing here needs an extra library.

Every function is safe to call from a worker thread unless it says otherwise."""
from core import *
import ctypes as c,subprocess,re,uuid

class Missing(Exception):
    """This computer lacks something. The text is shown to the user."""

if WIN:
    from ctypes import wintypes as w
    P=c.c_void_p
    class GUID(c.Structure):
        _fields_=[('a',c.c_uint32),('b',c.c_uint16),('c',c.c_uint16),('d',c.c_ubyte*8)]
        def __init__(self,text=''):super().__init__();text and c.memmove(c.byref(self),uuid.UUID(text).bytes_le,16)
    class Key(c.Structure):
        _fields_=[('set',GUID),('id',c.c_uint32)]
    class Com:
        """One COM or WinRT object. Methods are called by their place in the interface, and it frees itself."""
        def __init__(self,p):self.p=p.value if isinstance(p,P) else p
        def call(self,n,*args,types=None):
            table=c.cast(c.cast(self.p,c.POINTER(P))[0],c.POINTER(P))
            kinds=types or [P if isinstance(a,(Com,P)) or a is None else c.c_wchar_p if isinstance(a,str) else c.c_int if isinstance(a,int) else type(a) for a in args]
            fn=c.WINFUNCTYPE(c.c_long,P,*kinds)(table[n])
            code=fn(self.p,*[a.p if isinstance(a,Com) else a for a in args])
            if code<0:raise OSError(f'Windows error {code&0xffffffff:#010x}')
            return code
        def get(self,n,*args,kind=P,types=None):
            """Call a method whose last argument receives the result."""
            out=kind();self.call(n,*args,c.byref(out),types=types and [*types,P]) if types else self.call(n,*args,c.cast(c.byref(out),P))
            return (Com(out) if out.value else None) if kind is P else out.value if hasattr(out,'value') else out
        def ask(self,iid):return self.get(0,c.cast(c.pointer(GUID(iid)),P))
        def __del__(self):
            if self.p:
                try:c.WINFUNCTYPE(c.c_ulong,P)(c.cast(c.cast(self.p,c.POINTER(P))[0],c.POINTER(P))[2])(self.p)
                except Exception:pass
                self.p=None
    def hstring(text):
        h=P();rt=c.windll.combase;rt.WindowsCreateString(c.c_wchar_p(text),len(text),c.byref(h));return h
    def words_of(h):
        rt=c.windll.combase;rt.WindowsGetStringRawBuffer.restype=P;n=c.c_uint32();p=rt.WindowsGetStringRawBuffer(h,c.byref(n))
        text=c.wstring_at(p,n.value) if p else '';rt.WindowsDeleteString(h);return text
    def factory(name,iid):
        """The entry point of a WinRT class."""
        rt=c.windll.combase;rt.RoInitialize(1);h=hstring(name);out=P()
        code=rt.RoGetActivationFactory(h,c.byref(GUID(iid)),c.byref(out));rt.WindowsDeleteString(h)
        if code<0:raise OSError(f'{name}: {code&0xffffffff:#010x}')
        return Com(out)
    def text_from(obj,n):
        h=P();obj.call(n,c.cast(c.byref(h),P));return words_of(h)
    def wait(op,result=8,limit=40):
        """Wait for an async operation and return what it produced. Actions pass result=None."""
        info=op.ask('00000036-0000-0000-c000-000000000046');end=time.time()+limit
        while True:
            state=info.get(7,kind=c.c_int)
            if state:break
            if time.time()>end:info.call(9);raise TimeoutError()
            time.sleep(.004)
        if state!=1:raise OSError(f'Windows error {info.get(8,kind=c.c_int)&0xffffffff:#010x}')
        return None if result is None else op.get(result)

    # ---- keep awake, hiding from recordings
    def awake(on):
        """Keep the computer and the screen on. Windows ties this to the calling thread, so call it from the main one."""
        return bool(c.windll.kernel32.SetThreadExecutionState(0x80000003 if on else 0x80000000))
    def veil(window,on):
        """Leave a window out of screen sharing, recordings and screenshots. It stays visible on this screen."""
        return bool(c.windll.user32.SetWindowDisplayAffinity(w.HWND(int(window.winId())),0x11 if on else 0))
    def recorded():
        """True while another program captures the screen, from the same record Windows Settings shows."""
        import winreg as r
        root=r'Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore'
        def active(path):
            try:key=r.OpenKey(r.HKEY_CURRENT_USER,path)
            except OSError:return False
            with key:
                for j in range(r.QueryInfoKey(key)[0]):
                    name=r.EnumKey(key,j)
                    if name=='NonPackaged':
                        if active(path+'\\NonPackaged'):return True
                        continue
                    if re.search(r'(^|#)(drift|pythonw?)\.exe$',name,re.I):continue
                    try:
                        with r.OpenKey(key,name) as app:
                            if r.QueryValueEx(app,'LastUsedTimeStart')[0] and r.QueryValueEx(app,'LastUsedTimeStop')[0]==0:return True
                    except OSError:continue
            return False
        return active(root+r'\graphicsCaptureProgrammatic') or active(root+r'\graphicsCaptureWithoutBorder')

    # ---- batteries of Bluetooth devices
    def keyof(text,n):
        k=Key();k.set=GUID(text);k.id=n;return k
    NAME=keyof('a45c254e-df1c-4efd-8020-67d146a850e0',14);LEVEL=keyof('104ea319-6ee2-4701-bd47-8ddbf425bbe5',2)
    LINKED=keyof('83da6326-97a6-4088-9453-a1923f573b29',15);BOX=keyof('8c7ed206-3f8a-4827-b3ab-ae9e1faefc6c',2);CLASS=keyof('a45c254e-df1c-4efd-8020-67d146a850e0',9)
    def gear():
        """Paired Bluetooth devices that are connected: name, battery level or None, and kind."""
        cm=c.windll.cfgmgr32;found={}
        def prop(node,key):
            kind=c.c_uint32();size=c.c_uint32(512);data=c.create_string_buffer(512)
            if cm.CM_Get_DevNode_PropertyW(node,c.byref(key),c.byref(kind),data,c.byref(size),0):return None
            raw=data.raw[:size.value]
            return raw.decode('utf-16le').rstrip('\0') if kind.value==0x12 else str(uuid.UUID(bytes_le=raw)) if kind.value==0x0d else raw[0] if raw else None
        for source in ('BTHENUM','BTHLE','BTHLEDEVICE','BTHHFENUM'):
            size=c.c_ulong()
            if cm.CM_Get_Device_ID_List_SizeW(c.byref(size),source,0x101) or size.value<2:continue
            data=(c.c_wchar*size.value)()
            if cm.CM_Get_Device_ID_ListW(source,data,size,0x101):continue
            for name in c.wstring_at(data,size.value).split('\0'):
                node=c.c_uint32()
                if not name or cm.CM_Locate_DevNodeW(c.byref(node),name,0):continue
                box=prop(node,BOX)
                if not box:continue
                row=found.setdefault(box,dict(name='',level=None,on=False,kind='Devices'))
                level=prop(node,LEVEL)
                if level is not None and level<=100:row['level']=level
                if prop(node,LINKED):row['on']=True
                if re.match(r'BTH(ENUM|LE)\\DEV_',name,re.I):row['name']=prop(node,NAME) or row['name']
                kind=(prop(node,CLASS) or '').lower()
                if kind in ('media','audioendpoint'):row['kind']='Music'
                elif kind=='mouse':row['kind']='Mouse'
                elif kind=='keyboard':row['kind']='Keyboard'
        return sorted((dict(name=a['name'],level=a['level'],kind=guess(a['name'],a['kind'])) for a in found.values() if a['on'] and a['name']),key=lambda a:a['name'].lower())

    # ---- text in a picture
    def read_text(image):
        """The text in a QImage, line by line, with the recogniser that is part of Windows."""
        from PySide6.QtGui import QImage
        image=image.convertToFormat(QImage.Format_ARGB32_Premultiplied);W,H=image.width(),image.height()
        engine=factory('Windows.Media.Ocr.OcrEngine','5bffa85a-3384-3540-9940-699120d428a8').get(10)
        if not engine:raise Missing('Windows has no text recognition for your languages. Add one under Time & language.')
        buffer=factory('Windows.Storage.Streams.Buffer','71af914d-c10f-484b-bc50-14bc623b3a27').get(6,c.c_uint32(W*H*4))
        place=P();buffer.ask('905a0fef-bc53-11df-8c49-001e4fc686da').call(3,c.cast(c.byref(place),P))
        for y in range(H):c.memmove(place.value+y*W*4,bytes(image.constScanLine(y)[:W*4]),W*4)
        buffer.call(8,c.c_uint32(W*H*4))
        bitmap=factory('Windows.Graphics.Imaging.SoftwareBitmap','df0385db-672f-4a9d-806e-c2442f343e86').get(9,buffer,87,W,H)
        lines=wait(engine.get(6,bitmap)).get(6)
        return '\n'.join(text_from(lines.get(6,c.c_uint32(j)),7) for j in range(lines.get(7,kind=c.c_uint32)))

    # ---- PDF pages and photos that Qt cannot read
    def stream(path,write=False):
        out=P();code=c.windll.shcore.CreateRandomAccessStreamOnFile(c.c_wchar_p(str(path)),1 if write else 0,c.byref(GUID('905a0fe1-bc53-11df-8c49-001e4fc686da')),c.byref(out))
        if code<0:raise OSError(f'{Path(path).name}: {code&0xffffffff:#010x}')
        return Com(out)
    def pdf_pages(path,folder,width=1600,limit=200):
        """Draw each page into a PNG in this folder. Returns the files and the page sizes in points."""
        doc=wait(factory('Windows.Data.Pdf.PdfDocument','433a0b5f-c007-4788-90f2-08143d922599').get(8,stream(path)));out=[]
        class Size(c.Structure):_fields_=[('w',c.c_float),('h',c.c_float)]
        rt=c.windll.combase
        for j in range(min(limit,doc.get(7,kind=c.c_uint32))):
            page=doc.get(6,c.c_uint32(j));size=page.get(10,kind=Size)
            name=hstring('Windows.Data.Pdf.PdfPageRenderOptions');p=P();rt.RoActivateInstance(name,c.byref(p));rt.WindowsDeleteString(name)
            options=Com(p).ask('3c98056f-b7cf-4c29-9a04-52d90267f425');options.call(9,c.c_uint32(width))
            to=Path(folder)/f'{j:04}.png';to.touch();sink=stream(to,True);wait(page.get(7,sink,options),None);del sink
            # The size comes in 1/96 inch.
            out.append((to,(size.w*.75,size.h*.75)))
        return out
    def odd_photo(path):
        """Read a photo with the picture codecs of Windows, such as HEIC from an iPhone. Returns a QImage."""
        from PySide6.QtGui import QImage
        c.windll.ole32.CoInitializeEx(None,0);p=P()
        code=c.windll.ole32.CoCreateInstance(c.byref(GUID('cacaf262-9370-4615-a13b-9f5539da4c0a')),None,1,c.byref(GUID('ec5ec8a9-c395-4314-9c77-54d7a935ff70')),c.byref(p))
        if code<0:raise OSError()
        wic=Com(p)
        try:
            source=wic.get(3,str(path),None,c.c_uint32(0x80000000),c.c_int(0),types=[c.c_wchar_p,P,c.c_uint32,c.c_int]);frame=source.get(13,c.c_uint32(0))
            turned=1
            try:
                # Phones store the rotation as a note next to the picture.
                class Variant(c.Structure):_fields_=[('kind',c.c_ushort),('pad',c.c_ushort*3),('value',c.c_ushort),('rest',c.c_ubyte*14)]
                note=frame.get(8);v=Variant();note.call(5,'/app1/ifd/{ushort=274}' if str(path).lower().endswith(('.jpg','.jpeg')) else '/ifd/{ushort=274}',c.cast(c.byref(v),P));turned=v.value if v.kind==18 else 1
            except (OSError,AttributeError):pass
            plain=wic.get(10);form=GUID('6fddc324-4e03-4bfe-b185-3d77768dc90f')
            plain.call(8,frame,c.byref(form),0,None,c.c_double(0),0,types=[P,P,c.c_int,P,c.c_double,c.c_int])
            W,H=c.c_uint32(),c.c_uint32();plain.call(3,c.byref(W),c.byref(H),types=[P,P]);W,H=W.value,H.value
            image=QImage(W,H,QImage.Format_ARGB32);data=c.create_string_buffer(W*H*4)
            plain.call(7,None,c.c_uint32(W*4),c.c_uint32(W*H*4),c.cast(data,P))
            image=QImage(data.raw,W,H,W*4,QImage.Format_ARGB32).copy()
        except OSError as ex:
            if str(path).lower().endswith(('.heic','.heif','.hif')):raise Missing('Windows needs the free HEIF and HEVC add-ons from the Microsoft Store to open iPhone photos.') from ex
            raise
        from PySide6.QtGui import QTransform
        spin={3:180,6:90,8:270}.get(turned,0)
        return image.transformed(QTransform().rotate(spin)) if spin else image

    # ---- secrets: only this Windows user can open them again
    class Blob(c.Structure):
        _fields_=[('size',w.DWORD),('data',P)]
    def seal(text,path):
        raw=text.encode();buf=c.create_string_buffer(raw,len(raw));one=Blob(len(raw),c.cast(buf,P));two=Blob()
        if not raw:Path(path).unlink(missing_ok=True);return
        protection=c.WinDLL('crypt32',use_last_error=True).CryptProtectData
        if not protection(c.byref(one),'Drift',None,None,None,1,c.byref(two)):
            raise c.WinError(c.get_last_error())
        try:protected=c.string_at(two.data,two.size)
        finally:c.windll.kernel32.LocalFree(P(two.data))
        write_private(path,protected)
    def unseal(path):
        try:raw=Path(path).read_bytes()
        except OSError:return ''
        buf=c.create_string_buffer(raw,len(raw));one=Blob(len(raw),c.cast(buf,P));two=Blob()
        if not c.windll.crypt32.CryptUnprotectData(c.byref(one),None,None,None,None,1,c.byref(two)):return ''
        text=c.string_at(two.data,two.size).decode('utf8','replace');c.windll.kernel32.LocalFree(P(two.data));return text
else:
    helper=None
    def awake(on):
        """Runs the system's own caffeinate, which stops by itself when Drift quits."""
        global helper
        if helper:helper.terminate();helper=None
        if on:helper=subprocess.Popen(['/usr/bin/caffeinate','-di','-w',str(os.getpid())])
        return True
    def veil(window,on):
        import objc
        native=objc.objc_object(c_void_p=int(window.winId())).window()
        if native:native.setSharingType_(0 if on else 1)
        return bool(native)
    def recorded():return False
    def accessories(text):
        """Rows of "pmset -g accps": name, level and kind."""
        rows=[]
        for name,level in re.findall(r'^\s*-(.+?)\s+\(id=\d+\)\s+(\d+)%',text,re.M):
            if not name.startswith('InternalBattery'):rows.append(dict(name=name,level=int(level),kind=guess(name)))
        return rows
    def gear():return accessories(subprocess.check_output(['/usr/bin/pmset','-g','accps'],timeout=5,text=True))
    def read_text(image):
        """The text in a QImage, with Apple's Vision. It runs on this Mac."""
        import objc,Foundation,tempfile
        space={};objc.loadBundle('Vision',space,bundle_path='/System/Library/Frameworks/Vision.framework')
        with tempfile.TemporaryDirectory() as d:
            spot=str(Path(d)/'a.png');image.save(spot)
            request=space['VNRecognizeTextRequest'].alloc().init()
            handler=space['VNImageRequestHandler'].alloc().initWithURL_options_(Foundation.NSURL.fileURLWithPath_(spot),{})
            handler.performRequests_error_([request],None)
            return '\n'.join(str(a.topCandidates_(1)[0].string()) for a in request.results() or [])
    def pdf_pages(path,folder,width=1600,limit=200):
        import Quartz as Q,Foundation
        doc=Q.CGPDFDocumentCreateWithURL(Foundation.NSURL.fileURLWithPath_(str(path)));out=[]
        if not doc:raise OSError('Could not open the PDF')
        for j in range(min(limit,Q.CGPDFDocumentGetNumberOfPages(doc))):
            page=Q.CGPDFDocumentGetPage(doc,j+1);box=Q.CGPDFPageGetBoxRect(page,Q.kCGPDFCropBox);k=width/box.size.width;W,H=width,round(box.size.height*k)
            space=Q.CGBitmapContextCreate(None,W,H,8,0,Q.CGColorSpaceCreateDeviceRGB(),Q.kCGImageAlphaPremultipliedLast)
            Q.CGContextSetRGBFillColor(space,1,1,1,1);Q.CGContextFillRect(space,Q.CGRectMake(0,0,W,H));Q.CGContextScaleCTM(space,k,k);Q.CGContextTranslateCTM(space,-box.origin.x,-box.origin.y);Q.CGContextDrawPDFPage(space,page)
            to=Path(folder)/f'{j:04}.png';sink=Q.CGImageDestinationCreateWithURL(Foundation.NSURL.fileURLWithPath_(str(to)),'public.png',1,None)
            Q.CGImageDestinationAddImage(sink,Q.CGBitmapContextCreateImage(space),None);Q.CGImageDestinationFinalize(sink);out.append((to,(box.size.width,box.size.height)))
        return out
    def odd_photo(path):
        """sips is part of macOS and reads HEIC."""
        from PySide6.QtGui import QImage
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            to=Path(d)/'a.png';subprocess.run(['/usr/bin/sips','-s','format','png',str(path),'--out',str(to)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=60);return QImage(str(to)).copy()
    def seal(text,path):
        """A file that only this user can read."""
        path=Path(path)
        if not text:path.unlink(missing_ok=True);return
        write_private(path,text.encode('utf8'))
    def unseal(path):
        try:return Path(path).read_text()
        except OSError:return ''

def write_private(path,data):
    """Keep the previous file intact if the write fails."""
    import tempfile
    path=Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.drift-secret-',delete=False) as tmp:
        scratch=Path(tmp.name)
        try:tmp.write(data)
        except OSError:
            tmp.close()
            scratch.unlink(missing_ok=True)
            raise
    try:scratch.replace(path)
    finally:scratch.unlink(missing_ok=True)

def guess(name,kind='Devices'):
    """Which picture fits a device."""
    for k,words in (('Music','buds pods headphone headset headphones airdopes earphone wh- wf- soundcore beats jbl boat bose jabra speaker'),('Mouse','mouse mx master trackpad'),('Keyboard','keyboard keys k380'),('Play pad','controller gamepad dualsense')):
        if any(a in name.lower() for a in words.split()):return k
    return kind
