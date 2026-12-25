"""Tasks in the app: the list, the reminder notch and the window for a new task."""
import os,sys,json,time;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path[:0]=['app','build']
from film import Film,Clock,finish,app
from core import dt
from PySide6.QtCore import QTimer,Qt,QRect,QEvent
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QDialog
import tasks
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more) if not ok else ''),flush=True);bad.append(text) if not ok else None
f=Film(size=(1180,560),music=False,season='Off',character='None');h=f.h;i=f.i;h.job=lambda *a:None;o=h.o;R=h.reminders;now=lambda:dt.datetime.now()
day=now().date().isoformat();minute=lambda n=0:now().hour*60+now().minute+n   # Monday 14 December, 10:09.
def put(*rows):o['tasks'][:]=rows;R.cards.clear();h.relay.items.clear();h.refresh()
def pass_(minutes):Clock.at+=60*minutes;h.idle=0;R.tick()
cards=lambda:[s for s in h.relay.items if s.source=='Tasks']
def press(choice):h.relay.answer(cards()[0],choice);h.refresh();R.tick()
new=lambda text,**more:tasks.make({**(tasks.read(text,now()) or dict(text=text)),**more},now())
# The list.
old=['Water the cat',now().timestamp()+7200,False]
put(new('Buy milk'),new('Gym every monday at 7pm'),new('Send the invoice',date=day,at=minute(-65)),new('Finish the report',date=day,at=minute(45),deadline=True),old)
i.showpanel('Tasks');i.leaveAt=0;f.run(.6,False);keys=[k for _,k in i.items]
rows=[k.split(':')[-1] for k in keys if k.startswith('row:done')];of=lambda n:tasks.ident(o['tasks'][n])   # A row carries the id of its task, not its place.
check('late first, then what is due, then the rest',[tasks.find(o['tasks'],n)[0] for n in rows]==['Send the invoice','Finish the report','Water the cat','Gym','Buy milk'],rows)
check('every task can be ticked, changed, focused on and removed',all(f'row:{a}:Tasks:{n}' in keys for a in ('done','edit','focus','remove') for n in rows),keys)
check('a task from an earlier version still counts',tasks.info(old)['repeat']=='' and h.calendar_rows()[0][1]=='Send the invoice' if hasattr(h,'calendar_rows') else True)
i.activate(f'row:done:Tasks:{of(1)}');f.run(.2,False);check('ticking a repeating task moves it to next week',not o['tasks'][1][2] and dt.datetime.fromtimestamp(o['tasks'][1][1]).strftime('%d %H:%M')=='21 19:00',o['tasks'][1])
i.activate(f'row:done:Tasks:{of(1)}');check('and again takes it back',dt.datetime.fromtimestamp(o['tasks'][1][1]).strftime('%d %H:%M')=='14 19:00')
i.activate(f'row:done:Tasks:{of(0)}');f.run(.2,False);check('done ones can be cleared together','Clear done' in [k for _,k in i.items]);i.activate('Clear done');check('and only those go',[a[0] for a in o['tasks']]==['Gym','Send the invoice','Finish the report','Water the cat'],o['tasks'])
o['tasks'][:]=[new(f'Task {n}') for n in range(12)];h.refresh();f.run(.4,False);check('a long list has pages',i.pages==3,i.pages)
put();f.run(.5,False);check('an empty list says how to start','New' in [k for _,k in i.items]);i.showpanel('');f.run(.6,False)
# The reminder notch.
put(new('Finish the report',date=day,at=minute(70),deadline=True));R.tick();check('nothing shows while there is time',not cards())
pass_(11);check('an hour before the deadline a notch opens',len(cards())==1 and cards()[0].left=='59 min left',[s.left for s in cards()]);f.run(1.2,False);check('it is drawn',i.sig is cards()[0] and i.peek)
f.run(7,False);R.tick();check('it stays, folded',cards() and i.sig is cards()[0] and not i.peek and i.slimtext(i.sig)==('Finish the report',cards()[0].left),i.sig and i.slimtext(i.sig))
from art import QFontMetricsF,font
one_,two_=i.slimtext(i.sig);check('and nothing on it is cut off',i.slim()>=44+QFontMetricsF(font(12,True)).horizontalAdvance(one_)+7+QFontMetricsF(font(12,True)).horizontalAdvance(two_)+15,i.slim())
one=cards()[0];pass_(50);check('ten minutes before, it opens again and counts down',len(cards())==1 and cards()[0] is not one and ':' in cards()[0].left,[s.left for s in cards()])
was=cards()[0].left;f.run(1.5,False);R.tick();check('second by second',cards()[0].left!=was,was);f.run(.5,False)
hits=[k.split(':')[-1] for _,k in i.sighits];check('with Done, Later and Focus now',{'done','later','focus','close'}<=set(hits),hits);tip=i.tip(next(k for _,k in i.sighits if k.endswith('later')));check('and a tip on each',tip and ':' not in tip,tip)
press('later');check('Later takes it away',not cards());pass_(9);check('and brings it back',len(cards())==1)
pass_(12);check('then it is late',cards()[0].left.endswith('late') and {'done','move','tomorrow'}=={b[0] for b in cards()[0].buttons},[cards()[0].left,cards()[0].buttons])
press('tomorrow');check('Tomorrow moves it one day',(dt.datetime.fromtimestamp(o['tasks'][0][1]).date()-now().date()).days==1 and not cards());o['tasks'][0][1]=now().timestamp()-60;tasks.info(o['tasks'][0])['seen']=0;R.tick();press('done');check('Done ticks it',o['tasks'][0][2] and not cards())
put(new('Take medicine',repeat='daily',at=minute(1)));pass_(2);check('a repeating one can be skipped',('skip','Skip today') in cards()[0].buttons and cards()[0].icon=='Repeat',cards() and cards()[0].buttons);press('skip');check('until tomorrow',(dt.datetime.fromtimestamp(o['tasks'][0][1]).date()-now().date()).days==1 and tasks.info(o['tasks'][0])['streak']==0)
# Away, in a call, in full screen, or answered elsewhere.
put(new('Call Sam',date=day,at=minute(1)));Clock.at+=120;h.idle=400;R.tick();check('nobody there: it waits',not cards());h.idle=0;h.quiet=True;R.tick();check('in a call or in full screen: it waits',not cards());h.quiet=False;R.tick();check('back: it shows',len(cards())==1)
o['tasks'][0][2]=True;R.tick();check('ticked in the list: the notch goes',not cards())
put(*[new(f'Late {n}',date=day,at=minute(-30)) for n in range(9)]);[tasks.info(a).update(seen=0) for a in o['tasks']];R.tick();check('many late ones do not flood',1<=len(cards())<=3,len(cards()))
put(new('Call Sam',date=day,at=minute(1)));h.studio.inbox.clear()
for _ in range(4):pass_(11)
check('the inbox lists it once',sum('Call Sam' in b for a,b in h.studio.inbox)==1,h.studio.inbox)
put(new('Write',date=day,at=minute(30),deadline=True,lead=20));pass_(11);press('focus');check('Focus now starts the timer on it',h.timer.total==o['minutes']*60 and h.studio.focusTask=='Write');h.timer.stop()
# The window for a new task.
from task_window import TaskWindow
put();w=TaskWindow(h);w.text.setText('Water the plants every monday and friday at 9am')
check('typing sets the controls',(w.repeat.choices[w.repeat.at][0],w.days.on,w.time.value)==('weekly',[0,4],540),(w.repeat.at,w.days.on,w.time.value));check('and says what it understood',w.said.text()=='Every Monday and Friday at 09:00. Next: Friday, 18 December.',w.said.text())
w.days.toggle(2);check('picking a day changes the plan',w.plan()['days']==[0,2,4] and 'Wednesday' in w.said.text(),w.said.text());w.text.setText('Water the plants every monday at 8am');check('what you picked yourself wins over the sentence',w.plan()['days']==[0,2,4] and w.plan()['at']==480,w.plan())
w.accept();row=o['tasks'][0];check('it is saved without the words about time',row[0]=='Water the plants' and tasks.info(row)['days']==[0,2,4] and json.loads(json.dumps(row))==row,row)
w=TaskWindow(h,row);check('changing one shows its plan',(w.text.text(),w.days.on,w.time.value)==('Water the plants',[0,2,4],480));w.repeat.select(1);w.accept();check('and keeps it the same task',o['tasks'][0] is row and len(o['tasks'])==1 and tasks.info(row)['repeat']=='daily')
w=TaskWindow(h);check('nothing typed: nothing to add',not w.add.isEnabled());w.text.setText('Buy milk');check('no date needs no reminder settings',w.add.isEnabled() and w.rows['time'].isHidden() and w.rows['lead'].isHidden() and w.said.text()=='No date, no reminder.')
w.text.setText('Clean every 2 weeks');check('a repeat it does not know is said','every' in w.said.text().lower() and 'below' in w.said.text(),w.said.text())
w.text.setText('Submit tax by 31 Dec');check('a deadline is recognised',w.deadline.isChecked() and w.plan()['lead']==60 and w.said.text()=='To be finished by Thursday, 31 December at 18:00.',w.said.text());w.day.setCurrentIndex(w.day.count()-1);check('any day can be picked in a calendar',not w.month.isHidden());w.month.pick(dt.date(2027,1,8));check('and is used',w.plan()['date']=='2027-01-08',w.plan())
w.reject();check('Cancel adds nothing',len(o['tasks'])==1)
seen=[]
def look():
    for a in app.topLevelWidgets():
        if isinstance(a,TaskWindow) and a.isVisible():seen.append(bool(a.windowFlags()&Qt.WindowStaysOnTopHint));a.text.setText('Call Sam at 3pm');a.accept()
