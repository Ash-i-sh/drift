"""One path for each tracker, both ways: a click in the tab is seen in the planner, a change in the planner is seen in the tab. With the real Hub in folders of its own and the real DriftPlanner.exe with the real page, on a desktop that nobody sees.

    toolchain/py/python.exe build/planner_join_test.py [--pictures folder]        (one run takes about a minute)"""
import json,os,shutil,subprocess,sys,tempfile;from pathlib import Path
HERE=Path(__file__).resolve();ROOT=HERE.parents[1];APART='DRIFT_APART' in os.environ
def apart():
    import win32service,win32con,win32process,win32event,win32api,msvcrt
    desk=win32service.CreateDesktop('DriftPlannerJoin',0,win32con.GENERIC_ALL,None);s=win32process.STARTUPINFO();s.lpDesktop='winsta0\\DriftPlannerJoin';s.dwFlags=win32con.STARTF_USESTDHANDLES;me=win32api.GetCurrentProcess();sys.stdout.flush()
    s.hStdOutput=s.hStdError=win32api.DuplicateHandle(me,msvcrt.get_osfhandle(1),me,0,True,win32con.DUPLICATE_SAME_ACCESS);os.environ['DRIFT_APART']='1'
    p,*_=win32process.CreateProcess(None,subprocess.list2cmdline([sys.executable,'-u',str(HERE),*sys.argv[1:]]),None,None,True,win32con.CREATE_NO_WINDOW,None,str(ROOT),s)
    if win32event.WaitForSingleObject(p,240000):win32process.TerminateProcess(p,1);return 1
    return win32process.GetExitCodeProcess(p)
if __name__=='__main__' and not APART:sys.exit(1 if apart() else 0)
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path[:0]=['app','build']
import film
from film import Film,Clock,finish
from drift import *
import planner,tasks,trackers,report,yearpages as Y
import planner_window_test as W,psutil
from PySide6.QtTest import QTest
clock_=film.real[1];bad=[];caught=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more)[:700] if not ok else ''),flush=True);bad.append(text) if not ok else None
said=report.caught;report.caught=lambda ex,where='',*a:(caught.append((where,repr(ex))),said(ex,where,*a))[1]
def until(f,limit=8):
    end=clock_()+limit
    while not f():
        if clock_()>end:return False
        QTest.qWait(5)
    return True
