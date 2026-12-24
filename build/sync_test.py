"""Check theme sync, the legacy pixel index and the current character catalogue offline."""
import sys;sys.path.insert(0,'app')
import tempfile,json
from pathlib import Path
from PySide6.QtGui import QGuiApplication
app=QGuiApplication(['-platform','offscreen'])
import packs,updates,character_library
from cast import Character
asked=[]
def fetch(url,limit):
    asked.append(url);p=Path(*url.split('/HEAD/')[1].split('/'));data=p.read_bytes();assert len(data)<=limit;return data
updates.fetch=fetch
with tempfile.TemporaryDirectory() as d:
    for kind,read,main in (('themes',packs.Pack,'theme.json'),('characters',Character,'character.json')):
        to=Path(d)/kind
        got=packs.gather('someone/drift',{},to,kind)
        here=sorted(p.parent.name for p in Path(kind).glob('*/'+main))
        if kind=='characters':
            # The old index only contains pixel packs. New miniatures use the catalogue.
            rows=character_library.refresh('someone/drift')
            crew=json.loads(Path('build/crew.json').read_bytes())
            starters=json.loads(Path('build/starter-characters.json').read_bytes())
            miniatures=json.loads(Path('build/miniatures.json').read_bytes())
            current=set(starters)|set(miniatures)
            assert current<=set(here) and set(rows)==current|set(crew)
            for key in sorted(current):
                assert character_library.install('someone/drift',rows[key],Path(d)/'library')==key
                look=Character(Path(d)/'library'/key)
                assert look.id==key and look.version==rows[key]['version'] and look.parts,key
            print('ok  ',kind,'catalogue',len(current))
            legacy=json.loads(Path('characters/index.json').read_bytes())['characters']
            here=sorted(row['id'] for row in legacy)
            assert here and set(here)<=current and len(set(here))==len(here)
        assert sorted(got)==here,(len(got),len(here))
        have={k:read(to/k).version for k in here};n=len(asked);assert packs.gather('someone/drift',have,to,kind)==[] and len(asked)==n+1,'nothing new means one small request'
        (to/'gone').mkdir();assert packs.gather('someone/drift',have,to,kind)==['gone'],'a pack that left the list is removed';print('ok  ',kind,len(here))
    # A file that does not match its checksum is refused and nothing is written.
    updates.fetch=lambda u,l:fetch(u,l) if u.endswith('.json') else fetch(u,l)+b'x';to=Path(d)/'bad'
    try:packs.gather('someone/drift',{},to);raise SystemExit('FAILED: a changed file was accepted')
    except ValueError as e:print('ok   refused:',e);assert not to.exists() or not any(to.iterdir())
print('All sync checks passed')
