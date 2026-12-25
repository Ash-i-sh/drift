"""End-to-end check of the Claude alerts: real hook processes against a running relay, with temporary settings."""
import sys;sys.path.insert(0,'app')
from drift import *
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
import relay,subprocess,tempfile,threading
relay.channel=lambda:'drift-relay-selftest'
# Simulate an available desktop so desktop focus and DND do not silence the test.
native.foreground=lambda notice:((0,0,0,0),'',False,0,False)
hook=tempfile.mkdtemp();script=Path(hook)/'drift_hook.py'
script.write_text(Path('app/hook.py').read_text('utf8').replace("name='drift-relay-'+re.sub(r'\\W','_',getpass.getuser())","name='drift-relay-selftest'"),'utf8')
assert 'selftest' in script.read_text('utf8')
app=QApplication([]);app.setQuitOnLastWindowClosed(False);(Path(hook)/'c.json').write_text(json.dumps(dict(season='Off',character='None',pet=False)));h=Hub(app,Path(hook)/'c.json');h.o['hover']=False
results=[];live={}
def send(tag,event,kill=0):
    def run():
        t=time.perf_counter();p=subprocess.Popen([sys.executable,'-I','-S',str(script)],stdin=subprocess.PIPE,stdout=subprocess.PIPE);live[tag]=p
        if kill:
            p.stdin.write(json.dumps(event).encode());p.stdin.close();time.sleep(kill);p.kill();p.wait();results.append((tag,'killed',0));return
        out,_=p.communicate(json.dumps(event).encode());results.append((tag,out.decode().strip(),round((time.perf_counter()-t)*1000)))
    threading.Thread(target=run,daemon=True).start()
ask=lambda s,cmd:dict(hook_event_name='PermissionRequest',tool_name='Bash',tool_input=dict(command=cmd),cwd='D:/Work/Shop',session_id=s)
def check(text,ok):print('ok  ' if ok else 'FAIL',text);bad.append(text) if not ok else None
bad=[];a=next(iter(h.windows.values()));items=lambda:[(s.kind,s.title,s.code or s.body) for s in h.relay.items]
got=lambda tag:next((r for r in results if r[0]==tag),None)
def click(choice):
    s=next(s for s in h.relay.items if s.kind=='ask');a.activate(f'signal:{s.id}:{choice}',0)
steps=[
 (1200,lambda:send('stop',dict(hook_event_name='Stop',cwd='D:/Work/Shop',session_id='1',last_assistant_message='**Done.** All `12` tests pass.'))),
 (900,lambda:(check('finished session appears',items()==[('done','Finished','Done. All 12 tests pass.')]),check(f'hook returns at once ({got("stop")[2]} ms)',got('stop')[1]=='' and got('stop')[2]<1500),send('allow',ask('2','npm test')))),
 (900,lambda:(check('request shows the exact command',items()[0]==('ask','Run a command','npm test')),check('Claude waits for the click',got('allow') is None),click('allow'))),
 (500,lambda:(check('Allow is passed on',json.loads(got('allow')[1])['hookSpecificOutput']['decision']=={'behavior':'allow'}),send('deny',ask('3','rm -rf build')))),
 (900,lambda:click('deny')),
 (500,lambda:(check('Deny is passed on',json.loads(got('deny')[1])['hookSpecificOutput']['decision']['behavior']=='deny'),send('close',ask('4','git push')))),
 (900,lambda:click('close')),
 (500,lambda:(check('closing it answers nothing',got('close')[1]==''),send('gone',ask('5','sleep 9'),kill=1))),
 (800,lambda:check('request is open while the session lives',any(s.session=='5' for s in h.relay.items))),
 (1200,lambda:(check('it disappears when answered in Claude',not any(s.session=='5' for s in h.relay.items)),send('q',dict(hook_event_name='PermissionRequest',tool_name='AskUserQuestion',tool_input=dict(questions=[dict(question='Which colour?')]),cwd='D:/Work/Shop',session_id='6')))),
 (900,lambda:(check('questions only notify',('note','Has a question for you','Which colour?') in items() and got('q')[1]==''),send('bad','not an object'),h.relay.listen(False))),
 (900,lambda:send('closed',ask('7','ls'))),
 (900,lambda:check(f'Drift closed: no output, no delay ({got("closed")[2]} ms)',got('closed')[1]=='' and got('closed')[2]<1500)),
]
def files():
    p=Path(hook)/'settings.json';mine={'model':'x','hooks':{'Stop':[{'hooks':[{'type':'command','command':'echo mine'}]}],'PreToolUse':[{'matcher':'Bash','hooks':[{'type':'command','command':'my-hook.py'}]}]}}
    p.write_text(json.dumps(mine));check('not connected at first',not relay.connected(p));relay.connect(True,p);relay.connect(True,p);d=json.loads(p.read_text())
    check('connects once, keeps other hooks',relay.connected(p) and len(d['hooks']['Stop'])==2 and len(d['hooks']['PermissionRequest'])==1 and d['model']=='x')
    relay.connect(False,p);check('disconnect restores the file',json.loads(p.read_text())==mine and not relay.connected(p))
    p.write_text('{broken')
    try:relay.connect(True,p);check('broken file is refused',False)
    except ValueError:check('broken file is left alone',p.read_text()=='{broken')
def run(n=0):
    if n==len(steps):files();h.cleanup();print('FAILED' if bad else 'All alert checks passed');app.exit(bool(bad));return
    wait,fn=steps[n]
    def go():
        try:fn()
        except Exception as ex:check(f'step {n}: {ex!r}',False)
        run(n+1)
    QTimer.singleShot(wait,go)
run();code=app.exec();[p.kill() for p in live.values() if p.poll() is None];sys.exit(code)
