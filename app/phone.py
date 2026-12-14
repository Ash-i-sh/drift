"""Send files from a phone: scan the code on the notch, pick files, and they land in the Shelf.

The phone needs no app. Drift serves one small page on your own network while this is switched on. The address holds a
random key, so only someone who scanned the code can send, and the page switches itself off after a few quiet minutes."""
from core import *
import re,secrets,shutil,socket,threading,html
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from PySide6.QtCore import QObject,QTimer,QStandardPaths,Signal as Event
QUIET=600

# ---- the QR code: versions 1 to 6, medium correction, which holds 106 characters
EXP=[1]*512;LOG=[0]*256
for _j in range(1,512):
    EXP[_j]=EXP[_j-1]*2
    if EXP[_j]>255:EXP[_j]^=0x11d
    if _j<255:LOG[EXP[_j]]=_j
BLOCKS={1:(10,1,16),2:(16,1,28),3:(26,1,44),4:(18,2,32),5:(24,2,43),6:(16,4,27)}
def remainder(data,n):
    """Reed-Solomon correction bytes."""
    gen=[1]
    for j in range(n):
        out=[0]*(len(gen)+1)
        for k,a in enumerate(gen):out[k]^=a;out[k+1]^=EXP[(LOG[a]+j)%255] if a else 0
        gen=out
    rest=list(data)+[0]*n
    for j in range(len(data)):
        a=rest[j]
        if a:
            for k,b in enumerate(gen):
                if b:rest[j+k]^=EXP[(LOG[a]+LOG[b])%255]
    return rest[len(data):]