QTimer.singleShot(80,look);i.showpanel('Tasks');i.activate('New');check('New opens that window, in front',seen==[True] and o['tasks'][0][0]=='Call Sam',(seen,o['tasks'][:1]))
w=TaskWindow(h);w.text.setText('Pay 12:50 to Sam at 3pm');w.set_date('');check('No date leaves the words as they were typed',w.plan()['text']=='Pay 12:50 to Sam at 3pm' and not w.plan()['date'],w.plan());w.reject()
# Keys. The day is picked, and Enter adds the task.
def key(w,k):f.run(.05,False);a=w.focusWidget() or w;app.sendEvent(a,QKeyEvent(QEvent.KeyPress,k,Qt.NoModifier,'\r' if k==Qt.Key_Return else ''))
for how in ('click','keys'):
    n=len(o['tasks']);w=TaskWindow(h);w.show();w.text.setText('Buy a present');w.set_date('more');f.run(.05,False);there=dt.date.today()+dt.timedelta(days=1)
    if how=='click':w.month.pick(there)
    else:key(w,Qt.Key_Right);key(w,Qt.Key_Return)
    check(f'after a day by {how} the sentence has the keys',w.focusWidget() is w.text,w.focusWidget());key(w,Qt.Key_Return);check(f'and Enter adds the task, by {how}',len(o['tasks'])==n+1 and tasks.plan(o['tasks'][0])['date']==there.isoformat(),o['tasks'][0])
    if len(o['tasks'])>n:o['tasks'].pop(0)
    w.reject()
