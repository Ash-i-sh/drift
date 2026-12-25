"""Windows has stopped answering what plays: the volume still works, Drift says so once and offers to repair it, and it can still be closed. No real service and no player is touched.

    toolchain/py/python.exe build/media_stuck_test.py"""
import subprocess,sys,threading,time;sys.path[:0]=['app','build']
if __name__=='__main__' and 'leave' in sys.argv:
    # A Drift that ends while a question to Windows hangs.
    import drift
    pool=drift.ThreadPoolExecutor(1);pool.submit(threading.Event().wait);print('hangs',flush=True);drift.leave((pool,),.5);print('never here')
import film
from film import Film,Clock,finish
import native;real_mend=getattr(native,'mend_media',None)
from types import SimpleNamespace as NS
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,ascii(more)[:500] if not ok else '',flush=True);bad.append(text) if not ok else None
gate=threading.Event();asked=[];mended=[]
def media(*a):asked.append(a);gate.wait();return {} if len(asked)==1 else dict(title='A song',artist='A band',playing=True,app='Player',duration=200,pos=3)
native.media=media;native.volume=lambda d:(40,False);native.sources=[]
f=Film(season='Off',music=False,updates='Off',claude=False,media=True);h=f.h;h.quiet=False
def run(seconds,step=.25):
    for _ in range(int(seconds/step)):Clock.at+=step;h.loop();QTest.qWait(1)
def until(ok,loop=False):
    end=film.real[1]()+15
    while not ok():
        if film.real[1]()>end:return False
        if loop:Clock.at+=.25;h.loop()
        QTest.qWait(5)
    return True
card=lambda:[s for s in h.relay.items if s.session=='drift-media']
run(8);check('Drift has asked once',len(asked)==1,asked);check('and says nothing while it may only be slow',not card())
h.vol=0;h.adjust(f.i,False,1);check('the volume does not wait for the music',until(lambda:h.vol==40),h.vol)
run(10);check('after a while it says what is wrong',len(card())==1,[s.title for s in h.relay.items]);s=card()[0];check('with a button that repairs it',[k for k,_ in s.buttons]==['mend','no'],s.buttons)
run(20);check('and says it once',len(card())==1 and len(asked)==1)
native.mend_media=lambda:(mended.append(1),gate.set())[1] is None;h.relay.answer(s,'mend');until(lambda:h.track.get('title')=='A song',True);check('the repair is asked for once',mended==[1],mended)
check('the notice goes, and the song is there',not card() and h.track.get('title')=='A song',(card(),h.track))
# It does not help: one more word, and then peace.
gate.clear();until(card,True);s=card()[0];check('a second time it says so again',s.buttons[0][0]=='mend');native.mend_media=lambda:False;h.relay.answer(s,'mend');check('and tells what helps when it cannot repair it',until(lambda:len(card())==1 and 'Sign out' in card()[0].body),[(a.title,a.body) for a in card()])
h.relay.drop(card()[0]);run(40);check('and then keeps quiet',not card());gate.set();check('Music works again without a word',until(lambda:h.track.get('title')=='A song' and not h.queued&{'media'},True) and not card());f.close()
# Sleep is not a hang.
gate.clear();f=Film(season='Off',music=False,updates='Off',claude=False,media=True);h=f.h;h.quiet=False;run(2);Clock.at+=30000;run(2);check('a night of sleep does not count',not card());gate.set();QTest.qWait(200);f.close()
# Nobody who has music switched off wants to hear about it.
gate.clear();f=Film(season='Off',music=False,updates='Off',claude=False,media=True);h=f.h;h.quiet=False;run(20);seen=len(card());h.o['media']=False;run(2);check('with music switched off the notice goes',seen==1 and not card(),(seen,card()))
run(30);check('and does not come back',not card());gate.set();QTest.qWait(200);f.close()
# Which program is ended: only the one of this service, only when nothing else lives in it, and only our own.
ended=[]
def world(command,services=1,user='me'):
    ended.clear();rows=[NS(name=lambda n=n:n,pid=lambda p=p:p) for n,p in [('Spooler',9),('NPSMSvc_1a2b',17),('NPSMSvc',None)]+[('Other',17)]*(services-1)]
    class P:
        def __init__(s,pid=0):s.pid=pid
        def username(s):return user if s.pid else 'me'
        def cmdline(s):return command
        def name(s):return 'svchost.exe'
        def terminate(s):ended.append(s.pid)
    return NS(win_service_iter=lambda:rows,Process=P,Error=Exception)
real=native.psutil;good=['C:\\Windows\\system32\\svchost.exe','-k','LocalService','-p','-s','NPSMSvc']
native_mend=real_mend
for text,w,want in (('the service that hangs is ended',world(good),[17]),('not one that shares its program with others',world(good,2),[]),('not one of somebody else',world(good,1,'other'),[]),('not another program',world(['C:\\x.exe']),[])):
    ended.clear();native.psutil=w;ok=native_mend();check(text,ended==want and ok==bool(want),(ended,ok))
native.psutil=real
p=subprocess.run([sys.executable,__file__,'leave'],capture_output=True,text=True,timeout=30);check('Drift can be closed while Windows hangs',p.returncode==0 and p.stdout.strip()=='hangs',(p.returncode,p.stdout,p.stderr[-300:]))
print(f'{len(bad)} failed: {bad}' if bad else 'A Windows that does not answer is noticed and repaired',flush=True);finish(bool(bad))
