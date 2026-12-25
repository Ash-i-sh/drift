"""The planner as a live demo on the website: website/planner/, made from the page Drift ships (planner/web) and the stand-in for Drift its tests use (planner/test).

    python build/site_planner.py            brings the demo up to date
    python build/site_planner.py --check    says what is out of date, and fails then

Run it again after every change in planner/web, planner/test or app/holidays.json. Then: node --test build/site_planner_test.mjs

Made here, never by hand:  index.html  files.js  app/** (planner/web)  drift/** (the stand-in, and the holidays)
Written by hand:           demo.js (starts it)  example.js (the life that fits today)  demo.css (the bar and the note for phones)
The few places where a page in a browser has to differ from the window of Drift are listed in CHANGES. When planner/web has moved on
and such a place is no longer there, this stops and says so, instead of quietly making a demo that says something wrong."""
import sys,re,json
from pathlib import Path
HOME=Path(__file__).resolve().parents[1];WEB=HOME/'planner/web';TEST=HOME/'planner/test';OUT=HOME/'website/planner'
STAND=('fake.js','fakeday.js','fakelife.js','fakehome.js','fixture.js');OWN=('demo.js','example.js','demo.css','day.webp','dusk.webp','night.webp')   # The pictures are the meadow of Today at 10:40, 18:02 and 21:40, without kites.
# file: [(what stands there, what the demo has)]. Each has to be there exactly once.
CHANGES={
    'main.js':[
        # A browser keeps its own keys and its own menu: reload, print, find and the right button.
        ("if(ctrl&&['KeyF','KeyG','KeyP','KeyS','KeyR','KeyU','KeyJ'].includes(e.code)){took();return}","if(ctrl&&['KeyF','KeyG','KeyP','KeyS','KeyR','KeyU','KeyJ'].includes(e.code))return;"),
        ("addEventListener('contextmenu',e=>{if(!e.target.closest?.('input,textarea'))e.preventDefault()});",'')],
    'pages/settings.js':[
        # Where things lie is another place here.
        ("lies.replaceChildren('Everything you write lies in one folder: ',el('code','',mac?'Library/Application Support/Drift':'AppData\\\\Local\\\\Drift'),'. Copy it, and you have all of it twice.')",
         "lies.replaceChildren('This is a demo: what you write stays in this tab, and is gone when you close it. In Drift it lies in one folder on your computer: ',el('code','','AppData\\\\Local\\\\Drift'),'.')"),
        ("title:'Only on this computer'","title:'Only in this tab'"),
        ("put(asks,t.sky?.known&&t.sky.place?`For the forecast Drift asks for the weather of ${t.sky.place}. Nothing you write goes along.`:'There is no account, and nothing you write goes anywhere.')","put(asks,'There is no account, and nothing you write goes anywhere.')"),
        # Ctrl and N opens a window of the browser. Ctrl and K does the same in Drift, and works here too.
        ("[['Ctrl','N'],'Write something down, wherever you are']","[['Ctrl','K'],'Write something down, wherever you are']")],
    'pages/journal.js':[('A page for each day. It stays on this computer.','A page for each day. In this demo it stays in this tab.')],
    'pages/money.js':[('Everything stays on this computer.','In this demo everything stays in this tab.')],
    # What is fetched later is here from the beginning, so that every page also opens without a connection.
    'pages/calm.js':[("(await (await fetch(new URL('../sessions.json',import.meta.url))).json()).sessions","(await import('../sessions.js')).default.sessions")],
    'sound.js':[("worker = new URL('sound.worker.js', import.meta.url).href","worker = globalThis.demoKitchen || new URL('sound.worker.js', import.meta.url).href")],
}
TITLE='Try the planner of Drift';SAY='The planner of Drift, live in your browser: twelve pages with example data. What you write stays in this tab.'
HEAD=f'''<title>{TITLE}</title>
<meta name="description" content="{SAY}">
<meta property="og:title" content="{TITLE}"><meta property="og:description" content="{SAY}"><meta property="og:type" content="website">
<link rel="icon" href="../assets/icon.png">'''
BODY='''<aside id="demo" aria-label="About this demo">
<p><b>Demo<i> with example data</i>.</b> What you write stays in this tab<i> and is gone when you close it</i>.</p>
<a href="../#planner">Back to the site</a>
<a class="get" href="../#download">Download Drift</a>
<button type="button" id="demo-shut" aria-label="Close this note" title="Close this note"><svg viewBox="0 0 10 10" aria-hidden="true"><path d="M1 1l8 8M9 1L1 9"/></svg></button>
</aside>
<p id="wait" role="status">The planner is on its way.</p>
<section id="gate" aria-labelledby="gate-title">
<div>
<h1 id="gate-title">The planner is made for a wide screen.</h1>
<p><span id="gate-say">In Drift it is a window on a Windows computer.</span><span id="film" hidden> This film shows it in use.</span></p>
<video id="tour" controls playsinline preload="none" width="1280" height="800" aria-label="A film of the planner in use" hidden></video>
<button type="button" id="anyway">Try it anyway</button>
<p class="small">The demo is full of example data. What you write stays in this tab and is gone when you close it.</p>
<p class="small"><a href="../#planner">Back to the site</a></p>
</div>
</section>
<noscript><p id="off">The demo runs with JavaScript, which is switched off here. <a href="../assets/planner/tour.mp4">See the film instead</a>, or go <a href="../">back to the site</a>.</p></noscript>'''
def once(text,old,new,where):
    n=text.count(old)
    if n!=1:raise SystemExit(f'{where}: this stands there {n} times, not once. See CHANGES and page() in build/site_planner.py.\n    {old[:160]}')
    return text.replace(old,new)
