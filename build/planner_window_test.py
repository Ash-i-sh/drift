"""The planner's window. It opens outside every screen, on a desktop of its own that nobody sees and that has no keyboard, in folders of its own.

    toolchain/py/python.exe build/planner_window_test.py [--here] [part of a name]        (--here: the normal desktop, still outside every screen)"""
import ctypes as c,json,os,shutil,subprocess,sys,tempfile,threading,time;from ctypes import wintypes as w;from concurrent.futures import ThreadPoolExecutor;from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'build')]
import planner_host
u=c.WinDLL('user32',use_last_error=True);g=c.WinDLL('gdi32');dwm=c.WinDLL('dwmapi')
for f,back,takes in ((u.SendMessageTimeoutW,w.LPARAM,[w.HWND,w.UINT,w.WPARAM,w.LPARAM,w.UINT,w.UINT,c.POINTER(c.c_size_t)]),(u.PostMessageW,w.BOOL,[w.HWND,w.UINT,w.WPARAM,w.LPARAM]),(u.GetWindowLongPtrW,c.c_ssize_t,[w.HWND,c.c_int]),(u.GetWindow,w.HWND,[w.HWND,w.UINT]),
    (u.GetForegroundWindow,w.HWND,[]),(u.ChildWindowFromPointEx,w.HWND,[w.HWND,w.POINT,w.UINT]),(u.GetWindowRect,w.BOOL,[w.HWND,c.POINTER(w.RECT)]),(u.GetClientRect,w.BOOL,[w.HWND,c.POINTER(w.RECT)]),(u.ClientToScreen,w.BOOL,[w.HWND,c.POINTER(w.POINT)]),(u.GetWindowThreadProcessId,w.DWORD,[w.HWND,c.POINTER(w.DWORD)]),
    (u.GetClassNameW,c.c_int,[w.HWND,w.LPWSTR,c.c_int]),(u.GetWindowTextW,c.c_int,[w.HWND,w.LPWSTR,c.c_int]),(u.IsWindowVisible,w.BOOL,[w.HWND]),(u.IsZoomed,w.BOOL,[w.HWND]),(u.IsIconic,w.BOOL,[w.HWND]),(u.GetDC,w.HDC,[w.HWND]),(u.ReleaseDC,c.c_int,[w.HWND,w.HDC]),(u.PrintWindow,w.BOOL,[w.HWND,w.HDC,w.UINT]),
    (u.CreateWindowExW,w.HWND,[w.DWORD,w.LPCWSTR,w.LPCWSTR,w.DWORD,c.c_int,c.c_int,c.c_int,c.c_int,w.HWND,w.HMENU,w.HINSTANCE,w.LPVOID]),(u.DestroyWindow,w.BOOL,[w.HWND]),(u.WindowFromPoint,w.HWND,[w.POINT]),(u.SetWindowPos,w.BOOL,[w.HWND,w.HWND,c.c_int,c.c_int,c.c_int,c.c_int,w.UINT]),
    (g.CreateCompatibleDC,w.HDC,[w.HDC]),(g.CreateDIBSection,w.HBITMAP,[w.HDC,c.c_void_p,w.UINT,c.POINTER(c.c_void_p),w.HANDLE,w.DWORD]),(g.SelectObject,w.HGDIOBJ,[w.HDC,w.HGDIOBJ]),(g.DeleteObject,w.BOOL,[w.HGDIOBJ]),(g.DeleteDC,w.BOOL,[w.HDC])):f.restype=back;f.argtypes=takes
SEE=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM);u.EnumWindows.argtypes=u.EnumChildWindows.argtypes=None
try:u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
except AttributeError:pass
class Screen_(c.Structure):_fields_=[('size',w.DWORD),('all',w.RECT),('work',w.RECT),('flags',w.DWORD)]
class Focus(c.Structure):_fields_=[('size',w.DWORD),('flags',w.DWORD),('active',w.HWND),('focus',w.HWND),('capture',w.HWND),('menu',w.HWND),('move',w.HWND),('caret',w.HWND),('at',w.RECT)]
def four(r):return (r.left,r.top,r.right,r.bottom)
def screens():
    out=[]
    @c.WINFUNCTYPE(w.BOOL,c.c_void_p,w.HDC,c.POINTER(w.RECT),w.LPARAM)
    def one(h,*_):m=Screen_(size=c.sizeof(Screen_));u.GetMonitorInfoW(c.c_void_p(h),c.byref(m));out.append((four(m.all),four(m.work),m.flags&1));return True
    u.EnumDisplayMonitors(None,None,one,0);return sorted(out,key=lambda a:-a[2])
SCREENS=screens();LEFT,TOP,WIDE,HIGH=(u.GetSystemMetrics(n) for n in (76,77,78,79));SHIFT=WIDE+200   # In a test the window stands this far to the right of its real place.
def windows(pids):
    out=[]
    @SEE
    def one(h,_):
        p=w.DWORD();u.GetWindowThreadProcessId(h,c.byref(p));out.append((h,p.value)) if p.value in pids else None;return True
    u.EnumWindows(one,0);return out
def children(h):
    out=[]
    @SEE
    def one(x,_):out.append(x);return True
    u.EnumChildWindows(h,one,0);return out
def named(h):b=c.create_unicode_buffer(200);u.GetClassNameW(h,b,200);n=b.value;u.GetWindowTextW(h,b,200);return n,b.value
def rect(h):r=w.RECT();u.GetWindowRect(h,c.byref(r));return four(r)
def inside(h):r=w.RECT();u.GetClientRect(h,c.byref(r));p=w.POINT();u.ClientToScreen(h,c.byref(p));return (p.x,p.y,p.x+r.right,p.y+r.bottom)
def send(h,m,a=0,b=0):v=c.c_size_t();u.SendMessageTimeoutW(h,m,a,b,2,3000,c.byref(v));return c.c_int32(v.value&0xffffffff).value
spot=lambda x,y:(y&0xffff)<<16|x&0xffff
def picture(h):
    """What the window shows, as width, height and BGRA bytes, also where no screen shows it."""
    l,t,r,b=rect(h);wide,high=r-l,b-t;dc=u.GetDC(None);m=g.CreateCompatibleDC(dc);head=(c.c_int32*10)(40,wide,-high,1|32<<16,0,0,0,0,0,0);bits=c.c_void_p();i=g.CreateDIBSection(dc,head,0,c.byref(bits),None,0);old=g.SelectObject(m,i)
    u.PrintWindow(h,m,2);data=c.string_at(bits,wide*high*4);g.SelectObject(m,old);g.DeleteObject(i);g.DeleteDC(m);u.ReleaseDC(None,dc);return wide,high,data
