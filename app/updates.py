"""Updates from the project's GitHub releases.

Checks on a timer, offers a newer release in the second notch, and replaces the app in place when you
accept. Files come over HTTPS from GitHub only and must match the SHA-256 that GitHub publishes for them.
The old files stay until the new ones are in place, so a failed update leaves the app as it was.

This file also runs on its own, from the new version's folder, to swap the files once Drift has closed."""
import sys,os,json,re,time,shutil,hashlib,zipfile,subprocess
from pathlib import Path
WIN=os.name=='nt'
HERE=Path(__file__).resolve().parent
HOSTS={'api.github.com','github.com','raw.githubusercontent.com','objects.githubusercontent.com','release-assets.githubusercontent.com','codeload.github.com'}
BIGGEST=600_000_000
def channel():
    """Version of this copy, and the repository it follows as 'owner/name'."""
    try:d=json.loads((HERE/'channel.json').read_text('utf-8-sig'))
    except (OSError,ValueError):d={}
    repo=str(d.get('repo') or '');return str(d.get('version') or '0'),repo if re.fullmatch(r'[\w.-]+/[\w.-]+',repo) else ''
def number(text):
    """'v2.10.1' as (2,10,1), so 2.10 is newer than 2.9."""
    found=re.findall(r'\d+',str(text or '').split('-')[0].split('+')[0]);return tuple(map(int,found[:4])) or (0,)
def newer(a,b):
    a,b=number(a),number(b);n=max(len(a),len(b));return a+(0,)*(n-len(a))>b+(0,)*(n-len(b))
def allowed(url):
    from urllib.parse import urlsplit
    at=urlsplit(url);return at.scheme=='https' and at.hostname in HOSTS and not at.username
def dial(at,timeout=20,source=None,gap=.3):
    """Connect to the first address that answers. GitHub has several, and where one is dead the next gets its turn after a moment."""
    import socket,select
    rows=socket.getaddrinfo(*at,type=socket.SOCK_STREAM);tries=[];end=time.monotonic()+timeout;why=None
    try:
        while (rows or tries) and time.monotonic()<end:
            if rows:
                family,kind,proto,_,to=rows.pop(0);s=socket.socket(family,kind,proto);tries.append(s);s.setblocking(False)
                try:s.connect(to)
                except BlockingIOError:pass
                except OSError as e:why=e;tries.remove(s);s.close();continue
            _,good,failed=select.select([],tries,tries,min(gap,end-time.monotonic()) if rows else max(0,end-time.monotonic()))
            for s in {*good,*failed}:
                tries.remove(s);code=s.getsockopt(socket.SOL_SOCKET,socket.SO_ERROR)
                if code or s in failed:why=OSError(code,'Could not connect');s.close();continue
                s.settimeout(timeout);return s
    finally:
        for s in tries:s.close()
    raise why or TimeoutError('No answer')
def connect(url,timeout=20):
    """Open a GitHub address. Redirects may only lead to another GitHub address."""
    from urllib.request import Request,build_opener,HTTPRedirectHandler,HTTPSHandler
    from http.client import HTTPSConnection
    from urllib.error import URLError
    class Guard(HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,new):
            if not allowed(new):raise URLError('Redirected away from GitHub')
            return super().redirect_request(req,fp,code,msg,headers,new)
    class Line(HTTPSConnection):
        def __init__(self,*a,**k):super().__init__(*a,**k);self._create_connection=dial
    class Secure(HTTPSHandler):
        def https_open(self,req):return self.do_open(Line,req,context=self._context)
    if not allowed(url):raise URLError('Not a GitHub address')
    return build_opener(Guard,Secure).open(Request(url,headers={'User-Agent':'DriftDesktop','Accept':'application/vnd.github+json, */*'}),timeout=timeout)
def fetch(url,limit):
    with connect(url) as r:data=r.read(limit+1)
    if len(data)>limit:raise ValueError('File is larger than expected')
    return data
