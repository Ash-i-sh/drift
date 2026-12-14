"""Downloads every theme and character the way the app does, from this folder instead of GitHub, into an empty place."""
import sys;sys.path.insert(0,'app')
import tempfile,json
from pathlib import Path
from PySide6.QtGui import QGuiApplication
app=QGuiApplication(['-platform','offscreen'])
import packs,updates
from cast import Character
asked=[]
def fetch(url,limit):
    asked.append(url);p=Path(*url.split('/HEAD/')[1].split('/'));data=p.read_bytes();assert len(data)<=limit;return data
real=updates.fetch;updates.fetch=fetch
with tempfile.TemporaryDirectory() as d:
    for kind,read,main in (('themes',packs.Pack,'theme.json'),('characters',Character,'character.json')):
        to=Path(d)/kind;got=packs.gather('someone/drift',{},to,kind);here=sorted(p.parent.name for p in Path(kind).glob('*/'+main));assert sorted(got)==here,(len(got),len(here))
        have={k:read(to/k).version for k in here};n=len(asked);assert packs.gather('someone/drift',have,to,kind)==[] and len(asked)==n+1,'nothing new means one small request'
        (to/'gone').mkdir();assert packs.gather('someone/drift',have,to,kind)==['gone'],'a pack that left the list is removed';print('ok  ',kind,len(here))
    # A file that does not match its checksum is refused and nothing is written.
    updates.fetch=lambda u,l:fetch(u,l) if u.endswith('.json') else fetch(u,l)+b'x';to=Path(d)/'bad'
    try:packs.gather('someone/drift',{},to);raise SystemExit('FAILED: a changed file was accepted')
    except ValueError as e:print('ok   refused:',e);assert not to.exists() or not any(to.iterdir())
print('All sync checks passed')
