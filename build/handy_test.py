"""Runs the everyday tools in the real notch with made-up devices, meetings and limits. Nothing is sent, opened or copied."""
import sys;sys.path.insert(0,'app')
from drift import *
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
import tempfile,relay,bridge,handy,meet,downloads,types
from PySide6.QtTest import QTest
from PySide6.QtGui import QImage
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '');bad.append(text) if not ok else None
relay.channel=lambda:'drift-relay-test'
# Use a foreground state that permits notification cards throughout the test.
native.foreground=lambda notice:((0,0,0,0),'',False,0,False)
app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.TemporaryDirectory();(Path(d.name)/'c.json').write_text(json.dumps(dict(season='Off',character='None',pet=False,hover=False,downloads=False,fullscreen=False,gear=False)))
h=Hub(app,Path(d.name)/'c.json');QTest.qWait(700);y=h.handy;o=h.o
opened=[];copied=[];shown=[]
for m in (handy,meet,downloads):m.QDesktopServices=types.SimpleNamespace(openUrl=lambda u:opened.append(u.toString()))
handy.QApplication=types.SimpleNamespace(clipboard=lambda:types.SimpleNamespace(setText=copied.append),topLevelWidgets=QApplication.topLevelWidgets);downloads.reveal=shown.append
def wait(ms):
    end=time.time()+ms/1000
    while time.time()<end:h.quiet=False;QTest.qWait(30)
i=h.current();card=lambda:next((a for a in h.windows.values() if a.hud=='Card'),None)
# awake
awake=[];real=bridge.awake;bridge.awake=lambda on:(awake.append(on),real(on))[1]
y.action(i,'Keep awake');check('keep awake switches on',y.awake==-1 and y.staying()=='On' and awake==[True]);wait(200)
y.stay(30);check('it can end by itself',y.staying().startswith('To '));y.awake=time.time()-1;wait(1400);check('and it does',y.awake==0 and awake[-1]==False and card() and card().text=='Keep awake ended')
y.stay(-1);h.battery=types.SimpleNamespace(percent=14,power_plugged=False);h.next['battery']=time.time()+99;wait(1400);check('a low battery ends it',y.awake==0)
h.battery=None
# devices
y.found([dict(name='MX Keys',level=70,kind='Keyboard')]);y.found([dict(name='MX Keys',level=70,kind='Keyboard'),dict(name='Sony WH-1000XM5',level=None,kind='Music')]);o['gear']=True;h.next['gear']=time.time()+99
for a in h.windows.values():a.activate('Dismiss')
check('it waits for the battery level',card() is None);y.found([dict(name='MX Keys',level=70,kind='Keyboard'),dict(name='Sony WH-1000XM5',level=80,kind='Music')]);c=card();check('a new device gets one card',c and c.text=='Sony WH-1000XM5' and '80%' in c.sub,c and (c.text,c.sub))
if c:c.activate('Dismiss')
y.found([dict(name='MX Keys',level=14,kind='Keyboard')]);c=card();check('a low battery gets one card',c and c.text=='MX Keys' and '14%' in c.sub)
if c:c.activate('Dismiss')
y.found([dict(name='MX Keys',level=13,kind='Keyboard')]);check('only once',card() is None)
# meetings
now=time.time();a=dict(start=now+280,end=now+2000,title='Design review',room='Google Meet',link='https://meet.google.com/abc-defg-hij');y.meet.urls=['x'];y.meet.due=now+999;y.meet.rows=[a,dict(start=now+9000,end=now+9900,title='Later',room='',link='')];wait(1400)
s=h.relay.items[0] if h.relay.items else None;check('a meeting gets its card',s and s.title=='Design review' and s.buttons==(('join','Join'),) and s.body.startswith('In 5 min'),s and (s.title,s.body))
a['start']=time.time()+100;y.meet.told.add((a['start'],a['title']));wait(1300);check('the minutes count down',h.relay.items and h.relay.items[0].body.startswith('In 2 min'),h.relay.items and h.relay.items[0].body)
h.relay.answer(h.relay.items[0],'join');check('join opens the link',opened==['https://meet.google.com/abc-defg-hij'],opened);wait(1300);check('it does not come back',not h.relay.items)
y.meet.join(dict(link='https://evil.example/zoom.us/j/1'));check('other links stay closed',len(opened)==1);check('the idle slot counts down',y.slot('Next meeting')[0]=='2 min',y.slot('Next meeting'))
secret='https://calendar.google.com/calendar/ical/secret-part/basic.ics'
existing=y.meet.urls.copy()
result=y.meet.change(secret)
if result.startswith('That'):
    probe=Path(d.name)/'credential-probe.bin'
    try:bridge.seal('probe',probe)
    except OSError as ex:
        if not WIN or getattr(ex,'winerror',None) not in (2,1312,2148073483):raise
        print('SKIP Windows user encryption round-trip: credential store unavailable in this session')
        check('no plaintext calendar link is saved if encryption is unavailable',
              not probe.exists() and not y.meet.file.exists() and y.meet.urls==existing and secret not in h.path.read_text())
    else:
        check('operating-system storage works but the application could not save the link',False)
