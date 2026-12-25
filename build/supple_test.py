"""A character painted as whole pictures is alive between them: it trails, breathes and lands with weight, in one piece.

    toolchain/py/python.exe build/supple_test.py

The figure is a test card: a dot on the fist (red), the free hand (green), the soles (blue) and two on the head (white),
so what is measured is what is on the screen."""
import json,math,os,sys,time,traceback
sys.excepthook=lambda *a:(traceback.print_exception(*a),sys.stderr.flush(),os._exit(1))   # A mistake in here ends at once, whatever still runs.
os.environ.setdefault('QT_QPA_PLATFORM','offscreen');sys.path[:0]=['app','build']
from PySide6.QtCore import QPointF,QRectF,Qt
from PySide6.QtGui import QColor,QImage,QPainter
import film,random,supple
from film import Film,Clock,finish
from cast import Stage
from community_sprites import install
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,ascii(more)[:300] if not ok else '',flush=True);bad.append(text) if not ok else None
RED,GREEN,BLUE,WHITE='#ff0000','#00ff00','#0000ff','#ffffff'
def card(folder,n,lift=0,hand=(36,30)):
    """48 by 64: a grey figure from the fist at the top to the soles at the bottom. `lift` makes it stand lower."""
    im=QImage(48,64,QImage.Format_RGBA8888);im.fill(0);p=QPainter(im);p.setPen(Qt.NoPen);p.setBrush(QColor('#808080'))
    p.drawRect(QRectF(18,2+lift,6,20));p.drawRect(QRectF(14,14+lift,22,48-lift))
    for color,x,y in ((RED,18,2+lift),(GREEN,hand[0]-6,hand[1]),(BLUE,18,58),(BLUE,28,58),(WHITE,16,16+lift),(WHITE,30,16+lift)):p.fillRect(QRectF(x,y,5,4),QColor(color))
    p.end();im=im.copy(0,lift,48,64-lift);assert im.save(str(folder/f'shime{n}.png'))
def actor(h):
    folder=h.path.parent/'Card';folder.mkdir()
    for n in (1,2,3,4,9):card(folder,n)
    card(folder,5,14)
    (folder/'drift-actions.json').write_text(json.dumps(dict(version=1,anchors={str(n):dict(foot=[24,62-14*(n==5)],grip=[20.5,4],carry=[32.5,32-14*(n==5)]) for n in (1,2,3,4,5,9)},
        actions=[dict(id='bow',title='Bow',frames=[[1,700],[5,900],[1,900]])])),encoding='utf8')
    found=install(folder,h.packs.actors);h.packs.library_result('character-import',found,None);key,=found;return h.packs.cast[key]
def stage(f,look):
    s=Stage(f.h,f.i,look);s.setGeometry(0,0,1000,720);s.anchor=lambda:(500.,37.);s.left,s.right,s.floor=0,1000,700;s.gx,s.gy=s.anchor();s.join();s.next=float('inf');s.begin(iter([1000]));return s
def run(s,seconds,hz=60):
    for _ in range(round(seconds*hz)):Clock.at+=1/hz;s.advance(1/hz)
