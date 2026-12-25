"""The rules and sentences of the year tab and the planner (app/year.py): which three lines a moment gives, how a day settles,
what the day, the year row and a typed sentence say. The moments are invented and the answers written by hand, before the code."""
import sys,json,re,random,time,itertools,datetime as dt;from pathlib import Path
sys.path[:0]=['app','build']
import tasks,year,skyclock
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more) if not ok else ''),flush=True);bad.append(text) if not ok else None
N=dt.datetime;D=dt.timedelta;IST=dt.timezone(D(hours=5.5));CET=dt.timezone(D(hours=1));CEST=dt.timezone(D(hours=2))
MUMBAI=(19.07,72.88,IST);base=N(2026,12,21,8);at24=lambda t:t.strftime('%H:%M');at12=lambda t:t.strftime('%I:%M %p').lstrip('0')
W=lambda h,m=0,s=0:N(2026,12,23,h,m,s);T=lambda h,m=0:N(2026,12,24,h,m)
def m(a,b,title,link='x'):return dict(start=a.timestamp(),end=b.timestamp(),title=title,room='',link=link)
def t(text,made=base,**more):
    """A row the way Drift makes it. Everything named goes into its last part."""
    r=tasks.make(tasks.read(text,made,True) or dict(text=text),made);tasks.info(r).update(more);return r
def did(row,now):tasks.done(row,now);return row
MEET=[m(W(9,30),W(9,45),'Team call'),m(W(14,30),W(15,30),'Design review'),m(T(10),T(11),'Client call')]
FEAST=[dict(date=a,name=b,kind='holiday',sure=c) for a,b,c in (('2026-12-25','Christmas',True),('2027-01-01',"New Year's Day",True),('2027-01-15','Pongal',True),('2027-01-26','Republic Day',True),('2027-06-16','Muharram',False),('2027-08-15','Independence Day',True))]
MEERA=[('2026-12-28','Meera')]
invoice=lambda **k:t('Send the invoice by thursday 6pm',**{'id':'inv','mins':45,**k})
def rows(now,watered=False):
    """The list of somebody with an ordinary week."""
    p=t('Water the plants every day at 7pm',now.replace(hour=1),id='plants',mins=10,streak=6)
    return [invoice(),t('Renew the passport by 8 jan',id='pass'),did(p,now) if watered else p,t('Sort the holiday photos',id='photos',mins=60)]
