"""Exercise the Companion import path with a local folder and a Shimeji-style ZIP."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import zipfile

from PySide6.QtGui import QColor,QImage,QPainter
from PySide6.QtWidgets import QApplication

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
sys.path.insert(1,str(Path(__file__).resolve().parent))
import community_sprites
from cast import Character
from kinds import sprite_character

APP=QApplication.instance() or QApplication([])


def png(folder, color, side=32):
    file=folder/(color[1:]+'.png')
    picture=QImage(side,side,QImage.Format_RGBA8888)
    picture.fill(0)
    p=QPainter(picture)
    p.fillRect(3,5,14,22,QColor(color))
    p.end()
    if not picture.save(str(file),'PNG'):
        raise OSError('Could not generate fixture.')
    return file.read_bytes()


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.library=self.root/'characters'
        self.red=png(self.root,'#fa0011')
        self.blue=png(self.root,'#2266da')
        self.green=png(self.root,'#34d17c')

    def archive(self, items):
        file=self.root/'custom.zip'
        with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED) as z:
            for name,data in items:
                z.writestr(name,data)
        return file

    def test_zip_import_and_pose_loading(self):
        archive=self.archive([
            ('ShimejiEE/img/Cloud Cat/shime1.png',self.red),
            ('ShimejiEE/img/Cloud Cat/SHIME2.PNG',self.blue),
            ('ShimejiEE/img/Cloud Cat/shime4.png',self.green),
            ('ShimejiEE/img/Cloud Cat/config/actions.xml',b'ignored'),
            ('ShimejiEE/Shimeji.jar',b'ignored'),
            ('__MACOSX/ShimejiEE/img/Cloud Cat/shime1.png',b'ignored'),
        ])
        actors=community_sprites.install(archive,self.library)
        self.assertEqual(list(actors.values()),['Cloud Cat'])
        key=next(iter(actors))
        c=Character(self.library/key)
        self.assertEqual(c.collection,'Imported sprites')
        self.assertEqual(c.body,'sprite')
        self.assertEqual(community_sprites.install(archive,self.library),actors)

        b=SimpleNamespace(c=c,mode='floor',phase=.5,running=True,low=False,
                          s=SimpleNamespace(grab=None,clock=0.0))
        surface=QImage(80,80,QImage.Format_ARGB32_Premultiplied)
        surface.fill(0)
        p=QPainter(surface)
        p.translate(40,40)
        sprite_character(b,p)
        p.end()
        self.assertEqual(surface.pixelColor(46,40),QColor('#2266da'))
        self.assertEqual(surface.pixelColor(32,40).alpha(),0)
        written=list((self.library/key).rglob('*'))
        self.assertEqual({p.suffix for p in written if p.is_file()},{'.png','.json'})

    def test_extracted_folder(self):
        folder=self.root/'Walking Kitten'
        folder.mkdir()
        (folder/'shime1.png').write_bytes(self.red)
        one=community_sprites.install(folder,self.library)
        self.assertEqual(list(one.values()),['Walking Kitten'])
        self.assertEqual(len(list(self.library.glob('*/character.json'))),1)

    def test_bad_member_does_not_commit_any_actor(self):
        archive=self.archive([
            ('img/valid/shime1.png',self.red),
            ('img/invalid/shime1.png',b'invalid'),
        ])
        with self.assertRaises(ValueError):
            community_sprites.install(archive,self.library)
        self.assertEqual(list(self.library.iterdir()),[])

    def test_traversal_and_duplicate_frames(self):
        for entries in (
            [('../shime1.png',self.red)],
            [('kit/shime1.png',self.red),('kit/SHIME01.PNG',self.blue)],
        ):
            with self.subTest(entries=[k for k,_ in entries]),self.assertRaises(ValueError):
                community_sprites.install(self.archive(entries),self.library)
        self.assertEqual(list(self.library.iterdir()),[])


    def test_settings_import(self):
        import datetime
        import time
        from unittest.mock import patch
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        from controls import Press
        from catalogue import CharacterCard
        from film import Film

        sample=self.archive([('img/Cloud Cat/shime1.png',self.red),
                             ('img/Cloud Cat/shime2.png',self.blue)])
        for owner, name in ((time,'time'),(time,'monotonic'),(time,'perf_counter'),(datetime,'datetime')):
            self.addCleanup(setattr,owner,name,getattr(owner,name))
        film=Film(season='Off',themeSync=False,updates='Off',claude=False)
        self.addCleanup(film.close)
        hub=film.h
        hub.settings('Companion')
        panel=hub.pref
        button=next(w for w in panel.findChildren(Press) if w.text=='Import ZIP')
        panel.stack.currentWidget().ensureWidgetVisible(button)
        with patch('preferences.QFileDialog.getOpenFileName',return_value=(str(sample),'')):
            QTest.mouseClick(button,Qt.LeftButton)
        for _ in range(400):
            if not hub.packs.library_job:
                break
            QTest.qWait(10)
        self.assertTrue(hub.packs.sprite_status.endswith('ready under Imported sprites.'),
                        hub.packs.sprite_status)
        actor=next(a for a in hub.packs.cast.values() if a.collection=='Imported sprites')
        cards={card.accessibleName():card for card in panel.findChildren(CharacterCard)}
        self.assertEqual(cards[actor.name].entry['collection'],'Imported sprites')
        hub.packs.use(actor.id)
        self.assertEqual(hub.o['character'],actor.id)
        self.assertIsNotNone(hub.cast.stage)
        self.assertEqual(hub.cast.stage.c.id,actor.id)


if __name__=='__main__':
    unittest.main()
