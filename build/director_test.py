"""Exercise event edges and persistence, then promote a Qt stage on a second mock notch."""
import gc, json, os, sys, random, weakref
from types import SimpleNamespace
# One virtual display on every computer, whatever monitors are attached. This also
# keeps the real pointer position out of the director's flight target.
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path[:0]=['app','build']
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest
from controls import Choice, Press, Segments
from film import Film, finish
import native
# The virtual display sits at the desktop's top-left corner, so a maximised window on the real
# desktop would count as a full-screen app there and hide the island. Use a neutral window.
native.foreground=lambda notice:((0,0,0,0),'',False,0,False)
from suit_director import Director, BEHAVIOURS, UNLOCKS, available, profile, preferred
from suit_show import SCENES, GESTURES


def events():
    options=dict(suitBehaviour='Playful',character='iron-man',motion=True,pet=True,react=True,
                 media=True,power=True,system=True,notice=True,chill='Automatic',downloads=True)
    source=SimpleNamespace(body='live')
    stage=SimpleNamespace(clock=0.,isVisible=lambda:True,hero=SimpleNamespace(x=250,y=125,mode='rope'),
                          mouse=(400,400),grab=None,pending_trick=None,guest=False,i=source,
                          c=SimpleNamespace(tricks=list(SCENES)),performing=False)
    hub=stage.h=SimpleNamespace(o=options,cast=SimpleNamespace(stage=stage),pet_on=lambda:options['pet'],
                               timer=SimpleNamespace(until=0,label='Focus'),context='',idle=0,
                               studio=SimpleNamespace(song=lambda:{'playing':hub.playing}),
                               playing=False,quiet=False,calm=lambda:bool(hub.timer.until),
                               load=(2,51),battery=SimpleNamespace(power_plugged=False,percent=84))
    history=[]
    stage.perform=lambda key:history.append(key) or True
    director=Director(stage)

    def tick(dt=245):
        stage.clock+=dt
        director.step(dt)

    def event(key):
        before=len(history)
        tick()
        assert history[before:]==[key],history
        tick()
        assert len(history)==before+1,(key,history)

    tick()
    assert not history
    hub.battery.power_plugged=True
    event('charging')
    hub.battery.power_plugged=False
    hub.battery.percent=12
    event('low_power')
    hub.load=(90,30)
    event('cooling')
    hub.suit_delivery=1
    event('delivery')
    hub.playing=True
    event('dance_music')
    hub.context='code'
    event('terminal')
    hub.timer.until=123
    event('focus_mode')
    hub.timer.until=0
    hub.idle=186
    tick()
    hub.idle=1
    event('wake_up')
    stage.mouse=(252,100)
    tick()
    tick(1)
    assert history.pop()=='cursor'
    stage.mouse=(400,400)
    target=SimpleNamespace(name='other',scr=object(),isVisible=lambda:True,placement=lambda:('Top',))
    hub.windows={'other':target}
    hub.app=SimpleNamespace(screenAt=lambda pos:target.scr)
    tick()
    tick(1.35)
    assert history.pop()=='transfer' and director.destination() is target
    hub.windows={}
    assert director.destination() is None
    hub.battery.percent=60
    hub.load=(5,28)
    hub.playing=False
    hub.context=''
    n=len(history)
    for mode in ('disabled','muted','chill','busy','preview'):
        options['react']=mode!='disabled'
        hub.quiet=mode=='muted'
        options['chill']='Always' if mode=='chill' else 'Never'
        stage.performing=mode=='busy'
        stage.suit_preview=mode=='preview'
        hub.suit_delivery+=1
        tick()
        assert len(history)==n,mode
    stage.suit_preview=stage.performing=False
    tick()
    stage.performing=True
    hub.suit_delivery+=1
    tick()
    stage.performing=False
    tick(1)
    assert history[-1]=='delivery'
    assert len(history)==n+1
    options['suitMemory']={'energy':999,'confidence':-22,'recent':['wave',None,{}]}
    assert director.snapshot()['energy']==100 and director.snapshot()['confidence']==0
    assert director.snapshot()['recent']==['wave']
    assert not set(UNLOCKS)&set(available(options,SCENES))
    for key in ('patrol','wave','repair','catch_ball')*8:
        director.complete(key)
    assert set(director.snapshot()['unlocked'])==set(UNLOCKS)
    from unittest.mock import patch
    with patch('suit_director.time.localtime') as clock:
        clock.return_value=SimpleNamespace(tm_hour=23,tm_min=59)
        tick()
        clock.return_value=SimpleNamespace(tm_hour=0,tm_min=0)
        event('orrery')
        before=len(history)
        tick()
        assert len(history)==before
    for style in BEHAVIOURS:
        director.set_behaviour(style)
        assert director.snapshot()['behaviour']==style
        for _ in range(30):
            assert director.choose(('repair','wave','patrol','workshop'))=='workshop'
    assert len(director.snapshot()['recent'])==8
    assert profile(json.loads(json.dumps(options)))==director.snapshot()
    print('Live cues, quiet / disabled / busy policies, memory validation and unlocks passed.')


