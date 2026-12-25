"""Everyday basics: every icon says what it does, and no question can end up behind the notch or other windows."""
import os,re,sys,time;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path[:0]=['app','build']
from film import Film,finish,app
from island import tabs,details
from PySide6.QtCore import QEvent,QPoint,Qt,QTimer
from PySide6.QtGui import QHelpEvent
from PySide6.QtWidgets import QToolTip,QDialog,QMessageBox,QFileDialog
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more) if not ok else ''),flush=True);bad.append(text) if not ok else None
f=Film(size=(1180,470),music=False,season='Off',character='None',lyrics=True,lyricsNotch=True,clipboard=True);h=f.h;i=f.i;h.job=lambda *a:None;o=h.o;o['city']='X'
o['tasks']=[['Call Sam',time.time()+4000,False]];o['notes']=[['Milk',time.time(),False]]
players=[dict(id='A.exe',app='Cosmotune',title='River Town',artist='',playing=True,shown=True),dict(id='B',app='Brave',title='A video',artist='',playing=False,shown=False)]
h.track=dict(title='River Town',artist='Example',playing=True,pos=5,duration=212,app='Cosmotune',seek=True,players=players,received=time.monotonic());h.studio.lines=[(0.,'One'),(9.,'Two')];h.studio.lyric_key=('River Town','Example')
check('Windows shows tips although the notch never becomes the active window',i.testAttribute(Qt.WA_AlwaysShowToolTips))
def tip(r):
    z=i.zoom;at=QPoint(round((r.center().x()+i.off.x())*z),round((r.center().y()+i.off.y())*z));QToolTip.hideText()
    app.sendEvent(i,QHelpEvent(QEvent.ToolTip,at,i.mapToGlobal(at)));return QToolTip.text()
mute,odd={},{}
for v in tabs+details+['Prompter']:
    i.showpanel(v);i.leaveAt=0;f.run(.4,False)
    for r,k in list(i.items):
        if k=='Scrub':continue
        t=tip(r)
        if not t and v!='Tools':mute[k]=v
        elif t and (re.search(r':(?! )',t) and not t.startswith('Shortcut') or re.search(r'^[a-z]|\d+$',t) and not re.search(r'min$',t) or t in ('−','+','Home','Previous month')):odd[k]=t
check('every icon has a tip',not mute,mute);check('and it is in plain words',not odd,odd)
i.showpanel('Tools');i.leaveAt=0;f.run(.4,False);check('also the row of icons above Tools',tip(next(r for r,k in i.items if k=='Tasks'))=='Tasks')
# Windows with a question.
seen=[]
def look():
    for w in app.topLevelWidgets():
        if isinstance(w,QDialog) and w.isVisible():seen.append((w.windowTitle(),bool(w.windowFlags()&Qt.WindowStaysOnTopHint)));w.reject()
QTimer.singleShot(50,look);h.studio.editor('Note','Saved locally.')
check('the note window opens above everything',seen and seen[0][1],seen)
def never(*a,**k):raise AssertionError('a window that can hide behind the notch')
# Drift lives by the clock. Windows gives a taskbar button to every window that belongs to no other window.
import front
h.settings();held=h.pref.windowHandle().transientParent();check('the settings window has no button in the taskbar',held is not None and not held.isVisible() and held is front.host().windowHandle(),held)
check('and cannot be minimised to nowhere',not h.pref.windowFlags()&Qt.WindowMinimizeButtonHint and bool(h.pref.windowFlags()&Qt.WindowCloseButtonHint),h.pref.windowFlags())
check('but does not cover other programs for good',not h.pref.windowFlags()&Qt.WindowStaysOnTopHint);h.pref.close()
kept=[]
def look():
    for w in app.topLevelWidgets():
        if isinstance(w,QDialog) and w.isVisible():kept.append(w.windowHandle().transientParent());w.reject()