else:
    kept=y.meet.file.read_bytes()
    protected=b'secret-part' not in kept if WIN else y.meet.file.stat().st_mode&0o077==0
    check('the calendar link is protected for the current user',
          protected and 'secret-part' not in h.path.read_text() and meet.Meetings(h).urls==[secret])
y.meet.change('')
check('clearing removes it',not y.meet.file.exists())
# convert
pic=Path(d.name)/'Photo one.png';im=QImage(2600,1800,QImage.Format_RGB32);im.fill(QColor('#4477aa'));im.save(str(pic));h.files=[str(pic)]
y.convert('jpg',h.files);wait(1500);s=h.relay.items[0] if h.relay.items else None;check('a photo is converted onto the shelf',s and s.kind=='done' and h.files[0].endswith('Photo one.jpg') and len(h.files)==2,s and vars(s));h.relay.answer(s,'show');check('show in folder',shown and shown[0].endswith('Photo one.jpg'))
broken=Path(d.name)/'broken.png';broken.write_bytes(b'not a picture');y.convert('jpg',[str(broken)]);wait(900);s=h.relay.items[0];check('a broken file is explained',s.kind=='note' and 'broken.png' in s.body,(s.title,s.body));h.relay.drop(s)
# teleprompter
o['script']='\n'.join(f'Line number {n} of the talk goes here.' for n in range(60));veils=[];real_v=bridge.veil;bridge.veil=lambda w,on:(veils.append((getattr(w,'panel',''),on)),real_v(w,on))[1]
y.action(i,'Prompter');wait(900);t=y.prompter;check('the teleprompter opens, hidden from recordings',i.view=='Prompter' and ('Prompter',True) in veils,veils);y.action(i,'prompt:play');wait(1500);at=t.at;check('it scrolls',at>5,at)
i.leave();wait(1500);check('it stays when the pointer leaves',i.panel=='Prompter' and t.at>at);i.card('Water break','x');check('cards do not cover it',i.view=='Prompter')
rate=t.pace();y.action(i,'prompt:faster');check('faster is faster',t.pace()>rate and o['promptRate']==140);y.action(i,'prompt:larger');wait(80);check('a new size keeps the place',abs(t.at/t.full()-at/t.full())<.2)
y.action(i,'prompt:close');wait(500);check('closing ends it',i.panel=='' and not t.playing and veils[-1][1]==False,veils)
# right click, with the menu caught
menus=[];h.studio.popup=lambda title,rows:menus.append((title,[r[0] for r in rows]))
y.context(i,'Keep awake');y.context(i,'file:'+str(pic));check('right clicks offer more',len(menus)==2 and 'For 1 hour' in menus[0][1] and 'Photos as JPG' in menus[1][1] and menus[1][1][-1]=='Remove from Shelf',menus)
# cost while nothing happens
n=200;t0=time.perf_counter()
for _ in range(n):h.next.pop('handy',None);h.next['gear']=h.next['limits']=time.time()+99;y.tick(time.time())
print(f'     one round of checks takes {(time.perf_counter()-t0)/n*1000:.3f} ms')
h.cleanup();check('quitting lets the computer sleep',y.awake==0 or awake[-1]==False);print('FAILED' if bad else 'All everyday tool checks passed');sys.exit(bool(bad))