f=Film(size=(500,284),music=False,season='Off',character='None',clock24=True,start=8,end=22,tabs=['Year','Home','Tasks','Timer']);h=f.h;i=f.i;h.next.clear();h.job=lambda *a:None;o=h.o;b=h.daybook;P=h.planner;room=Path(tempfile.mkdtemp(prefix='drift-join-'));Clock.base=dt.datetime(2026,12,24,10,12).timestamp()-Clock.at;now=lambda:dt.datetime.now();today=now().date();iso=today.isoformat()
# A day as somebody might have it.
new=lambda text,**m:tasks.make(dict(text=text,**m),now());rows=[new('Read 20 minutes',repeat='daily',at=1260),new('Water the plants',repeat='daily',at=1140),new('Morning walk',repeat='daily',at=420),new('Send the draft',date=iso,at=960),new('Buy bread',date=iso,at=1110),new('Long walk by the river',date=(today+dt.timedelta(2)).isoformat(),at=630)];o['tasks'][:]=rows;tasks.mark_ids(o['tasks'])
for id,more in (('reading',dict(on=True)),('medicine',dict(on=True,parts=['Morning','Noon','Evening'])),('money',dict(on=True,unit='\u20b9')),('movement',dict(on=True)),('without',dict(on=True))):trackers.change(h,id,**more)
h.opens=True;calls=trackers.new(h,'Calls home','count',goal=2,unit='calls')
for id,v in dict(sleep=[-30,410],mood=3,energy=2,reading=12,medicine=1,money=240).items():trackers.put(h,id,iso,v)
o['water']=3;gid=trackers.set_goal(h,dict(name='Fix the balcony',date='2027-01-30',steps=[dict(text='Measure the boards'),dict(text='Buy the paint'),dict(text='Sand the rail')]));o['date']=iso;h.save();h.refresh()
PROBE='''// Only in the test: it looks at the page and presses what a person would press.
const host=window.chrome.webview,wait=ms=>new Promise(r=>setTimeout(r,ms)),all=s=>[...document.querySelectorAll(s)],told=[];addEventListener('error',e=>told.push(String(e.message)));addEventListener('unhandledrejection',e=>told.push(String(e.reason?.message||e.reason)));
const find=m=>all(m.sel).filter(e=>!m.text||e.textContent.trim()===m.text||e.getAttribute('aria-label')===m.text)[m.n||0];
const can={errors:()=>told,text:m=>all(m.sel).map(e=>e.textContent.trim()),view:()=>({...document.documentElement.dataset,w:innerWidth,h:innerHeight}),has:m=>!!find(m),label:m=>find(m)?.getAttribute('aria-label')||'',
  async click(m){const e=find(m);if(!e)return 'not there';if(e.disabled)return 'disabled';e.focus();e.click();await wait(30);return 'ok'},
  state:m=>find(m)?.getAttribute(m.name)||'',
  write(m){const e=find(m);if(!e)return 'not there';e.focus();e.value=m.value;e.dispatchEvent(new Event('input',{bubbles:true}));return 'ok'},
  fill(m){const e=find(m);if(!e)return 'not there';e.focus();e.select?.();document.execCommand('insertText',false,m.value);return e.value},
  go(m){planner.ctx.go(m.page,m.more||{});return 'ok'},scene:()=>({living:planner.ctx.scene.living,broken:planner.ctx.stage.broken(),still:document.querySelectorAll('.hero[data-plain]').length}),
  field(m){const f=all('dialog .field').find(f=>f.querySelector('label')?.textContent===m.label),i=f?.querySelector('input,textarea');if(!i)return 'no field, only '+all('dialog .field label').map(e=>e.textContent);i.value=m.value;i.dispatchEvent(new Event('input',{bubbles:true}));return 'ok'},
  key(m){const e=document.activeElement||document.body;for(const type of ['keydown','keyup'])e.dispatchEvent(new KeyboardEvent(type,{key:m.key,code:m.code||m.key,ctrlKey:!!m.ctrl,bubbles:true,cancelable:true}));return 'ok'}};
host.addEventListener('message',async e=>{const m=e.data;if(!m?.probe)return;let value;try{value=await can[m.probe](m)}catch(x){value='mistake: '+x.message}host.postMessage({answer:m.k,value})});'''
page=room/'page';shutil.copytree('planner/web',page);x=(page/'index.html').read_text('utf8');(page/'index.html').write_text(x.replace('</head>','<script type="module" src="probe.js"></script>\n</head>'),'utf8');(page/'probe.js').write_text(PROBE,'utf8')
exe=os.environ.get('DRIFT_PLANNER_EXE') or str(W.planner_host.build(room/'app')[0]);guard=W.Guard();answers={};count=[0]
P.command=lambda:([exe,'--data',str(room/'data'),'--page',str(page),'--hidden','1','--test','1'],str(room));P.said.connect(lambda c,kind,m:answers.__setitem__(m['answer'],m['value']) if kind=='page' and 'answer' in m else None)
class Seen:
    def __init__(s,p):s.p=p;s.keys=False
def ask(what,limit=15,**m):count[0]+=1;k=count[0];P.child.put(json.dumps(dict(m,probe=what,k=k)));return answers.pop(k) if until(lambda:k in answers,limit) else 'no answer'
here=lambda name:(ask('go',page=name),until(lambda:ask('view').get('page')==name,20),QTest.qWait(250))[0]
row=lambda sel,page='health':' '.join(ask('text',sel=f'#page-{page} {sel}') or [''])
press=lambda sel,page='health',text='',n=0:ask('click',sel=f'#page-{page} {sel}',text=text,n=n)
def sheet(go='.go',**values):
    """The sheet that is open: what stands under a label gets a value, then its button is pressed."""
    if not until(lambda:ask('has',sel='dialog[open]')):return 'no sheet'
    for label,v in values.items():
        if (r:=ask('field',label=label.replace('_',' '),value=v))!='ok':return r,label
    return ask('click',sel='dialog[open] '+go)
