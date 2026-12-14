"""Settings pages for meetings and files, and the rows about AI limits."""
from core import *
import limits
from PySide6.QtCore import QTimer,Qt
from controls import Press
class MorePages:
    def live(self,fn,every=1000):
        """Keep a row up to date while the window is open."""
        t=QTimer(self);t.timeout.connect(fn);t.start(every);fn();return fn
    def page_meetings(self,title):
        self.page(title,'Your next meeting shows up in a second notch, with a button to join it.');h=self.h;m=h.handy.meet
        self.card('Calendar');b=Press('');row=self.group.add('Calendar link',b,' ');text=['']
        def state():
            n=sum(a['start']>time.time()-60 for a in m.rows);b.setText('Change' if m.urls else 'Add link');b.prime=not m.urls;b.update()
            row.note.setText(text[0] or (m.error or ('Looking for meetings…' if not m.checked else f'Connected. {n} meeting{"s"*(n!=1)} in the next seven days.') if m.urls else 'Paste the private address of your calendar, the one that ends in .ics.'))
        def ask():
            storage='Windows encrypts it for your account.' if WIN else 'Drift saves it in a file only your account can read.'
            hint='Paste the private calendar address (ICS). One per line, up to five. '+storage+' Drift asks your calendar directly. Clear the text to disconnect.'
            value=h.studio.editor('Calendar link',hint,'\n'.join(m.urls),True)
            if value is None:return
            said=m.change(value);text[0]=said if said.startswith('That') else '';h.next['handy']=0;state();h.refresh()
        b.clicked.connect(ask);self.live(state)
        self.number('Remind me before','meetLead',0,30,1,' min','Off')
        self.card('Where to find the link')
        for a,c in (('Google Calendar','Settings, your calendar, Integrate calendar, Secret address in iCal format.'),('Outlook on the web','Settings, Calendar, Shared calendars, Publish a calendar, then copy the ICS link.'),('iCloud','Share the calendar, switch on Public calendar, then copy the link. Anyone with that link can read it.')):self.group.add(a,None,c)
        self.card('On a call')
        self.segments('Hide the notch from screen sharing','hideShare',['Never','In calls','Always'],'Requests capture exclusion. Check your sharing preview. In calls means while an app uses your microphone or records the screen.',True)
        def read():
            i=h.current()
            if i:h.handy.action(i,'Prompter')
        self.button('Teleprompter','Open',read,'Scrolls under your camera and requests capture exclusion. Check your sharing preview.')
    def page_files(self,title):
        self.page(title,'Files that arrive, and quick things to do with them.');h=self.h;d=h.handy.downloads
        self.card('Downloads');self.switch('Show downloads','downloads','A second notch follows the download and then shows the finished file.'+('' if WIN else ' macOS asks once for access to the Downloads folder.'))
        b=Press('');row=self.group.add('Browser extension',b,' ')
        def state():
            on=bool(self.o['browserKey']);b.setText('Disconnect' if on and not d.code else 'Connect');b.prime=not on;b.update()
            row.note.setText(f'Type this code in the Drift extension: {d.code}' if d.code else 'Connected. Downloads show a percentage and the time left.' if on else 'Adds the percentage and the time left for Chrome, Edge and similar browsers. Without it, the notch shows the size so far.')
            row.note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        def press():
            if self.o['browserKey'] and not d.code:h.change('browserKey','')
            elif not d.pair():row.note.setText('Another program uses the connection Drift needs. Close other copies of Drift and try again.');return
            state()
        b.clicked.connect(press);self.live(state)
        self.card('From your phone')
        def show():
            i=h.current()
            if i:h.handy.action(i,'Phone')
        self.button('Send files to this computer','Show the code',show,'Scan it with the phone camera and pick your files. They land in the Shelf and in Downloads, From phone.')
        self.card('Shelf');self.group.add('Convert and shrink',None,'Right-click a file on the Shelf, or press Convert. Photos become JPG, PNG, WebP or one PDF, and PDFs become photos or get smaller. Originals stay as they are.')
        self.card('Copy text from the screen')
        self.switch('Copy text with '+('Ctrl + Alt + T' if WIN else 'a shortcut'),'readKey','Drag over a picture, a video or a window, and the words are on your clipboard.' if WIN else 'Global shortcuts are available on Windows for now.')
        self.button('Copy text now','Try it',h.handy.snip,'Reading happens on this computer.')
    def limit_rows(self):
        """Claude and Codex limits, on the Activity page."""
        self.card('AI limits');self.switch('Show limits and tokens','ai','Reads the numbers Claude Code and Codex keep on this computer. They show under Tools, AI usage.');self.switch('Tell me when a limit runs low','limitCards','At 80% and 95%, and when it starts again.')
        b=Press('');row=self.group.add('Claude limits',b,' ')
        def state(text=''):
            on=limits.linked();b.setText('Disconnect' if on else 'Connect');b.prime=not on;b.update()
            row.note.setText(text or ('Connected. The numbers refresh while you use Claude Code in a terminal.' if on else 'Adds a status line to Claude Code in the terminal, which is where it shows its limits. A backup of your settings is saved first. Codex needs nothing.'))
        def press():
            try:
                on=not limits.linked();limits.link(on)
                if on and not self.o['ai']:self.h.change('ai',True)
                state()
            except PermissionError as ex:state(str(ex)+' Nothing was changed.')
            except (OSError,ValueError):state('The Claude settings file could not be read, so nothing was changed.')
        b.clicked.connect(press);state()
