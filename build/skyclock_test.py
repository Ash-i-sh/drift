"""The sky of a day (app/skyclock.py) and the table of holidays (build/holidays.py, app/holidays.json).
Everything is compared with something that does not come from us: values the US Naval Observatory gives for the same
moment, worked examples from Meeus, places where an eclipse stood overhead, and holiday lists that governments published."""
import sys,json,re,time,ast,math;from pathlib import Path
sys.path[:0]=['app','build']
import datetime as dt
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more) if not ok else ''),flush=True);bad.append(text) if not ok else None
import skyclock as sky
UTC=dt.timezone.utc;D=dt.date;zone=lambda h:dt.timezone(dt.timedelta(hours=h));IST=zone(5.5)
at=lambda y,m,d,h=0,n=0,s=0,z=UTC:dt.datetime(y,m,d,h,n,s,tzinfo=z)
turn=lambda a,b:abs((a-b+180)%360-180)
MUMBAI=(19.07,72.88);LONDON=(51.51,-.13);SYDNEY=(-33.87,151.21);TROMSO=(69.65,18.96)
def off(t,clock,z):
    """Minutes between a moment and a printed clock time."""
    u=t.astimezone(z);h,m=map(int,clock.split(':'));return (u.hour*60+u.minute+u.second/60-h*60-m+720)%1440-720
# The sun: where it stands.
for name,t,place,h,c in (('Mumbai at 07:40 on 23 December',at(2026,12,23,2,10),MUMBAI,5.984,117.341),('London on a June night',at(2027,6,12,21),LONDON,-5.494,319.133),('Sydney on a summer morning',at(2026,12,25,20),SYDNEY,13.681,109.173)):
    got=sky.where(t,*place);check(f'sun over {name}',abs(got[0]-h)<.03 and turn(got[1],c)<.03,got)
got=sky.where(at(2026,12,23,7,40,z=IST),*MUMBAI);check('the same moment in another time zone is the same sun',got==sky.where(at(2026,12,23,2,10),*MUMBAI) and round(got[0],1)==6.0,got)
check('north of the tropics the midday sun stands in the south',turn(sky.where(at(2026,12,23,12),51.51,0)[1],180)<1,sky.where(at(2026,12,23,12),51.51,0));check('and south of them in the north',turn(sky.where(at(2026,6,21,1,56),*SYDNEY)[1],0)<1,sky.where(at(2026,6,21,1,56),*SYDNEY))
# The sun: when it passes a height. Clock times by the US Naval Observatory.
for name,day,place,z,rise,down,first,last in (('Mumbai, 23 December 2026',D(2026,12,23),MUMBAI,IST,'07:08','18:07','06:44','18:31'),('London, 21 June 2027',D(2027,6,21),LONDON,zone(1),'04:43','21:21','03:55','22:09'),('Sydney, 5 September 2027',D(2027,9,5),SYDNEY,zone(10),'06:09','17:40','05:44','18:05')):
    x=sky.times(day,*place,z);e=[off(x['up'],rise,z),off(x['down'],down,z),off(x['dark'],last,z),off(sky.cross(day,*place,-6),first,z)];check(f'sunrise, sunset and dusk in {name}, within a minute',max(map(abs,e))<=1,e)
    check('golden light comes before sunset, dusk after, all on that day',x['up']<x['golden']<x['down']<x['dark'] and all(v.date()==day and v.utcoffset()==z.utcoffset(None) for v in x.values()),x)
    check('at sunrise the sun stands where sunrise is defined',abs(sky.where(x['up'],*place)[0]+.833)<.002 and abs(sky.where(x['golden'],*place)[0]-6)<.002,sky.where(x['up'],*place))
