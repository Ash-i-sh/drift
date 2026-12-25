"""Tasks: reading a sentence, repeats and deadlines, and when a reminder shows."""
import os,sys,subprocess,unittest,calendar,copy,json,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import dt
import tasks
NOW=dt.datetime(2026,12,23,17,30)   # A Wednesday.
at=lambda *a:dt.datetime(*a).timestamp()
clock=lambda d:d.strftime('%H:%M')
show=lambda t:dt.datetime.fromtimestamp(t).strftime('%a %d %b %Y %H:%M') if t else ''
def new(text,now=NOW,**more):
    plan=tasks.read(text,now) or dict(text=text);plan.update(more);return tasks.make(plan,now)
class Reading(unittest.TestCase):
    def test_sentences(self):
        for text,want in {
            'Call Sam at 3pm':('Call Sam','','Thu 24 Dec 2026 15:00',False),
            'Meet Ana at 5':('Meet Ana','','Thu 24 Dec 2026 17:00',False),
            'Call mum in 20 minutes':('Call mum','','Wed 23 Dec 2026 17:50',False),
            'Team call tomorrow at 10am':('Team call','','Thu 24 Dec 2026 10:00',False),
            'Dentist next monday at 11:00':('Dentist','','Mon 28 Dec 2026 11:00',False),
            'Gym monday 7am':('Gym','','Mon 28 Dec 2026 07:00',False),
            'Party on 5 jan':('Party','','Tue 05 Jan 2027 09:00',False),
            'Tomorrow call the bank':('Call the bank','','Thu 24 Dec 2026 09:00',False),
            'Send report by friday':('Send report','','Fri 25 Dec 2026 18:00',True),
            'Submit tax by 31 Dec':('Submit tax','','Thu 31 Dec 2026 18:00',True),
            'Finish the report by 6:15pm':('Finish the report','','Wed 23 Dec 2026 18:15',True),
            'Report due friday 5pm':('Report','','Fri 25 Dec 2026 17:00',True),
            'Gym every monday at 7am':('Gym','weekly','Mon 28 Dec 2026 07:00',False),
            'Water the plants every monday and friday at 9am':('Water the plants','weekly','Fri 25 Dec 2026 09:00',False),
            'Stretch every mon, wed and fri 18:00':('Stretch','weekly','Wed 23 Dec 2026 18:00',False),
            'Bins every weekend':('Bins','weekly','Sat 26 Dec 2026 09:00',False),
            'Every friday send the invoice at 4pm':('Send the invoice','weekly','Fri 25 Dec 2026 16:00',False),
            'Take medicine daily at 9pm':('Take medicine','daily','Wed 23 Dec 2026 21:00',False),
            'Take medicine at 9pm every day':('Take medicine','daily','Wed 23 Dec 2026 21:00',False),
            'Walk every morning':('Walk','daily','Thu 24 Dec 2026 09:00',False),
            'Standup every weekday at 9:30':('Standup','weekdays','Thu 24 Dec 2026 09:30',False),
            'Pay rent every month on the 1st':('Pay rent','monthly','Fri 01 Jan 2027 09:00',False),
            'Pay the rent on the 1st of every month':('Pay the rent','monthly','Fri 01 Jan 2027 09:00',False),
            'Take medicine every night at 10':('Take medicine','daily','Wed 23 Dec 2026 22:00',False),
            'Call mum tonight at 9':('Call mum','','Wed 23 Dec 2026 21:00',False),
            'Dinner tomorrow evening at 8':('Dinner','','Thu 24 Dec 2026 20:00',False),
            'Run every morning at 5':('Run','daily','Thu 24 Dec 2026 05:00',False),
            'Flight tomorrow morning at 6':('Flight','','Thu 24 Dec 2026 06:00',False),
            'Lunch tomorrow afternoon at 12:30':('Lunch','','Thu 24 Dec 2026 12:30',False),
            'Party friday evening at 8':('Party','','Fri 25 Dec 2026 20:00',False),
            'Call Sam at 8 in the evening':('Call Sam','','Wed 23 Dec 2026 20:00',False),
            'Fireworks tonight at 12':('Fireworks','','Thu 24 Dec 2026 00:00',False),
            'Taxi tonight at 1:30':('Taxi','','Thu 24 Dec 2026 01:30',False),
            'Shower tonight at 20:15':('Shower','','Wed 23 Dec 2026 20:15',False),
            'Take medicine every night at 9am':('Take medicine','daily','Thu 24 Dec 2026 09:00',False),
            'Meet Ana at 12.50':('Meet Ana','','Thu 24 Dec 2026 12:50',False),
            'Flight at 6 tomorrow morning':('Flight','','Thu 24 Dec 2026 06:00',False),
            'Take pills at 10pm every night':('Take pills','daily','Wed 23 Dec 2026 22:00',False),
            'Run at 6:30 every morning':('Run','daily','Thu 24 Dec 2026 06:30',False),
            'Dinner at 8 tomorrow evening':('Dinner','','Thu 24 Dec 2026 20:00',False),
            'Every night at 10 take medicine':('Take medicine','daily','Wed 23 Dec 2026 22:00',False),
            'Taxi tonight at 1am':('Taxi','','Thu 24 Dec 2026 01:00',False),
            'Fireworks tonight at 12am':('Fireworks','','Thu 24 Dec 2026 00:00',False),
            'Fireworks tonight at 00:30':('Fireworks','','Thu 24 Dec 2026 00:30',False),
            'Party friday night at 1am':('Party','','Sat 26 Dec 2026 01:00',False),
            'Gym every monday evening at 8':('Gym','weekly','Mon 28 Dec 2026 20:00',False),
            'Poker every friday night at 10':('Poker','weekly','Fri 25 Dec 2026 22:00',False),
            'Closing shift every friday night at 1':('Closing shift','weekly','Sat 26 Dec 2026 01:00',False),
            'Swim every saturday morning at 10':('Swim','weekly','Sat 26 Dec 2026 10:00',False),
            'Meet Ana 5.45pm':('Meet Ana','','Wed 23 Dec 2026 17:45',False),
            'Send the timesheet every friday by 5pm':('Send the timesheet','weekly','Fri 25 Dec 2026 17:00',True),
        }.items():
            with self.subTest(text):
                row=new(text);x=tasks.info(row);self.assertEqual((row[0],x['repeat'],show(row[1]),x['deadline']),want)
    def test_plain_words_stay_as_they_are(self):
        for text in ('Buy milk','Buy 3 apples','Read 1984','Watch Black Friday','Monday','Call May','Meeting from 3 to 4pm','Medicine at 9am and 9pm','Plan every other monday at 7am','Clean every 2 weeks','Pay 31 Feb','Order part 12:75','Pay Sam 12.50','Update to version 2.30'):
            with self.subTest(text):self.assertIsNone(tasks.read(text,NOW))
    def test_a_day_beside_a_time_is_not_lost(self):
        for text,want in {
            'Call Sam in 3 days at 5pm':('Call Sam','','Sat 26 Dec 2026 17:00',False),
            'Call Sam at 5pm in 3 days':('Call Sam','','Sat 26 Dec 2026 17:00',False),
            'Renew the pass in 2 weeks at 9:30':('Renew the pass','','Wed 06 Jan 2027 09:30',False),
            'Monthly report on 5 january':('Report','monthly','Tue 05 Jan 2027 09:00',False),
            'Monthly report by 31 january at 6pm':('Report','monthly','Thu 31 Dec 2026 18:00',True),
            'Monthly review tomorrow':('Review','monthly','Thu 24 Dec 2026 09:00',False),
            'Monthly report in 2 weeks at 6pm':('Report','monthly','Wed 06 Jan 2027 18:00',False),
            'Monthly report by friday':('Report','monthly','Sat 23 Jan 2027 09:00',True),
            'Pay rent on 5 january every month on the 1st':('Pay rent','monthly','Fri 01 Jan 2027 09:00',False),
            'Weekly report on friday':('Report','weekly','Fri 25 Dec 2026 09:00',False),
            'Weekly report by monday 10am':('Report','weekly','Mon 28 Dec 2026 10:00',True),
            'Party on 29 feb at 6pm':('Party','','Tue 29 Feb 2028 18:00',False),
        }.items():
            with self.subTest(text):row=new(text);x=tasks.info(row);self.assertEqual((row[0],x['repeat'],show(row[1]),x['deadline']),want)
        self.assertEqual(tasks.info(new('Monthly report on 5 january'))['day'],5);self.assertEqual(tasks.info(new('Monthly report by 31 january at 6pm'))['day'],31);self.assertEqual(tasks.info(new('Weekly report on friday'))['days'],[4])
        self.assertEqual((tasks.info(new('Gym weekly at 7pm'))['days'],tasks.info(new('Backup monthly at 7pm'))['day']),([2],23),'without a date it is the day it is')
        self.assertEqual(show(new('Party 29 feb at 6pm',dt.datetime(2027,12,24,15))[1]),'Tue 29 Feb 2028 18:00')
    def test_a_day_that_does_not_exist_gives_no_time_at_all(self):
        for text in ('Exam on 31 june at 9','Exam at 9 on 31 june','31 june exam at 9','Party 29 feb 2027 at 6pm','Backup monthly on the 35th at 9'):
            with self.subTest(text):self.assertIsNone(tasks.read(text,NOW));self.assertIsNone(tasks.read(text,NOW,years=True))
        for text,left in (('Pay Sam 12.50 tomorrow','Pay Sam 12.50'),('Check the 31 june photos tomorrow at 9','Check the 31 june photos'),('Call May 5 times at 5pm','Call May 5 times')):
            with self.subTest(text):self.assertEqual(tasks.read(text,NOW)['text'],left)
    def test_late_in_the_evening_there_is_still_a_time_left(self):
        for text,now,want in (('Call mum tonight',dt.datetime(2026,12,23,20,30),'21:00'),('Call mum tonight',dt.datetime(2026,12,23,23,45),'23:59'),('Call mum today',dt.datetime(2026,12,23,23,40),'23:59'),('Call mum tonight',NOW,'20:00'),('Call mum today',NOW,'18:00')):
            with self.subTest(text+now.strftime(' %H:%M')):
                row=new(text,now);self.assertGreater(row[1],now.timestamp());self.assertEqual(show(row[1]),'Wed 23 Dec 2026 '+want)
    def test_shortly_after_midnight_tonight_is_still_tonight(self):
        now=dt.datetime(2026,12,23,0,20)
        for text,want in (('Taxi tonight at 1:30','01:30'),('Taxi tonight at 2am','02:00'),('Call mum tonight at 9','21:00')):
            with self.subTest(text):self.assertEqual(show(new(text,now)[1]),'Wed 23 Dec 2026 '+want)
    def test_a_repeat_it_cannot_read_is_said(self):
        self.assertTrue(tasks.puzzled('Plan every other monday at 7am'));self.assertTrue(tasks.puzzled('Clean every 2 weeks'))
        self.assertFalse(tasks.puzzled('Gym every monday'));self.assertFalse(tasks.puzzled('Every good boy does fine book'))
    def test_said_back_in_words(self):
        for text,want in {'Water the plants every monday and friday at 9am':'Every Monday and Friday at 09:00. Next: Friday, 25 December.','Take medicine daily at 9pm':'Every day at 21:00. Next: today.',
            'Pay rent every month on the 1st':'Every month on the 1st at 09:00. Next: Friday, 1 January.','Send report by friday':'To be finished by Friday, 25 December at 18:00.','Call Sam at 3pm':'Tomorrow at 15:00.',
            'Stretch every mon, wed and fri 18:00':'Every Monday, Wednesday and Friday at 18:00. Next: today.','Standup every weekday at 9:30':'Every weekday at 09:30. Next: tomorrow.'}.items():
            with self.subTest(text):self.assertEqual(tasks.say(new(text),NOW,clock),want)
        self.assertEqual(tasks.say(new('Buy milk'),NOW,clock),'No date, no reminder.')
