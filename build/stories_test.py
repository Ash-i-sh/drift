"""Exercise the full cast with both art styles and replayable desktop events."""
import os,sys,random,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
os.environ['QT_QPA_PLATFORM']='offscreen'
from engineer_preview import QApplication,QImage,QPainter,Theatre,ROOT,Character,fonts
from cast import portrait
from suit_director import profile
import stories

app=QApplication([])
fonts(app)
preview=Theatre(app.primaryScreen())
image=QImage(480,272,QImage.Format_ARGB32_Premultiplied)
random.seed(183)
n=0
selected=sys.argv[1:] or list(stories.PACKS)
gallery=json.loads((ROOT/'website/stories.json').read_bytes())
for key in selected:
    c=Character(ROOT/'characters'/key)
    preview.actor=c
    preview.hub.o['character']=key
    assert len(stories.names(c))==len(stories.ALL)
    role,_,titles=stories.profile(key)
    assert len(set(titles))==4
    assert gallery[key]==[role,*titles],f'Update the gallery stories for {key}'
    if c.parts and c.parts.motion.get('idle'):
        # The live notch passes Unix time when hovering over a miniature.
        now=1_800_000_001.25
        image.fill(0)
        with QPainter(image) as p:
            portrait(p,c,240,190,8,now*4,t=now,options={'suit_mask':1.})
        assert any(image.constBits()),key
    for pixel in (False,True):
        c.parts=None if pixel else c.rendered
        for action in (stories.SLOTS if pixel else stories.ALL):
            preview.start(action)
            s=preview.stage
            s.hero.face=-1 if pixel else 1
            s.hang()
            hz=60 if pixel else 30
            for step in range(14*hz):
                preview.tick(1/hz)
                assert math.isfinite(s.hero.x+s.hero.y)
                if step%(hz//3)==0:
                    image.fill(0)
                    with QPainter(image) as p:preview.paint(p)
                if preview.done:break
            assert preview.done and s.hero.mode=='rope' and s.rope and not s.hero.hidden,(key,action)
            assert s.suit_scene is None and s.suit_peer is None and not s.performing,(key,action)
            assert s.director.snapshot()['recent'][-1]==action
            n+=1
            app.processEvents()
    print(key,n,flush=True)
for key in selected:
    assert profile(preview.hub.o,key)['friendship']>=16
assert len(preview.hub.o['castMemories'])==len(selected)
print(n,'complete trips, isolated memory and return to rope verified')