class Window:
    """Plays the part of Drift. Others may use it to run the real page: Window(folder, page).ask or .tell and .wait."""
    all=[]
    def __init__(s,data,page,*more,test=True,env=None):
        s.data=Path(data);s.data.mkdir(parents=True,exist_ok=True);s.t=time.perf_counter();s.lines=[];s.n=0;s.new=threading.Condition();s.handle=0;s.keys='--keys' in more
        s.p=subprocess.Popen([str(EXE),'--data',str(data),'--page',str(page),*(('--test','1') if test else ()),*more],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env={**os.environ,**(env or {})});Window.all.append(s)
        threading.Thread(target=s.listen,daemon=True).start()
    def ms(s):return round((time.perf_counter()-s.t)*1000)
    def listen(s):
        for line in s.p.stdout:
            with s.new:s.lines.append((s.ms(),line.decode('utf8').rstrip('\n')));s.new.notify_all()
        with s.new:s.lines.append((s.ms(),None));s.new.notify_all()
    def tell(s,m):
        try:s.p.stdin.write((m if isinstance(m,str) else json.dumps(m)).encode()+b'\n');s.p.stdin.flush()
        except OSError:pass
    def wait(s,what,limit=60,since=0):
        """The first line that starts with what, or that the function likes, counted from a place in the list."""
        like=what if callable(what) else lambda a:a.startswith(what);end=time.time()+limit;n=since
        with s.new:
            while True:
                while n<len(s.lines):
                    a=s.lines[n][1];n+=1
                    if a is None:return None
                    if like(a):return a
                if not s.new.wait(max(0,end-time.time())) and time.time()>=end:return None
    def ask(s,name,limit=60,**more):
        s.n+=1;n=s.n;s.tell(dict(ask=name,n=n,**more));a=s.wait(lambda a:a.startswith('{') and json.loads(a).get('answer')==n,limit);return a and json.loads(a)['value']
    def heard(s):return [a for _,a in s.lines if a]
    def at(s,what):return next((ms for ms,a in s.lines if a and a.startswith(what)),None)
    def mark(s,name):return next((int(a.split()[2]) for a in s.heard() if a.startswith(f'!mark {name} ')),None)
    @property
    def h(s):
        end=time.time()+5
        while not s.handle and time.time()<end and s.p.poll() is None:s.handle=next((h for h,_ in windows({s.p.pid}) if named(h)[1]=='Drift planner'),0);time.sleep(.005)
        return s.handle
    def family(s):
        try:return psutil.Process(s.p.pid).children(recursive=True)
        except psutil.Error:return []
    def gone(s,limit=20):
        try:code=s.p.wait(limit)
        except subprocess.TimeoutExpired:return None
        s.wait(lambda a:False,3);return code   # What it said last may still be on its way.
    def end(s):
        try:s.p.stdin.close()
        except OSError:pass
        if s.gone() is None:s.p.kill()
class Guard(threading.Thread):
    """Looks all the time whether one of our windows is on a screen or has the keyboard."""
    def __init__(s):super().__init__(daemon=True);s.seen=set();s.go=True;s.start()
    def run(s):
        while s.go:
            ours={a.p.pid for a in Window.all if a.p.poll() is None and not a.keys};p=w.DWORD();u.GetWindowThreadProcessId(u.GetForegroundWindow(),c.byref(p))
            if p.value in ours:s.seen.add(f'{named(u.GetForegroundWindow())} has the keyboard')
            for h,_ in windows(ours):
                # Active in its own thread is one step before the keyboard: Windows hands that over when the person has been away for a while.
                i=Focus(size=c.sizeof(Focus))
                if named(h)[1]=='Drift planner' and not u.GetWindowLongPtrW(h,-20)&0x40000 and u.GetGUIThreadInfo(u.GetWindowThreadProcessId(h,None),c.byref(i)) and (i.active or i.focus):s.seen.add(f'active: {named(h)}')
                l,t,r,b=rect(h)
                if u.IsWindowVisible(h) and not named(h)[0].startswith('UAC') and r>LEFT and l<LEFT+WIDE and b>TOP and t<TOP+HIGH and r>l and b>t:s.seen.add(f'{named(h)} on a screen at {rect(h)}')
            time.sleep(.06)
PAGE='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Drift planner</title>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'">
<style>html,body{margin:0;height:100%;background:#1D2A33;color:#EEF1EA;font:18px "Segoe UI Variable Text","Segoe UI",sans-serif}header{position:fixed;inset:0 0 auto 0;height:44px;app-region:drag;display:flex;justify-content:flex-end}button{app-region:no-drag;width:46px;border:0;background:none;color:inherit;font:10px "Segoe Fluent Icons","Segoe MDL2 Assets"}main{padding:120px 90px}</style>
<header><button id="min">&#xE921;</button><button id="max">&#xE922;</button><button id="close">&#xE8BB;</button></header><main><h1>Good morning</h1><p>Three things have a time today. The first is Team call at 09:30.</p><textarea id="field"></textarea></main><script type="module" src="page.js"></script></html>'''
SCRIPT='''const host=window.chrome.webview,say=m=>host.postMessage(m),states=[],heard=[],$=i=>document.getElementById(i);let frames=0;
const beat=()=>{frames++;requestAnimationFrame(beat)};requestAnimationFrame(()=>{say('frame');beat()});
const wait=ms=>new Promise(go=>setTimeout(go,ms));for(const k of ['min','max','close'])$(k).onclick=()=>say(k);
const asks={
 state:()=>({states,frames,hidden:document.hidden,w:innerWidth,h:innerHeight,dpr:devicePixelRatio,version:VERSION,focus:document.hasFocus()}),
 say:m=>{m.list.forEach(say);return true},big:m=>{say({t:'big',text:'x'.repeat(m.size)});return true},echo:m=>m.text,heard:()=>heard.map(m=>JSON.stringify(m).length),
 frames:async m=>{const a=frames;await wait(m.ms);return frames-a},
 region:()=>['drag','minimize','maximize','close'].filter(k=>CSS.supports('app-region',k)),
 gl:()=>{const g=document.createElement('canvas').getContext('webgl2'),d=g&&g.getExtension('WEBGL_debug_renderer_info');return d?g.getParameter(d.UNMASKED_RENDERER_WEBGL):''},
 out:async()=>{const r={},soon=(k,p)=>Promise.race([p,wait(3000).then(()=>'silent')]).then(v=>r[k]=v);await soon('fetch',fetch('https://example.com/').then(()=>'loaded',()=>'refused'));r.open=window.open('https://example.com/')===null;const f=document.createElement('iframe');f.src='https://example.com/';document.body.append(f);
  const a=document.createElement('a');a.href='page.js';a.download='page.js';a.click();await soon('mic',navigator.mediaDevices.getUserMedia({audio:true}).then(()=>'allowed',()=>'refused'));await soon('told',Notification.requestPermission());try{r.hosts=!chrome.webview.hostObjects?.sync?.anything}catch{r.hosts=true}location.href='https://example.com/';await wait(300);return r},
 spot:m=>{const r=$(m.id).getBoundingClientRect(),k=devicePixelRatio;return[Math.round(r.x*k),Math.round(r.y*k)]},
 type:()=>{$('field').focus();return $('field').value},
 worker:()=>new Promise(go=>{const k=new Worker('worker.js');k.onmessage=e=>go(e.data);k.onerror=e=>go('refused')}),
 rtc:async m=>{for(const url of [`stun:127.0.0.1:${m.udp}`,`turn:127.0.0.1:${m.udp}?transport=udp`,`turn:127.0.0.1:${m.tcp}?transport=tcp`])try{const p=new RTCPeerConnection({iceServers:[{urls:url,username:'a',credential:'b'}]});p.createDataChannel('x');await p.setLocalDescription(await p.createOffer())}catch{}await wait(m.ms);return true},
 hang:m=>{const end=performance.now()+m.ms;while(performance.now()<end);return true}};
host.addEventListener('message',async e=>{const m=e.data;if(m.window){states.push(m.window);return}if(!m.ask){heard.push(m);return}say({answer:m.n,value:await asks[m.ask](m)??null})});
addEventListener('error',e=>say({t:'bug',text:e.message}));
if(READY)say('ready');say({t:'hello',v:1});'''
def page(folder,version=1,ready=True,script=''):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);(folder/'index.html').write_text(PAGE,'utf8');(folder/'worker.js').write_text("postMessage('works')",'utf8')
    (folder/'page.js').write_text(f'const VERSION={version},READY={str(ready).lower()};{script}\n{SCRIPT}','utf8');return folder
