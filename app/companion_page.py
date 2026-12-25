"""The Companion page: what most people want on one screen, everything else behind one button."""
import random,time
from PySide6.QtCore import QPoint,QRectF,Qt,QTimer
from PySide6.QtGui import QImage,QPainter
from PySide6.QtWidgets import QHBoxLayout,QMenu,QWidget
import character_library,report,stand_in,stories
from armour import layers
from catalogue import CharacterCard
from controls import *
from foe_picker import FoePicker
from plays import SMALL
from screen_play import LEVELS,PLAY
from suit_director import BEHAVIOURS,CAST_UNLOCKS,UNLOCKS,profile,remember
from suit_show import GESTURES,SCENES
SUIT={**SCENES,**GESTURES}
HATS=('None','Bow','Crown','Beanie','Sprout','Wizard')   # One more with every level. The bow and the sprout only fit the suit, and so do the headphones for games.

often=[('Never','Never'),('Calm','Rarely'),('Normal','Sometimes'),('Lively','Often')]
pace={'Never':'Only when you pick one, or when it reacts to something.','Calm':'A big one every 4 to 8 minutes, small moves in between.','Normal':'A big one every minute or two.','Lively':'A big one a few times a minute.'}
where='Under your notch, at the top of the screen.'
# What people see. The keys are names inside the program.
titles=dict(wave='Wave',climb='Climb the rope',swing='Swing on the rope',haunt='Haunt the pointer',moth='Chase a moth',catch='Play catch',dance='Dance',
    berry='Grow a berry',split='Split in two',grab='Reach for a treat',pointer='Hook the mouse pointer',villain='Tie up an intruder',scuttle='Scuttle after a ball',
    nose='Lose the carrot nose',snowball='Throw a snowball',scoop='Drop the scoop',bungee='Bungee after a bug',patrol='Walk and turn',meteor='Meteor watch',
    cast_visit='A visit',cast_ensemble='The whole cast',theme='A toy of this week’s theme')

def feats(look):
    """What only this hero can do."""
    import doom,scarlet,spider,strange,superman,thor
    for hero,ready,bit in ((spider,spider.available,''),(doom,doom.ready,'Inspect the crown'),(scarlet,scarlet.ready,'Study a rune'),(strange,strange.ready,'Inspect the Eye of Agamotto'),
                           (superman,superman.ready,'Take a photo for the Daily Planet'),(thor,thor.ready,'Inspect an Asgardian rune')):
        if ready(look):return {**hero.MOVES,**({'character_bit':bit} if bit else {})}
    return {}

def events(look):
    """What a hero does by himself when something happens on the computer, or nothing."""
    if look.id=='iron-man' and layers(look):return 'The HUD on the hour, before a meeting or when Claude Code needs you, and a suit-up when you return.'
    if not feats(look):return ''
    return {'doctor-doom':'A force field for meetings and requests, charged gauntlets when a timer ends, a double when you return.',
            'thor':'Mjolnir for meetings and requests, thunder when a timer ends, the Bifrost when you return.',
            'superman':'He stops a meteor for meetings and requests, claps when a timer ends and recharges when you return.',
            'doctor-strange':'Portals for meetings and when you return, shields for requests, time runs back when a timer ends.',
            'scarlet-witch':'A hex for meetings and requests, butterflies when a timer ends, a dreamwalk when you return.'}.get(
            look.id,'Spider-Sense for meetings and requests, a slingshot when a timer ends, a wave when you return.')

def tricks(look):
    """Everything this character can play, the best first: key and title. The small moves come last."""
    from cast import CREW_CLIPS
    from cast_routines import CAST_BITS
    iron=look.id=='iron-man';own=[k for k in look.tricks if not iron or layers(look) or k not in SUIT and k not in ('patrol','meteor')]
    big=[k for k in own if k not in SMALL];tales={} if iron else stories.names(look);bit=CAST_BITS.get(look.id);clips=look.clips;own_moves=feats(look)
    def name(k):
        if k in look.own:return look.own[k]['title']
        if k in clips:return clips[k]['title']
        if k in own_moves:return own_moves[k]
        if k=='climb' and look.collection=='One Piece' and (not CREW_CLIPS.isdisjoint(clips) or 'clip-relay' in clips):return 'Crew rope race'
        if big and k==big[0] and look.routine:return look.routine
        if k=='character_bit':return bit[2] if bit else 'Another little routine'
        return (SUIT.get(k) if iron else tales.get(k)) or titles.get(k) or k.replace('_',' ').capitalize()
    keys=dict.fromkeys((*look.own,*clips,*big,*(k for k in own_moves if k!='character_bit' or k in big),*tales,*(GESTURES if iron and layers(look) else ()),*([k for k in own if k in SMALL] or ['wave'])))
    if 'clip-relay' in clips or not CREW_CLIPS.isdisjoint(clips):keys['climb']=None
    return [(k,name(k)) for k in keys]