QTimer.singleShot(50,look);h.studio.editor('Note','Saved locally.');check('nor has a window with a question',kept and kept[0] is not None,kept)
QMessageBox.question=QMessageBox.information=QMessageBox.warning=staticmethod(never)
o['notes']=[['Note',0,False]]*50;i.hud='';h.studio.entry('Notes');check('a full list is told in the notch',i.hud=='Card',i.hud);o['notes']=[]
owner=[];QFileDialog.getOpenFileName=staticmethod(lambda parent,*a:(owner.append(parent),('',''))[1]);QFileDialog.getSaveFileName=QFileDialog.getOpenFileName
QFileDialog.getExistingDirectory=staticmethod(lambda parent,*a:(owner.append(parent),'')[1])
h.studio.popup=lambda title,rows:[fn() for text,fn in rows[:2]]
h.studio.edit_slot(0);h.zip(i)
check('file windows open above the notch',len(owner)==3 and all(w and w.windowFlags()&Qt.WindowStaysOnTopHint for w in owner),owner)
# The file with the settings, the tasks and the notes. Whatever happens to it, nothing in it is thrown away without a copy and a word.
import json,tempfile,threading,ctypes,shutil,film
from core import dt
from drift import Hub,WIN
room=Path(tempfile.mkdtemp(prefix='drift-basics-'));count=0
OLD=dict(look=2,yearTab=1,character='None',pet=False,season='Off',updates='Off',claude=False,media=False,hotkey=False,downloads=False,askedStart=True,clipboard=True,accent='Rose',water=3,positions={},focuslog={'2026-12-01':1500.5},tasks=[['Call Sam',0,False],['Pay the rent',1.8e9,True]],notes=[['Wifi \u0ba8 key',1.7e9,True]])
def place(data=OLD,copy=None):
    """A folder of its own with a settings file in it, and the copy Drift has made of an earlier one."""
    global count;count+=1;to=room/str(count);to.mkdir();file=to/'c.json'
    if data is not None:file.write_bytes(data if isinstance(data,bytes) else json.dumps(data).encode())
    if copy:(to/'c.copy.json').write_text(json.dumps(copy))
    return file
