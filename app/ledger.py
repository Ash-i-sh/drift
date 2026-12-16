"""A running tally of the Claude Code and Codex logs on this computer: tokens per tool, day, model and request size.

The first read covers the last 30 days. After that only lines added since the last read are read, so the AI usage
panel can refresh often. A line still being written waits until it ends. Nothing is written to disk or sent."""
import os,json,time,stat,datetime as dt
from pathlib import Path
TOOLS=('claude','codex')
# Request sizes where price lists switch to long-context rates. prices.py uses the same ones.
BANDS=(100_000,200_000,272_000)
def band(size):return sum(size>b for b in BANDS)
def day_of(stamp):return dt.datetime.fromisoformat(stamp).astimezone().date()
class Row:
    """One model's tokens over a period. parts maps a request size band to input, output, 5 minute writes, 1 hour writes, reads."""
    def __init__(self,model):self.model=model;self.parts={}
    def add(self,b,v):self.parts[b]=[p+q for p,q in zip(self.parts.get(b,[0]*5),v)]
    def total(self,j):return sum(v[j] for v in self.parts.values())
    @property
    def input(self):return self.total(0)
    @property
    def output(self):return self.total(1)
    @property
    def write1h(self):return self.total(3)
    @property
    def write(self):return self.total(2)+self.total(3)
    @property
    def read(self):return self.total(4)
    @property
    def tokens(self):return sum(sum(v) for v in self.parts.values())
class Book:
    """What the tally held at one moment. The app reads it while the next read runs."""
    def __init__(self,tally,today,full=True):self.tally=tally;self.day=today;self.full=full
    def rows(self,tool,days=1):
        first=self.day-dt.timedelta(days=days-1);out={}
        for (t,d,model,b),v in self.tally.items():
            if t==tool and first<=d<=self.day:out.setdefault(model,Row(model)).add(b,v)
        return sorted(out.values(),key=lambda r:-r.tokens)
    def today(self):return [sum(r.tokens for r in self.rows(t,1)) for t in TOOLS]
class Ledger:
    def __init__(self,root=None,days=30):
        self.root=Path(root) if root else Path.home();self.keep=days
        self.files={}   # path: [bytes read, model of the Codex turn in progress]
        self.seen={}    # a request already counted: its day
        self.tally={}   # (tool, day, model, band): [input, output, 5 minute writes, 1 hour writes, reads]
        self.whole=False # True once the older files have been read too
        self.reads=0;self.stopped=False
    def halt(self):
        """Stop a reading under way, from another thread: AI usage was turned off or Drift is quitting."""
        self.stopped=True
    def bases(self):
        return (('claude',self.root/'.claude'/'projects'),('codex',Path(os.environ.get('CODEX_HOME',self.root/'.codex'))/'sessions'))
    def logs(self,base):
        """Stream paths so switching off can also cancel a directory walk."""
        if self.stopped:return
        try:
            for f in base.rglob('*.jsonl'):
                if self.stopped:return
                try:info=f.stat(follow_symlinks=False)
                except OSError:continue
                if stat.S_ISREG(info.st_mode):yield f,info.st_mtime,info.st_size
        except OSError:return
    def update(self,now=None,recent=False):
        """Read what is new. recent reads only the files changed today, so today's totals come quickly on a first read."""
        now=now or time.time();today=dt.date.fromtimestamp(now);first=today-dt.timedelta(days=self.keep-1)
        keep=dt.datetime.combine(first,dt.time()).timestamp();cut=dt.datetime.combine(today,dt.time()).timestamp() if recent else keep
        alive=set()
        for tool,base in self.bases():
            for f,mtime,size in self.logs(base):
                if self.stopped:break
                if mtime>=keep:alive.add(f)
                if mtime<cut:continue
                state=self.files.get(f)
                if state and size<state[0]:state=None   # Replaced or cut short: read it again; counted requests stay counted.
                if state and size==state[0]:continue
                self.read(tool,f,state or [0,''],first,today)
        self.tally={k:v for k,v in self.tally.items() if k[1]>=first}
        self.seen={k:d for k,d in self.seen.items() if d>=first}
        if self.stopped:return Book(dict(self.tally),today,False)
        self.files={f:s for f,s in self.files.items() if f in alive}   # Deleted or older than the period: forget it.
        self.whole=self.whole or not recent;self.reads+=1
        return Book(dict(self.tally),today,self.whole)
    def read(self,tool,f,state,first,today):
        at,model=state
        try:
            with f.open('rb') as stream:
                stream.seek(at)
                for n,line in enumerate(stream):
                    if not line.endswith(b'\n') or self.stopped:break   # Still being written, or no longer wanted.
                    at+=len(line)
                    if n%2000==1999:time.sleep(0)        # Let the window draw during a long first read.
                    try:model=self.line(tool,f,line,model,first,today)
                    except (KeyError,ValueError,TypeError,AttributeError,OverflowError,RecursionError):continue
        except OSError:pass
        self.files[f]=[at,model]
    def count(self,key,day,tool,model,size,v):
        # Reject malformed counters before they reach the formatted totals.
        if any(n<0 or n>=2**63 for n in v):return
        if key in self.seen:return
        self.seen[key]=day;k=(tool,day,model,band(size))
        self.tally[k]=[p+q for p,q in zip(self.tally.get(k,[0]*5),v)]
    def line(self,tool,f,line,model,first,today):
        """Count one log line. Returns the Codex model in use after it."""
        if tool=='claude':
            if b'"usage"' not in line:return model
            o=json.loads(line);day=day_of(o['timestamp'])
            if not first<=day<=today:return model
            m=o['message'];u=m['usage']
            n=lambda k:int(u.get(k) or 0)
            write=n('cache_creation_input_tokens');part=u.get('cache_creation')
            hour=min(write,int(part.get('ephemeral_1h_input_tokens') or 0)) if isinstance(part,dict) else 0
            name=m.get('model') or ''
            name='' if name.startswith('<') else str(name)
            v=[n('input_tokens'),n('output_tokens'),write-hour,hour,n('cache_read_input_tokens')]
            self.count(('c',m.get('id',o['timestamp']),o.get('requestId')),day,tool,name,v[0]+write+v[4],v)
            return model
        if b'"turn_context"' in line:
            o=json.loads(line)
            if o.get('type')=='turn_context':return str(o['payload'].get('model') or '')
            return model
        if b'"token_count"' not in line:return model
        o=json.loads(line);p=o['payload']
        if p.get('type')!='token_count' or not p.get('info'):return model
        day=day_of(o['timestamp'])
        if not first<=day<=today:return model
        info=p['info'];u=info['last_token_usage'];n=lambda k:int(u.get(k) or 0)
        given,cached,write,out=n('input_tokens'),n('cached_input_tokens'),n('cache_write_input_tokens'),n('output_tokens')
        # Cached input is part of the input. A total with no split counts as input.
        given=max(given,n('total_tokens')-out,cached+write)
        v=[given-cached-write,out,write,0,cached]
        self.count(('x',str(f),(info.get('total_token_usage') or {}).get('total_tokens',o['timestamp'])),day,tool,model,given,v)
        return model
