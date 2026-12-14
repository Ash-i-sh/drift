"""Render every view to dist/preview for a visual review. Run from the project root."""
import sys;sys.path.insert(0,'app')
from drift import *
import tempfile
from PySide6.QtTest import QTest
from PySide6.QtGui import QImage
out=Path('dist/preview');out.mkdir(parents=True,exist_ok=True)
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
d=tempfile.TemporaryDirectory();(Path(d.name)/'c.json').write_text(json.dumps(dict(character='None',season='Off')))
h=Hub(app,Path(d.name)/'c.json');o=h.o
o.update(hover=False,motion=False,tasks=[['Review the new artwork',time.time()+3600,False],['Call Sam about Friday',time.time()+9000,False],['Export the final mix',0,True]],
    notes=[['Use the sunset cover for Afterglow',time.time(),True],['Book the train before Thursday',time.time(),False]],clipboard=True,ai=True,alerts=True,water=3)
day=dt.date.today();o['focuslog']={(day-dt.timedelta(days=j)).isoformat():m*60 for j,m in enumerate((50,95,0,40,110,75,25))}
QTest.qWait(2600)
h.pulse.stop()
def sky(t,c,d=1):return dict(temp=t,code=c,day=d)
h.studio.weather=dict(place='Lisbon, PT',now=dict(temperature_2m=18.4,apparent_temperature=17.2,weather_code=2,wind_speed_10m=14,is_day=1),
    hours=[dict(sky(t,c,x),hour=f'{(17+j)%24:02}') for j,(t,c,x) in enumerate([(18,2,1),(17,2,1),(16,61,0),(15,61,0),(14,3,0),(14,3,0),(13,1,0),(12,0,0),(12,0,0),(11,0,0)])],
    days=[dict(day=day+dt.timedelta(days=j),code=c,high=b,low=a,rain=r) for j,(c,a,b,r) in enumerate([(2,11,18,20),(61,10,15,80),(3,9,16,30),(0,8,19,0),(95,12,17,65)])])
h.clips=[['https://phosphoricons.com',time.time(),True],['Meeting moved to Thursday 15:30',time.time(),False]]
h.files=[str(Path('app/cover.png').resolve()),str(Path('CHECKLIST.md').resolve())]
h.tokens=[2481300,318400];h.stats=stats();h.vol=42
i=h.current();i.locate()
names_=sys.argv[1:] or ['Idle','Playing','Focus','Card','Home','Lyrics','Timer','Tools','Tasks','Notes','Shelf','Clipboard','Weather','Five days','Calendar','System','AI usage','Alerts','Companion','Battery','Inbox','Drop','Sound','Video','Running','Done','Ask','Long request','Note','Slots']
signals=('Done','Ask','Long request','Note','Slim','Slim ask','Below','Pushed')
if len(sys.argv)<2:names_=[a for a in names_ if a not in signals]
cols=1 if set(names_)&set(signals) else 3;cw,ch=(1180 if cols==1 else 624),(250 if cols==1 else 350);rows=math.ceil(len(names_)/cols)
sheet=QPixmap(cols*cw,rows*ch);sheet.fill(col('#5d7590'));q=QPainter(sheet)
for j,k in enumerate(names_):
    i.hud='';i.panel='';h.timer.stop();i.daily=k=='Five days'
    h.studio.ambient.playing=k=='Playing'
    if k=='Card':i.card('Water break','Log a glass of water','Drank it')
    elif k=='Focus':h.timer.start(1500)
    elif k=='Running':h.timer.start(1500);h.timer.until-=620;i.panel='Timer'
    elif k in ('Drop','Sound'):i.hud=k
    elif k not in ('Idle','Playing','Done','Ask','Long request','Note','Slots','Slim','Slim ask','Below','Pushed'):i.panel='Weather' if k=='Five days' else k
    for a in h.relay.items[:]:h.relay.drop(a,False)
    o.update(left='Time',center='Companion',right='Date',seconds=False)
    S=h.Signal
    if k=='Done':h.relay.push(S('done','Claude Code','Finished','The settings window now covers time, layout and motion. All 14 tests pass, and the new build is in dist.','Drift',seconds=99))
    elif k=='Ask':
        h.relay.push(S('done','Codex','Finished','Ready for you.','site',seconds=99))
        h.relay.push(S('ask','Claude Code','Run a command',project='Drift',code='npm run build && npm test -- --runInBand',seconds=99))
    elif k=='Long request':h.relay.push(S('ask','Claude Code','Create a file',project='Drift',code='src/report.py\n'+'\n'.join(f'line {n} = "some generated content that keeps going"' for n in range(20)),seconds=99))
    elif k=='Note':h.relay.push(S('note','Slack','Priya','Can you look at the invoice before lunch?',seconds=99))
    elif k in ('Slim','Slim ask','Below','Pushed'):
        h.relay.push(S('ask','Claude Code','Run a command',project='Drift',code='git push origin main',seconds=99) if k=='Slim ask' else S('done','Claude Code','Finished','The settings window now covers time, layout and motion.','Drift',seconds=99))
        o['signalFold']='Slim' if k.startswith('Slim') else 'Show, then fold';o['signalPlace']='Below' if k=='Below' else 'Beside'
        if k=='Slim ask':i.sigNew-=20
        if k=='Pushed':i.panel='Home'
    elif k=='Slots':o.update(left='Weather',center='Music bars',right='Processor')
    i.refresh()
    x,y=j%cols*cw+10,j//cols*ch
    q.setClipRect(QRectF(x-10,y,cw,ch-14))
    shot=i.grab();q.drawPixmap(x,round(y-i.off.y()*i.zoom),shot,round(i.off.x()*i.zoom+i.w/2-cw/2) if False else round((i.off.x()+i.goal[0]/2)*i.zoom-(300 if cols==1 else cw/2)),0,cw,ch+20)
q.end();sheet.save(str(out/'contact.png'))
h.settings();QTest.qWait(300);h.pref.grab().save(str(out/'settings.png'));h.pref.close()
h.cleanup()