def tab(name):i.showpanel('Year');i.leaveAt=0;Y.go(i,name);[(setattr(i,'leaveAt',0),f.step(),f.shot('#808080')) for _ in range(50)]
def words():
    import yearview as V
    V.heard=[];f.step();f.shot('#808080');a=[t for t,_,_ in V.heard];V.heard=None;return a
def touch(key):i.leaveAt=0;f.step();f.shot('#808080');i.activate(key)
val=lambda id:trackers.value(h,id,iso)
PICS=sys.argv[sys.argv.index('--pictures')+1] if '--pictures' in sys.argv else ''
def photo(name):
    if not PICS:return
    from PySide6.QtGui import QImage
    hs=[a for a,_ in W.windows({P.child.pid,*[c.pid for c in psutil.Process(P.child.pid).children(recursive=True)]}) if W.u.IsWindowVisible(a) and W.rect(a)[2]-W.rect(a)[0]>600]
    if hs:w,t,d=W.picture(hs[0]);Path(PICS).mkdir(parents=True,exist_ok=True);QImage(d,w,t,QImage.Format_RGB32).copy().save(str(Path(PICS)/f'{name}.jpg'),'jpg',90)
def begin():
    P.ready();until(lambda:P.child and P.child.proc,20);W.Window.all.append(Seen(P.child.proc));check('the real window with the real page says hello',until(lambda:P.up,60),[*P.log]);P.want=dict(view='health');P.open(i.scr);check('it opens',until(lambda:P.shown,40),[*P.log]);check('on the page that was asked for',until(lambda:ask('view').get('page')=='health',30),ask('view'))
    on=[t['id'] for t in P.topics()['life']['list'] if t['on'] and t['id'] not in ('journal','energy','focus','rest','reading')];check('every tracker has its place there',until(lambda:all(ask('has',sel=f'#page-health [data-id="{t}"]') for t in on)),[t for t in on if not ask('has',sel=f'#page-health [data-id="{t}"]')])
def both(name,there,back):
    """there: the tab does it and the page shows it. back: the page does it and the tab shows it."""
    for way,(do,seen) in (('tab to planner',there),('planner to tab',back)):
        try:r=do();ok=until(seen);check(f'{name}, {way}',ok,(r,words(),ask('view')))
        except Exception:
            import traceback;check(f'{name}, {way}',False,traceback.format_exc()[-600:])
