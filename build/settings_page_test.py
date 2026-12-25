"""The Settings window: eight short pages, a search that brings the switches, and nothing lost from the thirteen pages of Drift 1.7.0."""
import json,os,re,sys;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path[:0]=['app','build']
import traceback;sys.excepthook=lambda *a:(traceback.print_exception(*a),sys.stderr.flush(),os._exit(1))
from film import Film,finish,app
import native,relay,limits,handy
from PySide6.QtCore import QPoint,Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel,QLineEdit,QWidget
# Nothing here may touch this computer: not the sign-in entry, not the settings of Claude Code, not the notifications.
entry=[False];native.autostart=lambda on=None:entry.__setitem__(0,on) if on is not None else entry[0]
claude=dict(hooks=False,line=False,broken=False,part=False);calls=[];true=dict(connect=relay.connect,traces=getattr(relay,'traces',None))
def hook(on=True,path=None):
    if claude['broken']:raise ValueError('broken')
    calls.append(('hooks',on));claude['hooks']=on;claude['part']=False
def traces(path=None):
    if claude['broken']:raise ValueError('broken')
    return claude['hooks'] or claude['part']
def line(on,path=None):calls.append(('line',on));claude['line']=on
relay.connect,relay.connected,relay.traces=hook,lambda path=None:claude['hooks'] and not claude['broken'],traces;limits.link,limits.linked=line,lambda path=None:claude['line']
handy.Handy.snip=lambda self:calls.append('snip')
import preferences
from controls import *
from notch_picture import Shown
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more)[:900] if not ok else ''),flush=True);bad.append(text) if not ok else None
f=Film(character='moko',season='Off',updates='Off',themeSync=False,claude=False);h=f.h;o=h.o;real=h.change;h.save=lambda:None;h.packs.refresh_library=lambda *a:None
def plain(k,v):o[k]=v
def open_(name=0,w=868,hh=736):h.settings(name);h.pref.resize(w,hh);QTest.qWait(60);return h.pref
def rows(p,name=None):
    """Every row a page has, also behind More options."""
    root=p.sheets[name].scroll.widget() if name else p;return [w for c in root.findChildren(Card) for w in (c.box.itemAt(j).widget() for j in range(c.box.count())) if isinstance(getattr(w,'title',None),QLabel)]
def titles(p,name):return [w.title.text() for w in rows(p,name)]
def bare(text):return re.sub('<[^>]*>','',text)
def row(p,title,name=None):return next(w for w in rows(p,name) if bare(w.title.text())==title)
def seen(p):return [bare(w.title.text()) for w in rows(p) if w.isVisible()]
def control(p,title,kind=Switch,name=None):return row(p,title,name).findChildren(kind)[0]
def press(w):QTest.mouseClick(w,Qt.LeftButton);QTest.qWait(15)
MENU=['General','Look','Notch','Companion','Notifications','Reminders','Music and files','About']

# The menu, and what is on a page before anybody asks for more.
p=open_();check('the search waits until somebody uses it',not p.find.edit.hasFocus());check('the widgets fit in one row',len({r.y() for r in p.findChildren(Chips)[0].spots})==1);check('eight pages',[k for k,_ in preferences.pages]==MENU and [k for k,_ in p.nav.pages]==MENU,p.nav.pages)
before=json.dumps(o,default=str,sort_keys=True);count=0
for k in MENU:
    p.open(k);QTest.qWait(60);bar=p.stack.currentWidget().verticalScrollBar();n=len(seen(p));count+=n
    check(f'{k} fits on one screen',bar.maximum()==0,bar.maximum());check(f'{k} is short and has more behind one button',4<=n<=11 and seen(p)[-1]=='More options',seen(p))
    check(f'{k} is marked in the menu',p.nav.pages[p.nav.at][0]==k and p.at==k,(p.nav.at,p.at))