class Rows(unittest.TestCase):
    def test_old_tasks_keep_working(self):
        for old in (['Call Sam',at(2026,12,24,15),False],['Milk',0,True]):
            row=list(old);x=tasks.info(row);self.assertEqual(row[:3],old);self.assertEqual((x['repeat'],x['nag'],x['lead']),('',True,0))
        for broken in (['A',0,False,None],['A',0,False,{'repeat':'often','days':'x','streak':None,'at':99999}]):
            x=tasks.info(broken);self.assertEqual((x['repeat'],x['days'],x['streak'],x['at']),('',[],0,None))
    def test_done_counts_for_one_day_of_a_repeat(self):
        row=new('Take medicine daily at 9pm');tasks.done(row,NOW)
        self.assertEqual((row[2],show(row[1]),tasks.info(row)['streak'],tasks.ticked(row,NOW)),(False,'Thu 24 Dec 2026 21:00',1,True))
        tasks.done(row,NOW);self.assertEqual((show(row[1]),tasks.info(row)['streak'],tasks.ticked(row,NOW)),('Wed 23 Dec 2026 21:00',0,False))
        tasks.done(row,NOW);late=dt.datetime(2026,12,24,21,30);self.assertFalse(tasks.ticked(row,late));tasks.done(row,late)
        self.assertEqual((show(row[1]),tasks.info(row)['streak']),('Fri 25 Dec 2026 21:00',2))
    def test_done_after_midnight_counts_for_the_evening_before(self):
        row=new('Take medicine daily at 10pm');night=dt.datetime(2026,12,24,0,20);tasks.done(row,night)
        self.assertEqual((show(row[1]),tasks.info(row)['streak'],tasks.ticked(row,night),tasks.tally([row],night)),('Thu 24 Dec 2026 22:00',1,True,(1,1)))
        tasks.done(row,night);self.assertEqual((show(row[1]),tasks.info(row)['streak'],tasks.ticked(row,night)),('Wed 23 Dec 2026 22:00',0,False),'a second press takes it back, as in the evening');tasks.done(row,night)
        day=dt.datetime(2026,12,24,8);self.assertEqual((tasks.ticked(row,day),tasks.tally([row],day)),(False,(0,1)),'in the morning the new day is still to do')
        late=dt.datetime(2026,12,24,22,12);self.assertTrue(tasks.wants(row,late));tasks.done(row,late)
        self.assertEqual((show(row[1]),tasks.info(row)['streak'],tasks.ticked(row,late),tasks.tally([row],late)),('Fri 25 Dec 2026 22:00',2,True,(1,1)))
    def test_the_evening_lasts_until_the_night_is_over(self):
        for said,night in (('Take medicine daily at 9pm',(0,20)),('Feed the cat daily at 6pm',(0,20)),('Lock the door daily at 11pm',(2,30))):
            with self.subTest(said):
                row=new(said);due=dt.datetime.fromtimestamp(row[1]);now=dt.datetime(2026,12,24,*night);self.assertFalse(tasks.roll(row,now));tasks.done(row,now)
                self.assertEqual((show(row[1]),tasks.info(row)['streak']),(show(tasks.stamp(due+dt.timedelta(days=1))),1));day=dt.datetime(2026,12,24,8);tasks.roll(row,day);self.assertFalse(tasks.ticked(row,day),'the new day is still to do')
        early=new('Bake bread daily at 4am');self.assertTrue(tasks.roll(early,dt.datetime(2026,12,25,4,1)),'an early one comes on time')
    def test_a_missed_day_does_not_pile_up(self):
        row=new('Take medicine daily at 9pm');tasks.info(row)['streak']=5
        self.assertFalse(tasks.roll(row,dt.datetime(2026,12,23,23,50)));self.assertTrue(tasks.roll(row,dt.datetime(2026,12,28,8)))
        self.assertEqual((show(row[1]),tasks.info(row)['streak']),('Mon 28 Dec 2026 21:00',0))
        rent=new('Pay rent every month on the 1st');self.assertFalse(tasks.roll(rent,dt.datetime(2027,1,9)));self.assertEqual(show(rent[1]),'Fri 01 Jan 2027 09:00')
        night=new('Lock the door daily at 11:30pm');self.assertFalse(tasks.roll(night,dt.datetime(2026,12,24,0,20)))
    def test_short_months(self):
        row=new('Backup',repeat='monthly',day=31,at=600);tasks.done(row,dt.datetime(2026,12,31,11));tasks.done(row,dt.datetime(2027,1,31,11));self.assertEqual(show(row[1]),'Sun 28 Feb 2027 10:00')
        tasks.done(row,dt.datetime(2027,2,28,11));self.assertEqual(show(row[1]),'Wed 31 Mar 2027 10:00')
    def test_changing_it_later(self):
        row=new('Gym every monday at 7am');same=row;tasks.info(row)['streak']=4;tasks.change(row,dict(tasks.plan(row),text='Gym with Ana'),NOW)
        self.assertIs(row,same);self.assertEqual((row[0],tasks.info(row)['streak'],show(row[1])),('Gym with Ana',4,'Mon 28 Dec 2026 07:00'))
        tasks.change(row,dict(tasks.plan(row),days=[1]),NOW);self.assertEqual((show(row[1]),tasks.info(row)['streak']),('Tue 29 Dec 2026 07:00',0))
        once=new('Call Sam at 3pm');tasks.move(once,at(2026,12,25,8),NOW);tasks.change(once,dict(tasks.plan(once),text='Call Sam back'),NOW);self.assertEqual(show(once[1]),'Fri 25 Dec 2026 08:00')
    def test_order_and_count(self):
        rows=[new('Buy milk'),new('Party on 5 jan'),['Old',0,True],new('Take medicine daily at 9pm'),new('Send the invoice',date='2026-12-23',at=990),new('Finish the report by 6:15pm')]
        self.assertEqual([rows[n][0] for n in tasks.order(rows,NOW)],['Send the invoice','Finish the report','Take medicine','Party','Buy milk','Old'])
        tasks.done(rows[3],NOW);self.assertEqual(tasks.tally(rows,NOW),(1,3));self.assertEqual(tasks.order(rows,NOW)[-2:],[3,2])
    def test_labels(self):
        for text,more,want in (('Send the invoice',dict(date='2026-12-23',at=990),('1 h late','late','Was due at 16:30')),('Finish the report by 6:15pm',{},('45 min left','soon','Deadline today, 18:15')),
            ('Call Sam at 6pm',{},('In 30 min','soon','Reminder today, 18:00')),('Take medicine daily at 9pm',{},('21:00','today','Every day')),('Pay rent every month on the 1st',{},('In 9 days','far','Monthly, on the 1st')),
            ('Stretch every mon, wed and fri 19:00',{},('19:00','today','Mon, Wed and Fri')),('Send report by friday',{},('Friday','far','Deadline Friday, 18:00')),('Call Sam at 3pm',{},('Tomorrow','far','Reminder tomorrow, 15:00')),('Buy milk',{},('','',''))):
            with self.subTest(text):row=new(text,**more);self.assertEqual((*tasks.left(row,NOW,clock),tasks.line(row,NOW,clock)),want)
        for text,want in (('Gym every monday at 7am',('Now','soon','Every Monday')),('Finish the report by 28 december 7am',('Now','soon','Deadline today, 07:00')),('Call Sam on 28 december at 7am',('Now','soon','Reminder today, 07:00'))):
            with self.subTest('due now: '+text):row=new(text);now=dt.datetime(2026,12,28,7,0,20);self.assertEqual((*tasks.left(row,now,clock),tasks.line(row,now,clock)),want);self.assertEqual(tasks.left(row,now+dt.timedelta(seconds=45),clock),('1 min late','late'))
        row=new('Take medicine daily at 9pm');tasks.info(row)['streak']=12;self.assertEqual(tasks.line(row,NOW,clock),'Every day  ·  12 days in a row')
