"""What the companion is doing right now, acted out with small pixel props.

The same props fit the pets and every hanging character: they are placed by a Face, which says where the ears,
eyes and mouth of a drawing are. An activity is a word such as 'music', two can run together ('focus music')."""
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QColor,QPainter,QImage
from motion import smooth,clamp,lerp
import math,time
INK='#382738'
def stamp(p,rows,tint,x,y,store,key=0):
    """Pixel rows as one picture, so turning or stretching them shows no seams. It is kept in store, per size.

    tint gives the colour of a letter, or nothing for a hole. Images, unlike pixmaps, may outlive the application."""
    m=p.combinedTransform();z=2*math.ceil(clamp(math.sqrt(abs(m.determinant()))-.05,1,10));w=max(map(len,rows),default=0);h=len(rows)
    if not w:return
    pm=store.get((key,z))
    if pm is None:
        if len(store)>24:store.clear()
        pm=QImage((w+2)*z,(h+2)*z,QImage.Format_ARGB32_Premultiplied);pm.fill(0);q=QPainter(pm)
        for j,row in enumerate(rows):
            for n,k in enumerate(row):
                c=tint(k)
                if c:q.fillRect((n+1)*z,(j+1)*z,z,z,QColor(c))
        q.end();store[key,z]=pm
    p.save();p.setRenderHint(QPainter.SmoothPixmapTransform);p.drawImage(QRectF(x-1,y-1,w+2,h+2),pm,QRectF(pm.rect()));p.restore()
signs={}
class Face:
    """Edges of a head in the pixels of its own drawing."""
    def __init__(self,l,r,top,eye,mx,my,base):self.l,self.r,self.top,self.eye,self.mx,self.my,self.base=l,r,top,eye,mx,my,base;self.w=r-l
PET=Face(2,18,3,8,10,11,13)
art=dict(
 note=['..xx.','..x.x','..x..','xxx..','xxx..'],pair=['.xxxx','.x..x','.x..x','xx.xx','xx.xx'],heart=['.x.x.','xxxxx','xxxxx','.xxx.','..x..'],
 bolt=['..xx','.xx.','xxxx','..xx','.xx.','.x..'],zed=['xxxx','..x.','.x..','xxxx'],tick=['....x','...xx','x.xx.','xxx..','.x...'],drop=['..x..','.xxx.','xxxxx','xxxxx','.xxx.'],
 bang=['xx','xx','xx','..','xx'],star=['..x..','.xxx.','xxxxx','.xxx.','..x..'],moon=['.xxx.','xx...','xx...','xx..x','.xxx.'],open=['..x','.x.','x..','.x.','..x'],shut=['x..','.x.','..x','.x.','x..'],flake=['x.x','.x.','x.x'])
def pace(now,on=5,every=15):
    """Clock of a resting companion: it acts for a few seconds, then holds still, so it costs next to nothing."""
    n=now//every;return n*on+min(now-n*every,on)
def lively(now,on=5,every=15):return now%every<on
def bob(kinds,t):
    """Small movement of the whole head: sideways, down, degrees."""
    x=y=a=0.
    for k in kinds:
        if k=='music':y+=.55*abs(math.sin(t*math.pi/.56))-.25;a+=4*math.sin(t*math.pi/1.12)
        elif k=='nap':y+=.35+.35*math.sin(t*1.7);a+=3
        elif k=='game':x+=.9*math.sin(t*2.6);a+=5*math.sin(t*2.6)
        elif k in ('alert','cheer'):y-=1.4*abs(math.sin(t*5.6))*(1 if (t%2.4)<1.12 else 0)
        elif k=='snow':x+=.28*math.sin(t*46) if t%3<.9 else 0
        elif k in ('focus','code','writing'):y+=.35;a+=1.5
        elif k=='calls':y+=.25*math.sin(t*3.1)
        elif k=='play':y-=.5*abs(math.sin(t*3.2))
        elif k=='eat':y+=.4*abs(math.sin(t*8))
    return x,y,a
def gaze(kinds,t):
    """Where the eyes go, -1 to 1, or nothing to follow the pointer."""
    if 'focus' in kinds or 'writing' in kinds:k=t%1.9/1.9;return -1+2.4*min(k/.85,1) if k<.85 else 1-2*(k-.85)/.15
    if 'play' in kinds:return math.sin(t*1.6)
    if 'tasks' in kinds or 'water' in kinds:return .9
    if 'game' in kinds:return .6*math.sin(t*5)
    return None
