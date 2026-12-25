"""The pages of the year tab: what matters now, the habits, the health, the things at home, the money, the week, the goals and the year.

A page is a Leaf: read() takes from the data what is shown, paint() puts it on a Sheet (see yearview.py), step() moves what is still moving, press() does what was pressed. Everything
else is done here for all of them: the names at the top, the way from one page to the next, Undo, tips for words that did not fit, and that nothing is painted while nothing moves."""
from yearview import *
import yearview as Y
from types import SimpleNamespace as Row
try:import home as house   # Plants, bills, people, money: what it says is said the same way in the planner.
except Exception as ex:house=None;report.caught(ex,'home')
PAGES='now','habits','health','home','money','week','goals','year'
NAMES=dict(now='Now',habits='Habits',health='Health',home='Home',money='Money',week='Week',goals='Goals',year='Year')
OLD=dict(life='health',today='now',day='now')   # What the pages were called before.
VIEW=dict(now='today')                          # What the planner calls them.
ROW,UNDO=48,8.                                  # Where the names stand, how many seconds something can be taken back.
def plural(n,one,many):return f'{n:,} {one if n==1 else many}'
def rich(h):
    """Whether somebody wants to look after the money here."""
    return bool(house) and h.daybook.money.get('on') is True
def watched(h,a):
    """Whether a tracker has its place on Health. The journal is written in the planner."""
    return a['on'] and not a['private'] and not (a['id']=='money' and rich(h)) and (a['kind']!='page' or h.opens)
def has(h,name):
    """Whether there is such a page. Money only when somebody wants it. What only the planner can fill is left out where there is none, as long as it is empty."""
    if name=='money':return rich(h)
    if h.opens or name not in ('health','home','goals'):return True
    return bool(house and house.near(h) if name=='home' else trackers.goals(h)['list'] if name=='goals' else any(watched(h,a) for a in trackers.listed(h)))
def brief(say):
    """19 of the last 30 days, for a small card."""
    return re.sub(r' of the last (\d+) (days|times)$',r' of \1 \2',say)
def write(h,date='',repeat=''):
    """The window for a new task, with its day or how often it comes already chosen."""
    if sum(not a[2] for a in h.o['tasks'])>=200:h.studio.entry('Tasks');return   # That says that the list is full.
    from front import front
    from task_window import TaskWindow
    a=TaskWindow(h);date and a.set_date(date);repeat and a.set_repeat(repeat);front(a).exec()
