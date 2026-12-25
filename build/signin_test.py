"""Drift offers once to start at sign-in. The sign-in entry is a stand-in, so the real one is never touched."""
import os,sys;os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path.insert(0,'app')
import native;native.foreground=lambda notice=False:((0,0,0,0),'',False,0,False);native.keypress=lambda:[]
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
from drift import *
import tempfile,updates,preferences
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None
real=time.time;ahead=[0.];time.time=lambda:real()+ahead[0]
entry=[False];calls=[];refuse=[False]
def autostart(on=None):
    if on is not None:
        calls.append(on)
        if refuse[0]:raise PermissionError('policy')
        entry[0]=on
    return entry[0]
native.autostart=autostart;updates.packaged=lambda:True
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
def start(spot=None,**more):
    spot=spot or Path(tempfile.mkdtemp())
    if not (spot/'c.json').exists():(spot/'c.json').write_text(json.dumps(dict(season='Off',character='None',pet=False,hover=False,updates='Off',themeSync=False,claude=False,media=False,sensors=False,hotkey=False,downloads=False,**more)))
    h=Hub(app,spot/'c.json');QTest.qWait(250);return h,spot
def stop(h):h.cleanup();[a.hide() for a in h.windows.values()]
def tick(h,seconds=40):ahead[0]+=seconds;h.next.clear();h.loop();QTest.qWait(30)
def card(h):return next((s for s in h.relay.items if s.session=='drift-signin'),None)
def saved(spot):return json.loads((spot/'c.json').read_text()).get('askedStart')

h,a=start();h.loop();check('not in the first seconds',card(h) is None)
tick(h);s=card(h);check('then a card asks',s is not None and [c for c,_ in s.buttons]==['no','yes'],h.relay.items)
check('nothing changed before the answer',not calls)
h.relay.answer(s,'yes');check('Yes adds the entry',calls==[True] and card(h) is None)
check('and is remembered',saved(a) is True,saved(a));tick(h);check('it does not ask twice',card(h) is None)
stop(h);entry[0]=False;h,_=start(a);tick(h);check('nor after a restart, even when switched off since',card(h) is None);stop(h)

calls.clear();h,a=start();tick(h);h.relay.answer(card(h),'no');check('No changes nothing and is remembered',not calls and saved(a) is True)
stop(h);h,_=start(a);tick(h);check('and stays answered',card(h) is None);stop(h)

h,a=start();tick(h);h.relay.drop(card(h));check('closing the card counts as an answer',saved(a) is True);stop(h)
h,a=start();tick(h);tick(h,3600);check('an unseen card goes away',card(h) is None and not saved(a));tick(h);check('and does not nag in the same run',card(h) is None)
stop(h);h,_=start(a);tick(h);check('but asks at the next start',card(h) is not None);stop(h)

entry[0]=True;h,a=start();tick(h);check('no question when it already starts at sign-in',card(h) is None and saved(a) is True);stop(h);entry[0]=False
updates.packaged=lambda:False;h,a=start();tick(h);check('no question when run from source',card(h) is None);stop(h);updates.packaged=lambda:True
native.autostart=lambda on=None:None;h,a=start();tick(h);check('no question where it is not available',card(h) is None);stop(h);native.autostart=autostart
h,a=start(quiet=True);tick(h);check('it waits while Quiet mode is on',card(h) is None);h.change('quiet',False);h.quiet=False;tick(h);check('and asks afterwards',card(h) is not None);stop(h)

h,a=start();tick(h);s=card(h);h.relay.answer(s,'open');QTest.qWait(60)
check('a click on the card itself is no answer',card(h) is s and not saved(a));check('it opens the place to change it',h.pref is not None and h.pref.isVisible())
next(b for b in h.pref.findChildren(preferences.Switch) if getattr(b,'signin',False)).toggled.emit(True);QTest.qWait(30)
check('and the switch there takes the card away',card(h) is None and saved(a) is True and entry[0] is True);stop(h);entry[0]=False;calls.clear()
refuse[0]=True;h,a=start();tick(h);h.relay.answer(card(h),'yes');QTest.qWait(30)
check('a refusal is said plainly',any('could not' in s.title.lower() for s in h.relay.items),[s.title for s in h.relay.items]);stop(h);refuse[0]=False

h,a=start();h.settings('General');QTest.qWait(250)
row=next((b for b in h.pref.findChildren(preferences.Switch) if getattr(b,'signin',False)),None)
check('the switch in Settings is there',row is not None)
if row:row.toggled.emit(True);QTest.qWait(30)
check('using it also answers the question',saved(a) is True and entry[0] is True,(saved(a),entry[0]));stop(h)
print('Drift asks once about sign-in' if not bad else f'{len(bad)} failed',flush=True);os._exit(bool(bad))
