"""Exercise the Companion import path with a local folder and a Shimeji-style ZIP."""
import hashlib
import json
import struct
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
import sprite_clips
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

    @staticmethod
    def actions(**changes):
        data = dict(version=1,actions=[dict(id='salute',title='Salute',frames=[[1,100],[2,70],[1,70]])],
                    anchors={'2':{'foot':[6,26],'grip':[15,6],'carry':[3.5,19]}})
        data.update(changes)
        return json.dumps(data).encode('utf8')

    def test_clips_and_mirrored_anchors(self):
        entries=[('img/Pond/shime1.png',self.red),('img/Pond/shime2.png',self.blue)]
        archive=self.archive(entries+[('img/Pond/drift-actions.json',self.actions())])
        key,=community_sprites.install(archive,self.library)
        folder=self.library/key/'parts'
        doc=json.loads((folder/'parts.json').read_text(encoding='utf8'))
        self.assertEqual(doc['clips'],{'clip-salute':dict(title='Salute',
                         frames=['frame-01','frame-02','frame-01'],ms=[100,70,70])})
        self.assertNotIn('motion',doc)
        self.assertFalse((folder/'drift-actions.json').exists())
        self.assertEqual(doc['parts']['frame-01']['box'],[-12,-10.25,24,24])
        c=Character(self.library/key)
        # Source (6,26) becomes (26,26) after mirroring on a 32px canvas.
        box=c.parts.box['frame-02']
        self.assertEqual((box.x()+26*.75,box.y()+26*.75),(0,10))
        self.assertEqual(c.parts.point('frame-02','grip'),(-6.75,-5))
        self.assertEqual(c.parts.point('frame-02','carry'),(1.875,4.75))

        local=self.root/'Pond'
        local.mkdir()
        for name,content in entries:
            (local/Path(name).name).write_bytes(content)
        rules=local/'drift-actions.json'
        rules.write_bytes(self.actions())
        self.assertEqual(list(community_sprites.install(local,self.library)),[key])
        rules.write_bytes(self.actions(anchors={'2':{'grip':[16,5]}}))
        revised,=community_sprites.install(local,self.library)
        self.assertNotEqual(key,revised)
        self.assertEqual(Character(self.library/revised).parts.point('frame-02','grip'),(0,-6.5))
        self.assertEqual(len(list(self.library.iterdir())),2)

    def test_anchors_before_downsampling_and_legacy_key(self):
        large=png(self.root,'#456789',512)
        entries=[('img/Lake/shime1.png',large)]
        key,=community_sprites.install(self.archive(entries),self.library)
        digest=hashlib.sha256(b'\x01'+struct.pack('>I',len(large))+large).hexdigest()[:10]
        self.assertEqual(key,'import-lake-'+digest)
        self.assertNotIn('clips',json.loads((self.library/key/'parts/parts.json').read_text()))
        actions=[dict(id='turn',title='Turn',frames=[[1,200]])]
        anchors={'1':{'foot':[256,512],'grip':[0,0],'carry':[512,256]}}
        entries.append(('img/Lake/DRIFT-ACTIONS.JSON',self.actions(actions=actions,anchors=anchors)))
        revised,=community_sprites.install(self.archive(entries),self.library)
        parts=Character(self.library/revised).parts
        self.assertEqual(parts.raw['frame-01'].width(),256)
        self.assertEqual(parts.point('frame-01','grip'),(12,-14))
        self.assertEqual(parts.point('frame-01','carry'),(-12,-2))

    def test_action_limits(self):
        clips=[dict(id='action-'+chr(97+i),title='Hop',frames=[[1,16]]*128) for i in range(25)]
        clips[0]['frames']=[[1,1500]]*8
        actor=[('Hop/shime1.png',self.red),
               ('Hop/drift-actions.json',self.actions(actions=clips,anchors={}))]
        key,=community_sprites.install(self.archive(actor),self.library)
        doc=json.loads((self.library/key/'parts/parts.json').read_text())
        self.assertEqual(len(doc['clips']),25)
        self.assertEqual(len(doc['clips']['clip-action-b']['frames']),128)

    def test_extended_frames_per_folder_and_legacy_identity(self):
        legacy=[('Ordinary/shime1.png',self.red),('Ordinary/shime46.png',self.blue)]
        old,=community_sprites.install(self.archive(legacy),self.library)
        legacy.extend([('Ordinary/shime47.png',b'ignored'),('Ordinary/shime96.png',self.green)])
        extended=[(f'Extended/shime{i}.png',self.red) for i in range(1,97)]
        effects=('balloon','barrage','angler','treasure','resolve','rocket','gust')
        actions=[dict(id=effect,title=effect.title(),effect=effect,cue=1,
                      frames=[[1,70],[47,90],[96,100]]) for effect in effects]
        extended.append(('Extended/DRIFT-ACTIONS.JSON',self.actions(
            actions=actions,poses={'walk':[47,96],'fish':[93],'hat':[94]},portrait=[95,96])))
        archive=self.archive(legacy+extended)
        actors=community_sprites.install(archive,self.library)
        self.assertEqual(actors[old],'Ordinary')
        ordinary=Character(self.library/old).parts
        self.assertIn('frame-46',ordinary.raw)
        self.assertNotIn('frame-96',ordinary.raw)
        key,=actors.keys()-{old}
        parts=Character(self.library/key).parts
        self.assertEqual(len(parts.raw),98)  # All 96 frames and both portraits.
        self.assertEqual(parts.motion['walk'],('frame-47','frame-96'))
        self.assertEqual(parts.motion['fish'],('frame-93',))
        self.assertEqual(parts.motion['hat'],('frame-94',))
        for effect in effects:
            clip=parts.clips['clip-'+effect]
            self.assertEqual(clip['effect'],effect)
            self.assertEqual(clip['frames'],['frame-01','frame-47','frame-96'])
        folder=self.root/'extracted'
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder)
        self.assertEqual(community_sprites.install(folder,self.library),actors)

    def test_wide_action_preserves_scale_and_anchors(self):
        image=QImage(96,32,QImage.Format_RGBA8888)
        image.fill(QColor('#faddee'))
        file=self.root/'wide.png'
        self.assertTrue(image.save(str(file),'PNG'))
        frames=[('Action/shime1.png',self.red),('Action/shime2.png',self.blue)]
        key,=community_sprites.install(self.archive(frames),self.library)
        base=Character(self.library/key).parts
        frames.extend([('Action/shime96.png',file.read_bytes()),
                       ('Action/drift-actions.json',self.actions(
                           actions=[dict(id='cast',title='Cast',frames=[[96,200]])],
                           anchors={'96':{'foot':[70,27],'carry':[30,6]}}))])
        addition,=community_sprites.install(self.archive(frames),self.library)
        parts=Character(self.library/addition).parts
        for part,box in base.box.items():
            self.assertEqual(parts.box[part],box)
        self.assertEqual(parts.box['frame-96'].getRect(),(-19.5,-10.25,72,24))
        self.assertEqual(parts.point('frame-96','carry'),(30,-5.75))

    def test_extended_frames_remain_bounded(self):
        entries=[('set/shime1.png',self.red),('set/shime2.png',self.blue)]
        for extra,number in [([('set/shime47.png',b'invalid')],47),
                             ([('set/shime97.png',self.blue)],97),
                             ([('set/shime96.png',self.blue),('set/SHIME96.PNG',self.red)],96)]:
            action=dict(id='turn',title='Turn',frames=[[number,200]])
            manifest=('set/drift-actions.json',self.actions(actions=[action]))
            with self.subTest(frame=number),self.assertRaises(ValueError):
                community_sprites.install(self.archive(entries+extra+[manifest]),self.library)
            self.assertFalse(list(self.library.iterdir()))
        with self.assertRaises(ValueError):
            sprite_clips.validate({'clip-test':dict(title='Test',frames=['frame-97'],ms=[250])},
                                  {'frame-97'})

    def test_standard_poses_and_registered_portrait(self):
        # Same 96x48 canvas. A fixed mark stays put even though the visible
        # bounds of the other mark change in both axes when the eyes shut.
        entries=[('set/shime1.png',self.red),('set/shime2.png',self.blue)]
        for n,x,y in ((44,36,4),(45,30,17)):
            im=QImage(96,48,QImage.Format_RGBA8888)
            im.fill(0)
            with QPainter(im) as p:
                p.fillRect(10,29,4,4,QColor('#26dd85'))
                p.fillRect(x,y,8,3,QColor('#eb8470'))
            file=self.root/f'shime{n}.png'
            self.assertTrue(im.save(str(file),'PNG'))
            entries.append(('set/'+file.name,file.read_bytes()))
        poses=dict(idle=[1],walk=[1,2,1,2],hang=[2],climb=[1,2]*16,drag=[2,1],air=[1],sit=[2])
        poses.update(front=[1],side=[2],reach=[1,2],crouch=[2],land=[2,1],greet=[2,1]*16)
        entries.append(('set/drift-actions.json',self.actions(poses=poses,portrait=[44,45])))
        key,=community_sprites.install(self.archive(entries),self.library)
        actor=Character(self.library/key)
        parts=actor.parts
        self.assertEqual(parts.motion,{k:tuple(f'frame-{n:02}' for n in v) for k,v in poses.items()})
        self.assertEqual(parts.point('frame-02','grip'),(-6.75,-5))
        self.assertEqual(parts.box['head'],parts.box['head-shut'])
        self.assertEqual(parts.box['head'].getRect(),(-36,0,72,36))
        for name,x,y in (('head',36,4),('head-shut',30,17)):
            self.assertEqual(parts.extra[name]['dedicated'],1)
            head=parts.raw[name]
            self.assertEqual((head.width(),head.height()),(96,48))
            self.assertEqual(head.pixelColor(84,30),QColor('#26dd85'))
            self.assertEqual(head.pixelColor(95-x,y),QColor('#eb8470'))
            self.assertEqual(head.pixelColor(0,0).alpha(),0)
        self.assertNotEqual(parts.raw['head'],parts.raw['head-shut'])

    def test_walk_distance_and_effect_cues(self):
        options=[{},dict(walk=8),dict(walk=72,effect='impact',cue=0),
                 dict(effect='sleep',cue=2),dict(effect='snack',cue=1),dict(effect='cheer',cue=0)]
        actions=[dict(id=chr(97+i),title='Move',frames=[[1,100],[2,70],[1,70]],**extra)
                 for i,extra in enumerate(options)]
        source=self.archive([('set/shime1.png',self.red),('set/shime2.png',self.blue),
                             ('set/drift-actions.json',self.actions(actions=actions))])
        key,=community_sprites.install(source,self.library)
        actor=Character(self.library/key)
        for entry,extra in zip(actions,options):
            clip=actor.parts.clips['clip-'+entry['id']]
            self.assertEqual(clip,dict(title='Move',frames=['frame-01','frame-02','frame-01'],
                                       ms=[100,70,70],**extra))

    def test_bad_walk_or_cue_rejected_on_import_and_reload(self):
        invalid=[dict(walk=v) for v in (True,None,7,73,8.0,'24',[])]
        invalid.extend(dict(effect=v,cue=0) for v in ('','Impact','script',None,[],True))
        invalid.extend(dict(effect='cheer',cue=v) for v in (False,None,-1,2,0.0,'1',[]))
        invalid.extend([dict(effect='sleep'),dict(cue=0),dict(cue=None)])
        for options in invalid:
            with self.subTest(options=options):
                action=dict(id='move',title='Move',frames=[[1,120],[2,160]],**options)
                source=self.archive([('set/shime1.png',self.red),('set/shime2.png',self.blue),
                                     ('set/drift-actions.json',self.actions(actions=[action]))])
                with self.assertRaises(ValueError):
                    community_sprites.install(source,self.library)
                self.assertFalse(list(self.library.iterdir()))
                normalized=dict(title='Move',frames=['frame-01','frame-02'],ms=[120,160],**options)
                with self.assertRaises(ValueError):
                    sprite_clips.validate({'clip-move':normalized},{'frame-01','frame-02'})

    def test_poses_and_portrait_are_independent(self):
        source=self.root/'custom'
        source.mkdir()
        (source/'shime1.png').write_bytes(self.red)
        (source/'shime2.png').write_bytes(self.blue)
        sidecar=source/'drift-actions.json'
        sidecar.write_bytes(self.actions(poses={'drag':[2]}))
        key,=community_sprites.install(source,self.library)
        pose=Character(self.library/key).parts
        self.assertEqual(pose.motion,{'drag':('frame-02',)})
        self.assertEqual(pose.raw['head'],pose.raw['head-shut'])
        self.assertNotIn('dedicated',pose.extra['head'])
        sidecar.write_bytes(self.actions(portrait=[1,2]))
        revised,=community_sprites.install(source,self.library)
        self.assertNotEqual(key,revised)
        portrait=Character(self.library/revised).parts
        self.assertFalse(portrait.motion)
        self.assertNotEqual(portrait.raw['head'],portrait.raw['head-shut'])
        self.assertEqual(portrait.raw['head'].width(),96)

    def test_invalid_poses_and_portraits_are_atomic(self):
        empty=QImage(32,32,QImage.Format_RGBA8888)
        empty.fill(0)
        self.assertTrue(empty.save(str(self.root/'empty.png'),'PNG'))
        base=[('valid/shime1.png',self.green),('set/shime1.png',self.red),
              ('set/shime2.png',self.blue),('set/shime3.png',png(self.root,'#e6e8ef',28)),
              ('set/shime44.png',(self.root/'empty.png').read_bytes())]
        invalid=[dict(poses=x) for x in ([],None,{'script':[1]},{'collectible':[1]},{'walk':[]},
                                         {'reach':[1]*33},{'front':[12]},{'fish':[96]},{'hat':[]})]
        invalid.extend(dict(poses={'hang':x}) for x in
                       ([1]*33, [True], [2.0], ['1'], [4], [44], [0], [[1,80]], 1, None))
        invalid.extend(dict(portrait=x) for x in
                       ([1,2,3], [1], [1,3], [1,44], [46,1], [True,1], [1,2.0], ['1',2], '12', {}, None))
        invalid.append(dict(actions=[],poses={'idle':[1]},portrait=[1,2]))
        for change in invalid:
            with self.subTest(change=change),self.assertRaises(ValueError):
                source=self.archive(base+[('set/drift-actions.json',self.actions(**change))])
                community_sprites.install(source,self.library)
            self.assertEqual(list(self.library.iterdir()),[])

    def test_bad_action_rolls_back_the_whole_import(self):
        a=dict(id='turn',title='Turn',frames=[[1,200]])
        invalid=[
            b'', b'{' , b'[]', b'\xff', b' '*65_537, b'['*1200+b']'*1200,
            self.actions().replace(b'"version": 1',b'"version":1,"version":1'),
            self.actions(version=True),self.actions(version=2),self.actions(script='forbidden'),
            self.actions(actions=[]),self.actions(actions=None),self.actions(actions=[a,a]),
            self.actions(actions=[dict(a,id='turn-'+chr(97+i)) for i in range(26)]),
            self.actions(actions=[dict(a,command='forbidden')]),self.actions(anchors=None),
            self.actions(anchors={'02':{'foot':[2,3]}}),self.actions(anchors={'3':{'grip':[1,1]}}),
            self.actions(anchors={'2':{'script':[0,1]}}),self.actions(anchors={'2':[]}),
        ]
        for key,values in (
            ('id',['','A','2','bad/name','a'*19,False]),
            ('title',['',' name','\t','<script>','abc\nxyz','a'*49,None]),
            ('frames',[[],[[1,199]],[[1,1501]],[[1,15],[1,500]],[[True,400]],[[2,220.0]],
                       [[1,1500]]*9,[[1,99]]*129,[[1,100,8]],[[3,330]],[[0,450]],'script'])):
            for val in values:
                invalid.append(self.actions(actions=[{**a,key:val}]))
        for val in ([1],[-1,4],[1,33],[True,1],['1',5],[float('nan'),5],[3,float('inf')]):
            invalid.append(self.actions(anchors={'2':{'foot':val}}))
        entries=[('A/shime1.png',self.green),('B/shime1.png',self.red),('B/shime2.png',self.blue)]
        for idx,payload in enumerate(invalid):
            with self.subTest(idx=idx), self.assertRaises(ValueError):
                source=self.archive(entries+[('B/drift-actions.json',payload)])
                community_sprites.install(source,self.library)
            self.assertEqual(list(self.library.iterdir()),[])

    def test_action_manifest_scope(self):
        data=self.actions()
        entries=[('Pond/shime1.png',self.red),('Pond/shime2.png',self.blue)]
        for bad in [[('../drift-actions.json',data)],
                    [('img/drift-actions.json',data)],
                    [('Pond/drift-actions.json',data),('Pond/DRIFT-ACTIONS.JSON',data)]]:
            with self.subTest(path=bad[0][0]),self.assertRaises(ValueError):
                community_sprites.install(self.archive(entries+bad),self.library)

    def test_normalized_clips_are_still_validated(self):
        good=dict(title='Tap',frames=['frame-01'],ms=[250])
        for invalid in (dict(good,ms=[250,250]),dict(good,frames=['head']),dict(good,frames=['frame-03']),
                        dict(good,ms=[False]),dict(good,script='forbidden')):
            with self.subTest(clip=invalid),self.assertRaises(ValueError):
                sprite_clips.validate({'clip-tap':invalid},{'frame-01','head'})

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
    from film import finish
    finish(not unittest.main(exit=False).result.wasSuccessful())