def closed(kinds,t):
    return 'nap' in kinds or 'happy' in kinds or 'cheer' in kinds or 'yawn' in kinds or 'music' in kinds and t%9<3.4 or t%6<.22
def glasses(kinds):return 'code' in kinds or 'design' in kinds or 'writing' in kinds
def mouthed(kinds):return any(k in kinds for k in ('music','calls','eat','yawn','cheer','worried','water','nap','battery'))
class Props:
    """Draws the props over a head. Painter units are the pixels of the head."""
    def __init__(self,p,f,t,toy='#ff8fab',side=1,flip=False):self.p=p;self.f=f;self.t=t;self.toy=toy;self.side=side;self.flip=flip
    def b(self,x,y,w,h,c,a=1.):
        q=QColor(c)
        if a<1:q.setAlphaF(clamp(a))
        self.p.fillRect(QRectF(x,y,w,h),q)
    def o(self,x,y,r,c,a=1.):
        q=QColor(c);q.setAlphaF(clamp(a));p=self.p;p.save();p.setRenderHint(QPainter.Antialiasing);p.setPen(Qt.NoPen);p.setBrush(q);p.drawEllipse(QPointF(x,y),r,r);p.restore()
    def g(self,k,x,y,c,z=.6,a=1.,turn=0.):
        """A floating sign, smooth at any place and size."""
        if a<=.01 or z<=.01:return
        # Upside down: signs still rise, and still read the right way up.
        if self.flip:y=2*self.f.eye-y;x+=self.side*2;turn+=180
        rows=art[k];p=self.p;p.save();p.setRenderHint(QPainter.Antialiasing);p.setOpacity(p.opacity()*clamp(a));p.translate(x,y);p.rotate(turn);p.scale(z,z);stamp(p,rows,lambda v:c if v!='.' else '',-len(rows[0])/2,-len(rows)/2,signs.setdefault((k,c),{}));p.restore()
    def float(self,n,long,go):
        """n signs on their way up, each with its own phase. go(k, index, opacity) draws one."""
        for j in range(n):
            k=(self.t/long+j/n)%1;turn=int(self.t/long+j/n);go(k,j+turn*n,smooth(k/.14)*(1-smooth((k-.68)/.32)))
    def draw(self,kinds):
        for k in kinds:
            fn=getattr(self,'do_'+k,None)
            if fn:fn()
    # Sound
    def cups(self,c,d):
        f=self.f;b=self.b;b(f.l+1,f.top,f.w-2,1,c);b(f.l,f.top+1,1,max(1,f.eye-f.top-2),c);b(f.r-1,f.top+1,1,max(1,f.eye-f.top-2),c)
        b(f.l-1,f.eye-2,2,5,c);b(f.l-1,f.eye-1,1,3,d);b(f.r-1,f.eye-2,2,5,c);b(f.r,f.eye-1,1,3,d)
    def do_music(self):
        f=self.f;self.cups('#8092fe','#5a69d8');z=1.1+.35*math.sin(self.t*9)
        # Whistling: a small round mouth, and the notes leave from it.
        self.o(f.mx,f.my+.1,z,INK);self.o(f.mx,f.my+.1,z*.45,'#7c3f52');s=self.side
        def note(k,j,a):self.g('pair' if j%2 else 'note',f.mx+s*(2.2+9*k+1.1*math.sin(k*9+j)),f.my-1-11.5*k,('#8ea0ff','#ff9db8','#5fdcb0','#ffd27a')[j%4],.62+.22*smooth(k*3),a,12*math.sin(k*8+j))
        self.float(2,2.3,note)
    def do_calls(self):
        f=self.f;b=self.b;self.cups('#4fc7a6','#2f9a7e');b(f.l,f.eye+3,1,f.my-f.eye-2,'#2f9a7e');b(f.l+1,f.my,max(1,f.mx-f.l-4),1,'#2f9a7e');b(f.mx-3,f.my-.5,1.5,2,'#20302c')
        say=math.sin(self.t*11)+math.sin(self.t*7.3);talk=(self.t%5)<3.2
        b(f.mx-1,f.my,2,1+(say>.2 and talk),INK)
        self.bubble('#ffffff',8,5)
        for j in range(3):v=f.top-2.1;self.o(f.r+1.4+j*2,(2*f.eye-v if self.flip else v)-(.8*max(0,math.sin(self.t*6-j*.9)) if not talk else 0),.62,'#4a5168')
    def bubble(self,c,w,h,z=1.):
        f=self.f;x,y=f.r-1.5,f.top-5;b=self.b;y=2*f.eye-y-h if self.flip else y;b(x+.8,y,w-1.6,h,c);b(x,y+.8,w,h-1.6,c);b(x+.6,y-1.1 if self.flip else y+h-.2,1.6,1.3,c)
    # Work
    def do_focus(self):
        """Reading, with a headband on."""
        f=self.f;b=self.b;t=self.t;b(f.l,f.top+1,f.w,1.4,'#ff6b5e');s=.5*math.sin(t*5);b(f.r-.4,f.top+1,1.4,1.4,'#d94f43');b(f.r+.6,f.top+1.9+s,2,.9,'#ff6b5e');b(f.r+.4,f.top+3-s*.6,1.6,.9,'#ff6b5e')
        x,y=f.mx,f.base-3.4;b(x-7,y+.8,14,3.6,'#3f7f74');b(x-6.4,y,6.2,3.8,'#fffaf0');b(x+.2,y,6.2,3.8,'#fffaf0');b(x-.4,y+.2,.8,3.6,'#d8cfbb')
        for j in range(3):b(x-5.6,y+.8+j*.95,4.4-(j==2)*1.6,.42,'#aab0c0');b(x+1.2,y+.8+j*.95,4.2-(j==1)*1.3,.42,'#aab0c0')
        k=(t%3.8)/.55
        if k<1:
            w=6.2*math.cos(math.pi*smooth(k));b(x if w>0 else x+w,y-.7*math.sin(math.pi*k),abs(w),3.8,'#f1e9d8')
    def do_code(self):
        f=self.f;b=self.b;t=self.t;x,y=f.mx,f.base-3.2
        b(f.l+2,f.my-1,f.w-4,2.4,'#85e6ca',.13+.07*math.sin(t*3.1));b(x-5.6,y,11.2,4,'#39415a');b(x-5.6,y,11.2,.6,'#5d6887');self.o(x,y+2,.8,'#85e6ca',.7+.3*math.sin(t*3.1))
        for j,s in enumerate((-1,1)):b(x+s*6.6-1,y+1.6-(.9 if math.sin(t*15+j*2.4)>.1 and t%4<3 else 0),2,2,'#fff5e2')
        self.float(2,2.6,lambda k,j,a:self.g('open' if j%2 else 'shut',x+(5+4*k)*(1 if j%2 else -1),y-1-8*k,'#85e6ca',.5,a))
    def do_writing(self):
        f=self.f;b=self.b;k=self.t%2.6/2.6;x,y=f.mx-6,f.base-2.6;b(x-.6,y,13,3.6,'#fffdf5');row=int(self.t/2.6)%2
        if row:b(x+.6,y+.8,9.5,.5,'#9aa3b8')
        n=9.5*min(1,k/.86);b(x+.6,y+.8+row*1.2,n,.5,'#9aa3b8');u=x+.6+n;v=y+.5+row*1.2-.5*abs(math.sin(self.t*13))
        for j,c in enumerate(('#382738','#f3c14b','#f3c14b','#f3c14b','#ff929d')):b(u+j*.75,v-j*.95,1.05,1.05,c)
    def do_design(self):
        f=self.f;b=self.b;t=self.t;b(f.l+2,f.top-1,f.w-4,1.6,'#d8455f');b(f.l+1,f.top-2.6,f.w-6,2,'#e8566f');b(f.mx-1,f.top-3.4,1,1,'#d8455f')
        c=('#ff6f91','#ffc94d','#4fd6b0','#6f9bff');n=int(t/1.3);k=t%1.3/1.3
        for j in range(3):
            a=1-(j+k)/3;s=n-j;self.o(f.r+1.6+1.7*math.sin(s*2.4),f.base-3-2.6*(s%3),1.5*min(1,(j+k)*4),c[s%4],a)
        x,y=f.r+.4+1.2*math.sin(t*4.8),f.base-2-1.2*abs(math.sin(t*4.8));b(x,y-1.2,1.3,1.5,c[n%4])
        for j in range(4):b(x+.3-j*.5,y+.3+j*.8,1,1,'#8a5a3c')
    def do_tasks(self):
        f=self.f;b=self.b;x,y=f.r-3.4,f.base-8;t=self.t%4.4;b(x-.5,y-.5,8,9,'#2a3040',.35);b(x,y,7,8.4,'#fffdf5');b(x+2,y-.8,3,1.4,'#7e8aa8')
        for j in range(3):
            v=y+1.6+j*2.2;b(x+.8,v,1.4,1.4,'#c8cede');b(x+2.8,v+.4,3.4-(j==1),.6,'#aab2c6');k=(t-.5-j*.95)/.3
            if k>0:self.g('tick',x+1.8,v+.3,'#2fb479',.5*(1+.7*math.sin(math.pi*clamp(k))),min(1,k*3)*(1-smooth((t-4)/.4)))
    def do_calendar(self):
        f=self.f;b=self.b;x,y=f.r-3.4,f.base-8;b(x,y,7.4,8,'#fffdf5');b(x,y,7.4,2,'#ef6461')
        for j in (1.4,5):b(x+j,y-.8,.9,1.6,'#7e8aa8')
        k=self.t%2.8/.6
        for j in range(6):b(x+1+j%3*2,y+3.1+j//3*2,1.3,1.2,'#ef6461' if j==int(self.t/2.8)%6 else '#c8cede')
        if k<1:b(x+3*k,y+2+9*k*k,7.4,5,'#f1e9d8',1-k)
    # Fun
    def do_video(self):
        f=self.f;b=self.b;t=self.t;e=f.eye-1;b(f.l+2,e,5,3,'#ff5d6c');b(f.r-7,e,5,3,'#48bdfb');b(f.l+1,e-.8,f.w-2,.9,'#f7f7fa');b(f.mx-1.2,e,2.4,.9,'#f7f7fa');b(f.l+2.6,e+.5,1,1,'#ffffff',.7);b(f.r-6.4,e+.5,1,1,'#ffffff',.7)
        x,y=f.mx,f.base-2.6
        for j in range(4):b(x-4+j*2,y,2,4,'#ef5a5a' if j%2==0 else '#fffaf0')
        for j,q in enumerate((-3,-1,1,2.8)):self.o(x+q,y-.2-.5*(j%2),1.25,'#ffeeb8')
        for j in range(2):
            k=(t/1.25+j*.5)%1
            if k<.8:k/=.8;self.o(lerp(x+(3 if j else -3),x,k),y-1-(y-1-f.my)*k-2.6*math.sin(math.pi*k),.95,'#ffe9a8')
    def do_game(self):
        f=self.f;b=self.b;t=self.t;x,y=f.mx,f.base-2.8;b(x-5,y,10,3.2,'#4a5272');b(x-6,y+1,2,3,'#4a5272');b(x+4,y+1,2,3,'#4a5272');b(x-3.8,y+1,2,.7,'#c9d0e6');b(x-3.15,y+.4,.7,2,'#c9d0e6');n=int(t*5)
        b(x+1.8,y+.5,1.1,1.1,'#ff7d8e' if n%3 else '#ffffff');b(x+3.2,y+1.4,1.1,1.1,'#5fdcb0' if (n+1)%4 else '#ffffff')
        self.float(1,1.7,lambda k,j,a:self.g('star',f.r+1.5,f.eye-9*k,'#ffd35c',.6,a,60*k))
    def do_play(self):
        f=self.f;s=math.sin(self.t*1.6);k=abs(math.cos(self.t*3.2));x,y=f.mx+s*(f.w/2+1),f.top-1.8-4.4*k;self.o(x,y,2,self.toy);self.o(x-.6,y-.6,.6,'#ffffff',.65)
    def do_eat(self):
        f=self.f;k=self.t%2.4/2.4;n=min(3,int(k*4));x,y=f.mx,f.my+.6
        self.b(f.mx-1,f.my,2,1+(math.sin(self.t*16)>0),INK)
        if n<3:self.o(x+3.6-.7*n,y+1.2,2.1-.55*n,self.toy);self.b(x+3.4-.7*n,y-1.6,.8,1.1,'#6fbf5a')
        for j in range(3):q=(k*4+j/3)%1;self.o(x+1+(j-1)*2.4*q,y+3*q*q,.45,self.toy,1-q)
    def do_happy(self):self.float(2,1.5,lambda k,j,a:self.g('heart',self.f.mx+(6.5 if j%2 else -6.5)+math.sin(k*7),self.f.top+2-9*k,'#ff7d9c',.6,a,10*math.sin(k*8)))
    def do_cheer(self):
        f=self.f;t=self.t;self.b(f.mx-1.5,f.my,3,1.2,INK);self.bubble('#37c084',7,6.4);self.g('tick',f.r+2.1-2*self.flip,f.top-1.9,'#ffffff',.78*(1+.35*math.sin(math.pi*clamp(t%2.4/.35))));c=('#ffd35c','#ff7d8e','#6f9bff','#5fdcb0')
        k=t%2.4/1.5
        if k<1:
            for j in range(8):q=-.4-j*.33;self.b(f.mx+math.cos(q)*15*k,f.top-1+math.sin(q)*11*k+12*k*k,1.1,1.1,c[j%4],1-smooth((k-.6)/.4))
    def do_alert(self):
        t=self.t%2.4;z=1+.4*math.exp(-5*t)*math.cos(15*t);self.bubble('#ffc46b',5.4,6.6);self.g('bang',self.f.r+1.3-2*self.flip,self.f.top-1.8,'#3a2a10',.9*z)
    # Body and weather
    def do_nap(self):
        f=self.f;self.float(3,3.6,lambda k,j,a:self.g('zed',f.r-1+6*k+.8*math.sin(k*7),f.top+2-9*k,'#a9b6e8',.42+.4*k,a));r=1.1+.95*math.sin(self.t*1.7)
        if r>.2:self.o(f.mx+1.8+r*.6,f.my+.2,r,'#bfe3ff',.55);self.o(f.mx+1.5+r*.4,f.my-.2,r*.25,'#ffffff',.8)
    def do_yawn(self):k=clamp(math.sin(self.t*1.4));self.o(self.f.mx,self.f.my+.4,.8+1.1*k,INK);self.o(self.f.mx,self.f.my+.9,.4+.5*k,'#d76875')
    def do_night(self):
        f=self.f;self.g('moon',f.r+2,f.top-.5+.4*math.sin(self.t),'#ffe39a',.85)
        for j,(x,y) in enumerate(((f.r-2,-2.6),(f.r+5,3),(f.l-1,-1))):self.g('flake',x,f.top+y,'#ffffff',.42,.35+.6*abs(math.sin(self.t*1.3+j*2)))
    def do_water(self):
        f=self.f;b=self.b;k=self.t%3.6/3.6;x,y=f.r-2.6,f.base-6.4;b(x,y,5,7,'#cfeaff',.42);h=5.8*(1-smooth(k/.8));b(x+.5,y+6.5-h,4,h,'#48aef5');b(x,y,.5,7,'#ffffff',.6)
        for j in range(5):b(x+1.5-j*(x+1.5-f.mx-1)/5,y+1-j*.1-(y+1-f.my)*j/5,1.1,1.1,'#ff8f7a')
        self.float(2,1.2,lambda q,j,a:self.o(x+1.4+(j%2)*1.8,y+6-5*q,.4,'#ffffff',a*(h>1)))
    def do_rest(self):
        f=self.f;b=self.b;x,y=f.mx-3,f.base-3;b(x,y,6,4.2,'#f0785a');b(x+6,y+.8,1.6,2.2,'#f0785a');b(x+6,y+1.4,.8,1,'#ffffff',.5);b(x+.5,y,5,.8,'#6b3f2a')
        self.float(2,2.4,lambda k,j,a:[self.o(f.mx-1+(j%2)*2.4+.8*math.sin(k*8+q*.5+j),y-1-6*k-q*.8,.62,'#ffffff',a*.4) for q in range(4)])
    def do_charge(self):
        f=self.f;b=self.b;t=self.t;b(f.r,f.eye,2.4,3.4,'#dfe4f2');b(f.r+2.4,f.eye+1.2,5,1,'#dfe4f2')
        for x in (f.l+1.8,f.r-1.8):self.o(x,f.eye+2.4,1.7+.4*math.sin(t*6),'#ffe36b',.55)
        k=t%2.2/2.2;b(f.mx-5,f.base-2,10,3,'#262b3a');b(f.mx+5,f.base-1.2,.8,1.4,'#262b3a')
        for j in range(4):b(f.mx-4.4+j*2.3,f.base-1.4,1.9,1.8,'#4fd68c',1 if k*5>j+1 else .2)
        for j,s in enumerate((-1,1)):self.g('bolt',f.mx+s*5.5,f.top-2.2,'#ffd35c',.62*(1+.2*math.sin(t*7+j*3)),.6+.4*math.sin(t*7+j*3))
    def do_battery(self):
        f=self.f;b=self.b;b(f.mx-5,f.base-2,10,3,'#262b3a');b(f.mx+5,f.base-1.2,.8,1.4,'#262b3a');b(f.mx-4.4,f.base-1.4,1.9,1.8,'#ff6b5e',.45+.55*abs(math.sin(self.t*3)));b(f.mx-1.5,f.my-.2,3,.8,INK);self.sweat()
    def sweat(self):k=self.t%1.9/1.9;self.g('drop',self.f.r-1.6,self.f.eye-4+6*k*k,'#6cc4ff',.5,smooth(k/.15)*(1-smooth((k-.8)/.2)))
    def do_worried(self):
        f=self.f;self.sweat();s=.35*math.sin(self.t*9)
        for j in range(4):self.b(f.mx-2+j,f.my+(s if j%2 else -s),1.05,.9,INK)
    def do_rain(self):
        f=self.f;b=self.b;y=f.top-3.2;c,d='#ffcf5c','#f2ad3c'
        for j in range(7):
            k=(self.t*1.25+j*.37)%1;x=f.l-3.4+j*(f.w+6.8)/6
            if j in (0,1,5,6):b(x,y+1+(f.base-y)*k,.6,1.9,'#7fc4f5',.85*(1-k*.5))
            else:b(x,y-3+2.6*k,.6,1.4,'#7fc4f5',.7)
        b(f.r+.4,y+1,.8,f.base-y-1,'#8a5a3c');b(f.mx-2,y-1.6,4,1,c);b(f.mx-6,y-.8,12,1.1,c);b(f.mx-9.5,y+.2,19,1.6,c)
        for j in range(5):b(f.mx-9.5+j*4.2,y+1.6,2.2,.8,d);b(f.mx-6+j*2.8,y-.4,.7,2.2,d)
    def do_snow(self):
        f=self.f;b=self.b;b(f.l+1.5,f.base-1.8,f.w-3,2.2,'#e5484d')
        for j in range(3):b(f.l+3+j*4.4,f.base-1.8,1.4,2.2,'#ffffff',.85)
        b(f.r-5,f.base+.2,2.6,2.4+.4*math.sin(self.t*4),'#e5484d')
        for j in range(5):k=(self.t*.36+j*.23)%1;self.g('flake',f.l-2+j*(f.w+4)/4+math.sin(self.t*1.6+j),f.top-4+(f.base-f.top+5)*k,'#ffffff',.45,1-k*.6)
    def do_sun(self):
        f=self.f;b=self.b;t=self.t;e=f.eye-1;b(f.l+1.6,e,5.6,3.2,'#20222e');b(f.r-7.2,e,5.6,3.2,'#20222e');b(f.l+1,e-.4,f.w-2,.9,'#20222e');k=t%3/.7
        if k<1:
            for x in (f.l+2+4*k,f.r-6.8+4*k):b(x,e+.3,.9,2.4,'#ffffff',.75*math.sin(math.pi*k))
        x,y=f.r+2.4,f.top-1.8;self.o(x,y,1.7,'#ffd35c')
        for j in range(8):q=j*math.pi/4+t*.7;self.o(x+2.9*math.cos(q),y+2.9*math.sin(q),.42,'#ffd35c')
    def do_files(self):
        f=self.f;b=self.b;x,y=f.mx-6,f.base-2;k=self.t%1.7/1.7
        if k<.75:q=(k/.75);b(f.mx-2.4+3*math.sin(q*5),f.top-6+(y-f.top+4)*q*q,4.4,5,'#ffffff');b(f.mx-1.4+3*math.sin(q*5),f.top-4.6+(y-f.top+4)*q*q,2.6,.6,'#aab2c6')
        z=.6*math.sin(math.pi*clamp((k-.72)/.2));b(x-z/2,y+z/2,12+z,3.2,'#6f7df0');b(x-z/2,y+z/2,5,-.9,'#6f7df0');b(x-z/2,y+z/2,12+z,.7,'#93a0ff')
    def do_clip(self):
        f=self.f;b=self.b;s=.7*math.sin(self.t*6)
        for j in range(5):b(f.mx-3.6+s*j/5,f.my+j,7.2,1.05,'#ffffff');(j%2 and b(f.mx-2.4+s*j/5,f.my+j+.2,4.6-(j==3),.5,'#aab2c6'))
        b(f.mx-1.2,f.my-.6,2.4,1.1,INK)
def sky(code,day=True):
    """Activity for a weather code of the forecast."""
    if code in range(51,68) or code in (80,81,82) or code>=95:return 'rain'
    if code in range(71,78) or code in (85,86):return 'snow'
    return ('sun' if day else 'night') if code<3 else ''
