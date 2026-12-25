"""Windows people work in: settings and questions. The notch is above everything and never becomes the active window, so without help they open behind it.
Drift lives by the clock, not in the taskbar. Windows gives a taskbar button to every window that belongs to no other one, so here they all belong to a hidden one."""
import sys
from PySide6.QtCore import Qt,QTimer,QRect,QSize
from PySide6.QtGui import QCursor,QGuiApplication
from PySide6.QtWidgets import QWidget
WIN=sys.platform=='win32'
hidden=None;holder=None
def host():
    """The hidden window the others belong to. It is never shown."""
    global hidden
    if hidden is None:hidden=QWidget(None,Qt.Tool|Qt.FramelessWindowHint);hidden.resize(1,1);hidden.winId()
    return hidden
def here():
    """The display the pointer is on."""
    return QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
def tray_only(window):
    """No button in the taskbar. Without one a minimised window would be lost, so that goes too."""
    if not WIN:return window
    for flag in (Qt.CustomizeWindowHint,Qt.WindowTitleHint,Qt.WindowSystemMenuHint,Qt.WindowCloseButtonHint):window.setWindowFlag(flag)
    window.setWindowFlag(Qt.WindowMinimizeButtonHint,False)
    # A window opens over the one it belongs to. That one is never shown, so only its handle really moves.
    held=host().windowHandle();held.setScreen(here());held.setGeometry(QRect(here().availableGeometry().center(),QSize(1,1)))
    window.setScreen(here());window.winId();window.windowHandle().setTransientParent(held)
    return window
def forward(window):
    """On top of the other windows now, without staying there."""
    window.raise_();window.activateWindow()
    if WIN and QGuiApplication.platformName()=='windows':
        import ctypes
        from ctypes import wintypes
        place=ctypes.windll.user32.SetWindowPos;place.argtypes=[wintypes.HWND,wintypes.HWND]+[ctypes.c_int]*4+[ctypes.c_uint]
        # Windows may refuse to activate it. Above and back again always works and asks for nothing.
        for level in (-1,-2):place(int(window.winId()),level,0,0,0,0,0x13)
def front(window):
    """Above everything, and ready to type in."""
    window.setWindowFlag(Qt.WindowStaysOnTopHint);tray_only(window)
    def up():
        if window.isVisible():window.raise_();window.activateWindow()
    QTimer.singleShot(0,window,up);QTimer.singleShot(120,window,up)
    return window
def owner():
    """An invisible window that file choosers belong to. What belongs to a window at the front is at the front too."""
    global holder
    if holder is None:
        holder=QWidget(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint);holder.setWindowOpacity(0);holder.setAttribute(Qt.WA_ShowWithoutActivating);holder.resize(2,2)
    holder.move(here().availableGeometry().center());holder.show();holder.raise_()
    return holder
def done():
    if holder:holder.hide()
def pick(ask,*args):
    """Run one of Qt's file choosers in front."""
    try:return ask(owner(),*args)
    finally:done()
