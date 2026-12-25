"""Lyrics: reading them, following the song, the question inside the notch and the lyrics in their own notch. No network, no real player."""
import os,sys,time;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path[:0]=['app','build']
from film import Film,Clock,finish,app
import lyrics,studio,native,datetime
from playhead import Playhead
from PySide6.QtCore import QPointF,QEvent,Qt,QPoint,QRect
from PySide6.QtGui import QMouseEvent
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,more if not ok else '',flush=True);bad.append(text) if not ok else None

# Reading. A long pause stays in as an empty line, a short one and the end mark do not.
raw='[ar: A singer]\n[00:12.50] First line\n[00:15.00]\n[00:16.00] Second line\n[00:20.0] <00:20.10> Third <00:20.90> line\n[00:24.00]\n[00:31.00][01:10.00] Chorus\n[01:14.00]'
rows=lyrics.parse(raw)
check('timed lines are read in order',rows==[(0.,''),(12.5,'First line'),(16.,'Second line'),(20.,'Third line'),(24.,''),(31.,'Chorus'),(70.,'Chorus')],rows)
check('nothing to read gives no lines',lyrics.parse('')==[] and lyrics.parse('Plain words\nwithout times')==[])
check('the line being sung is found',[lyrics.spot(rows,t) for t in (0,12.4,12.5,19.9,500)]==[0,0,1,2,6])
check('a line fills while it is sung',lyrics.sung(rows,1,12.5,200)==0 and 0<lyrics.sung(rows,1,13.3,200)<1 and lyrics.sung(rows,1,15.9,200)==1)

film=Film(size=(1180,420),music=False,season='Off',character='None');h=film.h;i=film.i;s=h.studio;o=h.o;o['media']=True;sent=[]
# Where the song is, for a player that tells its position only when a song starts.
def heard(*rows):
    """What the clock says after these readings: the second, the title, the position and the second when that was told."""
    keep,start,a=Clock.at,time.time(),Playhead()
    for t,title,pos,told in rows:Clock.at=keep+t;out=a.read(title,pos,datetime.datetime.fromtimestamp(start+told),True,200)
    Clock.at=keep;return out
def off(lag,phase):
    """How wrong it is 20 seconds into the new song, read every second and a half. lag: how long its title comes after its position."""
    rows=[(t,'B' if t>=100+lag else 'A',0.,100 if t>=100 else 0) for n in range(82) if (t:=phase+1.5*n)<121];return abs(heard(*rows)-(rows[-1][0]-100))
got={lag:max(off(lag,p*.05) for p in range(30)) for lag in (0,.3,.8,1.4,-.3,-1.)};check('a new song is where it is, whether its title or its position comes first',max(got.values())<.05,got)
def skip(then,lag,phase):
    """The same when somebody goes on to one song more, so many seconds after the first."""
    rows=[(t,'C' if t>=100+then+lag else 'B' if t>=100+lag else 'A',0.,100+then if t>=100+then else 100 if t>=100 else 0) for n in range(82) if (t:=phase+1.5*n)<121];return abs(heard(*rows)-(rows[-1][0]-100-then))
got={(then,lag):max(skip(then,lag,p*.05) for p in range(30)) for then in (.9,1.2,2,3) for lag in (.3,.8)};check('also when somebody goes on to one more right away',max(got.values())<.05,got)
check('or when the player tells its position twice before the title',abs(heard((99,'A',0.,0),(100.4,'A',0.,100),(101.9,'A',1.6,101.6),(103.1,'B',1.6,101.6))-3.1)<.05)
check('the end of the song before is no place in the new one',heard((96,'A',95.,95),(97.5,'A',95.,95),(99,'B',95.,95))==0.);check('nor is a place somebody went back to in it a while ago',heard((50,'A',50.,50),(51.5,'A',10.,51.5),*((53+1.5*n,'A',10.,51.5) for n in range(4)),(59,'B',10.,51.5))==0.)
studio.lyrics=lambda song:(sent.append((song['artist'],song['title'],song['duration'])),lyrics.parse(raw))[1]
job=h.job;h.job=lambda k,fn:h.receive(k,fn(),None) if k=='lyrics' else None
def song(title='A tune',pos=0.,playing=True,**k):
    h.track=dict(title=title,artist='A singer',playing=playing,pos=pos,duration=200,app='Cosmotune',seek=True,players=[],received=time.monotonic(),**k);s.forced=False;h.refresh()
