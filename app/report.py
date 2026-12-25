"""Drift's error log. It stays on this computer. About, Copy report puts a readable summary on the clipboard and sends nothing."""
import faulthandler,json,os,platform,re,sys,threading,time,traceback
from pathlib import Path
LIMIT=200_000
class Unfit(Exception):
    """The character cannot be drawn. Whoever is painting starts again without it."""
lock=threading.RLock();log=dump=None;seen={}

def scrub(text):
    """Leave out what could identify somebody: links, mail addresses and the names of files and folders."""
    text=str(text)
    text=re.sub(r'\b[a-z][a-z0-9+.-]+://[^\s\'"<>]+','<link>',text,flags=re.I)
    text=re.sub(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+','<email>',text)
    # A path may contain spaces, so everything up to the next quote or the end of the line goes with it.
    text=re.sub(r'(?:\b[a-z]:[\\/]|\\\\)[^\r\n\'"<>|*?]*','<path>',text,flags=re.I)
    text=re.sub(r'(?<![\w<>./])~?/(?:[^\s/\'"<>]+/)+[^\r\n\'"<>|*?]*','<path>',text)
    return re.sub(r'\b[\w-]+(?:\.[\w-]+)+/[^\s\'"<>]+','<link>',text)
def note(text):
    """One entry with the time in front. The oldest half goes when the file is full."""
    if not log:return
    with lock:
        try:
            if log.exists() and log.stat().st_size>LIMIT:
                old=log.read_bytes()[-LIMIT//2:];log.write_bytes(old[old.find(b'\n')+1:])
            with log.open('a',encoding='utf8') as f:f.write(time.strftime('%Y-%m-%d %H:%M:%S  ')+scrub(text).rstrip()+'\n')
        except OSError:pass
# Their messages speak about the code. Others may quote a file name, a link or something the user wrote.
PLAIN=(TypeError,AttributeError,NameError,IndexError,ImportError,ZeroDivisionError,RecursionError,json.JSONDecodeError)
def short(ex):
    """The kind of error, and its message when that cannot hold anything of the user."""
    text=''
    if isinstance(ex,OSError):
        inner=getattr(ex,'reason',None)
        if isinstance(inner,OSError):return type(ex).__name__+' '+short(inner)
        text=str(getattr(ex,'code','') or ex.strerror or '')
    elif isinstance(ex,PLAIN):text=str(ex)
    elif isinstance(ex,KeyError) and re.fullmatch(r"'[a-z_]{1,24}'",str(ex)):text=str(ex)
    return type(ex).__name__+(': '+(text if len(text)<=300 else text[:300]+'…') if text else '')
def caught(ex,where='',trace=True):
    """Write an error down with the place it came from. The same one again only adds to a count."""
    steps=traceback.extract_tb(ex.__traceback__);last=steps[-1] if steps else None
    key=(where,type(ex).__name__,last and (last.filename,last.lineno))
    with lock:
        if key not in seen and len(seen)>=500:seen.clear()
        n=seen[key]=seen.get(key,0)+1
    if n>1:
        if n in (10,100,1000,10000,100000):note(f'{where or "error"}  {type(ex).__name__}, {n} times so far')
        return n
    lines=[f'  {Path(a.filename).name}:{a.lineno} in {a.name}' for a in steps[-12:]] if trace else []
    note('\n'.join([f'{where or "error"}  {scrub(short(ex))}',*lines]))
    if sys.stderr:traceback.print_exception(type(ex),ex,ex.__traceback__)
    return n
def memory():
    """What is free, and what Drift uses. Much of what fails only now and then fails because there is none."""
    try:
        import psutil
        return f'free memory {psutil.virtual_memory().available>>20} MB, Drift {psutil.Process().memory_info().rss>>20} MB'
    except Exception:return 'free memory unknown'
def work(name,ex):
    """A background task that failed. No connection is ordinary, so that is a single line."""
    caught(ex,'work '+name.split(':')[0],not isinstance(ex,OSError))
def install(folder):
    """Start the log in this folder and catch whatever nothing else does."""
    global log,dump
    folder=Path(folder);log=folder/'drift.log';crash=folder/'crash.txt'
    # The crash that ended the run is the last thing in the file.
    try:left=crash.read_text('utf8','replace')[-40_000:]
    except OSError:left=''
    # Windows also reports calls between programs that it retries by itself (0x8001....). Those are not crashes.
    parts=[a.strip() for a in re.split(r'(?=^(?:Windows fatal exception|Fatal Python error))',left,flags=re.M)]
    for a in [a for a in parts if a and not re.match(r'Windows fatal exception: code 0x8001',a)][-3:]:note('left by the last run  '+re.sub(r'File "[^"\n]*?([^"\\/\n]+)"',r'File "\1"',a)[:4000])
    try:dump=crash.open('w',encoding='utf8');faulthandler.enable(dump,all_threads=False)
    except (OSError,RuntimeError):dump=None
    def loose(kind,ex,trace):
        if ex is not None and not issubclass(kind,KeyboardInterrupt):caught(ex,'loose')
    sys.excepthook=loose
    threading.excepthook=lambda a:loose(a.exc_type,a.exc_value,a.exc_traceback)
    sys.unraisablehook=lambda a:loose(a.exc_type,a.exc_value,a.exc_traceback)
def tick():
    """Start the crash notes over if the system keeps filling them, so there is always room for a real crash."""
    try:
        if dump and os.fstat(dump.fileno()).st_size>LIMIT:os.ftruncate(dump.fileno(),0);os.lseek(dump.fileno(),0,os.SEEK_SET)
    except OSError:pass
def text(h):
    """What a user can paste into a bug report."""
    from PySide6.QtCore import qVersion
    o=h.o;look=h.packs.cast.get(o['character']);home=getattr(look,'built',False)
    screens=', '.join(f'{s.size().width()} x {s.size().height()} at {round(s.devicePixelRatio()*100)}%' for s in h.app.screens())
    system='macOS '+platform.mac_ver()[0] if sys.platform=='darwin' else f'Windows {platform.release()} ({platform.version()})'
    try:recent=log.read_text('utf8','replace')[-8000:] if log else ''
    except OSError:recent=''
    if len(recent)==8000:recent=recent[recent.find('\n')+1:]
    return '\n'.join([f'Drift {h.updater.version}',f'{system}, {platform.machine()}, Python {platform.python_version()}, Qt {qVersion()}',f'Screens: {screens}',
        'Character: '+(o['character'] if home or o['character']=='None' else 'downloaded or imported'),
        'Switched on: '+', '.join(sorted(k for k,v in o.items() if v is True)),'','Recent errors:',scrub(recent).strip() or 'None recorded.'])