bad=[];out_=threading.Lock()
def alive(x):
    # On a busy computer the last threads of an ended process may stay for a while. Its end is decided when it has a code.
    k=c.WinDLL('kernel32');k.OpenProcess.restype=w.HANDLE;h=w.HANDLE(k.OpenProcess(0x1000,False,x.pid));v=w.DWORD(0);k.GetExitCodeProcess(h,c.byref(v));k.CloseHandle(h);return v.value==259
def calls(a,kind='tcp'):
    try:return a.net_connections(kind)
    except psutil.NoSuchProcess:return []
def part(a,k):
    """The browser part of a window, or with a name one of its helpers."""
    for x in a.family():
        t=told(x)
        if alive(x) and '--user-data-dir' in t and (f'--type={k}' in t if k else '--type=' not in t):return x
def everyone(*names):
    for i in psutil.pids():
        try:a=psutil.Process(i);name=a.name()
        except (psutil.Error,SystemError,OSError):continue   # Gone while it was asked.
        if name in names:yield a
def told(a):
    try:return ' '.join(a.cmdline())
    except psutil.Error:return ''
def main(want=''):
    global EXE
    work=Path(tempfile.mkdtemp(prefix='drift-planner-window-'));guard=Guard();began=time.time()
    if os.environ.get('DRIFT_PLANNER_EXE'):EXE=Path(os.environ['DRIFT_PLANNER_EXE'])
    else:EXE=planner_host.build(work/'app')[0]
    good=page(work/'page');chosen=[f for f in CASES if want in f.__name__.replace('_',' ')]
    def case(f):
        log=[];t=time.time()
        def check(text,ok,more=''):log.append(('ok  ' if ok else 'FAIL')+f' {time.time()-t:5.1f} '+text+('' if ok else '   '+ascii(more)));bad.append(text) if not ok else None
        try:f(check,work/f.__name__,good)
        except Exception:import traceback;check(f.__name__+' ran to its end',False,traceback.format_exc()[-700:])
        if any(x.startswith('FAIL') for x in log):log+=[f'     computer {psutil.cpu_percent(.5):.0f}% busy']+[f'     window: code {a.p.poll()}, '+' | '.join(f'{ms} {ascii(x)[:90]}' for ms,x in a.lines[-14:]) for a in Window.all if work/f.__name__ in (a.data,*a.data.parents)]
        with out_:print(f'-- {f.__name__.replace("_"," ")}, {time.time()-t:.1f} s');print('\n'.join(log),flush=True)
    try:
        # Three side by side: each has a folder of its own, so none knows of the others.
        with ThreadPoolExecutor(3) as many:list(many.map(case,[f for f in chosen if f not in ALONE]))
        for f in chosen:
            if f in ALONE:case(f)
        guard.go=False;check=lambda text,ok,more='':(print('ok  ' if ok else 'FAIL',text,'' if ok else more),bad.append(text) if not ok else None)
        check('no window was ever on a screen and none took the keyboard',not guard.seen,guard.seen)
    finally:
        for a in Window.all:a.end()
        ours=lambda:[a.pid for a in everyone('msedgewebview2.exe','DriftPlanner.exe') if alive(a) and work.name in told(a)];until(lambda:not ours(),6);left=ours()
        print('ok  ' if not left else 'FAIL','nothing is left running',left or '');bad.append('left running') if left else None
        for _ in range(10):
            shutil.rmtree(work,ignore_errors=True)
            if not work.exists():break
            time.sleep(.3)
    print(f'{len(bad)} failed' if bad else 'all fine',f'in {time.time()-began:.0f} s');return 1 if bad else 0

def place(screen,spot=None):
    """Where the page has to be for a screen, in the place it has in a test."""
    l,t,r,b=spot or screen[1];return (l+SHIFT,t,r+SHIFT,b)
def show(screen):l,t,r,b=screen[0];return '!show '+json.dumps(dict(x=l,y=t,w=r-l,h=b-t))
def until(f,limit=25):
    end=time.time()+limit
    while time.time()<end:
        if f():return True
        time.sleep(.03)
    return bool(f())
# The windows of the tests beside it lie in the same place, so one may be covered by another.
large=lambda state:state['states'][-1] in ('Maximized','Covered')
def shining(h):
    """Whether a person would see it: visible for Windows, and not under its veil."""
    v=c.c_int(0);c.WinDLL('dwmapi').DwmGetWindowAttribute(w.HWND(h),14,c.byref(v),4);return u.IsWindowVisible(h) and not v.value