def shot(s):
    """Where the dots are on the screen, and the picture."""
    im=QImage(1000,720,QImage.Format_ARGB32_Premultiplied);im.fill(0);p=QPainter(im);p.setRenderHint(QPainter.SmoothPixmapTransform);s.hero.draw(p);p.end();dots={RED:[],GREEN:[],BLUE:[],WHITE:[]};b=s.hero
    r=int(24*b.u);raw=bytes(im.constBits());left,right=max(0,int(b.x)-r),min(1000,int(b.x)+r)
    for y in range(max(0,int(b.y)-r),min(720,int(b.y)+r)):
        row=raw[(y*1000+left)*4:(y*1000+right)*4]
        for x in range(0,len(row),4):
            B,G,R,A=row[x:x+4]
            if A<200 or 60<=R<=210:continue
            name=WHITE if min(R,G,B)>210 else RED if R>210 and max(G,B)<60 else GREEN if G>210 and max(R,B)<60 else BLUE if B>210 and max(R,G)<60 else None
            if name:dots[name].append((left+x//4+.5,y+.5))
    return {n:(sum(x for x,_ in v)/len(v),sum(y for _,y in v)/len(v),len(v)) for n,v in dots.items() if v},im
def local(b,at):
    q=b.picture_transform().inverted()[0].map(QPointF(at[0],at[1]));return q.x(),q.y()
f=Film(season='Off',music=False,updates='Off',claude=False);look=actor(f.h);s=stage(f,look);b=s.hero
s.len.to=260.;run(s,3);still,_=shot(s)
grip=b.art_point('grip');check('the fist is where the rope is',math.dist(b.picture_transform().map(QPointF(*grip)).toTuple(),(s.gx,s.gy))<.01)
# At rest.
seen=[]
for _ in range(8):run(s,.45);seen.append(local(b,shot(s)[0][BLUE]))
wide=lambda n:max(q[n] for q in seen)-min(q[n] for q in seen)
check('hanging still, he breathes and sways a little',.12<wide(1) and .25<wide(0)<2.5,(wide(0),wide(1)))
# In a swing: the fist holds, the feet follow later, the head keeps its shape.
rest=local(b,shot(s)[0][BLUE])[0];s.gvx=900.;most=0;hold=[];heads=[];way=[]
for _ in range(40):
    run(s,1/30);d,_=shot(s);red,blue=local(b,d[RED]),local(b,d[BLUE]);hold.append(math.dist(red,(grip[0],grip[1]+.3)));trail=blue[0]-rest
    if abs(s.gvx)>300:way.append(trail*b.face*s.gvx<0)
    most=max(most,abs(trail));heads.append(d[WHITE][2])
check('in a swing the fist stays on the rope',max(hold)<.75,max(hold));check('and the feet trail behind',1.5<most<6 and sum(way)>.7*len(way),(most,way))
check('the head keeps its size',max(heads)-min(heads)<=.16*max(heads),(min(heads),max(heads)))
# One piece: a row of the picture without a gap from the fist to the soles.
run(s,2);s.gvx=900.;run(s,.25);_,im=shot(s);rows=[any(im.pixelColor(x,y).alpha()>200 for x in range(1000)) for y in range(720)];first,last=rows.index(True),719-rows[::-1].index(True)
check('he stays in one piece',all(rows[first:last+1]));edge=[min(x for x in range(1000) if im.pixelColor(x,y).alpha()>120) for y in range(first+4,last-3)]
check('with no step in his outline below the shoulder',max(abs(a-c) for a,c in zip(edge[int(16*b.u*22/60):],edge[int(16*b.u*22/60)+1:]))<=3,max(abs(a-c) for a,c in zip(edge[40:],edge[41:])))
# The point a thing is held by goes with the painted hand.
run(s,1);s.gvx=-700.;off=[]
for _ in range(12):run(s,1/20);d,_=shot(s);q=b.hand();off.append(math.dist(q,d[GREEN][:2]))
check('what he holds stays in his hand',max(off)<1.2,max(off))
# On the floor.
b.mode='floor';b.x=500.;b.y=s.floor-b.foot*b.u;b.vx=b.vy=0.;b.tilt.snap(0);run(s,1.5);sole=[];top=[]
for _ in range(8):run(s,.45);d,_=shot(s);sole.append(d[BLUE][:2]);top.append(d[WHITE][:2])
spread=lambda row,n:max(q[n] for q in row)-min(q[n] for q in row)
check('standing, the soles do not move at all',spread(sole,0)<.7 and spread(sole,1)<.7,(spread(sole,0),spread(sole,1)));check('while the chest rises and falls',.5<spread(top,1)<3,spread(top,1))
# A pose that comes after a rest arrives with weight, and then it is quiet.
b.clip_frame='frame-01';run(s,1);b.clip_frame='frame-05';low=[]
for _ in range(24):run(s,1/30);low.append(shot(s)[0][WHITE][1])
end=sum(low[-3:])/3;check('a new pose starts nearer to the last one',low[0]<end-1.5,(low[0],end));check('and settles in half a second',max(low[15:])-min(low[15:])<1.6,low[15:])
b.clip_frame=None;run(s,1);b.clip_frame='frame-01';run(s,1);b.clip_frame='frame-05';run(s,1/60);d,im=shot(s)
bare=[y for y in range(first,last+1) if not any(im.pixelColor(x,y).alpha()>=250 for x in range(int(b.x)-40,int(b.x)+40))] if (first:=int(b.y)) and (last:=int(b.y)+20) else [];check('while one picture turns into the next he is never see-through',not bare,bare);b.clip_frame=None
b.running=True;b.vx=90.;ghosts=0
for _ in range(60):b.vx=90.;run(s,1/60);shot(s);ghosts+=bool(b.give.before)
b.running=False;b.vx=0.;check('walking, one step never shines through the next',not ghosts,ghosts)
# Pictures painted for the way from one pose to another come in place of the fade, and a long climb goes by the rope.
import cast,shutil
from pathlib import Path
source=next(d for d in f.h.packs.actors.iterdir() if (d/'parts/frame-05.png').exists());more=Path(f.h.path.parent)/'more';shutil.copytree(source,more);doc=json.loads((more/'parts/parts.json').read_text('utf8'))
for k in ('mid-1','mid-2',*(f'up-{n:02}' for n in range(16))):shutil.copy(more/'parts/frame-01.png',more/f'parts/{k}.png');doc['parts'][k]=dict(doc['parts']['frame-01'])
doc['between']={'frame-01>frame-05':['mid-1','mid-2'],'frame-05>nowhere':['mid-1'],'frame-05>frame-01':['gone']};doc.setdefault('motion',{})['climb']=[f'up-{n:02}' for n in range(16)]
(more/'parts/parts.json').write_text(json.dumps(doc),'utf8');way=cast.Character(more,False);check('ways to pictures that are not there are left out',way.parts.between=={('frame-01','frame-05'):('mid-1','mid-2')},way.parts.between)
z=stage(f,way);w=z.hero;z.len.to=200.;run(z,2);seen=[];real_=supple.bent;supple.bent=lambda b_,p,k,fresh=True:(seen.append(k),real_(b_,p,k,fresh))[1]
w.clip_frame='frame-01';run(z,.6);shot(z);w.clip_frame='frame-05';seen.clear()
for _ in range(12):run(z,1/60);shot(z)
order=[k for k,last in zip(seen,[None,*seen]) if k!=last];check('the way there is shown in order, one picture at a time',order==['mid-1','mid-2','frame-05'] and 3<=seen.count('mid-1')+seen.count('mid-2')<=6,seen)
w.clip_frame='frame-01';seen.clear();run(z,1/60);shot(z);check('where there is no way painted, one picture turns into the other as before',seen[:2]==['frame-05','frame-01'],seen);supple.bent=real_;w.clip_frame=None;run(z,1)
import kinds
z.len.to=70.;got=[];rope=[]
for _ in range(50):
    run(z,1/60)
    if (k:=kinds.sprite_frame(w)).startswith('up-'):got.append(int(k[-2:]));rope.append(z.len.v)
turns=sum((c-a+8)%16-8 for a,c in zip(got,got[1:]))/16;want=(rope[0]-rope[-1])/(way.parts.cycle*w.u*w.scale.v) if rope else 0;check('hand over hand goes as far as the rope does',len(got)>15 and abs(turns-want)<.15,(len(got),turns,want));check('and no quicker than hands can',abs(turns)/(len(got)/60)<2.7 if got else False,abs(turns)/max(1,len(got))*60)
# The same for a hero without timed scenes, with his picture sheets and with WebP pictures beside them.
storm=Path(f.h.path.parent)/'thor';shutil.copytree('characters/thor',storm);doc=json.loads((storm/'parts/parts.json').read_text('utf8'));row=doc['motion']['storm-drift'];doc['motion'].pop('rest',None);assert doc['sheets']   # without his long rest he hovers in the short row, picture by picture
for k in ('drift-a','drift-b'):QImage(str(storm/f'parts/{row[3]}.png')).save(str(storm/f'parts/{k}.webp'),'WEBP',90);doc['parts'][k]=dict(doc['parts'][row[3]])
doc['between']={f'{row[3]}>{row[4]}':['drift-a','drift-b']};(storm/'parts/parts.json').write_text(json.dumps(doc),'utf8');hero=cast.Character(storm,True)
check('a hero with picture sheets takes painted ways too',bool(hero.parts) and len(hero.parts.between)==1 and len(hero.parts.box)>200,hero.parts and (len(hero.parts.between),len(hero.parts.box)))
if hero.parts:
    first=next(iter(doc['sheets']));one=next(iter(doc['sheets'][first]));check('and all his pictures are there',not hero.parts.raw[one].isNull() and not hero.parts.raw['drift-a'].isNull() and one in hero.parts.raw and set(hero.parts.raw)==set(hero.parts.box))
    z=stage(f,hero);seen=[];real_=supple.bent;supple.bent=lambda b_,p,k,fresh=True:(seen.append(k),real_(b_,p,k,fresh))[1]
    for _ in range(140):run(z,1/60);shot(z)
    # His own small actions between the great ones: a hero who hovers does them in the air, and is himself again afterwards.
    toss=doc['motion'][next(k for k in doc['motion'] if k not in ('storm-drift','storm-blink') and len(doc['motion'][k])>5)];doc['motion']['act-toss']=toss;doc['pace']={'act-toss':12};doc['acts']={'act-toss':dict(title='Toss the hammer',times=2)};(storm/'parts/parts.json').write_text(json.dumps(doc),'utf8')
    mine=cast.Character(storm,True);check('a hero who hovers can have his own actions',list(mine.own)==['act-toss'],list(mine.own))
    if mine.own:
        y=stage(f,mine);run(y,2);check('he does one when asked',y.perform('act-toss'));got=[];mode=set()
        for _ in range(int(60*(2*len(toss)/12+1.5))):
            run(y,1/60);k=kinds.sprite_frame(y.hero);mode.add(y.hero.mode)
            if y.hero.sprite_action and y.hero.sprite_action[0]=='act-toss':got.append(k)
        turns=[k for k,last in zip(got,[None,*got]) if k!=last];check('picture by picture, as often as it says',turns==[*toss,*toss] and abs(len(got)/60-2*len(toss)/12)<.1,(turns[:8],len(got)/60,len(toss)))
        check('and hovers on',mode=={y.hero.mode} and not y.hero.sprite_action,(mode,y.hero.sprite_action))
    supple.bent=real_;at=seen.index('drift-a');check('they come where they belong',seen[at-1]==row[3] and 'drift-b' in seen[at:at+4] and row[4] in seen[at:at+8],seen[at-3:at+9])
random.seed(4);holes=0;z=stage(f,f.h.packs.cast['superman']);z.hero.mode='floor';key=z.hero.c.parts.motion['walk'][2];fig=z.hero   # a real one, drawn at its real size
for n in range(150):
    fig.give.t=random.random()*50;fig.give.lean.snap(random.uniform(-9,9));fig.give.of=None;paper=QImage(200,200,QImage.Format_ARGB32_Premultiplied);paper.fill(0);p=QPainter(paper);p.setRenderHint(QPainter.Antialiasing)
    u=random.choice((3.1,4.65));p.translate(100+random.random(),100+random.random());p.rotate(random.uniform(-9,9));p.scale(u,u);supple.bent(fig,p,key);p.end();raw=bytes(paper.constBits())[3::4]
    for i in range(201,200*199):
        if raw[i]<200 and raw[i-1]>=250 and raw[i+1]>=250 and raw[i-200]>=250 and raw[i+200]>=250:holes+=1
check('no pixel inside him is ever left out',not holes,holes)
# Speed, and the plain way for whoever is drawn from parts or as one living body.
paper=QImage(400,400,QImage.Format_ARGB32_Premultiplied);p=QPainter(paper);p.translate(200,200);p.scale(4.5,4.5);at=film.real[1]()
for _ in range(300):b.give.of=None;supple.draw(b,p,'frame-01')
cost=(film.real[1]()-at)/.3;p.end();check('it costs next to nothing',cost<.8,cost);print(f'     {cost:.2f} ms a picture')
t=stage(f,f.h.packs.cast['thanos']);run(t,2);b=t.hero;t.gvx=600.;feet=[]
for _ in range(20):
    run(t,1/20);key=b.give.key;box=b.c.parts.box[key];at=(box.center().x(),box.bottom());feet.append(math.dist(supple.moved(b,key,at),at))
check('who stands on a rock keeps his feet on it, however it flies',max(feet)<.06,max(feet))
check('and the point of the fist is exact on the rope',all(supple.moved(s.hero,'frame-04',s.hero.c.parts.point('frame-04','grip'))==s.hero.c.parts.point('frame-04','grip') for _ in (s.hero.__setattr__('mode','rope'),)))
t=stage(f,f.h.packs.cast['spider-man-stark']);run(t,2);b=t.hero;t.gvx=700.;ankle=[];crown=[]
for _ in range(20):
    run(t,1/20);key=b.give.key;P=b.c.parts;box=P.box[key];at=P.point(key,'ankle')
    if at:ankle.append(math.dist(supple.moved(b,key,at),at));crown.append(abs(supple.moved(b,key,(0,box.top()))[0]))
check('who hangs by an ankle is held there, and his head trails',b.stance=='invert' and len(ankle)>10 and max(ankle)<1e-9 and 1<max(crown)<5,(b.stance,len(ankle),max(ankle or [0]),max(crown or [0])))
t=stage(f,f.h.packs.cast['moko']);run(t,.5);check('a living body has its own ways',not supple.on(t.hero))
for x in (s,t):x.stop() if hasattr(x,'stop') else None
f.close()
print(f'{len(bad)} failed: {bad}' if bad else 'Painted characters move as one body',flush=True);finish(bool(bad))
