"""The planner as it is packed for Windows: the app finds its window and its page, every file the page asks for is there, and the licences go along.

    toolchain/py/python.exe build/planner_pack_test.py"""
import re,shutil,sys,tempfile;from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'build'),str(ROOT/'app')];bad=[]
import os;os.chdir(ROOT);import bundle
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,ascii(more)[:600] if not ok else '');bad.append(text) if not ok else None
with tempfile.TemporaryDirectory(prefix='drift-pack-',ignore_cleanup_errors=True) as t:
    runtime=Path(t)/'runtime';runtime.mkdir()
    for n,p in bundle.code():
        if '/' not in n:shutil.copy(p,runtime/n)
    bundle.planner(runtime/'planner');box=runtime/'planner';web=box/'web'
    check('window, library and page are in the package',all((box/n).is_file() for n in ('DriftPlanner.exe','Microsoft.Web.WebView2.Core.dll','WebView2Loader.dll','web/index.html')),sorted(p.name for p in box.iterdir()))
    check('and the licences',all((box/n).is_file() for n in ('WebView2-LICENSE.txt','WebView2-NOTICE.txt','web/three/LICENSE')))
    import importlib.util;spec=importlib.util.spec_from_file_location('planner',runtime/'planner.py');packed=importlib.util.module_from_spec(spec);sys.modules['planner']=packed;spec.loader.exec_module(packed)
    check('the packed app finds both beside itself',packed.folder()==box and packed.program()==box/'DriftPlanner.exe',(packed.folder(),packed.program()))
    sys.path.insert(0,str(runtime));sys.path_importer_cache.clear();found=importlib.util.spec_from_file_location;import importlib.machinery as M;check('the folder does not hide the module of the same name',Path(M.PathFinder.find_spec('planner',[str(runtime)]).origin)==runtime/'planner.py')
    lost=[]
    for f in web.rglob('*'):
        if f.suffix not in ('.js','.html','.css') or 'three' in f.parts:continue
        x=f.read_text('utf8')
        for a in re.findall(r'''(?:from\s*|import\s*\(?\s*|src=|href=|new URL\(\s*|url\(\s*)["']?(\.{0,2}/?[\w./-]+\.(?:json|js|css|woff2|webp|png|bin))(?!\w)["']?''',x):
            if not (f.parent/a).resolve().is_file() and not (web/a.lstrip('/')).is_file():lost.append((f.relative_to(web).as_posix(),a))
    check('every file the page asks for is there',not lost,lost);size=sum(p.stat().st_size for p in box.rglob('*') if p.is_file())/1e6;check('it adds less than 6 MB',size<6,size);print(f'     {size:.1f} MB')
print(f'{len(bad)} failed: {bad}' if bad else 'The packed planner is whole');sys.exit(bool(bad))