check('looking at every page changes nothing',json.dumps(o,default=str,sort_keys=True)==before);check('about sixty rows at first, not a hundred and twenty',count<=66,count)
for k in MENU:
    p.open(k);QTest.qWait(20);s=p.sheets[k];few=seen(p);press(s.more);many=seen(p);check(f'{k}: more opens',len(many)>len(few) and s.more.text=='Hide',many)
    QTest.qWait(30);top=s.more.row.mapTo(s.scroll.viewport(),QPoint(0,0)).y();bar=s.scroll.verticalScrollBar();check(f'{k}: what opened is in view',bar.maximum()==0 or top<60 or bar.value()==bar.maximum(),(top,bar.value(),bar.maximum()))
    press(s.more);check(f'{k}: and closes',seen(p)==few and s.more.text=='Show',seen(p))
blank=[(k,w.title.text()) for k in MENU for w in rows(p,k) if not __import__('finder').shut(w) and (w.note is not None and not w.note.isHidden() and not w.note.text().strip() or any(not b.text.strip() for b in w.findChildren(Press)))];check('no empty button and no empty line',not blank,blank)
twice=[t for k in MENU for t in set(titles(p,k)) if titles(p,k).count(t)>1];check('no name is on a page twice',not twice,twice)
check('every control has a name for screen readers',not [w.title.text() for w in rows(p) for c in w.findChildren(Moving) if isinstance(c,(Switch,Segments,Slider,Stepper)) and not c.accessibleName()])
text=' '.join(w.text() for w in p.findChildren(QLabel));check('no long dashes',not re.search('[\u2013\u2014]',text),re.findall('.{12}[\u2013\u2014].{12}',text));check('no milliseconds',not re.search(r'\bms\b',text),text[:200])

# A small window: nothing is cut off at the side.
p.resize(720,460);QTest.qWait(60)
for k in [*MENU,'All themes','Characters']:
    p.open(k);s=p.sheets[k];s.more and not s.showing and p.show_more(s);QTest.qWait(30);body=s.scroll.widget();check(f'{k} fits a small window',body.minimumSizeHint().width()<=s.scroll.viewport().width() and body.width()<=s.scroll.viewport().width(),(body.minimumSizeHint().width(),s.scroll.viewport().width()))

# Everything the settings of 1.7.0 could change can still be changed.
old='''accent adventure ai alerts ampm autoBreak autoPause bounce breaklen calm castVisits center character checkEvery chill claude clipboard clock24 codex companionWas corner covers datefmt delay
displayActions downloads drink dwell end eyes focusgoal fullscreen gear glow goal grow guests hideShare hotkey hover idleh idlew keepFiles left limit limitCards lyrics lyricsNotch media meetLead mode motion
musicPill nightlook notice opacity outfit pet pinned portalFights positions power quiet quietFeed rainlook react readKey region rest right scale scene sceneDialogue screenPlay season seconds selected sensors
shadow shoulders signalFold signalPlace signalSecs signals smart speed start style suitBehaviour system tabs theme themeEffects themeSync timerPill unit updates visitorsWas weekstart'''.split()
o['character']='iron-man';h.packs.refresh=lambda *a,**k:None;h.change=plain;p=open_();changed=set()
def moves(c):
    if isinstance(c,Switch):yield c.flip;yield c.flip
    elif isinstance(c,Segments):
        for j in [*range(len(c.choices)),0]:yield lambda j=j:c.select(j)
    elif isinstance(c,Choice):
        for j in (1,0):yield lambda j=j:c.setCurrentIndex(min(j,c.count()-1))
    elif isinstance(c,(Slider,Stepper)):yield lambda:c.put(c.high);yield lambda:c.put(c.low)
    elif isinstance(c,Swatches):yield lambda:c.choose(3);yield lambda:c.choose(0)
    elif isinstance(c,Tiles):yield lambda:c.choose(3);yield lambda:c.choose(0)
    elif isinstance(c,Chips):yield lambda:c.changed.emit([])
for c in [c for c in p.findChildren(Moving)+p.findChildren(Choice) if isinstance(c,(Switch,Segments,Choice,Slider,Stepper,Swatches,Tiles,Chips))]:
    for go in moves(c):
        a=json.loads(json.dumps(o,default=str));go();b=json.loads(json.dumps(o,default=str));changed|={k for k in b if a.get(k)!=b[k]}
