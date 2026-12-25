"""Settings window. Eight short pages. What few people need waits behind More options, and the search finds all of it."""
from island import *
from controls import *
import updater
from more_settings import MorePages
from catalogue import CataloguePage
from companion_page import CompanionPage
from finder import FindPage
from notch_picture import Shown
from PySide6.QtCore import QLocale
from PySide6.QtGui import QKeySequence,QShortcut
from PySide6.QtWidgets import QGridLayout,QScrollArea,QStackedWidget
modes=[('All displays','All displays'),('Primary only','Main display only'),('Follow pointer','The one with the pointer'),('Follow active window','The one I work on'),('Custom','Only the ones I pick')]
slots=['Time','Date','Weather','Battery','Water','Processor','Memory','Volume','Next task','Next meeting','Device battery','Companion','Music bars','Nothing']
accents={'Mint':'#85e6ca','Tangerine':'#ffa274','Lavender':'#c7b0ff','Sky':'#79bfff','Rose':'#ff9fb5','Lemon':'#f2dc7a','White':'#ffffff'}
pages=[('General','Setup'),('Look','Palette'),('Notch','Tools'),('Companion','Paw'),('Notifications','Alerts'),('Reminders','Wellbeing'),('Music and files','Music'),('About','Info')]
under={'Characters':'Companion','All themes':'Look'}   # Pages without a place in the menu, and the page that leads to them.
# Names of pages up to Drift 1.7.0 and of widgets, and where their settings are: the page, and the setting when it is about one.
places={'Time and date':('General','Clock'),'Appearance':('Look',''),'Activity':('Notifications',''),'Meetings':('Reminders',''),'Files':('Music and files',''),'Features':('Music and files',''),'Displays':('Notch','Show it on'),'Wellbeing':('Reminders',''),
    'AI usage':('Notifications','Show limits and tokens'),'Alerts':('Notifications','Another app sends a notification'),'System':('Music and files','System monitor'),'Media':('Music and files','Music controls'),'Clipboard':('Music and files','Remember what I copy')}
class Sheet:
    """One page, and what its More options button shows."""
    def __init__(self,name,scroll,column,head):self.name,self.scroll,self.column,self.head=name,scroll,column,head;self.back=self.more=None;self.first=0;self.extras=[];self.showing=False
