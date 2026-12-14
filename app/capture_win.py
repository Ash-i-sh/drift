"""Capture one user-selected top-level HWND into a temporary DIB."""
import os,ctypes as c
from ctypes import wintypes as w
from PySide6.QtGui import QImage
u=c.windll.user32
g=c.windll.gdi32
u.GetDC.restype=g.CreateCompatibleDC.restype=g.CreateDIBSection.restype=g.SelectObject.restype=w.HANDLE
class Window:
    def __init__(self,handle):
        self.hwnd=w.HWND(handle)
        self.pid=self.owner()
    def owner(self):
        pid=w.DWORD()
        u.GetWindowThreadProcessId(self.hwnd,c.byref(pid))
        return pid.value
    def description(self):
        buf=c.create_unicode_buffer(1024)
        u.GetWindowTextW(self.hwnd,buf,1024)
        return buf.value
    def isValid(self):
        return bool(u.IsWindow(self.hwnd) and self.pid and self.pid==self.owner())
    def grab(self):
        if not self.isValid() or u.IsIconic(self.hwnd):return QImage()
        b=w.RECT()
        if not u.GetWindowRect(self.hwnd,c.byref(b)):return QImage()
        width,height=b.right-b.left,b.bottom-b.top
        if width<=0 or height<=0 or width*height>20000000:return QImage()
        info=(c.c_int32*11)(40,width,-height,0x00200001,0,width*height*4,0,0,0,0,0)
        bits=c.c_void_p()
        dc=w.HDC(g.CreateCompatibleDC(None))
        if not dc:return QImage()
        bitmap=w.HANDLE(g.CreateDIBSection(dc,c.byref(info),0,c.byref(bits),None,0))
        if not bitmap:
            g.DeleteDC(dc)
            return QImage()
        original=w.HANDLE(g.SelectObject(dc,bitmap))
        try:
            if not u.PrintWindow(self.hwnd,dc,2):return QImage()
            g.GdiFlush()
            pixels=(c.c_ubyte*(width*height*4)).from_address(bits.value)
            image=QImage(pixels,width,height,width*4,QImage.Format_RGB32)
            if width>1152 or height>864:
                from PySide6.QtCore import Qt
                return image.scaled(1152,864,Qt.KeepAspectRatio,Qt.FastTransformation)
            return image.copy()
        finally:
            g.SelectObject(dc,original)
            g.DeleteObject(bitmap)
            g.DeleteDC(dc)
def windows():
    out=[]
    @c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    def visit(handle,_):
        win=Window(handle)
        if win.pid!=os.getpid() and u.IsWindowVisible(win.hwnd) and win.description().strip():
            cloaked=w.DWORD()
            c.windll.dwmapi.DwmGetWindowAttribute(win.hwnd,14,c.byref(cloaked),4)
            if not cloaked.value:out.append(win)
        return True
    u.EnumWindows(visit,0)
    return out

from PySide6.QtCore import QObject,Signal,Slot,Qt
import threading
class Capture(QObject):
    received=Signal(object)
    def __init__(self,parent,window):
        super().__init__(parent)
        self.target=window
        self.live=parent
        self.thread=None
        self.active=False
        self.ready=threading.Event()
        self.received.connect(self.present,Qt.QueuedConnection)
    def window(self):return self.target
    def start(self):
        self.active=True
        self.thread=threading.Thread(target=self.worker,daemon=True)
        self.thread.start()
    def worker(self):
        while self.thread is threading.current_thread():
            if self.ready.wait(.25):
                self.ready.clear()
                if not self.active:break
                image=self.target.grab()
                if self.thread is threading.current_thread():
                    try:self.received.emit(image)
                    except RuntimeError:break
    @Slot(object)
    def present(self,image):
        if self.live.cap==self and self.active:
            self.live.frame=image
            self.live.status='Restore the window or try another player' if image.isNull() else ''
    def stop(self):
        self.active=False
        self.thread=None
        self.ready.set()
