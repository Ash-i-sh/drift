"""Rows of the settings that talk to something else: the calendar, the browser, the phone, Claude Code and its limits."""
from core import *
import limits,relay
from PySide6.QtCore import QTimer,Qt
from controls import Press,Switch
broken='The Claude settings file could not be read, so nothing was changed.'
left='The notices are off. The Claude settings file could not be read, so the hooks are still in it.'
class MorePages:
    def live(self,fn,every=1000):
        """Keep a row up to date while the window is open."""
        t=QTimer(self);t.timeout.connect(fn);t.start(every);fn();return fn
    def calendar_rows(self):
        h=self.h;m=h.handy.meet;b=Press('');row=self.group.add('Calendar',b,' ');text=['']
        def state():
            n=sum(a['start']>time.time()-60 for a in m.rows);b.setText('Change' if m.urls else 'Connect');b.prime=not m.urls;b.update()
            row.note.setText(text[0] or (m.error or ('Looking for meetings…' if not m.checked else f'Connected. {n} meeting{"s"*(n!=1)} in the next seven days.') if m.urls else 'Google, Outlook or iCloud. Your next meeting shows with a button to join it.'))
        def ask():
            storage='Windows encrypts it for your account.' if WIN else 'Drift saves it in a file only your account can read.'
            hint='\n'.join(('Paste the private address of your calendar, the one that ends in .ics. One per line, up to five.','',
                'Google Calendar: Settings, your calendar, Integrate calendar, Secret address in iCal format.',
                'Outlook on the web: Settings, Calendar, Shared calendars, Publish a calendar, then copy the ICS link.',
                'iCloud: Share the calendar, switch on Public calendar, then copy the link. Anyone with that link can read it.','',
                storage+' Drift asks your calendar directly. Clear the text to disconnect.'))
            value=h.studio.editor('Calendar',hint,'\n'.join(m.urls),True)
            if value is None:return
            said=m.change(value);text[0]=said if said.startswith('That') else '';h.next['handy']=0;state();h.refresh()
        b.clicked.connect(ask);self.live(state)
        self.number('Tell me before a meeting','meetLead',0,30,1,' min','Off')
    def sharing_rows(self):
        h=self.h;self.card('On a call')
        self.segments('Hide the notch from screen sharing','hideShare',['Never','In calls','Always'],'Asks Windows to leave it out, so check your sharing preview. In calls means while an app uses your microphone or records the screen.' if WIN else 'Asks macOS to leave it out, so check your sharing preview. In calls means while an app uses your microphone or records the screen.',True)
        def read():
            i=h.current()
            if i:h.handy.action(i,'Prompter')
        self.button('Teleprompter','Open',read,'Your text scrolls under the camera while you talk. It asks to be left out of screen sharing, so check your sharing preview.')
    def browser_row(self):
        h=self.h;d=h.handy.downloads;b=Press('');row=self.group.add('Browser extension',b,' ')
        def state():
            on=bool(self.o['browserKey']);b.setText('Disconnect' if on and not d.code else 'Connect');b.prime=not on;b.update()
            row.note.setText(f'Type this code in the Drift extension: {d.code}' if d.code else 'Connected. Downloads show a percentage and the time left.' if on else 'Adds the percentage and the time left for Chrome, Edge and similar browsers. Without it, the notch shows the size so far.')
            row.note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        def press():
            if self.o['browserKey'] and not d.code:h.change('browserKey','')
            elif not d.pair():row.note.setText('Another program uses the connection Drift needs. Close other copies of Drift and try again.');return
            state()
        b.clicked.connect(press);self.live(state)
    def phone_row(self):
        h=self.h
        def show():
            i=h.current()
            if i:h.handy.action(i,'Phone')
        self.button('Get files from my phone','Show the code',show,'Scan it with the phone camera and pick your files. They land on the Shelf and in Downloads, From phone.')
    def claude_row(self):
        """One switch for the connection to Claude Code and for its notices."""
        b=Switch(False);row=self.group.add('Claude Code finishes or needs me',b,' ')
        def state(text=''):
            whole=relay.connected()
            try:some=whole or relay.traces()
            except (OSError,ValueError):some=False
            on=bool(self.o['claude'] and some);b.setChecked(on)
            row.note.setText(text or ('Only partly connected, or by another copy of Drift. Switch it off and on again.' if on and not whole else 'You can allow or deny a request from the notch. Drift never answers by itself.' if on else 'Adds three hooks to Claude\'s settings file, with a backup. Nothing leaves this computer.'))
        def flip(on):
            self.o['limitsLine']=limits.linked()   # They keep coming without the notices.
            try:
                if on or relay.traces():relay.connect(on)
            except (OSError,ValueError):
                if not on:self.set('claude',False)
                return state(broken if on else left)
            self.set('claude',on);state()
        b.toggled.connect(flip);self.links.append(state);state();b.springs[0].snap()
    def low_row(self):
        """A limit can only be told when the limits are read, so this switch turns on both."""
        b=Switch(False);row=self.group.add('An AI limit runs low',b,' ')
        def flip(on):
            if on and not self.o['ai']:self.h.change('ai',True)
            self.set('limitCards',on)
        b.toggled.connect(flip);self.follow(b,lambda:self.o['ai'] and self.o['limitCards'])
        def state():row.note.setText('At 80%, at 95% and when it starts again. Reads the numbers Claude Code and Codex keep on this computer.'+('' if limits.linked() else ' For Claude, connect its limits under More options.'))
        self.links.append(state);state()
    def limit_row(self):
        b=Press('');row=self.group.add('Claude limits',b,' ')
        def state(text=''):
            on=limits.linked() and bool(self.o['claude'] or self.o['limitsLine']);b.setText('Disconnect' if on else 'Connect');b.prime=not on;b.update()
            row.note.setText(text or ('Connected. The numbers refresh while you use Claude Code in a terminal.' if on else 'Adds a status line to Claude Code in the terminal, which is where it shows its limits. A backup of your settings is saved first. Codex needs nothing.'))
        def press():
            try:
                on=b.text=='Connect';limits.link(on);self.set('limitsLine',on)
                if on and not self.o['ai']:self.set('ai',True)
                self.links_now()
            except PermissionError as ex:state(str(ex)+' Nothing was changed.')
            except (OSError,ValueError):state(broken)
        b.clicked.connect(press);self.links.append(state);state()
    def links_now(self):
        """What is connected is written in files of other programs, so it is only read when somebody looks."""
        for fn in self.links:fn()