check('every setting of 1.7.0 is still there',not set(old)-changed,sorted(set(old)-changed))
have={b.text for b in p.findChildren(Press)};want={'Change','All tricks','Surprise me','Try it on','Keep it','Confetti','Apply','Reset notch','Centre all','Quit','Copy report','Show the code','Choose a city','Reset','Import ZIP','Import folder'};check('and every button',want<=have,want-have)
f.close();f=Film(character='moko',season='Off',updates='Off',themeSync=False,claude=False);h=f.h;o=h.o;real=h.change;h.save=lambda:None;h.packs.refresh_library=lambda *a:None;claude.update(hooks=False,line=False);calls.clear()

# The old names of the pages still lead somewhere, and so does every name the program uses.
for name,page in {'Time and date':'General','Appearance':'Look','Activity':'Notifications','Meetings':'Reminders','Files':'Music and files','Features':'Music and files','Displays':'Notch','Wellbeing':'Reminders','Characters':'Characters','AI usage':'Notifications','System':'Music and files','Clipboard':'Music and files','Alerts':'Notifications'}.items():
    p=open_(name);check(f'{name} opens {page}',p.at==page,p.at)
used={a for file in Path('app').glob('*.py') for a in re.findall(r"settings\('([^']+)'\)",file.read_text('utf8'))};known=set(MENU)|set(preferences.places)|set(preferences.under);check('the program asks for no page that is gone',used<=known,used-known)
p=open_('AI usage');r=row(p,'Show limits and tokens');check('a setting behind More options is opened and in view',r.isVisible() and p.sheets['Notifications'].showing and r.mapTo(p,QPoint(0,0)).y()<p.height(),r.isVisible())
i=f.i;h.settings=(lambda keep:lambda name=0:(calls.append(name),keep(name))[1])(h.settings)
for panel,page in (('AI usage','Notifications'),('System','Music and files'),('Media','Music and files'),('Clipboard','Music and files'),('Alerts','Notifications'),('Home','General')):
    i.panel=panel;i.activate('Settings',0);check(f'Settings pressed in {panel}',h.pref.at==page,h.pref.at)
i.panel='';texts=' '.join(file.read_text('utf8') for file in Path('app').glob('*.py'));gone=re.findall(r"Settings, (?:Activity|Displays|Appearance|Features|Files|Meetings|Wellbeing|Characters)|under Appearance|in Appearance",texts);check('and no text sends people to a page that is gone',not gone,gone)

# Characters and all themes: pages of their own, with a way back.
p=open_('Companion');press(next(b for b in p.findChildren(Press) if b.text=='Change'));check('Change opens the characters',p.at=='Characters' and p.nav.pages[p.nav.at][0]=='Companion',p.at)
press(p.sheets['Characters'].back);check('and there is a way back',p.at=='Companion',p.at)
p.open('Look');press(control(p,'All themes of 2026',Press));check('Browse opens all themes',p.at=='All themes' and p.nav.pages[p.nav.at][0]=='Look',p.at);QTest.keyClick(p,Qt.Key_Escape);check('Escape goes back too',p.at=='Look',p.at)

