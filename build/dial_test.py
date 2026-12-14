"""GitHub has several addresses. One that does not answer must not hold Drift up."""
import sys,socket,threading,time;sys.path.insert(0,'app')
import updates
bad=[]
def check(ok,what):
    print('ok  ' if ok else 'BAD ',what);bad.append(what) if not ok else None
box=socket.create_server(('127.0.0.1',0));port=box.getsockname()[1];threading.Thread(target=lambda:[box.accept() for _ in range(9)],daemon=True).start()
shut=socket.socket();shut.bind(('127.0.0.1',0));closed=shut.getsockname()[1]          # bound, but nobody listens
DEAD=('192.0.2.1',443)                                                                # reserved for documentation, never answers
def names(*at):
    rows=[(socket.AF_INET,socket.SOCK_STREAM,6,'',a) for a in at];socket.getaddrinfo=lambda *a,**k:list(rows)
def timed(limit=5):
    t=time.monotonic()
    try:s=updates.dial(('somewhere',443),limit);got=s.getpeername();keeps=s.gettimeout();s.close()
    except OSError as e:got=type(e).__name__;keeps=None
    return got,keeps,time.monotonic()-t
names(('127.0.0.1',port));got,keeps,t=timed();check(got==('127.0.0.1',port) and t<.2 and keeps==5,f'a good address connects at once ({t:.2f} s)')
names(DEAD,('127.0.0.1',port));got,_,t=timed();check(got==('127.0.0.1',port) and t<1,f'a dead first address costs a moment ({t:.2f} s)')
names(DEAD,DEAD,DEAD,('127.0.0.1',port));got,_,t=timed();check(got==('127.0.0.1',port) and t<1.5,f'so do three ({t:.2f} s)')
names(('127.0.0.1',closed),('127.0.0.1',port));got,_,t=timed();check(got==('127.0.0.1',port),f'a refusal moves on ({t:.2f} s)')
names(DEAD,DEAD);got,_,t=timed(1);check(isinstance(got,str) and .8<t<1.6,f'when none answers it gives up in time ({got}, {t:.2f} s)')
names();got,_,t=timed(1);check(isinstance(got,str) and t<1.2,f'no address at all is an error ({got})')
print('All good' if not bad else f'{len(bad)} problems');sys.exit(bool(bad))
