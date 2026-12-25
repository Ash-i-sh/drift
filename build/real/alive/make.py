"""One command for everything a living character needs. Read characters/LIVING_CHARACTERS.md first.

    python build/real/alive/make.py new my-friend                 a copy of the starter with your name on it
    python build/real/alive/make.py look my-friend idle:0 hang:.3  a few quick pictures, side by side
    python build/real/alive/make.py render my-friend [rows]        the real pictures (all rows when none is named)
    python build/real/alive/make.py fill my-friend                 goes on after a stop, only what is missing
    python build/real/alive/make.py head my-friend                 the face for the notch
    python build/real/alive/make.py pack my-friend                 the finished folder, with a check of everything
    python build/real/alive/make.py sheet my-friend                every row on one picture
    python build/real/alive/make.py film my-friend                 a film in Drift's own stage
    python build/real/alive/make.py tricks my-friend               plays every trick, game and story once
    python build/real/alive/make.py install my-friend              copies the finished pictures into characters/

row:time means a row and a moment in it, from 0 to 1. DRAFT=1 before `render` makes rough pictures in a quarter of the time."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import where

TITLE = re.compile(r'[a-z][a-z0-9]*(-[a-z0-9]+)*')


def new(who):
    if not TITLE.fullmatch(who): raise SystemExit('Use small letters, digits and single hyphens, for example my-friend.')
    script, entry = where.KIT / who, where.CHARACTERS / who
    for folder in (script, entry):
        if folder.exists(): raise SystemExit(f'{folder} is there already.')
    script.mkdir(); entry.mkdir()
    (script / f'{who}.py').write_text((where.KIT / 'starter/starter.py').read_text('utf8'), 'utf8')
    shutil.copy(where.KIT / 'starter/pack.json', script)
    about = json.loads((where.KIT / 'starter/character.json').read_text('utf8'))
    about.update(id=who, name=who.replace('-', ' ').title())
    (entry / 'character.json').write_text(json.dumps(about, ensure_ascii=False, indent=1) + '\n', 'utf8')
    print(f'Made {script / (who + ".py")}\nand  {entry / "character.json"}\nNext: python build/real/alive/make.py look {who} idle:0 hang:.3 walk:.1')


def render(who, mode, out, want=()):
    out.mkdir(parents=True, exist_ok=True)
    script = where.KIT / who / f'{who}.py'
    if not script.is_file(): raise SystemExit(f'{script} is missing. Start with: make.py new {who}')
    quiet = re.compile(r'HIPEW|^Blender|Saved:|^\s*$|Time:|Fra:')
    run = subprocess.Popen([where.blender(), '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(script), '--', mode, str(out), *want],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf8', errors='replace')
    for line in run.stdout:
        if not quiet.search(line): print(line, end='', flush=True)
    if run.wait(): raise SystemExit('Blender stopped with an error. The lines above say where.')


def script(name, *args, **more):
    where.fonts()
    if code := subprocess.call([sys.executable, str(where.KIT / f'rig/{name}.py'), *map(str, args)], env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen', **more}): raise SystemExit(code)


def look(who, want):
    if not want: raise SystemExit('Say what to look at, for example: idle:0 hang:.3 walk:.1')
    here = where.WORK / who; n = 1
    while (here / f'look-{n}').exists(): n += 1          # a new folder every time, so you can compare
    folder = here / f'look-{n}'; render(who, 'look', folder, want)
    scale = json.loads((where.CHARACTERS / who / 'character.json').read_text('utf-8-sig')).get('scale', 3)
    script('sheet', folder.with_suffix('.png'), min(6, len(want)), 1, scale, folder, PPU=os.environ.get('LOOK', '10')); print('Look at', folder.with_suffix('.png'))


def install(who):
    made, home = where.WORK / 'characters' / who, where.CHARACTERS / who
    if not (made / 'parts/parts.json').is_file(): raise SystemExit(f'Nothing to install yet. Run: make.py pack {who}')
    old = home / 'parts'
    if old.is_dir():
        for f in old.iterdir():
            if f.suffix in ('.webp', '.png', '.json'): f.unlink()
    old.mkdir(exist_ok=True)
    for f in (made / 'parts').iterdir(): shutil.copy(f, old)
    shutil.copy(made / 'character.json', home); print('Installed in', home)


def main():
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    todo, who, *want = sys.argv[1:]; renders = where.WORK / who / 'renders'
    if todo == 'new': new(who)
    elif todo == 'look': look(who, want)
    elif todo in ('render', 'fill', 'points', 'head'): render(who, todo, renders, want)
    elif todo in ('pack', 'tricks'): script(todo, who, *want)
    elif todo in ('film', 'sheet'): script('show', todo, who, *want)
    elif todo == 'install': install(who)
    else: raise SystemExit(__doc__)


if __name__ == '__main__': main()