# Settings that became simpler. A number from before stays until somebody picks.
o.update(dwell=900,delay=650,scale=110);p=open_();fast=control(p,'Opens',Segments);size=control(p,'Size',Segments)
check('a wait of before shows as the nearest word',fast.choices[fast.at][1]=='Slowly' and size.choices[size.at][1]=='Normal' and (o['dwell'],o['delay'],o['scale'])==(900,650,110),(fast.at,size.at,o['dwell']))
fast.select(0);check('Quickly is quick',80<=o['dwell']<=180,o['dwell']);size.select(2);exact=control(p,'Exact size',Slider);check('Large is large, and the exact size follows',o['scale']>=115 and exact.value==o['scale'],(o['scale'],exact.value));exact.put(75);check('and the other way round',size.choices[size.at][1]=='Small',size.at);exact.put(110);check('110 is nearly normal',size.choices[size.at][1]=='Normal');QTest.mouseClick(size,Qt.LeftButton,pos=QPoint(int(size.left(size.at))+8,16));check('and a click makes it exactly normal',o['scale']==100 and exact.value==100,(o['scale'],exact.value))
words=control(p,'Lyrics',Segments);got=[]
for j in (2,1,0):words.select(j);got.append((o['lyrics'],o['lyricsNotch'] and o['lyrics']))
check('Lyrics: own notch, in the notch, off',got==[(True,True),(True,False),(False,False)],got)
o['lyricsView']=False;words.select(1);check('in the notch: it opens there',o['lyricsView']);words.select(2);check('and afterwards it is as it was',not o['lyricsView']);words.select(0)
low=control(p,'An AI limit runs low');o.update(ai=False,limitCards=True);p.refollow();check('a limit can only be told when the limits are read',not low.isChecked());low.flip();check('so one switch turns on both',o['ai'] and o['limitCards'],(o['ai'],o['limitCards']));low.flip();check('and off leaves the numbers alone',o['ai'] and not o['limitCards'])
both=control(p,'A battery runs low or a device connects');o.update(power=False,gear=True);p.refollow();check('one of the two is enough',both.isChecked());both.flip();check('off is both off',not o['power'] and not o['gear']);both.flip();check('on is both on',o['power'] and o['gear']);control(p,'Battery of this computer').flip();check('each has a switch of its own',not o['power'] and o['gear'] and both.isChecked())
hours=row(p,'Only between').findChildren(Choice);o['clock24']=True;check('hours like the clock',len(hours)==2 and hours[0].currentText()=='8:00' and hours[1].currentText()=='22:00',[a.currentText() for a in hours]);control(p,'Clock',Segments).select(1);check('also with the other clock',hours[0].currentText()=='8 AM' and hours[1].currentText()=='10 PM',[a.currentText() for a in hours]);hours[1].setCurrentIndex(hours[1].count()-1);check('until midnight',o['end']==24,o['end'])
clear=control(p,'See-through',Slider);clear.put(30);check('see-through is the other side of opacity',o['opacity']==70,o['opacity']);clear.put(0)
week=control(p,'A new theme every week');week.flip();check('a new theme every week',o['season']=='Automatic');week.flip();check('or none',o['season']=='Off')
kept=next(a for a in h.packs.all.values() if a.colors);p.season(kept.id);week.flip();week.flip();check('on and off again brings the kept theme back',o['season']==kept.id,o['season']);p.season('Off')
kept=next(a for a in h.packs.all.values() if a.colors);p.season(kept.id);check('a theme that was kept is named',not week.isChecked() and kept.name in row(p,'A new theme every week').note.text(),row(p,'A new theme every week').note.text());p.season('Off')