class Face(QWidget):
    """The character of the page."""
    figure=CharacterCard.figure
    def __init__(self,o):
        super().__init__();self.o=o;self.entry=self.picture=self.actor=None;self.setFixedSize(52,54)
    def show_(self,entry,picture,actor):self.entry,self.picture,self.actor=entry,picture,actor;self.update()
    def paintEvent(self,e):
        p=QPainter(self)
        try:
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform);rect(p,0,0,52,54,13,col(RAISED))
            p.save()
            try:
                if self.entry:p.translate(3,3);p.scale(.354,.354);self.figure(p,QRectF(0,0,130,136))
            finally:p.restore()
            if not self.entry:stand_in.draw(p,self.actor,26,46,1.9)
        except Exception as ex:
            report.caught(ex,'companion page');stand_in.draw(p,None,26,46,1.9)
        finally:p.end()

class CompanionPage:
    def page_companion(self,title):
        o=self.o;h=self.h;self.follows=[];self.asked=None;self.showing=False
        self.asking=QTimer(self,interval=500);self.asking.timeout.connect(self.tell)
        self.page(title);self.card()
        self.who=self.button(' ','Change',lambda:self.nav.select(self.catalogue_index),' ').row
        self.face=Face(o);self.who.layout().insertWidget(0,self.face,0,Qt.AlignVCenter)
        words=self.who.layout().itemAt(1).layout();words.insertStretch(0);words.addStretch()   # The name and its note stay together beside the picture.
        self.follow(self.toggle('Show companion',self.show_companion,'Off hides it everywhere.'),lambda:not self.hidden())
        both=QWidget();line=QHBoxLayout(both);line.setContentsMargins(0,0,0,0);line.setSpacing(8)
        self.all=Press('All tricks');self.surprise=Press('Surprise me',True);self.all.clicked.connect(self.open_tricks);self.surprise.clicked.connect(self.play_surprise)
        for b in (self.all,self.surprise):line.addWidget(b)
        self.can=self.all.row=self.surprise.row=self.group.add('See what it can do',both,where)
        self.card('How it behaves')
        pick=Segments(often,o['adventure']);self.pace=self.group.add('Does tricks by itself',pick,pace['Normal'])
        pick.picked.connect(lambda v:self.put_in('adventure',v));self.follow(pick,lambda:o['adventure'])
        self.follow(self.toggle('Reacts to what I do',lambda v:self.put_in('react',v),'To music, timers, alerts and your pointer.'),lambda:o['react'])
        self.guests=self.follow(self.toggle('Visitors',self.let_in,' '),lambda:o['guests'] or o['castVisits'])
        self.follow(self.toggle('Speech bubbles',lambda v:self.put_in('sceneDialogue',v),'Words on screen only. No sound.'),lambda:o['sceneDialogue'])
        packs=h.packs
        self.pick('Outfit','outfit',['With the theme','None']+[(k,n) for k,(n,_) in packs.wardrobe.items()]+[(a.id,a.name) for a in sorted(packs.all.values(),key=lambda a:a.name) if a.outfit],
                  'It dresses for the season, unless you choose.',lambda v:(self.set('outfit',v),packs.refresh(True)))
        self.card();self.more=self.button('More options','Show',self.show_more,'Personality, its face, visitors, games and quiet times.')
        first=self.column.count()-1;self.more_options();self.extras=[self.column.itemAt(j).widget() for j in range(first,self.column.count()-1)]
        for w in self.extras:w.hide()
        self.refresh_companion()
    # Small helpers. A control follows its setting, because some settings can be changed in two places.
    def toggle(self,name,fn,hint=''):
        b=Switch(False);b.toggled.connect(fn);b.row=self.group.add(name,b,hint);return b
    def follow(self,control,get):
        if isinstance(control,Switch):control.on=bool(get());control.springs[0].snap(float(control.on))   # In its place from the start.
        self.follows.append((control,get));return control
    def put_in(self,k,v):self.set(k,v);self.refresh_companion()
    def option(self,name,k,choices,hint=''):
        b=Choice(choices,self.o[k]);b.picked.connect(lambda v:self.put_in(k,v));self.group.add(name,b,hint);return self.follow(b,lambda:self.o[k])
    def flag(self,name,k,hint=''):return self.follow(self.toggle(name,lambda v:self.put_in(k,v),hint),lambda:self.o[k])
    def update_companion_library(self):self.refresh_companion()
    def companion(self):return self.h.packs.cast.get(self.o['character'])
    def refresh_companion(self):
        o=self.o;h=self.h;packs=h.packs;look=self.companion()
        for control,get in self.follows:
            v=get()
            if isinstance(control,Switch):control.setChecked(bool(v));continue
            j=next((j for j,a in enumerate(control.choices) if a[0]==v),0)
            if isinstance(control,Segments):control.select(j,tell=False)
            else:blocked=control.blockSignals(True);control.setCurrentIndex(j);control.blockSignals(blocked)
        entries={e['id']:e for e in packs.entries()};name=o['character'] if not self.hidden() else h.absent()[0]
        entry=entries.get(name);actor=packs.cast.get(name)
        self.face.show_(entry,self.companion_picture(entry),actor)
        self.who.title.setText(entry['name'] if entry else 'Your companion')
        days=max(1,int((time.time()-o['born'])/86400)+1)
        self.who.note.setText('Not on this computer yet. Press Change to download it.' if entry and not actor else f"Level {1+o['xp']//10}. {days} day{'s'*(days!=1)} together. Pick from {len(entries)} characters.")
        for b in (self.surprise,self.all):b.setEnabled(look is not None)
        self.guests.row.note.setText('Friends drop by between tricks.' if o['castVisits'] else 'Only guests of the season, a few weeks a year.' if o['guests'] else 'Nobody comes by.')
        self.pace.note.setText(pace.get(o['adventure'],pace['Normal']))
        self.refresh_suit();self.tell()
    def companion_picture(self,entry):
        """The catalogue's picture when it is on this computer. Opening Settings must not ask the internet for one."""
        shot=((entry or {}).get('row') or {}).get('previews',{}).get(entry['look']) if entry else None
        if not shot:return None
        ready=getattr(self,'catalogue_images',{}).get(shot['digest'])
        if ready is not None:return ready
        from packs import CAST
        try:data=character_library.preview('',entry['row'],entry['look'],CAST,self.catalogue_cache(),online=False)
        except Exception:data=None
        return QImage.fromData(data) if data else None
    # Showing and hiding.
    def hidden(self):return self.o['character']=='None'
    def show_companion(self,on,bare=False):
        """Bare: with its face in the notch, also if that was off."""
        o=self.o
        if on:self.h.bring_back(bare)
        else:
            # Nobody stays behind, also no character that is still being downloaded.
            was=[o['character'],o['pet']];self.h.packs.wanted=None;self.set('pet',False);self.set('character','None');o['companionWas']=was;self.h.save()
        self.refresh_companion();self.refresh_catalogue()
    def show_face(self,on):
        """Asking for the face of somebody who is hidden shows the companion too."""
        if self.hidden():self.show_companion(True,on)
        else:self.put_in('pet',on)
    def let_in(self,on):
        """One switch for two kinds of visitors. It remembers which of them were on."""
        o=self.o;keys=('guests','castVisits')
        # Until 1.6.2 a third kind was remembered as well. When only that one was on, both come.
        if on:was=[bool(v) for v in o['visitorsWas'][:2]];new=was if any(was) else [True,True];o['visitorsWas']=[]
        else:o['visitorsWas']=[o[k] for k in keys];new=[False,False]
        for k,v in zip(keys,new):self.set(k,v)
        self.refresh_companion()
    # Tricks.
    def trick_menu(self):
        """Everything the character can do, in the words people know."""
        q=QMenu(self);q.kept=[];h=self.h;packs=h.packs;look=self.companion()
        q.setStyleSheet(f'QMenu{{background:#26262a;color:{TEXT};border:1px solid #3a3a40;border-radius:10px;padding:5px;font-size:12px}} QMenu::item{{padding:6px 22px 6px 16px;border-radius:6px}} '
                        f'QMenu::item:selected{{background:#34343a}} QMenu::item:disabled{{color:{MUTED}}} QMenu::separator{{height:1px;background:#3a3a40;margin:5px 8px}}')
        def add(menu,text,fn,on=True):
            a=menu.addAction(text.replace('&','&&'));a.setEnabled(on);a.triggered.connect(lambda *_:fn());q.kept.append(a)
        def deeper(text):
            m=QMenu(text,q);q.addMenu(m);q.kept.append(m);return m   # Qt drops a menu that nobody holds.
        if look:
            stage=h.cast.stage;guide=getattr(stage,'director',None);away=bool(guide and guide.destination())
            rows=[r for r in tricks(look) if away or r[0] not in ('portal','transfer')]
            tiny=[r for r in rows if r[0] in SMALL];rows=[r for r in rows if r[0] not in SMALL];room=12-len(tiny)
            if len(rows)<=room+2:room=len(rows)
            for k,text in rows[:room]+tiny:add(q,text,lambda k=k,text=text:self.play_trick(k,text))
            games=deeper('Play together')
            for k,text in PLAY.items():add(games,text,lambda k=k,text=text:self.play_trick(k,text))
            if rows[room:]:
                more=deeper('More tricks')
                for k,text in rows[room:]:add(more,text,lambda k=k,text=text:self.play_trick(k,text))
            partner=packs.cast.get(look.partner);mates=packs.castmates(look);gather=len(mates)>=2 and any(k not in SMALL for k in look.tricks)
            if partner or gather:q.addSeparator()
            if partner:add(q,'Invite '+partner.name,lambda:self.play_trick('cast_visit',partner.name+' visits'))
            if gather:add(q,'Gather the cast',lambda:self.play_trick('cast_ensemble',titles['cast_ensemble']))
        return q
    def open_tricks(self):
        q=self.trick_menu();q.setAttribute(Qt.WA_DeleteOnClose);q.popup(self.all.mapToGlobal(QPoint(0,self.all.height()+4)))
    def play_trick(self,key,text):
        stage=self.h.cast.stage
        if not stage:self.tell();return
        stage.request_trick(key);self.asked=(key,text);self.tell()
    def play_surprise(self):
        look=self.companion();stage=self.h.cast.stage
        if not look:return
        names=dict(tricks(look));last=stage and (stage.pending_trick or stage.lasttrick)
        pool=[k for k in (*(k for k in names if k in look.tricks),*getattr(stage,'stories',())) if k!=last];big=[k for k in pool if k not in SMALL]
        if stage and stage.toy and last!='theme':big.append('theme')
        pool=big or pool or ['wave'];guide=getattr(stage,'director',None)
        key=guide.choose(pool) if guide and (layers(look) or stories.available(look)) else random.choice(pool)
        self.play_trick(key,names.get(key) or titles.get(key) or key.replace('_',' ').capitalize())
    def tell(self):
        """Say what is playing, for as long as it plays."""
        stage=self.h.cast.stage;key,text=self.asked or ('','')
        if key and stage and stage.pending_trick==key:say=f'Up next: {text}. It waits until the notch is free.'
        elif key and stage and stage.performing and stage.lasttrick==key:say=f'Playing: {text}.'
        else:say='';self.asked=None
        self.can.note.setText(say or self.why_not() or where)
        if say and not self.asking.isActive():self.asking.start()
        elif not say:self.asking.stop()
    def why_not(self):
        """What is in the way of a trick, if anything."""
        o=self.o;h=self.h
        if self.hidden():return 'Show the companion first.'
        if not self.companion():return 'Press Change to download it first.'
        if not o['motion']:return 'Turn on Animate under Appearance to see tricks.'
        return '' if h.cast.stage else 'Tricks need a notch at the top of a display.'
    # The rest.
    def show_more(self):
        self.showing=not self.showing;self.more.setText('Hide' if self.showing else 'Show')
        for w in self.extras:w.setVisible(self.showing)
        self.refresh_suit();page=self.more.window().stack.currentWidget()
        def down():
            # The options open below the edge of the window, where nobody would notice them.
            try:page.verticalScrollBar().setValue(self.more.row.mapTo(page.widget(),QPoint(0,0)).y()-12 if self.showing else 0)
            except RuntimeError:pass
        QTimer.singleShot(0,down)
    def more_options(self):
        o=self.o;h=self.h
        self.suit=self.card();self.modes=Segments(BEHAVIOURS,'Playful');self.manner=self.suit.add('Personality',self.modes,'What it likes to do. Each character has its own.',True)
        self.modes.picked.connect(self.change_style);self.friend=self.suit.add('Friendship',None,' ')
        levels=Segments(('Off','On events','Often'),o['displayActions']);self.acts=self.suit.add('Big moves across the display',levels,' ',True);levels.setAccessibleName('Big moves across the display')
        levels.picked.connect(lambda v:self.put_in('displayActions',v));self.follow(levels,lambda:o['displayActions'])
        fights=Segments(('Off','On events','Sometimes','Often'),o['portalFights']);self.fights=self.suit.add('Portal fights',fights,'Somebody steps out of a portal and Iron Man fights them. On events: when a timer ends.',True);fights.setAccessibleName('Portal fights')
        fights.picked.connect(lambda v:self.put_in('portalFights',v));self.follow(fights,lambda:o['portalFights'])
        self.foes=FoePicker(h);self.foes.changed.connect(lambda rows:(self.set('battleFoes',rows),self.explain_foes()));self.foes_row=self.suit.add('Opponents',self.foes,' ',True)
        self.group=self.suit;self.hats=self.option('Hat','hat',HATS,'For when its outfit has none. Every level brings a new one: pat it, feed it or play with it.');self.dress=self.option('Dressed for','scene',(('Plain','Every day'),'Christmas','Gaming'))
        self.card('In the notch')
        self.follow(self.toggle('Face in the notch',self.show_face,'It looks out of the closed notch too.'),lambda:o['pet'] and not self.hidden())
        self.card('Visitors')
        self.flag('Visitors of the season','guests','Such as a lion dancer for Lunar New Year.')
        self.flag('Friends from the same collection','castVisits','A partner drops by between tricks.')
        self.card('Play together')
        games=Segments(list(LEVELS),o['screenPlay']);self.group.add('Games that fill the display',games,'Bubbles, planes, a ribbon or stars. Sometimes: it starts one by itself. Clicks go through to your apps. Double-click the companion for the ball, right-click it for all games.',True)
        games.picked.connect(lambda v:self.put_in('screenPlay',v));self.follow(games,lambda:o['screenPlay'])
        self.card('Quiet times')
        still=Segments(['Automatic','Always','Never'],o['chill']);self.group.add('Keep calm',still,'Only small moves: no big tricks and no visits. Automatic does this during a focus timer or a full-screen app.',True)
        still.picked.connect(lambda v:self.put_in('chill',v));self.follow(still,lambda:o['chill'])
        self.flag('Gentle tricks only','calm','Nothing wild.')
        self.flag('Notice the app in front','notice','Drift reads only the name of the program.')
    def change_style(self,style):
        look=self.companion()
        if look:remember(self.o,look.id,'suitBehaviour',style);self.h.save();self.refresh_suit()
    def refresh_suit(self):
        """Personality and friendship. Only characters that remember what they played have them."""
        look=self.companion();has=bool(look and (layers(look) or stories.available(look)));self.suit.setVisible(self.showing and has)
        if not has:return
        own=events(look);iron=look.id=='iron-man' and bool(layers(look));self.acts.setVisible(bool(own));self.fights.setVisible(iron);self.foes_row.setVisible(iron);self.acts.note.setText(own+' Often adds more in between.')
        if iron:self.foes.refresh();self.explain_foes()
        self.hats.replace_choices([(k,k) for k in HATS[:1+self.o['xp']//10] if iron or k not in ('Bow','Sprout')],self.o['hat'])
        self.dress.replace_choices([('Plain','Every day'),('Christmas','Christmas'),*([('Gaming','Gaming')] if iron else [])],self.o['scene'])
        data=profile(self.o,look.id);names=dict(tricks(look));title=look.name+' personality'
        self.manner.title.setText(title);self.modes.setAccessibleName(title);self.modes.select(BEHAVIOURS.index(data['behaviour']),tell=False)
        self.friend.title.setText(f"Friendship {data['friendship']}")
        coming=next(((k,n) for k,n in (UNLOCKS if look.id=='iron-man' else CAST_UNLOCKS).items() if k not in data['unlocked']),None);last=data['recent'][-1] if data['recent'] else None
        self.friend.note.setText((f'Last played: {names[last]}. ' if last in names else '')+(f'From friendship {coming[1]} it also does “{names.get(coming[0],coming[0])}” by itself.' if coming else 'It does all its tricks by itself.')+' Every trick makes it grow.')
    def explain_foes(self):
        self.foes_row.note.setText('Who can come out of the portal. Characters you download join by themselves.' if self.foes.on else 'Nobody is picked, so there are no portal fights.')