x=sky.times(D(2026,12,23),*MUMBAI);check('without a zone the times are those of this computer',x['up'].tzinfo is not None and x['up']==sky.times(D(2026,12,23),*MUMBAI,IST)['up'],x)
a=sky.times(D(2027,1,10),-13.83,-171.77,zone(13));check('in Samoa, a day ahead of its own sun, the day is still the right one',all(v.date()==D(2027,1,10) for v in a.values()) and 5<=a['up'].hour<=7,a)
a=sky.times(D(2027,1,10),1.87,-157.4,zone(14));check('and on Christmas Island, furthest ahead of all',all(v.date()==D(2027,1,10) for v in a.values()),a)
# The far north. In December the sun does not rise, in June it does not set.
north=sky.times(D(2026,12,21),*TROMSO,zone(1));check('Tromso in December: no sunrise, no golden light, no sunset',north['up'] is north['golden'] is north['down'] is None,north);check('but it gets darker at a time that is known',abs(off(north['dark'],'13:53',zone(1)))<=1,north['dark'])
check('and first light too',abs(off(sky.cross(D(2026,12,21),*TROMSO,-6),'09:31',zone(1)))<=1);top=max(sky.where(at(2026,12,21)+dt.timedelta(minutes=10*k),*TROMSO)[0] for k in range(144));check('the sun really stays below the horizon all day',-3.3<top<-2.9,top)
north=sky.times(D(2027,6,21),*TROMSO,zone(2));check('Tromso in June: no sunrise, no sunset, no dusk',north['up'] is north['down'] is north['dark'] is None,north);low=min(sky.where(at(2027,6,21)+dt.timedelta(minutes=10*k),*TROMSO)[0] for k in range(144));check('the sun really stays above the horizon all day',2.9<low<3.3,low)
check('Longyearbyen has no dusk at all in December',set(sky.times(D(2026,12,21),78.22,15.65,zone(1)).values())=={None},sky.times(D(2026,12,21),78.22,15.65,zone(1)));x=sky.times(D(2027,6,21),78.22,15.65,zone(2));check('and nothing in June either',set(x.values())=={None},x)
days_=[D(2026,11,20)+dt.timedelta(k) for k in range(70)];dark=[d for d in days_ if not sky.times(d,*TROMSO,zone(1))['up']];check('the dark weeks of Tromso are one piece, from late November to mid January',len(dark)==(dark[-1]-dark[0]).days+1 and dark[0] in (D(2026,11,27),D(2026,11,28)) and D(2027,1,13)<=dark[-1]<=D(2027,1,16),(dark[0],dark[-1],len(dark)))
for place in ((90,0),(-90,0),(89.9,10),(0,180),(0,-180)):
    for d in (D(2026,12,21),D(2027,3,20),D(2027,6,21)):sky.times(d,*place,UTC);sky.moon(at(d.year,d.month,d.day),*place)
check('the poles and the date line break nothing',True)
# The moon. The observatory counts the height from the middle of the earth, so its own correction for the place is taken off.
for name,t,place,h,c,lit,grows in (('London, 12 June 2027',at(2027,6,12,21),LONDON,25.815157-.866175,211.971,.65,True),('Sydney, 26 December 2026',at(2026,12,25,20),SYDNEY,7.446177-1.010864,303.154,.95,False)):
    m=sky.moon(t,*place);check(f'moon over {name}',set(m)=={'height','compass','lit','growing'} and abs(m['height']-h)<.05 and turn(m['compass'],c)<.05 and abs(m['lit']-lit)<.006 and m['growing'] is grows,m)
for name,t,place in (('sets in Mumbai at 06:12',at(2026,12,23,6,12,z=IST),MUMBAI),('rises there at 17:20',at(2026,12,23,17,20,z=IST),MUMBAI),('sets in London at 06:39',at(2027,6,21,6,39,z=zone(1)),LONDON),('rises there at 23:12',at(2027,6,21,23,12,z=zone(1)),LONDON),('rises in Sydney at 08:23',at(2027,9,5,8,23,z=zone(10)),SYDNEY),('sets there at 22:48',at(2027,9,5,22,48,z=zone(10)),SYDNEY)):
    m=sky.moon(t,*place);check(f'the moon {name}',-1.05<m['height']<-.6,m)
