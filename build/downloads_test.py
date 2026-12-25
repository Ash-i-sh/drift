"""Plays browser downloads in a temporary folder and checks the second notch. Saves pictures to dist/preview."""
import sys;sys.path.insert(0,'app')
from drift import *
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
import downloads,tempfile
from PySide6.QtTest import QTest
from PySide6.QtWebSockets import QWebSocket
from PySide6.QtNetwork import QNetworkRequest
from PySide6.QtCore import QUrl as Url
# Use a foreground state that permits notification cards throughout the test.
native.foreground=lambda notice:((0,0,0,0),'',False,0,False)
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '');bad.append(text) if not ok else None
app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.TemporaryDirectory();(Path(d.name)/'c.json').write_text(json.dumps(dict(season='Off',character='None',pet=False,hover=False,downloads=False)))
h=Hub(app,Path(d.name)/'c.json');QTest.qWait(300);box=Path(d.name)/'Downloads';box.mkdir();h.o['downloads']=True;h.handy.downloads.stop();w=h.handy.downloads=downloads.Downloads(h,str(box));out=Path('dist/preview');out.mkdir(parents=True,exist_ok=True)
quiet=lambda:setattr(h,'quiet',False);shots=[]
def wait(ms):
    end=time.time()+ms/1000
    while time.time()<end:h.quiet=False;QTest.qWait(40)
def card():return h.relay.items[0] if h.relay.items else None
def shot(name):
    i=h.current();r=i.sigrect();z=i.zoom;pm=QPixmap(i.size());pm.fill(QColor('#5d7590'));i.render(pm,QPoint());x=(i.off.x()-30)*z;shots.append((name,pm.copy(round(x),0,round((i.w+r.width()+90)*z),round(200*z))))
h.files=[]
# Chrome: a number first, then the name, then the finished file
a=box/'Unconfirmed 481516.crdownload';f=a.open('wb',buffering=0);f.write(b'x'*400000);wait(700)
check('a short download shows nothing yet',card() is None)
for _ in range(5):f.write(b'x'*900000);wait(260)
s=card();check('the second notch opens while it loads',s and s.kind=='load' and s.source=='Downloads' and s.progress==-1,s and vars(s));check('it counts the size',s and 'MB' in s.body and '/s' in s.body,s and s.body);shot('unknown')
f.close();b=box/'Holiday film from Lisbon 2026.mp4.crdownload';a.rename(b);wait(700);check('it learns the name',card().title=='Holiday film from Lisbon 2026.mp4',card().title)
with b.open('ab') as f:f.write(b'x'*2000000)
wait(5600);shot('folded');items=len(h.relay.items);b.rename(box/'Holiday film from Lisbon 2026.mp4');wait(900)
s=card();check('it turns into the finished file',s and s.kind=='done' and s.title=='Holiday film from Lisbon 2026.mp4' and len(h.relay.items)==1 and [x[0] for x in s.buttons]==['shelf','show'],s and vars(s));shot('done')
h.relay.answer(s,'shelf');check('one click puts it on the shelf',h.files==[str(box/'Holiday film from Lisbon 2026.mp4')] and not h.relay.items)
# Firefox: an empty file with the final name and a .part file
(box/'Report.pdf').touch();g=box/'Report.a1B2c3D4.pdf.part'
with g.open('wb') as f:
    for _ in range(7):f.write(b'x'*300000);f.flush();wait(250)
check('Firefox names work',card() and card().title=='Report.pdf',card() and card().title)
h.relay.answer(card(),'close');wait(700);check('a closed card stays closed',card() is None);g.replace(box/'Report.pdf');wait(700);check('the finished card still comes',card() and card().kind=='done' and card().title=='Report.pdf');h.relay.drop(card())
# cancelled, and files that are no downloads
c=box/'Setup.exe.crdownload';c.write_bytes(b'x'*999999);wait(1900);check('another one shows',card() and card().title=='Setup.exe');c.unlink();wait(700);check('a cancelled download just leaves',card() is None)
(box/'copied.txt').write_text('hello');wait(1500);check('a copied file stays quiet',card() is None)
(box/'small.zip').write_bytes(b'z'*9000);open(str(box/'small.zip')+':Zone.Identifier','w').write('[ZoneTransfer]\nZoneId=3\n');wait(1600);check('a very short download still gets its card',card() and card().title=='small.zip',card() and card().title)
if card():h.relay.drop(card())
# the browser extension
code=w.pair();check('pairing gives a code',len(code)==12);got=[]
def client(origin='chrome-extension://abcdefgh'):
    c=QWebSocket(origin);c.textMessageReceived.connect(got.append);c.open(Url(f'ws://127.0.0.1:{downloads.PORT}'));wait(250);return c
from PySide6.QtNetwork import QAbstractSocket as Sock
x=client('https://evil.example');wait(150);check('web pages are turned away',x.state()!=Sock.SocketState.ConnectedState)
y=client();y.sendTextMessage(json.dumps(dict(code='000000000000')));wait(250);check('a wrong code is turned away',y.state()!=Sock.SocketState.ConnectedState)
z=client();z.sendTextMessage(json.dumps(dict(code=code)));wait(250);key=json.loads(got[0])['key'] if got else '';check('the right code gets a key',len(key)==48);check('a code works once',w.code=='')
z.close();wait(200);z=client();z.sendTextMessage(json.dumps(dict(key=key)));wait(150);target=str(box/'Ubuntu 26.04 desktop.iso')
(box/'Ubuntu 26.04 desktop.iso.crdownload').write_bytes(b'x'*500000)
for n in range(12):z.sendTextMessage(json.dumps(dict(downloads=[dict(path=target,got=300000000+n*45000000,total=2100000000,state='in_progress')])));wait(230)
s=card();check('the browser gives a percentage and the time left',s and .2<s.progress<.5 and 'left' in s.body and ' of ' in s.body,s and vars(s));check('one download is one card',len(h.relay.items)==1 and s.title=='Ubuntu 26.04 desktop.iso',[a.title for a in h.relay.items]);wait(500);shot('known')
h.o['signalFold']='Slim';h.refresh();wait(900);shot('ring');h.o['signalFold']='Show, then fold'
(box/'Ubuntu 26.04 desktop.iso.crdownload').rename(target);z.sendTextMessage(json.dumps(dict(downloads=[dict(path=target,got=5,total=5,state='complete')])));wait(900);check('and then the finished card, once',len(h.relay.items)==1 and card().kind=='done' and card().title=='Ubuntu 26.04 desktop.iso',[vars(a) for a in h.relay.items])
z.close();wait(200);h.change('downloads',False);check('switching it off closes the door',w.server is None and w.eye is None)
sheet=QPixmap(max(p.width() for _,p in shots),sum(p.height()+8 for _,p in shots));sheet.fill(QColor('#5d7590'));q=QPainter(sheet);y0=0
for _,p in shots:q.drawPixmap(0,y0,p);y0+=p.height()+8
q.end();sheet.save(str(out/'downloads.png'));h.cleanup();print('FAILED' if bad else 'All download checks passed');sys.exit(bool(bad))
