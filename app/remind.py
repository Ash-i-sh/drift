"""Shows a task in the second notch when it is time, counts down, and comes back until someone answers. A thing at home that somebody wants to be told about shows too, once a day."""
from core import *
from motion import clamp
import home,tasks
tones=dict(late='#ff8a80',soon='#ffc46b')
class Reminders:
    most=3
    def __init__(self,h):self.h=h;self.cards=[];self.things=[]   # things: the cards of what is at home.
    def clock(self,t):return clocktext(self.h.o,t,False)
    def tick(self):
        h=self.h;now=dt.datetime.now();rows=h.o['tasks'];moved=False
        for row in rows:moved|=tasks.roll(row,now)
        for s in self.cards[:]:
            if s not in h.relay.items:self.cards.remove(s)
            elif s.task[2] or s.due!=s.task[1] or not any(a is s.task for a in rows):self.cards.remove(s);h.relay.drop(s)   # Answered in the list.
        if h.o['quiet']:   # Nothing may pop up for as long as that is on, so the inbox has to do.
            for row in rows:
                if tasks.wants(row,now):tasks.shown(row,now);self.once(row,now);moved=True
        # With nobody there, in a call or in full screen it waits. The time it was due stays, so it shows right after.
        if not h.quiet and h.idle<180 and h.current():
            ready=[rows[j] for j in tasks.order(rows,now) if tasks.wants(rows[j],now)];up={id(s.task):s for s in self.cards};room=self.most-len(up);pick=[]
            for row in ready:
                if id(row) not in up:
                    if room<1:continue
                    room-=1
                pick.append(row)
            for row in reversed(pick):self.show(row,now,up.get(id(row)));moved=True   # The most urgent one ends up on top.
        if self.cards:
            changed=[self.tell(s,now) for s in self.cards]
            if any(changed):h.refresh()
        if moved:h.save()
        self.house(now)
    def show(self,row,now,old=None):
        h=self.h
        if old:self.cards.remove(old);h.relay.drop(old,False)
        x=tasks.info(row);s=h.Signal('note','Tasks',row[0],seconds=0 if x['nag'] else 120);s.task=row;s.due=row[1];s.icon='Repeat' if x['repeat'] else 'Tasks'
        s.act=lambda choice:self.answer(s,choice);self.tell(s,now);tasks.shown(row,now)
        self.forget(row);self.cards.append(s);h.relay.push(s)
    def forget(self,row):
        """Once is enough in the inbox."""
        inbox=self.h.studio.inbox;inbox[:]=[a for a in inbox if not (a[0]=='Tasks' and a[1].startswith(row[0]+' · '))]
    def once(self,row,now):self.forget(row);self.h.studio.inbox.insert(0,('Tasks',row[0]+' · '+tasks.line(row,now,self.clock)));del self.h.studio.inbox[24:]
    def tell(self,s,now):
        """Bring the words, the bar and the buttons up to date. True when something changed."""
        row=s.task;x=tasks.info(row);gone=row[1]-now.timestamp();was=s.left,s.body,s.buttons
        s.left,kind=tasks.countdown(row,now,self.clock);s.body=tasks.line(row,now,self.clock);s.tone=tones.get(kind,'')
        s.share=clamp(gone/(600 if gone<=600 else 3600)) if x['deadline'] and 0<gone<=3600 else None
        today=dt.datetime.fromtimestamp(row[1]).date()==now.date()
        if x['repeat']:s.buttons=('skip','Skip today' if today else 'Skip it'),('later','Later'),('done','Done')
        elif gone<=0:s.buttons=('tomorrow','Tomorrow'),('move','Move to '+self.clock(dt.datetime.fromtimestamp(tasks.better(now)))),('done','Done')
        else:s.buttons=('focus','Focus now'),('later','Later'),('done','Done')
        return was!=(s.left,s.body,s.buttons)
    def answer(self,s,choice):
        h=self.h;row=s.task;now=dt.datetime.now()
        if choice=='done':h.tick(tasks.ident(row))
        elif choice=='later':tasks.later(row,now)
        elif choice=='skip':tasks.skip(row,now)
        elif choice=='move':tasks.move(row,tasks.better(now),now)
        elif choice=='tomorrow':
            due=dt.datetime.fromtimestamp(row[1]);tasks.move(row,tasks.when(now.date()+dt.timedelta(days=1),due.hour*60+due.minute).timestamp(),now)
        elif choice=='focus':h.focus(tasks.ident(row))
        elif choice=='open':
            i=h.current()
            if i:i.showpanel('Tasks')
        h.save()
    # Things at home
    def house(self,now):
        """One card for each thing and day, at its minute. It goes when the thing was done somewhere else."""
        h=self.h;want={a['id']:a for a in home.calls(h,now)};n=now.timestamp();today=now.date().isoformat()
        for s in self.things[:]:
            if s not in h.relay.items:self.things.remove(s)
            elif s.thing not in want:self.things.remove(s);h.relay.drop(s)
        if not want:return
        # seen: the day the card was up, or the second it comes back when somebody said later.
        seen=h.daybook.home.get('seen') or {};held=lambda v:v==today or isinstance(v,(int,float)) and n<v<n+4000;up={s.thing for s in self.things};ready=[a for k,a in want.items() if k not in up and not held(seen.get(k))]
        if h.o['quiet']:show=ready   # Nothing may pop up, so the inbox has to do.
        elif h.quiet or h.idle>=180 or not h.current():return
        else:show=ready[:max(0,self.most-len(self.cards)-len(self.things))]
        for a in reversed(show):   # The nearest one ends up on top.
            inbox=h.studio.inbox;inbox[:]=[b for b in inbox if not (b[0]=='Home' and b[1].startswith(a['name']+' \u00b7 '))]
            if h.o['quiet']:inbox.insert(0,('Home',a['name']+' \u00b7 '+a['say']));del inbox[24:]
            else:self.ring(a)
        if show:self.note({k:v for k,v in {**seen,**{a['id']:today for a in show}}.items() if held(v)})
    def note(self,seen):book=self.h.daybook;book.home={**book.home,'seen':seen};book.turn+=1;self.h.save()
    def ring(self,a):
        h=self.h;s=h.Signal('note','Home',a['name'],a['say'],seconds=120);s.icon='Home';s.thing=a['id'];s.buttons=(*((('skip','Leave out'),) if a['rhythm']['type']!='once' else ()),('later','Later'),('done',home.cap(home.DID[a['kind']]) if a['kind'] in home.DID else 'Done'))
        s.act=lambda choice:self.choose(a['id'],choice);self.things.append(s);h.relay.push(s)
    def choose(self,id,choice):
        """No amount and no page is needed for this: the card says what it is, and one touch does it."""
        h=self.h
        if choice=='later':self.note({**(h.daybook.home.get('seen') or {}),id:time.time()+3600})   # In the file, so it also holds when Drift starts again.
        elif choice=='open':h.leaf(h.current(),'home')
        elif choice in ('done','skip'):
            try:home.kept(h,'home.'+choice,id=id)
            except home.No:pass   # Somebody was faster.
