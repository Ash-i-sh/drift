"""The notch opens where you left it, or always on the widget that is pinned."""
import os,sys,time,json;os.environ['QT_QPA_PLATFORM']='offscreen';sys.path[:0]=['app','build']
from film import Film,Clock,finish,app
from island import tabs,details
from art import QFontMetricsF,font
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more) if not ok else ''),flush=True);bad.append(text) if not ok else None
f=Film(size=(1180,470),music=False,season='Off',character='None');h=f.h;i=f.i;h.job=lambda *a:None;o=h.o;song=dict(title='River Town',artist='Example',duration=212,pos=5,app='Cosmotune',seek=True,players=[])
def play(on):h.track=dict(song,playing=on,received=time.monotonic());h.refresh()
def beat(seconds):
    """The app does this once a second."""
    for _ in range(seconds):f.run(1,False);h.newer(time.time())
def close():i.showpanel('');f.run(1.3,False)
def opens():
    """What a pointer over the closed notch gets."""
    return i.default()
check('the first time it opens on music',opens()=='Home',opens())
i.activate('Tasks');close();check('then where you were',opens()=='Tasks',opens())
i.activate('Tools');f.run(.3,False);i.activate('Weather');close();check('also for a widget inside Tools',opens()=='Weather',opens());check('and after a restart',json.loads(h.path.read_text())['last']=='Weather')
play(True);beat(3);check('a song that starts is newer than that',opens()=='Media',opens())
i.activate('Notes');beat(25);close();check('but going somewhere while it plays counts',opens()=='Notes',opens())
play(False);beat(3);play(True);beat(3);check('a short pause changes nothing',opens()=='Notes',opens())
h.timer.start(1500);beat(3);check('a timer that starts is newer again',opens()=='Timer',opens());h.timer.stop();beat(2)
o.update(lyrics=True);i.activate('Lyrics');close();check('the lyrics come back while music plays',opens()=='Lyrics',opens());play(False);beat(2);check('and not without',opens() in ('Home','Media'),opens())
i.showpanel('Prompter');i.showpanel('');check('a running script is not a place to come back to',opens()!='Prompter',opens())
# The pin.
i.activate('Tasks');f.run(.8,False);keys=dict((k,r) for r,k in i.items);check('every widget has a pin','pin:Tasks' in keys,list(keys)[:12]);check('that says what it does',i.tip('pin:Tasks')=='Always open here',i.tip('pin:Tasks'))
i.activate('pin:Tasks');close();i.activate('Notes');close();check('the pinned one opens every time',opens()=='Tasks',opens());play(True);h.timer.start(1500);beat(3);check('whatever else goes on',opens()=='Tasks',opens());h.timer.stop();play(False);beat(2)
i.showpanel('Tasks');f.run(.3,False);check('pinning does not keep the notch open',i.panel=='Tasks' and i.leaveAt or not i.inside,i.leaveAt);check('the pin says how to undo it',i.tip('pin:Tasks')=='Stop opening here',i.tip('pin:Tasks'));i.activate('pin:Tasks');close();check('a second click takes it off',o['pinned']=='' and opens()=='Tasks',o['pinned'])
tight=[]
for v in tabs+details:
    i.showpanel(v);i.leaveAt=0;f.run(.3,False);spots={k:r for r,k in i.items};pin=next((r for k,r in spots.items() if k.startswith('pin:')),None);first=min((r.left() for k,r in spots.items() if k in tabs),default=999)
    if not pin or pin.right()>first+1 or 66+QFontMetricsF(font(14,True)).horizontalAdvance('Companion')>pin.left()+4:tight.append((v,pin and (pin.left(),pin.right()),first))
check('the pin fits between the name and the tabs on every widget',not tight,tight)
i.showpanel('');o['pinned']='Tasks';h.toggle();check('the shortcut opens the pinned one too',i.panel=='Tasks',i.panel);h.toggle();check('and closes it',not i.panel)
from PySide6.QtWidgets import QSystemTrayIcon
h.trayclick(QSystemTrayIcon.Trigger);check('and so does the icon by the clock',i.panel=='Tasks',i.panel);i.showpanel('');o['pinned']='';i.showpanel('Notes');i.showpanel('');h.toggle();check('without a pin it opens where you were',i.panel=='Notes',i.panel);i.showpanel('')
o['pinned']='Nowhere';check('a pin from another version cannot break it',opens() in tabs+details+['Media'],opens());o['pinned']=''
# A tab that was hidden in Settings after it was used.
shown=list(o['tabs']);kept=[]
for v in ('Year','Timer','Tasks','Notes'):
    i.showpanel(v);i.showpanel('');was=opens();h.change('tabs',[a for a in shown if a!=v]);kept.append((v,was,opens()));o['pinned']=v;kept[-1]+=(opens(),);o['pinned']='';h.change('tabs',list(shown))
check('a hidden tab does not open, except on purpose',all(was==v and now=='Home' and pin==v for v,was,now,pin in kept),kept)
print(f'{len(bad)} failed' if bad else 'It opens where you left it',flush=True);finish(bool(bad))