w=TaskWindow(h);w.show();w.text.setText('Buy a present');w.set_date('more');key(w,Qt.Key_Right);key(w,Qt.Key_Right);there=(dt.date.today()+dt.timedelta(days=2)).isoformat();check('an arrow key chooses, with the calendar still open',w.plan()['date']==there and not w.rows['month'].isHidden(),w.plan()['date']);w.reject()
w=TaskWindow(h);w.text.setText('Call Sam at 5:30am');w.set_date('');w.set_date((dt.date.today()+dt.timedelta(days=1)).isoformat());check('the typed time is back with a date',w.plan()['at']==330 and w.plan()['text']=='Call Sam',w.plan());w.reject()
w=TaskWindow(h);w.text.setText('Buy milk');w.set_date(dt.date.today().isoformat());check('Today is a time that is still to come',w.add.isEnabled() and tasks.make(w.plan())[1]>time.time(),(w.said.text(),w.plan()['at']));w.reject()
# It stays on a small screen, whatever is open.
class Small:
    def availableGeometry(self):return QRect(0,0,1536,816)
w=TaskWindow(h);w.screen=lambda:Small();w.show();f.run(.1,False);w.move(500,300)
def inside(what):
    for _ in range(6):app.processEvents()
    g=w.frameGeometry();check(f'on a small screen all of the window shows, {what}',g.top()>=0 and g.bottom()<816,(g.top(),g.bottom()))
