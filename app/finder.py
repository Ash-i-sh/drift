"""Finding a setting by what people call it.

The rows of the pages come to the list themselves, with their switches, so nobody has to look for the page first.
When the search ends, every row goes back to its place."""
import html,re
from controls import *
from PySide6.QtWidgets import QComboBox
# What people type for a setting, besides the words that are on it. The keys are the names of the settings.
words={
    'Open when I point at the notch':'hover mouse pointer touch click','Hide in full-screen apps':'fullscreen game games movie video presentation','Quiet mode':'do not disturb dnd mute silent silence focus notifications off',
    'Clock':'time hour hours format 24 12 am pm','Temperature':'weather degrees celsius fahrenheit units','City':'weather location place town forecast','Opens':'speed fast slow wait delay hover opening open','Closes':'speed fast slow wait delay stay open leave closing',
    'Starts on':'pin pinned first widget default tab home open','Show seconds':'clock time','Show AM and PM':'clock time format','Date':'format day month style','Week starts on':'calendar first day monday sunday','Dot while an app listens or watches':'microphone mic camera webcam privacy recording sensor use',
    'Theme':'colour color dark light mode black white skin background look appearance','Accent colour':'color highlight tint','A new theme every week':'season seasonal holiday festival christmas weekly automatic','Animations':'motion move moving smooth slow lag performance battery effects animate','Shadow':'shade edge',
    'See-through':'transparent transparency opacity glass clear','Glow from the album cover':'music song art artwork light','Festivals of':'country region holiday holidays','Rain when it rains':'weather effects','Stars after sunset':'night evening sky effects','Snow, leaves and confetti':'particles effects falling theme','Get new themes':'download internet github',
    'Celebrate':'party confetti','Speed':'animation motion fast slow','Bounce':'animation motion spring','Grow under the pointer':'hover bigger animation',
    'What it shows':'left middle right content idle closed clock time battery','Size':'big bigger small smaller large scale zoom font text height width overall','Shape':'floating attached attach top round island style','Show it on':'display displays monitor monitors screen screens second external all','Widgets inside it':'tabs tab visible icons hide remove timer notes tasks shelf clipboard',
    'Exact size':'scale zoom percent bigger smaller overall','Width':'wide size pixels','Height':'tall size pixels','Corner roundness':'round corners radius','Curved shoulders':'edge corners','Show the song while music plays':'title playing','Show the timer while it runs':'time countdown clock',
    'Show the notch here':'display monitor screen custom use','Position':'display place left right top free move side','Put every notch back in the middle':'centre center position reset lost','Start over':'reset default notch original',
    'Show companion':'character pet hide remove off mascot','See what it can do':'character tricks play animation dance','Does tricks by itself':'character often animation stop annoying','Reacts to what I do':'character music','Visitors':'character guests friends','Speech bubbles':'character talk text words dialogue','Outfit':'character clothes dress costume hat',
    'Hat':'character clothes','Face in the notch':'character pet eyes','Games that fill the display':'character play ball bubbles','Keep calm':'character quiet still distracting','Gentle tricks only':'character calm','Notice the app in front':'character privacy program',
    'Claude Code finishes or needs me':'ai agent hooks connect connection permission request allow deny anthropic notification finished sessions','Codex finishes':'ai agent openai notification','An AI limit runs low':'usage tokens claude codex quota notification tell runs low','Another app sends a notification':'notifications alerts windows whatsapp mail slack','A download finishes':'browser chrome edge file notification downloads',
    'A battery runs low or a device connects':'charge charging power bluetooth headphones notification','Where it appears':'notification place position second notch','See an example':'notification test preview see looks','After it is read':'notification fold small slim details','Keep notices for':'notification duration seconds long','Group repeats':'notification stack same',
    'Show limits and tokens':'ai usage claude codex cost money price','Claude limits':'ai usage connect status line tokens','Battery of this computer':'laptop charge charging power','Headphones, mice and keyboards':'bluetooth device battery airpods earbuds','Browser extension':'chrome edge brave firefox download percent','Notices from my own scripts':'activity.json api developer automation json local activity file',
    'Calendar':'google outlook icloud apple meetings ics events appointments link add','Tell me before a meeting':'calendar call zoom teams reminder remind minutes','Drink water every':'hydrate hydration glass reminder remind','Stretch every':'break pause stand up move posture reminder','Rest my eyes every':'break 20 screen reminder','Only between':'time hours night active quiet morning evening sleep reminder from until',
    'Glasses of water':'goal drink daily glasses','Glasses today':'water reset drink','Focus time':'goal daily focus pomodoro','Break length':'pomodoro pause timer minutes rest','Skip reminders while I am away':'idle lock','Pause when I step away':'pomodoro focus timer idle','Start breaks by itself':'pomodoro focus timer automatic',
    'Hide the notch from screen sharing':'privacy zoom teams meet record recording screenshot capture obs','Teleprompter':'script speech read text camera',
    'Music controls':'media spotify youtube player song play pause apple','Lyrics':'song words sing karaoke text synced notch','Remember what I copy':'clipboard history copy paste pasteboard screenshots','Keep files on the Shelf':'drop drag files store quit quitting','Get files from my phone':'iphone android photos send transfer qr airdrop share computer','Copy text from a picture or video':'ocr read scan screen screenshot words recognise',
    'Find missing covers':'album art artwork picture music','Copies to keep':'copy clipboard history number limit items','Convert and shrink':'pdf jpg png webp heic compress resize image photo','System monitor':'cpu processor memory ram network speed performance','Drift folder':'open data settings files backup',
    'Updates':'update new version automatic install there','Look for updates':'update check often version','What can I do with the notch?':'help tips gestures tutorial guide how','Something does not work':'bug problem report error help support crash broken log','Quit Drift':'close exit stop end uninstall','Private':'privacy account data tracking telemetry internet offline',
    'Pull the notch down':'gesture open move drag','Scroll on the notch':'gesture volume sound brightness louder quieter wheel','Drop files on the notch':'gesture shelf drag','Right-click':'gesture menu',
    'Now showing':'theme season festival','Shimeji sprite pack':'character import zip custom own','Extracted sprites':'character import folder custom own'}