m=[sky.moon(at(2026,12,20,23)+dt.timedelta(minutes=10*k),*TROMSO)['height'] for k in range(144)];check('over Tromso it stays up on 21 December 2026',min(m)>0,min(m))
# At the middle of a total eclipse the moon stands exactly in front of the sun, for one place on earth. This tests place, time and distance at once.
for name,t,la,lo,h in (('off Iceland, 12 August 2026',at(2026,8,12,17,45,51),65.225,-25.228,25.8),('at Luxor, 2 August 2027',at(2027,8,2,10,6,50),25.5,33.2,82),('in the Kimberley, 22 July 2028',at(2028,7,22,2,55,39),-15.6,126.7,53),('in Mexico, 8 April 2024',at(2024,4,8,18,17,20),25.3,-104.1,69.8)):
    s=sky.where(t,la,lo);m=sky.moon(t,la,lo);r=math.radians;apart=math.degrees(math.acos(min(1,math.sin(r(s[0]))*math.sin(r(m['height']))+math.cos(r(s[0]))*math.cos(r(m['height']))*math.cos(r(s[1]-m['compass'])))));check(f'eclipse {name}: moon in front of the sun',apart<.05 and abs(s[0]-h)<.6 and m['lit']<.001,(apart,s,m))
# Worked examples 25.a, 47.a and 48.a.
c=(2448908.5-2451545)/36525;check('declination of the sun as in the textbook',abs(sky.sun(at(1992,10,13))[0]+7.78507)<.01,sky.sun(at(1992,10,13)))
lon,lat,far=sky.orbit(at(1992,4,12));check('place and distance of the moon as in the textbook',turn(lon,133.162655)<.02 and abs(lat+3.229126)<.02 and abs(far-368409.7)<60,(lon,lat,far));check('and how much of it is lit',abs(sky.moon(at(1992,4,12),0,0)['lit']-.6786)<.002,sky.moon(at(1992,4,12),0,0))
# Full moons.
t=sky.full(at(2026,12,23,2,10)).astimezone(IST);check('full moon on 24 December 2026 at 06:58 in India',abs((t-at(2026,12,24,6,58,z=IST)).total_seconds())<=60,t)
known=[(1,22,12,17),(2,20,23,24),(3,22,10,44),(4,20,22,27),(5,20,10,59),(6,19,0,44),(7,18,15,45),(8,17,7,29),(9,15,23,3),(10,15,13,47),(11,14,3,26),(12,13,16,9)]
e=[abs((sky.full(at(2027,m,d)-dt.timedelta(days=9))-at(2027,m,d,h,n)).total_seconds()) for m,d,h,n in known];check('all twelve full moons of 2027, within a minute and a half',max(e)<=90,e)
ok=True;t=at(2026,1,1)
for _ in range(37):
    f=sky.full(t);m=sky.moon(f,0,0);b=sky.moon(f-dt.timedelta(hours=30),0,0);a=sky.moon(f+dt.timedelta(hours=30),0,0);ok&=f>t and m['lit']>.997 and b['growing'] and not a['growing'] and b['lit']<m['lit']>a['lit'];t=f+dt.timedelta(minutes=1)
check('three years of full moons: lit all round, growing before, shrinking after',ok and D(2028,12,1)<=t.date()<=D(2029,1,3),t);f=sky.full(at(2027,1,1));check('the next full moon is never the one that has just been',sky.full(f)>f+dt.timedelta(days=29) and sky.full(f-dt.timedelta(seconds=1))==f,(f,sky.full(f)))
check('and full moons stand opposite the sun',all(abs(sky.where(sky.full(at(2027,k,1)),0,0)[0]+sky.moon(sky.full(at(2027,k,1)),0,0)['height'])<7 for k in range(1,13)))
# Without a city.
check('without a city: a mild latitude and the meridian of the clock',sky.guess(330)==(20.0,82.5) and sky.guess(-300)==(20.0,-75.0) and sky.guess(0)==(20.0,0.0));la,lo=sky.guess(330);x=sky.times(D(2026,12,23),la,lo,IST);check('gives a day that begins and ends at a likely hour',6<=x['up'].hour<=7 and 17<=x['down'].hour<=18,x)
try:sky.where(dt.datetime(2026,12,23,7,40),*MUMBAI);ok=False
except ValueError:ok=True
check('a time without a zone is refused, not guessed',ok)
names={a.name.split('.')[0] for n in ast.walk(ast.parse(Path('app/skyclock.py').read_text('utf-8'))) if isinstance(n,ast.Import) for a in n.names}|{n.module.split('.')[0] for n in ast.walk(ast.parse(Path('app/skyclock.py').read_text('utf-8'))) if isinstance(n,ast.ImportFrom)};check('nothing but the standard library',names<=set(sys.stdlib_module_names),names)
cost=[]
for k in range(100):t0=time.perf_counter();sky.where(at(2026,12,23,0,k%60),*MUMBAI);sky.moon(at(2026,12,23,0,k%60),*MUMBAI);sky.times(D(2026,12,23),*MUMBAI,IST);cost.append((time.perf_counter()-t0)*1000)
check('one whole look at the sky costs less than 2 ms',sorted(cost)[20]<2,sorted(cost)[20])   # The quicker ones, because other tests may run beside this one.