def package():
    """Release file for this computer."""
    import platform
    if WIN:return 'Drift-Windows-x64.zip'
    return 'Drift-Apple-Silicon.zip' if platform.machine()=='arm64' else 'Drift-Intel.zip'
def store_managed():
    """Whether this build is maintained by the Microsoft Store."""
    return WIN and (HERE/'store-managed').is_file()

def packaged():
    """Whether this is an installed or unzipped copy for Windows, not the source."""
    return WIN and HERE.name=='runtime' and (HERE.parent/'Drift.exe').is_file()
def home():
    """Folder that holds the installed app, or None when it runs from source or cannot be changed."""
    if store_managed():return None
    if WIN:spot=HERE.parent if HERE.name=='runtime' and (HERE.parent/'Drift.exe').is_file() else None
    else:spot=HERE.parent.parent if HERE.name=='Resources' and HERE.parent.parent.suffix=='.app' else None
    if not spot:return None
    try:
        probe=spot/'.drift-write-test';probe.write_text('');probe.unlink();return spot
    except OSError:return None
def latest(repo,version):
    """The newest release when it is newer than this copy."""
    d=json.loads(fetch(f'https://api.github.com/repos/{repo}/releases/latest',2_000_000));tag=str(d.get('tag_name') or '')
    if d.get('draft') or d.get('prerelease') or not newer(tag,version):return None
    notes=[re.sub(r'^[\s#*>-]+|[*_`]','',a).strip() for a in str(d.get('body') or '').splitlines()]
    out=dict(version='.'.join(map(str,number(tag))),notes=next((a for a in notes if a),''),page=f'https://github.com/{repo}/releases/latest',url='',sha='',size=0)
    for a in d.get('assets') or []:
        if a.get('name')==package():
            digest=str(a.get('digest') or '');out.update(url=str(a.get('browser_download_url') or ''),size=int(a.get('size') or 0),sha=digest[7:].lower() if digest.startswith('sha256:') else '')
    return out
def members(z,most=20000,total=2_000_000_000):
    """Names in an archive, refusing anything that would land outside its folder."""
    rows=z.infolist()
    if len(rows)>most or sum(a.file_size for a in rows)>total:raise ValueError('Archive is too large')
    for a in rows:
        name=a.filename.replace('\\','/')
        if name.startswith('/') or ':' in name or '..' in name.split('/'):raise ValueError('Unsafe path in archive')
    return rows
def download(release,folder,progress=lambda k:None):
    """Fetch, verify and unpack a release. Returns the unpacked app folder."""
    if not release['url'] or not release['sha'] or not 0<release['size']<=BIGGEST:raise ValueError('This release has no verified package for this computer')
    shutil.rmtree(folder,ignore_errors=True);folder.mkdir(parents=True);file=folder/'package.zip';seen=0;digest=hashlib.sha256()
    with connect(release['url']) as r,file.open('wb') as out:
        while chunk:=r.read(262144):
            seen+=len(chunk)
            if seen>release['size']:raise ValueError('Download is larger than announced')
            digest.update(chunk);out.write(chunk);progress(.9*seen/release['size'])
    if digest.hexdigest()!=release['sha']:file.unlink();raise ValueError('The download does not match its checksum')
    stage=folder/'new'
    with zipfile.ZipFile(file) as z:
        members(z)
        if WIN:z.extractall(stage)
    if not WIN:subprocess.run(['/usr/bin/ditto','-xk',str(file),str(stage)],check=True)
    file.unlink();progress(1.)
    spot=stage/('Drift' if WIN else 'Drift.app')
    if not (spot/('Drift.exe' if WIN else 'Contents/MacOS/Drift')).is_file():raise ValueError('The package is incomplete')
    return spot
