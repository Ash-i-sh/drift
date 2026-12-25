"""On-demand local video mirrors. Never capture audio or retain frames after closing."""
import os,secrets,time
from PySide6.QtCore import QObject,QTimer,Qt,QRectF
from PySide6.QtGui import QImage,QImageReader
from PySide6.QtWidgets import QMenu,QMessageBox,QApplication

class Live(QObject):
    def __init__(self,hub):
        super().__init__(hub)
        self.h=hub
        self.source=''
        self.playing=None
        self.portrait=False
        self.frame=QImage()
        self.crop=QRectF(0,0,1,1)
        self.status=''
        self.server=self.peer=self.cap=self.session=self.sink=None
        self.clock=QTimer(self,timerType=Qt.PreciseTimer)
        self.clock.timeout.connect(self.tick)
        self.clock.setInterval(34)
        self.seq=self.last=-1
        self.pending=0
        self.pairbox=None
    def menu(self,parent):
        menu=QMenu(parent)
        def item(label,fn):menu.addAction(label,lambda checked=False:fn())
        item('Pair a browser tab…',self.pair)
        item('Choose a window…',lambda:self.choose(parent))
        if self.source:
            item('Show live preview',lambda:parent.showpanel('Video'))
            item('Stop preview',self.stop)
        return menu
    def choose(self,i):
        from PySide6.QtGui import QCursor
        if os.name=='nt':
            from capture_win import windows as available
            windows=available()
        else:
            from PySide6.QtMultimedia import QWindowCapture
            windows=[v for v in QWindowCapture.capturableWindows() if v.description().strip() and not v.description().startswith('Drift')]
        if not windows:i.card('No windows available','Open a player or allow screen recording');return
        q=QMenu(i)
        for w in windows:
            q.addAction(w.description().replace('&','&&')[:74],lambda checked=False,w=w:self.select(i,w))
        q.exec(QCursor.pos())
    def select(self,i,w):
        if os.name=='nt':
            from capture_win import Capture
            self.stop()
            self.cap=Capture(self,w)
            self.source='Window'
            i.showpanel('Video')
            self.sync()
            return
        from PySide6.QtMultimedia import QWindowCapture,QMediaCaptureSession,QVideoSink
        self.stop()
        self.cap=QWindowCapture(self)
        self.cap.setWindow(w)
        self.session=QMediaCaptureSession(self)
        self.session.setWindowCapture(self.cap)
        self.sink=QVideoSink(self)
        self.session.setVideoSink(self.sink)
        self.source='Window'
        self.cap.errorOccurred.connect(self.problem)
        i.showpanel('Video')
        self.sync()
    def problem(self,*args):
        self.status='Capture blocked or unavailable'
        self.frame=QImage()
    def pair(self):
        from PySide6.QtNetwork import QHostAddress
        from PySide6.QtWebSockets import QWebSocketServer
        self.stop()
        self.server=QWebSocketServer('Drift',QWebSocketServer.NonSecureMode,self)
        if not self.server.listen(QHostAddress.SpecialAddress.LocalHost,49731):
            self.stop()
            i=self.h.current()
            if i:i.card('Browser video is busy','Another program uses the port it needs',symbol='Video')
            return
        self.code=secrets.token_hex(6)
        self.server.newConnection.connect(self.accept)
        self.pairbox=QMessageBox()
        self.pairbox.setWindowTitle('Drift  ·  Browser video')
        self.pairbox.setText('Connect a video tab')
        self.pairbox.setInformativeText('Open the Drift extension in Chrome or Edge on the tab playing your video. Enter this one-time code.\n\n'+self.code+'\n\nOnly video frames are requested while the preview is open. Audio stays in the original tab.')
        self.pairbox.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.pairbox.setStandardButtons(QMessageBox.Cancel)
        self.pairbox.finished.connect(self.cancel_pair)
        from front import front
        front(self.pairbox).show()
        self.pairbox.raise_()
    def cancel_pair(self,*args):
        if not self.peer and self.server:self.stop()
    def accept(self):
        if not self.server:return
        socket=self.server.nextPendingConnection()
        if not socket:return
        if self.peer or not socket.origin().startswith('chrome-extension://'):
            socket.close();return
        socket.setParent(self)
        socket.setMaxAllowedIncomingMessageSize(300000)
        socket.textMessageReceived.connect(lambda text:self.message(socket,text))
        socket.binaryMessageReceived.connect(lambda data:self.image(socket,data))
        socket.disconnected.connect(lambda:self.lost(socket))
        QTimer.singleShot(6000,socket,lambda:socket.close() if socket!=self.peer else None)
    def lost(self,socket):
        if self.peer==socket:self.stop()
        from shiboken6 import isValid
        if isValid(socket):socket.deleteLater()
    def message(self,socket,text):
        if socket!=self.peer:
            if not self.server or self.peer or not secrets.compare_digest(text.encode(),self.code.encode()):
                socket.close();return
            self.peer=socket
            self.server.close()
            self.source='Tab'
            self.pairbox.accept()
            socket.sendTextMessage('paired')
            i=self.h.current()
            if i:i.showpanel('Video')
            self.sync()
        elif text in ('running','still'):
            self.playing=text=='running'
        elif text in ('missing','blocked','paused'):
            self.pending=0
            self.frame=QImage()
            self.status={'missing':'Play a video in the paired tab','blocked':'Use Choose window for this player','paused':'Video paused'}[text]
            self.last=time.monotonic()+.45
    def image(self,socket,data):
        if socket!=self.peer or not self.clock.isActive():return
        self.pending=0
        image=QImage.fromData(data,'JPEG')
        if not image.isNull() and image.width()<=960 and image.height()<=960:
            self.frame=image;self.status=''
    def sync(self):
        show=self.source and any(i.view=='Video' and i.isVisible() for i in self.h.windows.values())
        if show and not self.clock.isActive():
            self.status='Connecting…'
            self.last=-1
            self.pending=0
            if self.cap:self.cap.start()
            self.clock.start()
        elif not show and self.clock.isActive():
            self.clock.stop()
            if self.cap:self.cap.stop()
            self.frame=QImage()
    def tick(self):
        self.sync()
        if not self.clock.isActive():return
        if not self.frame.isNull():
            portrait=self.frame.height()*self.crop.height()>self.frame.width()*self.crop.width()*1.12
            if self.portrait!=portrait:
                self.portrait=portrait
                self.h.refresh()
        now=time.monotonic()
        if self.cap:
            if not self.cap.window().isValid():
                self.stop();return
            if not self.sink:
                self.cap.ready.set()
                return
            v=self.sink.videoFrame()
            if v.isValid() and (v.startTime()!=self.last or v.startTime()<0):
                self.last=v.startTime()
                self.frame=v.toImage()
                if not self.frame.isNull():self.status=''
        elif self.peer and self.last<now and now-self.pending>1:
            self.pending=now;self.peer.sendTextMessage('frame')
        for i in self.h.windows.values():
            if i.view=='Video' and i.isVisible():i.update()
    def control(self,k):
        if self.peer:self.peer.sendTextMessage(k)
        else:self.h.media(k)
    def stop(self):
        self.clock.stop()
        self.source=''
        self.playing=None;self.portrait=False
        if self.cap:self.cap.stop()
        if self.server:self.server.close()
        if self.peer:
            old=self.peer;self.peer=None
            old.close()
        for obj in (self.server,self.session,self.cap,self.sink):
            if obj:obj.deleteLater()
        self.server=self.cap=self.session=self.sink=None
        self.frame=QImage()
        self.crop=QRectF(0,0,1,1)
        for i in self.h.windows.values():
            if i.panel=='Video':i.showpanel('Home')
            else:i.refresh()