def interrupted_teardown(h,i,look,dual=False):
    """Finalization runs after Qt has invalidated the underlying Stage."""
    from cast import Stage
    errors=[]
    host=h.cast.stage
    old=sys.unraisablehook
    sys.unraisablehook=lambda item:errors.append(repr(item.exc_value))
    try:
        for key in ('portal','transfer'):
            stage=Stage(h,i,look)
            h.cast.stage=stage
            stage.show()
            stage.timer.stop()
            assert stage.perform(key)
            stage.advance(1/60)
            assert stage.suit_scene is not None
            assert bool(stage.director._peer)==dual
            stage.hide()
            stage.deleteLater()
            h.cast.stage=host
            h.app.sendPostedEvents(None,QEvent.DeferredDelete)
            ref=weakref.ref(stage)
            del stage
            gc.collect()
            assert ref() is None
            assert not errors,errors
    finally:
        h.cast.stage=host
        sys.unraisablehook=old


def transfers(h,i,clone):
    """Fly out and portal back, checking actual Stage windows and both painters."""
    s=h.cast.stage
    actor=s.c.id
    image=QImage(s.size(),QImage.Format_ARGB32_Premultiplied)
    for key,dest in [('transfer',clone),('portal',i)]:
        d=s.director
        before=d.snapshot()
        assert d.destination() is dest
        if key=='transfer' and actor in ('thor','superman','thanos','doctor-doom','scarlet-witch','doctor-strange'):
            # Hold the pointer over the second notch without moving the user's cursor.
            from unittest.mock import patch
            d._next=0.
            d._pointer=None
            d._pending.clear()
            with patch.object(h.app,'screenAt',return_value=dest.scr):
                for j in range(140):
                    s.advance(1/60)
                    if s.performing:break
            assert s.lasttrick==key and s.performing and d._peer and j>=74
        else:
            assert s.perform(key)
        left=arrived=False
        web_poses=set()
        gate_poses=set()
        passed=False
        across=False
        previous_turn=s.hero.turn.v
        for n in range(360):
            s.advance(1/60)
            peer=d._peer
            assert peer and not peer.timer.isActive() and peer.i is dest
            if d._commit:break
            if actor=='thor' and peer.hero.hidden and s.hero.hidden:
                assert all(w.hero.thunder.gate for w in (s,peer))
                assert s.hero.thunder.rainbow+peer.hero.thunder.rainbow>=.999
                passed=True
                continue
            assert peer.hero.hidden!=s.hero.hidden
            left |= not s.hero.hidden
            arrived |= not peer.hero.hidden
            visible=peer if s.hero.hidden else s
            if actor in ('thanos','doctor-doom','scarlet-witch','doctor-strange'):
                assert not s.loose and not peer.loose
                gate_poses.add(visible.hero.clip_frame)
                if s.hero.hidden and not passed:
                    # Both windows must paint a gate during the invisible handoff.
                    for window in (s,peer):
                        image.fill(0)
                        with QPainter(image) as p:window.hero.draw(p)
                        assert not any(image.constBits()),(actor,key,'visible during handoff')
                        with QPainter(image) as p:window.paint(p)
                        assert any(image.constBits()),(actor,key,'missing portal')
                    passed=True
            if actor in ('thor','superman'):
                assert not s.loose and not peer.loose
                gate_poses.add(visible.hero.clip_frame)
            if actor=='spider-man-stark':
                from spider_web import Webs
                webs,=[w for w in visible.strings if isinstance(w,Webs)]
                web_poses.add(visible.hero.clip_frame)
                if len(webs.lines)==2 and not s.hero.hidden:
                    across |= webs.lines[1][1][0]>s.right
            if s.top:
                # Compare modulo 360 because mirrored 180° is the same hanging pose.
                turn=visible.hero.turn.v
                assert abs((turn-previous_turn+180)%360-180)<20,(actor,key,n,previous_turn,turn)
                previous_turn=turn
            if n%23==0:
                image.fill(0)
                with QPainter(image) as p:
                    visible.paint(p)
        assert left and arrived and d._commit and s.hero.hidden
        if actor in ('thanos','doctor-doom','scarlet-witch','doctor-strange'):
            required={'snap-09','reach-04'} if actor=='thanos' else {'ward-09','flight-13'}
            if actor=='doctor-strange':required={'channel-15','flight-13'}
            assert passed and required<=gate_poses and 'hang' not in gate_poses,gate_poses
            assert not s.strings and not peer.strings and not peer.hero.clip_frame
        if actor=='thor':
            assert passed and {'ward-09'} & gate_poses and 'hang' not in gate_poses,gate_poses
            assert not s.strings and not peer.strings and not peer.hero.clip_frame
        if actor=='superman':
            assert {'flight-13','rise-13'} & gate_poses and 'hang' not in gate_poses,gate_poses
            assert not s.strings and not peer.strings and not peer.hero.clip_frame
        if actor=='spider-man-stark':
            assert {'invert-cast','swing-14','swing-28','invert'}<=web_poses,web_poses
            assert key=='portal' or across
            assert not s.strings and not peer.strings and not peer.hero.clip_frame
        assert s.rope is None and not peer.hero.hidden
        assert d.snapshot()==before
        h.app.processEvents()
        assert h.cast.stage is peer and peer.timer.isActive() and not s.isVisible()
        assert peer.suit_scene is None and peer.hero.mode=='rope' and not peer.hero.hidden
        assert peer.lasttrick==key and peer.director.actor==actor==h.suit_actor
        after=peer.director.snapshot()
        assert after['recent']==(before['recent']+[key])[-8:]
        assert after['behaviour']==before['behaviour']
        assert profile(json.loads(h.path.read_text()),actor)==after
        assert peer.director._previous==d._previous
        assert peer.director._cooldown['transfer']>peer.clock
        assert h.cast.place() is dest and preferred(h,[i,clone]) is dest
        peer.timer.stop()
        # Inverted characters must hook back up by the correct end on arrival.
        assert peer.hero.turn.v==(180 if peer.top else 0),(actor,key,peer.hero.turn.v)
        if peer.top:
            assert abs((peer.hero.turn.v-previous_turn+180)%360-180)<20,(actor,key,previous_turn)
        if peer.hero.art_point('grip') is None:
            x,y=peer.hero.spot(*peer.grip())
        else:
            point=peer.hero.picture_transform().map(QPointF(*peer.grip()))
            x,y=point.x(),point.y()
        bob = peer.hero.armour.bob() if peer.hero.armour else 0.
        assert abs(x-peer.gx)<.01 and abs(y-bob-peer.gy)<.01,(actor,key,x,y,peer.gx,peer.gy)
        s=peer


