"""There is one creature: the companion somebody has chosen. Old settings, the notch, its menu, looking after it and hiding it."""
import os,sys;os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path[:0]=['app','build']
import native;native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False);native.keypress=lambda:[]
native.media=lambda *a:{}   # Never the real player.
native.volume=lambda delta:(42,False)
from drift import *
import tempfile,art,acts,island,drift,screen_play,stand_in
from PySide6.QtCore import QEvent,QPointF
from PySide6.QtGui import QImage,QMouseEvent
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None
app=QApplication([]);app.setQuitOnLastWindowClosed(False);room=tempfile.TemporaryDirectory();n=0
QUIET=dict(season='Off',outfit='None',hover=False,updates='Off',themeSync=False,claude=False,media=False,sensors=False,hotkey=False,downloads=False)
def start(**saved):
    """Drift with this settings file."""
    global n;n+=1;folder=Path(room.name)/str(n);folder.mkdir();(folder/'c.json').write_text(json.dumps({**QUIET,**saved}));return Hub(app,folder/'c.json')
def again(h):
    """The same settings file once more, after a restart."""
    path=h.path;end(h);return Hub(app,path)
def end(h):
    h.cleanup()
    for a in list(h.windows.values()):a.close();a.deleteLater()
    h.windows.clear();QTest.qWait(20)
def disk(h):return json.loads(h.path.read_text())
GONE=('animal','fur','roam','interval')
PET=dict(animal='Parrot',fur=3,roam=True,interval=5,hat='Crown',scene='Christmas',xp=27,meals=4)
said=[];write=island.label
def label(p,x,y,w,h,s,*a,**k):said.append(str(s));write(p,x,y,w,h,s,*a,**k)
island.label=label
def view(h,name='Companion'):
    """The words of a page, and what can be pressed there."""
    i=h.current();i.panel=name;i.refresh();said.clear();i.snapshot(name,i.wide(name));return list(said),{k for _,k in i.cached}