elsewhere=set()   # Settings that only some computers have.
filler={*'a an the i me my it its is are be this that in on off at of to for from with and or when while how what where do does can want get set turn change make show now own their after before every setting settings option options'.split()}
def tokens(text):return re.findall(r'\w+',text.casefold())
def stem(w):return w[:-1] if len(w)>3 and w[-1]=='s' and w[-2]!='s' else w   # One reminder, two reminders.
def meant(text):
    """The words that count. Small ones are left out, unless there is nothing else."""
    all_=tokens(text);return [t for t in all_ if t not in filler] or all_
def fit(asked,strong,weak,faint,known):
    """How well a setting answers: 3 by its name, 2 by a word that belongs to it, 1 by its explanation, 0 not at all.
    The start of a word is as good as the word, as long as it is not a word of its own: "time" is not on the way to "timer"."""
    def one(t):
        if any(w.startswith(t) or len(t)>3 and t in w for w in strong):return 3
        if t in weak:return 2
        return (1 if t in known else 2) if any(w.startswith(t) for w in weak) else 1 if any(w.startswith(t) for w in faint) else 0
    return min(map(one,asked))
def shut(w):return w.isHidden() and w.testAttribute(Qt.WA_WState_ExplicitShowHide)
def shine(title,asked):
    """The name of a setting with the asked words in the accent colour."""
    out=[];at=0
    for m in re.finditer(r'\w+',title):
        w=m.group().casefold();t=max((t for t in asked if w.startswith(t)),key=len,default='') or (w if stem(w) in map(stem,asked) else '')
        if t:out+=[html.escape(title[at:m.start()]),f'<span style="color:{Look.accent}">',html.escape(title[m.start():m.start()+len(t)]),'</span>'];at=m.start()+len(t)
    return ''.join(out)+html.escape(title[at:]) if out else title

