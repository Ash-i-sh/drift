"""Offline tests for downloads, limits, conversion and the phone page. Only temporary files are used."""
import io,sys,unittest
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import dt,json,os,time,defaults
import bridge,convert,downloads,handy,limits,meet,phone
from urllib.error import HTTPError
class Files(unittest.TestCase):
    def test_download_names(self):
        for path,names,want in (('C:/d/Unconfirmed 48151.crdownload',(),''),('C:/d/film.mp4.crdownload',(),'film.mp4'),('C:/d/Report.a1B2c3D4.pdf.part',('Report.pdf',),'Report.pdf'),('C:/d/notes.part',(),'notes')):self.assertEqual(downloads.title(path,names),want)
    def test_download_report(self):
        a=downloads.Item('x','big.iso',5e8,2e9);a.pace=5e7;self.assertEqual(downloads.report([a]),('big.iso','500.0 MB of 2.00 GB  ·  50.0 MB/s  ·  30 s left',.25))
        b=downloads.Item('y','',1e6);self.assertEqual(downloads.report([b]),('New download','1.0 MB',-1));self.assertEqual(downloads.report([a,b])[0],'2 downloads');self.assertEqual(downloads.report([a,b])[2],-1)
    def test_phone_names(self):
        self.assertEqual([phone.clean(a) for a in ('../../x.txt','C:\\a\\b.dll','CON.txt','a<b>|c?.png')],['x.txt','b.dll','File CON.txt','a_b__c_.png']);self.assertLessEqual(len(phone.clean('a'*400+'.jpeg')),140)
        with TemporaryDirectory() as d:
            (Path(d)/'a.txt').touch();self.assertEqual(phone.free(d,'a.txt').name,'a (2).txt')
    def test_phone_code_is_the_same_every_time(self):
        rows=phone.qr('http://192.168.1.23:49733/aBcDeFgHiJkL');n=len(rows);self.assertEqual(n,29);self.assertTrue(all(len(r)==n for r in rows));self.assertEqual([rows[r][c] for r,c in ((0,0),(1,1),(3,3),(7,7),(n-8,8))],[True,False,True,False,True])
        with self.assertRaises(ValueError):phone.qr('x'*200)
    def test_convert_keeps_originals(self):
        from PySide6.QtGui import QImage,QColor
        with TemporaryDirectory() as d:
            p=Path(d)/'a.png';im=QImage(120,80,QImage.Format_RGB32);im.fill(QColor('#4477aa'));im.save(str(p));before=p.read_bytes()
            made,text=convert.run('jpg',[str(p)]);self.assertEqual((Path(made[0]).name,text,p.read_bytes()),('a.jpg','1 photo saved as JPG',before));made,_=convert.run('pdf',[str(p)]);self.assertTrue(Path(made[0]).read_bytes().startswith(b'%PDF-1.4'))
            self.assertEqual([k for k,_ in convert.choices([str(p),d])],['jpg','png','webp','small','pdf']);(Path(d)/'bad.jpg').write_bytes(b'nothing')
            with self.assertRaises(bridge.Missing):convert.run('png',[str(Path(d)/'bad.jpg')])
