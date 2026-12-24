"""Settings window."""
from island import *
from controls import *
import relay,updater,random
from screen_play import PLAY,LEVELS
from more_settings import MorePages
from catalogue import CataloguePage
from foe_picker import FoePicker
from PySide6.QtWidgets import QFileDialog,QScrollArea,QStackedWidget
modes=['All displays','Primary only','Follow pointer','Follow active window','Custom']
slots=['Time','Date','Weather','Battery','Water','Processor','Memory','Volume','Next task','Next meeting','Device battery','Companion','Music bars','Nothing']
accents={'Mint':'#85e6ca','Tangerine':'#ffa274','Lavender':'#c7b0ff','Sky':'#79bfff','Rose':'#ff9fb5','Lemon':'#f2dc7a','White':'#ffffff'}
pages=[('General','Setup'),('Time and date','Clock'),('Notch','Tools'),('Appearance','Palette'),('Activity','Alerts'),('Meetings','Meeting'),('Files','Shelf'),('Features','Apps'),
    ('Displays','Screen'),('Companion','Paw'),('Characters','Pet'),('Wellbeing','Wellbeing'),('About','Info')]
class Preferences(CataloguePage,MorePages,QWidget):
    def __init__(self,h,index=0):
        super().__init__()
        self.h=h;o=self.o=h.o
        self.setWindowTitle('Drift settings');self.setWindowIcon(h.icon)
        area=(h.app.screenAt(QCursor.pos()) or h.app.primaryScreen()).availableGeometry()
        self.setMinimumSize(720,460);self.resize(min(868,area.width()-40),min(664,area.height()-60))
        self.setObjectName('prefs')
        self.setStyleSheet(f"""#prefs,#page,QStackedWidget,QScrollArea{{background:{PAGE};border:none}}
        QLabel{{color:{TEXT};background:transparent}} QToolTip{{background:#222226;color:white;border:1px solid #3a3a40;padding:4px}}
        QListView{{background:#26262a;border:1px solid #3a3a40;border-radius:13px;outline:none;padding:5px 0}}
        QScrollBar:vertical{{background:transparent;width:9px;margin:6px 2px 6px 0}} QScrollBar::handle:vertical{{background:#38383e;border-radius:3px;min-height:36px}}
        QScrollBar::handle:vertical:hover{{background:#4c4c54}} QScrollBar::add-line,QScrollBar::sub-line,QScrollBar::add-page,QScrollBar::sub-page{{height:0;background:transparent}}""")
        self.match()
        out=QHBoxLayout(self);out.setContentsMargins(14,16,0,0);out.setSpacing(6)
        side=QVBoxLayout();out.addLayout(side);self.nav=Nav(pages);side.addWidget(self.nav);side.addStretch();side.addWidget(Credit(),0,Qt.AlignLeft);side.addSpacing(14)
        self.stack=QStackedWidget();out.addWidget(self.stack,1)
        for name,_ in pages:getattr(self,'page_'+name.split()[0].lower())(name)
        h.packs.library_changed.connect(self.refresh_character_library)
        self.nav.picked.connect(self.turn)
        at=next((j for j,(k,_) in enumerate(pages) if k==index),0) if isinstance(index,str) else index
        self.nav.select(at,True)
    def resizeEvent(self,e):
        super().resizeEvent(e)
        # The margins of the page and of a card.
        self.foes.fit(self.stack.width()-80)
    def showEvent(self,e):
        super().showEvent(e)
        try:native.dark_title(self)
        except Exception:pass
    def match(self):
        Look.accent=next(iter(self.h.windows.values())).accent() if self.h.windows else '#85e6ca';Look.motion=self.o['motion']
    def turn(self,j):
        """New page rises into place."""
        self.stack.setCurrentIndex(j);page=self.stack.currentWidget();body=page.widget()
        page.verticalScrollBar().setValue(0)
        if not Look.motion or not self.isVisible():return
        s=Spring(26);s.to=0.;clock=QTimer(page,timerType=Qt.PreciseTimer);last=[time.perf_counter()]
        def frame():
            now=time.perf_counter();s.step(min(.034,now-last[0]),'soft');last[0]=now
            try:body.move(0,round(s.v)-page.verticalScrollBar().value())
            except RuntimeError:clock.stop();return
            if not s.moving:clock.stop();clock.deleteLater()
        clock.timeout.connect(frame);clock.start(8);frame()
    # building blocks
    def page(self,title,sub=''):
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body=QWidget();body.setObjectName('page');scroll.setWidget(body);self.stack.addWidget(scroll)
        self.column=QVBoxLayout(body);self.column.setContentsMargins(22,6,24,28);self.column.setSpacing(12)
        head=QLabel(title);head.setStyleSheet('font-size:26px;font-weight:700;padding:2px 0 4px');f=head.font();self.column.addWidget(head);self.column.addStretch()
        if sub:self.say(sub)
    def put(self,w):self.column.insertWidget(self.column.count()-1,w);return w
    def say(self,text):
        a=QLabel(text);a.setWordWrap(True);a.setStyleSheet(f'color:{MUTED};font-size:12px;padding:0 2px 2px');return self.put(a)
    def card(self,title=''):
        if title:
            a=QLabel(title);a.setStyleSheet('font-size:13px;font-weight:600;padding:8px 2px 0');self.put(a)
        self.group=self.put(Card());return self.group
    def set(self,k,v):self.h.change(k,v);self.match();self.update();[a.update() for a in self.findChildren(Moving)]
    def switch(self,name,k,hint='',fn=None):
        b=Switch(bool(self.o[k]));b.toggled.connect(fn or (lambda v:self.set(k,v)));self.group.add(name,b,hint);return b
    def pick(self,name,k,choices,hint='',fn=None,stack=False):
        b=Choice(choices,self.o[k]);b.picked.connect(fn or (lambda v:self.set(k,v)));self.group.add(name,b,hint,stack);return b
    def segments(self,name,k,choices,hint='',stack=False):
        b=Segments(choices,self.o[k]);b.picked.connect(lambda v:self.set(k,v));self.group.add(name,b,hint,stack);return b
    def slide(self,name,k,low,high,step=1,unit='',hint=''):
        b=Slider(low,high,self.o[k],step,unit);b.moved.connect(lambda v:self.set(k,v));self.group.add(name,b,hint);return b
    def number(self,name,k,low,high,step=1,unit='',zero='',hint=''):
        b=Stepper(low,high,self.o[k],step,unit,zero);b.moved.connect(lambda v:self.set(k,v));self.group.add(name,b,hint);return b
    def button(self,name,text,fn,hint='',prime=False,danger=False):
        b=Press(text,prime,danger);b.clicked.connect(fn);b.row=self.group.add(name,b,hint);return b
    # pages
    def page_general(self,title):
        self.page(title)
        self.card()
        self.switch('Open when I hover','hover');self.number('Wait before opening','dwell',80,1600,20,' ms');self.number('Stay open after I leave','delay',200,4000,100,' ms')
        self.switch('Open with '+('Ctrl + Alt + D' if WIN else 'the menu bar icon'),'hotkey','Works from any app.' if WIN else 'Global shortcuts are available on Windows for now.')
        self.card()
        if native.autostart() is not None:
            b=Switch(bool(native.autostart()))
            def start(v):
                self.h.welcome.settled()
                try:native.autostart(v)
                except OSError:b.setChecked(not v)
            b.signin=True;b.toggled.connect(start);self.group.add('Start when I sign in',b)
        self.switch('Hide in fullscreen apps','fullscreen');self.switch('Quiet mode','quiet','Silences reminders and app notices. Permission requests still come through.')
        self.switch('Show microphone and camera use','sensors','A small dot appears in the notch while an app is listening or watching.')
        self.card('Handy gestures')
        for a,b in (('Pull the notch down','Opens it. Pull further to move it somewhere else.'),('Scroll on the notch','Changes the volume. Hold Shift for brightness.'),('Drop files on the notch','Parks them in the Shelf.'),('Right-click','Shows placement and quick actions.')):self.group.add(a,None,b)
        self.card();self.button('Quit Drift','Quit',QApplication.quit,danger=True)
    def page_time(self,title):
        self.page(title);now=dt.datetime.now();o=self.o
        self.card('Time')
        self.segments('Format','clock24',[(True,now.strftime('%H:%M')),(False,now.strftime('%I:%M').lstrip('0')+now.strftime(' %p'))])
        self.switch('Show seconds','seconds');self.switch('Show AM and PM','ampm','Used with the 12-hour format.')
        self.card('Date')
        self.pick('Style','datefmt',[(k,now.strftime(v)) for k,v in dates.items()]);self.segments('Week starts on','weekstart',['Monday','Sunday'])
        self.card('Weather');self.segments('Temperature','unit',[('Celsius','°C'),('Fahrenheit','°F')])
        city=Press(o['city'] or 'Choose a city');self.group.add('City',city,'Forecasts come from Open-Meteo.')
        def ask():
            i=self.h.current()
            if i:self.h.studio.action(i,'City',0);city.setText(o['city'] or 'Choose a city')
        city.clicked.connect(ask)
    def page_notch(self,title):
        self.page(title,'Changes show on your real notch straight away.')
        self.card('What it shows when idle')
        for k,name in (('left','Left'),('center','Middle'),('right','Right')):self.pick(name,k,slots)
        self.card('Size and shape')
        self.slide('Width','idlew',150,360,2,' px');self.slide('Height','idleh',28,48,1,' px');self.slide('Corner roundness','corner',12,42,1);self.slide('Overall size','scale',75,160,5,'%')
        self.segments('Attach to the top','style',[('Docked','Attached'),('Floating','Floating')]);self.switch('Curved shoulders','shoulders','Blends the notch into the edge of the screen.')
        self.card('Small activities')
        self.switch('Show the song while music plays','musicPill');self.switch('Show the timer while it runs','timerPill')
        self.card('Tabs')
        chips=Chips(tabs[1:],self.o['tabs']);chips.changed.connect(lambda v:self.set('tabs',v));self.group.add('Visible tabs',chips,'Home is always there.',True)
        self.card()
        def reset():
            for k in ('left','center','right','idlew','idleh','corner','scale','style','shoulders','musicPill','timerPill','tabs'):self.o[k]=json.loads(json.dumps(defaults[k]))
            self.set('scale',100);self.h.settings('Notch')
        self.button('Start over','Reset notch',reset,'Puts this page back to how Drift came.')
    def page_appearance(self,title):
        self.page(title)
        self.card('Colour')
        self.pick('Theme','theme',list(themes))
        sw=Swatches(accents,self.o['accent'],self.o['accentc'])
        def paint(k,c):self.o['accentc']=c;self.set('accent',k)
        sw.picked.connect(paint);self.group.add('Accent',sw,'Used with the Dark theme.',True)
        self.slide('Opacity','opacity',50,100,5,'%');self.switch('Shadow','shadow');self.switch('Glow from album art','glow')
        self.card('Themes');packs=self.h.packs;now=dt.datetime.now();key=lambda a:a.name
        self.theme=self.pick('Show','season',[('Automatic','A new one every week'),('Off','None')]+[(a.id,a.name) for a in sorted((a for a in packs.all.values() if a.colors),key=key)],' ',self.season)
        self.seasonnote=self.group.box.itemAt(self.group.box.count()-1).widget().note
        rows=[a for a in packs.all.values() if a.colors and (a.week or a.start)];order=lambda a:packs.days(a,now.date())[0] or now.date().replace(month=12,day=31);rows.sort(key=order)
        at=packs.week(now.date())[2];self.year=Year(rows,rows.index(at) if at in rows else -1);self.group.add(f'All of {now:%Y}',self.year,'Pick a tile, try it on, and keep it if you like it. The dot marks this week.',True)
        box=QWidget();line=QHBoxLayout(box);line.setContentsMargins(0,0,0,0);line.setSpacing(8);self.tryon=Press('Try it on',True);self.keep=Press('Keep it');line.addWidget(self.tryon);line.addWidget(self.keep);self.chosen=self.group.add(' ',box,' ')
        def show(j):
            a=rows[j];l,r=packs.days(a,now.date());when=(f'{l.day} {l:%B} to {r.day} {r:%B}. ' if l else '');self.chosen.title.setText(a.name);self.chosen.note.setText(when+a.about)
        self.year.picked.connect(show);show(self.year.at)
        def wear():
            packs.preview(rows[self.year.at]);i=next((i for i in self.h.windows.values() if i.scr==self.h.app.primaryScreen()),None)
            if i and i.isVisible():i.showpanel('Home');i.leaveAt=time.time()+7
        self.tryon.clicked.connect(wear);self.keep.clicked.connect(lambda:self.theme.setCurrentIndex(next(j for j,a in enumerate(self.theme.choices) if a[0]==rows[self.year.at].id)))
        from PySide6.QtCore import QLocale
        lands=sorted(((k,QLocale.territoryToString(QLocale.codeToTerritory(k))) for k in sorted({r for a in packs.all.values() for r in a.regions}|{'GB','CA','AU','NZ','ZA','NG','KE','PL','GR','UA','AR','CL','CO','PE'})),key=lambda r:r[1])
        home=QLocale.territoryToString(QLocale.system().territory());self.pick('Festivals from','region',[('Automatic',f'My region ({home})')]+lands,'When two festivals fall in one week, the one from here comes first.',lambda v:(self.set('region',v),packs.plans.clear(),packs.refresh(True),self.seasontext()))
        relook=lambda k:lambda v:(self.set(k,v),packs.refresh(True))
        self.switch('Rain when it rains','rainlook','Follows the weather of the city you set. Only with a new theme every week.',relook('rainlook'));self.switch('Stars after sunset','nightlook','',relook('nightlook'))
        self.switch('Get new themes from GitHub','themeSync','Pictures and colours only. A theme can never run code.')
        party=self.button('Celebrate','Confetti',packs.celebrate,'Try the effect of the current theme.');self.party=party;self.seasontext()
        self.card('Scene themes')
        for key in ('desert-night','coffeehouse','rainy-rooftops'):
            if key in packs.all:
                theme=packs.all[key]
                def apply_theme(key=key):
                    index=next(j for j,a in enumerate(self.theme.choices) if a[0]==key)
                    self.theme.setCurrentIndex(index)
                self.button(theme.name,'Apply',apply_theme,theme.about)
        self.switch('Theme particles','themeEffects','Keep the palette and outfits while hiding falling particles and confetti.')
        self.card('Motion')
        self.switch('Animate','motion','Turn off for instant changes and still artwork.')
        self.segments('Speed','speed',['Relaxed','Normal','Fast']);self.segments('Bounce','bounce',['None','Subtle','Playful'])
        self.switch('Grow under the pointer','grow')
    def season(self,v):
        self.set('season',v)
        if v!='Off':self.o['seasonSkip']=''
        p=self.h.packs;p.trial=None;p.refresh(True);self.match();self.seasontext();[a.update() for a in self.findChildren(Moving)]
    def seasontext(self):
        p=self.h.packs;a=p.now;auto=self.o['season']=='Automatic';text='The notch keeps its plain colours.' if not a else f'{a.name} stays on until you change it.'
        if auto:
            day=dt.date.today();l,r,_=p.week(day);b=p.week(r+dt.timedelta(1))[2];text=(f'{a.name} until {r:%A}, {r.day} {r:%B}.' if a else 'Skipped this week.')+(f' Then {b.name}.' if b else '')
        self.seasonnote.setText(text);self.party.row.setVisible(bool(a and a.burst))
    def page_activity(self,title):
        self.page(title,'A second notch slides out of the first when something finishes or needs you.')
        h=self.h
        self.card('Claude Code')
        b=Press('');row=self.group.add('Connection',b,' ');said=row.note
        def state(text=''):
            on=relay.connected();b.setText('Disconnect' if on else 'Connect');b.prime=not on;b.update()
            said.setText(text or ('Connected. Drift hears when a session finishes or asks for something.' if on else 'Adds three hooks to your Claude settings file and saves a backup first. Nothing leaves this computer.'))
        def link():
            try:relay.connect(not relay.connected());state()
            except (OSError,ValueError):state('The Claude settings file could not be read, so nothing was changed.')
        b.clicked.connect(link);state()
        self.switch('Show finished sessions and requests','claude','You can allow or deny a request from the notch. Drift never answers by itself.')
        self.card('Other apps')
        self.switch('Codex','codex','Shows finished runs from its local session logs.')
        self.switch('App notifications','alerts','Shows new notifications from any app. Windows may ask for access.' if WIN else 'Reads visible notification banners. Needs Accessibility access.');self.switch('Group repeats','quietFeed')
        self.limit_rows()
        self.card('Second notch')
        self.segments('Place','signalPlace',[('Beside','Beside the notch'),('Below','Below it')],'Beside keeps your windows uncovered.',True)
        self.segments('Details','signalFold',['Show, then fold','Stay open',('Slim','Slim only')],'Folded notices open again when you point at them.',True)
        self.number('Keep notices for','signalSecs',4,60,1,' s')
        self.button('See how it looks','Try it',lambda:h.relay.push(h.Signal('done','Drift','This is the second notch','It folds away after a few seconds. Point at it to read more.',seconds=self.o['signalSecs'])),prime=True)
    def page_features(self,title):
        self.page(title);h=self.h
        self.card('Music');self.switch('Media controls','media');self.switch('Find missing artwork','covers','For players that send no picture. Looks the song name up in Apple\'s public music search.');self.switch('Synced lyrics','lyrics','Sends the song name to LRCLIB when you open lyrics.')
        self.card('Clipboard and files')
        self.switch('Clipboard history','clipboard','Copies stay in memory for up to a day. Pinned ones are saved in a file only your user account can open, until you unpin them.');self.number('Items to keep','limit',1,100);self.switch('Keep the Shelf after quitting','keepFiles')
        self.card('Computer')
        self.switch('Battery updates','power');self.switch('Headphones, mice and keyboards','gear','Tells you when one connects and when its battery runs low.');self.switch('System monitor','system')
        self.switch('Local activity file','signals','Lets your own scripts post notices through activity.json in the Drift folder.')
        self.button('Drift folder','Open',lambda:h.studio.action(h.current(),'Open folder',0))
    def page_displays(self,title):
        self.page(title);h=self.h;o=self.o
        self.card();self.pick('Show on','mode',modes,'Custom uses the displays switched on below.')
        for s in h.app.screens():
            name=screen_id(s);self.card(name+('  ·  Primary' if s==h.app.primaryScreen() else ''))
            b=Switch(name in o['selected']);b.toggled.connect(lambda v,n=name:self.set('selected',[a for a in o['selected'] if a!=n]+([n] if v else [])));self.group.add('Use in Custom',b)
            c=Segments(['Top','Left','Right','Free'],o['positions'].get(name,['Top'])[0]);c.picked.connect(lambda x,n=name:h.place(n,x,.5,.5 if x!='Top' else 0));self.group.add('Position',c)
        self.card();self.button('Put every notch back in the middle','Centre all',lambda:(h.change('positions',{}),h.settings('Displays')))
    def page_companion(self,title):
        o=self.o;n=min(6,1+o['xp']//10)
        self.page(title,f"Level {1+o['xp']//10}. {(d:=int((time.time()-o['born'])/86400)+1)} day{'s'*(d>1)} old, {o['meals']} meal{'s'*(o['meals']!=1)}. Every ten friendship points unlock a new colour and hat.")
        self.card('Hanging character');packs=self.h.packs
        from plays import SMALL
        from cast_routines import CAST_BITS
        from armour import layers
        from suit_director import BEHAVIOURS, UNLOCKS, CAST_UNLOCKS, profile, remember
        import stories,spider,doom,scarlet,strange,superman,thor
        from performer import hoverer
        from suit_show import SCENES, GESTURES
        def current():return packs.cast.get(o['character'])
        def tricks(look):
            choices=look.tricks
            if look.id=='iron-man' and not layers(look):
                choices=[k for k in choices if k not in SCENES and k not in ('patrol','meteor')]
            return sorted(choices,key=lambda trick:trick in SMALL) or ['wave']
        def moment(look):
            primary,*others=tricks(look)
            return 'character_bit' if 'character_bit' in others else next((t for t in others if t!=primary),None)
        def explain():
            look=current()
            status.title.setText((look.role or look.name) if look else 'Choose a character')
            saved=packs.library.get(o['character'])
            status.note.setText((look.routine or 'Drag the idle character, drop it, or tap it for a wave.')
                                if look else f'Download {saved["name"]} on the Characters page.' if saved
                                else 'Pick a character to play a routine.')
            browse.row.note.setText(f"{look.name}, {packs.library.get(look.id,{}).get('collection') or look.collection}." if look else 'No character is hanging from the notch.')
            partner=packs.cast.get(look.partner) if look else None
            mates=packs.castmates(look) if look else []
            can_gather=len(mates)>=2 and any(trick not in SMALL for trick in look.tricks)
            second=moment(look) if look else None
            bit=CAST_BITS.get(look.id) if second=='character_bit' else None
            routine.setEnabled(look is not None)
            hidden.setEnabled(look is not None)
            surprise.setEnabled(look is not None)
            visit.setEnabled(partner is not None)
            ensemble.setEnabled(can_gather)
            extra.setEnabled(second is not None)
            extra.row.title.setText(bit[2] if bit else 'Character moment')
            routine.row.note.setText('Play the character’s main routine.')
            extra.row.note.setText('A short routine with its own prop and line.' if bit else
                                   'Play another of this character’s tricks.' if second else
                                   'Choose a character with more than one trick.')
            visit.row.note.setText(f'Invite {partner.name}.' if partner else
                                   'Choose a character with a collection partner.')
            ensemble.row.note.setText(f'Bring in {min(len(mates),5)} more from {look.collection}.' if can_gather else
                                      'Choose a character with a group routine in a collection of at least three.')
            surprise.row.note.setText('Try a different trick or the current theme’s toy.')
            clips=look.clips if look else {}
            clip_card.setVisible(bool(clips))
            if clips:
                is_crew=look.collection=='One Piece'
                clip_row.title.setText('Character actions' if is_crew else 'Imported actions')
                clip_row.note.setText('Download more crew members in Characters for shared scenes.'
                                      if is_crew and len(mates)<9 else 'Choose a routine to play on your desktop.')
                choices=[(key,clip['title']) for key,clip in clips.items()]
                if is_crew:
                    from cast import CREW_CLIPS
                    if not CREW_CLIPS.isdisjoint(clips) or 'clip-relay' in clips:
                        choices.append(('climb','Crew rope race'))
                if clip_picker.choices!=choices:clip_picker.replace_choices(choices,choices[0][0])
                clip_picker.setAccessibleName(look.name+' action')
                routine.row.note.setText(choices[0][1])
                if second in clips:extra.row.title.setText(clips[second]['title'])
                update_clip()
            self.refresh_suit()
        def perform(button,action):
            look=current()
            if not look:return
            explain()
            stage=self.h.cast.stage
            if not stage:
                button.row.note.setText('Turn on Animate to play an adventure.' if not o['motion']
                                        else 'Show a notch at the top of a display to play an adventure.')
                return
            trick=action
            if action=='routine':
                trick=tricks(look)[0]
            elif action=='moment':
                trick=moment(look)
            elif action=='surprise':
                previous=stage.pending_trick or stage.lasttrick
                choices=[t for t in (*tricks(look),*getattr(stage,'stories',())) if t!=previous]
                adventures=[t for t in choices if t not in SMALL]
                if stage.toy and previous!='theme':adventures.append('theme')
                pool=adventures or choices or tricks(look)
                director=getattr(stage,'director',None)
                trick=director.choose(pool) if director and (layers(look) or stories.available(look)) else random.choice(pool)
            if not trick:return
            started=stage.request_trick(trick)
            if started:
                button.row.note.setText('Playing on '+(stage.i.name or 'this display')+'.')
            else:
                button.row.note.setText('Up next when the notch is free.')
        browse=self.button('Character','Browse characters',lambda:self.nav.select(self.catalogue_index),' ')
        def hide():
            self.set('character','None');explain();self.refresh_catalogue()
        hidden=self.button('No character','Hide',hide,'Leave the notch empty. Pick a card on the Characters page to bring one back.')
        status=self.group.add('Hanging companion',None,'Pick a character to see their role and routine.')
        routine=self.button('Signature routine','Play routine',lambda:perform(routine,'routine'),' ',prime=True)
        extra=self.button('Character moment','Play moment',lambda:perform(extra,'moment'),' ')
        visit=self.button('Collection partner','Invite',lambda:perform(visit,'cast_visit'),' ')
        ensemble=self.button('Group scene','Gather the cast',lambda:perform(ensemble,'cast_ensemble'),' ')
        surprise=self.button('More adventures','Surprise me',lambda:perform(surprise,'surprise'),' ')
        self.switch('Collection visits','castVisits','Sometimes a partner drops by between adventures.')
        self.card('Play together')
        play=Choice(list(PLAY.items()),'fetch',222);play.setAccessibleName('Something to play')
        self.group.add('Something to play',play,'Double-click the companion for the ball, stroke it with the pointer, or right-click it for this list.')
        play_now=self.button('Play it now','Start',lambda:perform(play_now,play.choices[play.currentIndex()][0]),' ',prime=True)
        self.segments('Screen effects','screenPlay',list(LEVELS),'The companion leaves the notch and performs them, as one game across every display with a notch. Sometimes also plays them between adventures. Clicks go through to your apps.',True)
        clip_card=self.card()
        clip_picker=Choice([('none','Choose an action')],'none',312)
        clip_picker.view().setMinimumWidth(390)
        clip_row=clip_card.add('Imported actions',clip_picker,'Choose an action included with this sprite.')
        clip_play=self.button('Selected action','Play action',lambda:perform(
            clip_play,clip_picker.choices[clip_picker.currentIndex()][0]),' ',prime=True)
        def update_clip():
            look=current()
            if not look or clip_picker.currentIndex()<0:return
            key=clip_picker.choices[clip_picker.currentIndex()][0]
            if key=='climb':
                clip_play.row.title.setText('Crew rope race')
                clip_play.row.note.setText('Race a visiting crewmate or practice solo.')
                return
            clip=look.clips.get(key)
            if not clip:return
            clip_play.row.title.setText(clip['title'])
            clip_play.row.note.setText(f"{sum(clip['ms'])/1000:g} seconds · {len(clip['frames'])} frames")
        clip_picker.picked.connect(lambda _:update_clip())
        suit_card=self.card()
        modes=Segments(BEHAVIOURS,'Playful')
        personality=suit_card.add('Personality',modes,'Saved separately for each character. Adventures sets the frequency.',True)
        def change_style(style):
            look=current()
            if not look:return
            remember(o,look.id,'suitBehaviour',style)
            self.h.save()
            refresh_suit()
        modes.picked.connect(change_style)
        actions=Segments(('Off','On events','Often'),o['displayActions'])
        actions.setAccessibleName('Display actions')
        actions.picked.connect(lambda level:self.set('displayActions',level))
        suit_note='On events: the HUD on the hour, before a meeting or when Claude Code needs you, and a suit-up when you return. Often adds more in between. Clicks go through to your apps.'
        actions_row=suit_card.add('Display actions',actions,suit_note,True)
        fights=Segments(('Off','On events','Sometimes','Often'),o['portalFights'])
        fights.setAccessibleName('Portal fights')
        fights.picked.connect(lambda level:self.set('portalFights',level))
        fights_row=suit_card.add('Portal fights',fights,'Someone steps out of a portal, on each display in turn. Iron Man notices, flies over and fights them. On events: when a timer ends. Sometimes: also after every two other adventures. Often: after every other adventure. Adventures sets the time in between.',True)
        foes=self.foes=FoePicker(self.h)
        foes.changed.connect(lambda rows:(self.set('battleFoes',rows),explain_foes()))
        foes_row=suit_card.add('Opponents',foes,' ',True)
        def explain_foes():
            foes_row.note.setText('Who can come out of the portal. Characters you download join automatically.' if foes.on
                                  else 'Nobody is selected, so there are no portal fights.')
        meters=suit_card.add('Suit memory',None,' ')
        suit_names={**SCENES,**GESTURES,'repulsor':'Repulsor test','character_bit':'Diagnostics',
               'patrol':'Walk and turn','meteor':'Meteor watch','wave':'Wave',
               'climb':'Climb','swing':'Swing'}
        select=Choice(list(suit_names.items()),'assembly',222)
        select.setAccessibleName('Iron Man adventure')
        suit_card.add('Try an adventure',select,'Play any scene, including ones still unlocking.')
        preview=self.button('Selected adventure','Play',lambda:perform(
            preview,select.choices[select.currentIndex()][0]),' ',prime=True)
        def refresh_suit():
            look=current()
            show=bool(look and (layers(look) or stories.available(look)))
            suit_card.setVisible(show)
            if not show:return
            iron=look.id=='iron-man'
            webs=spider.available(look)
            monarch=doom.ready(look)
            witch=scarlet.ready(look)
            asgardian=thor.ready(look)
            kryptonian=superman.ready(look)
            sorcerer=strange.ready(look)
            actions_row.setVisible(iron or webs or monarch or witch or sorcerer or kryptonian or asgardian)
            actions_row.note.setText('Spider-Sense warns you about meetings and requests. Spider-Man slingshots when a timer ends, climbs the wall on the hour and waves when you return. Often adds more between events.' if webs else suit_note)
            if monarch:
                actions_row.note.setText('Doom raises a force field for meetings and requests, charges his gauntlets on the hour or when a timer ends, and summons a double when you return.')
            if asgardian:
                actions_row.note.setText('Thor recalls Mjolnir for meetings and requests, calls thunder for timers, flies on the hour and opens the Bifrost when you return.')
            elif kryptonian:
                actions_row.note.setText('Superman stops a meteor for meetings and requests, claps when a timer ends and recharges in sunlight on the hour or when you return.')
            if sorcerer:
                actions_row.note.setText('Doctor Strange opens portals for meetings and when you return, summons shields for requests, and rewinds time on the hour or when a timer ends.')
            if witch:
                actions_row.note.setText('Scarlet Witch weaves a hex for meetings and requests, releases butterflies on the hour or when a timer ends, and dreamwalks when you return.')
            fights_row.setVisible(iron)
            foes_row.setVisible(iron)
            if iron:
                foes.refresh()
                explain_foes()
            names=suit_names if iron else {**stories.names(look),**{k:k.replace('_',' ').capitalize() for k in look.tricks}}
            if webs:names.update(spider.MOVES)
            if asgardian:names.update(thor.MOVES,character_bit="Inspect an Asgardian rune")
            if kryptonian:names.update(superman.MOVES,character_bit='Take a photo for the Daily Planet')
            if sorcerer:names.update(strange.MOVES,character_bit='Inspect the Eye of Agamotto')
            if witch:names.update(scarlet.MOVES,character_bit='Study a rune')
            if monarch:names.update(doom.MOVES,character_bit='Inspect the crown')
            if not iron and look.routine:
                main=next((k for k in look.tricks if k not in SMALL),None)
                if main:names[main]=look.routine
            title=look.name+' personality'
            personality.title.setText(title)
            modes.setAccessibleName(title)
            select.setAccessibleName(look.name+' adventure')
            choices=list(names.items())
            if select.choices!=choices:select.replace_choices(choices,choices[0][0])
            choose_suit()
            data=profile(o,look.id)
            modes.select(BEHAVIOURS.index(data['behaviour']),tell=False)
            if not iron:status.title.setText(stories.profile(look.id)[0])
            meters.title.setText('  ·  '.join(f'{name.capitalize()} {data[name]}' for name in
                                  ('energy','curiosity','confidence','friendship')))
            upcoming=next(((k,n) for k,n in (UNLOCKS if iron else CAST_UNLOCKS).items() if k not in data['unlocked']),None)
            last=data['recent'][-1] if data['recent'] else None
            history=f'Last played {names[last]}. ' if last in names else ''
            meters.note.setText(history+(f'{names[upcoming[0]]} joins automatic adventures at '
                                        f'friendship {upcoming[1]}.' if upcoming else
                                        'All automatic adventures unlocked.'))
        self.refresh_suit=refresh_suit
        def choose_suit():
            preview.row.title.setText(select.currentText())
            key=select.choices[select.currentIndex()][0]
            if key in ('portal','transfer') and current() and spider.available(current()):
                note='Shoot a web and swing to the other notch when two displays are active.'
            elif key in ('portal','transfer') and current() and hoverer(current()):
                note='Open a pair of portals and cross to the other notch when two displays are active.'
            elif key in ('portal','transfer'):
                note='On two visible top notches, fly to the other display.'
            else:note='Plays on this character’s display.'
            preview.row.note.setText(note)
        select.picked.connect(lambda _:choose_suit())
        update_scene=self.scene_controls()
        def refresh():
            explain()
            update_scene()
        self.update_companion_library=refresh
        refresh()
        self.card('Pet')
        self.switch('Show companion','pet');self.segments('Pet','animal',animals,stack=True)
        self.pick('Colour','fur',list(enumerate(furs[:n])));self.pick('Hat','hat',hats[:n],'Worn when the outfit has none.');self.pick('Scene','scene',['Plain','Christmas','Autumn','Gaming'])
        self.card('Outfit and behaviour')
        self.pick('Outfit','outfit',['With the theme','None']+[(k,n) for k,(n,_) in packs.wardrobe.items()]+[(a.id,a.name) for a in sorted(packs.all.values(),key=lambda a:a.name) if a.outfit],'For the character and the pet.',lambda v:(self.set('outfit',v),packs.refresh(True)))
        self.segments('Adventures','adventure',['Calm','Normal','Lively'],'How often something happens.',True)
        self.segments('Chill Mode','chill',['Automatic','Always','Never'],'Conversations pause. Automatic applies during a focus timer or in fullscreen apps.',True)
        self.switch('Guests','guests','Some themes bring a visitor, such as a lion dancer for Lunar New Year.')
        self.card('Behaviour');self.switch('Reactions','react');self.switch('Calm personality','calm');self.switch('Notice the current app','notice','Uses only the name of the program in front.')
        self.switch('Take walks on the desktop','roam');self.number('Time between walks','interval',2,180,1,' min')
    def refresh_character_library(self):
        self.update_companion_library()
        self.refresh_catalogue()
    def scene_controls(self):
        from cast_scenes import (SCENES,FREQUENCIES,TARGET_ANY,TARGET_PRIMARY,TARGET_POINTER,
                                 SCENE_POOL_ALL,SCENE_POOL_PACKS,SCENE_POOL_CROSSOVERS,SCENE_POOL_CLASSIC)
        director=self.h.cast.scenes
        SCENES=director.available()
        if not SCENES:return lambda:None
        self.card('Visits and conversations')
        options=[
            (SCENE_POOL_PACKS,'Pack visits only'),(SCENE_POOL_CROSSOVERS,'Crossovers only'),
            (SCENE_POOL_ALL,'All visits'),('Match the theme','Match the theme'),
            (SCENE_POOL_CLASSIC,'Breaking Bad + Friends'),
        ]
        if not any(s.crossover for s in SCENES.values()):options=[option for option in options if option[0]!=SCENE_POOL_CROSSOVERS]
        options.extend((key,scene.title) for key,scene in SCENES.items())
        self.pick('Automatic scenes','scenePack',options,
                  'Rotate within a group or show one scene at the chosen interval.')
        self.pick('Visit frequency','sceneFrequency',list(FREQUENCIES),
                  'Automatic visits wait if you are away, watching a preview, using the notch, or in Chill Mode.')
        displays=[(TARGET_ANY,'Any visible top notch'),(TARGET_PRIMARY,'Primary display'),(TARGET_POINTER,'Display under pointer')]
        displays.extend(('screen:'+name,name) for name in self.h.windows)
        saved=self.o['sceneDisplay']
        if saved.startswith('screen:') and not any(k==saved for k,_ in displays):
            displays.append((saved,'Disconnected display'))
        self.pick('Visit display','sceneDisplay',displays,'A specific display needs a visible top notch. Changes apply to the next visit.')
        self.switch('Dialogue bubbles','sceneDialogue','Speech is shown on screen. It does not use audio or a microphone.')
        first=next(iter(SCENES))
        manual=Choice([(key,scene.title) for key,scene in SCENES.items()],first,width=226)
        manual.setAccessibleName('Choose a scene to play')
        info=self.group.add('Scene to play',manual,SCENES[first].collection)
        def missing():
            scene=SCENES[manual.choices[manual.currentIndex()][0]]
            return [slug for slug in scene.actors if slug not in self.h.packs.cast]
        def describe(key=None):
            packs=self.h.packs
            scene=SCENES[manual.choices[manual.currentIndex()][0]]
            absent=missing()
            known=all(slug in packs.library for slug in absent)
            if absent:
                names=[packs.library.get(slug,{}).get('name',slug.replace('-',' ').title()) for slug in absent]
                info.note.setText('Needs '+', '.join(names)+'.')
            else:
                info.note.setText(scene.collection+' · '+', '.join(packs.cast[slug].name for slug in scene.actors))
            download.row.setVisible(bool(absent))
            download.setEnabled(bool(absent) and known and not packs.library_job)
            download.row.note.setText('Download the missing characters for this scene.' if known else 'Open the Characters page to check GitHub for them.')
            play.setEnabled(not absent)
        def preview():
            key=manual.choices[manual.currentIndex()][0]
            error=director.start(key)
            play.row.note.setText(error or ('Playing '+SCENES[key].title+'.'))
            stop_scene.row.note.setText('End the visit and bring the hanging character back.')
        manual.picked.connect(describe)
        play=self.button('Play the selected visit','Play scene',preview,'Play on the selected Visit display.',prime=True)
        download=self.button('Get the scene cast','Download cast',
                             lambda:self.h.packs.install_characters(missing()),' ')
        def stop():
            if not director.window:
                stop_scene.row.note.setText('There’s no scene playing.')
                return
            director.stop()
            stop_scene.row.note.setText('Scene ended.')
            play.row.note.setText('Play on the selected Visit display.')
        stop_scene=self.button('End the current scene','Stop',stop,'End the visit and bring the hanging character back.')
        return describe
    def page_wellbeing(self,title):
        self.page(title)
        self.card('Water');self.number('Remind me every','drink',0,240,5,' min','Off');self.number('Daily glasses','goal',1,24)
        self.button('Glasses today','Reset',lambda:self.set('water',0))
        self.card('Breaks');self.number('Stretch every','rest',0,240,5,' min','Off');self.number('Break length','breaklen',1,60,1,' min');self.number('Rest my eyes every','eyes',0,120,5,' min','Off','Look 20 feet away for 20 seconds.')
        self.card('Focus');self.number('Daily focus goal','focusgoal',5,600,5,' min');self.switch('Pause when I step away','autoPause');self.switch('Start breaks by itself','autoBreak')
        self.card('Active hours');self.number('From','start',0,23,1,':00');self.number('Until','end',1,24,1,':00');self.switch('Skip reminders while I am away','smart')
    def page_about(self,title):
        self.page(title);u=self.h.updater
        self.card();self.group.add('Drift '+u.version,None,'An independent companion for Windows and macOS. No account, no telemetry. Settings stay on this computer.')
        self.card('Updates')
        if u.managed:
            self.group.add('Managed by Microsoft Store',None,'Use Microsoft Store to check for app updates. Theme downloads are controlled in Appearance.')
            self.report_card();self.put(Credit(15))
            return
        b=Press('Check now');row=self.group.add('Status',b,' ')
        def state():
            s,r=u.state,u.release
            text={'checking':'Checking GitHub…','found':f"Drift {r['version']} is ready." if r else '','loading':f"Downloading {r['version']}…" if r else '','staged':'Ready to install.','installing':'Installing…','offline':'GitHub could not be reached. Drift will try again.'}.get(s,'')
            if not u.repo:text='Updates start once Drift has its GitHub repository.'
            elif not text:text='You have the newest version.' if s=='current' else 'Not checked yet.' if not self.o['checkedAt'] else ''
            if u.repo and self.o['checkedAt'] and s not in ('checking','loading','installing'):
                at=dt.datetime.fromtimestamp(self.o['checkedAt']);text+=' Last checked '+('today' if at.date()==dt.date.today() else at.strftime('%d %b').lstrip('0'))+' at '+clocktext(self.o,at,False)+'.'
            row.note.setText(text.strip());b.prime=s in ('found','staged');b.setText('Update' if b.prime else 'Check now');b.setVisible(bool(u.repo) and s not in ('checking','loading','installing'))
        def press():
            if u.state=='found':
                u.answer('update')
            elif u.state=='staged':u.install()
            else:u.check(True)
            state()
        b.clicked.connect(press);u.changed.connect(state);self.state=state;state()
        self.segments('When there is an update','updates',['Ask me','Automatic','Off'],'Ask me shows it in the second notch. Automatic installs it while you are away.',True)
        self.pick('Check','checkEvery',list(updater.hours))
        self.report_card();self.put(Credit(15))
    def report_card(self):
        self.card('If something goes wrong')
        def copy():
            clips.put([report.text(self.h)]);b.setText('Copied');QTimer.singleShot(1600,b,lambda:b.setText('Copy report'))
        b=self.button('Problem report','Copy report',copy,'Version, system and recent errors. Nothing is sent. Read it before you share it.')
    def closeEvent(self,e):
        try:self.h.updater.changed.disconnect(self.state)
        except (RuntimeError,TypeError):pass
        super().closeEvent(e)
