"""Asks once whether Drift should start at sign-in. Closing the card is an answer. A card nobody touched asks again at the next start."""
import time,native,updates
class Welcome:
    def __init__(self,hub):
        self.h=hub;self.start=time.time()+20;self.card=None
    def settled(self):
        self.h.o['askedStart']=True;self.h.save();s,self.card=self.card,None
        if s:self.h.relay.drop(s)
    def tick(self,now):
        h=self.h
        if h.o['askedStart'] or self.card or now<self.start or not updates.packaged():return
        on=native.autostart()
        if on is None:self.start=float('inf');return
        if on:self.settled();return
        i=h.current()
        if h.quiet or h.o['quiet'] or h.relay.items or not i or i.panel or i.hud:return
        s=self.card=h.Signal('update','Drift','Start Drift when you sign in?','So it is there after a restart. You can change this in Settings, General.',seconds=600,session='drift-signin')
        s.buttons=(('no','Not now'),('yes','Yes, start it'));s.icon='Setup';s.act=self.answer;s.gone=self.closed;h.relay.push(s)
    def closed(self):
        # Only an unseen card runs out by itself. That one waits for the next start.
        s,self.card=self.card,None
        if not s:return
        if time.time()>s.expire:self.start=float('inf')
        else:self.settled()
    def answer(self,choice):
        """A button in the second notch. A click beside the buttons opens Settings, and the card stays."""
        if choice=='open':self.h.settings('General');return True
        if choice!='yes':return False
        try:fine=native.autostart(True)
        except OSError:fine=False
        if not fine:
            s=self.h.Signal('note','Drift','Windows could not save that','You can try again in Settings, General.',seconds=12,session='drift-signin-failed')
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0,lambda:self.h.relay.push(s))
        return False
