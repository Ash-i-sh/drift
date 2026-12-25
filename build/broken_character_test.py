"""A character that cannot be drawn or moved steps aside. The notch keeps drawing the rest, and Drift says so once."""
import os,sys;os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,'app')
import native;native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False);native.keypress=lambda:[]
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
from drift import *
import tempfile,cast,report,stand_in
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None
real=time.time;ahead=[0.];time.time=lambda:real()+ahead[0]
escaped=[];sys.excepthook=lambda *a:escaped.append(a[1]);sys.unraisablehook=lambda a:escaped.append(a.exc_value)
logged=[];notes=[];report.caught=lambda ex,where='',trace=True:(logged.append((where,str(ex))),1)[1];report.note=notes.append
app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.TemporaryDirectory()
(Path(d.name)/'c.json').write_text(json.dumps(dict(season='Off',character='moko',hover=False,updates='Off',themeSync=False,claude=False,media=False,sensors=False,hotkey=False,downloads=False,quiet=False)))
h=Hub(app,Path(d.name)/'c.json');QTest.qWait(700)
i=h.current()
def ink():
    """Bright pixels where the time stands, left of the character."""
    q=i.grab().toImage();w,t=q.width(),q.height();edge=(q.width()-round(i.w*i.zoom*q.devicePixelRatio()))//2
    return sum(q.pixelColor(x,y).lightness()>120 and q.pixelColor(x,y).alpha()>120 for x in range(max(0,edge),w//2-round(20*i.zoom*q.devicePixelRatio())) for y in range(0,min(t,60)))
def boom(*a,**k):raise ValueError('broken character')
def cards():return [s.title for s in h.relay.items]

end=real()+12
while ink()<=20 and real()<end:QTest.qWait(50)   # A busy computer needs longer to draw the first time.
before=ink();check('the time is drawn to begin with',before>20,before)
check('the character hangs from the notch to begin with',h.cast.stage is not None)

# One hiccup, whatever it was: nobody sees anything of it. The same character goes on at once, without a word.
def until(ok,seconds=8):
    end=real()+seconds
    while real()<end:
        if ok():return True
        QTest.qWait(10)
    return bool(ok())   # Asked once more, because a busy computer may have used up the time.
cast.Cast.PAUSES=(0,30,60);who=h.cast.look;s=h.cast.stage;step=cast.Stage.advance;h.packs.o['outfit']='None'
def once(self,dt):cast.Stage.advance=step;raise ValueError('one hiccup')
cast.Stage.advance=once;check('after one hiccup it hangs there again',until(lambda:h.cast.stage not in (None,s)) and not h.cast.stage.failed and h.cast.look is who,(h.cast.stage,h.cast.look))
check('without a card',not cards(),cards());check('but it is written down, with what was going on',any('hiccup' in b for _,b in logged) and any('free memory' in a for a in notes),notes)
drew=[];face=cast.portrait
def fussy(p,look,x,base,unit,phase=0.,turn=0,kinds=(),t=0.,side=1,outfit=None,options=None):
    if kinds or phase:raise ValueError('this activity')
    drew.append(look.id);return face(p,look,x,base,unit,phase,turn,kinds,t,side,outfit,options)
QTest.qWait(400);cast.portrait=fussy;h.act('focus',5);n=len(logged);after=ink();check('an activity that cannot be drawn leaves the plain character',drew[-1:]==['moko'] and h.cast.look is who and after>before*.6 and not cards(),(drew,after,cards()))
for _ in range(5):ink()
check('and it is not tried again on every frame',len(logged)==n+1,len(logged)-n);cast.portrait=face;ahead[0]+=61;ink();logged.clear()

# The face inside the notch.
cast.portrait=boom
after=ink();check('the time is still drawn when the face fails',after>before*.6,(before,after))
until(lambda:h.cast.look is None)
check('nothing escapes into the event loop',not escaped,escaped[:2])
check('the failure is written down',logged and 'broken character' in logged[0][1],logged[:2])
QTest.qWait(300);n=len(logged)
for _ in range(5):ink()
check('it is not tried again on every frame',len(logged)==n,len(logged))
check('it steps aside without a card the first time',not cards() and h.cast.look is None,cards())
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
h.cast.unfit(h.cast.look,ValueError('face'));h.cast.unfit(h.packs.cast['moko'],ValueError('body'));check('two failures at once count once',len(h.cast.strikes[h.cast.pack(h.packs.cast['moko'])])==1)
cast.portrait=face;cast.Body.draw=draw;ahead[0]+=61;h.visibility();QTest.qWait(200)
check('two failures at once still get another try',h.cast.stage is not None)

# The card waits while notices are held back.
ahead[0]+=900;h.relay.items.clear();h.cast.told.clear();h.quiet=True;h.o['quiet']=True;h.cast.away[h.cast.pack(h.cast.look)]=(time.time()-70,time.time()-10);cast.Body.draw=boom;until(lambda:h.cast.look is None);cast.Body.draw=draw;held=cards()
h.o['quiet']=False;h.quiet=False;h.cast.sync();QTest.qWait(100)
check('the card waits for the end of Quiet mode',not any('could not be drawn' in t for t in held) and any('could not be drawn' in t for t in cards()),(held,cards()))
h.change('character','moko');QTest.qWait(200)

# The hanging one: drawing, then moving.
h.relay.items.clear();h.cast.told.clear();ahead[0]+=900;cast.Body.draw=boom;n=len(logged);until(lambda:h.cast.look is None);QTest.qWait(50)
check('a hanging character that cannot be drawn is taken down after a few tries',h.cast.stage is None and len(logged)==n+4 and not escaped and not cards(),(h.cast.stage,len(logged)-n,escaped[:1],cards()))
check('and the time stays',ink()>before*.6);cast.Body.draw=draw
ahead[0]+=61;h.visibility();QTest.qWait(200);check('it hangs again after a minute',h.cast.stage is not None)
move=cast.Stage.advance;cast.Stage.advance=boom;n=len(logged);until(lambda:h.cast.look is None);QTest.qWait(50)
check('one that cannot move is taken down',h.cast.stage is None and len(logged)==n+4 and not escaped,(len(logged)-n,escaped[:1]))
cast.Stage.advance=move
check('now one card names it',sum('could not be drawn' in t for t in cards())==1,cards());check('and says how to bring it back',any('Pick it again' in s.body for s in h.relay.items),[s.body for s in h.relay.items])
ahead[0]+=120;h.visibility();QTest.qWait(200);check('a second time within ten minutes keeps it away',h.cast.stage is None)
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

# Somebody stands in for it at every moment: its own pixel drawing, and Moko's face when that fails too. There is never a gap.
def middle():
    """The place of the face in the closed notch."""
    q=i.grab().toImage();z=i.zoom*q.devicePixelRatio();return q.copy(q.width()//2-round(17*z),0,round(34*z),min(q.height(),round(34*z)))
def spots(im,tone=None):
    """Pixels that are not the notch itself, or those of one colour."""
    near=lambda c:max(abs(a-b) for a,b in zip(c.getRgb(),QColor(tone).getRgb()))<40 if tone else c.alpha()>120 and max(c.getRgb()[:3])>60
    return sum(near(im.pixelColor(x,y)) for x in range(im.width()) for y in range(im.height()))
def painted(p,look,*a,**k):
    if look.parts:raise ValueError('its pictures')
    return face(p,look,*a,**k)
def failing(paint):
    """Everything seen at that place while it fails, until it steps aside."""
    ahead[0]+=900;h.cast.away.clear();h.cast.strikes.clear();h.cast.eased.clear();h.change('character','snowman');QTest.qWait(250);seen=[middle()];stand_in.kept.clear();cast.portrait=paint;end=real()+8
    while h.cast.look is not None and real()<end:seen.append(middle());QTest.qWait(5)
    QTest.qWait(60);seen.append(middle());return seen
i.showpanel('');QTest.qWait(400);escaped.clear();green='#5fd3a6';seen=failing(painted);gaps=[n for n,a in enumerate(seen) if spots(a)<60]
check('there is no gap while its pictures fail',h.cast.look is None and len(seen)>3 and not gaps and not escaped,(h.cast.look,len(seen),gaps,escaped[:1]))
check('its own pixel drawing stands in',spots(seen[-1])>60 and not spots(seen[-1],green) and spots(seen[-1],'#ffffff')>30,(spots(seen[-1]),spots(seen[-1],green)))
n=len(logged)
for _ in range(5):middle()
check('and that costs no new failure on every frame',len(logged)==n,len(logged)-n)
seen=failing(boom);gaps=[n for n,a in enumerate(seen) if spots(a)<60]
check('there is no gap when that fails too',h.cast.look is None and len(seen)>3 and not gaps and not escaped,(h.cast.look,len(seen),gaps,escaped[:1]))
check('then it is the face of Moko',spots(seen[-1],green)>30,spots(seen[-1],green));n=len(logged)
for _ in range(5):middle()
check('without another try on every frame',len(logged)==n,len(logged)-n)
i.showpanel('Companion');QTest.qWait(500);check('its page still opens',i.panel=='Companion' and not escaped,escaped[:2]);i.showpanel('');QTest.qWait(300)
h.packs.cast.pop('snowman');h.cast.sync();h.refresh();QTest.qWait(50);check('somebody is there for a character that is not on this computer',spots(middle())>60 and not escaped,(spots(middle()),escaped[:1]))
cast.portrait=face;ahead[0]+=61;h.change('character','moko');QTest.qWait(200);check('and the next one is drawn as always',h.cast.stage is not None and spots(middle())>60)

# A visit that cannot be shown ends, and the character hangs there again.
h.cast.away.clear();h.cast.strikes.clear();h.visibility();QTest.qWait(200);s=h.cast.stage;n=len(logged);make=cast.Body.__init__
def alone(self,stage,look,*a,**k):
    if look.id!='moko':raise ValueError('no visitor')
    make(self,stage,look,*a,**k)
cast.Body.__init__=alone;s.c.partner='wisp';asked=until(lambda:s.lasttrick=='cast_visit' or s.perform('cast_visit'))
check('a visit that fails ends, and the character hangs there again',asked and until(lambda:h.cast.stage not in (None,s)) and [b for _,b in logged[n:]]==['no visitor'] and not escaped,(asked,h.cast.stage,logged[n:],escaped[:1]))
cast.Body.__init__=make;h.studio.song=lambda:{'playing':True};cue=cast.Stage.cue;cast.Stage.cue=boom;h.cast.song=False
try:h.cast.sync();fine=True
except Exception as ex:fine=repr(ex)
check('nor does a failing music cue',fine is True,fine);cast.Stage.cue=cue
print('A broken character no longer takes the notch with it' if not bad else f'{len(bad)} failed',flush=True);os._exit(bool(bad))