def lines(now,**k):return year.three(year.lines(now,**k))
def office(now,watered=False,**k):return dict(dict(rows=rows(now,watered),meets=MEET,days=FEAST,births=MEERA,place=MUMBAI),**k)
XMAS=('Christmas','Fri 25 Dec, in 2 days','');INV='Send the invoice';GOOD='Good for: Send the invoice, 45 min';WATER=('Water the plants','Today at 19:00','')
YOURS='Nothing is due. This time is yours.';OPEN=('Your day is open',YOURS,'');LEFT=('8 days left in 2026','The year ends on a Thursday.','');MB=("Meera's birthday",'Mon 28 Dec, in 5 days','Remind me')
EMPTY=('Your list is empty','Press + and type: Call Sam tomorrow at 10','')
hour=lambda t,**k:dict(dict(t=t.timestamp(),cloud=.2,rain=0.,snow=0.,wind=3.,temp=22.,wet=.6),**{'from':320},**k)
def forecast(first,n,**wet):return [{**hour(first+D(hours=j)),**{k:v for k,(a,b,v) in wet.items() if a<=j<b}} for j in range(n)]
goal=lambda done:dict(id='g',name='Meditate 200 times',done=done,target=200,start='2027-01-01',end='2027-12-31',unit='')
anita=lambda **k:t('Reply to Anita',id='anita',**{'mins':15,'spot':['2026-12-23',655],**k});placed=lambda:invoice(spot=['2026-12-23',765])
TABLE=[
('before the day begins',W(6,40),office(W(6,40)),[('Team call','09:30 to 09:45',''),(INV,'Due tomorrow at 18:00',''),('Sunrise at 07:08','In 28 min','')]),
('the morning of the drawing',W(7,40),office(W(7,40)),[('1 h 50 min free before Team call',GOOD,'Start'),WATER,XMAS]),
('six minutes before a call',W(9,24),office(W(9,24)),[('Team call','In 6 min, at 09:30','Join'),(INV,'Due tomorrow at 18:00',''),XMAS]),
('in the call',W(9,35),office(W(9,35)),[('Team call','Until 09:45, then free until 14:30','Join'),(INV,'Due tomorrow at 18:00',''),XMAS]),
('after the call',W(9,50),office(W(9,50)),[('4 h 40 min free before Design review',GOOD,'Start'),WATER,XMAS]),
('late morning',W(11,5),office(W(11,5)),[('3 h 25 min free before Design review',GOOD,'Start'),WATER,XMAS]),
('a gap that is too short for the first thing',W(13,45),office(W(13,45)),[('45 min free before Design review','Good for: Renew the passport, 30 min','Start'),(INV,'Due tomorrow at 18:00',''),XMAS]),
('twelve minutes, after long work',W(14,18),office(W(14,18),focus=75),[('Design review','In 12 min, at 14:30','Join'),('12 min before Design review','1 h 15 min of focus. One quiet minute fits.','Breathe'),(INV,'Due tomorrow at 18:00','')]),
('a meeting has begun',W(14,33),office(W(14,33)),[('Design review','Until 15:30, then free until 19:00','Join'),(INV,'Due tomorrow at 18:00',''),XMAS]),
('in a meeting without a link',W(15,10),office(W(15,10),meets=[m(W(14,30),W(15,30),'Design review','')]),[('Design review','Until 15:30, then free until 19:00',''),(INV,'Due tomorrow at 18:00',''),XMAS]),
('right after a long meeting',W(15,35),office(W(15,35)),[('Time for a pause','Design review took 1 h.','Breathe'),(INV,'Due tomorrow at 18:00','Start'),WATER]),
('a while after it',W(15,45),office(W(15,45)),[('3 h 15 min free before Water the plants',GOOD,'Start'),XMAS,MB]),
('ninety minutes without a pause',W(17),office(W(17),focus=95),[('Time for a pause','You have worked for 1 h 35 min without one.','Breathe'),(INV,'Due tomorrow at 18:00','Start'),WATER]),
('the same, when a pause was offered twice today',W(17),office(W(17),focus=95,seen={'rest'}),[('2 h free before Water the plants',GOOD,'Start'),('Golden light from 17:35','Sunset at 18:07. A good time to go out.',''),XMAS]),
('golden light is near',W(17,20),office(W(17,20)),[('1 h 40 min free before Water the plants',GOOD,'Start'),('Golden light from 17:35','Sunset at 18:07. A good time to go out.',''),XMAS]),
('golden light',W(17,50),office(W(17,50)),[('1 h 10 min free before Water the plants',GOOD,'Start'),('Golden light now','Sunset at 18:07, in 17 min',''),XMAS]),
('half an hour before a reminder',W(18,30),office(W(18,30)),[('Water the plants','At 19:00, in 30 min',''),(INV,'Due tomorrow at 18:00',''),XMAS]),
('three minutes after it',W(19,3),office(W(19,3)),[('Water the plants','Was due at 19:00',''),('2 h 55 min free until 22:00',GOOD,'Start'),XMAS]),
('a free evening',W(19,30),office(W(19,30),True),[('2 h 30 min free until 22:00',GOOD,'Start'),('Client call','Tomorrow at 10:00',''),XMAS]),
('the last two hours look at tomorrow',W(20,15),office(W(20,15),True),[('Tomorrow starts at 10:00','Client call','Wind down'),(INV,'Due tomorrow at 18:00',''),XMAS]),
('late at night',W(23,30),office(W(23,30),True),[('Tomorrow starts at 10:00','Client call','Wind down'),(INV,'Due tomorrow at 18:00',''),XMAS]),
('after midnight',T(1,30),office(T(1,30)),[(INV,'Due today at 18:00',''),('Today starts at 10:00','Client call','Wind down'),('Christmas','Tomorrow','')]),
('the day of a deadline',T(9,20),office(T(9,20)),[('40 min free before Client call','Good for: Renew the passport, 30 min','Start'),(INV,'Due today at 18:00',''),('Christmas','Tomorrow','')]),
('45 minutes before a deadline',T(17,15),office(T(17,15)),[(INV,'Due at 18:00, 45 min left','Start'),('Christmas','Tomorrow',''),WATER]),
('half an hour after a deadline',T(18,30),office(T(18,30)),[(INV,'Was due at 18:00','Start'),('Water the plants','At 19:00, in 30 min',''),('Christmas','Tomorrow','')]),
('Christmas morning',N(2026,12,25,9,30),office(N(2026,12,25,9,30)),[('Your day is open until 19:00','Good for: Send the invoice, was due yesterday','Start'),('Christmas','Today',''),("Meera's birthday",'Mon 28 Dec, in 3 days','Remind me')]),
('Christmas afternoon, nothing to do',N(2026,12,25,13),dict(days=FEAST,births=MEERA),[('Christmas','Today',''),('The rest of the day is open',YOURS,''),("Meera's birthday",'Mon 28 Dec, in 3 days','Remind me')]),
('the first day of a year',N(2027,1,1,9,30),dict(rows=[t('Renew the passport by 8 jan',id='pass')],days=FEAST),[('Your day is open','Good for: Renew the passport, 30 min','Start'),("New Year's Day",'Today',''),('2027 starts today','365 days ahead. The first is a Friday.','')]),
('the last day of a year',N(2026,12,31,16),dict(rows=[t('Renew the passport by 8 jan',id='pass'),t('Pay the rent by 31 dec at 6pm',id='rent',mins=10)],days=FEAST,place=MUMBAI),[('Pay the rent','Due today at 18:00','Start'),("New Year's Day",'Tomorrow',''),('The last day of 2026','One thing with a date is still open.','')]),
('rain is coming',N(2027,6,12,13),dict(days=FEAST,rain=(N(2027,6,12,15),N(2027,6,12,17))),[('Rain from about 15:00','Dry again around 17:00.',''),('The rest of the day is open',YOURS,''),('Muharram','Wed 16 Jun, in 4 days. The date may move by a day.','')]),
('the first day with Drift, with a city',W(10),dict(days=FEAST,place=MUMBAI),[OPEN,XMAS,('Sunset at 18:07','Golden light from 17:35.','')]),
('the first day without a city',W(10),{},[OPEN,LEFT,EMPTY]),
('the first day without a city, in June',N(2027,6,9,10),{},[OPEN,EMPTY,('Wednesday 9 June','Day 160 of 365, in week 23.','')]),
('a birthday today',N(2026,12,28,9),office(N(2026,12,28,9)),[('Your day is open until 19:00','Good for: Send the invoice, was due Thursday','Start'),("Meera's birthday",'Today',''),("New Year's Day",'Fri 1 Jan, in 4 days','')]),
('two birthdays on one day',N(2026,12,27,10),dict(days=FEAST,births=MEERA+[('1990-12-28','Arun')]),[('Birthdays: Meera and Arun','Tomorrow',''),OPEN,("New Year's Day",'Fri 1 Jan, in 5 days','')]),
('a birthday that is a task already',W(10),dict(rows=[t("Meera's birthday on 28 dec every year",id='mb')],days=FEAST,births=[dict(date='2026-12-28',name='Meera',id='mb')]),[OPEN,XMAS,("Meera's birthday",'Mon 28 Dec, in 5 days','')]),
('Monday morning, a goal is behind',N(2027,6,7,9),dict(goal=goal(52),days=FEAST),[('Meditate 200 times','52 of 200. Pace is 87. 6 a week gets you there.',''),OPEN,('Muharram','Wed 16 Jun, in 9 days. The date may move by a day.','')]),
('a goal on pace',N(2027,6,8,9),dict(goal=goal(90),days=FEAST),[OPEN,('Meditate 200 times','90 of 200. On pace.',''),('Muharram','Wed 16 Jun, in 8 days. The date may move by a day.','')]),
('Friday afternoon',N(2026,12,18,16),dict(rows=[did(t(f'Thing {j}',N(2026,12,15),id=f'x{j}'),N(2026,12,15+j)) for j in range(3)]+[t('Sort the holiday photos',id='photos',mins=60)],days=FEAST),[('The rest of the day is open','Good for: Sort the holiday photos, 1 h','Start'),('Three things done since Monday','Two days of this week are left.','Look back'),('Christmas','Fri 25 Dec, in 7 days','')]),
('a full moon',W(19),dict(days=FEAST,place=MUMBAI),[('3 h free until 22:00',YOURS,''),XMAS,('Full moon tonight','It stays up until morning.','')]),
('the far north in December',W(11),dict(days=FEAST,place=(69.65,18.96,CET)),[OPEN,XMAS,('The sun stays down today','Some twilight around midday.','')]),
('the far north in June',N(2027,6,21,11),dict(place=(69.65,18.96,CEST)),[OPEN,('The sun does not set today','It stays light all night.',''),EMPTY]),
('rain now',W(11,30),office(W(11,30),rain=(W(11),W(12,30))),[('3 h free before Design review',GOOD,'Start'),('Rain now','Dry again around 12:30.',''),WATER]),
('snow in the forecast',W(13,30),dict(days=FEAST,sky=forecast(W(0),72,snow=(15,26,.6))),[('Snow from about 15:00','It goes on into the night.',''),('The rest of the day is open',YOURS,''),XMAS]),
('no golden light behind clouds',W(17,20),dict(days=FEAST,place=MUMBAI,sky=forecast(W(0),48,cloud=(15,22,.95))),[('Your evening is open',YOURS,''),XMAS,('Sunset at 18:07','Behind clouds, as it looks now.','')]),
('one meeting after another',W(9,30),dict(meets=[m(W(9),W(10),'Weekly planning'),m(W(10),W(11),'Budget meeting')],days=FEAST),[('Weekly planning','Until 10:00, then Budget meeting','Join'),XMAS,LEFT]),
('the next one is about to begin',W(9,52),dict(meets=[m(W(9),W(10),'Weekly planning'),m(W(10),W(11),'Budget meeting')],days=FEAST),[('Budget meeting','In 8 min, at 10:00','Join'),XMAS,LEFT]),
('something planned for now',W(10,55),dict(rows=[anita(),placed()],meets=[m(W(11,30),W(12,15),'Design review')],days=FEAST),[('35 min free before Design review','Planned for now: Reply to Anita, 15 min','Start'),(INV,'Due tomorrow at 18:00, planned for today at 12:45',''),XMAS]),
('under way, and another one waits behind it',W(13,10),dict(rows=[anita(),placed()],meets=[m(W(14,30),W(15,30),'Client call')],days=FEAST),[('1 h 20 min free before Client call','Planned for now: Send the invoice, 45 min','Start'),('Reply to Anita','Moved on from 10:55 to 13:30',''),XMAS]),
('it moved on with the clock',W(11,20),dict(rows=[anita()],meets=[m(W(14,30),W(15,30),'Client call')],days=FEAST),[('3 h 10 min free before Client call','Moved on from 10:55: Reply to Anita, 15 min','Start'),XMAS,LEFT]),
('two calls over each other',W(9,45),dict(meets=[m(W(9),W(11),'Weekly planning'),m(W(10),W(10,30),'Interview with Kavya')],days=FEAST),[('Weekly planning','Until 11:00. Interview with Kavya starts at 10:00.','Join'),XMAS,LEFT]),
('an entry without a length',W(9,45),dict(meets=[m(W(11),W(11),'Doctor','')],days=FEAST),[('Doctor','Today at 11:00',''),XMAS,LEFT]),
('a long dinner is no reason for a pause',W(20,5),dict(meets=[m(W(18),W(20),'Dinner with Asha','')],days=FEAST),[('Nothing has a time tomorrow','The morning is yours.','Wind down'),XMAS,LEFT]),
('a deadline today that has its place',W(9),dict(rows=[invoice(spot=['2026-12-23',840],),t('Send the draft by 6pm',W(8),id='draft',spot=['2026-12-23',960])],days=FEAST),[('Your day is open','Good for: Send the draft, 30 min','Start'),(INV,'Due tomorrow at 18:00, planned for today at 14:00',''),XMAS]),
('the day of section 12.5 in the design',W(7,40),dict(rows=[t('Send the invoice by 6:30pm',W(6),id='inv',mins=45,spot=['2026-12-23',600])],meets=MEET,days=FEAST),[('1 h 50 min free before Team call',GOOD,'Start'),XMAS,('Design review','14:30 to 15:30','')]),
('two hours before a deadline',W(16,30),dict(rows=[t('Send the invoice by 6:30pm',W(6),id='inv',mins=45,spot=['2026-12-23',1035])],days=FEAST),[(INV,'Due today at 18:30, planned for 17:15',''),XMAS,('8 days left in 2026','One thing with a date is still open.','')]),
('something planned for later',W(10),dict(rows=[t('Read the contract',id='c',mins=60,spot=['2026-12-23',960])],days=FEAST),[('Read the contract','Planned for 16:00',''),OPEN,XMAS]),
('everything done',W(18,30),dict(rows=[did(t(f'Thing {j}',id=f'x{j}'),W(9+j)) for j in range(3)],days=FEAST),[('3 h 30 min free until 22:00','Three things done. Nothing left to carry today.',''),XMAS,LEFT]),
('nothing on the list is short enough',W(10),dict(rows=[t('Paint the fence',id='f',mins=300),t('Clear the attic',id='a',mins=480)],meets=MEET[1:2],days=FEAST),[('4 h 30 min free before Design review','Everything on the list takes longer.',''),XMAS,LEFT]),
('what rests until tomorrow stays quiet',W(10),dict(rows=[t('Call the bank',id='b',wait='2026-12-24')],days=FEAST),[OPEN,XMAS,LEFT]),
('long words',W(10),dict(rows=[t('Read the contract from the new landlord, all forty pages',id='r',mins=45)],meets=[m(W(11),W(12),'Quarterly planning meeting with the Chennai and the Pune teams')],days=FEAST),[('1 h free before Quarterly planning meeting…','Good for: Read the contract from the new landlord…, 45 min','Start'),XMAS,LEFT]),
('a clock with twelve hours',W(7,40),office(W(7,40),clock=at12),[('1 h 50 min free before Team call',GOOD,'Start'),('Water the plants','Today at 7:00 PM',''),XMAS]),
('somebody who works at night',W(23,30),dict(rows=[t('Sort the holiday photos',id='photos',mins=60)],meets=[m(T(5,30),T(6),'Handover')],hours=(22,6),days=FEAST),[('6 h free before Handover','Good for: Sort the holiday photos, 1 h','Start'),XMAS,LEFT]),
('a habit that is still open in the evening',W(19,30),dict(rows=[t('Evening run every day at 9pm',W(1),id='run',streak=6)],days=FEAST),[('Evening run','Today at 21:00',''),XMAS,LEFT]),
('Christmas was there all day',W(15,45),office(W(15,45),seen={'holiday:Christmas'}),[('3 h 15 min free before Water the plants',GOOD,'Start'),MB,('Client call','Tomorrow at 10:00','')]),
('late since Sunday',W(10),dict(rows=[t('Pay the electricity bill by sunday 6pm',N(2026,12,14),id='bill',mins=5)],days=FEAST),[('Your day is open','Good for: Pay the electricity bill, was due Sunday','Start'),XMAS,('8 days left in 2026','One thing with a date is still open.','')]),
('late for two weeks, in a meeting',W(14,40),dict(rows=[t('Return the library books by 8 dec',N(2026,12,1),id='lib')],meets=MEET[1:2],days=FEAST),[('Design review','Until 15:30, then nothing more today','Join'),('Return the library books','Was due 8 December',''),XMAS]),
('a meeting across midnight',W(23,50),dict(meets=[m(W(23,30),T(0,30),'Release night')],days=FEAST),[('Release night','Until 00:30','Join'),XMAS,LEFT]),
('an evening before an empty day',W(21),dict(days=FEAST),[('Nothing has a time tomorrow','The morning is yours.','Wind down'),XMAS,LEFT]),
('an evening before a deadline',W(21),dict(rows=[invoice()],days=FEAST),[('Nothing has a time tomorrow','Send the invoice is due by 18:00.','Wind down'),XMAS,('8 days left in 2026','One thing with a date is still open.','')]),
('eight minutes before a reminder',W(9,52),dict(rows=[t('Call Sam at 10am',W(8),id='sam')],days=FEAST),[('Call Sam','At 10:00, in 8 min',''),XMAS,('8 days left in 2026','One thing with a date is still open.','')]),
]
print(len(TABLE),'moments')
for name,now,k,want in TABLE:
    got=lines(now,**k);have=[(a.title,a.sub,(a.do or {}).get('label','')) for a in got]
    check(name,have==want,have if have!=want else '')
