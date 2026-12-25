"""Gets a version ready to publish. See PUBLISHING.md.

    python build/release.py repo owner/name        set the GitHub repository
    python build/release.py version 1.1.0          set the version
    python build/release.py                        test, pack, check and copy the downloads to the website
    python build/release.py check                  check the packages in dist/ only"""
import sys,re,json,zipfile,shutil,subprocess
from pathlib import Path
CH=Path('app/channel.json');PAGE=Path('website/index.html');FILES=('Drift-Windows-x64.zip','Drift-Apple-Silicon.zip','Drift-Intel.zip','Drift-Browser.zip')
def put(**k):
    d={**json.loads(CH.read_text('utf-8-sig')),**k};CH.write_text(json.dumps(d)+'\n','utf8',newline='\n');print(d)
def repo(name):
    if name and not re.fullmatch(r'[\w.-]+/[\w.-]+',name):raise SystemExit('Write it as owner/name')
    put(repo=name);base=f'https://github.com/{name}/releases/latest/download/' if name else 'downloads/'
    site='https://{}.github.io/{}/'.format(*name.lower().split('/')) if name else '';text=re.sub(r'(og:image" content=")[^"]*',lambda m:m[1]+site+'assets/share.jpg',PAGE.read_text('utf8'))
    PAGE.write_text(re.sub(r'href="(?:downloads/|https://github\.com/[^"]+/releases/latest/download/)(Drift-[\w-]+\.(?:zip|dmg))"',lambda m:f'href="{base}{m[1]}"',text),'utf8',newline='\n')
def check():
    """The packages hold exactly the files of this folder, and every link in the documents leads somewhere."""
    from bundle import code,papers,VERSION
    bad=[]
    for name in FILES:
        with zipfile.ZipFile(Path('dist')/name) as z:
            names=set(z.namelist());bad+=[f'{name}: {a}' for a in ([z.testzip()] if z.testzip() else [])]
            if 'Browser' in name:want=[('Drift-Browser/'+p.name,p) for p in Path('extension').iterdir() if p.is_file()]
            else:
                top,inner=('Drift/','Drift/runtime/') if 'Windows' in name else ('Drift.app/Contents/Resources/','Drift.app/Contents/Resources/')
                want=[(inner+n,p) for n,p in code()]+[(top+n,p) for n,p in papers()]
                if 'Windows' in name:bad+=[f'{name}: {n} is missing' for n in ('Drift/Drift.exe','Drift/runtime/pythonw.exe') if n not in names]
                elif not z.getinfo('Drift.app/Contents/MacOS/Drift').external_attr>>16&0o111:bad.append(f'{name}: the program cannot be started')
            for n,p in want:
                if n not in names:bad.append(f'{name}: {n} is missing')
                elif z.read(n)!=p.read_bytes():bad.append(f'{name}: {n} is out of date')
        print(f'{name:28}{(Path("dist")/name).stat().st_size/1_000_000:6.1f} MB')
    for f in (PAGE,*Path('.').glob('*.md'),Path('app/README.md'),Path('themes/README.md'),Path('characters/README.md')):
        text=f.read_text('utf8')
        for link in re.findall(r'(?:src|href|poster)="([^"]+)"|\]\(([^)]+)\)',text):
            to=''.join(link)
            if to.startswith('#'):bad+=[] if f'id="{to[1:]}"' in text else [f'{f}: {to}']
            elif not to.startswith(('http','../../releases','downloads/')) and not (f.parent/to.split('#',1)[0].split('?',1)[0]).exists():bad.append(f'{f}: {to}')
    for a in bad:print('PROBLEM',a)
    print('Version',VERSION,'is ready' if not bad else 'is not ready');return not bad