def cast_controls(h,i,clone,choices,style):
    """One persistent personality per actor, independent of who wore the last look."""
    from stories import SLOTS, names
    saved={'iron-man':profile(h.o)}
    for actor,mode in [('wisp',2),('monica-geller',0),('echo',3),('batman',1),('thanos',3),('doctor-doom',3),('scarlet-witch',3),('doctor-strange',3),('thor',3),('superman',3),('spider-man-stark',3)]:
        # Use installed artwork only. An update must not replace the actor during this test.
        h.packs.wear(actor,'real')
        s=h.cast.stage
        s.timer.stop()
        assert s.c.id==actor and s.i is i and s.director.enabled
        assert s.top==(actor in ('echo','spider-man-stark'))
        assert style.isVisible() and style.at==1
        assert style.accessibleName()==s.c.name+' personality'
        assert choices.isVisible() and choices.accessibleName()==s.c.name+' adventure'
        actions=dict(choices.choices)
        if actor=='scarlet-witch':
            import scarlet
            assert scarlet.MOVES.items()<=actions.items()
        if actor=='thor':
            import thor
            assert thor.MOVES.items()<=actions.items()
        if actor=='superman':
            import superman
            assert superman.MOVES.items()<=actions.items()
        if actor=='doctor-strange':
            import strange
            assert strange.MOVES.items()<=actions.items()
        if actor=='doctor-doom':
            import doom
            assert doom.MOVES.items()<=actions.items()
        if actor=='spider-man-stark':
            import spider
            assert spider.MOVES.items()<=actions.items()
        assert all(actions[key]==title for key,title in names(s.c).items())
        assert 'assembly' not in actions and s.director.snapshot()['recent']==[]
        assert available(h.o,SLOTS,actor)==['craft']
        style.select(mode)
        assert s.director.snapshot()['behaviour']==BEHAVIOURS[mode]
        h.windows[clone.name]=clone
        try:
            if actor in ('spider-man-stark','thor','superman','doctor-doom','thanos','scarlet-witch','doctor-strange'):
                interrupted_teardown(h,i,s.c,dual=True)
                before=s.director.snapshot()
                assert s.perform('transfer')
                for _ in range(190):
                    s.advance(1/60)
                    if s.hero.hidden:break
                assert s.hero.hidden and s.director._peer
                s.director.close()
                h.app.sendPostedEvents(None,QEvent.DeferredDelete)
                s.advance(1/60)
                assert not s.performing and not s.hero.hidden and s.rope and not s.strings
                assert s.director.snapshot()==before and h.cast.stage is s
            transfers(h,i,clone)
        finally:
            h.windows.pop(clone.name)
        assert available(h.o,SLOTS,actor)==['craft','encounter']
        saved[actor]=profile(h.o,actor)
        assert saved[actor]['friendship']==4 and saved[actor]['recent']==['transfer','portal']
        on_disk=json.loads(h.path.read_text())
        for name,data in saved.items():
            assert profile(on_disk,name)==profile(h.o,name)==data
    for actor,data in saved.items():
        h.packs.wear(actor,'real')
        assert BEHAVIOURS[style.at]==data['behaviour']
        assert h.cast.stage.director.snapshot()==data and h.cast.stage.i is i
    h.packs.wear('iron-man','real')
    assert style.at==3 and 'assembly' in dict(choices.choices)
    print('Wisp, Monica, Echo, Batman, Thanos, Doctor Doom, Scarlet Witch, Doctor Strange, Superman, Thor and Spider-Man passed both flights, saved personalities, unlocks, grips and inverted turns.')