class Trio(QWidget):
    """Three lists under the picture of the notch, one for each part of it."""
    def __init__(self,picture,lists):
        super().__init__();g=QGridLayout(self);g.setContentsMargins(0,0,0,0);g.setHorizontalSpacing(12);g.setVerticalSpacing(5);g.addWidget(picture,0,0,1,3);self.picture,self.lists=picture,[a for _,a in lists]
        for j,(name,a) in enumerate(lists):
            t=QLabel(name);t.setStyleSheet(f'color:{MUTED};font-size:13px');a.setAccessibleName(name);g.addWidget(t,1,j);g.addWidget(a,2,j)
    def fit(self,width):
        width=min(640,width);self.picture.fit(width)
        for a in self.lists:a.setFixedWidth((width-24)//3);a.view().setMinimumWidth(max(170,a.width()))
class Preferences(CompanionPage,CataloguePage,MorePages,FindPage,QWidget):
    def __init__(self,h,index=0):
        super().__init__()
        self.h=h;o=self.o=h.o
        self.setWindowTitle('Drift settings');self.setWindowIcon(h.icon)
        area=(h.app.screenAt(QCursor.pos()) or h.app.primaryScreen()).availableGeometry()
        self.setMinimumSize(720,460);self.resize(min(900,area.width()-40),min(736,area.height()-60))
        self.setObjectName('prefs')
        self.setStyleSheet(f"""#prefs,#page,QStackedWidget,QScrollArea{{background:{PAGE};border:none}}
        QLabel{{color:{TEXT};background:transparent}} QToolTip{{background:#222226;color:white;border:1px solid #3a3a40;padding:4px}}
        QListView{{background:#26262a;border:1px solid #3a3a40;border-radius:13px;outline:none;padding:5px 0}}
        QScrollBar:vertical{{background:transparent;width:9px;margin:6px 2px 6px 0}} QScrollBar::handle:vertical{{background:#38383e;border-radius:3px;min-height:36px}}
        QScrollBar::handle:vertical:hover{{background:#4c4c54}} QScrollBar::add-line,QScrollBar::sub-line,QScrollBar::add-page,QScrollBar::sub-page{{height:0;background:transparent}}""")
        self.match()
        self.sheets={};self.follows=[];self.tips=[];self.links=[];self.fits=[];self.searching=False;self.at=pages[0][0]
        out=QHBoxLayout(self);out.setContentsMargins(14,16,0,0);out.setSpacing(6)
        side=QVBoxLayout();side.setSpacing(10);out.addLayout(side);self.find=Find();side.addWidget(self.find);self.nav=Nav(pages);side.addWidget(self.nav);side.addStretch();side.addWidget(Credit(),0,Qt.AlignLeft);side.addSpacing(14)
        self.stack=QStackedWidget();out.addWidget(self.stack,1)
        for name in (*(k for k,_ in pages),*under):getattr(self,'page_'+name.split()[0].lower())(name);self.seal()
        self.find_page()
        self.refresh_companion()   # Now the pictures of the Characters page are there too.
        h.packs.library_changed.connect(self.refresh_character_library)
        self.nav.picked.connect(lambda j:self.open(pages[j][0]))
        QShortcut(QKeySequence.Find,self,lambda:(self.find.edit.setFocus(Qt.ShortcutFocusReason),self.find.edit.selectAll()))
        self.open(index if isinstance(index,str) else pages[index][0],jump=True);self.nav.setFocus()   # Not the search box, which would glow.
    def resizeEvent(self,e):
        super().resizeEvent(e);room=self.stack.width()-90   # Without the margins of the page and of a card, and the scroll bar.
        for fit in self.fits:fit(room)
    def showEvent(self,e):
        super().showEvent(e)
        try:native.dark_title(self)
        except Exception:pass
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape and self.find.edit.text():self.find.edit.clear()
        elif e.key()==Qt.Key_Escape and self.at in under:self.open(under[self.at])
        else:super().keyPressEvent(e)
    def match(self):
        Look.accent=next(iter(self.h.windows.values())).accent() if self.h.windows else '#85e6ca';Look.motion=self.o['motion']
    # Moving between pages.
    def marked(self,name):name=under.get(name,name);return next(j for j,(k,_) in enumerate(pages) if k==name)
    def open(self,name,jump=False):
        """Show a page. The name of an older page or of a widget leads to where its settings are now."""
        name,title=(name,'') if name in self.sheets else places.get(name,(pages[0][0],''))
        if self.searching or self.find.edit.text():self.end_search(True)
        self.at=name;self.nav.mark(self.marked(name),jump);self.show_sheet(self.sheets[name])
        if title:self.reveal(name,title)
    def show_sheet(self,s):
        """New page rises into place."""
        self.stack.setCurrentWidget(s.scroll);page=s.scroll;body=page.widget()
        if s.name=='Companion':self.refresh_companion()   # Other pages change what it says.
        elif s.name=='Characters':self.catalogue_opened()
        elif s.name=='Notifications':self.links_now()
        self.refollow();page.verticalScrollBar().setValue(0)
        if not Look.motion or not self.isVisible():return
        r=Spring(26);r.to=0.;clock=QTimer(page,timerType=Qt.PreciseTimer);last=[time.perf_counter()]
        def frame():
            now=time.perf_counter();r.step(min(.034,now-last[0]),'soft');last[0]=now
            try:body.move(0,round(r.v)-page.verticalScrollBar().value())
            except RuntimeError:clock.stop();return
            if not r.moving:clock.stop();clock.deleteLater()
        clock.timeout.connect(frame);clock.start(8);frame()
    def show_more(self,s):
        s.showing=not s.showing;s.more.setText('Hide' if s.showing else 'Show')
        for w in s.extras:w.setVisible(s.showing)
        if s.name=='Companion':self.refresh_suit()
        def down():
            # The options open below the edge of the window, where nobody would notice them.
            try:s.scroll.verticalScrollBar().setValue(s.more.row.mapTo(s.scroll.widget(),QPoint(0,0)).y()-12 if s.showing else 0)
            except RuntimeError:pass
        QTimer.singleShot(0,self,down)
    def reveal(self,name,title):
        """Bring one setting into view, and point at it for a moment."""
        s=self.sheets[name];row=next((w for k,w,_ in self.every_row() if k==name and w.title.text()==title),None)
        if row is None:return
        if not s.showing and any(w.isAncestorOf(row) for w in s.extras):self.show_more(s)
        look=row.title.plain=getattr(row.title,'plain',None) or row.title.styleSheet();row.title.setStyleSheet(look+f';color:{Look.accent}')
        QTimer.singleShot(1800,row.title,lambda:row.title.setStyleSheet(look))
        def there():
            try:
                y=row.mapTo(s.scroll.widget(),QPoint(0,0)).y();bar=s.scroll.verticalScrollBar();room=s.scroll.viewport().height()
                if not bar.value()<=y<=bar.value()+room-row.height():bar.setValue(y-room//3)
            except RuntimeError:pass
        QTimer.singleShot(0,self,there)
    # Building blocks.
    def page(self,title,sub=''):
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body=QWidget();body.setObjectName('page');scroll.setWidget(body);self.stack.addWidget(scroll)
        self.column=QVBoxLayout(body);self.column.setContentsMargins(22,4,24,14);self.column.setSpacing(12)
        head=QLabel(title);head.setStyleSheet('font-size:26px;font-weight:700;padding:2px 0 4px');self.sheet=self.sheets[title]=Sheet(title,scroll,self.column,head)
        if title in under:self.sheet.back=Back(under[title]);self.sheet.back.clicked.connect(lambda:self.open(under[title]));self.column.addWidget(self.sheet.back,0,Qt.AlignLeft)
        self.column.addWidget(head);self.column.addStretch()
        if sub:self.say(sub)
    def behind(self,hint):
        """Everything added to the page after this waits behind the More options button."""
        s=self.sheet;self.card();s.more=self.button('More options','Show',lambda:self.show_more(s),hint);s.more.row.findable=False;s.first=self.column.count()-1
    def seal(self):
        s=self.sheet
        if s.more:
            s.extras=[self.column.itemAt(j).widget() for j in range(s.first,self.column.count()-1)]
            for w in s.extras:w.hide()
    def put(self,w):self.column.insertWidget(self.column.count()-1,w);return w
    def say(self,text):
        a=QLabel(text);a.setWordWrap(True);a.setStyleSheet(f'color:{MUTED};font-size:13px;padding:0 2px 2px');return self.put(a)
    def card(self,title=''):
        if title:
            a=QLabel(title);a.setStyleSheet('font-size:14px;font-weight:600;padding:4px 2px 0');self.put(a)
        self.group=self.put(Card());self.group.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Maximum);return self.group
    def set(self,k,v):self.h.change(k,v);self.match();self.refollow();self.update();[a.update() for a in self.findChildren(Moving)]
    # A control follows its setting, because some can be changed in two places.
    def follow(self,control,get):
        control.show_value(get())
        if isinstance(control,Switch):control.springs[0].snap(float(control.on))   # In its place from the start.
        self.follows.append((control,get));return control
    def refollow(self):
        for control,get in self.follows:control.show_value(get())
        for tip in self.tips:tip()
    def tip(self,row,text):
        """A note that changes with the settings, and takes no room when there is nothing to say."""
        def tell():said=text();row.note.setText(said);row.note.setVisible(bool(said))
        self.tips.append(tell);tell();return row
    def switch(self,name,k,hint='',fn=None):
        b=Switch(bool(self.o[k]));b.toggled.connect(fn or (lambda v:self.set(k,v)));b.row=self.group.add(name,b,hint);return self.follow(b,lambda:self.o[k])
    def pick(self,name,k,choices,hint='',fn=None,stack=False):
        b=Choice(choices,self.o[k]);b.picked.connect(fn or (lambda v:self.set(k,v)));b.row=self.group.add(name,b,hint,stack);return self.follow(b,lambda:self.o[k])
    def segments(self,name,k,choices,hint='',stack=False):
        b=Segments(choices,self.o[k]);b.picked.connect(lambda v:self.set(k,v));b.row=self.group.add(name,b,hint,stack);return self.follow(b,lambda:self.o[k])
    def nearly(self,name,k,choices,hint=''):
        """A few plain words for a number. Another number stays as it is until somebody picks, and shows as the nearest word."""
        near=lambda:min((v for v,_ in choices),key=lambda v:abs(v-self.o[k]))
        b=Segments(choices,near());b.loose=lambda:self.o[k]!=b.choices[b.at][0];b.picked.connect(lambda v:self.set(k,v));b.row=self.group.add(name,b,hint);return self.follow(b,near)
    def slide(self,name,k,low,high,step=1,unit='',hint=''):
        b=Slider(low,high,self.o[k],step,unit);b.moved.connect(lambda v:self.set(k,v));b.row=self.group.add(name,b,hint);return self.follow(b,lambda:self.o[k])
    def number(self,name,k,low,high,step=1,unit='',zero='',hint=''):
        b=Stepper(low,high,self.o[k],step,unit,zero);b.moved.connect(lambda v:self.set(k,v));b.row=self.group.add(name,b,hint);return self.follow(b,lambda:self.o[k])
    def button(self,name,text,fn,hint='',prime=False,danger=False):
        b=Press(text,prime,danger);b.clicked.connect(fn);b.row=self.group.add(name,b,hint);return b
    # Pages.
    def page_general(self,title):
        self.page(title);o=self.o;now=dt.datetime.now();keys='Ctrl + Alt + D'
        self.card();self.tip(self.switch('Open when I point at the notch','hover',' ').row,lambda:('Or press '+keys+' in any app.' if o['hover'] else 'Click it, or press '+keys+' in any app.') if WIN and o['hotkey'] else '' if o['hover'] else 'Click it to open it.')
        if native.autostart() is not None:
            b=Switch(bool(native.autostart()))
            def start(v):
                self.h.welcome.settled()
                try:native.autostart(v)
                except OSError:b.setChecked(not v)
            b.signin=True;b.toggled.connect(start);self.group.add('Start with Windows' if WIN else 'Start when I log in',b).words='startup start boot sign in signin login log autostart automatically launch windows mac'
        self.switch('Hide in full-screen apps','fullscreen');self.switch('Quiet mode','quiet','No reminders or notices. You still see requests that need an answer.')
        self.card('Time and weather')
        self.segments('Clock','clock24',[(True,now.strftime('%H:%M')),(False,now.strftime('%I:%M').lstrip('0')+now.strftime(' %p'))]);self.segments('Temperature','unit',[('Celsius','°C'),('Fahrenheit','°F')])
        city=Press(o['city'] or 'Choose a city');self.group.add('City',city,'For the weather. The forecast comes from Open-Meteo.')
        def ask():
            i=self.h.current()
            if i:self.h.studio.action(i,'City',0);city.setText(o['city'] or 'Choose a city')
        city.clicked.connect(ask)
        self.behind('Opening speed, shortcut, date style, first day of the week.')
        self.card('Opening')
        self.nearly('Opens','dwell',[(120,'Quickly'),(260,'Normally'),(700,'Slowly')],'How long you point before it opens.');self.nearly('Closes','delay',[(300,'Quickly'),(700,'Normally'),(2000,'Slowly')],'How long it waits after you move away.')
        self.pick('Starts on','pinned',[('','The widget I used last')]+[(k,tabname(k)) for k in tabs+[a for a in details if a not in ('Media','Companion')]],'Or press the pin next to the name of a widget.')
        self.switch('Open with '+(keys if WIN else 'the menu bar icon'),'hotkey','Works from any app.' if WIN else 'Global shortcuts are available on Windows for now.').row.words='shortcut hotkey keyboard keys key menu bar'
        self.card('Time and date');self.switch('Show seconds','seconds');self.switch('Show AM and PM','ampm','With the 12-hour clock.')
        self.pick('Date','datefmt',[(k,now.strftime(v)) for k,v in dates.items()]);self.segments('Week starts on','weekstart',['Monday','Sunday'])
        self.card('Privacy');self.switch('Dot while an app listens or watches','sensors','Shows in the notch when the microphone or the camera is on.')
    def page_look(self,title):
        self.page(title);o=self.o;packs=self.h.packs;worn=lambda:packs.now if packs.now and packs.now.colors and o['theme']=='Dark' else None
        self.card();b=Tiles({k:themes[k] for k in themes if not k.startswith('season')},o['theme']);b.picked.connect(lambda v:self.set('theme',v));self.group.add('Theme',b,stack=True);self.follow(b,lambda:o['theme'])
        sw=Swatches(accents,o['accent'],o['accentc'])
        def paint(k,c):o['accentc']=c;self.set('accent',k)
        sw.picked.connect(paint);self.follow(sw,lambda:o['accent']);self.tip(self.group.add('Accent colour',sw,' '),lambda:'Only with the Dark theme.' if o['theme']!='Dark' else f'{worn().name} brings its own colour.' if worn() else '')
        kept=['']
        def weekly(v):
            if v:kept[0]=o['season'];self.season('Automatic')
            else:self.season(kept[0] if kept[0] in packs.all else 'Off')
        self.card();week=Switch(False);week.toggled.connect(weekly);self.follow(week,lambda:o['season']=='Automatic')
        def said():
            kept=packs.all.get(o['season'])
            return (f'{kept.name} stays on until you change it.' if kept else 'Follows the seasons and festivals of the year.')+(' Its colours show with the Dark theme.' if o['theme']!='Dark' and o['season']!='Off' else '')
        self.tip(self.group.add('A new theme every week',week,' '),said)
        self.button(f'All themes of {dt.datetime.now():%Y}','Browse',lambda:self.open('All themes'),'Try one on, and keep it if you like it.').row.words=lambda:'theme themes season holiday '+' '.join(a.name for a in packs.all.values() if a.colors)
        self.switch('Animations','motion','Off shows still pictures and changes at once.')
        self.behind('Shadow, see-through, festivals of your country, rain and stars, speed.')
        self.card('Colour');self.switch('Shadow','shadow');b=Slider(0,50,100-o['opacity'],5,'%');b.moved.connect(lambda v:self.set('opacity',100-v));self.group.add('See-through',b);self.follow(b,lambda:100-o['opacity']);self.switch('Glow from the album cover','glow')
        self.card('Themes of the year')
        lands=sorted(((k,QLocale.territoryToString(QLocale.codeToTerritory(k))) for k in sorted({r for a in packs.all.values() for r in a.regions}|{'GB','CA','AU','NZ','ZA','NG','KE','PL','GR','UA','AR','CL','CO','PE'})),key=lambda r:r[1])
        home=QLocale.territoryToString(QLocale.system().territory());self.pick('Festivals of','region',[('Automatic',f'My region ({home})')]+lands,'When two festivals fall in one week, the one from here comes first.',lambda v:(self.set('region',v),packs.plans.clear(),packs.refresh(True),self.seasontext()))
        relook=lambda k:lambda v:(self.set(k,v),packs.refresh(True))
        self.switch('Rain when it rains','rainlook','Follows the weather of your city. Only with a new theme every week.',relook('rainlook'));self.switch('Stars after sunset','nightlook','',relook('nightlook'))
        self.switch('Snow, leaves and confetti','themeEffects','Off keeps the colours and the outfits.');self.switch('Get new themes','themeSync','From GitHub. Pictures and colours only. A theme can never run code.')
        self.party=self.button('Celebrate','Confetti',packs.celebrate,'Try the effect of the current theme.')
        self.card('Movement');self.segments('Speed','speed',['Relaxed','Normal','Fast']);self.segments('Bounce','bounce',['None','Subtle','Playful']);self.switch('Grow under the pointer','grow')
    def page_all(self,title):
        self.page(title);packs=self.h.packs;now=dt.datetime.now();key=lambda a:a.name
        self.card();self.theme=self.pick('Now showing','season',[('Automatic','A new one every week'),('Off','None')]+[(a.id,a.name) for a in sorted((a for a in packs.all.values() if a.colors),key=key)],' ',self.season);self.seasonnote=self.theme.row.note
        rows=[a for a in packs.all.values() if a.colors and (a.week or a.start)];order=lambda a:packs.days(a,now.date())[0] or now.date().replace(month=12,day=31);rows.sort(key=order)
        at=packs.week(now.date())[2];self.year=Year(rows,rows.index(at) if at in rows else -1);self.group.add(f'All of {now:%Y}',self.year,'Pick a tile, try it on, and keep it if you like it. The dot marks this week.',True).findable=False
        box=QWidget();line=QHBoxLayout(box);line.setContentsMargins(0,0,0,0);line.setSpacing(8);self.tryon=Press('Try it on',True);self.keep=Press('Keep it');line.addWidget(self.tryon);line.addWidget(self.keep);self.chosen=self.group.add(' ',box,' ');self.chosen.findable=False
        def show(j):
            a=rows[j];l,r=packs.days(a,now.date());when=(f'{l.day} {l:%B} to {r.day} {r:%B}. ' if l else '');self.chosen.title.setText(a.name);self.chosen.note.setText(when+a.about)
        self.year.picked.connect(show);show(self.year.at)
        def wear():
            packs.preview(rows[self.year.at]);i=next((i for i in self.h.windows.values() if i.scr==self.h.app.primaryScreen()),None)
            if i and i.isVisible():i.showpanel('Home');i.leaveAt=time.time()+7
        choose=lambda id:self.theme.setCurrentIndex(next(j for j,a in enumerate(self.theme.choices) if a[0]==id))
        self.tryon.clicked.connect(wear);self.keep.clicked.connect(lambda:choose(rows[self.year.at].id))
        self.card('Any time of the year')
        for id in ('desert-night','coffeehouse','rainy-rooftops'):
            if id in packs.all:self.button(packs.all[id].name,'Apply',lambda id=id:choose(id),packs.all[id].about)
        self.seasontext()
    def season(self,v):
        self.set('season',v)
        if v!='Off':self.o['seasonSkip']=''
        p=self.h.packs;p.trial=None;p.refresh(True);self.match();self.refollow();self.seasontext();[a.update() for a in self.findChildren(Moving)]
    def seasontext(self):
        p=self.h.packs;a=p.now;auto=self.o['season']=='Automatic';text='The notch keeps its plain colours.' if not a else f'{a.name} stays on until you change it.'
        if auto:
            day=dt.date.today();l,r,_=p.week(day);b=p.week(r+dt.timedelta(1))[2];text=(f'{a.name} until {r:%A}, {r.day} {r:%B}.' if a else 'Skipped this week.')+(f' Then {b.name}.' if b else '')
        self.seasonnote.setText(text);on=bool(a and a.burst);self.party.row.setVisible(on);self.party.row.line.setVisible(on)
    def page_notch(self,title):
        self.page(title);o=self.o;h=self.h
        self.card();lists=[]
        for k,name in (('left','Left'),('center','Middle'),('right','Right')):b=Choice(slots,o[k]);b.picked.connect(lambda v,k=k:self.set(k,v));lists.append((name,self.follow(b,lambda k=k:o[k])))
        trio=Trio(Shown(h),lists);self.fits.append(trio.fit);self.group.add('What it shows',trio,stack=True)
        self.card();self.nearly('Size','scale',[(85,'Small'),(100,'Normal'),(125,'Large')]);self.segments('Shape','style',[('Docked','Attached'),('Floating','Floating')])
        def where(v):
            self.set('mode',v)
            if v=='Custom' and not self.searching:self.reveal('Notch','Show the notch here')
        self.tip(self.pick('Show it on','mode',modes,' ',where).row,lambda:'Pick them under More options.' if o['mode']=='Custom' else '')
        chips=Chips(tabs[1:],o['tabs'],570);chips.changed.connect(lambda v:self.set('tabs',v));self.fits.append(lambda w:chips.fit(min(640,w)));self.group.add('Widgets inside it',chips,'Music is always there.',True);self.follow(chips,lambda:o['tabs'])
        self.behind('Exact width and height, roundness, song and timer, each display.')
        self.card('Exact size and shape')
        self.slide('Exact size','scale',75,160,5,'%');self.slide('Width','idlew',150,360,2,' px');self.slide('Height','idleh',28,48,1,' px');self.slide('Corner roundness','corner',12,42,1);self.switch('Curved shoulders','shoulders','Blends the notch into the edge of the screen.')
        self.card('While something runs');self.switch('Show the song while music plays','musicPill');self.switch('Show the timer while it runs','timerPill')
        for s in h.app.screens():
            name=screen_id(s);aside=', '.join(filter(None,(name,'main display' if s==h.app.primaryScreen() else '')));self.card(aside).aside=aside
            b=Switch(name in o['selected']);b.toggled.connect(lambda v,n=name:self.set('selected',[a for a in o['selected'] if a!=n]+([n] if v else [])));self.group.add('Show the notch here',b,'Counts with “Only the ones I pick”.');self.follow(b,lambda n=name:n in o['selected'])
            c=Segments(['Top','Left','Right','Free'],o['positions'].get(name,['Top'])[0]);c.picked.connect(lambda x,n=name:h.place(n,x,.5,.5 if x!='Top' else 0));self.group.add('Position',c);self.follow(c,lambda n=name:o['positions'].get(n,['Top'])[0])
        self.card();self.button('Put every notch back in the middle','Centre all',lambda:self.set('positions',{}))
        def reset():
            for k in ('left','center','right','idlew','idleh','corner','style','shoulders','musicPill','timerPill','tabs'):o[k]=json.loads(json.dumps(defaults[k]))
            self.set('scale',100)
        self.button('Start over','Reset notch',reset,'Puts the size, the shape and what it shows back to how Drift came.')
    def page_notifications(self,title):
        self.page(title);h=self.h;o=self.o
        self.card('Tell me when');self.claude_row();self.switch('Codex finishes','codex','Read from its session logs on this computer.');self.low_row()
        self.switch('Another app sends a notification','alerts','Windows may ask for access.' if WIN else 'Reads the banners on the screen. Needs Accessibility access.');self.switch('A download finishes','downloads','' if WIN else 'macOS asks once for access to the Downloads folder.')
        both=Switch(False);both.toggled.connect(lambda v:(self.set('power',v),self.set('gear',v)));self.group.add('A battery runs low or a device connects',both);self.follow(both,lambda:o['power'] or o['gear'])
        self.card();self.segments('Where it appears','signalPlace',[('Beside','Beside the notch'),('Below','Below it')])
        self.button('See an example','Try it',lambda:h.relay.push(h.Signal('done','Drift','This is the second notch','It folds away after a few seconds. Point at it to read more.',seconds=o['signalSecs'])),prime=True)
        self.behind('How long it stays, folding, AI limits, browser extension.')
        self.card('How long it stays');self.number('Keep notices for','signalSecs',4,60,1,' s')
        self.segments('After it is read','signalFold',[('Show, then fold','Fold to a small one'),('Stay open','Stay open'),('Slim','Always small')],'A small one opens again when you point at it.',True);self.switch('Group repeats','quietFeed')
        self.card('AI limits');self.switch('Show limits and tokens','ai','Reads the numbers Claude Code and Codex keep on this computer. They show under Tools, AI usage.');self.limit_row()
        self.card('Batteries and devices');self.switch('Battery of this computer','power');self.switch('Headphones, mice and keyboards','gear','When one connects, and when its battery runs low.')
        self.card('More to connect');self.browser_row();self.switch('Notices from my own scripts','signals','They write to activity.json in the Drift folder.')
    def page_reminders(self,title):
        self.page(title);o=self.o
        self.card('Meetings');self.calendar_rows()
        self.card('Take care');self.number('Drink water every','drink',0,240,5,' min','Off');self.number('Stretch every','rest',0,240,5,' min','Off');self.number('Rest my eyes every','eyes',0,120,5,' min','Off','Look 20 feet away for 20 seconds.')
        hour=lambda n:f'{n}:00' if o['clock24'] else f'{n%12 or 12} {"AM" if n%24<12 else "PM"}';between=QWidget();line=QHBoxLayout(between);line.setContentsMargins(0,0,0,0);line.setSpacing(8);said=[None]
        ends=[('start',range(24),Choice([(0,'')],0,92)),('end',range(1,25),Choice([(0,'')],0,92))]
        for j,(k,_,b) in enumerate(ends):
            if j:t=QLabel('and');t.setStyleSheet(f'color:{MUTED};font-size:13px');line.addWidget(t)
            b.setAccessibleName('Reminders from' if k=='start' else 'Reminders until');b.picked.connect(lambda v,k=k:self.set(k,v));line.addWidget(b)
        def hours():
            if said[0]!=o['clock24']:   # Written like the clock.
                said[0]=o['clock24']
                for k,all_,b in ends:b.replace_choices([(n,hour(n)) for n in all_],o[k])
            for k,_,b in ends:b.show_value(o[k])
        self.tips.append(hours);hours();self.group.add('Only between',between)
        self.behind('Daily goals, breaks, focus timer, teleprompter, hiding while you share.')
        self.card('Every day');self.number('Glasses of water','goal',1,24);self.tip(self.button('Glasses today','Reset',lambda:self.set('water',0),' ').row,lambda:f"{o['water']} so far.");self.number('Focus time','focusgoal',5,600,5,' min')
        self.card('Breaks and focus');self.number('Break length','breaklen',1,60,1,' min');self.switch('Start breaks by itself','autoBreak','When the focus timer ends.');self.switch('Pause when I step away','autoPause','The focus timer waits for you.');self.switch('Skip reminders while I am away','smart')
        self.sharing_rows()
    def page_music(self,title):
        self.page(title);h=self.h;o=self.o;keys='Ctrl + Alt + T'
        self.card('Music');self.switch('Music controls','media');now=lambda:'Off' if not o['lyrics'] else 'Own' if o['lyricsNotch'] else 'In'
        before=[];words=Segments([('Off','Off'),('In','In the notch'),('Own','Own notch')],now())
        def sing(v):
            if v=='In':before.append(o['lyricsView']);o['lyricsView']=True   # The notch opens on them.
            elif before:o['lyricsView']=before[0];before.clear()
            if v!='Off':o['lyricsNotch']=v=='Own'
            self.set('lyrics',v!='Off')
        words.picked.connect(sing);self.follow(words,now);self.tip(self.group.add('Lyrics',words,' '),lambda:{'Off':'Sends the artist, title and length of the song to LRCLIB, a free lyrics site.','In':'The song you open is looked up on LRCLIB.','Own':'Every song you play is looked up on LRCLIB. Drag it anywhere.'}[now()])
        self.card('Copy and files');self.switch('Remember what I copy','clipboard','Text and pictures, for up to a day.');self.switch('Keep files on the Shelf','keepFiles','Also after you quit Drift.');self.phone_row()
        self.tip(self.button('Copy text from a picture or video','Try it',h.handy.snip,' ').row,lambda:f'Or press {keys} in any app.' if WIN and o['readKey'] else 'Drag over it, and the words are on your clipboard.')
        self.behind('Missing covers, how many copies to keep, system monitor.')
        self.card('Music');self.switch('Find missing covers','covers','For players that send no picture. Looks the song name up in Apple\'s public music search.')
        self.card('Copy and files');self.number('Copies to keep','limit',1,100,hint='They stay in memory. Pinned ones are saved in a file only your user account can open, until you unpin them.')
        self.switch('Copy text with '+(keys if WIN else 'a shortcut'),'readKey','Reading happens on this computer.' if WIN else 'Global shortcuts are available on Windows for now.').row.words='ocr shortcut hotkey keyboard scan read picture'
        self.group.add('Convert and shrink',None,'Right-click a file on the Shelf, or press Convert. Photos become JPG, PNG, WebP or one PDF, and PDFs become photos or get smaller. Originals stay as they are.')
        self.card('This computer');self.switch('System monitor','system','Processor, memory and network, under Tools.');self.button('Drift folder','Open',lambda:h.studio.action(h.current(),'Open folder',0),'Your settings and downloaded characters.')
    def refresh_character_library(self):
        self.update_companion_library()
        self.refresh_catalogue()
    def page_about(self,title):
        self.page(title);u=self.h.updater;self.card()
        if u.managed:self.group.add('Drift '+u.version,None,'Microsoft Store brings the updates of the app. New themes are controlled under Look.').words='version update store'
        else:self.update_rows(u)
        self.card();show=self.button('What can I do with the notch?','Show me',lambda:tour(not any(w.isVisibleTo(self.sheets['About'].scroll.widget()) for w in self.tour)),'Pull it, scroll on it, drop files on it.')
        self.report_row();self.button('Quit Drift','Quit',QApplication.quit,danger=True)
        self.tour=[self.card()]
        for a,b in (('Pull the notch down','Opens it. Pull further to move it somewhere else.'),('Scroll on the notch','Changes the volume. Hold Shift for brightness.'),('Drop files on the notch','Parks them in the Shelf.'),('Right-click','Shows placement and quick actions.')):self.group.add(a,None,b)
        def tour(on):
            show.setText('Hide' if on else 'Show me');[w.setVisible(on) for w in self.tour]
        self.tour[0].hide()
        self.card();self.group.add('Private',None,'No account and no tracking. Your settings stay on this computer.')
        if not u.managed:self.behind('How often Drift looks for updates.');self.card();self.pick('Look for updates','checkEvery',list(updater.hours))
    def update_rows(self,u):
        b=Press('Check now');row=self.group.add('Drift '+u.version,b,' ');row.words='version update updates new install'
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
        self.segments('Updates','updates',['Ask me','Automatic','Off'],'Automatic installs them while you are away.')
    def report_row(self):
        def copy():
            clips.put([report.text(self.h)]);b.setText('Copied');QTimer.singleShot(1600,b,lambda:b.setText('Copy report'))
        b=self.button('Something does not work','Copy report',copy,'Version, system and recent errors. Nothing is sent. Read it before you share it.')
    def closeEvent(self,e):
        try:self.h.updater.changed.disconnect(self.state)
        except (RuntimeError,TypeError,AttributeError):pass
        [t.stop() for t in self.findChildren(QTimer)];super().closeEvent(e)