class Limits(unittest.TestCase):
    def test_codex(self):
        with TemporaryDirectory() as d:
            now=time.time();day=Path(d)/'sessions'/f'{dt.date.today():%Y/%m/%d}';day.mkdir(parents=True);row=lambda used,at,reset:json.dumps(dict(timestamp=dt.datetime.fromtimestamp(at,dt.timezone.utc).isoformat().replace('+00:00','Z'),payload=dict(type='token_count',rate_limits=dict(primary=dict(used_percent=used,window_minutes=300,resets_at=reset),secondary=dict(used_percent=9,window_minutes=10080,resets_at=now+9e4)))))
            (day/'a.jsonl').write_text(row(12,now-900,now+50)+'\n'+row(35,now-60,now+50)+'\n{"rate_limits"');(day/'b.jsonl').write_text(row(5,now-3000,now+50)+'\n')
            self.assertEqual([(a['name'],a['used']) for a in limits.codex(d,now)],[('5 hours',35),('Week',9)]);self.assertEqual(limits.codex(d,now+60)[0]['used'],0);self.assertEqual(limits.codex(Path(d)/'none'),[])
    def test_claude(self):
        now=time.time();iso=lambda t:dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat()
        with TemporaryDirectory() as d:
            p=Path(d)/'a.json';save=lambda age:p.write_text(json.dumps(dict(cachedUsageUtilization=dict(fetchedAtMs=(now-age)*1000,utilization=dict(five_hour=dict(utilization=40,resets_at=iso(now+600)),seven_day=dict(utilization=70,resets_at=iso(now+9000)))))))
            save(60);self.assertEqual([a['used'] for a in limits.claude(None,p,now)],[40,70]);save(6*3600);self.assertEqual([a['name'] for a in limits.claude(None,p,now)],['Week']);save(25*86400);self.assertEqual(limits.claude(None,p,now),[])
            self.assertEqual(limits.claude((now,dict(five_hour=dict(used_percentage=3,resets_at=now+5))),p,now)[0]['used'],3)
    def test_reset_words(self):
        now=dt.datetime(2026,12,14,12).timestamp();self.assertEqual(limits.left(now+1800,now,defaults),'resets in 30 min');self.assertEqual(limits.left(now-5,now,defaults),'')
    def test_status_line_is_never_taken_over(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'settings.json';p.write_text(json.dumps(dict(model='opus')));limits.link(True,p);self.assertTrue(limits.linked(p));limits.link(False,p);self.assertEqual(json.loads(p.read_text()),dict(model='opus'))
            mine=dict(statusLine=dict(type='command',command='~/mine.sh'));p.write_text(json.dumps(mine))
            with self.assertRaises(PermissionError):limits.link(True,p)
            limits.link(False,p);self.assertEqual(json.loads(p.read_text()),mine)
class Fetch(unittest.TestCase):
    def reply(self,body,url='https://c.example/a.ics',tag='"1"'):
        r=io.BytesIO(body);r.url=url;r.headers={'ETag':tag};return r
    def test_calendar_answers(self):
        now=dt.datetime(2026,12,14,9,tzinfo=dt.timezone.utc).timestamp();u='https://c.example/a.ics';body=b'BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:1\r\nDTSTART:20261214T100000Z\r\nSUMMARY:Plan\r\nEND:VEVENT\r\nEND:VCALENDAR'
        with patch('urllib.request.urlopen',return_value=self.reply(body)):rows,kept=meet.fetch([u],{},now)
        self.assertEqual([a['title'] for a in rows],['Plan'])
        with patch('urllib.request.urlopen',side_effect=HTTPError(u,304,'',{},None)):self.assertEqual(len(meet.fetch([u],kept,now)[0]),1)
        for bad in (self.reply(b'<html>sign in'),self.reply(body,'http://c.example/a.ics')):
            with patch('urllib.request.urlopen',return_value=bad),self.assertRaises(ValueError):meet.fetch([u],{},now)
        with patch('urllib.request.urlopen',side_effect=HTTPError(u,404,'',{},None)),self.assertRaises(ValueError) as ex:meet.fetch([u],{},now)
        self.assertNotIn(u,str(ex.exception))
class Words(unittest.TestCase):
    def test_prompter_pace(self):
        t=handy.Prompter(dict(script='one two three four five six',promptSize=20,promptRate=60));t.lines=['one two three','four five six'];self.assertAlmostEqual(t.pace(),2*t.tall/6)
        t.play();self.assertTrue(t.playing);t.at=t.full();t.move();self.assertFalse(t.playing);t.play();self.assertEqual(t.at,0)
    def test_device_kinds(self):
        self.assertEqual([bridge.guess(a) for a in ('AirPods Pro','MX Master 3S','Keychron Keyboard','Xbox Wireless Controller','Thing')],['Music','Mouse','Keyboard','Play pad','Devices'])
if __name__=='__main__':unittest.main()