w.text.setText('Gym every monday at 7am');inside('with a repeat');w.text.setText('Submit tax by 31 Dec');inside('with a deadline');w.set_date('more');check('Another day opens the calendar',not w.rows['month'].isHidden());inside('with the calendar')
w.month.pick(dt.date(2027,1,8));check('picking a day closes it again',w.rows['month'].isHidden() and w.plan()['date']=='2027-01-08' and not w.rows['time'].isHidden(),w.plan());inside('after picking a day');w.reject()
# The calendar lists what is still to come.
put(*[new(f'Late {n}',date=day,at=minute(-30-n)) for n in range(3)],new('Later today',date=day,at=minute(90)));at=now().timestamp();h.handy.meet.rows=[dict(start=at+300,end=at+2100,title='Standup',link='https://example.com/x',room='')]
i.showpanel('Calendar');i.leaveAt=0;f.run(.6,False);check('late tasks do not push a meeting out',any(k.startswith('join:') for _,k in i.items),[k for _,k in i.items][-6:]);h.handy.meet.rows=[]
# Quiet mode: no notch, but the inbox still has it.
put(new('Call Sam · office',date=day,at=minute(1)));h.studio.inbox.clear();o['quiet']=h.quiet=True
for n in range(4):h.reminders.once(o['tasks'][0],dt.datetime.now())
check('a dot in the name does not list it twice',len(h.studio.inbox)==1,h.studio.inbox);o['quiet']=h.quiet=False
put(new('Call Sam',date=day,at=minute(1)));h.studio.inbox.clear();o['quiet']=h.quiet=True;pass_(2);check('in Quiet mode it waits in the inbox, once',not cards() and sum('Call Sam' in b for _,b in h.studio.inbox)==1,h.studio.inbox)
pass_(1);check('and only once',sum('Call Sam' in b for _,b in h.studio.inbox)==1,h.studio.inbox);o['quiet']=h.quiet=False
g=new('Gym',repeat='weekly',days=[0],at=420);put(g);w=TaskWindow(h,g);w.text.setText('Gym tomorrow at 5pm');p=w.plan();soon=(dt.date.today()+dt.timedelta(days=1)).isoformat()
check('a typed date makes a repeating task a single one',(p['repeat'],p['date'],p['at'])==('',soon,1020) and p['text']=='Gym',p);w.text.setText('Gym at 5pm');p=w.plan();check('only a new time keeps the repeat',(p['repeat'],p['days'],p['at'])==('weekly',[0],1020),p);w.reject()
# What the planner needs, with the notch and the task window working on the same rows.
put(new('Buy milk'),new('Buy milk'),new('Anna',repeat='yearly',day=now().day,month=now().month,at=minute(1)));a,b,c=o['tasks'];keep=dict(mins=75,spot=[day,900],wait='2026-12-20',goal='g1');tasks.info(b).update(keep);ids=[tasks.ident(r) for r in o['tasks']];check('new tasks have an id, also with the same words',len(set(ids))==3 and not tasks.mark_ids(o['tasks']),ids)
i.showpanel('Tasks');i.leaveAt=0;f.run(.6,False);i.activate(f'row:done:Tasks:{of(1)}');x=tasks.info(b);check('a tick in the notch notes the second',b[2] and x['doneAt']==int(now().timestamp()) and not a[2],x);i.activate(f'row:done:Tasks:{of(1)}');check('and taking it back clears it',not b[2] and x['doneAt']==0,x)
w=TaskWindow(h,b);w.text.setText('Buy milk tomorrow at 5pm');w.accept();x=tasks.info(b);check('a change in the task window keeps the id, the length and the place',b[0]=='Buy milk' and tasks.ident(b)==ids[1] and {k:x[k] for k in keep}==keep and tasks.find(o['tasks'],ids[1]) is b,x)
f.run(.3,False);check('a birthday is a row like the others',tasks.line(c,now(),h.reminders.clock)=='Yearly, on 14 December' and f'row:edit:Tasks:{of(2)}' in [k for _,k in i.items]);pass_(2);check('and its notch comes on the day',len(cards())==1 and cards()[0].buttons[0]==('skip','Skip today'),cards() and cards()[0].buttons);press('done');check('then it is next year',dt.datetime.fromtimestamp(c[1]).strftime('%Y-%m-%d')=='2027-12-14' and tasks.info(c)['streak']==1,c)
w=TaskWindow(h);w.text.setText('Party every year on 14 july');check('the task window has an answer to every year','every year' in w.said.text().lower(),w.said.text());w.text.setText('Party on 14 july');check('and goes on from there',w.said.text()=='Wednesday, 14 July at 09:00.',w.said.text());w.reject()
# A settings file from an earlier version.
import tempfile;room=tempfile.TemporaryDirectory();spot=Path(room.name)/'c.json';gym=dict(repeat='weekly',days=[0],day=1,at=420,deadline=False,lead=0,nag=True,seen=5,snooze=0,streak=4,last='2026-12-07',was=None)
was=[['Call Sam',now().timestamp()+7200,False],['Milk',0,True],['Milk',0,False],['Gym',dt.datetime(2026,12,21,7).timestamp(),False,gym]];spot.write_text(json.dumps(dict(character='None',pet=False,season='Off',tasks=was)))
def again():
    g=type(h)(app,spot);g.pulse.stop();g.tray.hide();g.relay.listen(False);g.hotkey and g.hotkey.set(False);rows=g.o['tasks'];return g,rows
