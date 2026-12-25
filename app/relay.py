"""Signals for the second notch: finished agent runs, permission requests and app notifications.

Everything stays on this computer. Claude Code talks to Drift through a per-user local pipe using
hook.py. Codex runs are read from its session logs. Drift only relays a choice you click. It never
answers a request by itself, and no answer means the app shows its normal prompt."""
from core import *
import getpass,re,shutil
from PySide6.QtCore import QObject,QTimer
from PySide6.QtNetwork import QLocalServer
import native
HOOK=Path(__file__).resolve().parent/'hook.py'
EVENTS={'Stop':20,'Notification':20,'PermissionRequest':600}
WAIT=580
def channel():return 'drift-relay-'+re.sub(r'\W','_',getpass.getuser())
def claude_settings():return Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home()/'.claude')/'settings.json'

def plain(text,limit=400):
    """Markdown to one readable line."""
    text=re.sub(r'```.*?(```|$)',' ',str(text or ''),flags=re.S)
    text=re.sub(r'!?\[([^\]]*)\]\([^)]*\)',r'\1',text)
    text=re.sub(r'^\s*(#+|[-*>]|\d+\.)\s+','',text,flags=re.M)
    return re.sub(r'\s+',' ',re.sub(r'[*_`|]{1,3}','',text)).strip()[:limit]
def describe(tool,args):
    """A title for the request and the exact text being approved."""
    args=args if isinstance(args,dict) else {}
    whole=json.dumps(args,ensure_ascii=False,indent=1) if args else tool
    if tool in ('Bash','PowerShell'):return 'Run a command',str(args.get('command') or whole)
    if tool in ('Write','Edit','MultiEdit','NotebookEdit'):
        path=str(args.get('file_path') or args.get('notebook_path') or '')
        new=args.get('content') or args.get('new_string') or args.get('new_source') or ''
        return ('Create a file' if tool=='Write' else 'Edit a file'),path+('\n'+str(new) if new else '')
    if tool=='Read':return 'Read a file',str(args.get('file_path') or whole)
    if tool=='WebFetch':return 'Open a web page',str(args.get('url') or whole)
    if tool=='WebSearch':return 'Search the web',str(args.get('query') or whole)
    if tool.startswith('mcp__'):
        parts=tool.split('__');return 'Use '+' '.join(parts[1:]).replace('_',' '),whole
    return 'Use '+tool,whole
def entry(limit):
    """One hook. Claude Code starts this program directly, so no shell has to parse the paths."""
    exe=Path(sys.executable).with_name('python.exe') if WIN else Path(sys.executable)
    return dict(type='command',command=str(exe),args=['-I','-S',str(HOOK)],timeout=limit)
def same(a,b):return all(a.get(k)==b[k] for k in ('type','command','args'))
def ours(group):
    """Entries written by any Drift version, wherever it was installed."""
    for a in group.get('hooks',[]):
        line=' '.join([str(a.get('command',''))]+[str(v) for v in a.get('args') or []]).replace('\\','/').lower()
        if re.search(r'drift[^"]*/hook\.py',line):return True
    return False
def connected(path=None):
    try:hooks=json.loads((path or claude_settings()).read_text('utf-8-sig')).get('hooks',{})
    except (OSError,ValueError,AttributeError):return False
    return all(any(same(a,entry(0)) for e in hooks.get(k,[]) for a in e.get('hooks',[])) for k in EVENTS)
def traces(path=None):
    """Whether any hook of any Drift is in there, also a single one. Raises when the file cannot be read, because then nobody knows."""
    path=path or claude_settings()
    if not path.exists():return False
    data=json.loads(path.read_text('utf-8-sig'));hooks=data.get('hooks',{}) if isinstance(data,dict) else None
    if not isinstance(hooks,dict):raise ValueError('Unexpected settings file')
    return any(ours(e) for rows in hooks.values() if isinstance(rows,list) for e in rows if isinstance(e,dict))
