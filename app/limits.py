"""How much of the Claude and Codex limits is used, and when they start again.

Codex writes the numbers into its own session logs. Claude Code hands them to its status line, which Drift can fill when
you switch that on, and keeps an older copy in its own settings file. Drift never reads a password or asks a server."""
from core import *
import re,relay

def window(minutes):return {300:'5 hours',10080:'Week',43200:'Month'}.get(minutes) or (f'{round(minutes/1440)} days' if minutes>=2880 else f'{round(minutes/60)} hours')
def stamp(v):
    """Seconds since 1970 from a number or a date."""
    if isinstance(v,(int,float)):return float(v)
    try:return dt.datetime.fromisoformat(str(v).replace('Z','+00:00')).timestamp()
    except ValueError:return 0.
def row(name,used,reset,seen,now):
    """One limit. After its reset nothing is known except that it started again."""
    reset=stamp(reset);return dict(name=name,used=0. if reset and reset<now else max(0.,min(100.,float(used or 0))),reset=0 if reset<now else reset,seen=seen)
def codex(root=None,now=None):
    """The newest numbers in the Codex session logs of the last days."""
    now=now or time.time();root=Path(root or os.environ.get('CODEX_HOME',Path.home()/'.codex'))/'sessions';files=[]
    for back in range(8):
        for f in (root/f'{dt.date.today()-dt.timedelta(days=back):%Y/%m/%d}').glob('*.jsonl'):
            try:files.append((f.stat().st_mtime,f))
            except OSError:pass
    best=(0,None)
    for changed,f in sorted(files,reverse=True)[:6]:
        if changed<best[0]:break
        try:
            with f.open('rb') as fh:
                size=fh.seek(0,2);fh.seek(max(0,size-400_000));lines=fh.read().split(b'\n')
        except OSError:continue
        for line in reversed(lines):
            if b'"rate_limits"' not in line:continue
            try:
                o=json.loads(line);r=o['payload']['rate_limits'];at=stamp(o['timestamp'])
                if not r or not (r.get('primary') or r.get('secondary')):continue
            except (ValueError,KeyError,TypeError):continue
            if at>best[0]:best=(at,r)
            break
    if not best[1]:return []
    return [row(window(a.get('window_minutes') or 0),a.get('used_percent'),a.get('resets_at') or best[0]+(a.get('resets_in_seconds') or 0),best[0],now) for a in (best[1].get('primary'),best[1].get('secondary')) if a]
def claude(told=None,path=None,now=None):
    """What the status line told Drift, or else the copy Claude Code keeps for itself."""
    now=now or time.time();rows=[]
    if told:
        at,r=told;rows=[row(name,r[k].get('used_percentage'),r[k].get('resets_at'),at,now) for k,name in (('five_hour','5 hours'),('seven_day','Week')) if isinstance(r.get(k),dict)]
    if rows:return rows
    try:
        d=json.loads(Path(path or Path.home()/'.claude.json').read_text('utf8'))['cachedUsageUtilization'];at=d['fetchedAtMs']/1000;u=d['utilization']
        rows=[row(name,u[k].get('utilization'),u[k].get('resets_at'),at,now) for k,name in (('five_hour','5 hours'),('seven_day','Week')) if isinstance(u.get(k),dict)]
    except (OSError,ValueError,KeyError,TypeError):return []
    # An old copy says little about today, so it only counts until its window starts again.
    return [a for a in rows if a['reset'] and now-a['seen']<(5*3600 if a['name']=='5 hours' else 7*86400)]
def left(reset,now,o):
    """When a limit starts again, in words."""
    gap=reset-now
    if gap<=0:return ''
    if gap<3600:return f'resets in {max(1,round(gap/60))} min'
    at=dt.datetime.fromtimestamp(reset);return ('resets '+('' if at.date()==dt.date.today() else f'{at:%a} ')+clocktext(o,at,False))
class Limits:
    def __init__(self,hub):self.h=hub;self.o=hub.o;self.rows={};self.told=None;self.warned={}
    def read(self):
        told=self.told;return dict(Claude=claude(told),Codex=codex())
    def feed(self,r):
        """Fresh numbers from the Claude Code status line."""
        if isinstance(r,dict) and any(isinstance(r.get(k),dict) for k in ('five_hour','seven_day')):self.told=(time.time(),r);self.h.next['limits']=0
    def got(self,rows):
        first=not self.rows;self.rows=rows
        if not self.o['limitCards']:return
        for who,row in rows.items():
            for a in row:
                key=(who,a['name']);before=self.warned.get(key,0);step=95 if a['used']>=95 else 80 if a['used']>=80 else 0
                if step>before and not (first and time.time()-a['seen']>3600):self.say('note',who,f"{a['name']} limit at {a['used']:.0f}%",left(a['reset'],time.time(),self.o).capitalize())
                elif before and a['used']<before-30:self.say('done',who,f"{a['name']} limit started again",'You can go on.')
                self.warned[key]=step
    def say(self,kind,who,title,body):
        h=self.h;s=h.Signal(kind,'Claude Code' if who=='Claude' else who,title,body,seconds=self.o['signalSecs'],session=f'limit-{who}')
        def act(choice):
            i=h.current()
            if choice=='open' and i:i.showpanel('AI usage')
            return False
        s.act=act;h.relay.push(s)

# ---- the status line of Claude Code
def command():
    """Starts the hook in both shells Claude Code may use on Windows, so paths must not hold a space."""
    exe=Path(sys.executable).with_name('python.exe') if WIN else Path(sys.executable);parts=[str(exe),str(relay.HOOK)]
    if WIN:
        import ctypes
        for j,a in enumerate(parts):
            buf=ctypes.create_unicode_buffer(600)
            if ' ' in a and ctypes.windll.kernel32.GetShortPathNameW(a,buf,600):parts[j]=buf.value
        parts=[a.replace('\\','/') for a in parts]
    a,b=[f'"{a}"' if ' ' in a else a for a in parts];return f'{a} -I -S {b} status'
def ours(d):return bool(re.search(r'drift[^"]*hook\.py"? status$|hook\.py"? status$',str((d.get('statusLine') or {}).get('command','')),re.I))
def settings(path=None):
    try:d=json.loads((path or relay.claude_settings()).read_text('utf-8-sig'));return d if isinstance(d,dict) else {}
    except (OSError,ValueError):return {}
def linked(path=None):return ours(settings(path))
def link(on,path=None):
    """Use or free the status line. Somebody else's status line is never replaced."""
    path=path or relay.claude_settings();data={}
    if path.exists():
        data=json.loads(path.read_text('utf-8-sig'))
        if not isinstance(data,dict):raise ValueError('Unexpected settings file')
        if on and data.get('statusLine') and not ours(data):raise PermissionError('You already have a status line of your own.')
        relay.shutil.copy2(path,path.with_name('settings.before-drift.json'))
    if on:data['statusLine']=dict(type='command',command=command())
    elif ours(data):del data['statusLine']
    path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name('settings.drift.tmp');tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n','utf8');tmp.replace(path)
