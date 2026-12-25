"""Calendar files: time zones, repeats, changes to one date, and which links may be opened."""
import io,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import dt,time
import meet
def ics(*events,zones=''):return 'BEGIN:VCALENDAR\r\nVERSION:2.0\r\n'+zones+''.join('BEGIN:VEVENT\r\n'+e.strip().replace('\n','\r\n')+'\r\nEND:VEVENT\r\n' for e in events)+'END:VCALENDAR\r\n'
utc=lambda *a:dt.datetime(*a,tzinfo=dt.timezone.utc).timestamp()
def starts(text,a,b):return [dt.datetime.fromtimestamp(r['start'],dt.timezone.utc).strftime('%m-%d %H:%M') for r in meet.parse(text,a,b)]
class Calendar(unittest.TestCase):
    def test_zones(self):
        rows=ics('UID:1\nDTSTART;TZID=Asia/Kolkata:20261215T103000\nDTEND;TZID=Asia/Kolkata:20261215T110000\nSUMMARY:Stand-up','UID:2\nDTSTART;TZID=India Standard Time:20261215T120000\nSUMMARY:Outlook name','UID:3\nDTSTART:20261215T090000Z\nSUMMARY:Plain UTC')
        self.assertEqual(starts(rows,utc(2026,12,15),utc(2026,12,16)),['12-15 05:00','12-15 06:30','12-15 09:00'])
    def test_zone_rules_inside_the_file(self):
        zone='''BEGIN:VTIMEZONE
TZID:Customized Time Zone
BEGIN:STANDARD
DTSTART:16010101T030000
TZOFFSETFROM:+0200
TZOFFSETTO:+0100
RRULE:FREQ=YEARLY;BYDAY=-1SU;BYMONTH=10
END:STANDARD
BEGIN:DAYLIGHT
DTSTART:16010101T020000
TZOFFSETFROM:+0100
TZOFFSETTO:+0200
RRULE:FREQ=YEARLY;BYDAY=-1SU;BYMONTH=3
END:DAYLIGHT
END:VTIMEZONE
'''.replace('\n','\r\n')
        one=ics('UID:1\nDTSTART;TZID=Customized Time Zone:20260715T100000\nSUMMARY:Summer','UID:2\nDTSTART;TZID=Customized Time Zone:20261215T100000\nSUMMARY:Winter',zones=zone)
        self.assertEqual(starts(one,utc(2026,7,1),utc(2026,12,31)),['07-15 08:00','12-15 09:00'])
    def test_clock_change_keeps_the_local_time(self):
        text=ics('UID:1\nDTSTART;TZID=Europe/Berlin:20260302T090000\nDTEND;TZID=Europe/Berlin:20260302T093000\nRRULE:FREQ=WEEKLY;BYDAY=MO\nSUMMARY:Weekly')
        self.assertEqual(starts(text,utc(2026,3,22),utc(2026,4,7)),['03-23 08:00','03-30 07:00','04-06 07:00'])
    def test_repeats(self):
        for rule,first,want in (('FREQ=WEEKLY;BYDAY=MO,WE,FR','20261207T100000Z',['12-14','12-16','12-18']),('FREQ=WEEKLY;INTERVAL=2;BYDAY=TU','20261201T100000Z',['12-15']),('FREQ=DAILY;COUNT=10','20261206T100000Z',['12-14','12-15']),
            ('FREQ=DAILY;UNTIL=20261215T235959Z','20261201T100000Z',['12-14','12-15']),('FREQ=MONTHLY;BYDAY=3TU','20260120T100000Z',['12-15']),('FREQ=MONTHLY;BYMONTHDAY=-15','20260117T100000Z',['12-17']),
            ('FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-12','20260115T100000Z',['12-16']),('FREQ=YEARLY','20201217T100000Z',['12-17']),('FREQ=MONTHLY','20260331T100000Z',[]),('FREQ=DAILY;BYDAY=MO,TU,WE,TH,FR','20200101T100000Z',['12-14','12-15','12-16','12-17','12-18'])):
            got=[a[:5] for a in starts(ics(f'UID:1\nDTSTART:{first}\nRRULE:{rule}\nSUMMARY:x'),utc(2026,12,14),utc(2026,12,20))];self.assertEqual(got,want,rule)
    def test_one_date_moved_cancelled_or_left_out(self):
        text=ics('UID:1\nDTSTART:20261214T100000Z\nDTEND:20261214T103000Z\nRRULE:FREQ=DAILY\nEXDATE:20261216T100000Z\nSUMMARY:Daily','UID:1\nRECURRENCE-ID:20261215T100000Z\nDTSTART:20261215T140000Z\nDTEND:20261215T143000Z\nSUMMARY:Daily, later','UID:1\nRECURRENCE-ID:20261217T100000Z\nDTSTART:20261217T100000Z\nSTATUS:CANCELLED\nSUMMARY:Daily')
        self.assertEqual(starts(text,utc(2026,12,14),utc(2026,12,18,23)),['12-14 10:00','12-15 14:00','12-18 10:00'])
    def test_all_day_and_broken_entries_are_skipped(self):
        self.assertEqual(meet.parse(ics('UID:1\nDTSTART;VALUE=DATE:20261215\nSUMMARY:Holiday','UID:2\nDTSTART:2026121\nSUMMARY:Broken','UID:3\nDTSTART:20261215T990000Z\nSUMMARY:Broken'),utc(2026,12,14),utc(2026,12,18)),[])
    def test_folded_lines_and_reminders(self):
        text=ics('UID:1\nDTSTART:20261215T100000Z\nDURATION:PT45M\nSUMMARY:Plan\\, part 1\nDESCRIPTION:Join here: https://us02web.zoom.us/j/8123\n 4567?pwd=abc\\nThanks\nBEGIN:VALARM\nDESCRIPTION:Reminder\nEND:VALARM')
        a=meet.parse(text,utc(2026,12,14),utc(2026,12,18))[0];self.assertEqual((a['title'],a['room'],a['link'],a['end']-a['start']),('Plan, part 1','Zoom','https://us02web.zoom.us/j/81234567?pwd=abc',2700))
    def test_only_meeting_services_are_opened(self):
        for text,name in (('https://meet.google.com/abc-defg-hij','Google Meet'),('<https://teams.microsoft.com/l/meetup-join/19%3ameeting>','Teams'),('https://eur01.safelinks.protection.outlook.com/ap/t-1/?url=https%3A%2F%2Fteams.microsoft.com%2Fl%2Fmeetup-join%2F19&data=1','Teams'),('https://acme.webex.com/meet/sam','Webex'),
            ('https://evil.example/zoom.us/j/1',''),('https://zoom.us.evil.example/j/1',''),('https://meet.google.com@evil.example/abc',''),('http://zoom.us/j/1',''),('https://zoom.us/pricing','')):
            self.assertEqual(meet.room(text)[0],name,text)
    def test_links(self):
        self.assertEqual(meet.links('webcal://p1.icloud.com/a\n https://calendar.google.com/x/basic.ics http://plain.example/a.ics'),['https://p1.icloud.com/a','https://calendar.google.com/x/basic.ics'])
    def test_speed(self):
        text=ics(*[f'UID:{n}\nDTSTART:20{10+n%16}0{1+n%9}10T100000Z\nSUMMARY:Old {n}\nDESCRIPTION:'+'x'*300 for n in range(9000)],*[f'UID:r{n}\nDTSTART;TZID=Asia/Kolkata:20150105T100000\nRRULE:FREQ=WEEKLY;BYDAY=MO\nSUMMARY:R{n}' for n in range(40)])
        t=time.perf_counter();rows=meet.parse(text,utc(2026,12,14),utc(2026,12,22));self.assertGreater(len(rows),39);self.assertLess(time.perf_counter()-t,2.5)
