"""Checks the phone page: the QR code, the upload, and what it refuses. It listens on this computer only.

    python build/phone_test.py [folder with the "qrcode" library, to compare every code with another program]"""
import sys;sys.path.insert(0,'app')
from drift import *
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
import phone,tempfile,http.client,threading,random

# Exercise delivery of the notification on a desktop that can show it.
native.foreground=lambda notice:((0,0,0,0),'',False,0,False)
from PySide6.QtTest import QTest
bad=[]
def check(text,ok):print('ok  ' if ok else 'FAIL',text);bad.append(text) if not ok else None
if len(sys.argv)>1:
    sys.path.append(sys.argv[1]);import qrcode
    same=0
    for n in (9,14,15,26,27,42,43,62,63,84,85,106):
        text=('http://192.168.1.23:49733/'+'aB3_x9'*20)[:n]
        for m in range(8):
            q=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,border=0,mask_pattern=m);q.add_data(text,optimize=0);q.make(fit=True)
            same+=q.get_matrix()==phone.qr(text,m)
    check(f'{same} of 96 codes match another QR program',same==96)
check('names stay inside the folder',[phone.clean(a) for a in ('../../x.txt','C:\\Windows\\a.dll','CON.txt','  .. ','a<b>|c?.png','ok photo.jpg')]==['x.txt','a.dll','File CON.txt','File ','a_b__c_.png','ok photo.jpg'])
app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.TemporaryDirectory();(Path(d.name)/'c.json').write_text(json.dumps(dict(season='Off',character='None',pet=False,hover=False,downloads=False)))
h=Hub(app,Path(d.name)/'c.json');p=h.handy.phone;box=Path(d.name)/'in'
check('starts',p.start('127.0.0.1'));p.server.folder=box;port=p.server.server_address[1];key=p.server.key;out={}
def ask(tag,method,path,body=None,headers={}):
    def go():
        c=http.client.HTTPConnection('127.0.0.1',port,timeout=20)
        try:c.request(method,path,body,headers);r=c.getresponse();out[tag]=(r.status,r.read(),dict(r.getheaders()))
        except Exception as ex:out[tag]=(0,repr(ex).encode(),{})
    t=threading.Thread(target=go);t.start();end=time.time()+25
    while t.is_alive() and time.time()<end:QTest.qWait(20)
    return out[tag]
page=ask('page','GET','/'+key);check('the page opens with the right key',page[0]==200 and b'Choose files' in page[1])
check('it is closed without the key',ask('no','GET','/')[0]==404 and ask('no2','GET','/'+key[:-1]+'!')[0]==404 and ask('no3','POST','/wrong/file?name=a.txt',b'x')[0]==404)
blob=random.Random(3).randbytes(9_000_000)
t=time.perf_counter();r=ask('up','POST',f'/{key}/file?name=Beach%20day.jpg',blob);took=time.perf_counter()-t
check(f'a 9 MB photo arrives whole ({took*1000:.0f} ms)',r[0]==200 and (box/'Beach day.jpg').read_bytes()==blob)
ask('up2','POST',f'/{key}/file?name=Beach%20day.jpg',b'second');check('the same name does not overwrite',(box/'Beach day.jpg').read_bytes()==blob and (box/'Beach day (2).jpg').read_bytes()==b'second')
ask('up3','POST',f'/{key}/file?name=..%2F..%2Fescape.txt',b'x');check('a path in the name is dropped',(box/'escape.txt').exists() and not (Path(d.name)/'escape.txt').exists())
check('no size is refused',ask('raw','POST',f'/{key}/file?name=a',None,{'Transfer-Encoding':'chunked'})[0]==411)
import socket
with socket.create_connection(('127.0.0.1',port)) as s:
    headers=f'POST /{key}/file?name=half.bin HTTP/1.1\r\nHost: a\r\nContent-Length: 100000\r\n\r\n'
    s.sendall(headers.encode()+b'z'*500)
    s.shutdown(socket.SHUT_WR)
    # Wait for the handler to detect the truncated body and notify the UI.
    deadline=time.monotonic()+8
    while p.status!='The phone stopped sending' and time.monotonic()<deadline:
        QTest.qWait(25)
check('a broken upload leaves nothing behind',
      p.status=='The phone stopped sending' and not list(box.glob('half*')))
QTest.qWait(1400);check('files are on the shelf and one card tells about them',len(h.files)==3 and [a.source for a in h.relay.items]==['Phone'] and h.relay.items[0].title=='3 files received')
p.stop();QTest.qWait(900)
try:socket.create_connection(('127.0.0.1',port),1).close();shut=False
except OSError:shut=True
check('switching it off closes the door',shut)
h.cleanup();print('FAILED' if bad else 'All phone checks passed');sys.exit(bool(bad))