# Holidays
import holidays as H
got=H.table(2026,2028);of=lambda c,y:{(n,d) for d,n,_ in got[c][str(y)]};on=lambda c,y,name:[d for d,n,_ in got[c][str(y)] if n==name]
def has(c,y,text):
    """Lines of '12-25 Christmas' that the table must have."""
    want=[(a.strip()[6:],f'{y}-{a.strip()[:5]}') for a in text.split(',')];return [w for w in want if w not in of(c,y)]
check('nine countries, three years each',set(got)>={'IN','US','GB','DE','FR','AU','CA','SG','AE'} and all(list(v)==['2026','2027','2028'] for v in got.values()),{k:list(v) for k,v in got.items()})
# Easter: published dates over 80 years, and the two edges of the rule.
E=dict(zip(range(2015,2031),'04-05 03-27 04-16 04-01 04-21 04-12 04-04 04-17 04-09 03-31 04-20 04-05 03-28 04-16 04-01 04-21'.split()));E.update({1954:'04-18',1981:'04-19',2000:'04-23',2008:'03-23',2011:'04-24',2038:'04-25',2076:'04-19'});wrong=[(y,d) for y,d in E.items() if H.easter(y)!=D.fromisoformat(f'{y}-{d}')];check('Easter in 23 known years',not wrong,wrong)
# India: the lists of the central government for 2026 and 2027.
miss=has('IN',2026,'01-26 Republic Day,03-04 Holi,03-21 Eid al-Fitr,03-26 Ram Navami,03-31 Mahavir Jayanti,04-03 Good Friday,05-01 Buddha Purnima,05-27 Eid al-Adha,06-26 Muharram,08-15 Independence Day,08-26 Milad-un-Nabi,09-04 Janmashtami,10-02 Gandhi Jayanti,10-20 Dussehra,11-08 Diwali,11-24 Guru Nanak Jayanti,12-25 Christmas');check('India 2026 as in the government list',not miss,miss)
miss=has('IN',2027,"01-26 Republic Day,03-10 Eid al-Fitr,03-23 Holi,03-26 Good Friday,04-15 Ram Navami,04-19 Mahavir Jayanti,05-17 Eid al-Adha,05-20 Buddha Purnima,06-16 Muharram,08-15 Independence Day,08-15 Milad-un-Nabi,08-25 Janmashtami,10-02 Gandhi Jayanti,10-09 Dussehra,10-29 Diwali,11-14 Guru Nanak Jayanti,12-25 Christmas,03-06 Maha Shivaratri,04-07 Ugadi and Gudi Padwa,04-14 Tamil New Year,08-17 Raksha Bandhan,09-04 Ganesh Chaturthi,09-12 Onam,01-15 Pongal,01-14 Makar Sankranti");check('India 2027 as in the government list',not miss,miss)
# The same rules on the years before, with the days India really kept.
past=dict(diwali='2015-11-11 2016-10-30 2017-10-19 2018-11-07 2019-10-27 2020-11-14 2021-11-04 2022-10-24 2023-11-12 2024-10-31 2025-10-20',holi='2015-03-06 2016-03-24 2017-03-13 2018-03-02 2019-03-21 2020-03-10 2021-03-29 2022-03-18 2023-03-08 2024-03-25 2025-03-14',
 dussehra='2015-10-22 2016-10-11 2017-09-30 2018-10-19 2019-10-08 2020-10-25 2021-10-15 2022-10-05 2023-10-24 2024-10-12 2025-10-02',janmashtami='2019-08-24 2020-08-12 2021-08-30 2022-08-19 2023-09-07 2024-08-26 2025-08-16',shivaratri='2019-03-04 2020-02-21 2021-03-11 2022-03-01 2023-02-18 2024-03-08 2025-02-26',
 nanak='2019-11-12 2020-11-30 2021-11-19 2022-11-08 2023-11-27 2024-11-15 2025-11-05',ugadi='2019-04-06 2020-03-25 2021-04-13 2022-04-02 2023-03-22 2024-04-09 2025-03-30',ganesh='2019-09-02 2020-08-22 2021-09-10 2022-08-31 2023-09-19 2024-09-07 2025-08-27',navami='2020-04-02 2021-04-21 2022-04-10 2023-03-30 2024-04-17 2025-04-06',
 buddha='2019-05-18 2020-05-07 2021-05-26 2022-05-16 2023-05-05 2024-05-23 2025-05-12',mahavir='2019-04-17 2020-04-06 2021-04-25 2022-04-14 2023-04-04 2024-04-21 2025-04-10')