# Claude Code: one switch for the connection and the notices.
c=control(p,'Claude Code finishes or needs me');r=row(p,'Claude Code finishes or needs me');o['claude']=True;p.open('Notifications');check('not connected is off',not c.isChecked());check('and it says what the switch will do','settings file' in r.note.text() and 'backup' in r.note.text(),r.note.text())
calls.clear();c.flip();check('on connects',c.isChecked() and o['claude'] and calls==[('hooks',True)],(calls,o['claude']));calls.clear();c.flip();check('off takes the hooks out again',not o['claude'] and calls==[('hooks',False)] and not c.isChecked(),(calls,o['claude']))
claude['broken']=True;c.flip();check('a file that cannot be read changes nothing, and it says so',not c.isChecked() and 'nothing was changed' in r.note.text(),(c.isChecked(),r.note.text()));claude.update(broken=False,hooks=False)
c.flip();claude['broken']=True;calls.clear();c.flip();check('switched off while the file cannot be read: the notices end, and it says that the hooks are still there',not o['claude'] and not c.isChecked() and not calls and 'still' in r.note.text(),(o['claude'],r.note.text()));claude.update(broken=False,hooks=False)
claude['part']=True;o['claude']=True;p.links_now();check('hooks of another copy, or only some of them: it is on, and says what to do',c.isChecked() and 'off and on' in r.note.text(),(c.isChecked(),r.note.text()));calls.clear();c.flip();check('and off removes those too',calls==[('hooks',False)] and not c.isChecked() and not o['claude'],(calls,o['claude']))
import tempfile
with tempfile.TemporaryDirectory() as d:
    d=Path(d)/'settings.json';check('no file, no hooks',true['traces'](d) is False);d.write_text('{"model":"x","hooks":{"Stop":[{"hooks":[{"type":"command","command":"other"}]}]}}','utf8');check('hooks of others do not count',true['traces'](d) is False)
    true['connect'](True,d);a=json.loads(d.read_text('utf8'));del a['hooks']['PermissionRequest'];a['hooks']['Notification'][-1]['hooks'][0]['args'][-1]='C:/Elsewhere/Drift/app/hook.py';d.write_text(json.dumps(a),'utf8');check('some hooks, or those of another copy, do',true['traces'](d) is True);true['connect'](False,d);a=json.loads(d.read_text('utf8'));check('all of them go, and nothing else',a=={'model':'x','hooks':{'Stop':[{'hooks':[{'type':'command','command':'other'}]}]}} and not true['traces'](d),a)
    d.write_text('{broken','utf8')
    try:true['traces'](d);check('a file that cannot be read is told apart',False)
    except ValueError:check('a file that cannot be read is told apart',True)
heard=[];listen=h.relay.listen;h.relay.listen=heard.append;fed=[];feed=h.handy.limits.feed;h.handy.limits.feed=fed.append
claude['line']=True;c.flip();c.flip();check('without the notices of Claude its limits still arrive',heard and heard[-1] is True and not o['claude'],heard)
class Sock:
    def __init__(self,e):self.data=b'';self.e=json.dumps(e).encode()+b'\n';self.said=b''
    def readAll(self):return self.e
    def write(self,b):self.said+=b
    def flush(self):pass
    disconnectFromServer=abort=flush
n=len(h.relay.items);h.relay.read(Sock(dict(hook_event_name='DriftStatus',rate_limits={'a':1})));q=Sock(dict(hook_event_name='PermissionRequest',tool_name='Bash',tool_input={'command':'x'},session_id='s'));h.relay.read(q);check('but nothing is shown, and Claude asks by itself',fed==[{'a':1}] and len(h.relay.items)==n and q.said==b'{}\n',(fed,len(h.relay.items)-n,q.said))
claude['line']=False;o['limitsLine']=False;c.flip();c.flip();check('without both nobody listens',heard[-1] is False,heard[-3:]);h.relay.listen=listen;h.handy.limits.feed=feed
b=control(p,'Claude limits',Press);calls.clear();press(b) if b.isVisible() else b.clicked.emit();check('limits connect as before',calls==[('line',True)] and b.text=='Disconnect',calls)