# What a line carries.
a=lines(W(7,40),**office(W(7,40)));check('a line is ready for the planner',a[0].data()==dict(kind='now',title='1 h 50 min free before Team call',sub=GOOD,do=dict(label='Start',act='focus.start',id='inv',mins=45),id='inv'),a[0].data());check('without a button do is empty',a[2].data()['do'] is None and a[2].data()['id']=='' and a[1].id=='plants',a[2].data())
a=lines(W(9,24),**office(W(9,24)))[0];check('Join carries the name of the meeting, never its link',a.do==dict(label='Join',act='meeting.join',key=year.key(MEET[0])) and 'x' not in a.do.values(),a.do)
a=[a for a in lines(W(15,45),**office(W(15,45))) if a.kind=='birthday'][0];p=tasks.read(a.do['text'],W(15,45));check('Remind me can be read by Drift',p and p['text']=="Meera's birthday" and p['date']=='2026-12-28' and p['at']==540,(a.do,p))
check('and is not offered when it is there already',next(a for a in year.lines(W(15,45),rows=[t(a.do['text'],W(15,45))],births=MEERA) if a.kind=='birthday').do is None)
check('two holidays on one day share a line',[(b.title,b.sub) for b in year.lines(N(2027,8,10,9),days=year.holidays('IN',2027)) if b.kind=='holiday'][0]==('Independence Day and Milad-un-Nabi','Sun 15 Aug, in 5 days. Milad-un-Nabi may move by a day.'),[(b.title,b.sub) for b in year.lines(N(2027,8,10,9),days=year.holidays('IN',2027)) if b.kind=='holiday'][:1])
os_=__import__('os');os_.environ.setdefault('QT_QPA_PLATFORM','offscreen');import meet
check('a meeting has the same name here and in the calendar',all(year.key(a)==meet.key(a) for a in MEET) and year.key(dict(MEET[0],key='m:own'))=='m:own')
# The day settles.
F=[(570,585),(690,735),(870,930)];L=[dict(id='anita',at=655,mins=15),dict(id='invoice',at=765,mins=45),dict(id='dentist',at=815,mins=10)]
for n,want,gone,why in ((460,(655,765,815),[],'in the morning every plan holds'),(660,(655,765,815),[],'what is under way stays where it is'),(700,(735,765,815),[],'what was missed goes behind the meeting that runs'),(790,(810,765,825),[],'nobody pushes away what is under way'),
        (840,(840,930,855),[],'the long one goes behind the meeting, the short one still fits before it'),(1290,(1290,None,1305),['invoice'],'and in the evening the long one no longer fits')):
    got,out=year.settle(n,F,L,1320);check(why,(tuple(got.get(a['id']) for a in L),out)==(want,gone),(got,out))