wrong=[(k,d,str(H.HINDU[k](int(d[:4])))) for k,v in past.items() for d in v.split() if str(H.HINDU[k](int(d[:4])))!=d];n=sum(len(v.split()) for v in past.values());check(f'{n} festival days of 2015 to 2025, worked out from sun and moon alone',not wrong,wrong)
# Islamic months: by calculation in Mecca, as printed in the Umm al-Qura calendar, and as published for 2027 and 2028.
wrong=[(d,str(H.hijri(q,10,1))) for q,d in zip(range(1436,1450),'2015-07-17 2016-07-06 2017-06-25 2018-06-15 2019-06-04 2020-05-24 2021-05-13 2022-05-02 2023-04-21 2024-04-10 2025-03-30 2026-03-20 2027-03-09 2028-02-26'.split()) if str(H.hijri(q,10,1))!=d];check('Eid al-Fitr of 14 years in the calendar of Mecca',not wrong,wrong)
ok=True
for where in ('AE','SG'):
    first=[H.hijri(q,m,1,where) for q in range(1446,1452) for m in range(1,13)];ok&=all((b-a).days in (29,30) for a,b in zip(first,first[1:]))
check('six years of months follow each other, 29 or 30 days long',ok);check('in 2030 Ramadan ends once, in 2033 it does so twice',(len(H.islamic(2030,10,1,'AE')),len(H.islamic(2033,10,1,'AE')))==(1,2),(H.islamic(2030,10,1,'AE'),H.islamic(2033,10,1,'AE')))
miss=has('AE',2026,"01-01 New Year's Day,03-20 Eid al-Fitr,05-26 Arafat Day,05-27 Eid al-Adha,06-16 Islamic New Year,08-25 Prophet's Birthday,12-02 National Day")+has('AE',2027,"03-09 Eid al-Fitr,05-15 Arafat Day,05-16 Eid al-Adha,06-06 Islamic New Year,08-14 Prophet's Birthday,12-02 National Day")+has('AE',2028,'02-26 Eid al-Fitr,05-04 Arafat Day,05-05 Eid al-Adha,05-25 Islamic New Year');check('United Arab Emirates as expected there',not miss,miss)
# Singapore: the lists of the Ministry of Manpower. Nothing else may be in them.
sg={2026:"01-01 New Year's Day,02-17 Chinese New Year,02-18 Chinese New Year (second day),03-21 Hari Raya Puasa,04-03 Good Friday,05-01 Labour Day,05-27 Hari Raya Haji,05-31 Vesak Day,06-01 Vesak Day (observed),08-09 National Day,08-10 National Day (observed),11-08 Deepavali,11-09 Deepavali (observed),12-25 Christmas",
 2027:"01-01 New Year's Day,02-06 Chinese New Year,02-07 Chinese New Year (second day),02-08 Chinese New Year (observed),03-10 Hari Raya Puasa,03-26 Good Friday,05-01 Labour Day,05-17 Hari Raya Haji,05-20 Vesak Day,08-09 National Day,10-28 Deepavali,12-25 Christmas"}