heard=lambda t:any(t in a for a in words())
def health():
    here('health');tab('health');of=lambda id:row(f'[data-id="{id}"]')
    both('Water',(lambda:touch('thing:water'),lambda:'4 of 8' in of('water')),(lambda:press('[data-id="water"] .go'),lambda:o['water']==5 and heard('5 of 8 glasses')))
    def sleep():touch('thing:sleep');touch('set:b:15');touch('set:keep')
    both('Sleep',(sleep,lambda:'7 h 35 min' in row('.night')),(lambda:(press('.night .go'),sheet(Fell_asleep_at='22:15',Woke_up_at='06:45')),lambda:val('sleep')==[-105,405] and heard('8 h 30 min')))
    def mood():touch('thing:mood');touch('set:mood:5');touch('set:energy:4');touch('set:done')
    both('Mood and energy',(mood,lambda:val('mood')==5 and val('energy')==4 and 'Very good' in of('mood') and 'Lively' in of('mood')),(lambda:(press('[data-id="mood"] .feel button',n=1),press('[data-id="mood"] .force button',n=2)),lambda:val('mood')==2 and val('energy')==3 and heard('A bit low')))
    touch('set:leaf')
    both('Reading',(lambda:touch('thing:reading'),lambda:val('reading')>12 and f'{val("reading"):g} of 20' in of('reading')),(lambda:press('[data-id="reading"] .go'),lambda:val('reading')==22 and heard('22 of 20 pages')))
    both('Medicine',(lambda:touch('thing:medicine'),lambda:'2 of 3' in of('medicine')),(lambda:press('[data-id="medicine"] .go'),lambda:val('medicine')==7 and heard('3 of 3')))
    both('Movement',(lambda:touch('thing:movement'),lambda:val('movement')==10 and '10 of 30' in of('movement')),(lambda:press('[data-id="movement"] .go'),lambda:val('movement')==20 and heard('20 of 30 min')))
    press(f'[data-id="{calls}"] .go');check('One of my own, planner to Drift',until(lambda:val(calls)==1),val(calls));trackers.put(h,calls,iso,2);h.save();h.refresh();check('One of my own, Drift to planner',until(lambda:'2 of 2' in of(calls)),of(calls))
    past=(today-dt.timedelta(11)).isoformat();trackers.change(h,'without',since=past);h.save();h.refresh();check('Days without, Drift to planner',until(lambda:'11 days' in of('without')),of('without'));press('[data-id="without"] .go');check('Days without, planner to Drift',until(lambda:'Since today' in of('without')),(of('without'),trackers.find(h,'without')))
    ask('click',sel='#note button');check('and Undo in the planner takes it back in Drift',until(lambda:'11 days' in of('without') and trackers.find(h,'without')['since']==past),of('without'))
    b.count(iso,focus=1500,rest=240);h.refresh();check('Focus and rest from the timer stand in the planner',until(lambda:'25 min of focus' in of('three') and '4 min of rest' in of('three')),of('three'))
def habits():
    ids=[tasks.ident(r) for r in rows];a,c=ids[0],ids[1];here('habits');tab('habits');tick=lambda q:ask('state',sel=f'#page-habits [data-key="{q}"] .ticker',name='aria-pressed')
    both('A habit',(lambda:touch('habit:'+a),lambda:tick(a)=='true'),(lambda:press(f'[data-key="{c}"] .ticker','habits'),lambda:tasks.ticked(tasks.find(o['tasks'],c),now()) and words() and next(r for r in Y.book(i).leaves['habits'].rows if r['id']==c)['done']))
    here('today');check('Today shows both of them done',until(lambda:'2 of 2 done today' in row('.habits','today')),row('.habits','today'))
def goals():
    here('goals');tab('goals');step=lambda:next(k for _,k in i.items if k and k.startswith('step:'));card=f'[data-key="{gid}"]'
    both('A goal',(lambda:touch(step()),lambda:'1 of 3' in row(card,'goals')),(lambda:press(card+' .ticker[aria-pressed=false]','goals'),lambda:sum(bool(s['done']) for s in trackers.steps(trackers.goal(h,gid)))==2 and heard('2 of 3 steps')))
def house():
    """A plant, a bill and what is spent: written down in the planner, seen in the notch, and the other way."""
    here('money');press('.off button','money');check('Money opens when somebody wants it',until(lambda:P.topics()['money']['on'] and 'spent' in P.topics()['money']),(row('','money')[:300],P.topics()['money']))
    here('home');act=lambda what,m:P.act(what,m);r=[act('home.new',dict(kind='plant',name='Monty',rhythm=dict(type='every',n=4,unit='days'),last='')),act('home.new',dict(kind='bill',name='Broadband',amount=799,rhythm=dict(type='month',day=24)))];h.refresh();tab('home')
    check('what the house asks for stands in both',until(lambda:heard('Monty') and heard('Broadband') and 'Monty' in row('.window','home') and 'Broadband' in row('.bills','home')),(r,words(),row('.bills','home')))
    bill=lambda:next(a for a in P.topics()['home']['items'] if a['name']=='Broadband');plant=lambda:next(a for a in P.topics()['home']['items'] if a['name']=='Monty');spent=lambda:P.topics()['money']['spent'];was=spent()
    press(f'[data-key="{bill()["id"]}"] .ticker','home');check('A bill paid in the planner is spent money in Drift',until(lambda:spent()==was+799 and bill()['state']!='now'),(was,spent(),bill()))
    k=next((k for _,k in i.items if k and plant()['id'] in k),'');touch(k);check('A plant watered in the notch is watered in the planner',until(lambda:plant()['state']!='now' and 'Water today' not in row('.window','home')),(k,plant(),row('.window','home')))
    here('money');ask('fill',sel='#page-money .now form input',value='60 auto');press('.now form button[type=submit], .now form .go','money');check('What is spent in the planner is spent in Drift',until(lambda:spent()==was+859),(was,spent(),ask('text',sel='#page-money .card h2')))
