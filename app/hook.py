"""Claude Code hook for Drift (DRIFT_HOOK). Standard library only, so it starts quickly.

Sends the event to the running Drift app. For a permission request it waits for the button you click.
Prints nothing when Drift is closed or you do not answer, so Claude Code shows its normal prompt.

With "status" it is the status line: it passes on the limits, nothing else, and prints them as one short line."""
import sys,os,json
def main():
    event=json.loads(sys.stdin.buffer.read().decode('utf8','replace'))
    if sys.argv[1:]==['status']:
        limits=event.get('rate_limits') or {};rows=[(k,limits[n].get('used_percentage')) for k,n in (('5 hours','five_hour'),('week','seven_day')) if isinstance(limits.get(n),dict)]
        print('  '.join(f'{k} {v:.0f}%' for k,v in rows if v is not None) or (event.get('model') or {}).get('display_name') or 'Claude',flush=True)
        if not rows:return
        event=dict(hook_event_name='DriftStatus',rate_limits=limits)
    event['drift_pid']=os.getppid()
    import re,getpass
    name='drift-relay-'+re.sub(r'\W','_',getpass.getuser())
    line=(json.dumps(event)+'\n').encode()
    if sys.platform=='win32':
        pipe=open('\\\\.\\pipe\\'+name,'r+b',buffering=0)
        pipe.write(line);read=lambda:pipe.read(4096)
    else:
        import socket,tempfile
        pipe=socket.socket(socket.AF_UNIX);pipe.settimeout(590);pipe.connect(os.path.join(tempfile.gettempdir(),name))
        pipe.sendall(line);read=lambda:pipe.recv(4096)
    data=b''
    while b'\n' not in data:
        part=read()
        if not part:break
        data+=part
    choice=json.loads(data or b'{}').get('decision')
    if event.get('hook_event_name')=='PermissionRequest' and choice in ('allow','deny'):
        decision={'behavior':choice}
        if choice=='deny':decision['message']='Denied from the Drift notch.'
        print(json.dumps({'hookSpecificOutput':{'hookEventName':'PermissionRequest','decision':decision}}))
try:main()
except Exception:pass