def pages():
    """The tests of the planner page. They need Node, which nothing else here does."""
    node=shutil.which('node');tests=sorted(map(str,Path('planner/test').glob('*.test.mjs')))
    if not tests:raise SystemExit('The tests in planner/test are missing')
    if not node:print('Node is not installed, so the planner page was not tested');return
    print('Testing planner/test');subprocess.run([node,'--test','--test-concurrency=3',*tests],check=True)   # No more than three test browsers may be open. With all files at once some wait in vain.
    print('Testing the planner on the website');subprocess.run([node,'--test','build/site_planner_test.mjs'],check=True)
def build():
    for t in ('app/test_core.py','app/test_meet.py','app/test_handy.py','app/test_tasks.py','build/downloads_test.py','build/phone_test.py','build/handy_test.py','build/drag_test.py','build/living_test.py','build/supple_test.py','build/monitors_test.py','build/lyrics_test.py','build/basics_test.py','build/keep_test.py','build/tasks_test.py','build/daybook_test.py','build/skyclock_test.py','build/year_test.py','build/sky_forecast_test.py','build/yearview_test.py','build/year_tab_test.py','build/trackers_test.py','build/home_test.py','build/planner_same_test.py','build/yearpages_test.py','build/planner_link_test.py','build/planner_window_test.py','build/planner_pack_test.py','build/planner_join_test.py','build/reopen_test.py','build/popout_test.py','build/settings_page_test.py','build/companion_test.py','build/one_companion_test.py','build/community_sprites_test.py','build/sprite_playback_test.py','build/chef_stage_test.py','build/navigator_stage_test.py','build/sniper_stage_test.py','build/doctor_stage_test.py','build/fleur_stage_test.py','build/cyborg_stage_test.py','build/brook_stage_test.py','build/jinbe_stage_test.py','build/crew_runtime_test.py','build/imported_portrait_test.py','build/update_test.py','build/sync_test.py','build/dial_test.py','build/alerts.py','build/notify_test.py','build/activity_test.py','build/usage_test.py','build/media_test.py','build/media_stuck_test.py','build/broken_character_test.py','build/report_test.py','build/pins_test.py','build/signin_test.py','build/placement_test.py','build/armour_test.py','build/suit_test.py','build/director_test.py','build/stories_test.py','build/engineer_test.py','build/bot_head_test.py','build/hints_test.py','build/tony_pilot_test.py','build/iron_hands_test.py','build/iron_display_test.py','build/iron_alive_test.py','build/play_test.py','build/spider_test.py','build/thanos_test.py','build/doom_test.py','build/scarlet_test.py','build/strange_test.py','build/superman_test.py','build/thor_test.py','build/hover_test.py'):
        print('Testing',t);subprocess.run([sys.executable,t],check=True)
    for t in ('build/site_planner.py','build/site_gecko.py'):
        print('Checking',t);subprocess.run([sys.executable,t,'--check'],check=True)
    pages()
    subprocess.run([sys.executable,'build/themes.py'],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,'build/catalogue_previews.py'],check=True)
    subprocess.run([sys.executable,'build/character_library.py'],check=True)
    subprocess.run([sys.executable,'build/character_library_test.py'],check=True)
    subprocess.run([sys.executable,'build/body_pack_test.py'],check=True)
    subprocess.run([sys.executable,'build/alive_kit_test.py'],check=True)
    if Path('build/starter-characters.json').is_file():
        subprocess.run([sys.executable,'build/catalogue_test.py'],check=True)
        subprocess.run([sys.executable,'build/catalogue_page_test.py'],check=True)
    subprocess.run([sys.executable,'build/bundle.py'],check=True)
    if not check():raise SystemExit(1)
    to=Path('website/downloads');to.mkdir(exist_ok=True)
    for n in FILES:shutil.copy(Path('dist')/n,to/n)
a=sys.argv[1:];sys.path.insert(0,'build')
if a[:1]==['repo']:repo(a[1] if a[1:] else '')
elif a[:1]==['version']:put(version='.'.join(map(str,map(int,a[1].split('.')))))
elif a==['check']:sys.exit(not check())
else:build()