class Reminding(unittest.TestCase):
    def times(self,row,start,hours,answer=None):
        """When it speaks up, minute by minute, if nobody answers."""
        out=[];now=start
        for _ in range(int(hours*60)):
            now+=dt.timedelta(minutes=1);tasks.roll(row,now)
            if tasks.wants(row,now):out.append(now.strftime('%a %H:%M'));tasks.shown(row,now);answer and answer(row,now)
        return out
    def test_a_plain_reminder(self):
        self.assertEqual(self.times(new('Call Sam at 6pm'),NOW,3),['Wed 18:00','Wed 18:10','Wed 18:30','Wed 19:00','Wed 20:00'])
        self.assertEqual(self.times(new('Call Sam at 6pm',nag=False),NOW,30),['Wed 18:00'])
    def test_a_deadline_is_announced(self):
        self.assertEqual(self.times(new('Send report by friday'),NOW,49.6),['Thu 09:00','Fri 09:00','Fri 17:00','Fri 17:50','Fri 18:00','Fri 18:10','Fri 18:30','Fri 19:00'])
        self.assertEqual(self.times(new('Finish the report by 6:15pm'),NOW,.8),['Wed 18:05','Wed 18:15'])
    def test_ahead_of_time(self):
        self.assertEqual(self.times(new('Gym',repeat='daily',at=19*60,lead=30),NOW,1.6),['Wed 18:30','Wed 19:00'])
    def test_late_ones_come_back_each_morning(self):
        self.assertEqual(self.times(new('Send the invoice',date='2026-12-23',at=18*60),NOW,30)[-2:],['Wed 22:00','Thu 09:00'])
    def test_answers(self):
        row=new('Call Sam at 6pm');self.assertEqual(self.times(row,NOW,1,lambda r,n:tasks.later(r,n) if n.minute==0 else tasks.done(r,n)),['Wed 18:00','Wed 18:10']);self.assertTrue(row[2])
        row=new('Take medicine daily at 6pm');self.assertEqual(self.times(row,NOW,49,lambda r,n:tasks.done(r,n)),['Wed 18:00','Thu 18:00','Fri 18:00'])
        row=new('Take medicine daily at 6pm');tasks.info(row)['streak']=3;tasks.skip(row,NOW);self.assertEqual((show(row[1]),tasks.info(row)['streak']),('Thu 24 Dec 2026 18:00',3))
    def test_a_sleeping_computer(self):
        row=new('Call Sam at 6pm');back=dt.datetime(2026,12,24,8,15);self.assertTrue(tasks.wants(row,back));tasks.shown(row,back);self.assertFalse(tasks.wants(row,back+dt.timedelta(minutes=5)))
    def test_the_first_one_waits_for_its_time(self):
        self.assertFalse(tasks.wants(new('Finish the report by 6:15pm'),NOW));self.assertFalse(tasks.wants(new('Buy milk'),NOW))
    def test_a_better_time(self):
        self.assertEqual(show(tasks.better(NOW)),'Wed 23 Dec 2026 18:00');self.assertEqual(show(tasks.better(dt.datetime(2026,12,23,17,31))),'Wed 23 Dec 2026 18:30')