def middle(h):
    """The middle of the closed notch, where the face is."""
    i=h.current();i.panel='';i.refresh();pm=i.snapshot('Idle',i.wide('Idle')).toImage();w,t=pm.width(),pm.height();s=round(34*i.zoom*pm.devicePixelRatio());return pm.copy((w-s)//2,0,s,t)
def ink(im):return sum(im.pixelColor(x,y).alpha()>60 and max(im.pixelColor(x,y).getRgb()[:3])>45 for x in range(im.width()) for y in range(im.height()))
def entries(h):
    q=QMenu();h.populate(q,h.current());out={a.text():a for a in q.actions()};entries.keep=q;return out

# Nothing of the four pets is left.
check('no pets in the drawings',not [k for k in ('animals','names','foods','toys','furs','pet') if hasattr(art,k)],[k for k in dir(art) if k in ('animals','names','foods','toys','furs','pet')])
check('no window that walks about without the companion',not hasattr(drift,'Walker') and not hasattr(Hub,'explore') and not hasattr(Hub,'recall'))
check('no view for it in the notch','Explore' not in island.sizes and 'Explore' not in island.fluid)
check('and no settings',not [k for k in GONE if k in defaults],[k for k in GONE if k in defaults])

# Old settings files. A small pet instead of a character: Moko comes, once, and that is saved.
h=start(character='None',pet=True,**PET)
check('who had the small pet gets Moko',(h.o['character'],h.o['pet'])==('moko',True),(h.o['character'],h.o['pet']))
check('he hangs there',h.cast.stage is not None and h.cast.stage.c.id=='moko')
check('that is saved',disk(h)['character']=='moko',disk(h)['character'])
check('the settings of the pet are gone',not [k for k in GONE if k in h.o or k in disk(h)],[k for k in GONE if k in h.o or k in disk(h)])
check('level, meals and what characters wear too stay',[h.o[k] for k in ('xp','meals','hat','scene')]==[27,4,'Crown','Christmas'])
h.change('pet',False);h.change('character','None');h=again(h)
check('hidden after that it stays hidden, also after a restart',(h.o['character'],h.o['pet'],h.cast.stage)==('None',False,None),(h.o['character'],h.o['pet']));end(h)
# The owner's own case: a character, and the old setting that sent the cat for walks.
h=start(character='wisp',pet=True,**PET);ahead=time.time()+9999;clock=time.time;time.time=lambda:ahead;h.loop();QTest.qWait(60);time.time=clock
kinds={type(a).__name__ for a in app.topLevelWidgets() if isinstance(a,island.Overlay) and a.isVisible()}
check('with the old setting nothing but the companion moves about',h.o['character']=='wisp' and kinds<={'Island','Stage','Words','Pop'},kinds)
h.save();check('and the old setting is dropped from the file',not [k for k in GONE if k in disk(h)]);end(h)
# Hidden is hidden.
for name,saved,back in (('a hidden character',dict(character='None',pet=False,companionWas=['wisp',True]),'wisp'),
                        ('a hidden small pet',dict(character='None',pet=False,companionWas=['None',True],lastCharacter='echo'),'echo'),
                        ('a hidden small pet of somebody who never had a character',dict(character='None',pet=False,companionWas=['None',True]),'moko'),
                        ('a hidden companion whose face was still on',dict(character='None',pet=True,companionWas=['wisp',True]),'wisp'),
                        ('nobody at all',dict(character='None',pet=False),'moko')):
    h=start(**saved,**PET);check(name+' stays hidden',h.o['character']=='None' and h.cast.stage is None and not h.pet_on(),h.o['character'])
    h.bring_back();check(f'and {back} comes when it is called',(h.o['character'],bool(h.o['pet']),h.o['companionWas'])==(back,True,[]) and h.cast.stage is not None,(h.o['character'],h.o['pet'],h.o['companionWas']));end(h)
h=start(animal='Hamster',fur=2);check('a file from before there were characters: Moko',h.o['character']=='moko');end(h)
h=start(character='None',pet=True,animal=7,fur='x',roam=[],interval=None);check('odd values in the old keys do no harm',h.o['character']=='moko' and h.cast.stage is not None);end(h)
h=start(character='wisp',pet=False,companionWas=[]);check('a face that was off stays off',not h.o['pet'] and h.cast.stage is not None and not h.pet_on());end(h)

# The notch shows the one who hangs there.
h=start(character='moko',pet=True);i=h.current();faces={}
for k in ('moko','wisp','snowman'):h.packs.use(k);faces[k]=middle(h)
check('its face is in the closed notch',all(ink(a)>60 for a in faces.values()),{k:ink(a) for k,a in faces.items()})
check('each has its own',faces['moko']!=faces['wisp']!=faces['snowman']!=faces['moko'])
icon=h.icon.cacheKey();h.packs.use('moko');check('the icon in the taskbar follows it',h.icon.cacheKey()!=icon)

# Looking after it: short words that fit anybody, and one level.
for k in list(h.packs.cast)[:6]:
    h.packs.use(k)
    for act,more in (('Pet',1),('Feed',3),('Play',2)):
        h.pokes=[];h.meals=[];h.cool=0;h.o['xp']=0;meals=h.o['meals'];h.care(act)
        if h.o['xp']!=more or h.o['meals']!=meals+(act=='Feed') or h.say not in drift.SAYS[act]:check(f'{k}: {act}',False,(h.o['xp'],h.say))
words=[w for a in drift.SAYS.values() for w in a];check('what it says is short and is no animal sound',all(len(w)<=16 for w in words) and not {'Purr…','Squeak!','Woof!','Chirp!'}&set(words) and not [w for w in words if any(k in w for k in ('Fish','Seed','Bone','Berry','Yarn','Wheel'))],words)
h.o['xp']=9;h.pokes=[];h.cool=0;h.care('Pet');check('ten points are a level',h.say=='Level up!' and h.o['xp']==10,(h.say,h.o['xp']))
h.meals=[];[h.care('Feed') for _ in range(5)];check('it can be full',h.say=='Full for now',h.say)
h.pokes=[];h.cool=0;[h.care('Pet') for _ in range(4)];check('and it can have enough',h.say=='A moment!' and h.cool>time.time(),h.say);h.cool=h.emote=0
h.packs.use('moko');s=h.cast.stage;s.timer.stop();before=h.o['xp'];h.pokes=[]
s.stroke.move=lambda *a:True;s.mouseMoveEvent(QMouseEvent(QEvent.MouseMove,QPointF(s.hero.x,s.hero.y),QPointF(s.hero.x,s.hero.y),Qt.NoButton,Qt.NoButton,Qt.NoModifier))
check('patting the one on the rope counts for the same level',h.o['xp']==before+1,h.o['xp']-before);h.emote=0

# Its page in the notch.
h.o.update(xp=23,meals=1);text,keys=view(h);check('the page names it',h.packs.cast['moko'].name in text,text)
check('and its level',any(t.startswith('Level 3') and '1 meal' in t and '1 meals' not in t for t in text),text)
check('it can be patted, fed and played with there',{'Pet','Feed','Play','Companion settings'}<=keys,keys)
h.o['pet']=False;text,keys=view(h);check('also when its face is not in the notch',h.packs.cast['moko'].name in text and 'Pet' in keys,(text,keys));h.o['pet']=True
h.change('pause',time.time()+1800);text,keys=view(h);check('at rest it says so and can be woken',any('resting' in t for t in text) and 'Wake up' in keys,(text,keys))
i.activate('Wake up',0);check('waking it works',h.o['pause']==0 and h.pet_on())
h.o['companionWas']=['moko',True];h.change('pet',False);h.change('character','None');h.o['companionWas']=['wisp',True];text,keys=view(h)
check('hidden, the page says so in words',any('hidden' in t for t in text) and any(h.packs.cast['wisp'].name in t for t in text),text)
check('and offers to bring it back or to choose one',{'Bring back','Choose one'}<=keys and not {'Pet','Feed','Play'}&keys,keys)
check('the closed notch is drawn without it',ink(middle(h))>=0 and h.cast.stage is None)
opened=[];h.settings=lambda index=0:opened.append(index);i.activate('Choose one',0);check('choosing opens the characters',opened==['Characters'],opened);del h.settings
i.activate('Bring back',0);check('bringing it back works',h.o['character']=='wisp' and h.pet_on() and h.cast.stage is not None,h.o['character'])
text,_=view(h,'Tools');check('the tile among the tools does not speak of a pet','Pet' not in text and any('Level' in t for t in text),text);i.showpanel('')

# The menu: the companion itself goes for a walk. Everybody has a trick for that.
def walk():return next((k for k in entries(h) if 'for a walk' in k or k.startswith('Throw ')),'')
missing=[]
for k in sorted(h.packs.cast):
    h.packs.use(k);s=h.cast.stage;s.timer.stop();name=walk()
    if not name or s.c.name not in name:missing.append((k,name));continue
    entries(h)[name].trigger()
    if s.lasttrick not in ('patrol','fetch') or not s.performing:missing.append((k,name,s.lasttrick,s.pending_trick))
check('every character has the entry, and it does it',not missing,missing)
check('the old entries are gone',not {'Explore desktop','Call home'}&set(entries(h)))
h.packs.use('moko');h.packs.use('wisp');s=h.cast.stage;s.timer.stop();s.stories=();s.c.tricks=[t for t in s.c.tricks if t!='patrol'];check('who does not know the walk gets a ball',walk().startswith('Throw '),walk())
name=walk();entries(h)[name].trigger();check('and fetches it',s.performing and s.lasttrick=='fetch',s.lasttrick)
h.o['companionWas']=['wisp',True];h.change('pet',False);h.change('character','None');check('hidden, nobody can be sent',not walk(),walk());h.bring_back()

# Pulling at the face pulls the notch. Nothing comes out of it.
i=h.current();i.showpanel('');h.o['motion']=True;i.snapshot('Idle',i.wide('Idle'));c=i.island().center();top=set(map(id,app.topLevelWidgets()))
i.view='Idle';i.pressed='base';i.down=c;i.delta=c-i.pos();to=QPointF(c.x(),c.y()+48);i.mouseMoveEvent(QMouseEvent(QEvent.MouseMove,QPointF(i.mapFromGlobal(to.toPoint())),to,Qt.NoButton,Qt.LeftButton,Qt.NoModifier))
check('pulling at the face pulls the notch',i.pull>0 or i.dragging,(i.pull,i.dragging));i.pressed='';i.pull=0;i.dragging=False
check('and lets nobody out',{type(a).__name__ for a in app.topLevelWidgets() if id(a) not in top}<={'Stage'},[a for a in app.topLevelWidgets() if id(a) not in top])

# The menu of a right-click on the companion, and its tricks, are all there.
import spider,strange,superman,thor
want={'moko':[],'spider-man-stark':spider.MOVES,'doctor-strange':strange.MOVES,'superman':superman.MOVES,'thor':thor.MOVES};lost=[]
for k,moves in want.items():
    h.packs.use(k);s=h.cast.stage;s.timer.stop();m=screen_play.menu(s);have=[a.text() for a in m.actions() if a.text()]
    lost+=[(k,a) for a in ('Throw a ball','Bubble pop','Star picture','Paper planes','Light ribbon',*(moves.values() if moves else ()),'Companion settings…') if a not in have]
check('the right-click menu has every game and every move',not lost,lost)
end(h);print('There is one companion, and it is the chosen one' if not bad else f'{len(bad)} failed: {bad}',flush=True);os._exit(bool(bad))
