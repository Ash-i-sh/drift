"""Schedules update and theme checks and shows them in the second notch."""
from core import *
from PySide6.QtCore import QObject,QUrl,QTimer,Signal as Event
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication
import updates
hours={'Every hour':1,'Every 6 hours':6,'Every day':24,'Every week':168}
class Updater(QObject):
    changed=Event();moved=Event(float)
    def __init__(self,hub):
        super().__init__(hub)
        self.h=hub;self.o=hub.o;self.folder=hub.path.parent/'updates';self.version,self.repo=updates.channel()
        self.managed=updates.store_managed()
        self.release=None;self.stage=None;self.state='';self.card=None;self.later=0;self.start=time.time()+45
        self.moved.connect(self.progress)
        QTimer.singleShot(2500,self.welcome)
    def welcome(self):
        """After an update, say so once and clear the leftovers."""
        before=self.o['version'];self.o['version']=self.version
        result=self.folder/'result.json';failed=False
        try:failed=not json.loads(result.read_text())['ok'];result.unlink()
        except (OSError,ValueError,KeyError):pass
        if before!=self.version:self.h.save()
        try:(self.folder/'planner').unlink();self.h.openday()   # It was open when Drift ended for the update.
        except OSError:pass
        if failed:self.say('note','The update could not be installed','Drift is still on '+self.version+'. It will try again later.')
        elif before and updates.newer(self.version,before):self.say('done','Updated to '+self.version,'Everything is where you left it.')
        if self.managed:return
        if self.folder.exists():self.h.pool.submit(updates.shutil.rmtree,self.folder,True)
        spot=updates.home()
        if spot:self.h.pool.submit(updates.tidy,spot)
    def say(self,kind,title,body='',seconds=9,buttons=(),act=None,icon=''):
        s=self.h.Signal(kind,'Drift',title,body,seconds=seconds,session='drift-'+kind);s.buttons=buttons;s.act=act;s.icon=icon;self.h.relay.push(s);return s
    def tick(self,now):
        o=self.o
        if not self.repo or now<self.start:return
        packs=self.h.packs
        if o['themeSync'] and not getattr(packs,'catalogue_checked',False):
            # Once a session: check the character catalogue, which then replaces outdated downloads.
            packs.catalogue_checked=True;packs.refresh_library()
        if now-o['checkedAt']>=hours.get(o['checkEvery'],24)*3600 or o['checkedAt']>now+60:
            if o['themeSync'] or not self.managed and o['updates']!='Off':self.check()
        if self.release and self.state=='found' and now>self.later and not self.card and o['updates']=='Ask me':self.offer()
        if self.state=='staged' and o['updates']=='Automatic' and self.h.idle>240 and not self.busy():self.install()
    def busy(self):
        p=self.h.planner   # Somebody who reads or listens there touches nothing for a long time. After half an hour it was only left open.
        return any(s.kind=='ask' for s in self.h.relay.items) or any(i.panel for i in self.h.windows.values()) or bool(self.h.timer.until or self.h.live.source or p and (p.shown or p.wish) and self.h.idle<1800) or self.h.resting>time.time()
    def check(self,asked=False):
        """Look for a newer release and newer theme packs."""
        if not self.repo:return
        self.o['checkedAt']=time.time();self.h.save()
        if not self.managed and self.state in ('','current','offline'):
            self.state='checking' if asked else self.state
            if asked or self.o['updates']!='Off':self.h.job('update',lambda:updates.latest(self.repo,self.version))
        if self.o['themeSync']:self.h.packs.sync(self.repo)
        self.changed.emit()
    def found(self,release,err):
        if self.state in ('loading','staged','installing'):return
        self.state='offline' if err else 'found' if release else 'current'
        if release:
            fresh=not self.release or self.release['version']!=release['version'];self.release=release
            if fresh:self.later=0
            if self.o['updates']=='Automatic' and release['url'] and release['sha'] and updates.home():self.load()
            elif self.o['updates']!='Off' and time.time()>self.later:self.offer()
        self.changed.emit()
    def offer(self):
        r=self.release;ready=bool(r['url'] and r['sha'] and updates.home())
        self.card=self.say('update',f"Drift {r['version']} is ready",r['notes'] or ('Installs in a few seconds and reopens by itself.' if ready else 'Open the download page to get it.'),1800,(('later','Later'),('update','Update' if ready else 'Open page')),self.answer,'Update')
        self.card.gone=self.closed
    def closed(self):
        if self.card and self.state=='found':self.later=time.time()+hours.get(self.o['checkEvery'],24)*3600
        self.card=None
    def answer(self,choice):
        """A button in the second notch. True keeps the notice open."""
        if choice=='update':
            r=self.release
            if not (r['url'] and r['sha'] and updates.home()):QDesktopServices.openUrl(QUrl(r['page']));return False
            self.load();return True
        if choice=='open':self.h.settings('About')
        return False
    def load(self):
        """Download in the background, then install."""
        if self.managed or self.state in ('loading','installing'):return
        self.state='loading';r=self.release
        if self.card:self.card.title='Downloading '+r['version'];self.card.body='Drift reopens by itself when it is done.';self.card.buttons=();self.card.progress=0.;self.card.expire=0
        last=[0.]
        def report(k):
            if k-last[0]>.01 or k==1:last[0]=k;self.moved.emit(k)
        self.h.job('package',lambda:updates.download(r,self.folder/r['version'],report));self.changed.emit();self.h.refresh()
    def progress(self,k):
        if self.card:self.card.progress=k
        for i in self.h.windows.values():
            if i.sig is self.card and i.sig:i.load_.to=k;i.wake()
    def loaded(self,stage,err):
        if err:
            self.state='found';self.later=time.time()+6*3600
            if self.card:self.h.relay.drop(self.card);self.say('note','The update did not download',str(err)[:120] if isinstance(err,ValueError) else 'Check the connection. Drift will try again later.')
            self.changed.emit();return
        self.stage=stage;self.state='staged';self.changed.emit()
        if self.card:QTimer.singleShot(650,self.install)
    def install(self):
        target=updates.home()
        if self.state!='staged' or not target:return
        self.state='installing';self.h.save();p=self.h.planner
        try:updates.begin(self.stage,target)
        except OSError:self.state='staged';self.say('note','The update could not start','Drift will try again later.');return
        try:p and (p.shown or p.wish) and (self.folder/'planner').touch()   # So it comes back.
        except OSError:pass
        QApplication.quit()