class Planner(unittest.TestCase):
    """What the planner needs of a task: an id that stays, a length, a place in the day, a rest, and birthdays."""
    def test_old_rows_stay_as_they_are(self):
        old=[['Call Sam',at(2026,12,24,15),False],['Milk',0,True],['Gym',at(2026,12,28,7),False,dict(repeat='weekly',days=[0],day=1,at=420,deadline=False,lead=0,nag=True,seen=5,snooze=0,streak=4,last='2026-12-21',was=[at(2026,12,21,7),3,'2026-12-14'])],
            ['Tax',at(2026,12,31,18),False,dict(repeat='',days=[],day=1,at=None,deadline=True,lead=60,nag=False,seen=9,snooze=7,streak=0,last='',was=None,area='home')]]
        rows=copy.deepcopy(old);[tasks.info(a) for a in rows]
        for a,b in zip(old,rows):
            with self.subTest(a[0]):self.assertEqual(b[:3],a[:3]);self.assertEqual({k:b[3][k] for k in (a[3] if len(a)>3 else {})},a[3] if len(a)>3 else {})
        x=tasks.info(rows[0]);self.assertEqual((x['id'],x['mins'],x['spot'],x['wait'],x['goal'],x['doneAt'],x['month']),('',30,None,'','',0,1))
        self.assertEqual(json.loads(json.dumps(rows)),rows);self.assertEqual([tasks.line(a,NOW,clock) for a in rows],[tasks.line(a,NOW,clock) for a in old])
    def test_nonsense_is_repaired(self):
        good=dict(id='4f0c2a91be',mins=45,spot=['2026-12-23',600],wait='2026-12-24',goal='g1',doneAt=1798000000,month=7)
        for k,v,want in (('id',7,''),('id','a:b',''),('id','../x',''),('id','x'*99,''),('id','91ab','91ab'),('mins','x',30),('mins',1,5),('mins',9999,480),('mins',44.6,45),('mins',float('nan'),5),('mins',float('inf'),480),('mins',True,5),('mins',None,30),
            ('spot',['2026-02-30',600],None),('spot',['2026-12-23',1440],None),('spot',['2026-12-23',-1],None),('spot',['2026-12-23',True],None),('spot',['2026-12-23'],None),('spot','x',None),('spot',[None,3],None),('spot',{'date':'2026-12-23','at':5},None),('spot',('2026-12-23',600),['2026-12-23',600]),
            ('wait','soon',''),('wait','20261224',''),('wait',5,''),('wait',None,''),('goal',3,''),('doneAt','x',0),('doneAt',-5,0),('doneAt',float('nan'),0),('month',0,1),('month',13,1),('month','x',1),('month',float('nan'),1),('day',float('nan'),1)):
            with self.subTest(f'{k}={v!r}'):x=tasks.info(['A',0,False,{**good,k:v}]);self.assertEqual(x[k],want);self.assertEqual({a:x[a] for a in good if a!=k},{a:b for a,b in good.items() if a!=k})
    def test_ids(self):
        rows=[['Buy milk',0,False],['Buy milk',0,False],['Call',0,True]];self.assertTrue(tasks.mark_ids(rows));a,b,c=[tasks.info(r)['id'] for r in rows]
        self.assertEqual(len({a,b,c}),3);self.assertRegex(a,r'^[0-9a-f]{10}$');self.assertFalse(tasks.mark_ids(rows),'a second time changes nothing');self.assertEqual([tasks.ident(r) for r in rows],[a,b,c])
        self.assertIs(tasks.find(rows,b),rows[1],'two with the same words are still two');self.assertIsNone(tasks.find(rows,'gone'));self.assertIsNone(tasks.find(rows,''));self.assertIsNone(tasks.find([['New',0,False]],''))
        twin=copy.deepcopy(rows[0]);rows.append(twin);self.assertTrue(tasks.mark_ids(rows));self.assertEqual(tasks.ident(rows[0]),a,'the first keeps it');self.assertNotIn(tasks.ident(twin),(a,b,c))
        fresh=new('Call Sam at 3pm');self.assertRegex(tasks.info(fresh)['id'],r'^[0-9a-f]{10}$','a new task has one from the start')
    def test_many_tasks_are_not_looked_over_again_and_again(self):
        """Done ones stay in the list for years. What was looked over once is known, however many there are."""
        old,tasks.sure=tasks.sure,{}
        try:
            for many in (3000,6000):
                rows=[[f'Task {n}',0,True] for n in range(many)];tasks.mark_ids(rows)
                known=lambda:sum(id(r[3]) in tasks.sure for r in rows);self.assertEqual(known(),many);[tasks.info(r) for r in rows];self.assertEqual(known(),many)
            for _ in range(20):tasks.mark_ids(rows:=[[f'Task {n}',0,True] for n in range(1000)])
            self.assertLess(len(tasks.sure),16000,'and those of rows that are gone do not stay for ever')
            row=['Done',0,True,None];self.assertFalse(tasks.roll(row,NOW));self.assertFalse(tasks.wants(row,NOW));self.assertIsNone(row[3],'what is done costs nothing every second')
        finally:tasks.sure=old
    def test_an_id_stays_after_fifty_changes(self):
        row=new('Gym every monday at 7am');key=tasks.ident(row);tasks.info(row).update(mins=75,spot=['2026-12-23',600]);pick=random.Random(4);now=NOW
        for n in range(50):
            now+=dt.timedelta(hours=pick.randrange(1,30));tasks.roll(row,now)
            pick.choice([lambda:tasks.change(row,dict(tasks.plan(row),text=f'Gym {n}'),now),lambda:tasks.change(row,tasks.read(f'Gym {n} tomorrow at 5pm',now),now),lambda:tasks.change(row,tasks.read(f'Gym {n} every friday at 8am',now),now),
                lambda:tasks.change(row,dict(text='Party',repeat='yearly',day=29,month=2),now),lambda:tasks.done(row,now),lambda:tasks.skip(row,now),lambda:tasks.move(row,tasks.better(now),now),lambda:tasks.later(row,now)])()
            row=json.loads(json.dumps(row));self.assertFalse(tasks.mark_ids([row]));self.assertEqual((tasks.ident(row),tasks.length(row),tasks.info(row)['spot']),(key,75,['2026-12-23',600]),n)
    def test_when_it_was_done(self):
        row=new('Call Sam at 6pm');tasks.done(row,NOW);self.assertEqual(tasks.info(row)['doneAt'],NOW.timestamp());tasks.done(row,NOW);self.assertEqual((row[2],tasks.info(row)['doneAt']),(False,0))
        row=new('Take medicine daily at 9pm');tasks.done(row,NOW);self.assertEqual(tasks.info(row)['doneAt'],NOW.timestamp());tasks.done(row,NOW);self.assertEqual(tasks.info(row)['doneAt'],0)
        late=dt.datetime(2026,12,24,20);tasks.done(row,NOW);tasks.done(row,late);self.assertEqual(tasks.info(row)['doneAt'],late.timestamp())
    def test_a_new_date_makes_it_open_again(self):
        for text,to in (('Call Sam at 6pm','Call Sam tomorrow at 3pm'),('Buy milk','Buy milk tomorrow'),('Take medicine daily at 9pm','Take medicine daily at 8pm')):
            with self.subTest(text):
                row=new(text);tasks.done(row,NOW);self.assertTrue(tasks.ticked(row,NOW));tasks.change(row,tasks.read(to,NOW),NOW);self.assertFalse(tasks.ticked(row,NOW));self.assertEqual(tasks.info(row)['doneAt'],0)
                due=row[1];tasks.done(row,NOW);self.assertTrue(tasks.ticked(row,NOW));tasks.done(row,NOW);self.assertEqual((tasks.ticked(row,NOW),row[1]),(False,due),'and one press each way is enough')
        row=new('Call Sam at 6pm');tasks.done(row,NOW);tasks.change(row,dict(tasks.plan(row),text='Call Sam back'),NOW);self.assertTrue(tasks.ticked(row,NOW),'new words alone do not')
    def test_another_time_zone(self):
        """Made in India, opened in New York: what repeats keeps its day and its hour. The clocks of Windows only look at TZ when a program begins, so each land is a program of its own."""
        HEAD="import sys,json;sys.path.insert(0,sys.argv[1]);import tasks,year;from core import dt;show=lambda t:dt.datetime.fromtimestamp(t).strftime('%a %d %b %H:%M');"
        def there(zone,code,given=''):
            r=subprocess.run([sys.executable,'-c',HEAD+code,str(Path(tasks.__file__).parent)],input=given,env={**os.environ,'TZ':zone},capture_output=True,text=True,timeout=60);self.assertEqual(r.returncode,0,r.stderr[-900:]);return json.loads(r.stdout)
        made=there('IST-5:30',"""
now=dt.datetime(2026,12,24,15);new=lambda s:tasks.make(tasks.read(s,now,years=True),now);rows=[new(s) for s in ('Water plants every sunday at 8am','Pay rent every month on the 5th',"Asha's birthday every year on 3 january",'Close up daily at 00:15','Gym daily at 7am','Pay card by 3 january')]
tasks.done(rows[4],now);o=dict(tasks=rows);tasks.zoned(o);print(json.dumps(o))""")
        out=there('EST5EDT',"""
o=json.load(sys.stdin);far=o['tasks'][5][1];b=year.birthdays(o['tasks'])[0]['date'];tasks.zoned(o);rows=o['tasks'];x=tasks.info(rows[4]);again=json.dumps(o);tasks.zoned(o)
print(json.dumps(dict(show=[show(r[1]) for r in rows[:5]],was=show(x['was'][0]),streak=x['streak'],birthday=[b,year.birthdays(rows)[0]['date']],card=rows[5][1]==far,still=json.dumps(o)==again)))""",json.dumps(made))
        self.assertEqual(out,dict(show=['Sun 27 Dec 08:00','Tue 05 Jan 09:00','Sun 03 Jan 09:00','Fri 25 Dec 00:15','Sat 26 Dec 07:00'],was='Fri 25 Dec 07:00',streak=1,birthday=['2027-01-03']*2,card=True,still=True))
        summer=there('EST5EDT',"""
o=json.load(sys.stdin);now=dt.datetime(2027,3,13,15);new=lambda s:tasks.make(tasks.read(s,now),now);o['tasks']=[new('Close up daily at 00:15'),new('Backup every month on the 1st at 11:45pm'),new('Swim every sunday at 8am')];was=[r[1] for r in o['tasks']];o['zone']=-5*3600;tasks.zoned(o);a=[r[1] for r in o['tasks']]==was;o['zone']=-4*3600;tasks.zoned(o);print(json.dumps([a,[r[1] for r in o['tasks']]==was]))""",json.dumps(made))
        self.assertEqual(summer,[True,True],'summer time alone moves nothing')
    def test_length(self):
        self.assertEqual(tasks.length(['Buy milk',0,False]),30);row=new('Write');tasks.info(row)['mins']=90;self.assertEqual(tasks.length(row),90)
    def test_every_year(self):
        row=new('Party',repeat='yearly',day=14,month=7,at=600);self.assertEqual((show(row[1]),tasks.say(row,NOW,clock),tasks.line(row,NOW,clock)),('Wed 14 Jul 2027 10:00','Every year on 14 July at 10:00. Next: Wednesday, 14 July.','Yearly, on 14 July'))
        self.assertEqual({k:tasks.plan(row)[k] for k in ('repeat','day','month','at')},dict(repeat='yearly',day=14,month=7,at=600));tasks.done(row,dt.datetime(2027,7,14,11));self.assertEqual((show(row[1]),tasks.info(row)['streak']),('Fri 14 Jul 2028 10:00',1))
        tasks.done(row,dt.datetime(2028,7,14,11));self.assertEqual(tasks.line(row,NOW,clock),'Yearly, on 14 July  ·  2 years in a row')
        soon=new('New Year',repeat='yearly',day=1,month=1);self.assertEqual(show(soon[1]),'Fri 01 Jan 2027 09:00');late=new('Christmas eve',now=dt.datetime(2026,12,24,8),repeat='yearly',day=24,month=12);self.assertEqual(show(late[1]),'Thu 24 Dec 2026 09:00')
        self.assertTrue(tasks.roll(late,dt.datetime(2027,12,24,9,1)));self.assertEqual(show(late[1]),'Fri 24 Dec 2027 09:00')
    def test_the_29th_of_february(self):
        row=new('Anna',repeat='yearly',day=29,month=2,at=600);seen=[]
        for _ in range(5):seen.append(show(row[1])[4:15]);tasks.done(row,dt.datetime.fromtimestamp(row[1]))
        self.assertEqual(seen,['28 Feb 2027','29 Feb 2028','28 Feb 2029','28 Feb 2030','28 Feb 2031']);self.assertEqual(tasks.rhythm(tasks.info(row)),'Every year on 29 February')
        self.assertEqual(tasks.rhythm(tasks.info(new('End',repeat='yearly',day=31,month=2))),'Every year on 29 February');self.assertEqual(tasks.rhythm(tasks.info(new('End',repeat='yearly',day=31,month=4))),'Every year on 30 April')
    def test_changing_the_month(self):
        row=new('Party',repeat='yearly',day=14,month=7);tasks.info(row)['streak']=3;tasks.change(row,dict(tasks.plan(row),text='Big party'),NOW);self.assertEqual(tasks.info(row)['streak'],3)
        tasks.change(row,dict(tasks.plan(row),month=8),NOW);self.assertEqual((show(row[1]),tasks.info(row)['streak']),('Sat 14 Aug 2027 09:00',0))
        rent=new('Pay rent every month on the 1st');tasks.info(rent)['streak']=3;tasks.change(rent,dict(text='Rent',repeat='monthly',day=1,at=540,month=9),NOW);self.assertEqual(tasks.info(rent)['streak'],3,'the month means nothing for the others')
    def test_reading_every_year(self):
        for text,want in {'Party every year on 14 july':('Party','14 7',540,False),"Mum's birthday every 14th of july at 8am":("Mum's birthday",'14 7',480,False),'Party every july 14':('Party','14 7',540,False),'Party 14 july every year':('Party','14 7',540,False),'Party on the 14th of july each year at 7pm':('Party','14 7',1140,False),
            'Party on july 14 yearly':('Party','14 7',540,False),'Every year on 14 july call Ana':('Call Ana','14 7',540,False),'Anna every 29 feb':('Anna','29 2',540,False),'Anna 29 feb every year':('Anna','29 2',540,False),'Backup every year':('Backup','23 12',540,False),'Backup annually':('Backup','23 12',540,False),
            'Submit tax every year by 31 july':('Submit tax','31 7',540,True),'Submit tax by 31 july every year':('Submit tax','31 7',540,True),'Submit tax every year by 29 feb':('Submit tax','29 2',540,True)}.items():
            with self.subTest(text):
                plan=tasks.read(text,NOW,years=True);self.assertIsNotNone(plan);row=tasks.make(plan,NOW);x=tasks.info(row);self.assertEqual((row[0],x['repeat'],f"{x['day']} {x['month']}",x['at'],x['deadline']),(want[0],'yearly',*want[1:]));self.assertEqual(tasks.puzzled(text,years=True),'')
        for text in ('Clean every 2 years','Plan every other year','Read every 14 pages','Backup hourly'):
            with self.subTest(text):self.assertTrue(tasks.puzzled(text,years=True));self.assertIsNone(tasks.read(text,NOW,years=True))
        self.assertIsNone(tasks.read('Pay every year on 31 feb',NOW,years=True));self.assertEqual(tasks.read('Gym every monday at 7am',NOW,years=True),tasks.read('Gym every monday at 7am',NOW))
        for text in ('Party every year on 14 july','Backup yearly'):self.assertTrue(tasks.puzzled(text),'the task window has no field for it yet');self.assertIsNone(tasks.read(text,NOW))
    def test_the_list_of_today(self):
        def one(text,**more):row=new(text);tasks.info(row).update(more);return row
        rows=[one('Buy milk'),one('Water the plants today at 7pm'),one('Renew the passport by 8 jan'),one('Call Ana friday at 3pm'),one('Send the invoice by 6:30pm',spot=['2026-12-23',1100]),one('Read',wait='2026-12-24'),one('Paint',spot=['2026-12-24',600]),one('Gym every monday at 7am'),
            one('Take medicine daily at 9pm'),['Old',0,True],one('Write',spot=['2026-12-23',1050]),one('Pay the tax by 20 march'),one('Send the timesheet every friday by 5pm'),new('Late',date='2026-12-21',at=600),one('Rested',wait='2026-12-23'),one('Yesterday',spot=['2026-12-22',600]),one('Backup on 2 jan',spot=['2026-12-23',1300])]
        names=lambda now:[rows[n][0] for n in tasks.for_today(rows,now)]
        self.assertEqual(names(NOW),['Late','Write','Send the invoice','Water the plants','Take medicine','Backup','Renew the passport','Buy milk','Rested','Yesterday'],'by time, then by due date, then as you put them')
        tasks.done(rows[8],NOW);tasks.done(rows[0],NOW);self.assertEqual(names(NOW),['Late','Write','Send the invoice','Water the plants','Backup','Renew the passport','Rested','Yesterday'],'what is done is not open')
        day=dt.datetime(2026,12,24,8);self.assertIn('Read',names(day));self.assertIn('Paint',names(day));self.assertIn('Take medicine',names(day));self.assertNotIn('Gym',names(day))
        self.assertEqual(tasks.for_today([],NOW),[]);self.assertEqual(tasks.for_today([['A',0,False],['B',0,False]],NOW),[0,1])
if __name__=='__main__':unittest.main()