D=dt.date;here=lambda *a:dt.datetime(*a).timestamp()
class AllDay(unittest.TestCase):
    """Entries without a time: holidays, birthdays, leave. Their dates mean the date itself, in every time zone."""
    def days(self,*events,a=(2026,12,14),b=(2026,12,31)):return meet.whole(ics(*events),here(*a),here(*b))
    def test_one_day_and_several(self):
        self.assertEqual(self.days('UID:1\nDTSTART;VALUE=DATE:20261225\nDTEND;VALUE=DATE:20261226\nSUMMARY:Christmas','UID:2\nDTSTART;VALUE=DATE:20261228\nDTEND;VALUE=DATE:20270102\nSUMMARY:Office closed','UID:3\nDTSTART;VALUE=DATE:20261220\nSUMMARY:Fourth Advent','UID:4\nDTSTART;VALUE=DATE:20261216\nDURATION:P2D\nSUMMARY:Offsite','UID:5\nDTSTART;VALUE=DATE:20261217\nDTEND;VALUE=DATE:20261217\nSUMMARY:Same day','UID:6\nDTSTART:20261218\nDURATION:P1W\nSUMMARY:No kind given'),
            [(D(2026,12,16),D(2026,12,17),'Offsite'),(D(2026,12,17),D(2026,12,17),'Same day'),(D(2026,12,18),D(2026,12,24),'No kind given'),(D(2026,12,20),D(2026,12,20),'Fourth Advent'),(D(2026,12,25),D(2026,12,25),'Christmas'),(D(2026,12,28),D(2027,1,1),'Office closed')])
    def test_an_entry_is_a_meeting_or_a_day_never_both(self):
        rows=('UID:1\nDTSTART:20261215T100000Z\nDTEND:20261215T110000Z\nSUMMARY:Timed','UID:2\nDTSTART;VALUE=DATE:20261215\nSUMMARY:Whole');self.assertEqual([c for _,_,c in self.days(*rows)],['Whole']);self.assertEqual([a['title'] for a in meet.parse(ics(*rows),here(2026,12,14),here(2026,12,31))],['Timed'])
    def test_edges_of_the_time_asked_for(self):
        row=lambda n,a,b:f'UID:{n}\nDTSTART;VALUE=DATE:{a}\nDTEND;VALUE=DATE:{b}\nSUMMARY:{n}'
        got=meet.whole(ics(row('ended yesterday','20261210','20261214'),row('ends today','20261210','20261215'),row('since summer','20260601','20270101'),row('starts on the last day','20261216','20261218'),row('starts after it','20261217','20261218')),here(2026,12,14,15,30),here(2026,12,16,9))
        self.assertEqual([c for _,_,c in got],['since summer','ends today','starts on the last day'])
    def test_repeats(self):
        for rule,first,want in (('FREQ=YEARLY','19901224',['12-24']),('FREQ=YEARLY;COUNT=3','20201224',[]),('FREQ=WEEKLY;BYDAY=FR','20200103',['12-18','12-25']),('FREQ=DAILY;UNTIL=20261216','20261201',['12-14','12-15','12-16']),('FREQ=DAILY;UNTIL=20261216T000000Z','20261201',['12-14','12-15','12-16']),('FREQ=MONTHLY;BYMONTHDAY=-1','20260131',['12-31']),('FREQ=YEARLY;BYMONTH=12;BYDAY=3MO','20201221',['12-21'])):
            self.assertEqual([a.strftime('%m-%d') for a,_,_ in self.days(f'UID:1\nDTSTART;VALUE=DATE:{first}\nRRULE:{rule}\nSUMMARY:x')],want,rule)
        leap='UID:1\nDTSTART;VALUE=DATE:20240229\nRRULE:FREQ=YEARLY\nSUMMARY:Birthday';self.assertEqual(self.days(leap,a=(2025,1,1),b=(2028,12,31)),[(D(2028,2,29),D(2028,2,29),'Birthday')])
        self.assertEqual(self.days('UID:1\nDTSTART;VALUE=DATE:20261205\nDTEND;VALUE=DATE:20261207\nRRULE:FREQ=WEEKLY\nSUMMARY:Weekend',a=(2026,12,13),b=(2026,12,19)),[(D(2026,12,12),D(2026,12,13),'Weekend'),(D(2026,12,19),D(2026,12,20),'Weekend')])
        self.assertEqual([a.day for a,_,_ in self.days('UID:1\nDTSTART;VALUE=DATE:20261215\nRDATE;VALUE=DATE:20261218,20261222\nSUMMARY:Market')],[15,18,22])
    def test_one_date_moved_cancelled_or_left_out(self):
        base='UID:1\nDTSTART;VALUE=DATE:20261214\nRRULE:FREQ=DAILY;COUNT=6\n'
        got=self.days(base+'EXDATE;VALUE=DATE:20261215\nEXDATE;TZID=Asia/Kolkata:20261219T000000\nSUMMARY:Duty','UID:1\nRECURRENCE-ID;VALUE=DATE:20261216\nDTSTART;VALUE=DATE:20261221\nSUMMARY:Duty, later','UID:1\nRECURRENCE-ID;VALUE=DATE:20261217\nDTSTART;VALUE=DATE:20261217\nSTATUS:CANCELLED\nSUMMARY:Duty','UID:1\nRECURRENCE-ID;VALUE=DATE:20261218\nDTSTART:20261218T100000Z\nSUMMARY:Duty with a time')
        self.assertEqual([(a.day,c) for a,_,c in got],[(14,'Duty'),(21,'Duty, later')])
        timed=('UID:2\nDTSTART:20261214T100000Z\nRRULE:FREQ=DAILY;COUNT=2\nSUMMARY:Class','UID:2\nRECURRENCE-ID:20261215T100000Z\nDTSTART;VALUE=DATE:20261215\nSUMMARY:Class trip');self.assertEqual(self.days(*timed),[(D(2026,12,15),D(2026,12,15),'Class trip')])
    def test_dates_before_1970_and_midnights_written_in_utc(self):
        self.assertEqual(self.days('UID:1\nDTSTART;VALUE=DATE:19650120\nRRULE:FREQ=YEARLY\nEXDATE:19650119T183000Z\nSUMMARY:Birthday',a=(2027,1,1),b=(2027,2,1)),[(D(2027,1,20),D(2027,1,20),'Birthday')])
        night=dt.datetime(2026,12,16).astimezone(dt.timezone.utc);self.assertEqual([a.day for a,_,_ in self.days(f'UID:1\nDTSTART;VALUE=DATE:20261214\nRRULE:FREQ=DAILY;UNTIL={night:%Y%m%dT%H%M%SZ}\nSUMMARY:x')],[14,15,16])
    def test_words_and_broken_entries(self):
        got=self.days('UID:1\nDTSTART;VALUE=DATE:20261215\nSUMMARY:Anna\\, Ben\n  and Cy\nBEGIN:VALARM\nDURATION:P9D\nSUMMARY:Alarm\nEND:VALARM','UID:2\nDTSTART;VALUE=DATE:20261216','UID:3\nDTSTART;VALUE=DATE:20261399\nSUMMARY:Broken','UID:4\nDTSTART;VALUE=DATE:2026121\nSUMMARY:Broken','UID:5\nDTSTART;VALUE=DATE:20261217\nDTEND;VALUE=DATE:soon\nSUMMARY:Broken end','UID:6\nDTSTART;VALUE=DATE:20261218\nSUMMARY:'+'x'*300)
        self.assertEqual([(a.day,c) for a,_,c in got],[(15,'Anna, Ben and Cy'),(16,'All day'),(17,'Broken end'),(18,'x'*120)])
        self.assertEqual(self.days('UID:1\nDTSTART;VALUE=DATE:20261225\nSUMMARY:Christmas','UID:2\nDTSTART;VALUE=DATE:20261225\nSUMMARY:Christmas'),[(D(2026,12,25),D(2026,12,25),'Christmas')])
    def test_speed(self):
        text=ics(*[f'UID:{n}\nDTSTART:20{10+n%16}0{1+n%9}10T100000Z\nSUMMARY:Old {n}\nDESCRIPTION:'+'x'*300 for n in range(9000)],*[f'UID:d{n}\nDTSTART;VALUE=DATE:20{10+n%16}0{1+n%9}10\nSUMMARY:Old day {n}' for n in range(3000)],*[f'UID:b{n}\nDTSTART;VALUE=DATE:19{50+n%50}0{1+n%9}10\nRRULE:FREQ=YEARLY\nSUMMARY:Birthday {n}' for n in range(200)])
        t=time.perf_counter();rows=meet.whole(text,here(2026,1,1),here(2027,12,31));self.assertEqual(len(rows),400);self.assertLess(time.perf_counter()-t,1.5)
