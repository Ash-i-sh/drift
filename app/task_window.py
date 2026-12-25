"""The window for a task: type a sentence, or pick the days. Both always show the same plan."""
from controls import *
from core import *
import native,tasks,calendar
from PySide6.QtWidgets import QDialog,QLineEdit,QLayout
class Days(Moving):
    """Seven round buttons, Monday first. One always stays on."""
    changed=Signal(list);kinds='pop',
    def __init__(self,on):
        self.on=sorted(on);self.hover=-1;super().__init__(*[Spring(1. if d in on else 0.,.004) for d in range(7)]);self.setFixedSize(7*40-8,32);self.setMouseTracking(True)
    def put(self,on):
        self.on=sorted(on)
        for d,s in enumerate(self.springs):s.to=1. if d in on else 0.
        self.go()
    def toggle(self,d):
        on=[a for a in self.on if a!=d] if d in self.on else self.on+[d]
        if on:self.put(on);self.changed.emit(self.on)
    def find(self,e):d=int(e.position().x()//40);return d if 0<=d<7 and e.position().x()%40<=32 else -1
    def mouseMoveEvent(self,e):
        d=self.find(e)
        if d!=self.hover:self.hover=d;self.setToolTip(tasks.days[d] if d>=0 else '');self.update()
    def leaveEvent(self,e):self.hover=-1;super().leaveEvent(e)
    def mousePressEvent(self,e):
        if self.find(e)>=0:self.toggle(self.find(e))
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        for d,s in enumerate(self.springs):
            k=clamp(s.v);r=14.5+1.5*s.v;rect(p,40*d+16-r,16-r,2*r,2*r,r,col(mix('#34343a' if d==self.hover else RAISED,Look.accent,k)));label(p,40*d,0,32,32,'MTWTFSS'[d],12,col(mix(MUTED,Look.ink(),k)),True,True)
        self.ring(p,16);p.end()
class Month(Moving):
    """A small calendar. Days that are over cannot be picked."""
    picked=Signal(object);moved=Signal(object);W,H=40,30
    def __init__(self,day=None):
        super().__init__();self.day=day;self.top=(day or dt.date.today()).replace(day=1);self.hover=None;self.setFixedSize(7*self.W,34+18+6*self.H);self.setMouseTracking(True)
    def put(self,day):
        self.day=day
        if day:self.top=day.replace(day=1)
        self.update()
    def pick(self,day):self.put(day);self.picked.emit(day)
    def turn(self,n):
        m=self.top.month-1+n;to=dt.date(self.top.year+m//12,m%12+1,1)
        if to>=dt.date.today().replace(day=1):self.top=to;self.update()
    def find(self,e):
        x,y=e.position().x(),e.position().y()
        if y<34:return -1 if x>self.width()-72 and x<self.width()-36 else 1 if x>=self.width()-36 else None
        n=int((y-52)//self.H)*7+int(x//self.W)-self.top.weekday()+1
        if y<52 or not 1<=n<=calendar.monthrange(self.top.year,self.top.month)[1]:return None
        d=self.top.replace(day=n);return d if d>=dt.date.today() else None
    def mouseMoveEvent(self,e):
        a=self.find(e)
        if a!=self.hover:self.hover=a;self.update()
    def leaveEvent(self,e):self.hover=None;super().leaveEvent(e)
    def mousePressEvent(self,e):
        a=self.find(e)
        if isinstance(a,int):self.turn(a)
        elif a:self.pick(a)
    def wheelEvent(self,e):self.turn(-1 if e.angleDelta().y()>0 else 1);e.accept()
    def keyPressEvent(self,e):
        step={Qt.Key_Left:-1,Qt.Key_Right:1,Qt.Key_Up:-7,Qt.Key_Down:7}.get(e.key())
        if step:self.put(max(dt.date.today(),(self.day or dt.date.today())+dt.timedelta(days=step)));self.moved.emit(self.day)
        elif e.key() in (Qt.Key_Return,Qt.Key_Enter,Qt.Key_Space) and self.day:self.pick(self.day)
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);today=dt.date.today();w=self.width()
        label(p,10,0,170,30,f'{tasks.months[self.top.month-1]} {self.top.year}',13,col(TEXT),True)
        for side,x,k,on in ((-1,w-54,'Back',self.top>today),(1,w-18,'Forward',True)):
            if self.hover==side:rect(p,x-14,1,28,28,9,col('#34343a'))
            icon(p,x,15,k,col(TEXT if on else '#55555c'),13)
        for d in range(7):label(p,d*self.W,32,self.W,18,'MTWTFSS'[d],11,col(MUTED),True,True)
        for n in range(1,calendar.monthrange(self.top.year,self.top.month)[1]+1):
            d=self.top.replace(day=n);j=n-1+self.top.weekday();x,y=j%7*self.W,52+j//7*self.H;on=d==self.day
            if on or self.hover==d:rect(p,x+self.W/2-14,y+1,28,28,14,col(Look.accent if on else '#34343a'))
            label(p,x,y,self.W,self.H,str(n),12,col(Look.ink() if on else '#55555c' if d<today else Look.accent if d==today else TEXT),on or d==today,True)
        self.ring(p,12);p.end()
class TimeOfDay(Stepper):
    """Quarter of an hour at a time. The exact minute can be typed in the sentence."""
    def __init__(self,o,value):super().__init__(0,1439,value,15);self.o=o
    def put(self,v):
        up=v>self.value
        if abs(v-self.value)==self.step_:v=((self.value//15+1) if up else (self.value-1)//15)*15
        super().put(v%1440)
    def set(self,v):self.before=self.value=v;self.springs[0].snap(0.);self.update()
    def show_(self,v):return clocktext(self.o,dt.datetime(2026,1,1,v//60,v%60),False)
class DayOfMonth(Stepper):
    def show_(self,v):return 'Last day' if v==31 else 'The '+tasks.nth(v)
    def set(self,v):self.before=self.value=v;self.springs[0].snap(0.);self.update()
class TaskWindow(QDialog):
    leads=[(0,'At that time'),(10,'10 minutes before'),(30,'30 minutes before'),(60,'1 hour before'),(120,'2 hours before'),(1440,'1 day before')]
    def __init__(self,h,row=None):
        super().__init__();self.h=h;self.o=h.o;self.row=row;self.mine={};self.typed={};now=dt.datetime.now()
        self.base=tasks.plan(row) if row else dict(text='',repeat='',days=[],day=now.day,month=now.month,at=None,date='',deadline=False,lead=None,nag=True)
        Look.accent=next(iter(h.windows.values())).accent() if h.windows else '#85e6ca';Look.motion=h.o['motion']
        self.setWindowTitle('Drift  ·  '+('Task' if row else 'New task'));self.setWindowIcon(h.icon);self.setObjectName('task')
        self.setStyleSheet(f"""#task{{background:{PAGE}}} QLabel{{color:{TEXT};background:transparent}} QToolTip{{background:#222226;color:white;border:1px solid #3a3a40;padding:4px}}
            QDialog QLineEdit{{color:{TEXT};background:{RAISED};border:1px solid #3a3a40;border-radius:13px;padding:11px 14px;font-size:14px;selection-background-color:{Look.accent};selection-color:{Look.ink()}}} QDialog QLineEdit:focus{{border:1px solid {Look.accent}}}
            QListView{{background:#26262a;border:1px solid #3a3a40;border-radius:13px;outline:none;padding:5px 0}}""")
        out=QVBoxLayout(self);out.setContentsMargins(22,18,22,18);out.setSpacing(9);out.setSizeConstraint(QLayout.SetFixedSize)
        head=QLabel('Task' if row else 'New task');head.setStyleSheet('font-size:22px;font-weight:700');out.addWidget(head)
        self.text=QLineEdit(self.base['text']);self.text.setPlaceholderText('Gym every monday at 7am');self.text.setMaxLength(max(200,len(self.base['text'].encode('utf-16-le','surrogatepass'))//2));self.text.setFixedWidth(516);out.addWidget(self.text)
        self.said=QLabel();self.said.setWordWrap(True);self.said.setFixedWidth(512);self.said.setMinimumHeight(18);out.addWidget(self.said)
        self.card=Card();self.card.setFixedWidth(516);out.addWidget(self.card);self.rows={};p=self.plan()
        self.repeat=Segments([('','Once'),('daily','Daily'),('weekdays','Weekdays'),('weekly','Weekly'),('monthly','Monthly'),('yearly','Yearly')],p['repeat']);self.put('repeat','Repeat',self.repeat,stack=True);self.repeat.picked.connect(self.set_repeat)
        self.days=Days(p['days'] or [now.weekday()]);self.put('days','On these days',self.days,stack=True);self.days.changed.connect(lambda v:self.set(days=v))
        self.dom=DayOfMonth(1,31,p['day']);self.put('dom','Day of the month',self.dom);self.dom.moved.connect(lambda v:self.set(day=v))
        self.moon=Choice([(n+1,a) for n,a in enumerate(tasks.months)],p['month'],176);self.put('moon','Month',self.moon);self.moon.picked.connect(lambda v:self.set(month=v))
        self.day=Choice(self.dates(p),p['date'],176);self.put('date','Day',self.day);self.day.picked.connect(self.set_date)
        self.month=Month();self.put('month','',self.month,stack=True);self.month.picked.connect(self.set_day);self.month.moved.connect(lambda d:self.set(date=d.isoformat()));self.calendar=False
        self.time=TimeOfDay(self.o,540);self.put('time','Time',self.time);self.time.moved.connect(lambda v:self.set(at=v))
        self.deadline=Switch(p['deadline']);self.put('deadline','It must be finished by then',self.deadline,'A deadline. Drift counts down and warns you as it gets near.');self.deadline.toggled.connect(lambda v:self.set(deadline=v))
        self.lead=Choice(self.leads,p['lead'],176);self.put('lead','Remind me',self.lead);self.lead.picked.connect(lambda v:self.set(lead=v))
        self.nag=Switch(p['nag']);self.put('nag','Keep reminding me',self.nag,'It comes back until you press Done.');self.nag.toggled.connect(lambda v:self.set(nag=v))
        foot=QHBoxLayout();foot.setSpacing(8);foot.addStretch();cancel=Press('Cancel');cancel.clicked.connect(self.reject);self.add=Press('Save' if row else 'Add task',True);self.add.clicked.connect(self.accept);foot.addWidget(cancel);foot.addWidget(self.add);out.addSpacing(3);out.addLayout(foot)
        self.text.textChanged.connect(self.read);self.text.returnPressed.connect(self.accept);self.text.setFocus();self.show_plan()
    def put(self,key,name,control,hint='',stack=False):
        n=self.card.box.count();row=self.rows[key]=self.card.add(name,control,hint,stack);row.line=self.card.box.itemAt(n).widget() if n else None
        if not name:row.title.hide()
    def showEvent(self,e):
        super().showEvent(e)
        try:native.dark_title(self)
        except Exception:pass
    def resizeEvent(self,e):super().resizeEvent(e);QTimer.singleShot(0,self,self.stay)
    def stay(self):
        """It grows with the plan. All of it stays on the screen."""
        a=self.screen().availableGeometry();g=self.frameGeometry();x=max(a.x(),min(g.x(),a.right()+1-g.width()));y=max(a.y(),min(g.y(),a.bottom()+1-g.height()))
        if (x,y)!=(g.x(),g.y()):self.move(x,y)
    def plan(self):
        """What was there, then what the sentence says, then what was picked by hand."""
        p={**self.base,**self.typed,**self.mine}
        if self.typed.get('date') and not self.typed.get('repeat') and 'repeat' not in self.mine:p['repeat']=''   # A day was typed, so it is about that day.
        if self.typed and 'text' in self.typed:p['text']=self.typed['text']
        elif hasattr(self,'text') and self.text.text()!=self.base['text']:p['text']=' '.join(self.text.text().split())
        if self.typed and not p['repeat'] and self.mine.get('date')=='' and self.mine.get('at',0) is None:p['text']=' '.join(self.text.text().split())   # No date after all: then those words were no date.
        if p['repeat']:
            p['date']='';p['days']=p['days'] if p['repeat']!='weekly' or p['days'] else [dt.date.today().weekday()]
        elif not p['date'] and p['at'] is not None:p['date']=dt.datetime.fromtimestamp(tasks.first(dict(at=p['at']),dt.datetime.now())).date().isoformat()
        if (p['repeat'] or p['date']) and p['at'] is None:
            p['at']=1080 if p['deadline'] else 540;now=dt.datetime.now()
            if p['date']==now.date().isoformat():p['at']=tasks.stillopen(now,p['at'])
        if p['lead'] is None:p['lead']=60 if p['deadline'] else 0
        return p
    def read(self):
        text=self.text.text();self.typed=(tasks.read(text,years=True) or {}) if text.strip()!=self.base['text'] else {};self.show_plan()
    def set(self,**new):
        self.mine.update(new)
        if new.get('date') and self.mine.get('at',0) is None:del self.mine['at']   # That was for no date. The typed time counts again.
        self.show_plan()
    def set_repeat(self,v):
        self.mine['repeat']=v
        if not v and not self.mine.get('date'):self.mine['date']=''
        self.show_plan()
    def set_date(self,v):
        self.calendar=v=='more'
        if v=='more':self.show_plan();self.month.setFocus()
        elif v:self.set(date=v)
        else:self.set(date='',at=None)
    def set_day(self,d):self.calendar=False;self.text.setFocus();self.set(date=d.isoformat())   # The keys go back to the sentence, where Enter adds the task.
    def dates(self,p):
        today=dt.date.today();out=[('','No date'),(today.isoformat(),'Today'),((today+dt.timedelta(days=1)).isoformat(),'Tomorrow')]+[((d:=today+dt.timedelta(days=n)).isoformat(),tasks.days[d.weekday()]) for n in range(2,7)]
        if p['date'] and p['date'] not in [a for a,_ in out]:d=dt.date.fromisoformat(p['date']);out.append((p['date'],f'{tasks.days[d.weekday()][:3]}, {d.day} {tasks.months[d.month-1]}'+(f' {d.year}' if d.year!=today.year else '')))
        return out+[('more','Another day…')]
    def show_plan(self):
        """Every control and the line under the sentence follow the plan."""
        p=self.plan();timed=bool(p['repeat'] or p['date']);picking=not p['repeat'] and self.calendar;self.repeat.select(next(j for j,a in enumerate(self.repeat.choices) if a[0]==p['repeat']),False)
        if p['days']:self.days.put(p['days'])
        self.dom.set(p['day']) if p['day']!=self.dom.value else None
        if p['at'] is not None and p['at']!=self.time.value:self.time.set(p['at'])
        self.moon.replace_choices(self.moon.choices,p['month'])
        self.day.replace_choices(self.dates(p),'more' if self.calendar else p['date']);self.month.put(dt.date.fromisoformat(p['date']) if p['date'] else None) if not self.month.day or p['date'] else None
        self.deadline.setChecked(p['deadline']);self.nag.setChecked(p['nag']);self.lead.replace_choices(self.leads,p['lead'])
        for key,on in dict(days=p['repeat']=='weekly',dom=p['repeat'] in ('monthly','yearly'),moon=p['repeat']=='yearly',date=not p['repeat'],month=picking,time=timed and not picking,deadline=timed and not picking,lead=timed and not picking,nag=timed and not picking).items():
            row=self.rows[key];row.setVisible(on);row.line.setVisible(on)
        now=dt.datetime.now();odd=tasks.puzzled(self.text.text(),True) if not self.mine.get('repeat') else '';row=tasks.make(p,now);over=bool(row[1]) and row[1]<=now.timestamp()
        self.said.setText('' if not p['text'] else f'Drift does not know “{odd}” yet. Pick the days below.' if odd else tasks.say(row,now,lambda t:clocktext(self.o,t,False)))
        self.said.setStyleSheet(f"color:{'#ffc46b' if odd or over else Look.accent if timed else MUTED};font-size:12px;padding:0 4px");self.add.setEnabled(bool(p['text']) and (not over or bool(self.row)));self.add.update()
    def accept(self):
        if not self.add.isEnabled():return
        p=self.plan();rows=self.o['tasks'];row=self.row;there=row is None or any(a is row for a in rows)
        if not there:row=tasks.find(rows,tasks.ident(row)) or row;there=any(a is row for a in rows)   # Taken away while it was open here, and maybe put back.
        if row is None:row=tasks.make(p);there=False
        else:
            new={k:v for k,v in p.items() if v!=self.base[k]};when=('repeat','days','day','month')   # The planner may have changed it meanwhile. Only what is different here is taken, and the days as a whole.
            tasks.change(row,{**tasks.plan(row),**new,**({k:p[k] for k in when} if new.keys()&{*when,'date'} else {})})
        if not there:rows.insert(0,row)
        self.h.save();self.h.refresh();super().accept()