for y,text in sg.items():check(f'Singapore {y} exactly as published',not has('SG',y,text) and len(got['SG'][str(y)])==text.count(',')+1,(has('SG',y,text),got['SG'][str(y)]))
wrong=[(y,d) for y,d in zip(range(2013,2027),'11-02 10-22 11-10 10-29 10-18 11-06 10-27 11-14 11-04 10-24 11-12 10-31 10-20 11-08'.split()) if str(H.deepavali(y))!=f'{y}-{d}'];check('Deepavali in Singapore in 14 known years',not wrong,wrong)
wrong=[(y,d) for y,d in zip(range(2018,2028),'05-29 05-19 05-07 05-26 05-15 06-02 05-22 05-12 05-31 05-20'.split()) if str(H.vesak(y))!=f'{y}-{d}'];check('Vesak Day in 10 known years',not wrong,wrong)
wrong=[(y,d) for y,d in zip(range(2015,2035),'02-19 02-08 01-28 02-16 02-05 01-25 02-12 02-01 01-22 02-10 01-29 02-17 02-06 01-26 02-13 02-03 01-23 02-11 01-31 02-19'.split()) if str(H.chinese(y,1,1))!=f'{y}-{d}'];check('Chinese New Year in 20 known years',not wrong,wrong)
# United States, United Kingdom, Germany, France, Australia, Canada: rules by law.
miss=has('US',2026,"01-01 New Year's Day,01-19 Martin Luther King Jr. Day,02-16 Presidents' Day,05-25 Memorial Day,06-19 Juneteenth,07-03 Independence Day (observed),07-04 Independence Day,09-07 Labor Day,10-12 Columbus Day,11-11 Veterans Day,11-26 Thanksgiving,12-25 Christmas")+has('US',2027,"01-18 Martin Luther King Jr. Day,02-15 Presidents' Day,05-31 Memorial Day,06-18 Juneteenth (observed),06-19 Juneteenth,07-04 Independence Day,07-05 Independence Day (observed),09-06 Labor Day,10-11 Columbus Day,11-11 Veterans Day,11-25 Thanksgiving,12-24 Christmas (observed),12-25 Christmas,12-31 New Year's Day (observed)")+has('US',2028,"01-01 New Year's Day,01-17 Martin Luther King Jr. Day,02-21 Presidents' Day,05-29 Memorial Day,06-19 Juneteenth,07-04 Independence Day,09-04 Labor Day,10-09 Columbus Day,11-10 Veterans Day (observed),11-11 Veterans Day,11-23 Thanksgiving,12-25 Christmas");check('United States',not miss,miss)
miss=has('GB',2026,"01-01 New Year's Day,04-03 Good Friday,04-06 Easter Monday (not in Scotland),05-04 Early May bank holiday,05-25 Spring bank holiday,08-31 Summer bank holiday (not in Scotland),12-25 Christmas,12-26 Boxing Day,12-28 Boxing Day (substitute day)")+has('GB',2027,"03-26 Good Friday,03-29 Easter Monday (not in Scotland),05-03 Early May bank holiday,05-31 Spring bank holiday,07-12 Battle of the Boyne (Northern Ireland),08-30 Summer bank holiday (not in Scotland),12-27 Christmas (substitute day),12-28 Boxing Day (substitute day)")+has('GB',2028,"01-03 New Year's Day (substitute day),01-04 2 January (Scotland substitute day),03-17 St Patrick's Day (Northern Ireland),04-14 Good Friday,04-17 Easter Monday (not in Scotland),05-01 Early May bank holiday,05-29 Spring bank holiday,07-12 Battle of the Boyne (Northern Ireland),08-07 Summer bank holiday (Scotland),08-28 Summer bank holiday (not in Scotland),11-30 St Andrew's Day (Scotland),12-25 Christmas,12-26 Boxing Day");check('United Kingdom, with its substitute days',not miss,miss);later=H.table(2033,2034)['GB'];check('also when the year begins on a weekend',[[d[5:] for d,n,_ in later[y] if 'substitute' in n and d[5:7]=='01'] for y in ('2033','2034')]==[['01-03','01-04'],['01-02']],later)
miss=has('DE',2026,"01-01 New Year's Day,04-03 Good Friday,04-06 Easter Monday,05-01 Labour Day,05-14 Ascension Day,05-25 Whit Monday,10-03 German Unity Day,12-25 Christmas,12-26 Second Day of Christmas")+has('DE',2027,'03-26 Good Friday,03-29 Easter Monday,05-06 Ascension Day,05-17 Whit Monday,05-27 Corpus Christi (some states)')+has('DE',2028,'04-14 Good Friday,04-17 Easter Monday,05-25 Ascension Day,06-05 Whit Monday,06-15 Corpus Christi (some states)');check('Germany',not miss,miss)
miss=has('FR',2026,"01-01 New Year's Day,04-06 Easter Monday,05-01 Labour Day,05-08 Victory in Europe Day,05-14 Ascension Day,05-25 Whit Monday,07-14 Bastille Day,08-15 Assumption Day,11-01 All Saints' Day,11-11 Armistice Day,12-25 Christmas")+has('FR',2028,'04-17 Easter Monday,05-25 Ascension Day,06-05 Whit Monday');check('France',not miss,miss)
miss=has('AU',2026,"01-01 New Year's Day,01-26 Australia Day,04-03 Good Friday,04-06 Easter Monday,04-25 Anzac Day,06-08 King's Birthday (most states),12-25 Christmas,12-26 Boxing Day,12-28 Boxing Day (extra day)")+has('AU',2027,"01-26 Australia Day,03-26 Good Friday,03-29 Easter Monday,04-25 Anzac Day,06-14 King's Birthday (most states),12-25 Christmas,12-27 Christmas (extra day),12-28 Boxing Day (extra day)")+has('AU',2028,"01-03 New Year's Day (extra day),01-26 Australia Day,04-14 Good Friday,06-12 King's Birthday (most states)");check('Australia',not miss,miss)
miss=has('CA',2026,"01-01 New Year's Day,02-16 Family Day (most provinces),04-03 Good Friday,05-18 Victoria Day,07-01 Canada Day,09-07 Labour Day,09-30 National Day for Truth and Reconciliation,10-12 Thanksgiving,11-11 Remembrance Day,12-25 Christmas,12-26 Boxing Day")+has('CA',2027,'05-24 Victoria Day,09-06 Labour Day,10-11 Thanksgiving')+has('CA',2028,'02-21 Family Day (most provinces),05-22 Victoria Day,08-07 Civic Holiday (most provinces),09-04 Labour Day,10-09 Thanksgiving');check('Canada',not miss,miss)
# What is sure and what is not.
sure={(c,y,n):s for c,v in got.items() for y,rows in v.items() for d,n,s in rows};moves=('Eid','Hari Raya','Muharram','Milad','Arafat','Islamic',"Prophet's",'Diwali','Deepavali','Holi','Vesak','Buddha','Dussehra','Janmashtami','Onam','Pongal','Makar','Ugadi','Ram Navami','Guru Nanak','Mahavir','Ganesh','Raksha','Maha Shivaratri')
wrong=[k for k,s in sure.items() if k[2].startswith(moves)==bool(s) and k[2]!='National Day (second day)'];check('days that follow a sighting or a yearly announcement are marked, no others',not wrong,wrong);check('the extra day of a day that may move may move too',all(s==0 for k,s in sure.items() if k[0]=='SG' and k[2] in ('Vesak Day (observed)','Deepavali (observed)')))
rows=[(c,y,*r) for c,v in got.items() for y,a in v.items() for r in a];check('every row is a day of its year, a name and 1 or 0',all(D.fromisoformat(d).year==int(y) and n==n.strip() and 0<len(n)<=55 and s in (0,1) for c,y,d,n,s in rows),rows[:3])
check('in the order of the year, nothing twice',all(a==sorted(a,key=lambda r:r[0]) and len({n for _,n,_ in a})==len(a) for v in got.values() for a in v.values()),[(c,y,[n for _,n,_ in a if [m for _,m,_ in a].count(n)>1]) for c,v in got.items() for y,a in v.items() if len({n for _,n,_ in a})!=len(a)])
check('names are plain: no dashes, no "day off"',not [n for *_,n,_ in rows if re.search('[\u2012-\u2015\u2212]|day off',n,re.I) or not n.isascii()],[n for *_,n,_ in rows if not n.isascii()])
kept=json.loads(Path('app/holidays.json').read_text('utf-8'));check('the file in the app is what the script makes',kept==json.loads(json.dumps(got)),'run: python build/holidays.py 2026 2028');check('and it is small',Path('app/holidays.json').stat().st_size<40000,Path('app/holidays.json').stat().st_size)
print('\n'+(f'{len(bad)} failed' if bad else 'all good'));sys.exit(bool(bad))