def python(app):return app/'runtime/pythonw.exe' if WIN else app/'Contents/Resources/python/bin/python3.12'
def script(app):return (app/'runtime' if WIN else app/'Contents/Resources')/'updates.py'
def begin(stage,target):
    """Start the new version's copy of this file. It waits for Drift to close, then swaps the files."""
    flags=dict(creationflags=0x00000008|0x00000200) if WIN else dict(start_new_session=True)
    subprocess.Popen([str(python(stage)),'-B',str(script(stage)),'swap',str(stage),str(target),str(os.getpid())],cwd=str(stage.parent),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True,**flags)
def wait(pid,seconds=40):
    if WIN:
        import ctypes as c
        k=c.windll.kernel32;k.OpenProcess.restype=c.c_void_p;h=k.OpenProcess(0x00100000,False,pid)
        if h:k.WaitForSingleObject(c.c_void_p(h),int(seconds*1000));k.CloseHandle(c.c_void_p(h))
        return
    end=time.time()+seconds
    while time.time()<end:
        try:os.kill(pid,0)
        except OSError:return
        time.sleep(.2)
def patient(fn,tries=40):
    """Virus scanners can hold a file for a moment."""
    for n in range(tries):
        try:return fn()
        except OSError:
            if n==tries-1:raise
            time.sleep(.25)
def swap(stage,target,tries=40):
    """Put the new files in place. Everything is put back if one step fails."""
    moved,made=[],[]
    try:
        for new in sorted(stage.iterdir()):
            to=target/new.name;old=target/(new.name+'.old')
            if old.exists():patient(lambda:shutil.rmtree(old) if old.is_dir() else old.unlink(),tries)
            if to.exists():patient(lambda:to.rename(old),tries);moved.append((old,to))
            made.append(to)
            shutil.copytree(new,to,symlinks=True) if new.is_dir() else shutil.copy2(new,to)
        for old,to in moved:
            if (old/'DriftData').is_dir():shutil.copytree(old/'DriftData',to/'DriftData',dirs_exist_ok=True)
    except OSError:
        for to in made:shutil.rmtree(to,ignore_errors=True) if to.is_dir() else to.unlink(missing_ok=True)
        for old,to in moved:patient(lambda:old.rename(to),tries)
        return False
    tidy(target)
    refresh_installed_version(target)
    return True

def refresh_installed_version(target):
    """The incoming runtime runs swap. Only update Setup's entry for this exact folder."""
    if not WIN or not (target/'Drift.install').is_file() or not (target/'Uninstall.exe').is_file():
        return
    import winreg
    key=r'Software\Microsoft\Windows\CurrentVersion\Uninstall\Drift'
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key,0,
                            winreg.KEY_QUERY_VALUE|winreg.KEY_SET_VALUE|winreg.KEY_WOW64_64KEY) as entry:
            if Path(winreg.QueryValueEx(entry,'InstallLocation')[0]).resolve()!=target.resolve():
                return
            version=json.loads((target/'runtime/channel.json').read_text('utf-8-sig'))['version']
            if isinstance(version,str) and re.fullmatch(r'\d+\.\d+\.\d+',version):
                winreg.SetValueEx(entry,'DisplayVersion',0,winreg.REG_SZ,version)
    except (OSError,ValueError,KeyError,TypeError):
        # Registry access is optional. The files have already been swapped successfully.
        pass

def tidy(target):
    for old in target.glob('*.old'):
        if old.stem in ('runtime','Contents','Drift.exe') or (target/old.stem).exists():shutil.rmtree(old,ignore_errors=True) if old.is_dir() else old.unlink(missing_ok=True)
def launch(target):
    if WIN:subprocess.Popen([str(target/'Drift.exe')],cwd=str(target),close_fds=True)
    else:subprocess.Popen(['/usr/bin/open','-n',str(target)])
if __name__=='__main__' and sys.argv[1:2]==['swap']:
    stage,target,pid=Path(sys.argv[2]),Path(sys.argv[3]),int(sys.argv[4])
    wait(pid);ok=False
    try:ok=swap(stage,target)
    finally:
        try:(stage.parents[2]/'result.json').write_text(json.dumps(dict(ok=ok)))
        except OSError:pass
        launch(target)