def grid(n,cols,x=LEFT,y=TOP,w=RIGHT-LEFT,h=LOW-TOP,gap=8,rows=0):
    """Places for n cards, side by side in so many columns."""
    rows=rows or -(-n//cols) or 1;a,b=(w-gap*(cols-1))/cols,(h-gap*(rows-1))/rows;return [(x+(a+gap)*(j%cols),y+(b+gap)*(j//cols),a,b) for j in range(n)]
class Leaf:
    """What all pages have. A page only writes what is its own."""
    view=''
    def __init__(s,book):s.b=book;s.i=book.i;s.h=book.i.h;s.print=None;s.hold=0.;s.hops={}
    def read(s,now,live):pass        # Take from the data what is shown. live: what changed may move there.
    def stamp(s):return ''           # What else has to change before it is read again.
    def paint(s,w):pass
    def step(s,dt):return False      # True while something still moves.
    def rest(s):pass                 # Everything that moves is at its place, at once.
    def ticks(s):return False        # True while a clock runs on it.
    def point(s,x,y,dx,dt):return False   # The pointer went by. True when something was moved by it.
    def alone(s):pass                # The pointer went away.
    def press(s,head,rest):return False
    def says(s,head,rest):return ''  # What a press on this does, for the tip.
    def tip(s,x,y):return ''
    def turn(s,by):return False      # The wheel, for a page that has more than fits.
    def soon(s,z):return ()          # Pictures that will be needed once something here is touched: what to call for each.
    def drop(s,id):pass              # A task is about to be ticked somewhere.
    def hop(s,id,v=9.):
        """A thing was touched."""
        s.hops.setdefault(id,Hop()).kick(v)
    def hopped(s,id):a=s.hops.get(id);return a.v if a else 0.
    def hopping(s,dt):
        go=[id for id,a in s.hops.items() if a.step(dt)];s.hops={id:s.hops[id] for id in go};return bool(go)
    def undo(s,w,x,y,about=None,c=None):
        """The way back from what was just done, on a place of the page where nothing else stands. With c it is a word that begins at x, else a round button around x, y."""
        a=s.b.back
        if not a or a[2] is not s or about not in (None,a[3]):return False
        if c:w.soft('set:undo',x,y,'Undo',c,sign='undo')
        else:w.round('set:undo',x,y,'undo',14)
        return True
    def empty(s,w,card,thing_,title,words,key,text,*args):
        """A page without anything yet: its thing at rest, one line that says what it is for, one button."""
        c=w.card(LEFT,TOP,RIGHT-LEFT,LOW-TOP,card);thing_ and w.put(thing_,LEFT+356,LOW-18,152,*args);y=w.title(LEFT+18,TOP+14,240,title,c,2);w.note(LEFT+18,y+4,230,words,c,3);w.go(key,LEFT+16,LOW-44,text,c)
# Now
class Now(Leaf):
    """The one thing that matters next, with its button, and beside it what can be done in passing: a glass of water, the next habit, the nearest date."""
    WIDE=268
    def __init__(s,book):super().__init__(book);s.line=s.scene=None;s.side=[];s.water=None;s.fl=None;s.struck=None;s.sand=0.
    def read(s,now,live):
        h=s.h;lines,days=matters(h,now);life=trackers.life(h,now);by={a['id']:a for a in life['list'] if a['on'] and not a['private']};s.today=life['date'];s.struck=None;s.line=next((a for a in lines if (a.do or a.id or a.kind in ('meeting','hint')) and a.kind not in ('holiday','birthday')),None) or (lines[0] if lines else None);s.scene=s.focused(now) or s.shown(s.line,now,life);side=[];used=s.line.uses if s.line else set();told=s.scene.about
        a=by.get('water')
        if a and told!='water':side.append(Row(kind='water',name='Water',say=f"{a['now'] or 0} of {a['goal']} glasses" if a['goal'] else plural(a['now'] or 0,'glass','glasses')));level=clamp(a['full'] or 0);s.water=s.water or Carafe(level);s.water.set(level,live)
        elif not a and 'mood' in by and told!='mood':m=by['mood']['now'];side.append(Row(kind='feel',name='Mood',say=FEEL[m-1] if m else 'How do you feel?',mood=m))
        todo=[(n,a) for n,a in enumerate(life['habits']) if a['due'] and not a['done'] and a['id']!=told and ('t',a['id']) not in used];s.left=len(todo)
        if todo:n,a=todo[0];side.append(Row(kind='habit',n=n,id=a['id'],name=a['text'],say=brief(a['say']),tip=a['tip'],done=False));s.fl=s.fl if s.fl and s.fl.n==n and not s.fl.u.to else Flight(n,False)
        elif any(a['due'] for a in life['habits']) and all(a['done'] for a in life['habits'] if a['due']):side.append(Row(kind='flown',name='All habits done',say='Every kite is up',n=[n for n,a in enumerate(life['habits']) if a['due']]))
        there=next((d for d in days if not (s.line and d['name'] in s.line.title) and (dt.date.fromisoformat(d['date'])-now.date()).days<=60),None)
        if there:d=dt.date.fromisoformat(there['date']);side.append(Row(kind='date',name=there['name']+"'s birthday"*(there.get('kind')=='birthday'),say=year.away(d,now.date()),thing='cake' if there.get('kind')=='birthday' else 'gift' if there.get('kind')=='holiday' else 'clock'))
        s.side=side[:3]
    def focused(s,now):
        """While the timer runs, that is what matters."""
        h=s.h;t=h.timer
        if not (t.until and t.label=='Focus'):return None
        row=tasks.find(h.o['tasks'],h.studio.focusId);return Row(kind='focus',card='sand',thing='hourglass',args=(),title='',sub=row[0] if row else 'Focus',do='Show the timer',key='do:timer',id=row[3]['id'] if row else '',about='focus')
    def shown(s,a,now,life):
        """Which card a line gets, and the thing on it."""
        h=s.h;card,name,args,about='paper','pad',(),'';title,sub='Nothing is waiting','This time is yours.'
        if not a:return Row(kind='none',card='sky',thing='dandelion',args=(.75,),title=title,sub=sub,do='',key='',id='',about='')
        k=a.kind;d=a.do or {};act=d.get('act');label=d.get('label','');title,sub=a.title,a.sub;at=None;one=next((n for n,b in enumerate(life['habits']) if a.id and b['id']==a.id),None)
        if k=='meeting':m=next((m for m in h.handy.meet.rows if ('m',year.key(m)) in a.uses),None);at=m and dt.datetime.fromtimestamp(m['start'])
        elif k in ('task','deadline'):row=tasks.find(h.o['tasks'],a.id);at=row and row[1] and dt.datetime.fromtimestamp(row[1])
        if k in ('meeting','task','deadline'):card,name,args=('mist','clock',(at.hour*60+at.minute,)) if at else ('wood','pad',())
        elif k=='now':
            card,name,args=('sand','hourglass',(1.,)) if a.id or a.do else ('sky','dandelion',(.75,));row=tasks.find(h.o['tasks'],a.id) if a.id else None
            if row:   # What fits into the free time is the thing to do, the free time is why.
                why=a.sub.split(': ')[0];due=re.search(r'was due .*$',a.sub);title=row[0];sub='. '.join([why if why!='Good for' else a.title,due[0][:1].upper()+due[0][1:] if due else 'Takes '+year.span(row[3]['mins'])]).replace('\u2026.','\u2026')+'.'
        elif k in ('rest','evening'):card,name,args='sky','dandelion',(.9,)
        elif k=='holiday':card,name='blush','gift'
        elif k=='birthday':card,name='lilac','cake'
        elif k=='sky':card,name=('night','moon') if 'oon' in title or 'Sunset' in title and now.hour>=19 else ('sky','sun')
        elif k=='rain':card,name,args='mist','cloud',('snow' if title.startswith('Snow') else 'rain',)
        elif k=='goal':all_=trackers.goals(h)['list'];g=next((g for g in all_ if g['name'] and (g['name'] in title or g['name'] in sub)),None);card,name,args='sky','balloon',(Y.cloths([q['id'] for q in all_]).get(g['id'],0),min(3,len(g['steps'])-g['done'])) if g else (0,2)   # The same cloth as on Goals.
        elif k=='turn':card,name='paper','reeds'
        elif k=='hint':card,name='wood','pad';label=label or 'Add a task'
        elif k=='track':
            about=d.get('id') or ''
            if one is not None:label=''   # The word on the button is Done, as for every task.
            elif about=='water':card,name='water','carafe';full=next((clamp(b['full'] or 0) for b in life['list'] if b['id']=='water'),0);s.water=s.water or Carafe(full);s.water.set(full,s.b.live)
            else:card,name='night','nightsky'
            if act=='page':title,sub='How long did you sleep?','Two times to set'
        if one is not None:card,name,args=KITES[one%8][0]+' .50','kite',(one,)   # A habit is its kite here too.
        return Row(kind=k,card=card,thing=name,args=args,title=title,sub=sub,do=label,key='add' if k=='hint' and not act else 'do:0',id=a.id if k!='track' or one is not None else '',about=about)
    def ticks(s):return bool(s.scene and s.scene.kind=='focus')
    def paint(s,w):
        a=s.scene
        if not a:return
        x,y,W_,H_=LEFT,TOP,s.WIDE if s.side else RIGHT-LEFT,LOW-TOP;c=w.card(x,y,W_,H_,a.card,r=20);foot=y+H_;narrow=W_-36
        if a.kind=='focus':
            t=s.h.timer;m,n=divmod(max(0,math.ceil(t.remaining())),60);left=clamp(t.remaining()/(t.total or 1));w.title(x+18,y+14,narrow,f'{m}:{n:02}',c);w.note(x+18,y+41,narrow-96,a.sub,c,3);w.put('hourglass',x+W_-74,foot-10,152,round(left*60)/60,left>0,angle=0.);n=w.go(a.key,x+16,foot-44,a.do,c);s.undo(w,x+38+n,foot-29);s.small(w);return
        long=wide(a.title,BIG,head=True)>narrow;end=w.title(x+18,y+14,narrow,a.title,c,2);size=118 if long else 132;slim=12*(a.thing=='hourglass');mid=x+W_-size*.5-8+slim   # The hourglass is slim: it stands nearer to the edge, and the words get the room.
        if s.struck:s.strike(w,a.title,x+18,y+14,narrow,c)
        w.note(x+18,end+4,narrow if not long and wide(a.sub,SMALL)<=narrow and end+20<foot-size*.92 else W_-size*.9-30+slim,a.sub,c,4)
        if a.thing=='carafe':s.water.paint(w.p,w.z,x+W_-66,foot-20,112)
        elif a.thing=='kite':
            s.top=s.top if getattr(s,'top',None) and s.top.n==a.args[0] else Flight(a.args[0],False);s.top.paint(w,x+W_-74,y+H_-96,92,8)
        else:w.put(a.thing,mid,foot-(10 if a.thing!='dandelion' else .08*size+.6),size,*a.args,*((int(c.night),) if a.thing=='dandelion' else ()),hop=s.hopped('main'))
        bx=x+16
        if a.id and a.do:w.round('tick:'+a.id,bx+15,foot-29,'ok');bx+=38
        if a.do or a.id:bx+=8+w.go(a.key if a.do else 'tick:'+a.id,bx,foot-44,a.do or 'Done',c,sign='' if a.do else 'ok')
        s.undo(w,bx+14,foot-29);s.small(w)
    def strike(s,w,text,x,y,room_,c):
        """It is done: a line goes through its name."""
        k=soft((s.b.clock-s.struck)/.4)
        for j,part in enumerate(broken(text,room_,BIG,False,True,2)):n=min(room_,wide(part,BIG,head=True));q=clamp(k*2-j*.9);q>0 and line(w.p,ray(x,y+13+24*j,0,n*q,math.pi/2),c.ink,1.6)
    def places(s):n=len(s.side);return grid(n,1,LEFT+s.WIDE+8,TOP,RIGHT-LEFT-s.WIDE-8,LOW-TOP) if n else []
    def small(s,w):
        """What can be done in passing. Few of them stand taller and carry a larger thing."""
        for a,(x,y,W_,H_) in zip(s.side,s.places()):
            tall=H_>120;right=x+W_-(24 if not tall else 21);mid=y+(H_/2 if not tall else 21);cx=x+36;size=48 if H_<80 else 58;foot=y+H_/2+size*.46;ring=KITES[a.n%8][0] if a.kind=='habit' else ''
            card,key=dict(water=('water','thing:water'),habit=(f"{ring} {round(clamp(s.fl.u.v)*6)/6:.2f}" if ring else '','habit:'+getattr(a,'id','')),flown=('leaf',''),feel=('blush','thing:mood'),date=(dict(cake='lilac',gift='blush').get(getattr(a,'thing',''),'mist'),''))[a.kind]
            if tall:c,top=w.tile(x,y,W_,H_,card,key,a.name,a.say);size=116;cx=x+W_/2;foot=top-14
            else:
                c=w.card(x,y,W_,H_,card,key,16);room=W_-(110 if a.kind not in ('date','flown') else 78);n=min(2,len(broken(a.name,room,TEXT,True,False,2)));more=not (a.kind=='habit' and n>1 and H_<80);e=w.name(x+68,y+(H_-17*n-16*more)/2-.5,room,a.name,c,n);more and w.note(x+68,e,room,tight(a.say,SMALL,room),c)   # A long name says how it goes in its tip.
            if a.kind=='water':s.water.paint(w.p,w.z,cx,foot-1,size*.86);w.round(key,right,mid,'+',14 if not tall else 13)
            elif a.kind=='habit':
                q=size*.72 if not tall else 84;s.fl.paint(w,cx-6,y+(H_/2-size*.10 if not tall else (top-y)*.42),q,8 if tall else 2,0 if tall else .75);w.tick('',right,mid,a.done,c,ring,12 if not tall else 11,(s.b.clock-s.struck2)/.35 if a.done and s.b.live else 1)
            elif a.kind=='flown':
                for j,n in enumerate(a.n[:3]):turned(w.p,kite(n,size*.5,w.z),w.z,cx+(j-1)*size*.32,foot-size*.52+(j%2)*7-3,(-10,4,14)[j])
            elif a.kind=='feel':w.put('feeling',cx,foot,size,(a.mood or 3)-1,hop=s.hopped('mood'));w.round(key,right,mid,'pen',14 if not tall else 13)
            else:w.put(a.thing,cx,foot,size)
    def step(s,dt):
        go=s.hopping(dt)
        for a in (s.water,s.fl,getattr(s,'top',None)):
            if a and not getattr(a,'quiet',False):go=a.step(dt) is not False and not getattr(a,'quiet',False) or go
        return go or s.hold>0
    def rest(s):
        if s.water:s.water.level=s.water.to;s.water.pour=0.
        s.fl and s.fl.rest();s.hops={}
    def point(s,x,y,dx,dt):
        go=False
        for a,(X,Y_,W_,H_) in zip(s.side,s.places()):
            if X<x<X+W_ and Y_<y<Y_+H_ and abs(dx)>.5:
                if a.kind=='water':s.water.push(clamp(dx*.02,-.3,.3));go=True
                elif a.kind=='habit':s.fl.nudge(clamp(dx*7,-60,60));go=True
        return go
    def drop(s,id):
        """The task here or the habit beside it was ticked: it stays a moment, so one sees it done."""
        side=next((a for a in s.side if a.kind=='habit' and a.id==id),None)
        if side:side.done=True;s.struck2=s.b.clock;s.fl.set(True);s.hold=s.b.clock+1.5
        elif s.scene and s.scene.id==id:
            s.struck=s.b.clock;kite_=s.scene.thing=='kite';s.hold=s.b.clock+(1.3 if kite_ else .75);s.hop('main')
            if kite_ and getattr(s,'top',None):s.top.set(True)
    def press(s,head,rest):
        h=s.h
        if head=='thing' and rest=='water':old=trackers.value(h,'water',s.today) or 0;trackers.add(h,'water',s.today,1);h.save();s.print=None;s.b.undoable(lambda:(trackers.add(h,'water',s.today,-1),h.save()) if (trackers.value(h,'water',s.today) or 0)>old else None);return True
        if head=='thing':s.b.go('health');s.b.leaf('health').open(rest);return True
        if head in ('tick','habit'):
            row=tasks.find(h.o['tasks'],rest)
            if row and not tasks.ticked(row,dt.datetime.now()) and h.tick(rest,True).get('ok'):s.b.undoable(lambda:h.tick(rest,False))
            s.print=None;return True
        if head=='do':
            if rest=='timer':s.i.showpanel('Timer')
            elif s.line and s.line.do and s.line.do.get('act')=='open' and not h.opens and s.b.go(s.line.do.get('view')):pass   # Without the planner its page is here.
            elif s.line and s.line.do:
                d=s.line.do;water=d.get('act')=='track.add';h.follow(d,s.i);s.print=None
                if water:s.b.undoable(lambda:(trackers.add(h,d['id'],s.today,-d.get('by',1)),h.save()))
                elif d.get('act')=='tick':s.b.undoable(lambda:h.tick(d['id'],False))
            return True
        return False
    def says(s,head,rest):
        if head=='thing':return 'One glass more' if rest=='water' else 'Write it down'
        if head=='habit':return next((a.tip for a in s.side if a.kind=='habit'),'') or 'Do it'
        return 'Show the timer' if rest=='timer' else ''
# Habits
class Habits(Leaf):
    """Every habit is a kite on its own tile. A press lets it fly, another takes it down."""
    view='habits'
    def __init__(s,book):super().__init__(book);s.fl={};s.rows=[];s.more=0;s.done={}
    def read(s,now,live):
        d=trackers.life(s.h,now);more=d['more'] or len(d['habits'])>8;s.rows=d['habits'][:7 if more else 8];s.more=d['more']+len(d['habits'])-len(s.rows);today=now.date()
        for n,a in enumerate(s.rows):
            f=s.fl.get(a['id'])
            if not f or f.n!=n:s.fl[a['id']]=Flight(n,a['done'])
            else:
                if live and a['done'] and not f.u.to:s.done[a['id']]=s.b.clock
                f.set(a['done'],live)
        s.fl={a['id']:s.fl[a['id']] for a in s.rows};s.say_=lambda a:brief(a['say']) if a['due'] or a['done'] else 'Next '+trackers.day_of(dt.date.fromisoformat(a['next']),today) if a['next'] else 'Rests today'
    def places(s):
        n=len(s.rows)+bool(s.more)
        if n==1:return [(LEFT,TOP,268,LOW-TOP),(LEFT+276,TOP,RIGHT-LEFT-276,LOW-TOP)]
        n+=s.spare();return grid(n,n if n<5 else 4 if n>6 else 3)
    def spare(s):return not s.more and len(s.rows) in (1,2,3,5,7)   # Room for another one.
    def alone_(s,w,a):
        """The only habit has the page: its kite large, and a button."""
        x,y,W_,H_=s.places()[0];f=s.fl[a['id']];u=clamp(f.u.v);c=w.card(x,y,W_,H_,f"{KITES[0][0]} {round(u*6)/6:.2f}",r=20);e=w.title(x+18,y+14,W_-36,a['text'],c,2);w.note(x+18,e+4,120,s.say_(a),c,2);f.paint(w,x+W_-84,y+(82 if e<y+40 else 98),88 if e<y+40 else 74,10);key='habit:'+a['id'];w.go(key,x+16,y+H_-44,'Done',c,sign='ok') if a['due'] and not a['done'] else a['done'] and w.soft(key,x+16,y+H_-44,'Undo',c,sign='undo')
    def paint(s,w):
        if not s.rows:s.empty(w,KITES[3][0]+' .35','','Give a habit a kite','Something you repeat, like Read 20 minutes every day. It flies on the days you do it.','add','Add a habit');turned(w.p,kite(3,96,w.z),w.z,LEFT+350,TOP+66,8);tail(w.p,LEFT+343,TOP+107,2.1,3,2.2,.5,.8);return
        for n,(a,(x,y,W_,H_)) in enumerate(zip(s.rows,s.places())):
            if len(s.rows)==1:s.alone_(w,a);break
            f=s.fl[a['id']];tall=H_>120;ring=KITES[n%8][0];u=clamp(f.u.v);was=w.p.opacity()
            if not a['due'] and not a['done']:w.p.setOpacity(was*.72)
            c,top=w.tile(x,y,W_,H_,f'{ring} {round(u*6)/6:.2f}','habit:'+a['id'] if a['due'] or a['done'] else '',a['text'],s.say_(a));size=min(84,W_*.62,(top-y)*.62) if tall else 33;f.paint(w,x+(W_*.46 if tall else 26),y+((top-y)*.42 if tall else 22.5),size,8 if tall else 1.5,0 if tall else 1);w.p.setOpacity(was)
            if a['due'] or a['done']:w.tick('',x+W_-20,y+20,a['done'],c,ring,11,(s.b.clock-s.done.get(a['id'],-9))/.35 if w.live else 1)
        if s.spare():
            x,y,W_,H_=s.places()[-1];tall=H_>120;c,top=w.tile(x,y,W_,H_,'paper','add','Add a habit','With a kite of its own' if W_>130 else '');size=min(84,W_*.62,(top-y)*.62) if tall else 33;w.round('add',x+W_-20,y+20,'+',13)
            lay(w.p,made(('pattern',size,c.night),size+8,size*1.1+8,w.z,lambda g:Y.unsewn(g,size,c.soft)),x+(W_*.46 if tall else 26)-size/2-4,y+((top-y)*.46 if tall else 24)-size/2-4)
        if s.more:
            x,y,W_,H_=s.places()[-1];w.tile(x,y,W_,H_,'paper','more:habits',f'{s.more} more','In the planner' if s.h.opens else 'In your tasks')
            for j in range(min(3,s.more)):turned(w.p,kite(7+j,30,w.z),w.z,x+26+j*17,y+27+3*(j%2),(-12,4,16)[j])
    def step(s,dt):return any([f.step(dt) for f in s.fl.values()])
    def rest(s):[f.rest() for f in s.fl.values()]
    def point(s,x,y,dx,dt):
        for a,(X,Y_,W_,H_) in zip(s.rows,s.places()):
            if X<x<X+W_ and Y_<y<Y_+H_ and abs(dx)>.5:s.fl[a['id']].nudge(clamp(dx*6,-50,50));return True
        return False
    def press(s,head,rest):
        if head=='add':write(s.h,repeat='daily');s.print=None;return True   # What comes back every day is a habit.
        if head!='habit':return False
        a=next((a for a in s.rows if a['id']==rest),None)
        if a and a['due']:
            on=not a['done'];r=s.h.tick(rest,on);s.print=None
            if on and r.get('ok'):s.b.undoable(lambda:s.h.tick(rest,False),quiet=True)
        return True
    def says(s,head,rest):return next((a['tip'] for a in s.rows if a['id']==rest),'') if head=='habit' else 'Add something you repeat' if head=='add' else ''
# Health
class Health(Leaf):
    """What somebody keeps an eye on. One touch does the usual thing; what takes more opens over the whole page."""
    view='health';HERO=200
    CARD=dict(sleep='night',mood='blush',energy='sand',focus='sand',rest='sky',reading='mist',movement='leaf',medicine='wood',without='wood',journal='lilac',cycle='night',money='leaf',water='water')
    THING=dict(sleep='nightsky',mood='feeling',energy='sun',focus='hourglass',rest='dandelion',reading='book',movement='shoe',medicine='bottle',without='candle',journal='notebook',cycle='moon',money='jar',water='carafe')
    ASK=dict(sleep='How long was it?',mood='How do you feel?',energy='How much is there?',journal='A line for today',money='What did you spend?')
    def __init__(s,book):super().__init__(book);s.all=[];s.set=None;s.leaf=0;s.water=None;s.draft=None;s.nights=None;s.at={};s.big={}
    def read(s,now,live):
        h=s.h;d=trackers.life(h,now);s.today=d['date'];out=[];pairs={}
        for a in d['list']:
            if not watched(h,a):continue
            pair={'mood':'feel','energy':'feel','focus':'timer','rest':'timer'}.get(a['id'])
            if pair in pairs:pairs[pair].parts.append(a);continue
            q=Row(id=a['id'],name=a['name'],kind=a['kind'],parts=[a],full=clamp(a['full'] or 0),now=a['now'],step=a['step'],unit=a['unit'],goal=a['goal']);out.append(q)
            if pair:pairs[pair]=q
        own=[q for q in out if q.id not in s.CARD]
        for q in out:
            n=own.index(q) if q in own else 0;q.card=s.CARD.get(q.id) or ('paper','mist','lilac','leaf')[n%4];q.thing=s.THING.get(q.id,'marble');q.value,q.told=s.words(q);q.args=s.args(q,n)
            if live and s.at.get(q.id,q.value)!=q.value:s.hop(q.id)
            s.at[q.id]=q.value
        a=next((q for q in out if q.id=='water'),None);s.hero=a;s.all=[q for q in out if q is not a]
        if a:s.water=s.water or Carafe(a.full);s.water.set(a.full,live)
        if s.set and not any(q.id==s.set for q in s.all):s.set=None
        s.leaf=min(s.leaf,s.leaves()-1)
    def words(s,q):
        """What stands under the name, and whether it is a value or a question."""
        a=q.parts[0];v=a['now'];t=trackers.find(s.h,a['id']);goal=a['goal']
        if q.id in ('focus','rest'):
            f=next((b for b in q.parts if b['id']=='focus'),a)
            if s.h.timer.until and s.h.timer.label=='Focus':return f"{max(1,math.ceil(s.h.timer.remaining()/60))} min left",True
            return (year.span(f['now'])+' today',True) if f['now'] else (f"{s.h.o['minutes']} minutes" if f['id']=='focus' else 'Take a pause',False)
        if q.kind=='count':
            have=v or 0;unit='min' if a['unit']=='min' else a['unit']
            return (f'{have:,} of {goal:,} {unit}'.strip(),bool(have)) if goal else (f'{have:,} {trackers.one(unit) if have==1 else unit}'.strip(),bool(have))
        if q.kind=='since':return trackers.say(t,v,s.h),True
        if q.kind=='page':return ('Written today' if v else s.ASK['journal']),bool(v)
        if v is None:return s.ASK.get(q.id) or ('Not yet today' if q.kind=='yes' else 'Mark a day' if q.kind=='dates' else 'Write it down'),False
        if q.id=='mood':return FEEL[v-1],True
        return trackers.bare(t,v,s.today),True
    def args(s,q,n):
        """How the thing stands for its value."""
        a=q.parts[0];v=a['now']
        if q.thing=='feeling':return (v or 4)-1,
        if q.thing=='marble':return n,
        if q.thing=='bottle':left=max(1,len(a['parts'])) if not v else max(0,max(1,len(a['parts']))-bin(int(v)).count('1'));return min(2,left if len(a['parts'])>1 else 2*(not v)),
        if q.thing=='candle':
            m=re.search(r'\d+',q.value.replace(',',''));return round(clamp(math.log1p(float(m[0]) if m else 0)/math.log(400)),2),
        if q.thing=='jar':return round(clamp(.2+.2*math.log10(1+(v or 0))),1),
        if q.thing=='hourglass':
            t=s.h.timer
            if t.until and t.label=='Focus':return round(clamp(t.remaining()/(t.total or 1))*20)/20,True
            return 1.,
        if q.thing=='dandelion':return .8,int(s.b.dark)
        return ()
    def ticks(s):return bool(s.h.timer.until)
    def stamp(s):t=s.h.timer;return math.ceil(t.remaining()/60) if t.until else ''
    # Where everything stands. With more things than places the last place turns to the others.
    def leaves(s):n=len(s.all);most=s.most();return 1 if n<=most else -(-n//(most-1))
    def most(s):return 4 if s.hero else 6
    def rows(s):
        n=len(s.all);most=s.most()
        if n<=most:return s.all,False
        return s.all[s.leaf*(most-1):(s.leaf+1)*(most-1)],True
    def places(s):
        rows,more=s.rows();n=len(rows)+more;x=LEFT+(s.HERO+8 if s.hero else 0);full=s.leaves()>1
        if s.hero:
            at=grid(4 if full else n,2 if n>1 or full else 1,x,TOP,RIGHT-x)
            if len(at)==3:x,y,_,h=at[2];at[2]=x,y,RIGHT-x,h   # Nothing stands beside the third.
            return at
        return grid(6 if full else n,3 if n>4 or full else 2 if n in (2,4) else n)
    def paint(s,w):
        if s.set:s.panel(w);return
        if not s.all and not s.hero:s.empty(w,'water','','Keep an eye on what does you good','Water, sleep, how you feel. Choose what you want to write down.','open','Choose');Carafe(.45).paint(w.p,w.z,LEFT+360,LOW-24,134);return
        if s.hero:
            q=s.hero;x,y,W_,H_=LEFT,TOP,s.HERO if s.all else RIGHT-LEFT,LOW-TOP;c=w.card(x,y,W_,H_,'water',r=20);w.title(x+16,y+14,90,q.name,c);w.note(x+16,y+40,W_-90,q.value,c,2);s.water.paint(w.p,w.z,x+W_-(62 if s.all else 110),y+H_-(48 if s.all else 22),124 if s.all else 150);bx=x+14
            if q.now:w.round('set:less:'+q.id,bx+15,y+H_-29,'-');bx+=38
            w.go('thing:'+q.id,bx,y+H_-44,'Drink a glass',c)
        rows,more=s.rows();at=s.places()
        for q,(x,y,W_,H_) in zip(rows,at):
            key='thing:'+q.id;c,top=w.tile(x,y,W_,H_,q.card,key,q.name,q.value,q.told);w.stand(q.thing,x,y,W_,top,*q.args,hop=s.hopped(q.id))
            r=13;sx=x+W_-r-8;sy=y+r+8
            if q.kind in ('yes','dates'):s.undo(w,sx-2*r-6,sy,q.id)
            if q.kind=='yes':w.tick('',sx,sy,bool(q.now) and q.now>=(1<<max(1,len(q.parts[0]['parts'])))-1,c,'',11)
            elif q.kind=='dates':w.tick('',sx,sy,bool(q.now),c,'',11)
            else:
                if W_>120 and not any([s.undo(w,sx-2*r-6,sy,a['id']) for a in q.parts]) and q.kind in ('count','amount') and q.id not in ('focus','rest') and q.now:w.round('set:less:'+q.id,sx-2*r-5,sy,'-',r)
                w.round(key,sx,sy,'+' if q.kind in ('count','amount') and q.id not in ('focus','rest') else 'play' if q.id in ('focus','rest') else 'pen',r)
        if more:
            x,y,W_,H_=at[-1];others=[q for q in s.all if q not in rows];w.tile(x,y,W_,H_,'paper','set:leaf',f'{len(others)} more','Show them')
            for j,q in enumerate((s.all[(s.leaf+1)*(s.most()-1):] or s.all)[:3]):w.put(q.thing,x+26+j*30,y+(44 if H_<120 else H_-70),38,*q.args)
    # What takes more than one touch
    def one(s):return next((q for q in s.all if q.id==s.set),None)
    def open(s,id):
        s.print=None
        if s.b.t is not None:s.b.look(s,s.b.t,dt.datetime.now())
        else:s.read(dt.datetime.now(),False)
        q=next((q for q in s.all if id in [a['id'] for a in q.parts]),None)
        if q and (q.kind in ('hours','scale','amount','since')):s.set=q.id;s.draft=None;s.nights=None;s.b.swap()
    def shut(s):s.b.swap();s.set=None;s.draft=None;s.print=None
    def hours(s,q):
        """What stands on the two clocks: what was chosen, what is written down, or the last night before."""
        if s.draft:return s.draft
        if q.now:return q.now
        before=[v for n in range(1,8) if (v:=trackers.value(s.h,q.id,(dt.date.fromisoformat(s.today)-dt.timedelta(n)).isoformat()))];return before[0] if before else [-60,420]
    def panel(s,w):
        q=s.one();x,y,W_,H_=LEFT,TOP,RIGHT-LEFT,LOW-TOP;c=w.card(x,y,W_,H_,q.card,r=20);foot=y+H_
        if q.kind=='hours':
            v=s.hours(q);clock=lambda m:clocktext(s.h.o,dt.datetime(2026,1,1)+dt.timedelta(minutes=m%1440),False);week=[trackers.value(s.h,q.id,(dt.date.fromisoformat(s.today)-dt.timedelta(n)).isoformat()) for n in range(6,0,-1)];nights=[a[1]-a[0] if a else None for a in week]+[v[1]-v[0]]
            if not s.nights:s.nights=Mobile(nights)
            s.nights.set(nights,w.live);w.title(x+18,y+14,120,q.name,c);say(w.p,x+140,y+14,122,24,year.span(v[1]-v[0]),BIG,c.ink,side='right',head=True)
            for j,(a,name) in enumerate((('a','Fell asleep'),('b','Woke up'))):X=x+18+j*128;w.note(X,y+54,116,name,c,side='middle');w.round(f'set:{a}:-15',X+15,y+90,'-');say(w.p,X+32,y+78,52,24,clock(v[j]),TEXT,c.ink,True,'middle');w.round(f'set:{a}:15',X+101,y+90,'+')
            n=w.go('set:keep',x+16,foot-44,'Keep',c);w.soft('set:leave',x+22+n,foot-44,'Not now',c);s.nights.paint(w,x+288,y+24,162,112);d=dt.date.fromisoformat(s.today)
            for j in (0,6):e=d-dt.timedelta(6-j);w.note(x+288+j*162/7-6,foot-26,162/7+12,tasks.days[e.weekday()][:3],c,side='middle',bold=j==6)
            return
        w.round('set:done',x+W_-26,y+26,'x',14)
        if q.kind=='scale':
            feel=q.parts[0]['id']=='mood' and q.parts[0];w.title(x+18,y+14,W_-90,'How do you feel?' if feel else q.name,c);rest=[a for a in q.parts if a is not feel];top=y+(67 if rest else 92)
            if feel:
                for j in range(5):
                    on=feel['now']==j+1;X=x+W_/2+(j-2)*86;key=f'set:mood:{j+1}';a=w.warm(key);size=(64 if on else 48+5*a)*(1 if rest else 1.3);h=s.hopped(key);shade(w.p,X,top+size*.44,size*.44,size*.09,'#6b2a1f' if not c.night else '#12060a',.34);pm=made(('blob',j,64),64,64,w.z*1.3,lambda g,j=j:(g.scale(.64,.64),blob(g,j)));turned(w.p,pm,w.z*1.3,X,top-max(0,h)*7,0,size/64*(1-.10*h),size/64*(1+.12*h));w.hit(key,X-42,top-36,84,72+20);w.note(X-43,top+(34 if rest else 46),86,FEEL[j],c,side='middle',bold=on)
            for a in rest:
                names=trackers.ENERGY[1:] if a['id']=='energy' else [str(n) for n in range(1,6)];Y_=foot-42 if feel else y+96;w.note(x+18,Y_-20,200,'Energy' if a['id']=='energy' else 'From little to much',c,bold=True);X=x+16;room=(W_-32-4*6-sum(wide(n,SMALL,True) for n in names))/5
                for j,n in enumerate(names):m=wide(n,SMALL,True)+min(room,34);w.soft(f"set:{a['id']}:{j+1}",X,Y_,n,c,m,on=a['now']==j+1);X+=m+6
            return
        w.title(x+18,y+14,W_-90,q.name,c);w.put(q.thing,x+W_-92,foot-14,146,*q.args,hop=s.hopped(q.id));w.name(x+18,y+44,240,q.value,c,2)
        if q.kind=='amount':
            X=x+16
            if q.now:w.round('set:less:'+q.id,X+15,foot-29,'-');X+=38
            for n in (q.step,5*q.step,10*q.step):X+=w.soft(f'set:by:{n:g}',X,foot-44,f'+{n:g}',c,max(56,wide(f'+{n:g}',SMALL,True)+28))+6
        elif q.value=='Since today':w.go('set:leave',x+16,foot-44,'Close',c)
        else:X=x+16+w.go('set:again',x+16,foot-44,'Start again from today',c)+6;w.soft('set:leave',X,foot-44,'Leave it',c)
    # What a press does
    def turn(s,by):
        if s.set or not 0<=s.leaf+by<s.leaves():return False
        s.b.swap(by);s.leaf+=by;return True
    def step(s,dt):
        go=s.hopping(dt)
        if s.water and not s.water.quiet:s.water.step(dt);go=go or not s.water.quiet
        return (s.nights.step(dt) if s.nights and s.set else False) or go
    def rest(s):
        if s.water:s.water.level=s.water.to;s.water.pour=0.
        s.nights and s.nights.rest();s.hops={}
    def point(s,x,y,dx,dt):
        if s.set:
            if s.nights and x>LEFT+280 and abs(dx)>.5:s.nights.push((x-LEFT-288)/162,clamp(dx*.05,-.6,.6));return True
            return False
        if s.water and s.hero and x<LEFT+s.HERO and y>TOP and abs(dx)>.5:s.water.push(clamp(dx*.02,-.3,.3));return True
        return False
    def put(s,q,by):
        old=q.now;trackers.add(s.h,q.id,s.today,by);s.h.save();s.after(q.id,old,q.kind=='count')
    def write(s,id,v):old=trackers.value(s.h,id,s.today);trackers.put(s.h,id,s.today,v);s.h.save();s.after(id,old)
    def after(s,id,old,quiet=False):
        """It can be taken back as long as nobody changed it again."""
        new=trackers.value(s.h,id,s.today);iso=s.today;s.print=None
        def back():
            if trackers.value(s.h,id,iso)==new:trackers.put(s.h,id,iso,old);s.h.save()
        s.b.undoable(back if new!=old else None,quiet,id)
    def press(s,head,rest):
        h=s.h
        if head=='set':return s.change(rest)
        if head!='thing':return False
        q=next((q for q in [s.hero,*s.all] if q and q.id==rest),None)
        if not q:return True
        s.print=None;s.hop(q.id)
        if q.id in ('focus','rest'):
            if h.timer.until or h.timer.left:s.i.showpanel('Timer')
            elif q.id=='focus':h.focus()
            else:h.follow(dict(act='rest.begin',session='minute',seconds=60),s.i)
        elif q.kind=='count':s.put(q,q.step)
        elif q.kind=='yes':
            n=len(q.parts[0]['parts']) or 1;v=int(q.now or 0);bit=next((j for j in range(n) if not v>>j&1),None);s.write(q.id,v|1<<bit if bit is not None else None)
        elif q.kind=='dates':s.write(q.id,None if q.now else 1)
        elif q.kind=='page':h.openday(s.i,'journal')
        else:s.open(q.id)
        return True
    def change(s,rest):
        what,_,arg=rest.partition(':');q=s.one();s.print=None
        if what=='leaf':s.b.swap(1);s.leaf=(s.leaf+1)%s.leaves();return True
        if what=='less':
            q=next((q for q in [s.hero,*s.all] if q and q.id==arg),None)
            if q and q.now:s.put(q,-min(q.step,q.now))
            return True
        if what in ('done','leave') or not q:s.shut();return True
        if what in ('a','b'):
            v=[*s.hours(q)];v['ab'.index(what)]+=int(arg)
            if v[0]>=-720 and v[1]<=1439 and 10<=v[1]-v[0]<=1080:s.draft=v
        elif what=='keep':s.write(q.id,s.hours(q));s.shut()
        elif what in ('mood','energy') or what==q.id:
            s.write(what,int(arg));s.hop('set:'+rest,12.)
            for a in q.parts:a['now']=trackers.value(s.h,a['id'],s.today)
            if all(a['now'] is not None for a in q.parts):s.closing=time.perf_counter()+.9;QTimer.singleShot(930,s.i,s.close)
        elif what=='by':s.write(q.id,max(0,round((q.now or 0)+float(arg),2)) or None);s.hop(q.id)
        elif what=='again':s.write(q.id,1);s.shut()
        return True
    def close(s):
        """Everything is said, so the page comes back by itself."""
        if s.set and time.perf_counter()>=getattr(s,'closing',0):s.shut();s.i.repaint_area();s.i.keep(.4)
    def says(s,head,rest):
        what,_,n=rest.partition(':')
        if head=='set':
            if what in ('a','b'):return '15 min later' if n=='15' else '15 min earlier'
            if what=='mood':return FEEL[int(n)-1]
            return {'keep':'Write this night down','done':'Close','leave':'Close','again':'Count from today','less':'One less','by':'Add this much' if n[:1]!='-' else 'Take this much off','leaf':'Show the others'}.get(what,'')
        q=next((q for q in [s.hero,*s.all] if q and q.id==rest),None)
        if not q:return ''
        if q.id in ('focus','rest'):return 'Show the timer' if s.h.timer.until else f"Start {s.h.o['minutes']} minutes of focus" if q.id=='focus' else 'One quiet minute'
        a=q.parts[0];return {'count':f'{q.name}: one more' if q.step==1 else f"{q.name}: {q.step:g} {a['unit']} more",'hours':'Write the night down' if q.id=='sleep' else 'Write the hours down','scale':q.name if q.id!='mood' else 'How do you feel?','yes':'Mark as taken' if q.id=='medicine' and not q.now else q.name,'amount':f'{q.name}: write something down','since':q.name,'dates':f'{q.name}: mark today','page':'Write in the journal'}[q.kind]
# Things at home
class Home(Leaf):
    """What the house asks for, at most six: the next one large, with its button, and the others beside it, nearest first."""
    view='home';WIDE=232
    CARD=dict(plant='mist',chore='sand',bill='blush',person='lilac',birthday='sky',trip='leaf',own='paper')
    THING=dict(plant='plant',chore='bucket',bill='letter',person='postcard',birthday='cake',trip='suitcase',own='memo')
    TODAY=dict(plant='Watered today',person='Called today',bill='Paid today')
    def __init__(s,book):super().__init__(book);s.rows=[];s.main=None;s.side=[];s.pour=None;s.ticked={};s.lean=Spring(0,.004)
    def stamp(s):return repr(house.near(s.h)) if house else ''
    def read(s,now,live):
        was={a['id']:a['done'] for a in s.rows};s.rows=house.near(s.h,now) if house else [];plants=Y.growing([(a['id'],a['name']) for a in house.view(s.h,'item').values() if a['kind']=='plant']) if s.rows else {};seen={}
        for a in s.rows:
            k=a['kind'];j=seen[k]=seen.get(k,-1)+1;a['args']=(0. if a['done'] else round(clamp(a['dry'])*4)/4,*plants.get(a['id'],('broad','clay'))) if k=='plant' else (j%3,) if k in ('person','own') else (3,) if k=='birthday' else ()
            if live and was.get(a['id'],a['done'])!=a['done']:s.hop(a['id']);s.ticked[a['id']]=s.b.clock
        s.main=next((a for a in s.rows if not a['done']),s.rows[0] if s.rows else None);rest=[a for a in s.rows if a is not s.main];s.side=[a for a in rest if not a['done']]+[a for a in rest if a['done']];s.pour=None
    def paint(s,w):
        a=s.main
        if not a:s.empty(w,'mist','','What the house asks for','Plants, bills, people to call. Write it down once, and it stands here when it is time.','open','Open the planner');Y.wall(w,LEFT,TOP,RIGHT-LEFT,LOW-TOP,board=176);w.put('plant',RIGHT-126,LOW-22,132,0.,'broad','teal');w.put('can',RIGHT-42,LOW-22,60);return
        x,y,W_,H_=LEFT,TOP,s.WIDE if s.side else RIGHT-LEFT,LOW-TOP;k=a['kind'];c=w.card(x,y,W_,H_,s.CARD[k],r=20);foot=y+H_;alone=not s.side;long=len(broken(a['name'],W_-36,BIG,False,True,2))>1;size=s.size=(106 if long else 118) if not alone else 154;X=x+W_-(size*.50+6 if not alone else 104);floor=foot-21;Y.wall(w,x,y,W_,H_,board=size+6 if not alone else 196)
        thing_=s.THING[k];lean=s.lean.v*.014;hop=s.hopped(a['id'])
        if s.pour and w.live:
            w.p.save();q=QPainterPath();q.addRoundedRect(QRectF(x,y,W_,H_),20,20);w.p.setClipPath(q);s.pour.plant(w,X,floor,size,a['args'][1:],lean);s.pour.can(w,X,floor-size*.20,size*.56,size*.8);w.p.restore()
        elif k=='own':w.put(thing_,X,floor-10,size*.92,*a['args'],hop=hop)
        else:w.put(thing_,X,floor,size,*a['args'],hop=hop,lean=lean)
        e=w.title(x+18,y+14,W_-36,a['name'],c,2);room=W_-size-23 if not alone else 210
        if a['amount'] and not a['done']:e=w.name(x+18,e+4,room,a['amount'],c)-3
        w.note(x+18,e+4,room,s.TODAY.get(k,'Done today') if a['done'] else a['say'],c,3)
        if not a['label']:s.h.opens and w.go('open',x+16,foot-44,'Open',c)
        elif a['done']:w.soft('home:'+a['id'],x+16,foot-44,'Undo',c,sign='undo')
        else:w.go('home:'+a['id'],x+16,foot-44,a['label'],c,sign='ok')
        s.others(w)
    def soon(s,z):
        a=s.main;size=getattr(s,'size',0)
        return [lambda d=d:Y.thing('plant',size,z,d,*a['args'][1:]) for d in (.75,.5,.25,0.) if d<a['args'][0]]+[lambda:Y.thing('can',size*.56,z)] if a and size and a['kind']=='plant' and not a['done'] else ()
    def places(s):
        n=len(s.side);x=LEFT+s.WIDE+8;W_=RIGHT-x
        if n<4:return grid(n,1,x,TOP,W_)
        step=(LOW-TOP-12)/n;return [(x+6,TOP+6+j*step,W_-12,step) for j in range(n)]
    def others(s,w):
        """Up to three stand on cards of their own. More of them are lines on one card."""
        n=len(s.side)
        if not n:return
        if n>3:w.card(LEFT+s.WIDE+8,TOP,RIGHT-LEFT-s.WIDE-8,LOW-TOP,'paper',r=20)
        for j,(a,(x,y,W_,H_)) in enumerate(zip(s.side,s.places())):
            k=a['kind'];key='home:'+a['id'] if a['label'] else '';hop=s.hopped(a['id']);part=(s.b.clock-s.ticked.get(a['id'],-9))/.35 if w.live else 1;say_=s.TODAY.get(k,'Done today') if a['done'] else a['say']
            if n<4:tall=H_>120;c=w.strip(x,y,W_,H_,s.CARD[k],key,a['name'],say_,s.THING[k],*a['args'],end=0 if tall or not key else 26,hop=hop);key and w.tick('',x+W_-20,y+20 if tall else y+H_/2,a['done'],c,'',11,part);continue
            c=Y.pal('paper',w.night);warm=w.warm(key);size=min(32,H_-3);warm>.01 and box(w.p,x,y+.5,W_,H_-1,12,tone(c.ink,.07*warm));w.card(x+4,y+(H_-size)/2,size,size,s.CARD[k] if k!='own' else 'sand',r=9);w.put(s.THING[k],x+4+size/2,y+H_/2+size*.40,size*.92,*a['args'],hop=hop);room=W_-size-20-(26 if key else 4);e=w.name(x+size+12,y+H_/2-17,room,a['name'],c);w.note(x+size+12,e-1,room,say_,c)
            if key:w.hit(key,x,y,W_,H_);w.tick('',x+W_-16,y+H_/2,a['done'],c,'',10,part)
    def step(s,dt):
        go=s.hopping(dt);s.lean.step(dt,'pop',.40,'Subtle')
        if s.pour and not s.pour.step(dt):s.pour=None;s.main and s.main['kind']=='plant' and s.main.update(args=(0.,*s.main['args'][1:]))
        return go or bool(s.pour) or s.lean.moving or s.hold>0
    def rest(s):s.hops={};s.pour=None;s.lean.snap(0)
    def point(s,x,y,dx,dt):
        if s.main and x<LEFT+s.WIDE and y>TOP+40 and abs(dx)>.5 and s.main['kind']!='own':s.lean.vel+=clamp(dx*1.6,-22,22);return True
        return False
    def press(s,head,rest):
        if head!='home':return False
        a=next((a for a in s.rows if a['id']==rest),None)
        if not a or not a['label']:return True
        on=not a['done'];house.touch(s.h,rest);s.print=None;s.hold=0.
        if s.b.live and on:   # It is seen done before the next one takes its place.
            main=a is s.main;a['done']=True;s.ticked[rest]=s.b.clock
            if main and a['kind']=='plant':s.pour=Pour(a['args'][0]);s.hold=s.b.clock+Pour.LONG+.5
            else:s.hop(rest,11.);s.hold=s.b.clock+1.3
        return True
    def says(s,head,rest):
        a=next((a for a in s.rows if a['id']==rest),None)
        return ('Not done yet: '+a['name'] if a['done'] else f"{a['label']}: {a['name']}") if head=='home' and a else ''
# Money
class Money(Leaf):
    """What is left for today, with one touch to write down what was spent. Beside it the next bill and the jars."""
    view='money';WIDE=268
    def __init__(s,book):super().__init__(book);s.d=None;s.purse=Purse();s.paid=None
    def stamp(s):return repr(house.left(s.h)) if house else ''
    def read(s,now,live):
        s.d=house.left(s.h) if house else None;s.paid=None
        if not s.d:return
        left=None if s.d['hide'] else house.today_left(s.h,now.date());spent=house.number_of(s.h.daybook.days.get(now.date().isoformat())) or 0;s.purse.f=.6 if left is None else .04 if left<0 else max(.12,min(1,left/max(1,left+spent)))
    def steps(s):
        """Amounts that make sense where a coffee costs 3 or 150."""
        return (50,100,500) if house.unit(s.h) in ('\u20b9','\u00a5','\u20bd','\u20a9') else (2,5,20)
    def paint(s,w):
        d=s.d
        if not d:return
        bill,jars=d['bill'],d['jars'];x,y,W_,H_=LEFT,TOP,s.WIDE if bill or jars else RIGHT-LEFT,LOW-TOP;c=w.card(x,y,W_,H_,'sand',r=20);foot=y+H_;alone=W_>s.WIDE;say_=d['say'].rstrip('.');e=w.title(x+18,y+14,W_-36 if not alone else 250,say_,c,2);two=e>y+40
        none=not d['hide'] and d['spent'] in say_
        if not none or alone:w.note(x+18,e+3,W_-150 if not alone else 220,'Say what a month may cost, and this shows what is left for a day.' if none else d['spent'],c,3)
        s.purse.paint(w.p,w.z,x+W_-(68 if not alone else 116),foot-(55 if not alone else 34),(34 if two else 42) if not alone else 62,w.night);s.undo(w,x+16,foot-96,None,c);w.note(x+18,foot-63,140,'What did you spend?',c);X=x+16
        for n in s.steps():X+=w.soft(f'spend:{n}',X,foot-44,trackers.money(n,house.unit(s.h)),c,max(46,wide(trackers.money(n,house.unit(s.h)),SMALL,True)+20))+5
        w.round('spend:other',X+17,foot-29,'+');x+=W_+8;W_=RIGHT-x
        if not bill and not jars:return
        tall=64 if bill and jars else H_ if bill else 0
        if bill:
            key='bill:'+bill['id'];paid=s.paid is not None;c=w.strip(x,y,W_,tall,'blush',key,bill['name'],'Paid today' if paid else ', '.join(a for a in (bill['amount'],bill['say'][:1].lower()+bill['say'][1:] if bill['amount'] else bill['say']) if a),'letter',end=0 if tall>120 else 26,hop=s.hopped('bill'));w.tick('',x+W_-20,y+20 if tall>120 else y+tall/2,paid,c,'',11,(s.b.clock-s.paid)/.35 if paid and w.live else 1);y+=tall+8;H_-=tall+8
        if jars:s.shelf(w,jars,x,y,W_,H_,d['hide'])
    def shelf(s,w,jars,x,y,W_,H_,hide):
        """Every jar on its board, as they stand in the planner."""
        lid=lambda a:0 if a['full']<1 else 2;c=w.card(x,y,W_,H_,'leaf',r=16);most=min(len(jars),3 if H_>150 else 2);more=len(jars)-most+1 if len(jars)>most else 0;h=H_/most;low=62 if most==1 and H_>120 else 11
        def boards(g):
            q=QPainterPath();q.addRoundedRect(QRectF(0,0,W_,H_),16,16);g.setClipPath(q)
            for j in range(most):v=(j+1)*h-low-2;g.fillRect(QRectF(0,v+6,W_,8),lin(0,v+6,0,v+14,'#1f331250','#1f331200'));g.save();g.translate(0,v);g.setClipRect(QRectF(0,0,W_,7),Qt.IntersectClip);plank(g,W_,7,2+j);w.night and g.fillRect(QRectF(0,0,W_,7),tone('#0c1428',.30));g.restore()
        lay(w.p,made(('boards',W_,H_,most,w.night),W_,H_,w.z,boards),x,y)
        for j,a in enumerate(jars[:most]):
            Y_=y+j*h;big=most==1 and H_>120;size=112 if big else min(70,h-10);board=Y_+h-low;last=more and j==most-1
            if last:[w.put('jar',x+22+k*16,board+1.6,size*.72,round(b['full'],1),lid(b)) for k,b in enumerate(jars[j:j+2])]
            else:w.put('jar',x+W_/2 if big else x+size/2+7,board+(4 if big else 2.4),size,round(a['full'],1),lid(a))
            if big:e=w.name(x+14,board+10,W_-28,a['name'],c);w.note(x+14,e,W_-28,a['say'],c);continue
            X=x+size+15 if not last else x+66;room=x+W_-10-X;name,say_=(f'{more} more','In the planner' if s.h.opens else '') if last else (a['name'],a['say']);n=min(2 if h>66 else 1,len(broken(name,room,TEXT,True,False,2)));e=w.name(X,board-17*n-16*bool(say_)-5,room,name,c,n);say_ and w.note(X,e,room,say_,c);last and s.h.opens and w.hit('more:money',x,Y_,W_,h)
    def soon(s,z):return [lambda n=n:s.purse.bag(n/7) for n in range(8)] if s.purse.size else ()
    def step(s,dt):s.purse.step(dt);return s.hopping(dt) or not s.purse.quiet or s.hold>0
    def rest(s):s.hops={};s.purse.rest()
    def point(s,x,y,dx,dt):
        if abs(x-(LEFT+s.WIDE-68))<56 and TOP+44<y<LOW-54 and abs(dx)>.5:s.purse.push(clamp(dx*.5,-9,9));return True
        return False
    def wrote(s,r,coins):
        """It is in the book, and can be taken out again."""
        s.print=None;s.hold=0.;s.purse.spend(coins);s.b.undoable(lambda:house.kept(s.h,'spend.remove',id=r['id']))
    def press(s,head,rest):
        h=s.h
        if head=='bill':
            a=s.d and s.d['bill']
            if a and a['id']==rest and s.paid is None and house.touch(h,rest):
                s.print=None;s.b.undoable(lambda:house.touch(h,rest))
                if s.b.live:s.paid=s.b.clock;s.hop('bill',11.);s.hold=s.b.clock+1.3
            return True
        if head!='spend':return False
        if rest!='other':r=house.pay(h,rest);r.get('ok') and s.wrote(r,2+s.steps().index(int(rest)));return True
        text=h.studio.editor('Money','What did you spend? An amount, and what it was for.')
        if text:
            r=house.pay(h,text)
            if r.get('ok'):s.wrote(r,3)
            else:s.i.card('Not written down',r.get('say') or 'How much was it?')
        return True
    def says(s,head,rest):return 'Another amount' if rest=='other' else 'Write this down as spent' if head=='spend' else 'Mark as paid' if head=='bill' else ''
# The week
class Week(Leaf):
    """Seven days on a washing line. A full day hangs full: the longer something takes, the larger its piece. The day one points at opens below."""
    view='week';CORD=TOP+36;SHEET=TOP+100   # Where the line hangs, and where the sheet with the open day begins.
    def __init__(s,book):super().__init__(book);s.rows=[];s.day=0;s.sway=[Spring(0,.03) for _ in range(7)];s.x=Spring(0,.05);s.bird=Hop()
    def read(s,now,live):
        h=s.h;o=h.o;meet=h.handy.meet;rows=o['tasks'];hours=o['start'],o['end'];clock=lambda t:clocktext(o,t,False);code=place(h)[1];names={};s.rows=[]
        for a in year.coming(now,code,rows,meet.days,7):names.setdefault(a['date'],a['name']+("'s birthday" if a.get('kind')=='birthday' else ''))
        for n in range(7):
            day=now.date()+dt.timedelta(n);iso=day.isoformat();at=now if not n else dt.datetime.combine(day,dt.time());d=year.day(at,rows,meet.rows,h.daybook.day(iso) if not n else None,hours,clock);marks=[m for m in d['marks'] if m['kind']!='done'];timed={m.get('id') for m in marks}
            loose=[r for r in rows if (k:=tasks.info(r)['id']) not in timed and not tasks.ticked(r,at) and (k in d['list'] and not r[1] if not n else r[3]['wait']==iso)];base=dt.datetime.combine(day,dt.time());name=names.get(iso,'')
            list_=[Row(at='',title=name,piece=Y.wear(name,'day',0))]*bool(name)+[Row(at=clock(base+dt.timedelta(minutes=m['at'])),title=m['title'],piece=Y.wear(m.get('id') or m['key'],'due' if m.get('deadline') else m['kind'],m['mins'] or 0)) for m in marks]+[Row(at='',title=r[0],piece=Y.wear(r[3]['id'],'todo',r[3]['mins'] or 0)) for r in loose];s.rows.append(Row(date=iso,day=day,name=name,free=sum(b-a for a,b in d['free']),list=list_,hang=s.hang([a.piece for a in list_])))
        s.day=min(s.day,6)
        if not live:s.x.snap(s.day)
    STEP=(RIGHT-LEFT-34)/7
    def hang(s,l):
        """Where the pieces of a day hang, counted from the middle of the day. On a full day they hang close together."""
        l=l[:4];room=s.STEP-6;k=round(max(.30,min(.40,room/max(1,sum(a.w for a in l)))),2);n=[a.w*k for a in l];gap=min(3,(room-sum(n))/(len(n)-1)) if len(n)>1 else 0;x=-(sum(n)+gap*(len(n)-1))/2;out=[]
        for a,m in zip(l,n):out.append((a,x,k));x+=m+gap
        return out
    def sheet(s,x,y,W_,low):
        """The day that is open and what it holds are one sheet: a tab that runs out into the ground of the card."""
        a=s.at(s.x.v)-s.STEP/2+.5;b=a+s.STEP-1;t=s.SHEET;l,r=x+.8,x+W_-.8;f=min(8,a-l-1,r-b-1);q=QPainterPath(QPointF(l,t));q.lineTo(a-f,t);q.quadTo(a,t,a,t-f);q.lineTo(a,y+17);q.quadTo(a,y+5,a+12,y+5);q.lineTo(b-12,y+5);q.quadTo(b,y+5,b,y+17);q.lineTo(b,t-f);q.quadTo(b,t,b+f,t);q.lineTo(r,t);q.lineTo(r,low-19);q.arcTo(QRectF(r-38,low-38.8,38,38),0,-90);q.lineTo(l+19,low-.8);q.arcTo(QRectF(l,low-38.8,38,38),270,-90);q.closeSubpath();return q
    def cord(s,u):return s.CORD+7*math.sin(math.pi*u)
    def at(s,j):return LEFT+17+(j+.5)*s.STEP
    def paint(s,w):
        x,y,W_,H_=LEFT,TOP,RIGHT-LEFT,LOW-TOP;c=w.card(x,y,W_,H_,'air',r=20);p=w.p;night=w.night;top=s.SHEET;n=s.STEP-1
        for j,d in enumerate(s.rows):
            a=w.warm('day:'+d.date);j!=s.day and a>.01 and box(p,s.at(j)-n/2,y+5,n,top-y-7,12,tone('#ffffff',(.07 if night else .30)*a))
        pole=lambda X:lay(p,made(('mast',night),14,80,w.z,lambda g:(g.setClipRect(QRectF(0,0,14,top-y-25)),Y.mast(g,90),night and g.fillRect(QRectF(1,0,8.4,80),tone('#0c1428',.35)))),X,y+25);pole(x+5);pole(x+W_-16);fill(p,s.sheet(x,y,W_,y+H_),tone('#ffffff',.10 if night else .76));span=W_-20;lay(p,made(('cord',span),span+4,26,w.z,lambda g:(g.translate(2,6-s.CORD),Y.rope(g,[(span*k/36,s.cord(k/36)) for k in range(37)]))),x+8,s.CORD-6)
        for j,d in enumerate(s.rows):
            X=s.at(j);on=j==s.day;w.note(X-s.STEP/2,y+7,s.STEP,f"{'Today' if not j else tasks.days[d.day.weekday()][:3]+' '+str(d.day.day)}",c,side='middle',bold=on);w.hit('day:'+d.date,X-s.STEP/2,y+4,s.STEP,top-y-4);v=s.sway[j].v
            for k,(a,q,z) in enumerate(d.hang):
                pm,m=Y.hung(a,z,w.z);X1=X+q;Y1=s.cord((X1+a.w*z/2-x-10)/span)-.6
                if v:turned(p,pm,w.z,X1+a.w*z/2,Y1,v*(1+.22*((k*5+j)%3-1)),ay=m/(pm.height()/w.z))
                else:lay(p,pm,X1-m,Y1-m)
            if not d.hang and (j==s.day or all(b.hang for b in s.rows[:j])):h=max(0,s.bird.v) if on else 0;lay(p,made(('robin',),26,17,w.z,lambda g:(g.translate(15,15),g.scale(.84,.84),Y.robin(g))),X-12,s.cord((X+3-x-10)/span)-16.4-h*4)
        d=s.rows[s.day];Y_=top+8;w.name(x+18,Y_,230,f'{tasks.days[d.day.weekday()]} {d.day.day} {tasks.months[d.day.month-1]}',c);w.note(x+252,Y_+1,W_-(302 if d.list else 270),f'{year.span(d.free)} free' if d.free else '',c,side='right');d.list and w.round('set:plan',x+W_-28,Y_+9,'+',13);when=lambda a:a.at or ('All day' if a.piece.shape=='star' else 'Any time');timed=max([wide(when(a),SMALL) for a in d.list[:3]],default=0)+10
        for j,a in enumerate(d.list[:3]):
            yy=Y_+21+j*18.5;left=len(d.list)-3;more=f'and {left} more' if j==2 and left>0 else '';m=wide(more,SMALL)+10 if more else 0;s.dot(w,x+25,yy+8,a.piece);w.note(x+38,yy,timed,when(a),c);w.note(x+38+timed,yy,W_-56-timed-(m or 24),a.title,c,bold=True)
            if more:w.note(x+W_-18-m,yy,m,more,c,side='right')
        if not d.list:w.note(x+18,Y_+18,W_-40,'Nothing is planned.' if s.day else 'Nothing more is planned for today.',c);w.go('set:plan',x+16,Y_+42,'Add a task',c)
    def dot(s,w,x,y,l):
        """The piece again, small beside its name: its shape and its colour."""
        k=15/max(l.w,l.h);pm=made(('mini',l),20,20,w.z,lambda g:(g.translate(10-l.w*k/2,10-l.h*k/2),g.scale(k,k),Y.garment(g,l)));lay(w.p,pm,x-10,y-10)
    def step(s,dt):s.x.to=s.day;s.x.step(dt,'soft',1.25,'None');[a.step(dt,'pop',.42,'Subtle') for a in s.sway];go=s.bird.step(dt);return go or s.x.moving or any(a.moving for a in s.sway)
    def rest(s):[a.snap(0) for a in s.sway];s.x.snap(s.day);s.bird=Hop()
    def point(s,x,y,dx,dt):
        j=int((x-LEFT-17)//s.STEP)
        if not TOP<y<TOP+96 or not 0<=j<7:return False
        go=j!=s.day;s.day=j
        if go and not s.rows[j].hang:s.bird.kick(8.)
        if abs(dx)>.5:
            for k in (j-1,j,j+1):
                if 0<=k<7:s.sway[k].vel+=clamp(dx*(7 if k==j else 2.2),-75,75)
            go=True
        return go
    def press(s,head,rest):
        if head=='set' and rest=='plan':
            write(s.h,s.rows[s.day].date if s.day else '');s.print=None;return True   # Without a date it is for today.
        if head!='day':return False
        s.h.openday(s.i,'week',date=rest);return True
    def says(s,head,rest):return 'Add a task for '+('today' if not s.day else tasks.days[s.rows[s.day].day.weekday()]) if head=='set' else 'Open your tasks' if head=='day' and not s.h.opens else 'Open '+tasks.days[dt.date.fromisoformat(rest).weekday()] if head=='day' else ''
# Goals
class Goals(Leaf):
    """Every goal is a balloon. One stands large with its next step, and climbs when that is done; the others wait beside it."""
    view='goals';WIDE=268
    def __init__(s,book):super().__init__(book);s.all=[];s.leaf=0;s.up={};s.pick='';s.cloth={}
    def read(s,now,live):
        s.all=trackers.goals(s.h)['list'];s.cloth=Y.cloths([g['id'] for g in s.all])
        for g in s.all:
            to=g['done']/len(g['steps']) if g['steps'] else 0.
            if g['id'] in s.up:s.up[g['id']].set(to,live)
            else:s.up[g['id']]=Rise(to)
        s.up={g['id']:s.up[g['id']] for g in s.all}
        if s.pick not in s.up:s.pick=next((g['id'] for g in s.all if g['next']),s.all[0]['id'] if s.all else '')
        s.leaf=min(s.leaf,s.leaves()-1)
    def main(s):return next((g for g in s.all if g['id']==s.pick),None)
    def others(s):return [g for g in s.all if g['id']!=s.pick]
    def leaves(s):return max(1,-(-len(s.others())//3))
    def rows(s):return s.others()[s.leaf*3:s.leaf*3+3]
    def card(s,g):return f"{Y.DYE[s.cloth[g['id']]]} .30"
    def ways(s,g):return s.cloth[g['id']],min(3,len(g['steps'])-g['done'])
    def told(s,g):return 'Every step is done' if g['steps'] and g['done']==len(g['steps']) else f"{g['done']} of {plural(len(g['steps']),'step','steps')}" if g['steps'] else 'No steps yet'
    def paint(s,w):
        g=s.main()
        if not g:s.empty(w,'sky','','Something you want to reach','Name a goal and its steps. With every step that is done its balloon climbs.','open','Open the planner');Rise(.55).paint(w,LEFT+366,LOW-20,TOP+136,142,2,2);return
        x,y,W_,H_=LEFT,TOP,s.WIDE,LOW-TOP;c=w.card(x,y,W_,H_,s.card(g),r=20);foot=y+H_;s.up[g['id']].paint(w,x+W_-62,foot-14,y+137,140,*s.ways(g));room=W_-138;e=w.title(x+18,y+14,room,g['name'],c,2);e=w.note(x+18,e+4,room,s.told(g),c)
        if g['by']:e=w.note(x+18,e,room,g['by'],c)
        next_=next((a for a in g['steps'] if a['id']==g['next']),None)
        if next_:
            n=min(2,len(broken(next_['text'],room,TEXT,True,False,2)),max(1,int((foot-50-e-2)//17)));w.name(x+18,foot-50-17*n,room,next_['text'],c,n);foot-50-17*n-17>e and w.note(x+18,foot-67-17*n,room,'Next',c);m=w.go(f"step:{g['id']}:{next_['id']}",x+16,foot-44,'Done',c,sign='ok');s.undo(w,x+16+m+21,foot-29,g['id'])
        else:m=w.go('open',x+16,foot-44,'Open',c) if s.h.opens else -6;s.undo(w,x+16+m+21,foot-29,g['id'])
        rest=s.rows()
        if not rest:s.steps(w,g);return
        for a,(X,Y_,A,B) in zip(rest,grid(len(rest),1,x+W_+8,TOP,RIGHT-x-W_-8)):w.strip(X,Y_,A,B,s.card(a),'goal:'+a['id'],a['name'],s.told(a),'balloon',*s.ways(a),hop=s.hopped(a['id']))
    def soon(s,z):
        g=s.main();n,left=s.ways(g) if g else (0,0);night=int(s.b.dark);after=min(3,len(g['steps'])-g['done']-1) if left else 0;return [lambda k=k,q=q:Y.thing('balloon',140,z,n,k,q,night) for k,q in ((after,0.),(after,1.))] if left else ()
    def steps(s,w,g):
        """A single goal has room for its steps."""
        x,y,W_,H_=LEFT+s.WIDE+8,TOP,RIGHT-LEFT-s.WIDE-8,LOW-TOP;c=w.card(x,y,W_,H_,'paper',r=20);l=g['steps']
        if not l:w.name(x+16,y+14,W_-32,'No steps yet',c);w.note(x+16,y+34,W_-32,'A goal is easier with small steps. Write them down in the planner.' if s.h.opens else 'A goal is easier with small steps.',c,5);w.put('pad',x+W_/2,LOW-12,84);return
        first=max(0,min(len(l)-5,next((j for j,a in enumerate(l) if not a['done']),len(l))-1)) if len(l)>5 else 0;show=l[first:first+5];step=min(35,(H_-16)/len(show))
        for j,a in enumerate(show):
            Y_=y+8+j*step;key='' if a['done'] else f"step:{g['id']}:{a['id']}";warm=w.warm(key);warm>.01 and box(w.p,x+6,Y_+1,W_-12,step-2,12,tone(c.ink,.07*warm));w.tick('',x+24,Y_+step/2,a['done'],c,'',10);n=min(2 if step>33 else 1,len(broken(a['text'],W_-54,SMALL,not a['done'],False,2)));w.note(x+42,Y_+step/2-8*n-.5,W_-54,a['text'],c,n,bold=not a['done']);key and w.hit(key,x+6,Y_,W_-12,step)
    def step(s,dt):return any([a.step(dt) for a in s.up.values()]) or s.hopping(dt)
    def rest(s):[a.rest() for a in s.up.values()];s.hops={}
    def turn(s,by):
        if not 0<=s.leaf+by<s.leaves():return False
        s.b.swap(by);s.leaf+=by;return True
    def point(s,x,y,dx,dt):
        if s.pick and LEFT+s.WIDE-120<x<LEFT+s.WIDE and y>TOP and abs(dx)>.5:s.up[s.pick].w.vel+=clamp(dx*3.4,-40,40);return True
        return False
    def press(s,head,rest):
        id,_,step=rest.partition(':');g=next((g for g in s.all if g['id']==id),None)
        if head=='goal' and g:s.b.swap();s.pick=id;s.leaf=min(s.leaf,s.leaves()-1);return True
        if head!='step':return False
        a=g and next((a for a in g['steps'] if a['id']==step),None)
        if a and not a['done']:
            set_=lambda on:(trackers.step(s.h,id,step,on),s.h.save(),setattr(s,'print',None));set_(True);s.b.undoable(lambda:set_(False),about=id)
        return True
    def says(s,head,rest):
        id,_,step=rest.partition(':');g=next((g for g in s.all if g['id']==id),None);a=g and next((a for a in g['steps'] if a['id']==step),None);return 'This step is done'+(': '+a['text'] if a else '') if head=='step' else 'Look at this goal' if head=='goal' else ''
# The year
class Year(Leaf):
    """Every day a stem, as tall as what was done, in the colour of how it felt. The pointer is the wind and reads them."""
    view='year';AT=((TOP+106,0),(TOP+166,6));TALL=40
    def __init__(s,book):super().__init__(book);s.reeds=Reeds();s.day=None;s.next=[];s.year=None
    def read(s,now,live):
        h=s.h;meet=h.handy.meet;rows=h.o['tasks'];code=place(h)[1];s.year=year.row(now,h.daybook,[*year.holidays(code,now.year),*year.birthdays(rows,meet.days)]);s.left=year.left(now);s.start=dt.date(now.year,1,1);n=len(s.year['lights']);mood=trackers.find(h,'mood');mood=mood and mood['on'] and not mood['private'];today=s.year['today']
        felt=[trackers.value(h,'mood',(s.start+dt.timedelta(j)).isoformat()) if mood and j<=today else None for j in range(n)] if live is not None else [None]*n;s.reeds.set([(s.year['lights'][j]/100,felt[j]-1 if felt[j] else None) for j in range(n)],today);s.half=(dt.date(now.year,7,1)-s.start).days;s.grown=any(s.year['lights']);s.next=year.coming(now,code,rows,meet.days)[:2];s.now=now.date()
    def line(s,j):
        """The day under a stem: its row, and where it stands."""
        k=int(j>=s.half);first,last=(s.half,len(s.reeds.days)) if k else (0,s.half);step=(RIGHT-LEFT-36)/184;return LEFT+18+(j-first+.5)*step,s.AT[k][0],step
    def under(s,x,y):
        if not s.year or not TOP+60<y<LOW-4:return None
        k=int(y>TOP+124);step=(RIGHT-LEFT-36)/184;j=int((x-LEFT-18)//step)+(s.half if k else 0);return j if (s.half if k else 0)<=j<(len(s.reeds.days) if k else s.half) else None
    def alone(s):s.day=None
    def about(s,j):
        """What a day held, in words."""
        y=s.year;d=s.start+dt.timedelta(j);names=[m['name']+"'s birthday"*(m['kind']=='birthday') for m in y['marks'] if m['day']==j];a=[year.things(y['done'][j])+' done']*bool(y['done'][j])+[f"{year.span(y['focus'][j])} of focus"]*bool(y['focus'][j])+[f"{year.span(y['rest'][j])} of rest"]*bool(y['rest'][j]);m=s.reeds.days[j][1];a+=[FEEL[m].lower()] if m is not None else [];text=', '.join(a);text=text[:1].upper()+text[1:];n=j-y['today']
        return '. '.join([b for b in (', '.join(names),text or ('' if names else f"In {plural(n,'day','days')}" if n>0 else 'Nothing written down' if n<0 else 'Today')) if b])
    def paint(s,w):
        if not s.year:return
        x,y,W_,H_=LEFT,TOP,RIGHT-LEFT,LOW-TOP;c=w.card(x,y,W_,H_,'paper',r=20);j=s.day
        if j is None:w.title(x+18,y+12,220,s.left,c);w.note(x+18,y+38,200,f'in {s.start.year}. Every stem is a day.',c);s.grown or w.note(x+18,y+55,W_-36,'What you do on a day lets its stem grow.',c)
        ahead=[]
        for a in s.next:
            d=dt.date.fromisoformat(a['date']);when=year.away(d,s.now);name=a['name']+"'s birthday"*(a.get('kind')=='birthday');b=wide(when,SMALL);ahead.append((when,b,name,min(W_-222-b,wide(name,SMALL,True))))
        if j is not None:
            d=s.start+dt.timedelta(j);says=s.about(j);w.title(x+18,y+12,250,f'{tasks.days[d.weekday()]} {d.day} {tasks.months[d.month-1]}',c)
            if ahead and wide(says,SMALL)>W_-60-max(b+8+m for _,b,_,m in ahead):ahead=[]   # The words of the day need the whole line, so what is coming makes room.
            w.note(x+18,y+38,W_-36 if not ahead else W_-60-max(b+8+m for _,b,_,m in ahead)+2,says,c)
        for n,(when,b,name,m) in enumerate(ahead):w.note(x+W_-18-b,y+17+n*19,b+2,when,c);w.note(x+W_-18-b-8-m,y+17+n*19,m,name,c,bold=True)
        step=(W_-36)/184;days=len(s.reeds.days)
        for k,(base,m0) in enumerate(s.AT):
            a,b=(s.half,days) if k else (0,s.half);s.reeds.paint(w,x+18,base,step,s.TALL,a,b,-1 if j is None else j)
            for m in range(m0+1,m0+7):n=(dt.date(s.start.year,m,1)-s.start).days-a;w.note(x+18+n*step,base+3,60,tasks.months[m-1][:3],c)
        for m in s.year['marks']:
            if m['day']>s.year['today']:X,base,_=s.line(m['day']);red='#c2412f' if not c.night else '#ff9a83';q=QPainterPath(QPointF(X,base));q.quadTo(X,base-s.TALL*.22,X+2,base-s.TALL*.34);line(w.p,q,red,1.2);oval(w.p,X+2.2,base-s.TALL*.40,2.3,2.3,red)   # A day somebody looks forward to is in bud.
        s.h.opens and w.hit('day:year',x+12,y+60,W_-24,H_-64)
    def step(s,dt):return s.reeds.step(dt)
    def rest(s):s.reeds.rest()
    def point(s,x,y,dx,dt):
        j=s.under(x,y);go=j!=s.day;s.day=j
        if j is not None and abs(dx)>.4:s.reeds.blow(j,clamp(dx*.35,-3.4,3.4));go=True
        return go
    def press(s,head,rest):
        if head!='day':return False
        s.h.openday(s.i,'year',**(dict(date=(s.start+dt.timedelta(s.day)).isoformat()) if s.day is not None else {}));return True
    def says(s,head,rest):return ('Open the year' if s.day is None else 'Open this day') if head=='day' else ''
KIND=dict(now=Now,habits=Habits,health=Health,home=Home,money=Money,week=Week,goals=Goals,year=Year)
# All pages of one notch
class Book:
    def __init__(s,island):
        s.i=island;s.own=hasattr(island,'kind');s.name='';s.leaves={};s.saver=s.idle=s.soon=s.back=s.t=s.was=None;s.clock=0.;s.live=s.moving=s.dark=False;s.a,s.b=Spring(0,.05),Spring(0,.05);s.at=-9.;s.dir=0;s.asked=-9.;s.list=None;s.cut=[];s.last=None;s.warmed=set()
    def names(s):
        """The pages there are."""
        if s.list is None or s.t is None or not s.listed<=time.perf_counter()<s.listed+1:s.listed=time.perf_counter();s.list=[a for a in PAGES if has(s.i.h,a)]
        return s.list
    def page(s):
        """The main notch opens on the page used last. A widget of its own keeps its page."""
        if not s.own or not s.name:a=s.i.h.daybook.look.get('page');a=OLD.get(a,a);s.name=a if a in PAGES else 'now'
        return s.name if s.name in s.names() else 'now'
    def leaf(s,name):
        if name not in s.leaves:s.leaves[name]=KIND[name](s)
        return s.leaves[name]
    def go(s,name):
        name=OLD.get(name,name);here=s.page()
        if name not in s.names() or name==here:return False
        s.swap(1 if PAGES.index(name)>PAGES.index(here) else -1);s.name=name;s.leaf(name).print=None;s.i.keep(.5);old=s.leaves.get(here)
        if getattr(old,'set',None):old.set=old.draft=None   # What was half written down there is not waiting when one comes back.
        if not s.own:
            s.i.h.daybook.look['page']=name
            if s.saver is None:s.saver=QTimer(s.i);s.saver.setSingleShot(True);s.saver.timeout.connect(s.i.h.save)
            s.saver.start(1500)   # Written down once, after the last turn.
        s.i.repaint_area();return True
    def undoable(s,fn,quiet=False,about=''):
        """The last thing done can be taken back for a while. about: what it was done to, a page may show the button there. quiet: the way back stands where it was done, so there is no button for it."""
        s.back=(fn,time.perf_counter()+UNDO,s.leaf(s.page()),about) if fn and not quiet else None
        if s.back:QTimer.singleShot(int(UNDO*1000)+90,s.i,s.i.repaint_area)
    # From one page to the next
    def picture(s,leaf):
        """A page as a picture, with what can be pressed on it."""
        z,k=s.z,s.kit;pm=QPixmap(math.ceil(W*z),math.ceil((H-TOP+14)*z));pm.fill(Qt.transparent);q=QPainter(pm);q.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform|QPainter.TextAntialiasing);q.scale(z,z);q.translate(0,14-TOP);items=s.i.items;n=len(items)
        try:leaf.paint(Sheet(s.i,q,k,s.t or 0.,s.live))
        finally:q.end()
        own=items[n:];del items[n:];return pm,own
    def swap(s,by=0):
        """What is shown now gives way to what comes: by says from which side, 0 is on the spot."""
        s.was=None
        if s.live and s.t is not None and s.last and Y.heard is None:
            try:s.was=s.picture(s.leaf(s.last))[0]
            except Exception:s.was=None
        s.dir=by;s.at=s.clock;s.new=None;s.i.keep(.4)
    def look(s,leaf,t,now):
        """Read again what there is to say, when something changed. What was just done stays for a moment."""
        if leaf.hold:
            if s.clock<leaf.hold and s.live:return
            leaf.hold=0.;leaf.print=None
            if s.live and leaf is s.leaves.get(s.last):s.swap()
        if leaf.print not in (None,'new') and s.asked<=t<s.asked+.09:return
        s.asked=t;new=hash((Y.print_of(s.i.h),leaf.stamp()))
        if new!=leaf.print:leaf.read(now,s.live and leaf.print!='new');leaf.print=new
    # One picture
    def paint(s,p,k,t,live):
        i=s.i;still=getattr(i,'still',False);w=Sheet(i,p,k,t,live);s.kit=k;now=dt.datetime.now();fresh=s.t is None or w.z!=getattr(s,'z',0);step=0. if s.t is None or still or not live else clamp(t-s.t,0,.034);s.z=w.z;s.dark=w.night;s.live=live
        if not still:s.t=t;s.clock+=step if live else 1.
        s.list=None if s.list and s.clock-getattr(s,'counted',-9)>1 else s.list;s.counted=s.clock if s.list is None else getattr(s,'counted',s.clock);name=s.page();leaf=s.leaf(name);first=leaf.print is None and not hasattr(leaf,'seen')
        if first:leaf.print='new';leaf.seen=True
        s.look(leaf,t,now)
        if i.pointer is None and getattr(s,'finger',None):s.finger=None;leaf.alone()
        if s.back and s.back[1]<=time.perf_counter():s.back=None
        if not live:leaf.rest()
        moving=bool(leaf.step(step)) if step else s.moving and live;Y.cut.clear();base=p.opacity();q=(s.clock-s.at)/.30
        if s.was is not None and live and not still and q<1:
            if s.new is None:s.new=s.picture(leaf)
            pm,own=s.new;dx=26*s.dir;a=smooth(q/.40);b=smooth((q-.24)/.56)
            for pic,o,x in ((s.was,1-a if s.dir else 1-smooth(q),-dx*soft(q)),(pm,b if s.dir else smooth(q*1.2),dx*(1-soft(q)))):
                if o>.004:p.setOpacity(base*o);lay(p,pic,x,TOP-14)
            p.setOpacity(base);i.items.extend(own);moving=True
        else:s.was=s.new=None;leaf.paint(w)
        s.cut=[*Y.cut];moving=s.row(w,name,step) or moving
        if not still:s.last=name;s.moving=moving
        if live and not still:
            if moving:i.keep(.08)
            else:s.rested()
    def row(s,w,name,step):
        """The names of the pages, the chosen one on a green ground that slides there, and the button that opens the planner."""
        p=w.p;names=s.names();n=[wide(NAMES[a],SMALL,True) for a in names];way='Planner' if s.i.h.opens else 'Tasks';full=wide(way,SMALL,True)+40;room=RIGHT-LEFT-sum(n);pad=(room-8-full)/2/len(n);words=pad>=8.5;pad=min(11.5,pad if words else (room-34)/2/len(n));x=LEFT;at=[]
        for a,m in zip(names,n):at.append((a,x,m+2*pad));x+=m+2*pad
        X,A=next((x,m) for a,x,m in at if a==name)
        for q,to,kind in ((s.a,X,'lead' if X<s.a.v else 'trail'),(s.b,X+A,'trail' if X<s.a.v else 'lead')):
            q.to=to
            if not s.live or s.last is None:q.snap()
            elif step:q.step(step,kind,1.1,'None')
        a0,b0=s.a.v,s.b.v
        for a,x,m in at:
            key='page:'+a;over=w.warm(key) if a!=name else 0
            if over>.01:box(p,x,ROW,m,28,14,tone(w.fg,.10*over))
            if x<a0-.5 or x+m>b0+.5:say(p,x,ROW,m,28,NAMES[a],SMALL,mix(w.mut,w.fg,over),True,'middle')
            w.hit(key,x,ROW-2,m,32)
        box(p,a0,ROW,b0-a0,28,14,GREEN);p.save();p.setClipRect(QRectF(a0,ROW,b0-a0,28))   # The words change their ink where the green lies under them.
        for a,x,m in at:
            if x+m>a0+.5 and x<b0-.5:say(p,x,ROW,m,28,NAMES[a],SMALL,'#ffffff',True,'middle')
        p.restore()
        over=w.warm('open')
        if words:w.pill('open',RIGHT-full,ROW,way,tone(w.fg,.12+.08*over),w.fg,full,28,'out')
        else:oval(p,RIGHT-14,ROW+14,14,14,tone(w.fg,.12+.08*over));w.sign('out',RIGHT-14,ROW+14,w.fg);w.hit('open',RIGHT-28,ROW-2,28,32)
        return s.a.moving or s.b.moving
    # Before and after
    def rested(s):
        """Nothing moves. The pages beside this one get ready unseen, and after a while without looking everything is given back."""
        if QGuiApplication.platformName()=='offscreen':return
        if s.idle is None:s.idle=QTimer(s.i);s.idle.setSingleShot(True);s.idle.timeout.connect(s.forget);s.soon=QTimer(s.i);s.soon.setSingleShot(True);s.soon.timeout.connect(s.ahead)
        s.idle.start(120000)
        if not s.soon.isActive() and (s.primed!=s.prime() or any((a,s.z,s.dark) not in s.warmed for a in s.names())):s.soon.start(220)
    primed=None
    def prime(s):a=s.leaves.get(s.last);return s.last,a and a.print,s.z,s.dark
    def ahead(s):
        if s.i.view!='Year' or s.moving:return
        if s.primed!=s.prime():   # First what a touch on this page will need, one picture at a time.
            try:
                for fn in s.leaves[s.last].soon(s.z):
                    t=time.perf_counter();fn()
                    if time.perf_counter()-t>.002:s.soon.start(30);return
            except Exception as ex:report.caught(ex,'yearpages')
            s.primed=s.prime()
        a=next((a for a in sorted(s.names(),key=lambda a:abs(PAGES.index(a)-PAGES.index(s.page()))) if (a,s.z,s.dark) not in s.warmed),None)
        if a is None:return
        s.warmed.add((a,s.z,s.dark));keep_=[*Y.cut]
        try:
            leaf=s.leaf(a)
            if not hasattr(leaf,'seen'):leaf.seen=True;leaf.read(dt.datetime.now(),False)
            s.picture(leaf)
        except Exception as ex:report.caught(ex,'yearpages')
        Y.cut[:]=keep_;s.soon.start(60)
    def forget(s):
        if s.i.view=='Year' and s.i.isVisible():s.idle.start(120000);return
        store.clear();s.was=s.new=None;s.warmed.clear()
def book(island):
    s=getattr(island,'yearbook',None)
    if s is None:s=island.yearbook=Book(island)
    return s
# What yearview.py and the notch use
def page(island):return book(island).page()
def go(island,name,**more):
    """Another page. more: the id of a thing that opens on it."""
    s=book(island);s.go(name);id=more.get('id')
    if s.page()=='health' and id:s.leaf('health').open(id)
    island.repaint_area()
def turn(island,by):
    """The wheel and the keys: first the rest of a page that holds more, then the next page. It ends at both ends."""
    s=book(island);names=s.names();j=names.index(s.page())+by
    if s.leaf(s.page()).turn(by):island.repaint_area();return True
    return 0<=j<len(names) and s.go(names[j])
def draw(island,p,k,t,live):book(island).paint(p,k,t,live)
def press(island,key):
    """True when it was done here."""
    s=book(island);head,_,rest=key.partition(':');name=s.page();leaf=s.leaf(name)
    if head=='page':
        if not s.go(rest) and getattr(leaf,'set',None):leaf.shut()
        return True
    if head=='open' or head=='more':island.h.openday(island,rest or VIEW.get(name,name));return True
    if key=='set:undo':
        if s.back:fn=s.back[0];s.back=None;fn()
        for a in s.leaves.values():a.print=None;a.hold=0.
        return True
    return leaf.press(head,rest)
def tip(island,x,y):
    """Called for every move of the pointer, so the things feel it here."""
    s=book(island)
    if s.t is None:return ''
    now=time.perf_counter();was=getattr(s,'finger',None);s.finger=x,y,now;leaf=s.leaf(s.page());near=was and now-was[2]<.25   # One that comes from far away pushes nothing.
    if y>TOP-4 and leaf.point(x,y,x-was[0] if near else 0.,now-was[2] if near else .1):
        if s.live:island.keep(.15)
        else:island.repaint_area()
    return next((text for r,text in reversed(s.cut) if r.contains(QPointF(x,y))),'') or leaf.tip(x,y)
TELL=dict(now='What comes next',habits='What you repeat',health='What you keep an eye on',home='What the house asks for',money='What is left',week='The next seven days',goals='What you want to reach',year='Every day of this year')
def says(island,key):
    """What a click does, for everything that is not explained where it stands."""
    s=book(island);head,_,rest=key.partition(':')
    if head=='page':return TELL.get(rest,'')
    if head=='open':return 'Open the planner' if island.h.opens else 'Open your tasks'
    if head=='more':return 'Show all of them'
    if key=='set:undo':return 'Take it back'
    if head=='tick':row=tasks.find(island.h.o['tasks'],rest);return 'Mark as done'+(': '+row[0] if row else '')
    return s.leaf(s.page()).says(head,rest)
def drop(island,id):
    s=book(island)
    if s.live and s.last:s.leaf(s.page()).drop(id)
def lively(island):return book(island).moving
def stale(island):
    """Whether the picture on the screen is no longer true."""
    s=book(island);leaf=s.leaves.get(s.last)
    return not leaf or leaf.ticks() or bool(leaf.hold) or hash((Y.print_of(island.h),leaf.stamp()))!=leaf.print
def retreat(island):
    """A page that cannot be drawn makes room for Now. Its name is still there to try it again."""
    s=book(island);s.name='now';s.was=s.new=None;s.leaves.clear();s.last=None;s.own or island.h.daybook.look.update(page='now')