def connect(on=True,path=None):
    """Add or remove only Drift's entries. Other hooks and settings are left as they were."""
    path=path or claude_settings()
    data={}
    if path.exists():
        data=json.loads(path.read_text('utf-8-sig'))
        if not isinstance(data,dict):raise ValueError('Unexpected settings file')
        shutil.copy2(path,path.with_name('settings.before-drift.json'))
    hooks=data.setdefault('hooks',{})
    for k in list(hooks):
        hooks[k]=[e for e in hooks[k] if not ours(e)]
        if not hooks[k]:del hooks[k]
    if on:
        for k,limit in EVENTS.items():hooks.setdefault(k,[]).append({'hooks':[entry(limit)]})
    if not hooks:del data['hooks']
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name('settings.drift.tmp');tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n','utf8');tmp.replace(path)

class Signal:
    count=0
    def __init__(self,kind,source,title,body='',project='',code='',seconds=9,pid=0,session='',app=None):
        Signal.count+=1;self.id=Signal.count
        self.kind,self.source,self.title,self.body,self.project,self.code=kind,source,title,body,project,code
        # app is set only for notifications from other apps: the id Windows gives the sender, '' when unknown.
        self.pid,self.session,self.app=pid,session,app
        self.born=time.time();self.expire=self.born+seconds if seconds else 0
        self.socket=None;self.reply=None;self.buttons=();self.act=self.gone=self.progress=None;self.icon=''
        # Set for tasks: the row, the time left in words and as a part of the bar, and the colour.
        self.task=self.share=None;self.left=self.tone=''