def roll(seconds=1.):
    for _ in range(round(seconds*30)):Clock.at+=1/30;n.frame()
def keys(w=None):return [k for r,k in (w or i).items]
song();film.open('Home');film.run(.4,False);film.tap('Lyrics',keep=False);film.run(.5,False)
check('the first time it asks inside the notch, and sends nothing',i.panel=='Lyrics' and 'Show lyrics' in keys() and not sent and not o['lyrics'],(i.panel,keys(),sent))
film.tap('Show lyrics',keep=False);film.run(.3,False)
check('a yes shows them, with only artist, title and length sent',o['lyrics'] and sent==[('A singer','A tune',200)] and s.lines==rows,(sent,s.lines))
check('and turns on their own notch',o['lyricsNotch'])
i.showpanel('');film.run(.4,False)
check('opening the notch again brings the lyrics back',i.default()=='Lyrics',i.default())
i.showpanel('Lyrics');i.leaveAt=0;film.run(.3,False)
asked=[];h.media=lambda k,v=0:asked.append((k,v));song(pos=17);film.run(1.2,False)
line=next((k for k in keys() if k.startswith('Line:')),'');check('lines can be tapped',bool(line),keys())
i.activate('Line:3');check('a tap jumps to that line',asked==[('seek',20.)],asked);asked.clear()
def bar(share,to=None):
    # On the bar itself, wherever it is drawn.
    g=i.pos();z=i.zoom;y=(118+i.off.y())*z
    for kind,part in ((QEvent.MouseButtonPress,share),(QEvent.MouseMove,share if to is None else to),(QEvent.MouseButtonRelease,share if to is None else to)):
        q=QPointF((66+368*part+i.off.x())*z,y);app.sendEvent(i,QMouseEvent(kind,q,QPointF(g)+q,Qt.LeftButton if kind!=QEvent.MouseMove else Qt.NoButton,Qt.NoButton if kind==QEvent.MouseButtonRelease else Qt.LeftButton,Qt.NoModifier))
for part in (.25,.5,1.):
    asked.clear();bar(part);check(f'the bar goes where it is clicked, at {part}',len(asked)==1 and asked[0][0]=='seek' and abs(asked[0][1]-200*part)<2,asked)
asked.clear();bar(.2,.75);check('and where it is dragged to',len(asked)==1 and abs(asked[0][1]-150)<2,asked);asked.clear()
i.activate('Home');check('the music button leaves the lyrics, also for next time',i.panel=='Home' and i.default()!='Lyrics' and not o['lyricsView'])
i.showpanel('')

