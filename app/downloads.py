"""Downloads in the second notch: live progress while a file arrives, then a card with the finished file.

Drift watches the names and sizes in your Downloads folder. Only the browser knows how large a file will be, so
without the browser extension the card counts up, and with it the card shows a percentage and the time left."""
from core import *
import re,secrets
from PySide6.QtCore import QObject,QTimer,QFileSystemWatcher,QStandardPaths,QUrl
from PySide6.QtGui import QDesktopServices
UNFINISHED=('.crdownload','.part','.partial','.opdownload','.download')
PORT=49732

def size(n):return f'{n/1e9:.2f} GB' if n>=1e9 else f'{n/1e6:.1f} MB' if n>=1e6 else f'{n/1e3:.0f} KB'
def span(s):
    s=max(1,round(s));return f'{s} s' if s<60 else f'{round(s/60)} min' if s<3600 else f'{s//3600} h {s%3600//60} min'
def title(path,names=()):
    """The name a finished file will get. Firefox adds random letters, Chrome starts with a number."""
    name=Path(path).name;name=name[:-len(Path(name).suffix)] if name.lower().endswith(UNFINISHED) else name
    if re.match(r'Unconfirmed \d+$',name):return ''
    m=re.match(r'(.+)\.[\w-]{6,10}(\.\w+)?$',name)
    if m and path.lower().endswith('.part') and m[1]+(m[2] or '') in names:return m[1]+(m[2] or '')
    return name
def weigh(path):
    try:
        if os.path.isdir(path):return sum(f.stat().st_size for f in os.scandir(path) if f.is_file())
        return os.stat(path).st_size
    except OSError:return 0
def fetched(path):
    """True for files that came from the internet. Windows notes that next to the file, so moved and copied files stay quiet."""
    if not WIN:return False
    try:
        with open(path+':Zone.Identifier',errors='replace') as f:return 'ZoneId=3' in f.read(200)
    except OSError:return False
class Item:
    """One download. The pace is averaged, so the time left does not jump."""
    def __init__(self,path,name,got=0,total=0):self.path,self.name,self.got,self.total=path,name,got,total;self.at=self.born=time.monotonic();self.pace=0.;self.web=False
    def grow(self,got,total=0):
        now=time.monotonic();gap=now-self.at;self.total=max(0,total)
        if gap>.2:
            now_=max(0,got-self.got)/gap;self.pace=now_ if not self.pace else self.pace*.75+now_*.25;self.got,self.at=got,now
def report(items):
    """Title, text and progress for the card. Progress is -1 while the full size is unknown."""
    got=sum(a.got for a in items);total=sum(a.total for a in items) if all(a.total for a in items) else 0;pace=sum(a.pace for a in items)
    head=(items[0].name or 'New download') if len(items)==1 else f'{len(items)} downloads'
    text=size(got)+(f' of {size(total)}' if total else '')+(f'  ·  {size(pace)}/s' if pace>1 else '')
    if total and pace>1 and total>got:text+=f'  ·  {span((total-got)/pace)} left'
    return head,text,min(1.,got/total) if total else -1