def bare(text):
    """Without the long comments that explain each function of three.js. The licence stays."""
    return re.sub(r'(?m)^[ \t]*/\*\*(?!\s*\n?\s*\*?\s*@license)[\s\S]*?\*/[ \t]*\n','',text)
def reads(name,files,seen):
    """This file and every file it needs before it can begin, the deepest first."""
    if name in seen:return
    seen[name]=False
    for to in re.findall(r'(?:^|[;}\s])(?:import|export)\b[^;\'"()]*?(?:from\s*)?[\'"](\.[^\'"]+)[\'"]',files[name].decode('utf8')):
        path=[]
        for part in [*name.split('/')[:-1],*to.split('/')]:
            if part=='..':path.pop()
            elif part!='.':path.append(part)
        to='/'.join(path)
        if to not in files:raise SystemExit(f'{name} asks for {to}, which is not there')
        reads(to,files,seen)
    seen.pop(name);seen[name]=True
def page():
    """index.html of the planner, with its own content policy, and around it what belongs to the demo."""
    t=(WEB/'index.html').read_text('utf8');where='planner/web/index.html'
    t=once(t,'<title>Drift planner</title>\n<link rel="icon" href="data:,">',HEAD,where)
    t=once(t,'width=device-width"','width=device-width,initial-scale=1"',where)
    t=once(t,"worker-src 'self';","worker-src 'self' blob:;",where)   # Only its own files, as in Drift. blob: is the kitchen of the sounds, kept for when there is no connection.
    t=once(t,'href="look.css"','href="app/look.css"',where);t=once(t,'<link rel="stylesheet" href="pages/pages.css">','<link rel="stylesheet" href="app/pages/pages.css">\n<link rel="stylesheet" href="demo.css">',where)
    t=once(t,'<script type="module" src="main.js"></script>','<script type="module" src="demo.js"></script>',where);t=once(t,'<body data-app>','<body>\n'+BODY,where)
    return once(t,'<!doctype html>\n','<!doctype html>\n<!-- Made by build/site_planner.py from planner/web. Do not change it here. -->\n',where)
def made():
    """Every file that is made, as {name: bytes}."""
    out={}
    for p in sorted(WEB.rglob('*')):
        name=p.relative_to(WEB).as_posix()
        if not p.is_file() or name=='index.html' or any(a[:1] in '._' for a in name.split('/')):continue
        t=p.read_text('utf8').replace('\r\n','\n')
        for old,new in CHANGES.get(name,()):t=once(t,old,new,'planner/web/'+name)
        if name=='sessions.json':name,t='sessions.js','// Made by build/site_planner.py from planner/web/sessions.json.\nexport default '+json.dumps(json.loads(t),ensure_ascii=False,separators=(',',':'))+';\n'
        out['app/'+name]=(bare(t) if name.startswith('three/') and name.endswith('.js') else t).encode()
    if missing:=[a for a in CHANGES if 'app/'+a not in out]:raise SystemExit(f'planner/web no longer has {missing}. See CHANGES in build/site_planner.py.')
    for name in STAND:out['drift/'+name]=(TEST/name).read_text('utf8').replace('\r\n','\n').encode()
    days=json.loads((HOME/'app/holidays.json').read_text('utf-8-sig'))['IN']
    out['drift/holidays.js']=('// The holidays of the example, made by build/site_planner.py from app/holidays.json.\nexport default '+json.dumps(days,ensure_ascii=False,separators=(',',':'))+';\n').encode()
    # What the first page needs is asked for at once, the rest as soon as that page stands.
    own={a:(OUT/a).read_bytes() for a in OWN if a.endswith('.js') and (OUT/a).is_file()};files={**out,**own,'files.js':b''};first={}
    for a in ('app/main.js','drift/fake.js','example.js','app/pages/today.js','app/meadow.js'):reads(a,files,first)
    rest={}
    for a in sorted(out):
        if a.endswith('.js') and a not in first and a!='app/sound.worker.js':reads(a,files,rest)
    rows=lambda l:'[\n'+''.join(f"  '{a}',\n" for a in l)+']'
    out['files.js']=f"// Made by build/site_planner.py. FIRST: what the first page needs. LATER: the other pages.\nexport const FIRST={rows(first)};\nexport const LATER={rows(a for a in rest if a not in first)};\n".encode()
    out['index.html']=page().encode()
    return out
def main():
    if absent:=[a for a in OWN if not (OUT/a).is_file()]:raise SystemExit(f'website/planner lacks {absent}, which are written by hand')
    want=made();have={p.relative_to(OUT).as_posix():p for p in OUT.rglob('*') if p.is_file()};bad=[]
    for name,data in want.items():
        if name not in have:bad.append((name,'is missing'))
        elif have[name].read_bytes().replace(b'\r\n',b'\n')!=data:bad.append((name,'is out of date'))
    bad+=[(a,'is left over') for a in have if a not in want and a not in OWN]
    if '--check' in sys.argv:
        for a,why in bad:print(f'website/planner/{a} {why}')
        print('The demo of the planner is out of date. Run: python build/site_planner.py' if bad else f'The demo of the planner is up to date, {len(want)} files');return bool(bad)
    for a,why in bad:
        p=OUT/a
        if why=='is left over':p.unlink();[d.rmdir() for d in p.parents if d!=OUT and OUT in d.parents and not any(d.iterdir())]
        else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(want[a])
    print(f'website/planner: {len(bad)} of {len(want)} files written, {sum(map(len,want.values()))/1e6:.1f} MB in all')
if __name__=='__main__':sys.exit(main())