class Kept(unittest.TestCase):
    """What the running app remembers about the calendars."""
    def setUp(self):
        self.d=TemporaryDirectory();self.addCleanup(self.d.cleanup);self.jobs=[]
        self.m=meet.Meetings(SimpleNamespace(o=dict(meetLead=0),path=Path(self.d.name)/'settings.json',job=lambda k,fn:self.jobs.append((k,fn))))
    def load(self,*files,now=None):
        """One round as Drift does it: tick asks, the job reads, got keeps."""
        def answer(ask,timeout):r=io.BytesIO(files[self.m.urls.index(ask.full_url)].encode());r.url=ask.full_url;r.headers={};return r
        self.m.urls=[f'https://c.example/{n}.ics' for n in range(len(files))];self.m.due=0;self.m.tick(now or time.time());k,fn=self.jobs.pop()
        with patch('urllib.request.urlopen',side_effect=answer):self.m.got(fn(),None)
        self.assertEqual((k,self.m.error),('meetings',''))
    def test_days_come_with_the_meetings(self):
        self.assertEqual(self.m.days,[]);now=dt.datetime.now();soon=(now+dt.timedelta(hours=2)).astimezone(dt.timezone.utc);day=lambda n:(now.date()+dt.timedelta(n));f=lambda n:day(n).strftime('%Y%m%d')
        one=ics(f'UID:1\nDTSTART:{soon:%Y%m%dT%H%M%SZ}\nSUMMARY:Team call',f'UID:2\nDTSTART;VALUE=DATE:{f(5)}\nSUMMARY:Holiday',f'UID:3\nDTSTART;VALUE=DATE:{f(200)}\nSUMMARY:Trip',f'UID:4\nDTSTART;VALUE=DATE:{now.year}0101\nSUMMARY:New year');two=ics(f'UID:9\nDTSTART;VALUE=DATE:{f(5)}\nSUMMARY:Holiday',f'UID:8\nDTSTART;VALUE=DATE:{f(1)}\nSUMMARY:Leave')
        self.load(one,two);self.assertEqual([a['title'] for a in self.m.rows],['Team call']);self.assertEqual(self.m.days,sorted({(D(now.year,1,1),D(now.year,1,1),'New year'),(day(1),day(1),'Leave'),(day(5),day(5),'Holiday'),(day(200),day(200),'Trip')}))
        was=self.m.days;self.m.got(None,OSError());self.assertEqual(self.m.days,was)   # No connection: the last answer stays.
        with patch('bridge.seal'):self.m.change('')
        self.assertEqual((self.m.rows,self.m.days),([],[]))
    def test_a_late_answer_for_an_old_link_is_ignored(self):
        self.m.urls=['https://c.example/new.ics'];self.m.got((['https://c.example/old.ics'],[dict(start=1,end=2,title='Old')],{},[(D(2026,12,25),D(2026,12,25),'Old')]),None);self.assertEqual((self.m.rows,self.m.days),([],[]))
    def test_keys(self):
        now=time.time();a,b,c=dict(start=now+60,end=now+660,title='Call',room='',link=''),dict(start=now+60,end=now+660,title='Other call',room='',link=''),dict(start=now+4000,end=now+4600,title='Call',room='',link='');self.m.rows=[a,b,c];keys=[self.m.key(r) for r in self.m.rows]
        self.assertEqual(len(set(keys)),3);self.assertTrue(all(k.startswith('m:') and k.isascii() and len(k)==12 for k in keys),keys);self.assertEqual([self.m.find(k) for k in keys],[a,b,c]);self.assertTrue(all(self.m.find(k) is r for k,r in zip(keys,self.m.rows)))
        self.assertEqual(self.m.key(dict(a,end=now+9999,link='https://x')),keys[0]);self.assertEqual(meet.Meetings.key(a),keys[0])   # Longer or with a link, it is the same meeting.
        for k in ('m:0000000000','',None,5,'Call'):self.assertIsNone(self.m.find(k))
        self.assertEqual(meet.Meetings.key(dict(start=1797998400.0,title='Team call')),meet.Meetings.key(dict(start=1797998400,title='Team call')))
    def test_the_same_meeting_in_two_calendars_is_one(self):
        at=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=3)).strftime('%Y%m%dT%H%M%SZ');plain=ics(f'UID:1\nDTSTART:{at}\nSUMMARY:Review');full=ics(f'UID:7\nDTSTART:{at}\nSUMMARY:Review\nLOCATION:https://meet.google.com/abc-defg-hij',f'UID:8\nDTSTART:{at}\nSUMMARY:Lunch')
        for files in ((plain,full),(full,plain)):
            self.load(*files);self.assertEqual(sorted((a['title'],a['room']) for a in self.m.rows),[('Lunch',''),('Review','Google Meet')]);self.assertEqual(len({self.m.key(a) for a in self.m.rows}),2);self.assertEqual([a['key'] for a in self.m.rows],[self.m.key(a) for a in self.m.rows])
if __name__=='__main__':unittest.main()