class Downloads(QObject):
    def __init__(self,hub,folder=''):
        super().__init__(hub)
        self.h=hub;self.o=hub.o;self.folder=folder or QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)
        self.items={};self.names=None;self.card=None;self.shut=False;self.own={};self.told={};self.eye=None;self.server=None;self.code='';self.peers=set();self.waiting=None
        self.soon=QTimer(self,singleShot=True);self.soon.timeout.connect(self.scan)
        self.beat=QTimer(self);self.beat.timeout.connect(self.step);self.beat.setInterval(500)
        self.sync()
    def sync(self):
        on=self.o['downloads']
        if on and not self.eye and os.path.isdir(self.folder):
            self.eye=QFileSystemWatcher([self.folder],self);self.eye.directoryChanged.connect(lambda *_:self.soon.start(120));self.names=self.look()
        elif not on and self.eye:
            self.eye.deleteLater();self.eye=None;self.items.clear();self.beat.stop();self.drop()
        if on and self.o['browserKey'] and not self.server:self.listen()
        elif self.server and not (on and self.o['browserKey']) and not self.code:self.server.close();self.server.deleteLater();self.server=None
    def look(self):
        try:return {f.name for f in os.scandir(self.folder)}
        except OSError:return set()
    def mine(self,path):
        """Files Drift saves itself are no downloads."""
        self.own[os.path.normcase(path)]=time.time()
    # the folder
    def scan(self):
        if not self.eye:return
        names=self.look();before,self.names=self.names or set(),names
        fresh=[n for n in names-before if n.lower().endswith(UNFINISHED)]
        for key,item in list(self.items.items()):
            if item.web or os.path.basename(key) in names:continue
            del self.items[key]
            # Chrome renames the unfinished file once it knows the name.
            next_=next((n for n in fresh if key.lower().endswith('.crdownload') and n.lower().endswith('.crdownload')),None)
            if next_:
                fresh.remove(next_);path=os.path.join(self.folder,next_);item.path,item.name=path,title(path,names) or item.name;self.items[path]=item;continue
            end=os.path.join(self.folder,item.name) if item.name else ''
            new=[n for n in names-before if not n.lower().endswith(UNFINISHED)]
            if not end or not os.path.exists(end):end=os.path.join(self.folder,new[0]) if len(new)==1 else ''
            if end and weigh(end):self.finish(end)
        for n in fresh:
            path=os.path.join(self.folder,n)
            if not (n.lower().endswith('.crdownload') and self.online()):self.items[path]=Item(path,title(path,names),weigh(path))
        new=[n for n in names-before if not n.lower().endswith(UNFINISHED)]
        # Unpacking an archive brings many files at once. Those are no downloads.
        if len(new)<4:
            for n in new:self.sudden(os.path.join(self.folder,n))
        self.step()
    def sudden(self,path,again=True):
        """A file that was done before it was ever seen growing."""
        try:fresh=os.path.isfile(path) and time.time()-os.path.getmtime(path)<120 and weigh(path)
        except OSError:return
        if fresh and fetched(path):self.finish(path)
        # The browser marks a file a moment after it renamed it.
        elif again and WIN:QTimer.singleShot(900,self,lambda:self.sudden(path,False))
    def online(self):return any(a.web for a in self.items.values())
    def step(self):
        for item in self.items.values():
            if not item.web:item.grow(weigh(item.path))
        if self.items and not self.beat.isActive():self.beat.start()
        elif not self.items and self.beat.isActive():self.beat.stop()
        self.show()
    # the card
    def show(self):
        if not self.items:self.shut=False;return self.drop()
        rows=list(self.items.values());head,text,k=report(rows)
        if not self.card:
            # Small files are done before anyone could read a card.
            if self.shut or self.h.quiet or time.monotonic()-min(a.born for a in rows)<1.1 or k>.75:return
            s=self.card=self.h.Signal('load','Downloads',head,text,seconds=0);s.icon='Download';s.progress=k;s.act=self.answer;s.gone=self.closed;self.h.relay.push(s)
        s=self.card;s.title,s.body,s.progress=head,text,k
        for i in self.h.windows.values():
            if i.sig is s:
                if k>=0:i.load_.to=k
                i.wake()
    def drop(self,refresh=True):
        if self.card:s,self.card=self.card,None;s.gone=None;self.h.relay.drop(s,refresh)
    def closed(self):self.card=None;self.shut=True
    def answer(self,choice):
        if choice=='open':QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder));return True
        return False
    def finish(self,path):
        now=time.time();key=os.path.normcase(path)
        if now-self.told.get(key,0)<12 or now-self.own.get(key,0)<30:return
        self.told={k:t for k,t in self.told.items() if now-t<60};self.told[key]=now
        # The companion only needs the completion edge, never a filename.
        self.h.suit_delivery=getattr(self.h,'suit_delivery',0)+1
        name=os.path.basename(path)
        s=self.h.Signal('done','Downloads',name,size(weigh(path)),seconds=max(8,self.o['signalSecs']));s.icon='Download';s.buttons=(('shelf','Add to Shelf'),('show','Show in folder'))
        def act(choice):
            if choice in ('show','open'):reveal(path)
            elif choice=='shelf' and path not in self.h.files:self.h.files.insert(0,path);self.h.act('files',2.5);self.h.refresh()
            return False
        # The new card goes up before the old one leaves, so the second notch stays open in between.
        s.act=act;self.h.relay.push(s)
        if not self.items:self.drop(False);self.shut=False
    # the browser
    def listen(self):
        from PySide6.QtNetwork import QHostAddress
        from PySide6.QtWebSockets import QWebSocketServer
        self.server=QWebSocketServer('Drift',QWebSocketServer.NonSecureMode,self);self.server.newConnection.connect(self.accept)
        if self.server.listen(QHostAddress.SpecialAddress.LocalHost,PORT):return True
        self.server.deleteLater();self.server=None;return False
    def pair(self):
        """A one-time code for the extension. It swaps the code for a key of its own."""
        if not self.server and not self.listen():return ''
        self.code=secrets.token_hex(6);QTimer.singleShot(180000,self,self.unpair);return self.code
    def unpair(self):self.code='';self.sync()
    def accept(self):
        from shiboken6 import isValid
        while self.server and self.server.hasPendingConnections():
            sock=self.server.nextPendingConnection()
            if not sock.origin().startswith('chrome-extension://') or len(self.peers)>6:sock.close();sock.deleteLater();continue
            sock.setParent(self);sock.setMaxAllowedIncomingMessageSize(60000);sock.known=False;self.peers.add(sock)
            sock.textMessageReceived.connect(lambda text,s=sock:self.hear(s,text))
            def gone(s=sock):
                self.peers.discard(s)
                if isValid(s):s.deleteLater()
                if not any(p.known for p in self.peers):self.web([])
            sock.disconnected.connect(gone);QTimer.singleShot(5000,sock,lambda s=sock:None if s.known else s.close())
    def hear(self,sock,text):
        try:
            m=json.loads(text)
            if not sock.known:
                if self.code and secrets.compare_digest(str(m.get('code','')).lower(),self.code):
                    self.code='';self.o['browserKey']=self.o['browserKey'] or secrets.token_hex(24);self.h.save();sock.known=True;sock.sendTextMessage(json.dumps(dict(key=self.o['browserKey'])))
                    if self.waiting:self.waiting()
                elif self.o['browserKey'] and secrets.compare_digest(str(m.get('key','')),self.o['browserKey']):sock.known=True
                else:sock.close()
                return
            rows=m['downloads'][:20]
            self.web([(str(a['path'])[:600],int(a['got']),int(a['total']),str(a['state'])) for a in rows])
        except (ValueError,KeyError,TypeError,AttributeError):sock.close()
    def web(self,rows):
        """What the browser reports. It knows the size, so it replaces what the folder shows."""
        keep=set();done=[]
        for path,got,total,state in rows:
            key='web:'+path;keep.add(key)
            if state=='complete':self.items.pop(key,None);done.append(path);continue
            if state!='in_progress':self.items.pop(key,None);continue
            if key not in self.items:
                for k in [k for k,a in self.items.items() if not a.web and k.lower().endswith('.crdownload')]:del self.items[k]
                self.items[key]=Item(path,os.path.basename(path),got,total);self.items[key].web=True
            self.items[key].grow(got,total)
        for k in [k for k,a in self.items.items() if a.web and k not in keep]:del self.items[k]
        if not done:self.step()
        for path in done:
            if not path.startswith(('\\\\','//')) and os.path.isfile(path):self.finish(path)
        if done:self.step()
    def stop(self):
        self.beat.stop()
        if self.server:self.server.close()

def reveal(path):
    """Open the folder with this file selected."""
    import subprocess
    if WIN:subprocess.Popen('explorer /select,"'+os.path.normpath(path)+'"')
    else:subprocess.Popen(['/usr/bin/open','-R',path])
