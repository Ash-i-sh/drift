"""Full update test: a small installed copy finds a release, downloads, verifies and replaces itself.
A local server stands in for GitHub. Nothing outside a temporary folder is touched."""
import sys;sys.path.insert(0,'app')
import os,updates,tempfile,threading,json,zipfile,hashlib,shutil,subprocess,time,http.server
from pathlib import Path
tmp=Path(tempfile.mkdtemp(prefix='drift update '));bad=[]
def check(text,ok):print('ok  ' if ok else 'FAIL',text);None if ok else bad.append(text)
# A pretend app: the real Python runtime plus updates.py. Drift.exe is a copy of cmd's 'where', which exits at once.
def make(root,version):
    run=root/'runtime';run.mkdir(parents=True)
    for f in (Path(os.environ.get('DRIFT_TOOLS','toolchain'))/'py').iterdir():
        if f.is_file() and f.suffix in ('.dll','.zip','.pyd','.exe','._pth'):shutil.copy(f,run)
    (run/'python312._pth').write_text('python312.zip\n.\n');shutil.copy('app/updates.py',run)
    (run/'channel.json').write_text(json.dumps(dict(version=version,repo='someone/drift')));(run/f'only-{version}.txt').write_text(version);shutil.copy('C:/Windows/System32/where.exe',root/'Drift.exe')
old=tmp/'My Apps/Drift';make(old,'2.1.0');new=tmp/'build/Drift';make(new,'2.2.0')
(old/'runtime/DriftData').mkdir();(old/'runtime/DriftData/mine.txt').write_text('keep me');(old/'notes of mine.txt').write_text('also mine')
pack=tmp/updates.package()
with zipfile.ZipFile(pack,'w',zipfile.ZIP_DEFLATED) as z:
    for f in new.rglob('*'):
        if f.is_file():z.write(f,'Drift/'+f.relative_to(new).as_posix())
data=pack.read_bytes();sha=hashlib.sha256(data).hexdigest()
class Web(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        out=data if self.path.endswith('.zip') else json.dumps(dict(tag_name='v2.2.0',body='## Notes\n- Faster start',assets=[dict(name=updates.package(),size=len(data),digest='sha256:'+sha,browser_download_url=f'http://127.0.0.1:{port}/d/{updates.package()}')])).encode()
        self.send_response(200);self.send_header('Content-Length',str(len(out)));self.end_headers();self.wfile.write(out)
web=http.server.ThreadingHTTPServer(('127.0.0.1',0),Web);port=web.server_port;threading.Thread(target=web.serve_forever,daemon=True).start()
for url,ok in (('https://github.com/a/b',1),('http://github.com/a/b',0),('https://github.com.evil.test/x',0),('https://evil.test/github.com',0),('https://x@github.com/a',0)):check(f'address rule: {url}',updates.allowed(url)==bool(ok))
check('2.10 is newer than 2.9',updates.newer('v2.10.0','2.9.9') and not updates.newer('2.1','2.1.0') and not updates.newer('2.0.9','2.1.0'))
real=updates.connect;from urllib.request import urlopen
updates.connect=lambda url,timeout=20:urlopen(url.replace('https://api.github.com',f'http://127.0.0.1:{port}'),timeout=timeout)
r=updates.latest('someone/drift','2.1.0');check('finds the new release',r and r['version']=='2.2.0' and r['notes']=='Notes' and r['sha']==sha);check('ignores the same version',updates.latest('someone/drift','2.2.0') is None)
try:updates.download({**r,'sha':'0'*64},tmp/'u1');check('wrong checksum is refused',False)
except ValueError as ex:check('wrong checksum is refused',not (tmp/'u1/new').exists())
try:updates.download({**r,'sha':''},tmp/'u1');check('missing checksum is refused',False)
except ValueError:check('missing checksum is refused',True)
evil=tmp/'evil.zip'
with zipfile.ZipFile(evil,'w') as z:z.writestr('../../escape.txt','x')
try:updates.members(zipfile.ZipFile(evil));check('unsafe archive is refused',False)
except ValueError:check('unsafe archive is refused',True)
seen=[];stage=updates.download(r,tmp/'data/updates/2.2.0',seen.append);check('downloads with progress',seen[-1]==1 and len(seen)>2)
# Drift itself is still open while the helper starts, so its files are in use.
app=subprocess.Popen([str(old/'runtime/pythonw.exe'),'-c','import time;time.sleep(2.5)'],cwd=str(old/'runtime'))
real_pid=updates.os.getpid;updates.os.getpid=lambda:app.pid;t=time.time();updates.begin(stage,old);updates.os.getpid=real_pid
result=tmp/'data/updates/result.json'
while not result.exists() and time.time()-t<60:time.sleep(.1)
check(f'swaps after Drift closes ({time.time()-t:.1f} s)',result.exists() and json.loads(result.read_text())['ok'] and time.time()-t>2)
time.sleep(1);check('new version is in place',(old/'runtime/only-2.2.0.txt').exists() and json.loads((old/'runtime/channel.json').read_text())['version']=='2.2.0')
check('old files are gone',not (old/'runtime/only-2.1.0.txt').exists() and not list(old.glob('*.old')));check('personal files survive',(old/'runtime/DriftData/mine.txt').read_text()=='keep me' and (old/'notes of mine.txt').exists())
# Failure: one file stays locked, so everything must go back.
lock=subprocess.Popen([str(old/'runtime/pythonw.exe'),'-c','import time;time.sleep(30)'],cwd=str(old/'runtime'));time.sleep(.6)
ok=updates.swap(stage,old,3);lock.kill();lock.wait();check('a blocked update rolls back',not ok and (old/'runtime/only-2.2.0.txt').exists() and (old/'Drift.exe').exists() and not list(old.glob('*.old')))
mark=list(old.rglob('*'));check('no Mark of the Web on new files, so Windows shows no prompt',not any(Path(str(f)+':Zone.Identifier').exists() for f in mark if f.is_file()))
# Drift itself: when it may do that by itself, and what comes back afterwards. Nothing is installed here.
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path.insert(0,'build')
from film import Film,finish
import updater,types
f=Film(size=(500,284));h=f.h;U=h.updater;P=h.planner;began=[];updater.updates.home=lambda:old;updater.updates.begin=lambda *a:began.append(a);updater.QApplication=types.SimpleNamespace(quit=lambda:began.append('quit'))
def alone(idle=250):began.clear();U.state='staged';U.start=0;U.repo='someone/drift';h.idle=idle;h.o.update(updates='Automatic',checkedAt=time.time(),themeSync=False);U.tick(time.time());return began[-1:]==['quit']
P.shown=True;check('nothing is installed while the planner is open',not alone() and U.busy());check('but one that was only left open does not keep it back for ever',alone(1900));P.shown=False;P.wish={},None,f.i.scr;check('nor while it is on its way',not alone() and U.busy());P.wish=None;h.rest(600);check('nor while somebody rests',U.busy() and not alone());h.rested();check('but it is when nobody is there',not U.busy() and alone())
opened=[];h.openday=lambda *a:opened.append(a)
def after(shown):
    U.folder.mkdir(parents=True,exist_ok=True);P.shown=shown;U.state='staged';U.install();P.shown=False;U.welcome()
    while U.folder.exists():time.sleep(.02)   # It is cleared away in the background.
    return len(opened)
check('the planner stays closed when it was',after(False)==0);again=after(True);U.welcome();check('and comes back, once, when it was open',(again,len(opened))==(1,1))
web.shutdown();shutil.rmtree(tmp,ignore_errors=True);print('FAILED' if bad else 'All update checks passed');finish(bool(bad))
