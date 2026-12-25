"""The notch on a real Mac: it stays in sight in other apps, the companion is not rebuilt, and a swipe is one gesture.

    python build/mac_test.py [app folder]        Needs a Mac with a screen. Finder comes forward for a moment."""
import sys,os,re,json,tempfile,subprocess,time
sys.path.insert(0,sys.argv[1] if sys.argv[1:] else 'app')
if sys.platform!='darwin':raise SystemExit('This test needs a Mac')
import native,cast
from drift import *
import AppKit,Quartz,objc
from ctypes import c_void_p
from PySide6.QtCore import QEventLoop,QPoint,QPointF
from PySide6.QtGui import QWheelEvent
turned=[];songs=[]
native.volume=lambda d:(turned.append(d) if d else None,(42,False))[1]
native.media=lambda k=None,v=0:{}
native.keypress=lambda:[]
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,'' if ok else more,flush=True);bad.append(text) if not ok else None
def wait(ms):q=QEventLoop();QTimer.singleShot(ms,q.quit);q.exec()
def frame(w):return objc.objc_object(c_void_p=int(w.winId())).window()
built=[];make=cast.Stage.__init__
def count(self,*a,**k):make(self,*a,**k);built.append(self)
cast.Stage.__init__=count
app=QApplication([]);app.setApplicationName('Drift');app.setQuitOnLastWindowClosed(False)
AppKit.NSApplication.sharedApplication().setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)
d=tempfile.TemporaryDirectory();spot=Path(d.name)/'preferences.json'
# A pointer on another monitor would trigger an automatic transfer mid-check.
spot.write_text(json.dumps(dict(look=2,claude=False,updates='Off',themeSync=False,askedStart=True,season='Off',
                                character='moko',fullscreen=False,react=False)))
h=Hub(app,spot);h.studio.media=lambda k,*a:songs.append(k);wait(1500)
front=subprocess.run(['lsappinfo','info','-only','bundleid',subprocess.run(['lsappinfo','front'],capture_output=True,text=True).stdout.strip()],capture_output=True,text=True).stdout
for _ in range(4):
    subprocess.run(['open','-a','Finder']);wait(700)
    if not AppKit.NSApp.isActive():break
check('another app can come to the front',not AppKit.NSApp.isActive())
shown={w['kCGWindowNumber'] for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly,0)}
for w in (*h.windows.values(),h.cast.stage):
    n=frame(w);name=type(w).__name__
    check(name+' stays in sight while another app is active',n.windowNumber() in shown and not n.hidesOnDeactivate())
    check(name+' follows to every Space and over fullscreen apps',n.collectionBehavior()&257==257,n.collectionBehavior())
# The workflow also runs this script on the last release, which may predate the games.
games=hasattr(cast.Stage,'displays')
if games:
    h.cast.stop_host();h.cast.sync();wait(400)
    check('a new companion does not take the keyboard',not AppKit.NSApp.isActive())
    built[:]=built[-1:]
wait(4000)
check('the companion is built once',len(built)==1,f'{len(built)} times in a few seconds')
check('its window fills the display',h.cast.stage.geometry()==native.area(h.cast.stage.i.scr),h.cast.stage.geometry())
i=h.windows[screen_id(app.primaryScreen())];edge=i.scr.geometry()
camera=native.camera(i.scr);print('camera housing:',camera,'points')
check('the notch touches the real top edge, or hangs below the camera',i.island().top()==(i.scr.availableGeometry().top() if camera else edge.top()),i.island())
check('it lies above the menu bar',frame(i).level()>Quartz.CGWindowLevelForKey(Quartz.kCGMainMenuWindowLevelKey),frame(i).level())
def under(x,y):return AppKit.NSWindow.windowNumberAtPoint_belowWindowWithWindowNumber_((x,AppKit.NSScreen.screens()[0].frame().size.height-y),0)
ours={frame(w).windowNumber() for w in (*h.windows.values(),h.cast.stage)}
c=i.island().center();check('a click on the notch reaches it',under(c.x(),c.y())==frame(i).windowNumber())
check('clicks on the menu bar and the desktop pass through',not ours&{under(edge.x()+x,edge.y()+y) for x,y in ((20,10),(200,10),(edge.width()-60,10),(300,600),(edge.width()-300,800))})
if games and 'iron-man' in h.packs.cast:
    # Battle effects must leave the keyboard and mouse with the app below.
    h.change('character','iron-man');wait(900);s=h.cast.stage;s.next=1e9
    subprocess.run(['open','-a','Finder']);wait(700)
    started=s.perform('battle');wait(2100);z=s.suit_scene;hit=None
    if z and s.theatre:
        x,y=z.extra['fight'].F
        hit=under(s.area.x()+x,s.area.y()+y)
        above=[w['kCGWindowNumber'] for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly,0)]
        check('the notch stays in front of a display action',above.index(frame(s.i).windowNumber())<above.index(frame(s.theatre).windowNumber()))
    check('a display action lets clicks through',hit is not None and hit not in {frame(w).windowNumber() for w in (s.i,s,s.theatre) if w},(started,hit))
    check('it leaves the keyboard to the app in use',not AppKit.NSApp.isActive())
    # A frame counts for at most 34 ms, so on a slow Mac the show takes longer than its own clock says.
    def closed():return not s.theatre and not s.leaving and not s.wings and s.hero.mode=='rope' and not s.performing
    inside,outside=s.clock,time.perf_counter();frames=[];tick=s.advance
    def counted(dt):frames.append(dt);tick(dt)
    s.advance=counted
    while not closed() and s.clock-inside<16 and time.perf_counter()-outside<90:wait(100)
    inside,outside=s.clock-inside,time.perf_counter()-outside;del s.advance
    check('its window closes afterwards',closed(),(bool(s.theatre),bool(s.leaving),len(s.wings),s.hero.mode,s.performing,s is h.cast.stage))
    print(f'the rest of the show: {inside:.1f} s of its own time in {outside:.1f} s, {len(frames)/max(.1,outside):.0f} frames a second',flush=True)