# Themes as pictures, and the notch as it is.
p.open('Look');t=control(p,'Theme',Tiles);QTest.qWait(30);j=[k for k in t.names].index('Ocean');press_at=t.spot(j).center().toPoint();QTest.mouseClick(t,Qt.LeftButton,pos=press_at);check('a tile picks the theme',o['theme']=='Ocean',o['theme']);t.setFocus();QTest.keyClick(t,Qt.Key_Left);check('and so do the arrow keys',o['theme']=='Midnight',o['theme'])
check('the accent says when it shows',bool(row(p,'Accent colour').note.text().strip()));t.choose(0);check('and says nothing when it does',not row(p,'Accent colour').note.isVisible(),row(p,'Accent colour').note.text())
p.open('Notch');QTest.qWait(30);pic=p.findChild(Shown);i=f.i;i.showpanel('Notes');f.run(.6,False);items,view,look=list(i.items),i.view,dict(i.seen);one=pic.grab().toImage();check('the picture leaves the real notch alone',i.items==items and i.view==view and i.seen==look and i.panel=='Notes')
i.showpanel('');f.run(.6,False);left=next(a for a in row(p,'What it shows').findChildren(Choice));left.setCurrentIndex([k for k,_ in left.choices].index('Water'));check('the lists change the notch',o['left']=='Water',o['left']);two=pic.grab().toImage();check('and the picture',one!=two);o['scale']=160;three=pic.grab().toImage();check('also its size',two!=three);o['scale']=100
h.windows,keep={},h.windows;check('no notch on screen is no problem',not pic.grab().isNull());h.windows=keep
show=control(p,'Show it on',Choice);show.setCurrentIndex([k for k,_ in show.choices].index('Custom'));QTest.qWait(30);check('picking displays yourself opens the list of them',o['mode']=='Custom' and p.sheets['Notch'].showing and row(p,'Show the notch here').isVisible());show.setCurrentIndex(0)
press_=control(p,'Start over',Press);o['idlew']=300;p.refollow();press_.clicked.emit();check('the notch can start over',o['idlew']==196 and o['left']=='Time' and control(p,'Width',Slider).value==196 and left.currentText()=='Time',(o['idlew'],o['left']))

# Finding.
p=open_('Reminders');order={k:titles(p,k) for k in p.sheets if k!='Found'};e=p.find.edit;check('a place to type',isinstance(e,QLineEdit) and e.placeholderText()=='Search settings')
QTest.keyClicks(e,'time');QTest.qWait(15);got=seen(p);check('time finds what is about time',{'Clock','Show seconds','What it shows','Show the timer while it runs','Only between','Focus time'}<=set(got) and 'Drink water every' not in got and 'Browser extension' not in got,got)
head=p.sheets['Found'].head.text();check('it counts them',head==f'{len(got)} settings for \u201ctime\u201d',head);check('nothing is marked in the menu',p.nav.at==-1);check('the word stands out','<span' in row(p,'Focus time').title.text() and '<span' not in row(p,'Only between').title.text(),row(p,'Focus time').title.text())
s=control(p,'Show seconds');was=o['seconds'];press(s);check('the switch itself is in the list',o['seconds']!=was);press(s)
QTest.keyClicks(e,'r');QTest.qWait(15);check('typing on narrows it',seen(p)==['Show the timer while it runs'] or 'Clock' not in seen(p),seen(p));check('one or many',p.sheets['Found'].head.text().split()[1] in ('setting','settings'))
QTest.keyClick(e,Qt.Key_Escape);check('Escape goes back to the page of before',p.at=='Reminders' and not e.text() and p.nav.pages[p.nav.at][0]=='Reminders',(p.at,e.text()));check('and every row is back in its place',{k:titles(p,k) for k in p.sheets if k!='Found'}==order,[k for k in order if titles(p,k)!=order[k]])
def find(text):e.setText(text);QTest.qWait(5);return seen(p)
for asked,title in {'dark mode':'Theme','colour':'Accent colour','color':'Accent colour','startup':'Start with Windows','boot':'Start with Windows','login':'Start with Windows','mute':'Quiet mode','do not disturb':'Quiet mode','volume':'Scroll on the notch','monitor':'Show it on','screen':'Show it on','font':'Size','bigger':'Size','zoom':'Size','transparent':'See-through',
        'spotify':'Music controls','song words':'Lyrics','pomodoro':'Break length','google calendar':'Calendar','outlook':'Calendar','copy paste':'Remember what I copy','history':'Remember what I copy','headphones':'Headphones, mice and keyboards','update':'Updates','version':'Drift '+h.updater.version,'shortcut':'Open with Ctrl + Alt + D','fahrenheit':'Temperature','celsius':'Temperature','location':'City',
        'batman':'Moko','character':'Moko','pet':'Moko','hide character':'Show companion','bug':'Something does not work','exit':'Quit Drift','close drift':'Quit Drift','game':'Hide in full-screen apps','iphone':'Get files from my phone','ocr':'Copy text from a picture or video','camera':'Dot while an app listens or watches','privacy':'Private','india':'Festivals of','snow':'Snow, leaves and confetti','slow':'Animations','WATER':'Drink water every','codex':'Codex finishes','teams':'Hide the notch from screen sharing','chrome':'Browser extension','posture':'Stretch every'}.items():
    got=find(asked);check(f'\u201c{asked}\u201d finds {title}'.encode('ascii','replace').decode(),title in got or title=='Moko' and any(t.startswith('Moko') for t in got),got)
