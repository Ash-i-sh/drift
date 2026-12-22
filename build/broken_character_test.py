"""A character that cannot be drawn or moved steps aside. The notch keeps drawing the rest, and Drift says so once."""
import os,sys;os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,'app')
import native;native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False);native.keypress=lambda:[]
from drift import *
import tempfile,cast,report
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None
real=time.time;ahead=[0.];time.time=lambda:real()+ahead[0]
escaped=[];sys.excepthook=lambda *a:escaped.append(a[1]);sys.unraisablehook=lambda a:escaped.append(a.exc_value)
logged=[];report.caught=lambda ex,where='',trace=True:logged.append((where,str(ex)))
app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.TemporaryDirectory()
(Path(d.name)/'c.json').write_text(json.dumps(dict(season='Off',character='moko',hover=False,updates='Off',themeSync=False,claude=False,media=False,sensors=False,hotkey=False,downloads=False,quiet=False)))
h=Hub(app,Path(d.name)/'c.json');QTest.qWait(700)
i=h.current()
def ink():
    """Bright pixels where the time stands, left of the character."""
    q=i.grab().toImage();w,t=q.width(),q.height();edge=(q.width()-round(i.w*i.zoom*q.devicePixelRatio()))//2
    return sum(q.pixelColor(x,y).lightness()>120 and q.pixelColor(x,y).alpha()>120 for x in range(max(0,edge),w*2//5) for y in range(0,min(t,60)))
def boom(*a,**k):raise ValueError('broken character')
def cards():return [s.title for s in h.relay.items]

before=ink();check('the time is drawn to begin with',before>20,before)
check('the character hangs from the notch to begin with',h.cast.stage is not None)

# The face inside the notch.
face=cast.portrait;cast.portrait=boom
after=ink();check('the time is still drawn when the face fails',after>before*.6,(before,after))
check('nothing escapes into the event loop',not escaped,escaped[:2])
check('the failure is written down',logged and 'broken character' in logged[0][1],logged[:2])
QTest.qWait(300);n=len(logged)
for _ in range(5):ink()
check('it is not tried again on every frame',len(logged)==n,len(logged))
check('one card names the character',sum('could not be drawn' in t for t in cards())==1,cards())
check('the hanging character steps aside too',h.cast.stage is None)
i.showpanel('Home');QTest.qWait(400);check('a panel still opens',i.panel=='Home' and not escaped,escaped[:2]);i.showpanel('');QTest.qWait(300)
cast.portrait=face;ahead[0]+=61;h.visibility();QTest.qWait(200)
check('it comes back after a minute',h.cast.look is not None and h.cast.stage is not None)

# A panel is prepared in the background, away from the paint event.
ahead[0]+=900;cast.portrait=boom
try:i.snapshot('Idle',i.wide('Idle'));fine=True
except Exception as ex:fine=repr(ex)
check('a prepared panel survives a failing face',fine is True,fine)
cast.portrait=face;ahead[0]+=61;h.visibility();QTest.qWait(200)

# Both the face and the hanging one fail at the same moment. That is one failure, not two.
ahead[0]+=900;draw=cast.Body.draw;cast.portrait=cast.Body.draw=boom
h.cast.unfit(h.cast.look,ValueError('face'));h.cast.unfit(h.packs.cast['moko'],ValueError('body'));QTest.qWait(100)
cast.portrait=face;cast.Body.draw=draw;ahead[0]+=61;h.visibility();QTest.qWait(200)
check('two failures at once still get another try',h.cast.stage is not None)

# The card waits while notices are held back.
ahead[0]+=900;h.relay.items.clear();h.cast.told.clear();h.quiet=True;h.o['quiet']=True;h.cast.unfit(h.cast.look,ValueError('quiet'));QTest.qWait(100);held=cards()
h.o['quiet']=False;h.quiet=False;h.cast.sync();QTest.qWait(100)
check('the card waits for the end of Quiet mode',not any('could not be drawn' in t for t in held) and any('could not be drawn' in t for t in cards()),(held,cards()))
ahead[0]+=61;h.visibility();QTest.qWait(200)

# The hanging one: drawing, then moving.
ahead[0]+=900;draw=cast.Body.draw;cast.Body.draw=boom;n=len(logged);QTest.qWait(400)
check('a hanging character that cannot be drawn is taken down',h.cast.stage is None and len(logged)==n+1 and not escaped,(h.cast.stage,len(logged)-n,escaped[:1]))
check('and the time stays',ink()>before*.6);cast.Body.draw=draw
ahead[0]+=61;h.visibility();QTest.qWait(200);check('it hangs again after a minute',h.cast.stage is not None)
move=cast.Stage.advance;cast.Stage.advance=boom;n=len(logged);QTest.qWait(400)
check('one that cannot move is taken down',h.cast.stage is None and len(logged)==n+1 and not escaped,(len(logged)-n,escaped[:1]))
cast.Stage.advance=move
check('the card now says how to bring it back',any('Pick it again' in s.body for s in h.relay.items),[s.body for s in h.relay.items])
ahead[0]+=120;h.visibility();QTest.qWait(200);check('a second failure within ten minutes keeps it away',h.cast.stage is None)
h.packs.cast['moko']=cast.Character(h.packs.cast['moko'].folder,True);h.visibility();QTest.qWait(200)
check('also after the packs were read again',h.cast.stage is None)
h.change('character','moko');QTest.qWait(200);check('picking it again gives it another try',h.cast.stage is not None)

# Building the hanging character fails: the refresh that asked for it must go on.
ahead[0]+=900;h.cast.stop();make=cast.Stage.__init__;cast.Stage.__init__=boom
try:h.visibility();fine=True
except Exception as ex:fine=repr(ex)
check('one that cannot be built does not stop a refresh',fine is True and h.cast.stage is None,fine)
cast.Stage.__init__=make
check('the card was not repeated',sum('could not be drawn' in t for t in cards())<=1,cards())

# A shared scene that fails ends, and the notch carries on.
import cast_scenes
key=next(iter(cast_scenes.SCENES));h.packs.cast.update({a:h.packs.cast['moko'] for a in cast_scenes.SCENES[key].actors});made=[]
def window(*a):made.append(1);raise ValueError('no actor')
real_window=cast_scenes.SceneWindow;cast_scenes.SceneWindow=window;h.idle=0;h.o['castVisits']=True;h.o['sceneFrequency']='Every 5 minutes';h.cast.scenes.frequency='Every 5 minutes';fine=True
said=h.cast.scenes.start(key);check('a scene that cannot be built says so',bool(said) and made,(said,made))
h.cast.scenes.start=lambda *a,**k:window();h.cast.scenes.next_at=0;made.clear()
try:
    for _ in range(4):h.cast.sync()
except Exception as ex:fine=repr(ex)
check('and does not stop the main loop or try again at once',fine is True and len(made)<=1,(fine,len(made)))
cast_scenes.SceneWindow=real_window
h.cast.away.clear();h.visibility();QTest.qWait(200);h.studio.song=lambda:{'playing':True};cue=cast.Stage.cue;cast.Stage.cue=boom;h.cast.song=False
try:h.cast.sync();fine=True
except Exception as ex:fine=repr(ex)
check('nor does a failing music cue',fine is True,fine);cast.Stage.cue=cue
ended=[];h.cast.scenes.stop=lambda restore=True:ended.append(restore)
h.cast.scene_failed(ValueError('scene'));QTest.qWait(50)
check('a failing scene is ended and written down',ended and logged[-1][1]=='scene',(ended,logged[-1:]))
print('A broken character no longer takes the notch with it' if not bad else f'{len(bad)} failed',flush=True);os._exit(bool(bad))