if games:
    import screen_play
    h.change('character','moko');wait(900);s=h.cast.stage;s.next=1e9
    subprocess.run(['open','-a','Finder']);wait(700)
    started=s.perform('bubbles');wait(4500)
    other=sorted(native.area(w.scr).getRect() for w in h.windows.values() if w is not s.i and w.isVisible())
    check('every other display has its own window',sorted(w.geometry().getRect() for w in s.wings)==other,len(s.wings))
    points=[r.center() for r in s.spectacle.rects() if s.rect().contains(r.center().toPoint())] if s.spectacle else []
    point=next((pt for pt in points if pt.y()>300),None)
    hit=under(s.area.x()+point.x(),s.area.y()+point.y()) if point else None
    check('a screen effect lets clicks through',bool(s.theatre) and hit is not None and hit not in {frame(w).windowNumber() for w in (s.i,s,s.theatre)},(started,hit))
    check('it leaves the keyboard to the app in use',not AppKit.NSApp.isActive())
    s.clear();s.begin(s.life());s.performing=False;wait(500)
    check('it closes when it is interrupted',s.spectacle is None and not s.theatre and not s.leaving and not s.wings)
    m=screen_play.menu(s);m.popup(s.mapToGlobal(QPoint(int(s.hero.x),int(s.hero.y))));wait(500)
    check('the play menu opens',m.isVisible() and len(m.actions())==7,len(m.actions()))
    m.close();wait(200)
    if 'thor' in h.packs.cast:
        h.change('character','thor');wait(900);s=h.cast.stage;s.next=1e9
        s.perform('stars');wait(1300)
        check('star drawing opens just the home window',s.theatre and s.theatre.ready and not s.wings and
              s.spectacle and s.spectacle.many==1)
        s.clear();s.begin(s.life());wait(500)
        s.perform('sky_strike');wait(2450)
        point=s.mapToGlobal(QPoint(s.width()//4,120))
        hit=under(point.x(),point.y())
        check('the storm stays on one display and lets clicks through',s.theatre and not s.wings and
              hit is not None and hit not in {frame(w).windowNumber() for w in (s.i,s,s.theatre)})
        s.clear();s.begin(s.life());wait(500)
        check('interrupting the storm clears the whole display',not s.theatre and not s.wings and
              not s.leaving and not s.strings and s.hero.mode=='rope')
h.o['positions'][i.name]=['Right',1,0];i.refresh();wait(300);check('a notch at the side stays below the menu bar',i.island().top()>=i.scr.availableGeometry().top(),i.island())
h.o['positions'].clear();i.refresh();wait(300);i.showpanel('Home');wait(400)
c=QPointF(i.mapFromGlobal(i.island().center()+QPoint(0,20)))
def swipe(dx,dy,n,glide=0):
    for k in range(n+glide):
        phase=Qt.ScrollBegin if not k else Qt.ScrollUpdate if k<n else Qt.ScrollMomentum
        QApplication.sendEvent(i,QWheelEvent(c,QPointF(i.mapToGlobal(c)),QPoint(dx,dy),QPoint(dx*2,dy*2),Qt.NoButton,Qt.NoModifier,phase,False));wait(4)
    wait(500)
swipe(0,4,30,40);check('a short swipe changes the volume a little',0<sum(turned)<=12,f'{sum(turned)}% in {len(turned)} steps')
swipe(-12,0,25,30);check('a sideways swipe skips one song',len(songs)==1,f'{len(songs)} skips')
import preferences
if hasattr(preferences,'places'):   # The short Settings, since 1.7.1.
    h.packs.refresh_library=lambda *a:None;shots=Path('shots');shots.mkdir(exist_ok=True);h.settings();p=h.pref;wait(700);room=p.height()>=736 and p.width()>=868   # A smaller screen may need a short scroll.
    check('Settings opens as a window of its own',p.isVisible() and p.width()>=720,p.size())
    for name in (*(k for k,_ in preferences.pages),*preferences.under):
        p.open(name);wait(350);bar=p.stack.currentWidget().verticalScrollBar();p.grab().save(str(shots/f"settings-{name.lower().replace(' ','-')}.png"))
        if name not in preferences.under:check(f'Settings, {name} fits without scrolling',not room or bar.maximum()==0,(bar.maximum(),p.height()))
        cut=[w.title.text() for k,w,_ in p.every_row() if k==name and w.isVisible() and w.title.width()<w.title.minimumSizeHint().width()]
        check(f'Settings, {name} shows whole words',not cut,cut)
    p.open('General');p.find.edit.setText('music');wait(500);found=p.borrowed
    p.grab().save(str(shots/'settings-search.png'));check('the search brings the switches',p.searching and len(found)>=2,len(found))
    p.find.edit.clear();wait(300);check('and gives them back',not p.searching and p.at=='General',p.at);p.close();wait(200)
h.cleanup()
if front:=re.search(r'="([\w.-]+)"',front):subprocess.run(['open','-b',front[1]])
print('FAILED' if bad else 'Drift behaves on this Mac',flush=True);os._exit(bool(bad))