def bright(h):
    """How many points of the window are light, of about two thousand."""
    wide,high,d=picture(h);step=max(1,wide*high//2000);return sum(max(d[k*4:k*4+3])>150 for k in range(0,wide*high,step))

def built(check,data,good):
    d=EXE.read_bytes();check('the program is small',len(d)<220_000,len(d));check('it carries the name people see in the taskbar','Drift planner'.encode('utf-16-le') in d)
    check('and the two files of Microsoft lie beside it',all((EXE.parent/n).is_file() for n in planner_host.NEEDS))
    if os.environ.get('DRIFT_PLANNER_EXE'):return
    was=os.environ.get('DRIFT_TOOLS');os.environ['DRIFT_TOOLS']=str(data)
    try:planner_host.build(data/'out');said=''
    except SystemExit as e:said=str(e)
    finally:os.environ.pop('DRIFT_TOOLS') if was is None else os.environ.update(DRIFT_TOOLS=was)
    check('without the files of Microsoft the build stops with a sentence','WebView2Loader.dll' in said,said)
def hidden_first(check,data,good):
    a=Window(data,good,'--hidden','1');r=a.wait('!ready');check('it gets ready without showing itself',r and not u.IsWindowVisible(a.h) and not a.at('!shown'),a.heard())
    check('it says which WebView2 runs, first',a.heard()[0].startswith('!runtime ') and a.heard()[0].split()[1].count('.')==3,a.heard()[:2]);check('the page speaks for itself',a.wait('{')=='{"t":"hello","v":1}',a.heard())
    s=a.ask('state');l,t,r,b=SCREENS[0][1];check('the page already has the size it will be shown in',s and round(s['w']*s['dpr'])==r-l and round(s['h']*s['dpr'])==b-t,s);check('and knows that nobody sees it yet',s['states']==['Hidden'] and not s['hidden'],s)
    check('its folders are its own, so an update can replace Drift',Path(psutil.Process(a.p.pid).cwd())==data and not any(EXE.parent in (Path(x.cwd()),*Path(x.cwd()).parents) for x in a.family()),[x.cwd() for x in a.family()])
    check('while it warms up the page may draw',until(lambda:a.ask('frames',ms=900)>2),a.ask('state'));a.ask('say',list=['warm']);check('and after that it rests',until(lambda:a.ask('frames',ms=300)==0))
    n=len(a.lines);a.tell(show(SCREENS[0]));check('then it is shown',a.wait('!shown',60,n) and u.IsWindowVisible(a.h),a.heard()[n:]);check('and draws again',until(lambda:a.ask('frames',ms=900)>2),a.ask('state'));check('it fills the screen above the taskbar',inside(a.h)==place(SCREENS[0]) and u.IsZoomed(a.h),(inside(a.h),place(SCREENS[0])))
    n=len(a.lines);a.tell('!hide');check('it hides when Drift says so',a.wait('!hidden',60,n) and not u.IsWindowVisible(a.h),a.heard()[n:]);check('the page knows',until(lambda:(s:=a.ask('state'))['hidden'] and s['states'][-1]=='Hidden',5),a.ask('state'))
    n=len(a.lines);a.tell('!close');check('and closes',a.gone(30)==0 and a.heard()[-1]=='!closed',a.heard()[n:])
def the_protocol(check,data,good):
    a=Window(data,good,'--hidden','1');a.wait('{');n=len(a.lines);a.ask('say',list=['!closed','!ready','hello',5,None,True,[1,2],['!closed'],'{"t":"do"}']);check('of the page only an object goes on, never a text or a list',[x for x in a.heard()[n:] if '"answer"' not in x and not x.startswith('!mark ')]==[],a.heard()[n:])
    odd=dict(t='do',n=1,text='two\nlines \u2028 "quoted" \\ \u0ba8\u0bbe\u0bb3\u0bc8 \U0001f33f');a.ask('say',list=[odd,{'!closed':1}]);mine=[json.loads(x) for x in a.heard()[n:] if x.startswith('{')];check('an object arrives whole, in one line',odd in mine and {'!closed':1} in mine,mine)
    check('and the other way round',a.ask('echo',text=odd['text'])==odd['text']);n=len(a.lines);a.ask('big',size=60_000);check('60 KB from the page go through',any(x.startswith('{"t":"big"') for x in a.heard()[n:]));n=len(a.lines);a.ask('big',size=66_000);check('66 KB do not',not any(x.startswith('{"t":"big"') for x in a.heard()[n:]) and any(x.startswith('!mark refused') for x in a.heard()[n:]),[x[:60] for x in a.heard()[n:]])
    a.tell(dict(t='all',topics=dict(tasks=['Water the plants '*20]*2500)));got=a.ask('heard');check('almost 1 MB to the page goes through',got and max(got)>850_000,got)
    a.tell('{this is not json');a.tell('');a.tell('!nonsense');check('a broken line does no harm',a.ask('echo',text='still here')=='still here',a.heard()[-3:])
    t=time.perf_counter();[a.ask('echo',text='x') for _ in range(50)];check('one round takes only moments',(time.perf_counter()-t)/50<.05,(time.perf_counter()-t)/50);a.end();check('Drift gone: the window goes too',a.p.returncode==0 and a.heard()[-1]=='!closed',(a.p.returncode,a.heard()[-2:]))
def the_buttons(check,data,good):
    a=Window(data,good);check('without --hidden it shows itself',a.wait('!shown'),a.heard());a.wait('{');h=a.h;check('large at first',u.IsZoomed(h) and large(a.ask('state')))
    n=len(a.lines);a.ask('say',list=['max']);check('max makes it small',until(lambda:not u.IsZoomed(h)) and 'Normal' in a.ask('state')['states'],rect(h));small=rect(h);l,t,r,b=SCREENS[0][1];check('and still within the screen',l+SHIFT<=small[0] and small[2]<=r+SHIFT and t<=small[1] and small[3]<=b,small)
    i=inside(h);full=lambda s:round(s['w']*s['dpr'])==i[2]-i[0] and round(s['h']*s['dpr'])==i[3]-i[1];until(lambda:full(a.ask('state')));s=a.ask('state');check('the page fills it to the upper edge',i[1]==small[1] and full(s),(small,i,s))
    mid=(small[1]+small[3])//2;check('its edges can be pulled',[send(h,0x84,0,spot(*p)) for p in ((small[0]+2,mid),(small[2]-3,mid),((small[0]+small[2])//2,small[3]-3),(small[2]-3,small[3]-3))]==[10,11,15,17])
    until(lambda:'WindowsForms' in named(u.ChildWindowFromPointEx(h,w.POINT(200,2),1))[0]);top=u.ChildWindowFromPointEx(h,w.POINT(200,2),1);page_=u.ChildWindowFromPointEx(h,w.POINT(200,20),1);check('the upper one too, although the page lies there','WindowsForms' in named(top)[0] and top!=h and 'Chrome' in named(page_)[0],(named(top),named(page_)))
    a.ask('say',list=['max']);check('and large again',until(lambda:u.IsZoomed(h)) and inside(h)==place(SCREENS[0]),inside(h));check('then the page reaches the edge of the screen',until(lambda:'Chrome' in named(u.ChildWindowFromPointEx(h,w.POINT(200,2),1))[0]))
    a.ask('say',list=['min']);check('min puts it into the taskbar',until(lambda:u.IsIconic(h)) and a.ask('state')['states'][-1]=='Minimized',a.ask('state'));a.tell(show(SCREENS[0]));check('Drift brings it back as it was',until(lambda:not u.IsIconic(h)) and u.IsZoomed(h) and inside(h)==place(SCREENS[0]) and large(a.ask('state')),inside(h))
    n=len(a.lines);a.ask('say',list=['close']);check('close only puts it away, ready for the next time',a.wait('!hidden',60,n) and a.p.poll() is None and not u.IsWindowVisible(h) and a.ask('state')['states'][-1]=='Hidden')
    a.tell('!show');a.wait('!shown',60,n);n=len(a.lines);u.PostMessageW(h,0x112,0xF060,0);check('so does closing it from the taskbar',a.wait('!hidden',60,n) and a.p.poll() is None,a.heard()[n:]);u.PostMessageW(h,0x10,0,0);check('but a program that wants it to end is obeyed',a.gone(30)==0)
def its_place(check,data,good):
    for bare in (0,1):
        for s in SCREENS:
            a=Window(data/f'{bare}',good,'--hidden','1',*(('--bare','1') if bare else ()));a.wait('!ready');n=len(a.lines);a.tell(show(s));a.wait('!shown',60,n);l,t,r,b=s[0 if bare else 1];name='without a taskbar' if bare else 'with a taskbar';full=rect(a.h)
            check(f'large on the screen at {s[0][0]}, {name}',inside(a.h)==(l+SHIFT,t,r+SHIFT,b-2*bare),(inside(a.h),s));check('and never a full screen window, or the notch would go',not(full[0]<=s[0][0]+SHIFT and full[1]<=s[0][1] and full[2]>=s[0][2]+SHIFT and full[3]>=s[0][3]),full);a.end()
    d=data/'0';s=SCREENS[-1];l,t,r,b=s[1];spot_=(l+100,t+80,l+1200,t+800);(d/'place.txt').write_text(' '.join(map(str,spot_))+' 0');a=Window(d,good,'--hidden','1');a.wait('!ready');a.tell(show(s));a.wait('!shown');check('it remembers size and place',rect(a.h)==(l+100+SHIFT,t+80,l+1200+SHIFT,t+800) and not u.IsZoomed(a.h),(rect(a.h),spot_))
    n=len(a.lines);a.tell(show(SCREENS[0]));a.wait('!shown',60,n);x=SCREENS[0][1][0];check('asked for on another screen it comes there, in the same size',rect(a.h)==(x+100+SHIFT,t+80,x+1200+SHIFT,t+800),rect(a.h));a.end();check('and keeps that',(d/'place.txt').read_text()==f'{x+100} {t+80} {x+1200} {t+800} 0',(d/'place.txt').read_text())
    (d/'place.txt').write_text('90000 90000 91000 90700 0');a=Window(d,good,'--hidden','1');a.wait('!ready');a.tell(show(SCREENS[0]));a.wait('!shown');l,t,r,b=SCREENS[0][1];x=rect(a.h);check('a place that is gone brings it back into sight',l+SHIFT<=x[0] and x[2]<=r+SHIFT and t<=x[1] and x[3]<=b,x);a.end()
    l,t,r,b=SCREENS[0][1];wide,high=r-l,b-t
    def stands(*v):(d/'place.txt').write_text(' '.join(map(str,v))+' 0');a=Window(d,good,'--hidden','1');a.wait('!ready');a.tell(show(SCREENS[0]));a.wait('!shown');time.sleep(.2);return a,rect(a.h)
    for name,v in (('a larger screen',(l+300,t+150,l+300+wide+80,t+150+high+70)),('a much larger one',(l+600,t+250,l+600+wide*5//4,t+250+high*7//5)),('one beside it',(r-420,t+250,r-420+wide+280,b+668)),('one that was wider',(r-500,t+80,r+400,t+680))):a,x=stands(*v);check(f'sized on {name}, it comes back with its whole upper edge and its buttons in reach',l+SHIFT-20<=x[0] and x[2]<=r+SHIFT+20 and t<=x[1] and x[3]<=b+20 and x[2]-x[0]>=700,(v,x));a.end()
    a,_=stands(l+100,t+80,l+1200,t+800);reach=lambda x:l+SHIFT-20<=x[0] and x[2]<=r+SHIFT+20 and t<=x[1] and x[3]<=b+20
    for name,f in (('in sight',lambda:0),('in the taskbar',lambda:(a.ask('say',list=['min']),until(lambda:u.IsIconic(a.h))))):u.SetWindowPos(a.h,None,l+300+SHIFT,t+150,wide+400,high+300,0x414);until(lambda:not reach(rect(a.h)));f();n=len(a.lines);a.tell(show(SCREENS[0]));a.wait('!shown',60,n);time.sleep(.3);check(f'{name} when its screen became smaller, it comes back into reach as well',reach(rect(a.h)),rect(a.h))
    a.end();half=l-7,t,l+wide//2+7,b+7;a,x=stands(*half);check('one that Windows has put into a half of the screen stays there',x==(half[0]+SHIFT,half[1],half[2]+SHIFT,half[3]),(half,x));a.end()
    if len(SCREENS)>1:
        o=SCREENS[1][1];a,_=stands(l+100,t+80,l+1200,t+800);u.SetWindowPos(a.h,None,o[0]+120+SHIFT,o[1]+150,0,0,0x15);until(lambda:rect(a.h)[0]==o[0]+120+SHIFT);a.ask('say',list=['min']);until(lambda:u.IsIconic(a.h));n=len(a.lines);a.tell(show(SCREENS[0]));a.wait('!shown',60,n);time.sleep(.3);x=rect(a.h);check('moved to another screen and put into the taskbar, it still comes to the screen that asks',not u.IsIconic(a.h) and l+SHIFT<=x[0] and x[2]<=r+SHIFT and x[2]-x[0]==1100,(x,SCREENS))
        a.ask('say',list=['min']);until(lambda:u.IsIconic(a.h));n=len(a.lines);a.tell(show(SCREENS[0]));a.wait('!shown',60,n);time.sleep(.3);check('and where it was, when that is the same one',rect(a.h)==x,(rect(a.h),x));a.end()
    (d/'place.txt').write_text('rubbish');a=Window(d,good,'--hidden','1');check('a broken note about it does no harm',a.wait('!ready') and not any(x.startswith('!failed') for x in a.heard()),a.heard())
def dark_from_the_start(check,data,good):
    slow=page(data/'page',script="{const end=performance.now()+700;while(performance.now()<end);}");a=Window(data/'data',slow);light=[];h=a.h
    while a.p.poll() is None and not a.at('!mark frame') and a.ms()<20000:
        if shining(h):light.append((a.ms(),bright(h)))
        time.sleep(.01)
    check('never white before the page has painted',len(light)>5 and max(n for _,n in light)<60,light);a.wait('!mark frame');check('and then the page is there',until(lambda:bright(h)>0,4),bright(h))
    again=[]
    for _ in range(4):
        n=len(a.lines);a.tell('!hide');a.wait('!hidden',60,n);n=len(a.lines);a.tell('!show');end=time.time()+10;seen=[]
        while time.time()<end and len(seen)<4:seen+=[bright(h)] if shining(h) else []
        a.wait('!shown',60,n);again.append(seen)
    check('nor when it comes back',all(len(x)==4 and max(x)<60 for x in again),again)
    shot=data/'one.png';a.tell(f'!shot {shot}');check('a picture of it can be taken',a.wait('!mark shot') and shot.stat().st_size>3000 and Path(str(shot)+'.window.png').stat().st_size>3000)
def shut_in(check,data,good):
    a=Window(data,good,'--hidden','1');a.wait('{');r=a.ask('out');check('nothing outside its own folder is reached',r and r['fetch']=='refused' and r['open'] and r['hosts'] and r['mic']!='allowed' and r['told']!='granted',r);check('leaving the page, windows, frames and downloads are stopped',sum(x.startswith('!mark blocked') for x in a.heard())>=3,a.heard());check('and the page is still there',a.ask('state')['version']==1)
    check('a worker from its own folder starts',a.ask('worker')=='works');ports=[x for q in [psutil.Process(a.p.pid),*a.family()] for x in calls(q) if x.status=='LISTEN' or x.raddr];check('no port is open and nobody is called',not ports,ports)
    import socket;got=[];ears=socket.socket(socket.AF_INET,socket.SOCK_DGRAM),socket.socket()
    def ear(k,f):
        try:f();got.append(k)
        except OSError:pass
    for x in ears:x.bind(('127.0.0.1',0));x.settimeout(6)
    ears[1].listen();[threading.Thread(target=ear,args=x,daemon=True).start() for x in (('udp',lambda:ears[0].recvfrom(99)),('tcp',ears[1].accept))];a.ask('rtc',udp=ears[0].getsockname()[1],tcp=ears[1].getsockname()[1],ms=4000);wild=[x for q in [psutil.Process(a.p.pid),*a.family()] for x in calls(q,'udp')];[x.close() for x in ears];check('a call to a number sends nothing out of the window either',not got and not wild,(got,wild))
    r=a.ask('region');check('a strip of the page can move the window',r and r[0]=='drag',r)
def a_new_version(check,data,good):
    p=page(data/'page');a=Window(data/'data',p,'--hidden','1');a.wait('{');a.ask('state');a.end();page(data/'page',version=2);a=Window(data/'data',p,'--hidden','1');a.wait('{');s=a.ask('state');check('after an update the new page is loaded, not the kept one',s and s['version']==2,s)
def when_parts_die(check,data,good):
    def kill(a,k):x=part(a,k);x and x.kill();return x
    a=Window(data,good,'--hidden','1');a.wait('{')
    # With a busy graphics card a killed browser part hangs on to its last thread for a minute or more. That may not keep the news back.
    for k,said,limit in (('renderer','!failed page',60),('','!failed browser',8)):
        n=len(a.lines);kill(a,k);check(f'{k or "browser"} killed: it says so and starts again',a.wait(said,limit,n) and a.wait('{"t":"hello"',60,n) and a.p.poll() is None,a.heard()[n:]);check('and works',a.ask('echo',text='x')=='x')
    a.end();a=Window(data/'more',good,'--hidden','1');a.wait('{');n=len(a.lines);kill(a,'gpu-process');check('graphics killed: it says so soon',a.wait('!failed graphics',15,n),a.heard()[n:]);check('and the page works again',until(lambda:a.ask('echo',2,text='x')=='x',40) and a.p.poll() is None,a.heard()[n:]);a.end()
    a=Window(data/'again',good,'--hidden','1');a.wait('{');n=len(a.lines);until(lambda:kill(a,'') and a.wait('!failed browser',8,n) and a.wait('{"t":"hello"',30,n) and False or a.p.poll() is not None,60)
    check('again and again: it gives up, when nobody is looking',a.gone(5)==4 and sum(x.startswith('!failed ') for x in a.heard())==3,(a.p.poll(),a.heard()[n:]))
def a_page_that_says_nothing(check,data,good):
    mute=page(data/'page',ready=False);a=Window(data/'data',mute,'--hidden','1','--patience','2500');check('hidden: it gives up and says why',a.gone(60)==4 and '!failed start' in a.heard(),a.heard())
    a=Window(data/'data',mute,'--patience','2500');a.wait('!failed start');h=a.h;names=lambda:{named(x)[1]:x for x in children(h) if u.IsWindowVisible(x)};check('in sight: it says it to the person',until(lambda:{'Try again','Close','The planner could not open'}<=set(names())) and a.p.poll() is None,names())
    a.tell(f'!shot {data/"sorry.png"}');a.wait('!mark shot');shutil.copy(str(data/'sorry.png')+'.window.png',KEEP/'sorry.png') if KEEP else None
    check('and it can still be moved',send(h,0x84,0,spot(inside(h)[0]+300,inside(h)[1]+20))==2);n=len(a.lines);page(data/'page');send(names()['Try again'],0xF5);check('Try again works',a.wait('!ready',60,n) and until(lambda:'Try again' not in names()) and a.ask('state')['version']==1,a.heard()[n:]);a.end()
    page(data/'page',ready=False);a=Window(data/'data',mute,'--patience','2500');a.wait('!failed start');h=a.h;until(lambda:'Close' in names());send(names()['Close'],0xF5);check('Close ends it, so the next time starts anew',a.gone(30)==4,a.heard())
def a_page_that_hangs(check,data,good):
    a=Window(data,good,'--patience','3000');a.wait('!shown');a.wait('{');n=len(a.lines);a.tell(dict(ask='hang',n=0,ms=5000));time.sleep(.2);check('busy for a while is not a fault',a.ask('echo',text='x')=='x' and not any(x.startswith('!failed') for x in a.heard()[n:]),a.heard()[n:]);a.tell(dict(ask='hang',n=0,ms=600000));check('a page that hangs is started again',a.wait('!failed page',60,n) and a.wait('{"t":"hello"',60,n) and a.ask('echo',text='x')=='x' and large(a.ask('state')),a.heard()[n:])
def a_browser_that_says_nothing(check,data,good):
    """Its browser part starts and is held at once, so it never answers."""
    a=Window(data,good);held=set();go=[1];most=[0];names=lambda:{named(x)[1]:x for x in children(a.h) if u.IsWindowVisible(x)}
    def hold():
        while go:
            for x in a.family():
                if x.pid not in held:
                    try:x.suspend();held.add(x.pid)
                    except psutil.Error:pass
            time.sleep(.004)
    k=threading.Thread(target=hold,daemon=True);k.start();check('after half a minute the person is told',until(lambda:'Try again' in names(),45),(a.heard(),len(held)));check('and nothing of it stays behind',until(lambda:not[x for x in a.family() if alive(x)],5) and not until(lambda:[x for x in a.family() if alive(x)],4) and len(held)<=10,(len(held),a.family()));go.clear();k.join();n=len(a.lines)
    if 'Try again' in names():send(names()['Try again'],0xF5);check('Try again works',a.wait('!ready',60,n) and until(lambda:'Try again' not in names()) and a.ask('echo',text='x')=='x',a.heard()[n:])
    a.end()
def the_last_words(check,data,good):
    # With a busy graphics card the browser part may hold the window until its four seconds are over, and then there is no !closed. The code says how it ended.
    p=page(data/'page',script="chrome.webview.addEventListener('message',e=>{if(e.data.window==='Hidden')chrome.webview.postMessage({t:'do',n:1,do:'journal.set'})})")
    for k,(who,end) in enumerate((('Drift',lambda a:a.tell('!close')),('another program',lambda a:u.PostMessageW(a.h,0x10,0,0)))):
        a=Window(data/str(k),p);a.wait('!shown');a.wait('{"t":"hello"');n=len(a.lines);end(a);t=a.ms();check(f'when {who} ends it, the page may still send what was written',a.gone(30)==0 and any('journal.set' in x for x in a.heard()[n:]),(a.p.poll(),a.heard()[n:]));print(f'     {a.lines[-1][0]-t} ms until it was gone')
    a=Window(data/'hangs',p);a.wait('!shown');a.wait('{"t":"hello"');a.tell(dict(ask='hang',n=0,ms=600000));time.sleep(.3);t=time.time();a.tell('!close');check('a page that hangs does not hold it up',a.gone(30) is not None and time.time()-t<7,(a.p.poll(),time.time()-t))
def a_window_that_freezes(check,data,good):
    """With its browser part held, every call from the window waits for an answer that never comes."""
    for how,end in (('told to end',lambda a:a.tell('!close')),('left by Drift',lambda a:a.p.stdin.close())):
        a=Window(data/how,good,'--hidden','1');a.wait('{');a.ask('say',list=['warm']);time.sleep(.5);all_=a.family();part(a,'').suspend();n=len(a.lines);a.tell(show(SCREENS[0]));stuck=not a.wait('!shown',3,n);t=time.time();end(a);check(f'frozen and {how}, it goes all the same',a.gone(8) is not None and until(lambda:not any(alive(x) for x in all_),5),(stuck,a.p.poll(),a.heard()[n:]));check('it was really frozen',stuck);a.p.kill()
    for how,more in (('nobody sees it',('--hidden','1')),('it is in sight',())):
        a=Window(data/str(len(more)),good,*more,'--patience','4000');ok=a.wait('!mark controller');part(a,'').suspend();check(f'frozen before the page is there, while {how}: it goes, or says it',ok and until(lambda:a.p.poll() is not None or more==() and any(named(x)[1]=='Try again' and u.IsWindowVisible(x) for x in children(a.h)),20),(a.p.poll(),a.heard()))
        if not more:n=len(a.lines);b=next((x for x in children(a.h) if named(x)[1]=='Try again'),0);u.PostMessageW(b,0xF5,0,0);check('and then Try again works, although the frozen one is still there',a.wait('!ready',30,n) and a.ask('echo',9,text='x')=='x',a.heard()[n:])
        a.p.kill()
    a=Window(data/'sight',good,'--patience','3000');a.wait('!shown');a.wait('{');a.ask('state');part(a,'').suspend();n=len(a.lines);check('frozen while somebody looks at it, it starts again by itself',a.wait('{"t":"hello"',40,n) and a.ask('echo',9,text='x')=='x',a.heard()[n:]);a.p.kill()
def put_away_at_once(check,data,good):
    a=Window(data,good,'--hidden','1');a.wait('{');n=len(a.lines);a.tell(show(SCREENS[0]));a.tell('!hide');a.wait('!hidden',60,n);check('put away while it still comes, it says both, or Drift would wait for it',[x for x in a.heard()[n:] if x in ('!shown','!hidden')]==['!shown','!hidden'] and not u.IsWindowVisible(a.h),a.heard()[n:]);a.end()
def no_webview2(check,data,good):a=Window(data,good,'--hidden','1',env=dict(WEBVIEW2_BROWSER_EXECUTABLE_FOLDER=str(data/'none')));check('without WebView2 it says so and ends, before any window',a.gone(30)==3 and a.heard()==['!missing webview2'],(a.p.poll(),a.heard()))
def two_starts(check,data,good):
    a=Window(data,good,'--hidden','1');a.wait('{');b=Window(data,good,'--hidden','1');check('a second window for the same folder steps back',b.gone(60)==4 and b.heard()[-1]=='!failed busy',(b.p.poll(),b.heard()));check('and the first one goes on',a.ask('echo',text='x')=='x')
    b=Window(data,good,'--hidden','1');b.wait('!runtime');a.tell('!close');check('one that is just leaving is waited for',b.wait('{') and not any(x.startswith('!failed') for x in b.heard()),b.heard());b.p.kill();c_=Window(data,good,'--hidden','1');check('and after a crash it starts at once',c_.wait('{') and not any(x.startswith('!failed') for x in c_.heard()),c_.heard());c_.end();a=Window(data,good,'--hidden','1');a.wait('{');check('spare folders do not pile up',a.at('!mark spare') or until(lambda:not list(data.glob('web-*'))),list(data.glob('web*')))
def killed(check,data,good):
    a=Window(data,good,'--hidden','1');a.wait('{');all=a.family();a.p.kill();check('killed, it takes everything it started with it',len(all)>3 and until(lambda:not any(alive(x) for x in all)),all)
    p=subprocess.run([str(EXE)],capture_output=True,timeout=20);check('started by hand it does nothing',p.returncode==4 and not p.stdout,(p.returncode,p.stdout))
def the_fast_chip(check,data,good):
    for battery in '01':
        a=Window(data/battery,good,'--hidden','1','--battery',battery);a.wait('{');line=next(x for x in a.family() if x.name()=='msedgewebview2.exe' and not any('--type=' in y for y in x.cmdline())).cmdline();check('the fast graphics chip is '+('left alone on battery' if battery=='1' else 'asked for on mains'),('--force-high-performance-gpu' in line)==(battery=='0'),line);a.end()
def behind_another(check,data,good):
    a=Window(data,good);a.wait('{');h=a.h;check('seen at first',a.ask('state')['states'][-1]=='Maximized');l,t,r,b=inside(h);n=len(a.lines);other=u.CreateWindowExW(0x08000000,'STATIC','',0x90000000,l,t,r-l,b-t,None,None,None,None)
    try:
        u.SetWindowPos(other,None,0,0,0,0,0x13);check('behind another window the page is told to rest',until(lambda:a.ask('state')['states'][-1]=='Covered'),a.ask('state')['states']);u.SetWindowPos(other,None,l,t,(r-l)//2,b-t,0x14);check('and to go on when a part of it shows',until(lambda:a.ask('state')['states'][-1]=='Maximized'),a.ask('state')['states'])
    finally:u.DestroyWindow(other)
def as_people_get_it(check,data,good):
    # Hidden and never shown, so without the rules for a test: what the taskbar will find.
    a=Window(data,good,'--hidden','1',test=False);a.wait('{');h=a.h;more=u.GetWindowLongPtrW(h,-20);check('a button of its own in the taskbar',more&0x40000 and not u.GetWindow(h,4) and not more&0x08000080,hex(more));check('named',named(h)[1]=='Drift planner');big,small=(send(h,0x7F,k) for k in (1,0));check('with an icon in both sizes',big and small and big!=small,(big,small));style=u.GetWindowLongPtrW(h,-16);check('Windows can snap it, move it and make it large',style&0xCF0000==0xCF0000,hex(style))
    import pythoncom,pywintypes;from win32com.propsys import propsys,pscon;pythoncom.CoInitialize();s=propsys.SHGetPropertyStoreForWindow(h);key=pywintypes.IID('{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}');check('it stands for itself, and cannot be pinned without Drift',(s.GetValue((key,5)).GetValue(),s.GetValue((key,9)).GetValue())==('Drift.Planner',True));del s
    check('hidden it may still warm up',until(lambda:a.ask('frames',ms=900)>2),a.ask('state'));a.ask('say',list=['warm']);check('and then rests',until(lambda:a.ask('frames',ms=300)==0));a.tell('!shot '+str(data/'no.png'));a.ask('echo',text='x');check('pictures are only for tests',not (data/'no.png').exists());a.tell('!close');check('and it ends well',a.gone(30)==0,a.p.poll())
def the_keyboard(check,data,good):
    if not APART:return check('left out: only on a desktop of its own',True)
    p=page(data/'page',script="addEventListener('keydown',e=>chrome.webview.postMessage({t:'key',key:e.key}))");a=Window(data/'data',p,'--hidden','1','--keys','1');a.wait('{');h=a.h;check('hidden, the page has no keyboard',not a.ask('state')['focus']);a.tell(show(SCREENS[0]));a.wait('!shown');check('shown, it has it at once',until(lambda:a.ask('state')['focus']))
    a.ask('type');time.sleep(.4);i=Focus(size=c.sizeof(Focus));u.GetGUIThreadInfo(u.GetWindowThreadProcessId(h,None),c.byref(i));[u.PostMessageW(i.focus,0x102,ord(x),1) for x in 'milk'];check('typing writes',until(lambda:a.ask('type')=='milk'),(named(i.focus),a.ask('type')))
    l,t,_,_=inside(h);at=lambda x,y:u.WindowFromPoint(w.POINT(l+x,t+y));hit=lambda x,y:send(at(x,y),0x84,0,spot(l+x,t+y));check('the strip above is a title bar, its buttons and the page are not',[hit(400,20),hit(1900,20),hit(400,300)]==[2,1,1],[hit(400,20),hit(1900,20),hit(400,300)])
    u.PostMessageW(at(400,20),0xA3,2,spot(l+400,t+20));check('two clicks on it change the size',until(lambda:not u.IsZoomed(h)));edge=lambda:u.ChildWindowFromPointEx(h,w.POINT(300,2),1);until(lambda:'WindowsForms' in named(edge())[0]);u.PostMessageW(edge(),0x201,1,spot(300,2))
    def sizing():j=Focus(size=c.sizeof(Focus));u.GetGUIThreadInfo(u.GetWindowThreadProcessId(h,None),c.byref(j));return j.flags&2 and j.move==h
    check('pressing the upper edge begins to size the window',until(sizing));u.PostMessageW(h,0x202,0,spot(300,2));check('and letting go ends it',until(lambda:not sizing()))
    def pressed(x,y):
        """A press with the right button on the page, and the menu that comes, as its size and its entries."""
        k=len(a.lines);to=at(x,y);r=rect(to);[(u.PostMessageW(to,m,p_,spot(l+x-r[0],t+y-r[1])),time.sleep(.05)) for m,p_ in ((0x200,0),(0x204,2),(0x205,0))];seen=lambda:[y for x_ in a.family() for y,_ in windows({x_.pid}) if u.IsWindowVisible(y) and named(y)[0].startswith('Chrome_WidgetWin') and u.GetWindowLongPtrW(y,-16)&0x80000000]
        until(seen,4);w_=seen();m=next((x_.split()[2] for x_ in a.heard()[k:] if x_.startswith('!mark menu ')),'');size=[rect(y) for y in w_]
        if w_:u.PostMessageW(w_[0],0x100,0x1B,1);until(lambda:not seen(),4)
        return size,m
    l,t,_,_=inside(h);a.tell("!clicked document.getElementById('field').setAttribute('lang','en')");l_=a.ask('spot',id='field');size,menu=pressed(l_[0]+20,l_[1]+20);check('the right button on a text gives the menu for writing',size and {'undo','cut','copy','paste','selectAll'}<=set(menu.split(',')),(size,menu));check('and nothing in it but that',menu and set(menu.split(','))<=set('spellcheck undo redo cut copy paste selectAll'.split()),menu);size,menu=pressed(60,300);check('beside a text there is none',not size and not menu,(size,menu))
    n=len(a.lines);u.PostMessageW(i.focus,0x104,0x73,1<<29|1);check('Alt+F4 puts it away',a.wait('!hidden',60,n),a.heard()[n:]);a.tell('!show');a.wait('!shown',60,n);check('and it comes back in the same size, with the keyboard',until(lambda:a.ask('state')['focus']) and not u.IsZoomed(h))
def from_the_taskbar(check,data,good):
    """Without the rules for a test, because there Windows shows a window in another way."""
    if not APART:return check('left out: only on a desktop of its own',True)
    data.mkdir();l,t,_,_=SCREENS[0][1];(data/'place.txt').write_text(f'{l+100} {t+80} {l+1200} {t+800} 0');a=Window(data,good,'--hidden','1','--keys','1',test=False);a.wait('!ready');h=a.h
    def shown(k):n=len(a.lines);a.tell(show(SCREENS[k]));a.wait('!shown',30,n);time.sleep(.3);return not u.IsIconic(h) and shining(h) and rect(h)
    def down():a.ask('say',list=['min']);return until(lambda:u.IsIconic(h))
    x=shown(0);check('it opens where it was',x==(l+100,t+80,l+1200,t+800),x);down();n=len(a.lines);u.PostMessageW(h,0x112,0xF060,0);a.wait('!hidden',30,n);y=shown(0);check('closed from the taskbar, it is there again when it is asked for',y==x,y);down();check('and so is one that was only put there',(y:=shown(0))==x,y)
    if len(SCREENS)>1:down();p,q=SCREENS[1][1][:2];y=shown(1);check('also on another screen',y==(p+100,q+80,p+1200,q+800),y);down();y=shown(0);check('and back',y==x,y)
    a.end()
def apart():
    import win32service,win32process,win32con,win32event,win32api,msvcrt
    desk=win32service.CreateDesktop('DriftPlannerTest',0,win32con.GENERIC_ALL,None);me=win32api.GetCurrentProcess();s=win32process.STARTUPINFO();s.lpDesktop='winsta0\\DriftPlannerTest';s.dwFlags=win32con.STARTF_USESTDHANDLES
    s.hStdOutput=s.hStdError=win32api.DuplicateHandle(me,msvcrt.get_osfhandle(1),me,0,True,win32con.DUPLICATE_SAME_ACCESS);sys.stdout.flush();os.environ['DRIFT_APART']='1'
    p,_,_,_=win32process.CreateProcess(None,subprocess.list2cmdline([sys.executable,'-u',str(Path(__file__).resolve()),*sys.argv[1:]]),None,None,True,win32con.CREATE_NO_WINDOW,None,None,s);win32event.WaitForSingleObject(p,win32event.INFINITE);return win32process.GetExitCodeProcess(p)
CASES=[built,hidden_first,the_protocol,the_buttons,its_place,dark_from_the_start,shut_in,a_new_version,when_parts_die,a_page_that_says_nothing,a_page_that_hangs,a_browser_that_says_nothing,the_last_words,a_window_that_freezes,put_away_at_once,no_webview2,two_starts,killed,the_fast_chip,behind_another,as_people_get_it,the_keyboard,from_the_taskbar]
ALONE=[behind_another]
EXE=None;APART='DRIFT_APART' in os.environ;KEEP=Path(os.environ['DRIFT_KEEP']) if os.environ.get('DRIFT_KEEP') else None
if __name__=='__main__':
    want=[a for a in sys.argv[1:] if a!='--here'];sys.exit(main(' '.join(want)) if APART or '--here' in sys.argv else apart())