check('a plan after the active hours is left alone until its time has passed',year.settle(900,[],[dict(id='a',at=1330,mins=30)],1320)==({'a':1330},[]) and year.settle(1361,[],[dict(id='a',at=1330,mins=30)],1320)==({},['a']))
random.seed(7);wrong=[];began=time.perf_counter();spent=0;moved=outs=0
for turn in range(20000):
    fixed=[];x=random.randrange(300,700,5)
    while x<1260:
        e=x+random.choice((0,5,15,30,45,60,90,120));fixed.append((x,e));x=max(300,e+random.randrange(-40,200,5))   # Some meetings lie over each other.
    loose=[dict(id=j,at=random.randrange(420,1380,random.choice((1,5,15))),mins=random.choice((5,10,15,30,45,60,90,150,240))) for j in range(random.randrange(11))];now=random.randrange(300,1439);end=random.choice((1080,1200,1320,1440));before=json.dumps((fixed,loose))
    c=time.perf_counter();got,out=year.settle(now,fixed,loose,end);spent+=time.perf_counter()-c;by={a['id']:a for a in loose};busy=sorted((s,s+by[k]['mins']) for k,s in got.items())
    clear=lambda s,e:not any(s<b and e>a for a,b in fixed)
    if sorted([*got,*out])!=sorted(by):wrong.append(('lost',turn))
    if any(a[1]>b[0] for a,b in zip(busy,busy[1:])) or not all(clear(*a) for a in busy):wrong.append(('over each other',turn))
    if json.dumps((fixed,loose))!=before:wrong.append(('a meeting or a plan was changed',turn))
    for k,s in got.items():
        a=by[k]
        if s<a['at'] or s<now and s!=a['at'] or s<now and s+a['mins']<=now or s!=a['at'] and (s+a['mins']>end or s%5):wrong.append(('wrong place',turn,a,s))
        if s!=a['at'] and s>max(a['at'],now)+4 and clear(max(a['at'],-(-now//5)*5),max(a['at'],-(-now//5)*5)+a['mins']) and not any(max(a['at'],-(-now//5)*5)<e and max(a['at'],-(-now//5)*5)+a['mins']>b for b,e in busy if b!=s):wrong.append(('moved too far',turn,a,s))
    for k in out:   # Nothing is given up while there is room for it.
        a=by[k];low=max(a['at'],-(-now//5)*5)
        if any(clear(s,s+a['mins']) and not any(s<e and s+a['mins']>b for b,e in busy) for s in range(-(-low//5)*5,end-a['mins']+1,5)):wrong.append(('there was room',turn,a))
    if year.settle(now,fixed,[dict(by[k],at=s) for k,s in got.items()],end)[0]!=got:wrong.append(('not at rest',turn))
    moved+=sum(s!=by[k]['at'] for k,s in got.items());outs+=len(out)
check(f'20000 random days: nothing lost, nothing over each other, no meeting moved ({moved} moved on, {outs} no longer fit, {spent/20000*1e6:.0f} millionths of a second each)',not wrong,wrong[:4])
# What there is for dinner stands in its day of the week, also in one that has gone by.
w=year.week(W(11),[],[],(8,22),meals={'2026-12-23':'Pasta','2026-12-25':'Roast'});check('the dinners of the week',[d['meal'] for d in w['days']]==['Pasta','','Roast','','','',''],w);check('and of a day that is over',year.weekday(W(11),dt.date(2026,12,22),[],[],(8,22),meal='Dal')['meal']=='Dal')
# Held over the day.
for a,want in (((600,45,F),(True,'45 min. It fits here.',90)),((660,45,F),(False,'Needs 45 min, 30 free.',30)),((700,45,F),(False,'Needs 45 min, nothing free.',0)),((540,120,F),(False,'Needs 2 h, 30 min free.',30)),((645,45,F),(True,'45 min. It fits here.',45)),((1000,90,F),(True,'1 h 30 min. It fits here.',440))):
    got=year.fits(*a);check(want[1],(got['ok'],got['say'],got['free'])==want,got)
# The day in the planner.
log=dict(done=[['91ab','Water the garden',int(W(7,12).timestamp()),10]]);R=rows(W(7,40));tasks.info(R[0])['spot']=['2026-12-23',600];x=year.day(W(7,40),R,MEET,log,(8,22),at24)
check('the day has everything the planner needs',{k:x[k] for k in ('date','now','from','to','greeting','list','noFit','free','done')}==dict(date='2026-12-23',now=460,to=1380,greeting='Good morning',list=['inv','plants','pass','photos'],noFit=[],free=[[460,570],[645,870],[930,1140],[1150,1320]],done=1,**{'from':420}),x)
check('its marks are in order, tomorrow is not among them',[(b['kind'],b['title'],b['at'],b['mins']) for b in x['marks']]==[('done','Water the garden',432,10),('meeting','Team call',570,15),('todo',INV,600,45),('meeting','Design review',870,60),('todo','Water the plants',1140,10)],x['marks'])
check('each kind of mark carries its own fields',x['marks'][1]==dict(key=year.key(MEET[0]),kind='meeting',title='Team call',at=570,mins=15,join=True) and x['marks'][2]==dict(key='t:inv',kind='todo',id='inv',title=INV,at=600,mins=45,movedFrom=None,late=False,deadline=True) and x['marks'][0]['key']=='d:91ab',x['marks'][:3])
x=year.day(W(12),R,MEET,log,(8,22),at24);b=next(b for b in x['marks'] if b['key']=='t:inv');check('at noon the invoice has moved on and says from where',(b['at'],b['movedFrom'])==(720,600) and x['free']==[[765,870],[930,1140],[1150,1320]],(b,x['free']))
x=year.day(W(12),R,MEET[:1],dict(done=[]),(8,22),at12);check('a clock with twelve hours',x['say']=='Send the invoice has moved on from 10:00 AM. The next thing is Water the plants at 7:00 PM.',x['say'])
j=t('Send the draft by 6pm',W(8),id='draft',mins=45,spot=['2026-12-23',765]);x=year.day(W(17,20),[j],[],None,(8,22));check('what has to be ready at 18:00 and will not be is said',x['noFit']==['draft'] and x['tight']=='Send the draft no longer fits before 18:00.' and x['marks'][0]['at']==1040,x);x=year.day(W(16),[j],[],None,(8,22));check('and not while there is time',x['noFit']==[] and x['tight']=='',x)
j=t('Sort the photos',W(8),id='p',mins=90,spot=['2026-12-23',900]);x=year.day(W(21),[j],[],None,(8,22));check('what does not fit into the evening leaves the day but not the list',x['noFit']==['p']==x['list'] and not x['marks'] and x['tight']=='',x)
x=year.day(T(0,10),[],[m(W(23,30),T(0,30),'Release night')],None,(8,22));check('a meeting from yesterday evening begins at midnight',[(b['at'],b['mins']) for b in x['marks']]==[(0,30)] and x['free'][0][0]==420,x)
x=year.day(W(23,50),[],[m(W(23,30),T(0,30),'Release night')],None,(8,22));check('and ends there',[(b['at'],b['mins']) for b in x['marks']]==[(1410,30)] and x['free']==[],x)
x=year.day(W(7,40),[],[],None,(22,6));check('active hours across midnight show the whole day',(x['from'],x['to'])==(0,1440),x)
z=[m(W(9,30),W(9,45),'Team call'),m(W(14,30),W(15,30),'Design review')];late=t('Send the draft by 12:00',W(8),id='draft')
for name,want,now,k in (('an empty day','Nothing has a time today.',W(8),{}),('one thing','One thing has a time today: Team call at 09:30.',W(8),dict(meets=z[:1])),('two','Two things have a time today. The first is Team call at 09:30.',W(8),dict(meets=z)),('in a meeting','Team call runs until 09:45. The next thing is Design review at 14:30.',W(9,31),dict(meets=z)),
        ('in the last one','Design review runs until 15:30. Nothing has a time after that.',W(15),dict(meets=z)),('back to back','Team call runs until 09:45. Budget follows right after.',W(9,40),dict(meets=z[:1]+[m(W(9,45),W(10),'Budget')])),('one left','One thing still has a time today: Design review at 14:30.',W(11),dict(meets=z)),
        ('all behind','Everything with a time is behind you. Two things are on the list.',W(16),dict(meets=z,rows=[t('A',id='a'),t('B',id='b')])),('a list and no times','Nothing has a time today. One thing is on the list.',W(9),dict(rows=[t('A',id='a')])),('everything done','Nothing left to carry today.',W(12),dict(log=log)),('done, after meetings','Everything with a time is behind you. Nothing left to carry today.',W(16),dict(meets=z,log=log)),
        ('something late','Send the draft was due at 12:00. The next thing is Design review at 14:30.',W(13),dict(rows=[late],meets=z)),('a deadline ahead','One thing has a time today: Send the draft, due at 12:00.',W(9),dict(rows=[late])),('something planned, under way','Reply to Anita is planned until 11:10. The next thing is Design review at 14:30.',W(11),dict(rows=[anita()],meets=z[1:])),
        ('something that has moved on, and only that','Reply to Anita has moved on from 10:55. Nothing has a time after that.',W(12),dict(rows=[anita()])),('a meeting comes before what waits','Design review runs until 15:30. The next thing is Reply to Anita at 15:30.',W(15),dict(rows=[anita()],meets=z)),('an evening before a meeting','Nothing has a time today. Tomorrow starts with Client call at 10:00.',W(20,30),dict(meets=MEET[2:])),('the end of a day','Everything with a time is behind you. Tomorrow starts with Client call at 10:00.',W(21),dict(meets=MEET,log=log))):
    got=year.day(now,k.get('rows',()),k.get('meets',()),k.get('log'),(8,22),at24)['say'];check('the sentence of '+name,got==want,got)
check('greetings turn at noon, at five and at nine, and the night ends at four',[year.greeting(W(h)) for h in (3,4,11,12,16,17,20,21)]==['Good night','Good morning','Good morning','Good afternoon','Good afternoon','Good evening','Good evening','Good night'])
# Make today lighter.
R=rows(W(9))+[anita(),t('Pay the rent by 6pm',W(8),id='rent'),t('Send the slides at 11am',W(8),id='slides')];got=year.lighter(W(9),R,MEET,(8,22))
check('what could wait, longest first, tomorrow\'s deadline without a tick',[(b['id'],b['mins'],b['on']) for b in got]==[('photos',60,True),('inv',45,False),('pass',30,True),('anita',15,True)] and got[0]['title']=='Sort the holiday photos',got)
# Writing.
for text,title,mins,say in (('Send the invoice, 45 min','Send the invoice',45,'Today, 45 min'),('Send the invoice','Send the invoice',30,'Today, 30 min'),('Gym every monday at 7am','Gym',30,'Every Monday at 07:00, starting 28 December'),('Gym every monday at 7am for 1 hour','Gym',60,'Every Monday at 07:00, starting 28 December, 1 h'),
        ('Write the report 2 hours tomorrow','Write the report',120,'Tomorrow at 09:00, 2 h'),('Write the report tomorrow (2h)','Write the report',120,'Tomorrow at 09:00, 2 h'),('Renew the passport by 8 jan','Renew the passport',30,'Due Friday 8 January at 18:00'),('Send the draft today by 5pm 1h30','Send the draft',90,'Due today at 17:00, 1 h 30 min'),('Call Sam in 45 min','Call Sam',30,'Today at 08:25'),
        ('Read half an hour','Read',30,'Today, 30 min'),('Walk an hour and a half','Walk',90,'Today, 1 h 30 min'),('45 min walk tomorrow at 6pm','45 min walk',45,'Tomorrow at 18:00, 45 min'),('Paint for 1.5 hours','Paint',90,'Today, 1 h 30 min'),('Fast 16 hours','Fast 16 hours',30,'Today, 30 min'),('Buy rope 50 m','Buy rope 50 m',30,'Today, 30 min'),
        ('Party every 14 july','Party',30,'Every year on 14 July at 09:00, starting 14 July'),('Water the plants every day at 7pm','Water the plants',30,'Every day at 19:00, starting today'),('Take out the bins today at 6am','Take out the bins',30,'Today at 06:00. That time has passed.'),('Dentist on 14 dec 2027 at 10:00','Dentist',30,'Tuesday 14 December 2027 at 10:00'),
        ('Water every other week','Water every other week',30,'Drift does not know "every other week" yet. The words stay, without a time.'),('Stretch every 2 hours','Stretch every 2 hours',30,'Drift does not know "every 2 hours" yet. The words stay, without a time.'),('45 min','45 min',30,'Today, 30 min')):
    got=year.said(text,W(7,40));check(f'reads "{text}"',(got['title'],got['mins'],got['say'])==(title,mins,say),got)
got=year.said('Gym every monday at 7am for 1 hour',W(7,40));check('and tells the page the parts',got==dict(title='Gym',when=int(N(2026,12,28,7).timestamp()),mins=60,say=got['say'],date='',at=420,repeat='weekly',days=[0],deadline=False),got);check('nothing typed, nothing said',year.said('  ',W(7,40))['say']=='' )
r=year.made('Send the invoice tomorrow at 10:00, 45 min',W(7,40));check('the row that is kept is the one that was read out',r[0]==INV and r[1]==T(10).timestamp() and tasks.length(r)==45 and tasks.info(r)['id'] and json.loads(json.dumps(r))==r,r)
# The days of the year.
have=year.holidays('IN',2026);check('holidays of a country',dict(date='2026-12-25',name='Christmas',kind='holiday',sure=True) in have and year.holidays('Mumbai, IN',2026)==have,have[-3:]);check('and none for one Drift does not know',year.holidays('ZZ',2026)==year.holidays('',2026)==year.holidays('IN',1999)==[])
whole=[(dt.date(2026,12,28),dt.date(2026,12,28),"Meera's birthday"),(dt.date(2026,3,14),dt.date(2026,3,14),'Birthday of Asha'),(dt.date(2026,12,22),dt.date(2026,12,26),'Trip to Goa'),(dt.date(2026,12,25),dt.date(2026,12,25),'Christmas'),(dt.date(2026,7,1),dt.date(2026,7,1),'Happy birthday')];mine=[t("Daniel\u2019s birthday every year on 2 july",id='dan'),t('Pay the insurance every year on 3 july')]
check('birthdays from tasks and calendars',[(b['name'],b['id']) for b in year.birthdays(mine,whole)]==[('Daniel','dan'),('Meera',''),('Asha','')],year.birthdays(mine,whole))
got=year.coming(W(9),'IN',mine,whole);check('what comes, in order and nothing twice',[(b['date'],b['name'],b['kind']) for b in got[:4]]==[('2026-12-23','Trip to Goa','entry'),('2026-12-25','Christmas','holiday'),('2026-12-28','Meera','birthday'),('2027-01-01',"New Year's Day",'holiday')] and ('2027-07-02','Daniel') in [(b['date'],b['name']) for b in got] and json.dumps(got),got[:5])
got=lines(W(10),days=got);check('and lines takes that list as it is',[(b.title,b.sub) for b in got]==[('Trip to Goa','Today'),OPEN[:2],("Meera's birthday",'Mon 28 Dec, in 5 days')],[(b.title,b.sub) for b in got])
import tempfile;from daybook import Daybook
with tempfile.TemporaryDirectory() as folder:
    book=Daybook(Path(folder)/'planner.json',{'2026-07-14':6600.});new=year.row(W(9),book,have,MEERA);[book.mark(f'k{j}',f'Thing {j}',N(2026,7,14,9+j).timestamp(),30) for j in range(3)];book.count('2026-12-23',rest=300);y=year.row(W(9),book,have,MEERA)
    check('the year row',(y['year'],y['left'],y['today'],len(y['lights']),y['first'])==(2026,8,356,365,'2026-07-14') and y['lights'][194]>0 and (y['done'][194],y['focus'][194],y['rest'][356])==(3,110,5) and json.dumps(y),{k:v for k,v in y.items() if k in ('year','left','today','first')})
    check('with its named days',dict(day=358,name='Christmas',kind='holiday',sure=True) in y['marks'] and dict(day=361,name='Meera',kind='birthday',sure=True) in y['marks'],y['marks'][-3:])
    check('and words for each light',[year.light(y,j) for j in (194,195,356,357,358,361,3)]==['Tue 14 July: 3 done, 1 h 50 min of focus','Wed 15 July: nothing written down','Wed 23 December: 5 min of rest','Thu 24 December','Fri 25 December: Christmas','Mon 28 December: Meera\'s birthday','Sun 4 January'],[year.light(y,j) for j in (194,195,356,357,358,361,3)])
y=year.row(N(2028,2,29,9),None);check('a leap year without a log',(len(y['lights']),y['left'],y['today'],y['first'])==(366,306,59,'2028-02-29'),(len(y['lights']),y['left'],y['today'],y['first']))
check('the name of the tab and its last days',(year.name(dt.date(2027,1,1)),year.left(W(9)),year.left(N(2026,12,30)),year.left(N(2026,12,31)))==('2027','8 days left','1 day left','The last day'))
# A thousand moments nobody thought of.
random.seed(11);WORDS=['Send the invoice','Water the plants','Renew the passport','Call Meera about Sunday','Read the contract from the new landlord, all forty pages','Sort the holiday photos','Book the train to Mysuru','Pay the electricity bill','Evening run','Prepare the slides for the quarterly planning with the Chennai and Pune teams']
CALLS=['Team call','Design review','Quarterly planning with the Chennai and Pune teams','One to one with Daniel','Dinner with Asha','Interview with Kavya'];FORBID=re.compile(r"[\u2013\u2014]|  |\.\.|,,|\bNone\b|nan|\b1 days|\bOne things|\b0 min|day off|cure|anxiety|insomnia|proven|great|well done|\{|\}| ,| \.")
def someday():
    now=N(2026,1,1)+D(minutes=random.randrange(1440*730));at=lambda lo,hi:now+D(minutes=random.randrange(lo,hi));R=[]
    for _ in range(random.randrange(9)):
        p=dict(text=random.choice(WORDS));how=random.random()
        if how<.6:g=at(-4000,30000);p.update(date=g.date().isoformat(),at=g.hour*60+g.minute,deadline=random.random()<.5)
        elif how<.7:p.update(repeat=random.choice(('daily','weekdays','monthly','yearly')),at=random.randrange(1440),day=random.randrange(1,32),month=random.randrange(1,13))
        r=tasks.make(p,now-D(days=random.randrange(5)));x=tasks.info(r);x.update(mins=random.choice((5,10,15,30,45,60,90,240,480)),streak=random.randrange(9))
        if random.random()<.4:x['spot']=[at(-1440,1440).date().isoformat(),random.randrange(0,1440,5)]
        if random.random()<.1:x['wait']=at(-1440,4000).date().isoformat()
        if random.random()<.2:tasks.done(r,at(-600,1))
        R.append(r)
    M=[];s=now-D(hours=8)
    for _ in range(random.randrange(8)):s+=D(minutes=random.randrange(-20,900));e=s+D(minutes=random.choice((0,5,15,30,60,90,300)));M.append(m(s,e,random.choice(CALLS),random.choice(('','x'))))
    place=random.choice((None,MUMBAI,(51.51,-.13,dt.timezone.utc),(-33.87,151.21,dt.timezone(D(hours=10))),(69.65,18.96,CET),(78.22,15.65,CET)));sky=random.choice((None,forecast(now.replace(minute=0,second=0)-D(hours=3),60,rain=(*sorted(random.sample(range(60),2)),1.),snow=(*sorted(random.sample(range(60),2)),.4),cloud=(*sorted(random.sample(range(60),2)),1.))))
    return now,dict(rows=R,meets=M),dict(days=year.holidays(random.choice(('IN','US','GB','DE','')),now.year)+year.holidays('IN',now.year+1),births=[(at(-90000,90000).date().isoformat(),n) for n in random.sample(['Meera','Arun','Asha','Daniel','James'],random.randrange(5))],goal=random.choice((None,dict(name=random.choice(WORDS),done=random.randrange(60),target=50,start=f'{now.year}-01-01',end=f'{now.year}-12-31',unit=''))),place=place,sky=sky,focus=random.choice((0,30,70,120)),clock=random.choice((at24,at12)),seen=random.choice(((),{'rest'})))
calm=Path('planner/web/sessions.json');REST={(a['id'],n) for a in json.loads(calm.read_text(encoding='utf8'))['sessions'] for n in a['lengths']} if calm.exists() else {('minute',60),('longout',300)}
wrong=[];few=0;every={};spent=[]
for turn in range(1000):
    now,k,more=someday();H=random.choice(((8,22),(9,18),(6,24),(0,24),(22,6),(17,2)));c=time.perf_counter();all_=year.lines(now,hours=H,**k,**more);top=year.three(all_);spent.append(time.perf_counter()-c);x=year.day(now,k['rows'],k['meets'],None,H,more['clock']);y=year.lighter(now,k['rows'],k['meets'],H);json.dumps([[a.data() for a in all_],x,y])
    for a in all_:
        every[a.kind]=every.get(a.kind,0)+1
        if len(a.title)>46 or len(a.sub)>60 or not a.title or FORBID.search(a.title+'|'+a.sub) or a.sub and not (a.sub[0].isupper() or a.sub[0].isdigit()):wrong.append((a.kind,a.title,a.sub))
    if any(a.do and a.do['act']=='focus.start' and not 1<=a.do['mins']<=180 or a.do and a.do['act']=='rest.begin' and (a.do['session'],a.do['seconds']) not in REST for a in all_):wrong.append([a.do for a in all_ if a.do])
    if sum('work' in a.about for a in top)>2 or any(a.uses&b.uses for a,b in itertools.combinations(top,2)) or [a.score for a in top]!=sorted([a.score for a in top],reverse=True):wrong.append([a.title for a in top])
    if len(top)<3:few+=1;print('     ',now,H,[(a.kind,a.title,a.score) for a in all_])
    ids=[a['id'] for a in x['marks'] if a['kind']=='todo'];spans=sorted((a['at'],a['at']+a['mins']) for a in x['marks'] if a['kind']=='meeting')
    if FORBID.search(x['say']) or len(x['say'])>150 or len(ids)!=len(set(ids)) or not set(ids)<=set(x['list']) or not all(a[1]-a[0]>=20 and a[0]>=now.hour*60+now.minute for a in x['free']) or any(a<e and b>s for a,b in x['free'] for s,e in spans):wrong.append(x)
check(f'1000 random moments: short, clean, nothing twice ({", ".join(sorted(every))})',not wrong,wrong[:3]);check('and never fewer than three lines',not few,few)
spent.sort();print(f'     one moment: {spent[500]*1000:.2f} ms, the slowest of a hundred {spent[990]*1000:.2f} ms');now=W(11);R=(rows(now)+[t(w) for w in WORDS])*14;R=json.loads(json.dumps(R))[:200];[tasks.info(r).update(id=f'n{j}') for j,r in enumerate(R)]
def once():c=time.perf_counter();year.lines(now,**office(now,rows=R));return (time.perf_counter()-c)*1000
c=min(once() for _ in range(20));check(f'with 200 tasks one pass takes {c:.1f} ms',c<25,c)
print('\n'+(f'{len(bad)} failed: '+'; '.join(bad) if bad else 'everything fine'));sys.exit(1 if bad else 0)