def week():
    here('today');tab('week');d=(today+dt.timedelta(1)).isoformat();r=P.act('task.add',dict(text='Buy a lamp tomorrow at 11am'));h.refresh();f.step();f.shot('#808080');at=next(r for r,k in i.items if k=='day:'+d).center()
    for n in range(12):Y.tip(i,at.x()+n%2,at.y());i.leaveAt=0;f.step();f.shot('#808080')
    check('What is written in the planner stands on its day in the notch',until(lambda:heard('Buy a lamp')),(r,words()))
    touch('day:'+d);check('and a press on that day opens the planner there',until(lambda:ask('view').get('page')=='week' and any('Buy a lamp' in t for t in ask('text',sel='#page-week .card'))),(ask('view'),ask('text',sel='#page-week h1')))
    here('journal');ask('write',sel='#page-journal textarea',value='The first snow. Long walk with Asha.');until(lambda:False,1);here('today');check('The journal, planner to Drift',until(lambda:'first snow' in json.dumps(b.days.get(iso,{}))),b.days.get(iso))
    check('and a word in it is found again',P.act('journal.find',dict(text='asha'))['days']==[iso])
def opens():
    """The tab opens the planner on the page it shows, and every page draws in the real window."""
    for name,page in (('health','health'),('habits','habits'),('home','home'),('week','week'),('goals','goals'),('year','year')):tab(name);i.activate('open');check(f'the tab opens {page}',until(lambda:ask('view').get('page')==page,12),ask('view'))
    for page in ('today','week','habits','health','goals','home','money','books','journal','calm','year','settings'):
        here(page);QTest.qWait(1800);photo(page);s=ask('scene')
        if s['broken']:check(f'{page} draws',False,s)
    check('the meadow is alive in the real window',until(lambda:ask('scene')['living'],20),ask('scene'))
    check('the page complained about nothing',not (e:=ask('errors')),e);me=psutil.Process(P.child.pid);fam=[me,*me.children(recursive=True)];print('     memory of the window and its browser',round(sum(p.memory_info().private for p in fam)/2**20),'MB in',len(fam),'processes')
def ending():
    """Drift ends while somebody writes, without a pause that would have sent it."""
    here('journal');text=''
    for a in 'A long day. In the morning we walked':text+=a;ask('write',sel='#page-journal textarea',value=text)
    had=b.day(iso)['page'];t=clock_();h.guard(P.stop);t=clock_()-t;check('the words just written are in Drift when it ends',b.day(iso)['page']==text!=had and t<2.2,(had,b.day(iso)['page'],t));print(f'     {1000*t:.0f} ms until it was gone, before that Drift had {had!r}')
try:
    for part in (begin,health,habits,goals,house,week,opens,ending):
        t=clock_();print('--',part.__name__,flush=True)
        try:part();print(f'     {clock_()-t:.1f} s')
        except Exception:
            import traceback;check(part.__name__+' ran to its end',False,traceback.format_exc().splitlines()[-1])
    guard.go=False;check('no window was ever on a screen and none took the keyboard',not guard.seen,guard.seen);check('Drift itself complained about nothing',not caught,caught)
finally:
    h.guard(P.stop)
    for _ in range(40):
        shutil.rmtree(room,ignore_errors=True)
        if not room.exists():break
        film.real_sleep(.25)
print(f'{len(bad)} failed: {bad}' if bad else 'The tab and the planner agree');finish(bool(bad))
