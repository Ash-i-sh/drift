"""Verify the new collections, including cleanup after every routine."""
import sys
sys.path[:0]=['app','build']
from pathlib import Path
import json,math,random
from cast import Stage
from kinds import sprite_frame
from film import Film,finish,trick as choose,QPainter,QImage,QColor
from PySide6.QtCore import QRectF
from art import label,col
from plays import SMALL

film=Film(size=(740,460),season='Off',updates='Off',themeSync=False,claude=False)
hub=film.h
miniatures=json.loads(Path('build/miniatures.json').read_bytes())
picks=[hub.packs.cast[key] for key in miniatures]
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path("dist/preview")
out.mkdir(parents=True,exist_ok=True)
sheet=QImage(960,187*(-(-len(picks)//3)),QImage.Format_RGB32)
sheet.fill(QColor('#10141d'))
p=QPainter(sheet)
p.setRenderHint(QPainter.Antialiasing)
summary={}
for row,look in enumerate(picks):
    guests=hub.packs.castmates(look)[:5]
    ordered=[trick for trick in look.tricks if trick not in SMALL]
    for seed in range(3):
        for trick in ordered+(['cast_ensemble'] if len(guests)>=2 else [])+(['cast_visit'] if look.partner else []):
            random.seed(seed)
            s=Stage(hub,film.i,look)
            patrol=trick=='web_patrol' and look.id=='spider-man-stark'
            if patrol and seed==0:
                # The small Cast Studio stage has less room for the end of a swing.
                s.setGeometry(0,0,480,272)
                s.want=93
                s.len.snap(s.want)
            else:s.setGeometry(0,0,940 if seed<2 else 620,580 if seed<2 else 425)
            s.left,s.right,s.floor=0,s.width(),s.height()-2
            s.anchor=lambda:(s.width()*(.50 if seed==0 else .78 if seed==1 else .21),30.)
            s.gx,s.gy=s.anchor()
            s.join()
            s.begin(iter([9999]))
            for _ in range(115):s.advance(1/60)
            assert s.perform(trick), (look.id,trick)
            story=s.script
            travel=0.
            previous=(s.hero.x,s.hero.y)
            marked=False
            targets=set()
            for n in range(1800):
                s.advance(1/60)
                travel+=math.dist(previous,(s.hero.x,s.hero.y))
                previous=(s.hero.x,s.hero.y)
                if trick=='cast_ensemble' and len(s.visitors)==len(guests):marked=True
                if trick=='cast_visit' and len(s.visitors)==1:marked=True
                if s.speech:
                    area=s.speech.box()
                    assert area.left()>0 and area.right()<s.width() and area.bottom()<s.height(),(look.id,seed,area)
                if patrol:
                    box=s.hero.picture_transform().mapRect(look.parts.box[sprite_frame(s.hero)])
                    assert box.left()>=s.left and box.right()<=s.right,(seed,n,box)
                    for web in s.strings:
                        for origin,target,progress in web.lines:
                            if 0<progress<1 and target!=s.anchor():
                                assert math.dist(origin,s.hero.hand())<.2   # his arm moves on a hair after the web has left it
                                targets.add(target)
                    if s.hero.mode=='rope' and s.hero.turn.v>=152:
                        assert math.dist(s.grip(),look.parts.point('invert','ankle'))<1e-6
                        marked=True
                if seed==0 and trick==ordered[0] and n==88:
                    x=(row%3)*320;y=(row//3)*187
                    p.save()
                    p.setClipRect(QRectF(x+5,y+5,310,177))
                    shade=('#25263b' if look.collection=='Superheroes' else '#352a3e')
                    p.fillRect(QRectF(x+5,y+5,310,177),QColor(shade))
                    p.translate(x+160-s.hero.x,y+67-s.hero.y)
                    s.paint(p)
                    p.restore()
                    p.fillRect(QRectF(x+5,y+126,310,56),QColor('#1a202d'))
                    label(p,x+17,y+131,292,25,look.name,16,col('#f5f5fa'),True)
                    label(p,x+17,y+156,292,18,look.routine,12,col('#aac4dc'))
                if trick=='character_bit' and s.speech:
                    if s.hero.armour:
                        # The suit projects a rotating instrument from the moving
                        # palm in place of the old free-standing meter prop.
                        if s.hero.armour.pose().holo > .95 and not s.things:marked=True
                    elif s.things:marked=True
                if s.script is not story:break
            assert n<1799,(look.id,trick,seed,'timeout')
            assert s.hero.mode=='rope' and not (s.performing or s.pivot or s.visitors), (look.id,trick,seed,s.hero.mode)
            if trick in ('cast_visit','cast_ensemble','character_bit'):assert marked,(look.id,trick,seed)
            if patrol:assert len(targets)==3 and marked,(targets,marked)
            if trick in ('web_patrol','cape_glide','repulsor','stone_balance'):assert travel>150,(look.id,travel)
            summary[trick]=summary.get(trick,0)+1
            s.deleteLater()
p.end()
sheet.save(str(out/'Drift-cast.png'))
hub.settings('Companion')
from companion_page import tricks
panel=hub.pref
hub.packs.use('batman')
assert hub.o['character']=='batman'
stage=hub.cast.stage
assert stage is not None
choose(panel,dict(tricks(hub.packs.cast['batman']))['cape_glide'])
assert stage.performing
for _ in range(1200):
    stage.advance(1/60)
    if not stage.performing:break
assert not stage.performing
choose(panel,'Gather the cast')
for _ in range(60):stage.advance(1/60)
assert len(stage.visitors)==5
print(summary,'and settings passed',flush=True)
film.close()
finish()
