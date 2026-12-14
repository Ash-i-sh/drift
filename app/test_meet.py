"""Calendar files: time zones, repeats, changes to one date, and which links may be opened."""
import sys,unittest
from pathlib import Path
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
if __name__=='__main__':unittest.main()