# Their own notch.
w=h.words;song(pos=17);h.loop();film.run(.6,False);n=w.on.get(i.name)
check('the line being sung has its own notch under the main one',n is not None and n.isVisible() and n.now()==('Second line','Third line'),n and n.now())
if n:
    check('it is below the notch, not over it',n.body().top()>i.island().bottom(),(n.body(),i.island()))
    Clock.at+=4;n.frame();check('it moves on by itself',n.now()[0]=='Third line',n.now())
    i.showpanel('Lyrics');i.leaveAt=0;film.run(.6,False);w.sync();check('it steps aside while the big lyrics are open',not n.wanted())
    i.showpanel('Timer');i.leaveAt=0;film.run(.8,False);w.sync();roll();check('and makes room for an open panel',n.wanted() and n.body().top()>i.island().bottom(),(n.body(),i.island()));i.showpanel('');film.run(.8,False);roll()
    def send(kind,at,down=True):
        q=QPointF(at);app.sendEvent(n,QMouseEvent(kind,q-QPointF(n.pos()),q,Qt.LeftButton if kind!=QEvent.MouseMove else Qt.NoButton,Qt.LeftButton if down else Qt.NoButton,Qt.NoModifier))
    n.frame();a=n.body().center();send(QEvent.MouseButtonPress,a);send(QEvent.MouseMove,a+QPoint(40,60));send(QEvent.MouseMove,a+QPoint(120,240));send(QEvent.MouseButtonRelease,a+QPoint(120,240),False)
    there=n.body().center();check('it can be dragged anywhere and stays there',len(o['lyricsSpot'])==3 and abs(there.y()-a.y()-240)<6,(a,there,o['lyricsSpot']))
    h.loop();film.run(.3,False);n.frame();check('also after the next song line',abs(n.body().center().y()-there.y())<3)
    send(QEvent.MouseButtonPress,there);send(QEvent.MouseMove,there-QPoint(60,120));send(QEvent.MouseMove,a+QPoint(6,8));send(QEvent.MouseButtonRelease,a+QPoint(6,8),False)
    check('dropped near the notch it hangs there again',o['lyricsSpot']==[],o['lyricsSpot'])
    # The song ends while the notch is held: nothing may stick to the pointer.
    a=n.body().center();send(QEvent.MouseButtonPress,a);send(QEvent.MouseMove,a+QPoint(40,60));h.track['title']='';w.sync();film.run(.2,False);n.frame();n.timer.stop();n.hide();song(pos=17);w.sync();n.frame()
    before=n.pos();send(QEvent.MouseMove,a+QPoint(300,300),False);check('a song that ends while it is dragged lets go of it',n.grip is None and n.free is None and n.pos()==before,(n.grip,n.free));o['lyricsSpot']=[];w.sync();n.frame()
    # A notch near the foot of the display.
    room=native.area(i.scr);whole=lambda:room.contains(n.body()) and not n.body().intersects(i.island());low=[]
    def rest():
        """The notch and the lyrics have found their places."""
        i.leaveAt=0;film.run(.8,False);song(pos=17);w.sync();roll()
    for b in (.85,.9,.95,1.):h.place(i,'Free',.5,b);rest();low.append((b,whole(),n.body(),i.island()))
    check('there is room for it wherever the notch stands',all(a[1] for a in low),low);check('it hangs above when there is none below',low[-1][2].bottom()<low[-1][3].top(),low[-1]);n.out.snap(.3);n.out.to=1.;n.frame();check('and comes out of the notch there too',n.body().top()>low[-1][2].top(),(n.body(),low[-1][2]))
    i.activate('Tasks');rest();check('also over an open panel',i.panel=='Tasks' and whole(),(n.body(),i.island()));i.showpanel('');h.idle=0;h.relay.push(h.Signal('note','Tasks','Send the invoice','Now',seconds=60));rest();z=i.zoom;r=i.sigrect();card=QRect(round(i.island().x()+r.x()*z),round(i.island().y()+r.y()*z),round(r.width()*z),round(r.height()*z))
    check('and over a card that is there',i.sig and i.flipped() and whole() and not n.body().intersects(card),(i.sig,n.body(),card));[h.relay.drop(a) for a in list(h.relay.items)];h.place(i,'Top',.5,0);rest();check('at the top it hangs below as before',whole() and n.body().top()>i.island().bottom(),(n.body(),i.island()))
    h.place(i,'Top',.2,0);h.relay.push(h.Signal('note','Tasks','Send the invoice','Now',seconds=60));rest();z=i.zoom;r=i.sigrect();card=QRect(round(i.island().x()+r.x()*z),round(i.island().y()+r.y()*z),round(r.width()*z),round(r.height()*z));check('and no card beside the notch lies over it',i.beside() and whole() and not n.body().intersects(card),(i.beside(),n.body(),card));[h.relay.drop(a) for a in list(h.relay.items)];h.place(i,'Top',.5,0);rest()
    song(pos=18,playing=False);w.sync();check('a short pause keeps it',n.wanted());Clock.at+=9;w.sync();check('a long pause puts it away',not n.wanted())
    song(title='No words',pos=5);studio.lyrics=lambda song:[];s.lyric_key=None;w.sync();check('a song without lyrics shows none',not n.wanted())
    studio.lyrics=lambda song:rows;s.lyric_key=None;song(pos=17);w.sync();film.run(.4,False);n.press('close');check('it can be closed, which is remembered',not o['lyricsNotch'] and not n.wanted())