def start(file):g=Hub(app,file);g.pulse.stop();g.tray.hide();g.job=lambda *a:None;return g
def stop(g):g.cleanup();[a.hide() for a in g.windows.values()];[t.stop() for t in g.findChildren(QTimer)]
def beat(g):film.Clock.at+=1.1;g.quiet=False;g.keep_trying()
texts=lambda g:([r[0] for r in g.o['tasks']],[r[0] for r in g.o['notes']]);ALL=(['Call Sam','Pay the rent'],['Wifi \u0ba8 key']);told=lambda g:[(s.title,s.body) for s in g.relay.items if s.source=='Drift'];kept=lambda file:sorted(a.name for a in file.parent.glob('c.broken-*'))
zone=int(dt.datetime.now().astimezone().utcoffset().total_seconds());far=zone-9000;sunday=dt.datetime(2030,1,6,8,tzinfo=dt.timezone(dt.timedelta(seconds=far))).timestamp();trip=[['Water the plants',sunday,False,dict(repeat='weekly',days=[6],at=480)],['Pay the card',sunday,False]]   # Saved in another land, and the computer has moved since.
file=place({**OLD,'tasks':trip,'zone':far});g=start(file);check('in another time zone a repeat keeps its day and hour',[dt.datetime.fromtimestamp(r[1]).strftime('%a %H:%M') for r in g.o['tasks']]==['Sun 08:00','Sun 10:30'],g.o['tasks']);g.save();check('and the new zone is written down',json.loads(file.read_text()).get('zone')==zone);stop(g)
file=place({**OLD,'tasks':trip});g=start(file);check('an earlier Drift did not write it down, so nothing moves',[r[1] for r in g.o['tasks']]==[sunday]*2,g.o['tasks']);stop(g)
file=place();g=start(file);same={k:v for k,v in OLD.items() if k not in ('tasks','notes') and g.o[k]!=v};check('the settings of an earlier Drift are read as they are',texts(g)==ALL and [r[:3] for r in g.o['tasks']]==OLD['tasks'] and g.o['notes']==OLD['notes'] and same in ({},{'water':3}),(texts(g),same))
g.o['tasks'].append(['One more',0,False]);good=g.save();check('a save leaves a copy beside it, and nothing else',good and sorted(a.name for a in file.parent.glob('c.*'))==['c.copy.json','c.json'] and json.loads((file.parent/'c.copy.json').read_text())['notes']==OLD['notes'],sorted(a.name for a in file.parent.iterdir()));check('and says nothing',told(g)==[],told(g));stop(g)
whole=json.dumps(OLD).encode()
for name,hurt in dict(half=whole[:len(whole)//2],zeros=bytes(len(whole)),empty=b'',list=b'[1]').items():
    file=place(hurt);(file.parent/'pins.dat').write_bytes(b'pinned');g=start(file);beat(g);check(f'a damaged file is kept whole: {name}',[(file.parent/a).read_bytes() for a in kept(file)]==[hurt],kept(file));check('and it is told in the notch',len(told(g))==1 and 'kept' in told(g)[0][1],told(g))
    check('Drift goes on, and what was pinned stays too',g.save() and (g.pins.save(g.clips),app.processEvents(),(file.parent/'pins.dat').exists())[2],g.stored);stop(g);check('also at the end',(file.parent/'pins.dat').exists())
    file=place(hurt,copy=OLD);g=start(file);beat(g);check('with a copy everything is back',texts(g)==ALL and g.o['accent']=='Rose',(texts(g),g.o['accent']));check('that is told as well, and the damaged one is kept all the same',len(told(g))==1 and 'copy' in told(g)[0][1] and [(file.parent/a).read_bytes() for a in kept(file)]==[hurt],(told(g),kept(file)));stop(g)
file.write_bytes(b'{');g=start(file);check('a second one of the same day does not take the place of the first',len(kept(file))==2 and texts(g)==ALL,kept(file));stop(g)
hurt={**OLD,'tasks':[['Call Sam',0,False],7,['Pay the rent',0,False]]};file=place(hurt);g=start(file);beat(g);check('when only some rows make no sense, the others stay and the file is kept',texts(g)==ALL and len(kept(file))==1 and len(told(g))==1,(texts(g),kept(file),told(g)));stop(g)
file=place(None,copy=OLD);g=start(file);beat(g);check('a file that is gone comes back from the copy',texts(g)==ALL and len(told(g))==1,(texts(g),told(g)));stop(g);file=place(None);g=start(file);beat(g);check('somebody new hears nothing of all this',texts(g)==([],[]) and told(g)==[] and g.save(),told(g));stop(g)
if WIN:
    k=ctypes.WinDLL('kernel32');k.CreateFileW.restype=ctypes.c_void_p;k.CloseHandle.argtypes=[ctypes.c_void_p];hold=lambda f:k.CreateFileW(str(f),0x80000000,0,None,3,0,None)
    file=place();a=hold(file);threading.Timer(.4,k.CloseHandle,(a,)).start();g=start(file);check('a file that is held for a moment is waited for',texts(g)==ALL and g.save() and texts(g)==ALL and told(g)==[],(texts(g),told(g)));stop(g)
    for copy in (None,{**OLD,'accent':'Mint','tasks':[['Call Sam',0,False,{'id':'a1'}],['Old one',0,False,{'id':'a2'}]]}):
        now_={**OLD,'tasks':[['Call Sam at noon',0,False,{'id':'a1'}],['Old one',0,False,{'id':'a2','seen':5}],['Pay the rent',1.8e9,True,{'id':'a3'}]]};file=place(now_,copy);(file.parent/'pins.dat').write_bytes(b'pinned');whole=json.dumps(now_).encode();a=hold(file);g=start(file)
        g.o['tasks'].insert(0,['Written meanwhile',0,False]);g.o['notes'].insert(0,['A new note',5,False]);g.change('goal',11)
        if copy:g.o['tasks'][:]=[r for r in g.o['tasks'] if r[0]!='Old one']
        beat(g);beat(g);ok=g.save();said=told(g);word=g.planner.topics(('saved',))['saved'];k.CloseHandle(a);check('a file that stays held is never written over',not ok and not g.stored and file.read_bytes()==whole and (file.parent/'pins.dat').exists(),(ok,file.read_bytes()[:80]));check('and the person hears why',len(said)==1 and 'Another program' in said[0][1],said);check('in the planner too',word['ok'] is False and 'Another program' in word['say'],word)
        beat(g);want=(['Written meanwhile','Call Sam at noon',*(['Old one'] if not copy else []),'Pay the rent'],['A new note','Wifi \u0ba8 key']);there=json.loads(file.read_text());check('as soon as it is free, everything is together',texts(g)==want==([r[0] for r in there['tasks']],[r[0] for r in there['notes']]) and g.stored,(texts(g),g.stored));check('with the settings of the file and what was changed since',(g.o['accent'],g.o['goal'],g.o['focuslog'].get('2026-12-01'))==('Rose',11,1500.5) and g.daybook.log is g.o['focuslog'],(g.o['accent'],g.o['goal'],g.o['focuslog']));check('and the word about it goes',told(g)==[],told(g));stop(g)
shutil.rmtree(room,True)
print(f'{len(bad)} failed' if bad else 'The basics work',flush=True);finish(bool(bad))
