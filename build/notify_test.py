"""Clicking an app notification brings that app forward, or opens it. Nothing is really opened or read."""
import sys;sys.path.insert(0,'app')
from drift import *
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
import tempfile,relay
from PySide6.QtTest import QTest
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '');bad.append(text) if not ok else None

# Which open window belongs to the app behind a notification.
procs=[(11,r'C:\Program Files\WindowsApps\5319275A.WhatsAppDesktop_2.2450.6.0_x64__cv1g1gvanyjgm\WhatsApp.exe'),
       (12,r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
       (13,r'C:\Program Files\Microsoft Office\root\Office16\OUTLOOK.EXE'),
       (14,r'C:\Users\me\AppData\Local\slack\app-4.41.105\slack.exe'),
       (15,r'C:\Windows\explorer.exe')]
check('a Store app is found by its package',native.owner_of('5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App','WhatsApp',procs)==11)
check('a desktop app is found by its program',native.owner_of('Microsoft.Office.OUTLOOK.EXE.15','Outlook',procs)==13)
check('a browser is found by its name',native.owner_of('Chrome','Google Chrome',procs)==12)
check('an app named in its id is found',native.owner_of('com.squirrel.slack.slack','Slack',procs)==14)
check('an app that is not open is not guessed',native.owner_of('MSTeams_8wekyb3d8bbwe!MSTeams','Microsoft Teams',procs) is None)
check('Explorer is never picked',native.owner_of('Microsoft.Windows.Explorer','File Explorer',procs) is None)

# An app with no window open is started through the Start menu entry Windows keeps for it.
started=[];native.start=started.append
check('an app that is not open is started',native.show_app('Drift Test','DriftTest.Notice_0123456789abc!App') and started==['shell:AppsFolder\\DriftTest.Notice_0123456789abc!App'],started)
started.clear()
check('a broken id starts nothing',not native.show_app('Bad','bad\nid') and not started,started)

# The notch: a notification card and a row of the Alerts list both open the app.
relay.channel=lambda:'drift-relay-notify-test'
native.foreground=lambda notice:((0,0,0,0),'',False,0,False)
native.notifications=lambda:None
shown=[];native.show_app=lambda name,app='':shown.append((name,app)) or True
app=QApplication([]);app.setQuitOnLastWindowClosed(False);d=tempfile.TemporaryDirectory()
(Path(d.name)/'c.json').write_text(json.dumps(dict(season='Off',character='None',pet=False,hover=False,alerts=True,updates='Off',themeSync=False,claude=False)))
h=Hub(app,Path(d.name)/'c.json');QTest.qWait(500);h.quiet=False
h.receive('alerts',None,None)
h.receive('alerts',(123.0,'WhatsApp','Asha  See you at 6','Asha','See you at 6','5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App'),None)
s=next((s for s in h.relay.items if s.kind=='note'),None)
check('the notification gets a card',s is not None and s.source=='WhatsApp' and s.title=='Asha',[(a.kind,a.title) for a in h.relay.items])
i=h.current()
if s:i.activate(f'signal:{s.id}:open',0)
check('clicking the card opens WhatsApp',shown==[('WhatsApp','5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App')],shown)
check('the card closes',s not in h.relay.items)
shown.clear();i.activate('alert:0',0)
check('clicking it in the Alerts list opens WhatsApp too',shown==[('WhatsApp','5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App')],shown)
shown.clear();h.feed.append((1.0,'Old','From an earlier version'));i.activate('alert:1',0)
check('an older entry opens by name',shown==[('Old','')],shown)
shown.clear();i.activate('alert:9',0)
check('a row that is gone does nothing',shown==[])
print('All notification clicks open their app.' if not bad else f'{len(bad)} failed')
sys.stdout.flush();os._exit(1 if bad else 0)
