"""Offline tests. The only AI logs used here are temporary synthetic fixtures."""
import os, unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from core import Timer,displays,archive,usage,clocktext,defaults,dt,Path,json,zipfile
import motion,relay,studio

class Behavior(unittest.TestCase):
    def test_countdown_suspension_and_extension(self):
        with patch('core.time.time',return_value=1000) as now:
            t=Timer();t.start(1500)
            now.return_value+=80;t.pause()
            now.return_value+=7200;t.extend()
            self.assertEqual(t.remaining(),1480)
            t.pause();now.return_value+=2000
            self.assertEqual(t.remaining(),0)
    def test_monitor_disconnect(self):
        monitors=['right','left']
        self.assertEqual(displays('Follow pointer',monitors,[],'right','left','right'),['left'])
        self.assertEqual(displays('Follow active window',monitors,[],'right','left','right'),['right'])
        self.assertEqual(displays('Custom',['right'],['left'],'right','right',None),['right'])
    def test_archive_preserves_duplicates_and_sources(self):
        with TemporaryDirectory() as d:
            base=Path(d)
            files=[base/k/'a.txt' for k in ('folder1','folder2')]
            for f in files:f.parent.mkdir();f.write_text(f.parent.name)
            archive(files,base/'result.zip')
            with zipfile.ZipFile(base/'result.zip') as z:
                self.assertEqual({z.read(k) for k in z.namelist()},{b'folder1',b'folder2'})
            with self.assertRaises(FileExistsError):archive(files,base/'result.zip')
            self.assertTrue(all(f.exists() for f in files))
    def test_daily_usage(self):
        with TemporaryDirectory() as d,patch.dict(os.environ,{'CODEX_HOME':str(Path(d)/'.codex')}):
            stamp=dt.datetime.now().astimezone().isoformat()
            for path,row in [('.claude/projects',{'message':{'id':'a','usage':{'input_tokens':8,'output_tokens':13}}}),
                ('.codex/sessions',{'payload':{'type':'token_count','info':{'total_token_usage':{'total_tokens':222},'last_token_usage':{'total_tokens':45}}}})]:
                folder=Path(d)/path;folder.mkdir(parents=True)
                entry=json.dumps(dict(row,timestamp=stamp))
                (folder/'case.jsonl').write_text(entry+'\n'+entry+'\n'+json.dumps(dict(row,timestamp='2020-01-01T09:00:00Z'))+'\n{')
            self.assertEqual(usage(Path(d)),[21,45])
    def test_time_formats(self):
        now=dt.datetime(2026,12,14,17,5,9);o=dict(defaults)
        self.assertEqual(clocktext(o,now),'17:05')
        self.assertEqual(clocktext(dict(o,seconds=True),now),'17:05:09')
        self.assertEqual(clocktext(dict(o,clock24=False),now),'5:05 PM')
        self.assertEqual(clocktext(dict(o,clock24=False,ampm=False,seconds=True),now),'5:05:09')
    def test_springs_arrive_and_stop(self):
        for kind in motion.presets:
            for bounce in ('None','Subtle','Playful'):
                s=motion.Spring(0,.01);s.to=100.;top=0
                for _ in range(400):s.step(1/60,kind,1,bounce);top=max(top,s.v)
                self.assertFalse(s.moving,kind);self.assertEqual(s.v,100);self.assertLess(top,150)
                if bounce=='None':self.assertLess(top,100.6)
    def test_cover_matching(self):
        self.assertEqual(studio.words('Leo - Naa Ready Video Song (4K) | Somebody'),['leo','naa','ready'])
        good=dict(trackName='Naa Ready (From "Leo")',collectionName='Leo',artistName='Anirudh')
        self.assertEqual(studio.match(['leo','naa','ready'],good),1)
        self.assertLess(studio.match(['another','tune','entirely'],good),.6)
    def test_no_method_hides_another(self):
        """Python says nothing when a class has two methods with one name. The second one wins, and whoever calls the first gets an error on screen."""
        import ast
        from collections import Counter
        for f in sorted(Path(__file__).parent.glob('*.py')):
            for c in ast.walk(ast.parse(f.read_text('utf8'))):
                if not isinstance(c,(ast.ClassDef,ast.Module)):continue
                many=Counter(x.name for x in c.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and not x.decorator_list)
                self.assertEqual([],[k for k,n in many.items() if n>1],f'{f.name}: {getattr(c,"name","")}')
if __name__=='__main__':unittest.main()