before=len(sent);studio.lyrics=lambda song:(sent.append(1),rows)[1];song(title='Another',pos=1);w.sync();h.loop();check('closed, nothing is looked up for the next song',len(sent)==before)
o['lyricsNotch']=True;w.sync();check('open, the next song is looked up by itself',len(sent)==before+1)
# Songs that change faster than the site answers, and a length that comes late.
wait=[];ask=h.job
def slowly(k,fn):
    if k=='lyrics' and k not in h.queued:h.queued.add(k);wait.append(fn)
def answer():fn=wait.pop(0);h.receive('lyrics',fn(),None)
h.job=slowly;studio.lyrics=lambda song:[(0.,''),(1.,'Words of '+song['title'])];song(title='Song A',pos=2);w.sync();song(title='Song B',pos=2);w.sync();w.sync();check('one question at a time',len(wait)==1,len(wait))
answer();check('the words of the song before do not show',not s.lines,s.lines);w.sync();check('and the new song is asked for',len(wait)==1,len(wait))
if wait:answer()
check('so it gets its own words',s.lines and s.lines[1][1]=='Words of Song B',s.lines)
asked=[];studio.lyrics=lambda song:(asked.append(song['duration']),[] if not song['duration'] else [(0.,''),(1.,'Found')])[1];song(title='Song C',pos=2);h.track['duration']=0;w.sync();answer();h.track['duration']=215;w.sync()
if wait:answer()
check('a length that comes later is a new chance',asked==[0,215] and bool(s.lines),(asked,s.lines));w.sync();check('but only one',not wait and asked==[0,215],asked)
wait.clear();h.queued.discard('lyrics')
# The connection is gone for a moment.
asked=[];up=[False]
def site(song):
    asked.append(song['title'])
    if not up[0]:raise OSError('no connection')
    return rows
def now_(k,fn):
    if k!='lyrics':return
    try:v,ex=fn(),None
    except OSError as e:v,ex=None,e
    h.receive(k,v,ex)
def later(seconds):
    for _ in range(seconds):Clock.at+=1;song(title=s.song()['title'],pos=17);w.sync()
studio.lyrics=site;h.job=now_;song(title='Song D',pos=17);w.sync();check('without a connection there are no lyrics',len(asked)==1 and not s.lines and s.status=='Lyrics unavailable',(asked,s.status));later(12);check('and the site is not asked all the time',len(asked)==1,asked)
up[0]=True;later(12);check('after a while it asks once more, and the lines are there',len(asked)==2 and s.lines==rows and not s.status,(asked,s.status));later(300);check('then it is done',len(asked)==2,asked)
up[0]=False;asked.clear();song(title='Song E',pos=17);w.sync();later(600);check('the longer it takes the less it asks',4<=len(asked)<=8,len(asked));asked.clear();up[0]=True;i.showpanel('Lyrics');i.leaveAt=0;film.run(.3,False);check('opening the lyrics asks at once',len(asked)==1 and s.lines==rows,(asked,s.lines))
i.showpanel('');up[0]=False;asked.clear();song(title='Song F',pos=17);w.sync();i.showpanel('Lyrics');i.leaveAt=0;film.run(1.,False);check('but only once, however often it is painted',len(asked)==2,asked);i.showpanel('');film.run(.4,False)
h.pops.open('Home');c=h.pops.on['Home'];asked.clear();c.activate('Lyrics');w.sync();check('the same in a player that stands by itself',c.kind=='Lyrics' and len(asked)==1,(c.kind,asked));h.pops.close('Lyrics')
asked.clear();song(title='Song G',pos=17);w.sync();check('the next song does not wait for the one before',asked==['Song G'],asked);up[0]=True;studio.lyrics=lambda song:(asked.append(1),[])[1];song(title='Song H',pos=17);w.sync();n_=len(asked);later(400);check('a song without lyrics is asked for once',len(asked)==n_ and s.status=='Lyrics unavailable',(asked,s.status))
h.job=ask;studio.lyrics=lambda song:rows
h.change('lyrics',False);w.sync();check('lyrics off means off',not any(a.wanted() for a in w.on.values()) and not s.lines)
print(f'{len(bad)} failed' if bad else 'All lyrics checks passed',flush=True);finish(bool(bad))