class FindPage:
    """The search of the settings window."""
    def find_page(self):
        self.page('Found');self.sheet.head.setWordWrap(True);self.borrowed=[];self.find.edit.textChanged.connect(self.look_for)
    def every_row(self):
        """Page, row and card of each setting that is there for this computer and this character."""
        for name,s in self.sheets.items():
            if name=='Found':continue
            for card in s.scroll.widget().findChildren(Card):
                if not getattr(card,'offered',True):continue
                for w in [card.box.itemAt(j).widget() for j in range(card.box.count())]:
                    if isinstance(getattr(w,'title',None),QLabel) and getattr(w,'findable',True) and not shut(w):yield name,w,card
    def said(self,row):
        """The words of a row: those in its name, those that belong to it, and those of its explanation."""
        title=row.title.text();more=getattr(row,'words','');more=more() if callable(more) else more
        weak=[words.get(title,''),more]
        for c in row.findChildren(QWidget):
            if isinstance(c,(Segments,Choice)):weak+=[str(t) for _,t in c.choices]
            elif isinstance(c,Tiles):weak+=c.names
            elif isinstance(c,Press):weak.append(c.text)
        return [{stem(w) for w in tokens(t)} for t in (title,' '.join(weak),row.note.text() if row.note else '')]
    def look_for(self,text):
        asked=meant(text)
        if len(''.join(tokens(text)))<2:
            if self.searching:self.end_search();self.show_sheet(self.sheets[self.at])
            return
        self.setUpdatesEnabled(False)
        try:
            self.put_back();s=self.sheets['Found'];column=s.column
            while column.count()>2:w=column.takeAt(1).widget();w.hide();w.deleteLater()   # The heading stays, and the stretch at the end.
            rows=[(name+(', '+card.aside if card.aside else ''),row,self.said(row)) for name,row,card in self.every_row()];known=set().union(*(a|b for _,_,(a,b,_) in rows));roots=[stem(t) for t in asked]
            rated=[(fit(roots,*said,known),name,row) for name,row,said in rows];least=2 if any(a[0]>1 for a in rated) else 1
            found=[(name,row) for good,name,row in rated if good>=least]
            asked_=text.strip();n=len(found);s.head.setText(f'{n} setting{"s"*(n!=1)} for \u201c{asked_}\u201d' if n else f'Nothing found for \u201c{asked_}\u201d');s.head.setTextFormat(Qt.PlainText)
            self.sheet,self.column=s,column;last=''
            for name,row in found:
                if name!=last:self.card(name);last=name
                self.borrow(row,asked)
            if not found:self.say('Try another word, for example \u201csize\u201d, \u201cmusic\u201d or \u201cupdate\u201d.')
            self.searching=True;self.nav.mark(-1);self.stack.setCurrentWidget(s.scroll);s.scroll.verticalScrollBar().setValue(0)
        finally:self.setUpdatesEnabled(True)
    def borrow(self,row,asked):
        """Take a row out of its page. Something empty keeps its place."""
        box=row.parentWidget().box;j=box.indexOf(row);seat=QWidget();box.removeWidget(row);box.insertWidget(j,seat)
        plain=row.title.text();shown=shine(plain,asked);row.title.setText(shown);self.borrowed.append((row,box,seat,plain,shown))
        self.group.line();self.group.box.addWidget(row)
    def put_back(self):
        for row,box,seat,plain,shown in self.borrowed:
            j=box.indexOf(seat);box.removeWidget(seat);seat.hide();seat.deleteLater();box.insertWidget(j,row)
            if row.title.text()==shown:row.title.setText(plain)   # It may have a new name since, such as another character.
        self.borrowed=[]
    def end_search(self,leave=False):
        """Everything back in its place. The box is emptied too when people leave it."""
        self.put_back();self.searching=False;self.nav.mark(self.marked(self.at));e=self.find.edit
        if leave and e.text():e.blockSignals(True);e.clear();e.blockSignals(False)
        self.find.update()