got=find('time banana');check('nothing found says so',not got and 'banana' in p.sheets['Found'].head.text() and any('another word' in w.text() for w in p.sheets['Found'].scroll.findChildren(QLabel)),got)
got=find('t');check('one letter is not enough to search',p.at=='Reminders' and len(got)<12,(p.at,len(got)))
find('companion');check('rows that are not for this character stay away','Portal fights' not in seen(p) and 'Opponents' not in seen(p),seen(p));find('character');press(next(b for b in p.findChildren(Press) if b.text=='Change' and b.isVisible()));check('a button in the list still leads on',p.at=='Characters' and not e.text() and {k:titles(p,k) for k in p.sheets if k!='Found'}==order,(p.at,e.text()))
p.open('General');e.setText('x');p.open('Look');check('one letter does not stay either',not e.text());find('theme');p.nav.setFocus();QTest.keyClick(p.nav,Qt.Key_Down);check('the arrow keys start at the top of the menu',p.at=='General',p.at)
card=row(p,'Position').parentWidget();check('a display is named in the results',card.aside=='main display',card.aside);card.aside='Office, main display';got=find('position');check('and there is no doubt which',any(w.text()=='Notch, Office, main display' for w in p.sheets['Found'].scroll.findChildren(QLabel)),got);find('')
was={'Problem report':'Something does not work','When there is an update':'Updates','Remind me every':'Drink water every','Daily glasses':'Glasses of water','Daily focus goal':'Focus time','Show on':'Show it on','Use in Custom':'Show the notch here','Media controls':'Music controls','Find missing artwork':'Find missing covers','Synced lyrics':'Lyrics','Lyrics in their own notch':'Lyrics',
    'Clipboard history':'Remember what I copy','Items to keep':'Copies to keep','Keep the Shelf after quitting':'Keep files on the Shelf','Local activity file':'Notices from my own scripts','Show downloads':'A download finishes','Send files to this computer':'Get files from my phone','Copy text now':'Copy text from a picture or video','Calendar link':'Calendar','Remind me before':'Tell me before a meeting',
    'Google Calendar':'Calendar','iCloud':'Calendar','Show finished sessions and requests':'Claude Code finishes or needs me','Codex':'Codex finishes','App notifications':'Another app sends a notification','Tell me when a limit runs low':'An AI limit runs low','Place':'Where it appears','Details':'After it is read','See how it looks':'See an example','Accent':'Accent colour','Opacity':'See-through','Glow from album art':'Glow from the album cover',
    'Festivals from':'Festivals of','Get new themes from GitHub':'Get new themes','Theme particles':'Snow, leaves and confetti','Animate':'Animations','Overall size':'Exact size','Attach to the top':'Shape','Visible tabs':'Widgets inside it','Format':'Clock','Style':'Date','Open when I hover':'Open when I point at the notch','Wait before opening':'Opens','Stay open after I leave':'Closes','Open on':'Starts on','Start when I sign in':'Start with Windows',
    'Hide in fullscreen apps':'Hide in full-screen apps','Show microphone and camera use':'Dot while an app listens or watches'}