MASKS=[lambda r,c:(r+c)%2==0,lambda r,c:r%2==0,lambda r,c:c%3==0,lambda r,c:(r+c)%3==0,lambda r,c:(r//2+c//3)%2==0,lambda r,c:r*c%2+r*c%3==0,lambda r,c:(r*c%2+r*c%3)%2==0,lambda r,c:((r+c)%2+r*c%3)%2==0]
def qr(text,mask=None):
    """The code as rows of True for dark squares."""
    raw=text.encode();v=next((v for v,(_,n,k) in BLOCKS.items() if len(raw)+2<=n*k),0)
    if not v:raise ValueError('Too long for a small code')
    fix,count,each=BLOCKS[v];room=count*each;n=17+4*v
    bits='0100'+f'{len(raw):08b}'+''.join(f'{b:08b}' for b in raw);bits+='0'*min(4,room*8-len(bits));bits+='0'*(-len(bits)%8)
    data=[int(bits[j:j+8],2) for j in range(0,len(bits),8)];data+=[(0xec,0x11)[j%2] for j in range(room-len(data))]
    parts=[data[j*each:(j+1)*each] for j in range(count)];ends=[remainder(a,fix) for a in parts]
    flow=[a[j] for j in range(each) for a in parts]+[a[j] for j in range(fix) for a in ends]
    stream=''.join(f'{b:08b}' for b in flow)+'0'*7
    grid=[[None]*n for _ in range(n)]
    def put(r,c,on):
        if 0<=r<n and 0<=c<n:grid[r][c]=on
    for r0,c0 in ((0,0),(0,n-7),(n-7,0)):
        for r in range(-1,8):
            for c in range(-1,8):
                d=max(abs(r-3),abs(c-3));put(r0+r,c0+c,d in (0,1,3) and 0<=r<7 and 0<=c<7)
    if v>1:
        for r in range(-2,3):
            for c in range(-2,3):put(n-7+r,n-7+c,max(abs(r),abs(c))!=1)
    for j in range(8,n-8):grid[6][j]=grid[j][6]=j%2==0
    spots=[(8,j) for j in (0,1,2,3,4,5,7,8)]+[(j,8) for j in (7,5,4,3,2,1,0)],[(n-1-j,8) for j in range(7)]+[(8,n-8+j) for j in range(8)]
    for row in spots:
        for r,c in row:grid[r][c]=False
    grid[n-8][8]=True
    free=[];up=True;c=n-1
    while c>0:
        if c==6:c-=1
        for r in (range(n-1,-1,-1) if up else range(n)):free+=[(r,k) for k in (c,c-1) if grid[r][k] is None]
        up=not up;c-=2
    def finish(m):
        out=[row[:] for row in grid]
        for (r,k),b in zip(free,stream):out[r][k]=(b=='1')!=MASKS[m](r,k)
        # 00 stands for medium correction.
        code=m;rest=code<<10
        for j in range(4,-1,-1):
            if rest>>(j+10)&1:rest^=0x537<<j
        code=((code<<10)|rest)^0x5412
        for row in spots:
            for j,(r,k) in enumerate(row):out[r][k]=bool(code>>(14-j)&1)
        out[n-8][8]=True;return out
    def price(out):
        """Codes with long runs or solid areas are harder to scan."""
        total=0
        for rows in (out,list(zip(*out))):
            for row in rows:
                for run in re.findall(r'0{5,}|1{5,}',''.join('01'[a] for a in row)):total+=len(run)-2
                line=''.join('01'[a] for a in row);total+=40*(line.count('10111010000')+line.count('00001011101'))
        total+=3*sum(out[r][c]==out[r][c+1]==out[r+1][c]==out[r+1][c+1] for r in range(n-1) for c in range(n-1))
        return total+10*int(abs(sum(map(sum,out))*100/n/n-50)/5)
    return finish(mask) if mask is not None else min((finish(m) for m in range(8)),key=price)

# ---- names and addresses
def clean(name):
    """A file name that cannot leave the folder or confuse Windows."""
    name=re.sub(r'[\x00-\x1f<>:"/\\|?*\x7f\u202a-\u202e]','_',name.replace('\\','/').rsplit('/',1)[-1]).strip(' .')
    if not name or re.match(r'(con|prn|aux|nul|com\d|lpt\d)(\.|$)',name,re.I):name='File '+name
    stem,dot,tail=name.rpartition('.');return name if len(name)<=140 else (stem[:120]+'.'+tail[:16] if dot else name[:140])
def free(folder,name):
    to=Path(folder)/name;n=2
    while to.exists() or to.with_name(to.name+'.part').exists():to=Path(folder)/f'{Path(name).stem} ({n}){Path(name).suffix}';n+=1
    return to
def address():
    """This computer on the home or office network. Virtual adapters come last."""
    found=[];state=psutil.net_if_stats()
    try:
        # Nothing is sent. This only asks which adapter leads outside.
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:s.connect(('192.0.2.1',9));best=s.getsockname()[0]
    except OSError:best=''
    for name,rows in psutil.net_if_addrs().items():
        if not state.get(name) or not state[name].isup:continue
        for a in rows:
            if a.family!=socket.AF_INET or not re.match(r'(10|192\.168|172\.(1[6-9]|2\d|3[01]))\.',a.address):continue
            odd=bool(re.search(r'virtual|vethernet|vmware|vbox|docker|wsl|hyper-v|tailscale|zerotier|vpn|tun|tap|utun|bridge|loopback',name,re.I))
            found.append((odd,a.address!=best,a.address))
    return min(found)[2] if found else ''

PAGE='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><title>Send to @HOST@</title>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;min-height:100dvh;background:#0c0d0f;color:#f4f5f7;font:17px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;display:flex;flex-direction:column;padding:34px 22px calc(26px + env(safe-area-inset-bottom))}
h1{font-size:30px;line-height:1.12;letter-spacing:-.02em;margin:0 0 8px;overflow-wrap:anywhere}p{margin:0;color:#a3a6ad}
ul{list-style:none;margin:26px 0;padding:0;flex:1}li{padding:14px 0;border-bottom:1px solid #212327;display:grid;grid-template-columns:1fr auto;gap:2px 14px}
li b{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}li span{color:#a3a6ad;font-variant-numeric:tabular-nums}li.bad span{color:#ff9c96}
i{grid-column:1/3;height:4px;border-radius:2px;background:#212327;margin-top:8px;overflow:hidden}i:after{content:"";display:block;height:100%;width:100%;border-radius:2px;background:#85e6ca;transform-origin:left;transform:scaleX(var(--k,0));transition:transform .2s}li.ok i{display:none}
label{display:block;text-align:center;background:#85e6ca;color:#07130f;font-weight:650;font-size:18px;padding:18px;border-radius:18px}label:active{transform:scale(.985)}label:focus-within{outline:3px solid #fff;outline-offset:3px}
input{position:absolute;opacity:0;width:1px;height:1px}
</style>
<h1>Send to @HOST@</h1><p id="note">Pick photos or files. They land in the Shelf of Drift.</p><ul id="list"></ul>
<label>Choose files<input id="pick" type="file" multiple></label>
<script>
const list=document.querySelector('#list'),note=document.querySelector('#note'),line=[];let busy=false,sent=0
function row(f){const li=document.createElement('li');li.innerHTML='<b></b><span>Waiting</span><i></i>';li.querySelector('b').textContent=f.name;list.append(li);return li}
document.querySelector('#pick').onchange=e=>{for(const f of e.target.files)line.push([f,row(f)]);e.target.value='';next()}
function next(){
 if(busy)return;const job=line.shift();if(!job){if(sent)note.textContent=sent+(sent>1?' files':' file')+' sent. You can pick more.';return}
 busy=true;const [f,li]=job,x=new XMLHttpRequest(),say=t=>li.querySelector('span').textContent=t
 x.open('POST',location.pathname.replace(/\\/$/,'')+'/file?name='+encodeURIComponent(f.name));x.setRequestHeader('Content-Type','application/octet-stream')
 x.upload.onprogress=e=>{if(e.lengthComputable){li.querySelector('i').style.setProperty('--k',e.loaded/e.total);say(Math.round(100*e.loaded/e.total)+'%')}}
 const end=(ok,t)=>{li.className=ok?'ok':'bad';say(t);if(ok)sent++;busy=false;next()}
 x.onload=()=>x.status===200?end(true,'Sent'):end(false,x.responseText.slice(0,80)||'Not sent');x.onerror=()=>end(false,'Connection lost');x.send(f)
}
</script></html>'''
class Handler(BaseHTTPRequestHandler):
    timeout=60;server_version='Drift';sys_version='';protocol_version='HTTP/1.1'
    def log_message(self,*_):pass
    def reply(self,code,body,kind='text/plain'):
        body=body.encode();self.send_response(code)
        for k,v in {'Content-Type':kind+'; charset=utf-8','Content-Length':len(body),'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY',
            'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src data:"}.items():self.send_header(k,str(v))
        if code>=400:self.send_header('Connection','close');self.close_connection=True
        self.end_headers();self.wfile.write(body)
    def path_ok(self,tail=''):
        spot=urlsplit(self.path);want='/'+self.server.key+tail;return secrets.compare_digest(spot.path.rstrip('/').encode('utf8','replace'),want.encode())
    def do_GET(self):
        if not self.path_ok():return self.reply(404,'Scan the code on the computer again.')
        self.server.owner.tell('open');self.reply(200,PAGE.replace('@HOST@',html.escape(self.server.host)),'text/html')
    def do_POST(self):
        if not self.path_ok('/file'):return self.reply(404,'Scan the code on the computer again.')
        try:left=int(self.headers.get('Content-Length',''))
        except ValueError:return self.reply(411,'The size is missing.')
        if left<0:return self.reply(400,'The size is wrong.')
        folder=self.server.folder;folder.mkdir(parents=True,exist_ok=True)
        if left+200_000_000>shutil.disk_usage(folder).free:return self.reply(507,'The computer has no room for this file.')
        name=clean(parse_qs(urlsplit(self.path).query).get('name',['File'])[0]);tell=self.server.owner.tell;total=left
        with self.server.door:to=free(folder,name);tmp=to.with_name(to.name+'.part');tmp.touch()
        try:
            with tmp.open('wb') as f:
                said=0.
                while left:
                    part=self.rfile.read(min(262144,left))
                    if not part:raise ConnectionError()
                    f.write(part);left-=len(part);now=time.monotonic()
                    if now-said>.25:said=now;tell('part',name,1-left/total)
            tmp.replace(to)
        except (OSError,ConnectionError):tmp.unlink(missing_ok=True);tell('lost',name);self.close_connection=True;return
        tell('file',str(to));self.reply(200,'ok')
class Server(ThreadingHTTPServer):
    daemon_threads=True;allow_reuse_address=False
    def handle_error(self,*_):pass
class Phone(QObject):
    said=Event(str,str,float);changed=Event()
    def __init__(self,hub):
        super().__init__(hub);self.h=hub;self.server=None;self.url='';self.grid=[];self.status='';self.name='';self.part=-1.;self.got=[];self.seen=0.;self.error=''
        self.said.connect(self.hear);self.clock=QTimer(self);self.clock.timeout.connect(self.watch);self.clock.setInterval(5000)
        self.bundle=QTimer(self,singleShot=True);self.bundle.timeout.connect(self.arrived)
    def tell(self,kind,text='',k=0.):self.said.emit(kind,text,k)
    def start(self,host=''):
        """Open the page on the network. Returns False when there is no network to use."""
        if self.server:self.seen=time.time();return True
        host=host or address();self.error=''
        if not host:self.error='Connect this computer to Wi-Fi or a network cable first.';return False
        for port in (49733,49743,0):
            try:self.server=Server((host,port),Handler);break
            except OSError:continue
        if not self.server:self.error='The network did not allow a connection.';return False
        s=self.server;s.key=secrets.token_urlsafe(9).replace('-','x').replace('_','y');s.owner=self;s.door=threading.Lock();s.host=socket.gethostname()
        s.folder=Path(QStandardPaths.writableLocation(QStandardPaths.DownloadLocation))/'From phone'
        self.url=f'http://{host}:{s.server_address[1]}/{s.key}';self.grid=qr(self.url);self.status='Waiting for your phone';self.seen=time.time()
        threading.Thread(target=s.serve_forever,args=(.4,),daemon=True).start();self.clock.start();return True
    def stop(self):
        s,self.server=self.server,None;self.url=self.status='';self.grid=[];self.part=-1.;self.clock.stop()
        if s:threading.Thread(target=lambda:(s.shutdown(),s.server_close()),daemon=True).start()
        self.h.refresh()
    def watch(self):
        if self.part<0 and time.time()-self.seen>QUIET:self.stop()
    def hear(self,kind,text,k):
        self.seen=time.time()
        if kind=='open':self.status='Phone connected'
        elif kind=='part':self.name,self.part=text,k;self.status=f'Receiving {round(100*k)}%'
        elif kind=='lost':self.part=-1.;self.status='The phone stopped sending'
        elif kind=='file':
            self.part=-1.;self.status='Phone connected'
            if text not in self.h.files:self.h.files.insert(0,text)
            self.got.append(text);self.bundle.start(1200)
        self.changed.emit();self.h.refresh()
    def arrived(self):
        """One card for everything that came in together."""
        got,self.got=self.got,[]
        if not got:return
        names=[Path(a).name for a in got];s=self.h.Signal('done','Phone',names[0] if len(got)==1 else f'{len(got)} files received','Now in your Shelf.' if len(got)==1 else ', '.join(names[:3]),seconds=max(8,self.h.o['signalSecs']))
        s.buttons=(('shelf','Open Shelf'),('show','Show in folder'))
        def act(choice):
            from downloads import reveal
            if choice in ('show','open'):reveal(got[-1])
            else:
                i=self.h.current()
                if i:i.showpanel('Shelf')
            return False
        s.act=act;self.h.relay.push(s);self.h.act('files',2.5)