g,rows=again();T=now();clock=g.reminders.clock;at=clock(dt.datetime.fromtimestamp(was[0][1]));check('it loads with every task as it was',[r[:3] for r in rows]==[r[:3] for r in was] and {k:rows[3][3][k] for k in gym}==gym,rows)
check('and says the same about them',[(tasks.line(r,T,clock),tasks.left(r,T,clock)[0],tasks.ticked(r,T)) for r in rows]==[('Reminder today, '+at,at,False),('','',True),('','',False),('Every Monday  ·  4 weeks in a row','In 7 days',False)],[(tasks.line(r,T,clock),tasks.left(r,T,clock)[0],tasks.ticked(r,T)) for r in rows])
check('every task has an id of its own after the start',len({tasks.ident(r) for r in rows})==len(rows) and not tasks.mark_ids(rows));ids=[tasks.ident(r) for r in rows];g.save();g.cleanup();g,rows=again();check('and has it after the next start',[tasks.ident(r) for r in rows]==ids and not tasks.mark_ids(rows) and [r[:3] for r in rows]==[r[:3] for r in was],rows);g.cleanup()
# The planner changes a task, at three in the afternoon of the next day.
P=h.planner;o=h.o;put();there=(now()+dt.timedelta(days=1)).replace(hour=15,minute=0,second=0,microsecond=0);Clock.at+=(there-now()).total_seconds();day=there.date().isoformat();do=lambda k,**m:P.act(k,m);due=lambda r:dt.datetime.fromtimestamp(r[1]).strftime('%Y-%m-%d %H:%M');row=lambda id:tasks.find(o['tasks'],id)
a=do('task.add',text='Buy milk')['id'];r=do('task.edit',id=a,plan=dict(date=day));check('for today without a time it is still to come',r['say']=='Today at 16:00.' and due(row(a))==day+' 16:00',(r['say'],due(row(a))))
r=do('task.edit',id=a,plan=dict(at=1000));r=do('task.edit',id=a,plan=dict(date='',at=None));r=do('task.edit',id=a,plan=dict(date=day,deadline=True));check('and a deadline is at the end of the day',r['say']=='To be finished today by 18:00.',r['say'])
r=do('task.edit',id=a,plan=dict(date=(there+dt.timedelta(days=1)).date().isoformat(),at=None,deadline=False));check('tomorrow it is in the morning',r['say']=='Tomorrow at 09:00.',r['say']);r=do('task.edit',id=a,plan=dict(date=day,at=600));check('a time that was given stays as it is',due(row(a))==day+' 10:00',due(row(a)));r=do('task.edit',id=a,plan=dict(at=None,date='',repeat='daily'));check('and a repeat keeps its own',tasks.info(row(a))['at']==540,row(a))
# A long task from an earlier version, which had no limit.
long='Return the parcel to the shop in the main road, '+'second floor, behind the lift, '*6+'receipt 40517 \U0001f4e6, call 98400 12345';check('it is long',len(long)>220);old=[long,0,False];tasks.ident(old);put(old);id=tasks.ident(old)
do('task.edit',id=id,plan=dict(date='2026-12-30',at=600));check('a new day leaves a long text whole',row(id)[0]==long,row(id)[0][-40:]);card=next(a for a in P.topics(('tasks',))['tasks'] if a['id']==id);check('the page gets all of it, to change a word in it',card['text']==long,card['text'][-40:])
do('task.edit',id=id,plan=dict(text=long.replace('main road','side road')));check('and a changed word loses nothing',row(id)[0]==long.replace('main road','side road'),row(id)[0][-40:]);do('task.edit',id=id,plan=dict(text=long+' and more'));check('but it does not grow',len(row(id)[0])<=len(long),len(row(id)[0]));do('task.edit',id=id,plan=dict(text='Short'));do('task.edit',id=id,plan=dict(text='x'*300));check('a short one has the usual limit',len(row(id)[0])==200)
row(id)[0]=long;w=TaskWindow(h,row(id));w.set_date((there+dt.timedelta(days=2)).date().isoformat());w.accept();check('the task window leaves it whole too',row(id)[0]==long and due(row(id))[:10]==(there+dt.timedelta(days=2)).date().isoformat(),(row(id)[0][-40:],due(row(id))));row(id)[0]='Two  spaces\nand a line';w=TaskWindow(h,row(id));w.set(lead=30);w.accept();check('words nobody touched stay letter by letter',row(id)[0]=='Two  spaces\nand a line',row(id)[0])
# Both windows are open on the same task.
put(new('Dentist',date='2026-12-16',at=900));id=of(0);w=TaskWindow(h,row(id));do('task.edit',id=id,plan=dict(text='Dentist, Dr Kumar',date='2026-12-18',at=600));w.set(lead=30);w.accept();check('what the planner changed meanwhile stays, what was chosen here is added',(row(id)[0],due(row(id)),tasks.info(row(id))['lead'])==('Dentist, Dr Kumar','2026-12-18 10:00',30),row(id))
w=TaskWindow(h,row(id));do('task.edit',id=id,plan=dict(lead=60,at=660));w.text.setText('Dentist tomorrow at 5pm');w.accept();check('and what is chosen here counts',(row(id)[0],due(row(id)),tasks.info(row(id))['lead'])==('Dentist',(there+dt.timedelta(days=1)).strftime('%Y-%m-%d 17:00'),60),row(id))
w=TaskWindow(h,row(id));do('task.edit',id=id,plan=dict(repeat='daily',at=420));w.set_date('2026-12-28');w.accept();check('a day chosen here is that day, also when it became a repeat there',due(row(id))[:10]=='2026-12-28' and not tasks.info(row(id))['repeat'],row(id));do('task.edit',id=id,plan=dict(repeat='',date=(there+dt.timedelta(days=1)).date().isoformat(),at=1020))
w=TaskWindow(h,row(id));w.set_repeat('weekly');w.accept();check('a repeat chosen here is taken as a whole',tasks.info(row(id))['repeat']=='weekly' and tasks.info(row(id))['days']==[there.weekday()] and tasks.info(row(id))['at']==1020,row(id));w=TaskWindow(h,row(id));w.set_repeat('');w.accept();check('and to do it once needs no day',row(id)[1]==0 or not tasks.info(row(id))['repeat'],row(id))
print(f'{len(bad)} failed' if bad else 'Tasks work',flush=True);finish(bool(bad))