lost={a:(b,find(a)) for a,b in was.items()};lost={a:b for a,b in lost.items() if b[0] not in b[1]};check('every name of 1.7.0 finds its setting',not lost,lost)
for asked,*need in (('reminders','Drink water every','Stretch every','Skip reminders while I am away'),('remind','Drink water every','Tell me before a meeting'),('displays','Show it on','Show the notch here'),('colours','Theme','Accent colour'),('meetings','Tell me before a meeting','Calendar'),('how to change the size','Size','Exact size'),('turn off animations','Animations')):got=find(asked);check(f'"{asked}" finds all of it',set(need)<=set(got),got)
find('theme');p.nav.select(0);check('the menu ends the search',p.at=='General' and not e.text() and {k:titles(p,k) for k in p.sheets if k!='Found'}==order,p.at)
QTest.keyClick(p,Qt.Key_F,Qt.ControlModifier);QTest.qWait(10);check('Ctrl + F goes to the search',p.find.edit.hasFocus() or app.focusWidget() is p.find.edit,app.focusWidget())
find('sound');h.packs.use('echo') if 'echo' in h.packs.cast else None;QTest.qWait(30);p.refresh_companion();find('');check('another character while searching is no problem',titles(p,'General')==order['General'])
import finder;every={bare(t) for k in p.sheets for t in titles(p,k)};stale=[t for t in finder.words if t not in every and t not in finder.elsewhere];check('no search words for a setting that is gone',not stale,stale)
from time import perf_counter
def pace():a=__import__('film').real[1]();[find(t) for t in ('th','the','them','theme','no','not','notc','notch')];return (__import__('film').real[1]()-a)/8
took=min(pace() for _ in range(4));check('typing stays smooth',took<.12,took)   # The best of four, because other programs run too.
said={k:{bare(w.title.text()):w.note.text() for w in rows(p,k) if w.note} for k in MENU};find('');need={'Claude Code finishes or needs me':'Nothing leaves this computer','Codex finishes':'this computer','An AI limit runs low':'this computer','Another app sends a notification':'Windows may ask','Something does not work':'recent errors','Teleprompter':'check your sharing preview','Get files from my phone':'Downloads'}
for title,words_ in need.items():check(f'{title}: still says {words_}',any(words_ in a.get(title,'') for a in said.values()),[a.get(title) for a in said.values() if title in a])
r=row(p,'Show the notch here');plain_=r.title.styleSheet();p.reveal('Notch','Show the notch here');QTest.qWait(30);p.reveal('Notch','Show the notch here');QTest.qWait(2100);check('a name that was pointed at gets its colour back',r.title.styleSheet()==plain_,r.title.styleSheet())
o['style']='Docked';p.open('Notch');look=p.findChildren(Shown)[0];wide={}
for z in (140,160):
    o['scale']=z;a=look.grab().toImage();wide[z]=sum(a.pixelColor(x,3)!=a.pixelColor(1,a.height()//2) for x in range(a.width()))
check('a larger notch is larger in the picture',wide[160]>wide[140]+10,wide);o['scale']=100
from shiboken6 import isValid
h.settings('Characters');p=h.pref;QTest.qWait(80);app.processEvents();first=[c.y() for c in p.findChildren(__import__('catalogue').CharacterCard) if c.isVisible()];check('four characters in a row',first.count(min(first))==4 or p.width()<900,(first.count(min(first)),p.width()))
from PySide6.QtCore import QTimer,QEvent
p.close();check('a closed window rests',not any(t.isActive() for t in p.findChildren(QTimer)));h.settings('About');QTest.qWait(30);app.sendPostedEvents(None,QEvent.DeferredDelete);check('and is gone when the next one opens',not isValid(p));p=h.pref
p.close();u=h.updater;kind=type(u);keep=u.managed;u.managed=True;p=open_('About');about=titles(p,'About');check('from the Microsoft Store there is nothing to set about updates','Updates' not in about and 'Look for updates' not in about and p.sheets['About'].more is None and any(t.startswith('Drift ') for t in about),about);p.find.edit.setText('update');QTest.qWait(5);got=seen(p);check('and the search says who brings updates',len(got)==1 and got[0].startswith('Drift '),got);u.managed=keep
p.close();print('Settings are short, searchable and complete' if not bad else f'{len(bad)} failed: {bad}',flush=True);finish(bool(bad))