class Relay(QObject):
    def __init__(self,hub):
        super().__init__(hub)
        self.h=hub;self.items=[];self.offsets=None;self.server=None;self.seen=False
    def listen(self,on):
        if on and not self.server:
            self.server=QLocalServer(self);self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
            if not WIN:QLocalServer.removeServer(channel())
            self.server.newConnection.connect(self.accept)
            if not self.server.listen(channel()):self.server=None
        elif not on and self.server:
            for s in self.items[:]:
                if s.socket:self.drop(s)
            self.server.close();self.server=None
    def accept(self):
        while self.server and self.server.hasPendingConnections():
            sock=self.server.nextPendingConnection();sock.setParent(self);sock.data=b''
            sock.readyRead.connect(lambda s=sock:self.read(s));sock.disconnected.connect(lambda s=sock:self.gone(s))
            if sock.bytesAvailable():self.read(sock)
    def read(self,sock):
        sock.data+=bytes(sock.readAll())
        if len(sock.data)>2000000:sock.abort();return
        if b'\n' not in sock.data:return
        line,sock.data=sock.data.split(b'\n',1)[0],b''
        try:event=json.loads(line);assert isinstance(event,dict)
        except (ValueError,AssertionError):sock.abort();return
        # Without its notices only the limits count. Claude Code then asks by itself.
        if event.get('hook_event_name')!='DriftStatus' and not self.h.o['claude'] or not self.claude(event,sock):sock.write(b'{}\n');sock.flush();sock.disconnectFromServer()
    def gone(self,sock):
        # The prompt was answered in Claude, or the session ended.
        for s in self.items[:]:
            if s.socket==sock:s.socket=None;self.drop(s)
        sock.deleteLater()
    def claude(self,e,sock):
        """Returns True when the connection stays open for an answer."""
        name=e.get('hook_event_name')
        if name=='DriftStatus':self.h.handy.limits.feed(e.get('rate_limits'));return False
        self.seen=True
        project=Path(str(e.get('cwd') or '')).name;pid=int(e.get('drift_pid') or 0);session=str(e.get('session_id') or '')
        known=dict(project=project,pid=pid,session=session)
        if name=='PermissionRequest':
            tool=str(e.get('tool_name') or 'a tool');args=e.get('tool_input')
            if tool in ('AskUserQuestion','ExitPlanMode'):
                first=((args or {}).get('questions') or [{}])[0] if isinstance(args,dict) else {}
                self.push(Signal('note','Claude Code','Has a question for you' if tool=='AskUserQuestion' else 'Plan ready to review',plain(first.get('question') or 'Open Claude to reply.'),seconds=45,**known))
                return False
            title,code=describe(tool,args)
            s=Signal('ask','Claude Code',title,code=code,seconds=WAIT,**known);s.socket=sock;self.push(s)
            return True
        if name=='Stop':
            if not e.get('stop_hook_active'):self.push(Signal('done','Claude Code','Finished',plain(e.get('last_assistant_message')) or 'Ready for you.',seconds=self.h.o['signalSecs'],**known))
        elif name=='Notification':
            kind=e.get('notification_type') or ''
            if kind not in ('permission_prompt','idle_prompt','auth_success') or kind=='permission_prompt' and not any(s.kind=='ask' and s.session==session for s in self.items):
                self.push(Signal('note','Claude Code',plain(e.get('title')) or 'Needs your attention',plain(e.get('message')),seconds=25,**known))
        return False
    def push(self,s):
        h=self.h
        # A newer message from the same session replaces the old one.
        if s.session:
            for a in self.items[:]:
                if a.session==s.session and a.kind!='ask':self.drop(a,False)
        at=0 if s.kind=='ask' else sum(a.kind=='ask' for a in self.items)
        if s.kind=='ask':at=sum(a.kind=='ask' for a in self.items)
        self.items.insert(at,s)
        for a in self.items[12:]:self.drop(a,False)
        if s.kind not in ('ask','load'):
            h.studio.inbox.insert(0,(s.source+(' · '+s.project if s.project else ''),s.title+(' · '+s.body if s.body else '')));del h.studio.inbox[24:]
        if h.quiet and s.kind not in ('ask','update'):self.items.remove(s)
        if s.kind in ('done','note'):h.act('cheer' if s.kind=='done' else 'alert',5)
        h.refresh()
    def drop(self,s,refresh=True):
        if s in self.items:
            self.items.remove(s)
            if s.gone:s.gone()
        if s.socket:
            sock,s.socket=s.socket,None
            try:sock.write(b'{}\n');sock.flush();sock.disconnectFromServer()
            except RuntimeError:pass
        if refresh:self.h.refresh()
    def answer(self,s,choice):
        """Pass on the button the user clicked."""
        if s.socket and choice in ('allow','deny'):
            s.socket.write((json.dumps({'decision':choice})+'\n').encode());s.socket.flush();s.socket.disconnectFromServer();s.socket=None
        elif s.act and s.act(choice):return
        elif choice=='open' and not s.act:
            if s.app is not None:native.show_app(s.source,s.app)
            else:native.focus(s.pid,s.source)
        self.drop(s)
    def tick(self,now,held):
        for s in self.items[:]:
            if held:
                if s.kind!='ask' and s.expire:s.expire=max(s.expire,now+2)
            elif s.expire and now>s.expire:self.drop(s)
    def codex(self):
        """Finished Codex turns from the last few days of session logs. Runs on a worker thread."""
        root=Path(os.environ.get('CODEX_HOME',Path.home()/'.codex'))/'sessions'
        found=[];first=self.offsets is None
        if first:self.offsets={}
        for back in range(4):
            day=dt.date.today()-dt.timedelta(days=back)
            for f in (root/f'{day:%Y/%m/%d}').glob('*.jsonl'):
                try:
                    with f.open('rb') as fh:
                        size=fh.seek(0,2);start=self.offsets.get(f,size if first else 0)
                        if size<=start:self.offsets[f]=size;continue
                        fh.seek(start);data=fh.read(size-start);end=data.rfind(b'\n')+1;self.offsets[f]=start+end
                        head=None
                        for line in data[:end].split(b'\n'):
                            if b'"task_complete"' not in line:continue
                            p=json.loads(line).get('payload',{})
                            if p.get('type')!='task_complete':continue
                            if head is None:fh.seek(0);head=json.loads(fh.readline()).get('payload',{})
                            error=(p.get('error') or {}).get('message')
                            found.append((Path(head.get('cwd') or '').name,plain(error or p.get('last_agent_message')) or 'Ready for you.',bool(error),str(head.get('id') or f)))
                except (OSError,ValueError,AttributeError):continue
        return found[-3:]
