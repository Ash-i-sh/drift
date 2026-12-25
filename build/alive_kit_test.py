"""The guide for people who make a living character, and the kit it describes. Blender is not needed: drawn stand-ins take the place of the renders.

    toolchain/py/python.exe build/alive_kit_test.py"""
import ast,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path.insert(0,'app');sys.dont_write_bytecode=True
from PIL import Image,ImageDraw
bad=[]
def check(name,ok,why=''):
    print('ok  ' if ok else 'FAIL',name,'' if ok else why,flush=True)
    if not ok:bad.append(name)
GUIDE=Path('characters/LIVING_CHARACTERS.md');KIT=Path('build/real/alive');text=GUIDE.read_text('utf8')

# ---- the guide says what is there
def anchors(p):x=p.read_text('utf8');return {re.sub(r'[^\w\- ]','',h.strip().lower()).replace(' ','-') for h in re.findall(r'^#+ (.+)$',x,re.M)}|set(re.findall(r'id="([^"]+)"',x))
gone=[]
for to in re.findall(r'\]\(([^)]+)\)',text):
    if to.startswith('http'):continue
    file,_,a=to.partition('#');p=(GUIDE.parent/file).resolve() if file else GUIDE
    if not p.exists() or a and a not in anchors(p):gone.append(to)
check('every file and heading the guide points to is there',not gone,gone)
make=(KIT/'make.py').read_text('utf8');used=set(re.findall(r'make\.py (\w+)',text));known=set(re.findall(r"'(\w+)'",make[make.index('def main'):]))
check('every command in the guide exists',used and used<=known,used-known)
tree=ast.parse((KIT/'rig/director.py').read_text('utf8'));ROWS=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=='ROWS')
table=text[text.index('| Move | Pictures'):];told=set(re.findall(r'`([a-z-]+)`','\n'.join(l.split('|')[1] for l in table.split('\n\n')[0].splitlines()[2:])))
check('the guide lists every move the kit makes',told==set(ROWS),told^set(ROWS))
import character_library as L
check('and the limits the app has',all(s in text for s in (f'{L.MAX_PIXELS//10**6} million pixels',f'{L.MAX_ZIP//10**6} MB')),(L.MAX_PIXELS,L.MAX_ZIP))
for page,link in ((Path('README.md'),'characters/LIVING_CHARACTERS.md'),(Path('characters/README.md'),'LIVING_CHARACTERS.md'),(Path('website/index.html'),'blob/main/characters/LIVING_CHARACTERS.md')):
    check(f'{page} leads to the guide',link in page.read_text('utf8'))
own=re.compile(r'(?<![A-Za-z])[A-Z]:[/\\]|/Users/|AppData|scratchpad');here=[(f.name,m[0]) for f in KIT.rglob('*') if f.suffix in ('.py','.md','.json') and (m:=own.search(f.read_text('utf8').replace("os.environ.get('WINDIR', 'C:/Windows')",'')))]
check('no path of one computer is left in the kit',not here,here)
check('no long dashes',not re.search('[\u2013\u2014]',text+''.join(f.read_text('utf8') for f in KIT.rglob('*.md'))))

# ---- from the starter to a character Drift can draw, in a project of its own
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    root=Path(t)/'drift';shutil.copytree(KIT,root/KIT,ignore=shutil.ignore_patterns('__pycache__'));shutil.copytree('app',root/'app',ignore=shutil.ignore_patterns('__pycache__'));(root/'characters').mkdir()
    env={**os.environ,'PYTHONIOENCODING':'utf8'};env.pop('DRIFT_WORK',None)
    def run(*a):r=subprocess.run([sys.executable,str(root/KIT/'make.py'),*a],capture_output=True,text=True,encoding='utf8',env=env,cwd=t);return r.returncode,r.stdout+r.stderr
    code,said=run('new','my-friend');about=root/'characters/my-friend/character.json'
    check('a new character has a script and an entry',code==0 and (root/KIT/'my-friend/my-friend.py').is_file() and about.is_file(),said)
    d=json.loads(about.read_text('utf8'));check('with its own name',(d['id'],d['name'],d['version'])==('my-friend','My Friend',1),d['name'])
    check('one that is there is not written over',run('new','my-friend')[0]!=0);check('nor is a name taken that Drift does not',run('new','My Friend')[0]!=0 and run('new','../x')[0]!=0)
    import cast
    check('its small look can be drawn at once',cast.Character(about.parent).body=='climber')
    cfg=json.loads((root/KIT/'my-friend/pack.json').read_text('utf8'));out=root/'dist/alive/my-friend/renders';out.mkdir(parents=True);PPU=3
    for row,(kind,n,fps) in ROWS.items():
        frames=[]
        for i in range(n):
            w=2*(i%2);im=Image.new('RGBA',(96,96));ImageDraw.Draw(im).ellipse((33-w,20,63+w,48+round(cfg['foot']*PPU)-1),fill='#e79a5b');im.save(out/f'{row}-{i:02d}.png')
            at={'head-x':0,'head-y':-5,'head-a':0,'carry-x':4,'carry-y':2,'shoulder-x':3,'shoulder-y':-2}
            if kind=='rope':at.update({'grip-x':-3,'grip-y':-9,'slack':3})
            frames.append(at)
        (out/f'{row}.json').write_text(json.dumps(dict(kind=kind,fps=fps,ppu=PPU,left=-16,top=-16,frames=frames)))
    for k in ('head','head-shut','headphones'):im=Image.new('RGBA',(60,60));ImageDraw.Draw(im).ellipse((8,8,52,52),fill='#e79a5b');im.save(out/f'{k}.png')
    (out/'heads.json').write_text(json.dumps(dict(left=-10,top=-10,ppu=PPU)))
    code,said=run('pack','my-friend');check('the pack is made and nothing is wrong with it',code==0 and 'NOTHING WRONG' in said,said[-600:])
    code,said=run('install','my-friend');look=cast.Character(about.parent,True);check('installed, Drift takes it as one living body',code==0 and look.parts and look.parts.living and set(ROWS)<=set(look.parts.motion),said[-300:])
    ask=root/'ask.py';ask.write_text("""import sys;sys.path.insert(0,'app')
from pathlib import Path
from PySide6.QtGui import QGuiApplication
app=QGuiApplication([]);import packs
class Shelf:cast={};actors=Path('none')
shelf=Shelf()
try:packs.Packs.load_cast(shelf)
finally:print(sorted(shelf.cast))
""")
    seen=subprocess.run([sys.executable,str(ask)],capture_output=True,text=True,env=env,cwd=root)
    check('and lists it without another step',"'my-friend'" in seen.stdout,seen.stdout+seen.stderr[-400:])
    j=json.loads((out/'greeting.json').read_text());j['frames'][3]['grip-x']+=1;(out/'greeting.json').write_text(json.dumps(j))
    code,said=run('pack','my-friend');check('a fist that slides on the rope is found','greeting: the grip moves' in said,said[-300:])
    (out/'walk-05.png').unlink();code,said=run('pack','my-friend');check('and so is a missing picture','walk-05: the picture is missing' in said,said[-300:])
print(f'{len(bad)} failed: {bad}' if bad else 'The guide and the kit fit together',flush=True);sys.stdout.flush();os._exit(bool(bad))