def controls_and_handoff():
    f=Film(character='iron-man',season='Off',updates='Off',themeSync=False,claude=False)
    h=f.h
    # Every preference change shows the islands of all enabled displays again, so a
    # second real monitor would compete with the mock island as the flight target.
    assert len(h.windows)==1,('one display expected',list(h.windows))
    h.o.update(chill='Never',sceneFrequency='Manual only')
    h.quiet=False
    s=h.cast.stage
    s.timer.stop()
    h.settings('Companion')
    panel=h.pref
    choices=next(a for a in panel.findChildren(Choice) if a.accessibleName()=='Iron Man adventure')
    style=next(a for a in panel.findChildren(Segments) if a.accessibleName()=='Iron Man personality')
    play=next(a for a in panel.findChildren(Press) if a.text=='Play')
    assert choices.isVisible() and set(SCENES)<=set(k for k,_ in choices.choices)
    assert all(k in (*s.c.tricks,*GESTURES,'wave','swing') for k,_ in choices.choices)
    style.select(3)
    assert h.o['suitBehaviour']=='Cinematic'
    choices.setCurrentIndex(next(i for i,(key,_) in enumerate(choices.choices) if key=='wave'))
    page=panel.stack.currentWidget()
    page.ensureWidgetVisible(play)
    f.h.app.processEvents()
    QTest.mouseClick(play,Qt.LeftButton)
    for _ in range(180):
        s.advance(1/60)
    assert s.director.snapshot()['recent'][-1]=='wave'
    assert 'Playing on' not in play.row.note.text()
    saved=json.loads(h.path.read_text())
    assert saved['suitBehaviour']=='Cinematic' and saved['suitMemory']['recent'][-1]=='wave'
    # Exercise the real Qt stage replacement on one offscreen display by presenting
    # a second logical island there. No hardware claim is implied.
    i=s.i
    interrupted_teardown(h,i,s.c)
    clone=SimpleNamespace(name='test-notch',scr=i.scr,placement=lambda:('Top',),
                          isVisible=lambda:True,island=lambda:i.island().translated(-47,0),raise_=lambda:None)
    h.windows[clone.name]=clone
    interrupted_teardown(h,i,s.c,dual=True)
    d=s.director
    assert d.destination() is clone
    h.cast.scenes.window=SimpleNamespace(i=clone)
    assert d.destination() is None
    h.cast.scenes.window=None
    peer=d.handoff(clone,'portal',s.hero)
    assert peer and not peer.timer.isActive() and peer.hero.hidden
    d.close()
    assert not peer.isVisible() and h.cast.stage is s
    peer=d.handoff(clone,'transfer',s.hero)
    peer.hide()
    s.clock+=.4
    d.step(.4)
    assert d._peer is None and h.cast.stage is s
    # The destination disappears between the final frame and Qt's idle hook.
    saved=d.snapshot()
    assert s.perform('transfer')
    for _ in range(360):
        s.advance(1/60)
        if d._commit:break
    assert d._commit and s.hero.hidden and s.rope is None
    h.windows.pop(clone.name)
    h.app.processEvents()
    assert not s.hero.hidden and s.rope is not None and h.cast.stage is s
    assert d.snapshot()==saved
    h.windows[clone.name]=clone
    for key in ('portal','transfer'):
        saved=d.snapshot()
        assert s.perform(key)
        for _ in range(149):
            s.advance(1/60)
        assert d._peer and s.hero.hidden
        d.close()
        s.advance(1/60)
        assert not s.performing and s.hero.mode=='rope' and s.rope and not s.hero.hidden
        assert d.snapshot()==saved and h.cast.stage is s
    transfers(h,i,clone)
    assert preferred(h,[clone]) is None
    h.windows.pop(clone.name)
    h.cast.stop_host()
    cast_controls(h,i,clone,choices,style)
    print('Qt preferences, memory, promotion, cancellation and single / dual teardown passed.')
    f.close()


if __name__=='__main__':
    random.seed(59)
    events()
    controls_and_handoff()
    finish()
