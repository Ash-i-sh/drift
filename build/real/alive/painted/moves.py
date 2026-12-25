"""The moves. Each says for a moment t (0 to 1) where the joints are and what the face does; everything loose follows by
itself (rig.Swing). The body starts a movement, and what hangs on it answers later and runs past.

A character has its own moves in a file moves.py beside its description: it starts with "from moves import *", writes
functions like the ones below and names them in ROWS, ACTS and PROPS. See MANUAL.md."""
import importlib.util,math
from pathlib import Path
import numpy as np
from rig import turn,move,reach,limb,direction,rot,UNDER
import fx
from fx import sm as soft_step
TAU=2*math.pi
sin=lambda t,lag=0,h=1:math.sin(TAU*(t*h-lag))
cos=lambda t,lag=0,h=1:math.cos(TAU*(t*h-lag))
sm=lambda x:max(0.,min(1.,x))**2*(3-2*max(0.,min(1.,x)))
mix=lambda a,b,k:a+(b-a)*k
def curve(keys,t):
    """A looping value through (time, value) points with soft starts and stops."""
    t%=1;keys=sorted((a%1,v) for a,v in keys);ks=[(keys[-1][0]-1,keys[-1][1])]+keys+[(keys[0][0]+1,keys[0][1])]
    for (a,u),(b,v) in zip(ks,ks[1:]):
        if a<=t<=b:
            q=(t-a)/(b-a) if b>a else 1
            q=q*q*(3-2*q)
            return tuple(x+(y-x)*q for x,y in zip(u,v)) if isinstance(u,tuple) else u+(v-u)*q
def blink(n,*frames):
    """Eyelids by picture number: half, shut, half."""
    def f(t):
        k=int(t*n+1e-6)%n
        for a in frames:
            if k==a:return 1
            if k in ((a-1)%n,(a+1)%n):return .5
        return 0
    return f
def ease(q,how='soft'):
    """How a movement goes from 0 to 1: soft, out (starts fast), in (starts slow), back (runs past and comes home), spring, lin, hold."""
    q=max(0.,min(1.,q))
    if how=='out':return 1-(1-q)**3
    if how=='in':return q**2.6
    if how=='back':return 1+2.9*(q-1)**3+1.9*(q-1)**2
    if how=='spring':return 1-math.exp(-5.2*q)*math.cos(11.*q)*(1-q)
    if how=='lin':return q
    if how=='hold':return 0. if q<1 else 1.
    return q*q*(3-2*q)
def keys(row,t,loop=False):
    """A value through (time, value) or (time, value, how it gets there): numbers or tuples of numbers. Times 0 to 1."""
    if loop:t%=1;row=[(row[-1][0]-1,*row[-1][1:]),*row,(row[0][0]+1,*row[0][1:])]
    if t<=row[0][0]:return row[0][1]
    for a,b in zip(row,row[1:]):
        if t<=b[0]:
            q=ease((t-a[0])/max(1e-9,b[0]-a[0]),b[2] if len(b)>2 else 'soft');u,v=a[1],b[1];return tuple(x+(y-x)*q for x,y in zip(u,v)) if isinstance(u,tuple) else u+(v-u)*q
    return row[-1][1]
# How much later than the hips each part of the body comes to a new pose, as a part of the row.
LAG=dict(chest=.012,neck=.022,head=.032,yaw=.026,nod=.03,arm=(.014,.03,.046),arm2=(.018,.034,.05),legs=.012,knees=.028,breath=.02,twist=.012,spin=.02)
def acting(poses,t,loop=False,late=1.):
    """From pose to pose: [(time, {what: value, ...}, how), ...]. A pose names only what changes. The hips lead, chest, neck,
    head and hands follow a little later (LAG times `late`), so the body never moves as one board. Words change at the time itself."""
    names=dict.fromkeys(k for p in poses for k in p[1]);out={}
    for n in names:
        row=[(p[0],p[1][n],p[2] if len(p)>2 else 'soft') for p in poses if n in p[1]]
        if isinstance(row[0][1],(str,bool,type(None))):q=t%1 if loop else t;out[n]=next((v for a,v,_ in reversed(row) if a<=q+1e-9),row[-1][1] if loop else row[0][1]);continue
        lag=LAG.get(n,0.)
        if isinstance(row[0][1],tuple):
            d=lag if isinstance(lag,tuple) else (lag,)*len(row[0][1]);out[n]=tuple(keys([(a,v[i],h) for a,v,h in row],t-late*d[min(i,len(d)-1)],loop) for i in range(len(row[0][1])))
        else:out[n]=keys(row,t-late*(lag if not isinstance(lag,tuple) else lag[0]),loop)
    return out
def bump(t,a,b):
    """0, up to 1 between a and b, 0."""
    return math.sin(math.pi*(t-a)/(b-a)) if a<t<b else 0.
def shake(t,at,size=1.,beats=9.,fade=7.):
    """After a hit at `at`: a tremble that dies out."""
    return size*math.exp(-fade*(t-at))*math.sin(TAU*beats*(t-at)) if t>=at else 0.
# ---- hands, things and effects -------------------------------------------------------------------------------------
def thing(ex,z,prop,**k):
    """A picture of something. z: back, under:LAYER, over:LAYER or front. Held: hand='n' or 'f'. Worn: on='head', joint= or point=. Free: at=(x,y)."""
    ex.setdefault('things',[]).append((z,dict(prop=prop,**k)))
def effect(ex,z,what,**k):ex.setdefault('things',[]).append((z,what,k))
def pop(t,a=-1.,b=9.,quick=.07):
    """The size of something that appears at a and is gone at b: it comes with a small overshoot."""
    if t<a or t>=b:return 0.
    return max(0.,min(ease((t-a)/quick,'back') if a>=0 else 1.,1.-ease((t-b+quick*.8)/(quick*.8),'in') if t>b-quick*.8 else 1.))
def palm(J,s,k=.6):return J['wr.'+s]+(J['ha.'+s]-J['wr.'+s])*k
def arm(A,J,ex,s,angles,pick=None):
    """An arm by the directions of upper arm, forearm and hand: 0 down, 90 straight ahead, 180 up. pick: whose drawing of the arm."""
    q=A.p.J
    if pick and pick!=A.base and 'arm.'+s in A.cast.p[pick].layers:ex.setdefault('use',{})['arm.'+s]=pick;q=A.of(pick)
    limb(J,'arm',s,q,[A.fwd(a) for a in angles],J['sh.'+s])
def hand_to(A,J,s,to,hand=None,bend=None,stretch=1.08,k=.6):
    """The palm of hand s goes to a point; hand: which way the hand points (0 down, 90 ahead, 180 up). bend: where the
    elbow goes: 'down', 'up', 'back', 'ahead' (or 1, -1); left out, it stays on the side where it is."""
    w,h=J['wr.'+s],J['ha.'+s];l=np.hypot(*(h-w))
    if hand is None:d=(h-w)/max(l,1e-6)
    else:a=math.radians(A.fwd(hand));d=np.array([-math.sin(a),math.cos(a)])
    w=np.asarray(to,float)-d*l*k;u=w-J['sh.'+s]
    if isinstance(bend,str):bend={'down':np.sign(u[0]),'up':-np.sign(u[0]),'back':A.ahead*np.sign(u[1]),'ahead':-A.ahead*np.sign(u[1])}[bend] or 1
    reach(J,'arm',s,w,side_bend=bend,stretch=stretch);J['ha.'+s]=J['wr.'+s]+d*l
def in_both(A,J,ex,z,prop,at,angle=0.,hands=((-1.5,0),(1.5,0)),point=(None,None),bend=(None,None),**k):
    """One thing held by two hands: it is at a place with an angle, and the hands n and f go to their spots on it."""
    c,s_=math.cos(math.radians(angle)),math.sin(math.radians(angle))
    for s,(x,y),h,b in zip('nf',hands,point,bend):hand_to(A,J,s,(at[0]+c*x-s_*y,at[1]+s_*x+c*y),h,b)
    thing(ex,z,prop,at=tuple(at),angle=angle,**k)
def borrow_arm(A,J,ex,to,painting,frm):
    """Arm `to` is shown with the drawing of arm `frm` of a painting: a fist, say, that only the other hand has. Returns nothing; J stays."""
    K={k[:-1]+frm if k[-2:]=='.'+to else k:v for k,v in J.items() if k[-2:]!='.'+frm};ex.setdefault('use',{})['arm.'+to]=(painting,'arm.'+frm,K)
LOW=('root','hip.n','kn.n','an.n','to.n','hip.f','kn.f','an.f','to.f')
TOP=('waist','chest','neck','head','crown','sh.n','el.n','wr.n','ha.n','sh.f','el.f','wr.f','ha.f')
def around(J,at,deg,names):
    m=rot(deg);c=J[at].copy()
    for n in names:
        if n in J:J[n]=c+m@(J[n]-c)

# ---- on the rope: everything hangs from the far fist -------------------------------------------------------------
def lender(A,what,s):
    """The painting whose arm s is taken for a common move, by its role."""
    return A.lends('arm.'+s,what) or A.base
def near_arm(A,J,ex,up,fore,hand,pick=None):
    """The free arm by its directions: 0 down, 90 ahead, 180 up. The drawing is the one whose elbow is bent about as much."""
    bend=fore-up;s=A.free;arm(A,J,ex,s,(up,fore,hand),lender(A,pick or ('arm.low' if bend<20 else 'arm.half' if bend<76 else 'arm.up'),s))
def rope(A,lean=0.,rise=0.,side=0.,hip=0.,legs=(0.,0.),knees=(0.,0.),breath=0.,shrug=0.,neck=0.,head=0.,chest=0.,tuck=(0.,0.),**ex):
    h=A.holds;o=A.free;z=A.k;J=A.rest();wr,ha=J['wr.'+h].copy(),J['ha.'+h].copy();body=[k for k in J if k not in ('wr.'+h,'ha.'+h)]
    around(J,'ha.'+h,lean,body);move(J,body,side*z,-rise*z+A.p.d.get('drop',0.))
    around(J,'waist',hip,LOW);turn(J,'chest',chest);move(J,('sh.'+o,'el.'+o,'wr.'+o,'ha.'+o,'sh.'+h),0,(-.28*breath-shrug)*z);move(J,('neck','head','crown'),0,-.22*breath*z)
    turn(J,'neck',neck);turn(J,'head',head)
    for s,a,k,u in zip('nf',legs,knees,tuck):turn(J,'hip.'+s,a-A.knee*u);turn(J,'kn.'+s,k+A.knee*1.7*u)   # tuck draws a knee up, whichever way the legs look
    if 'skirt' in A.p.d and 'push' not in ex:   # a leg that swings out takes the skirt along instead of coming out beside it
        R0=A.p.J;m=rot(lean+hip);ex['push']=[]
        for s in 'nf':
            if 'kn.'+s in R0:d=(J['kn.'+s]-J['hip.'+s]-m@(R0['kn.'+s]-R0['hip.'+s]))[0];ex['push'].append((R0['kn.'+s][0]+(3.*z if d>0 else -3.*z),(1.05*d,-.22*abs(d)),4.*z))
    J['wr.'+h],J['ha.'+h]=wr,ha;reach(J,'arm',h,wr,stretch=1.3);ex['breath']=breath;return J,ex
def hang_values(t):
    """Four and a half seconds on the rope: slow sway, two breaths, a look to each side, one swing of a leg that rocks the rest."""
    look=curve([(.05,-1),(.30,-.8),(.46,1),(.80,.85)],t);g=curve([(.0,-1),(.25,-.8),(.41,1),(.75,.85)],t);kick=bump(t,.56,.72)-.45*bump(t,.70,.84);set_=bump(t,.84,.95)
    return dict(lean=3.6*sin(t,.08)+1.6*kick,side=.35*sin(t,.02),rise=.16*sin(t,.05,2)-.35*set_,hip=5.*sin(t,.20)-3*kick,legs=(7.*sin(t,.29)+17*kick,7.5*sin(t,.34)-6*kick),knees=(4*sin(t,.40)+2.5*sin(t,.1,2)-10*bump(t,.60,.80),5*sin(t,.44)+2.5*sin(t,.4,2)+5*kick),
        breath=1.15*sin(t,.05,2),neck=-1.6*sin(t,.12)+1.6*look,head=-2.2*sin(t,.16)+3.4*look+1.2*sin(t,.12,2)-1.5*kick,yaw=.8*look,nod=.25*sin(t,.2,2)-.15*abs(look)-.3*set_,chest=-1.8*sin(t,.12)+1.2*kick,twist=.45*look,spin=.55*sin(t,.24),shrug=.18*set_,
        gaze=(1.9*g,.5*sin(t,.3)-.4*set_))
def hang(A,t):
    v=hang_values(t);J,ex=rope(A,**v,lids=blink(48,18,43)(t),mouth='hang');near_arm(A,J,ex,29+5.4*sin(t,.24),33+7.5*sin(t,.32),27+12*sin(t,.38));return J,ex
def sway(A,t):
    """Not a loop. 0: the rope runs away to the side he faces and everything loose is left behind."""
    s=1-2*t;k=abs(s);J,ex=rope(A,lean=-11*s,hip=-16*s,legs=(-18*s-2*k,-20*s),knees=(-11*s+5*k,-14*s+6*k),chest=4*s,neck=3*s,head=6*s,yaw=-.7*s,twist=-.5*s,spin=-.7*s,gaze=(-1.8*s,.2),wind=-30*s,mouth='wave' if k>.6 else 'give' if k>.3 else 'hang',rise=-.15*k)
    near_arm(A,J,ex,29-40*s,33-(50 if s>0 else 34)*s,28-52*s);return J,ex
CYCLE=12.258
def climb(A,t):
    """Hand over hand with both arms: one pulls the body up while the other slides on along the rope, then the lower one holds
    and the upper one reaches up. A closed hand goes down the body exactly as fast as the body goes up the rope. The upper
    hand keeps to the head, the lower one to the chest, so they never cross. The painting is the role "climb": best one that
    looks at the rope. "climb" in the description: top and low (where the hands begin, units from the grip), hand (whose fist)."""
    o=A.p.d.get('climb',{});z=A.k;h,s=A.holds,A.free;half=CYCLE/2;q=t%1;top=o.get('top',-2.6*z);low=o.get('low',13.*z);rest=A.rest();grip=rest['ha.'+h].copy();side=np.sign(rest['chest'][0]-grip[0]) or 1
    if q<.5:k=q/.5;a=top+half*k;b=low+half*(1-ease(k));oa,ob=0.,math.sin(math.pi*k)
    else:k=(q-.5)/.5;a=top+half*(1-ease(k));b=low+half*k;oa,ob=math.sin(math.pi*k),0.
    w=sin(t,-.02);l=sin(t,.08);v=sin(t,.18);up=cos(t,.02)
    J,ex=rope(A,lean=0,side=side*(.5+.55*w),rise=.55*cos(t,.02,2),hip=side*(4.+7*l),legs=(side*(-10+17*v),side*(-8-17*v)),knees=(side*(16-15*sin(t,.26)),side*(16+15*sin(t,.26))),chest=side*(-3-4.5*w),neck=side*(2+3.*w),head=side*(5+5*sin(t,.04)),yaw=-.35*side+.3*w,nod=-.55+.25*l,twist=.9*w,spin=-.9*l,shrug=.3*w,gaze=(-.6*side,-1.5),mouth='hang',breath=.5*cos(t,.1,2),flare=.4*cos(t,.12,2))
    R0=A.p.J;off=R0['wr.'+h]-R0['ha.'+h];ha=grip+np.array([side*.9*z*oa,a]);J['ha.'+h]=ha;J['wr.'+h]=ha+off;reach(J,'arm',h,J['wr.'+h],stretch=1.16)
    n=A.role(o['hand']) if 'hand' in o else A.base;f=o.get('fist',h);q_=A.of(n);l1,l2=(np.hypot(*(q_[u+f]-q_[v_+f])) for u,v_ in (('el.','sh.'),('wr.','el.')));up_=np.array([0,-np.hypot(*(q_['ha.'+f]-q_['wr.'+f]))])
    tip=grip+np.array([side*1.1*z*ob,b]);d=rot(side*(-24+10*w))@up_;J['wr.'+s]=tip-d;J['ha.'+s]=tip;J['el.'+s]=J['sh.'+s]+np.array([side*.5,l1]);W=J['wr.'+s];J['wr.'+s]=J['el.'+s]+np.array([-side*.5,-l2]);reach(J,'arm',s,W,side_bend=side*o.get('elbow',-1),stretch=1.2)
    borrow_arm(A,J,ex,s,n,f);ex['last']=[(*ex['use']['arm.'+s][:3],'low')];return J,ex
def aim(A,t):
    """Not a loop: the free arm points from 10 to 110 degrees, the body leans against it."""
    a=10+100*t;k=t;J,ex=rope(A,lean=1.5-4.5*k,chest=2-7*k,neck=A.chin*(2-3*k),head=A.chin*(4-9*k),yaw=-.45*sm(k*1.6),nod=.35*(1-k)-.35*k,gaze=(-1.8,1.1-1.9*k),twist=-.7*k,hip=2*k,legs=(3*k,5*k),knees=(3,5*k),mouth='hang' if a<38 else 'give')
    bend=mix(4,8,sm(a/38)) if a<38 else mix(36,14,sm((a-38)/72));near_arm(A,J,ex,a-bend*.62,a+bend*.38,a+(0 if a<38 else 6),'arm.low' if a<38 else 'arm.half');return J,ex
def greeting(A,t):
    """Sinks and looks, throws the arm up with the whole body, three big waves out of the elbow, comes down past the rest and settles."""
    up=acting([(0,dict(arm=(29.,33.,27.),lift=0.,dip=0.)),(.09,dict(arm=(12.,16.,0.),lift=-.6,dip=1.),'out'),(.22,dict(arm=(84.,140.,146.),lift=1.,dip=-.3),'back'),(.76,dict(arm=(80.,138.,142.),lift=.85,dip=0.)),(.89,dict(arm=(22.,20.,2.),lift=-.15,dip=.4),'in'),(1.,dict(arm=(29.,33.,27.),lift=0.,dip=0.))],t)
    wave=sm((t-.18)/.08)*(1-sm((t-.72)/.08));T=.185;w=sin(t-.2,0,1/T);late=sin(t-.235,0,1/T);k=up['lift'];d=up['dip'];v=hang_values(0);u,f,h=up['arm']
    J,ex=rope(A,**{**v,'lean':v['lean']+4.5*d-4.5*k+1.6*w*wave,'rise':v['rise']+.75*max(k,0)-.6*max(d,0),'chest':v['chest']-6*k,'neck':v['neck']-1.*k,'head':v['head']-A.chin*4*k+A.chin*5*max(d,0)+3.4*wave*late,'yaw':mix(v['yaw'],-.7,sm(k)),'nod':.35*max(d,0)-.3*k,'gaze':(-1.9,-.4*k),'legs':(v['legs'][0]*(1-abs(k))+5*k-6*wave*w,v['legs'][1]*(1-abs(k))+6*k-7*wave*late),'knees':(v['knees'][0]+8*wave*late,v['knees'][1]+9*wave*w),'tuck':(14*max(d,0),9*max(d,0)),'hip':v['hip']+4*k-3.4*wave*w,'breath':k,'shrug':.2*k},mouth='wave' if k>.4 else 'give' if k>.1 else 'hang',lids=blink(24,3)(t))
    near_arm(A,J,ex,u+4*wave*w,f+24*wave*w,h+24*wave*w+22*wave*late);return J,ex
def cheer(A,t):
    """Two bounces: knees drawn up, then everything thrown open and the fist up."""
    q=(2*t)%1;s=1 if t<.5 else -1;gather=keys([(0,0.),(.34,1.),(.52,0.,'out'),(1,0.)],q);burst=keys([(0,.35),(.34,0.),(.56,1.,'back'),(.74,.85),(1,.35)],q);late=keys([(0,.45),(.40,0.),(.66,1.,'back'),(1,.45)],q)
    J,ex=rope(A,lean=2.5*s*burst-1.5*gather,rise=1.7*burst-.9*gather-.2,chest=5*gather-6*burst+2*s*burst,neck=-A.chin*3*burst,head=A.chin*(9*gather-8*late)+3*s*burst,hip=5*s*late,legs=(-16*late*s,15*late*s),tuck=(26*gather+10*burst*(s>0),30*gather+10*burst*(s<0)),breath=burst,shrug=.3*burst-.2*gather,yaw=-.4+.6*s*late,nod=.5*gather-.6*late,twist=-.6*s*burst,gaze=(-1.,.6*gather-1.3*burst),mouth='wave' if burst>.4 else 'give',flare=.9*burst-.3*gather,lids=1 if gather>.8 else .5 if gather>.45 else 0)
    n=lender(A,'arm.cheer',A.free);arm(A,J,ex,A.free,(mix(106,136,burst)-66*gather,mix(118,158,late)-20*gather,mix(108,164,late)),n);return J,ex
def music(A,t):
    """Four beats: hips out to one side and the other, a leg kicked out on each, and the free hand snaps above the head on two and four."""
    beat=abs(math.sin(TAU*2*t));dip=1-beat;s=sin(t,.02,1);side=math.tanh(2.2*sin(t,.03))/.98;l=math.tanh(2.2*sin(t,.08))/.98;ll=math.tanh(2.*sin(t,.13));snap=.5+.5*math.tanh(3*sin(t,.10,2))
    J,ex=rope(A,lean=4.5*side,side=.5*side,rise=.95*beat-.5,hip=12*l,legs=(-13*ll+12*max(0,-l)*beat,-13*ll-12*max(0,l)*beat),knees=(8*sin(t,.2),8*sin(t,.24)),tuck=(16*dip,14*dip),chest=-8*side,neck=5*l,head=9*ll,nod=.8*dip-.35,yaw=.55*ll,breath=.6*beat,shrug=.22*dip,twist=.9*side,spin=-.9*l,flare=.55*(beat-.4),gaze=(1.2*ll,.3),mouth='wave' if beat>.6 else 'give')
    ex['lids']=1 if .30<=t%.5<.46 else .5 if .26<=t%.5<.30 else 0
    near_arm(A,J,ex,mix(58,96,snap)+8*side,mix(122,166,snap)+10*l,mix(96,186,snap)+16*ll);return J,ex
def tucked(A,J,ex,wrist,hand):
    """The bent arm in front of the chest, its wrist at a place seen from the chest."""
    s=A.free;n=lender(A,'arm.tuck',s);q=A.of(n);ex.setdefault('use',{})['arm.'+s]=n;ex['front']='arm.'+s
    for a,b in (('el.'+s,'sh.'+s),('wr.'+s,'el.'+s)):J[a]=J[b]+(q[a]-q[b])
    x,y=wrist;reach(J,'arm',s,J['chest']+np.array([x*(1 if A.left else -1),y])*A.k,side_bend=None);l=np.hypot(*(q['ha.'+s]-q['wr.'+s]));a=A.fwd(-hand);J['ha.'+s]=J['wr.'+s]+l*np.array([math.sin(math.radians(a)),math.cos(math.radians(a))])
def work(A,t):
    """Writes on a pad before the chest: two quick lines, a look up with the pencil in the air, an idea, a full stop that is felt down to the feet."""
    up=keys([(0,0.),(.36,0.),(.46,1.,'back'),(.62,1.),(.70,0.,'in'),(1,0.)],t);line=keys([(0,-1.),(.16,1.),(.20,-1.),(.36,1.),(.66,-1.),(.90,1.),(1,-1.)],t);j=sin(t,0,11)*(1-up);dot=shake(t,.90,1.,6,16) if t>.9 else 0.;s=sin(t,.1)
    J,ex=rope(A,lean=2.2*s-2*up,rise=.5*up-.5*bump(t,.86,.96),hip=3.5*sin(t,.22)+3*up,legs=(5*sin(t,.3)-6*up,6*sin(t,.35)+6*up),knees=(6*sin(t,.4),6*sin(t,.46)),tuck=(20-14*up,14-10*up),chest=2.5+1.*s-4*up,neck=A.chin*(6-9*up),head=A.chin*(8-17*up+1.4*j)+3*dot,nod=1.*(1-up)-.75*up,yaw=-.4+.22*line*(1-up)-.35*up,breath=sin(t,.05,2),gaze=(-1.3+1.*line*(1-up),1.9*(1-up)-1.8*up),lids=blink(36,14,24)(t),mouth='wave' if .48<t<.64 else 'listen',shrug=-.05+.2*up)
    c=J['chest'];x=1 if A.left else -1;z=A.k;pad=c+np.array([-3.4*x*z,4.2*z]);tip=pad+np.array([x*(.2+1.5*line)*z,(-1.2+.9*(t%.5>.18)+.22*j)*z])*(1-up)+up*np.array([-1.2*x*z,-9.5*z])
    J['el.'+A.free]=J['sh.'+A.free]+np.array([.5*x,3.4*z]);hand_to(A,J,A.free,tip+np.array([.9*x*z,-1.7*z])*(1-up),mix(54,158,up)+7*j,None)
    thing(ex,'over:body',A.d.get('pad','pad'),at=tuple(pad),angle=x*(7+2*s-3*dot),size=1.);n=lender(A,'arm.half',A.free);ex.setdefault('use',{})['arm.'+A.free]=n;thing(ex,'under:arm.'+A.free,A.d.get('pen','pencil'),hand=A.free,angle=180+34*x,grip=.75);return J,ex
def eat(A,t):
    """Food in the hand: a sniff, a big bite with the whole head, chewing with full cheeks, a second bite, the rest goes in, and the hand
    fetches a new one from behind the back. "food" in the description names it; NAME-1 and NAME-2 are the same with one and two bites gone."""
    bites=(.17,.44,.66);near=max(keys([(0,0.),(b-.10,.35),(b-.035,-.12),(b,1.,'in'),(b+.05,1.),(b+.12,.25,'out'),(1,.0)],t) if t<b+.14 or b==bites[-1] else 0. for b in bites if t>=b-.13 or b==bites[0]);bit=sum(t>=b for b in bites);jerk=sum(shake(t,b+.005,1.,7,22) for b in bites)
    chew=(sin(t,.0,9) if any(b+.05<t<b+.24 for b in bites) else 0.);fetch=bump(t,.80,.97);happy=bump(t,.72,.86)
    J,ex=rope(A,lean=2.*sin(t,.1)+2*near,rise=.35*near+.5*happy-.25*fetch,hip=3*sin(t,.2)+3*happy,legs=(5*sin(t,.3)+7*happy,6*sin(t,.34)-7*happy),knees=(6*sin(t,.4),5*sin(t,.44)),tuck=(12*near+8*happy,8*near+10*happy),chest=3*near-4*happy,neck=A.chin*(4*near-2*happy),head=A.chin*(2+9*near-6*happy+1.6*chew)+4*jerk,nod=.55*near+.28*chew-.4*happy,yaw=-.35-.3*near+.5*fetch,breath=.7*sin(t,.1,2)+.5*happy,shrug=.2*happy,gaze=(-1.5+2.6*fetch,1.4-1.1*near-1.*happy),lids=1 if happy>.35 or .06>t-bites[0]-.02>0 else .5 if happy>.1 else 0,mouth='wave' if any(-.09<t-b<.0 for b in bites) else 'listen' if chew or happy else 'give')
    s=A.free;x=1 if A.left else -1;z=A.k;m=mouth_at(A,J,ex);n=lender(A,'arm.half',s);q=A.of(n);l=np.hypot(*(q['ha.'+s]-q['wr.'+s]));J['el.'+s]=J['sh.'+s]+(q['el.'+s]-q['sh.'+s]);J['wr.'+s]=J['el.'+s]+(q['wr.'+s]-q['el.'+s]);J['ha.'+s]=J['wr.'+s]+(q['ha.'+s]-q['wr.'+s]);ex.setdefault('use',{})['arm.'+s]=n
    rest=J['chest']+np.array([-4.6*x,1.6-.4*chew])*z;at=rest+(m+np.array([-2.0*x,1.5])*z-rest)*near;back=J['root']+np.array([3.2*x,0.])*z;at=at+(back-at)*fetch;hand_to(A,J,s,at,mix(118,150,near)-150*fetch,None,1.15)
    food=A.d.get('food','bun');stage=food if t>.90 or bit==0 else f'{food}-{min(bit,2)}';size=pop(t,.905,9.,.06) if t>.9 else 0. if bit>=3 else 1.
    if size>0:thing(ex,'under:arm.'+s,stage,hand=s,level=True,off=(-1.1*x*z,-1.3*z),angle=x*(-14*near+6*sin(t,.1)),size=size)
    for b in bites:
        if b<t<b+.16:effect(ex,'front',fx.crumbs,at=(m[0]-.6*x*z,m[1]+.4*z),t=(t-b)/.16,seed=int(b*100),size=.34*z)
    return J,ex
def mouth_at(A,J,ex=None):
    """Where the mouth is now: between the painted corners ("mouth"), else in the lower middle of the round of the head."""
    d=A.p.d;b,c=J['head'],J['crown'];from rig import segmap
    q=A.p.unit(np.mean(np.array(d['mouth'],float),0)) if 'mouth' in d else A.p.unit([d['dome'][0]+A.ahead*.45*d['dome'][2],d['dome'][1]+.55*d['dome'][3]]) if 'dome' in d else A.p.J['head']
    M,v=segmap(A.p.J['head'],A.p.J['crown'],b,c);return M@(q+A.swing.bulge([q],['head'])[0]*np.array([(ex or {}).get('yaw',0),(ex or {}).get('nod',0)]))+v
def nap(A,t):
    """Asleep on the rope: long breaths, the head sinks deeper with each, once it nods off too far, starts up, and sinks again."""
    b=sin(t,.05,2);sink=keys([(0,.55),(.30,.8),(.52,1.),(.60,1.35,'in'),(.66,-.15,'out'),(.74,.05),(1,.55)],t);jolt=shake(t,.63,1.,8,14);peep=bump(t,.63,.80)
    J,ex=rope(A,lean=3.+1.6*sin(t,.2),rise=-.3+.42*b-.3*sink+.5*bump(t,.62,.74),hip=3+2*b,legs=(3+4*sin(t,.2),4+4.5*sin(t,.25)),knees=(4*sin(t,.3),4*sin(t,.33)),tuck=(6+6*peep,8+10*peep),chest=2+2.5*sink,neck=A.chin*(3+6*sink),head=A.chin*(4+13*sink-1.6*b)+3*jolt,nod=.35+.7*sink-.25*b,yaw=.1-.25*peep,breath=1.7*b,shrug=.14*b-.12+.3*peep,lids=0 if .70<t<.735 else .5 if .64<t<.775 else 1,mouth='listen',spin=.3*b)
    near_arm(A,J,ex,24+2.5*sin(t,.2)-14*peep,25+5*sin(t,.28)-2*peep,14+7*sin(t,.33)+20*peep,'arm.low');return J,ex
def worried(A,t):
    """Knees up, he shivers, looks quickly one way and long the other, and pulls himself smaller at every look."""
    look=curve([(.04,1.),(.28,.9),(.36,-1.),(.56,-.9),(.64,.5),(.72,.4),(.80,1.)],t);g=curve([(.0,1.),(.24,.9),(.32,-1.),(.52,-.9),(.60,.6),(.68,.5),(.76,1.)],t);k=int(round(t*32))%2*2-1;hug=.5+.5*sin(t,.1,2);start=bump(t,.30,.44)+bump(t,.60,.72)
    J,ex=rope(A,lean=2.5*sin(t,.1)-1.5*look,side=.13*k,rise=.4*hug+.6*start,hip=2.5*sin(t,.2)+2*look,chest=-1.5*look+2,neck=2.6*look,head=5.5*look+.6*k,yaw=1.05*look,nod=.2-.35*start,twist=.6*look,shrug=.25+.2*hug+.25*start,breath=.9*sin(t,.1,4),knees=(-7*hug+1.4*k,-6*hug-1.4*k),tuck=(10*start,9*start) if A.base.startswith(A.role('pull')) and A.role('pull')!=A.role('rope') else (34+6*hug+9*start,38+6*hug+9*start),gaze=(2.3*g,.2-.6*start),lids=0 if start>.2 else blink(32,8,27)(t),mouth='listen')
    if A.role('pull')==A.role('rope'):near_arm(A,J,ex,22+3*k,136+2*k,158+3*k)
    return J,ex
def drag(A,t):
    """Lifted off the ground by the pointer: he runs in the air, looks for the floor, and the free arm rows."""
    J,ex=rope(A,lean=4.5*sin(t,.0),rise=.6*sin(t,.1,2),hip=7*sin(t,.12),chest=-4*sin(t,.05),neck=3*sin(t,.15),head=5*sin(t,.2),yaw=.55*sin(t,.1),legs=(20*sin(t,.05),-20*sin(t,.05)),knees=(22*sin(t,.25),-22*sin(t,.25)),tuck=(14,14),breath=.7*sin(t,0,2),gaze=(1.*sin(t),1.8),lids=blink(16,11)(t),flare=.55*sin(t,.2,2),mouth='wave')
    if A.role('pull')==A.role('rope'):near_arm(A,J,ex,70+34*sin(t,.1),84+44*sin(t,.2),80+58*sin(t,.28))
    return J,ex

# ---- on the floor ------------------------------------------------------------------------------------------------
def stand(A,shift=0.,sink=0.,hip=0.,lean=0.,chest=0.,neck=0.,head=0.,breath=0.,shrug=0.,feet=(0.,0.),hold=(),knee=(None,None),down=0.,**ex):
    """Both soles stay; the weight goes from one to the other above them."""
    shift,sink,down,shrug=(v*A.k for v in (shift,sink,down,shrug));J=A.rest();move(J,list(J),0,down);ank={s:(J['an.'+s].copy(),J['to.'+s].copy()) for s in 'nf'};fixed={s:(J['wr.'+s].copy(),J['ha.'+s].copy()) for s in hold}
    all_=[k for k in J if k[:2] not in ('an','to')];move(J,all_,shift,sink);around(J,'root',lean,TOP);around(J,'waist',hip,('root','hip.n','hip.f','kn.n','kn.f'));turn(J,'chest',chest)
    move(J,('sh.n','el.n','wr.n','ha.n','sh.f','el.f','wr.f','ha.f'),0,-.3*breath*A.k-shrug);move(J,('neck','head','crown'),0,-.24*breath*A.k);turn(J,'neck',neck);turn(J,'head',head)
    for s,a,k in zip('nf',feet,knee):
        an,to=ank[s]
        if a:m=rot(a);an=to+m@(an-to)          # the heel comes up round the toes
        J['to.'+s]=to;reach(J,'leg',s,an,k,stretch=1.3)
    for s in hold:J['wr.'+s],w=fixed[s][0],J['wr.'+s];J['wr.'+s]=w;reach(J,'arm',s,fixed[s][0]);J['ha.'+s]=fixed[s][1]
    ex['breath']=breath;return J,ex
def arms(A,J,n=(0,0,0),f=(0,0,0)):
    """The arms where they are in the painting, turned by so much at shoulder, elbow and wrist against the ground."""
    R_=A.p.J
    for s,d in (('n',n),('f',f)):
        if 'sh.'+s in R_ and d is not None:limb(J,'arm',s,R_,(direction(R_,'sh.'+s,'el.'+s)+d[0],direction(R_,'el.'+s,'wr.'+s)+d[1],direction(R_,'wr.'+s,'ha.'+s)+d[2]))
def idle_values(t):
    """Four seconds: the weight goes over with a real drop of the hip, two breaths, a look to each side, once up on the toes to see farther."""
    w=curve([(.02,-1.),(.30,-.9),(.44,1.),(.84,.9)],t);l=curve([(.06,-1.),(.34,-.9),(.48,1.),(.88,.9)],t);b=sin(t,.05,2);tip=bump(t,.60,.80);dip=bump(t,.54,.63)+.8*bump(t,.79,.88)
    look=curve([(.0,0.),(.16,.1),(.26,1.),(.46,.9),(.58,-.9),(.80,-.75)],t);g=curve([(.0,0.),(.12,.1),(.21,1.),(.42,.9),(.53,-1.),(.76,-.7)],t)
    return dict(shift=.95*w,sink=.16-.14*b+.22*(1-abs(w))+.30*dip-1.0*tip,hip=4.6*w,lean=-1.5*w+.8*tip,chest=-2.8*l-1.5*tip,neck=1.*l,head=2.6*l+2.4*look+1.*sin(t,.12,2)-2*tip,breath=1.1*b+.4*tip,yaw=.75*look,nod=.24*sin(t,.15,2)-.15*look+.3*dip-.45*tip,twist=.45*look,spin=.6*w,gaze=(1.9*g,-.25*look-1.*tip),feet=(17*tip,7*max(0,-w)+17*tip),shrug=.15*tip),w,l,b,tip
def idle(A,t):
    v,w,l,b,tip=idle_values(t);J,ex=stand(A,**v,lids=blink(44,11,25)(t))
    late=curve([(.10,-1.),(.38,-.9),(.52,1.),(.92,.9)],t);arms(A,J,(4*l+1.5*b+7*tip,6*late+2.4*b+10*tip,6*sin(t,.2)+14*tip),(3.4*l-1.5*b-7*tip,5.4*late-2.4*b-10*tip,6*sin(t,.25)-14*tip));return J,ex
STRIDE=4.6*5.2   # so far the ground goes by in one round of the row: the app says so
def soles(P,s):
    """Heel and ball of a foot, in units: painted points ("sole"), else out of the joints."""
    if 'leg.'+s in P.d.get('sole',{}):return [P.unit(v) for v in P.d['sole']['leg.'+s]]
    an,to=P.J['an.'+s],P.J['to.'+s];l=max(.6,abs(to[0]-an[0]));x=1 if to[0]>=an[0] else -1;return [np.array([an[0]-x*.45*l,to[1]]),np.array([to[0]-x*.25*l,to[1]])]
def walk(A,t):
    """Two steps. A foot on the ground goes back exactly as fast as the ground does; the body falls onto it and rises over it.
    "walk" in the description: rounds (more, shorter steps in one row), floor (how long a foot stays down, .5 without a hop: left
    out, it follows from the length of the legs), lean, bob, arms, lift (each 1 as it is), hipx (the place of the hips)."""
    o={**A.d.get('walk',{}),**A.p.d.get('walk',{})};z=A.k;rounds=o.get('rounds',1);t=t*rounds%1;src={s:A.lends('leg.'+s,'walk.'+s) or A.base for s in 'nf'};long={}
    for s in 'nf':q=A.of(src[s]);long[s]=np.hypot(*(q['kn.'+s]-q['hip.'+s]))+np.hypot(*(q['an.'+s]-q['kn.'+s]))
    stride=STRIDE/rounds;half=min(stride/4,.86*min(long.values()));down=o.get('floor',2*half/stride);half=stride*down/2;fly=.5-down;c=cos(t,.25*down-.125);big=o.get('bob',1.)
    J=A.rest();ex={};bob=(.60*cos(t,.13,2)*big-(5.*fly*cos(t,down+.5,2) if fly>.01 else 0.))*z;body=[k for k in J if k[:2] not in ('an','to')];leaning=o.get('lean',1.);lift_=o.get('lift',1.)
    move(J,body,.35*z,bob+.38*z);around(J,'root',(3.2+1.2*cos(t,.1,2))*leaning,TOP);around(J,'waist',3.4*sin(t,.02),('root','hip.n','hip.f'));turn(J,'chest',-1.6*cos(t,.12,2)+1.8*c);turn(J,'neck',-1.4-1.6*cos(t,.18,2));turn(J,'head',-1.8-2.6*cos(t,.22,2))
    push=[];ground0=o.get('ground',A.d['foot']);far=o.get('far',.2*z)
    for s,p0 in (('n',0.),('f',.5)):
        P=A.cast.p[src[s]];q=P.J;heel,ball=soles(P,s);mid=(heel+ball)/2;base=A.p.J['root'][0]+.2*z;p=(t+p0)%1
        ground=ground0 if s=='n' else ground0-far;flat=lambda x:np.array([base+x-mid[0],ground-max(heel[1],ball[1])]);tip=ball+.34*(ball-heel)
        if p<down:
            u=p/down;x=half*(1-2*u);ang=0.;at=None;d=flat(x)
            if u<.18:ang=-24*(1-sm(u/.18));at=heel
            elif u>.54:ang=48*((u-.54)/.46)**1.5;at=ball
            pts={k:q[f'{k}.{s}']+d for k in ('an','to')}
            if at is not None:
                m=rot(ang);v=at+d
                for k in pts:pts[k]=v+m@(pts[k]-v)
                under=max(0.,(v+m@(tip+d-v))[1]-ground)
                for k in pts:pts[k]=pts[k]-np.array([0,under])   # rolls over the toe instead of going through the floor
        else:
            u=(p-down)/(1-down);x=mix(-half,half,u+.10*math.sin(TAU*u)*-1);ang=mix(48,-24,sm(u*1.05))+18*math.sin(math.pi*min(1,u*1.6))*(u<.625);lift=(2.1*lift_*math.sin(math.pi*u)**.9+3.4*fly*math.sin(math.pi*u))*z
            m=rot(ang);v=mix(ball,heel,sm(u));d=flat(x);up=np.array([0,-lift]);pts={k:v+d+up+m@(q[f'{k}.{s}']-v) for k in ('an','to')};under=max(0.,(v+d+up+m@(tip-v))[1]-ground);pts={k:w-np.array([0,under]) for k,w in pts.items()}
        hx=o.get('hipx');off=q['hip.'+s]-q['root'] if 'root' in q else A.p.J['hip.'+s]-A.p.J['root'];off=np.array([hx[0 if s=='n' else 1],off[1]]) if hx else off;J['hip.'+s]=J['root']+rot(3.4*sin(t,.02))@off;l1=np.hypot(*(q['kn.'+s]-q['hip.'+s]));l2=np.hypot(*(q['an.'+s]-q['kn.'+s]));J['kn.'+s]=J['hip.'+s]+np.array([.8*z,l1]);J['an.'+s]=J['kn.'+s]+np.array([-.4*z,l2]);J['to.'+s]=pts['to'];reach(J,'leg',s,pts['an'],side_bend=-1,stretch=1.6)
        push.append((J['hip.'+s][0]+(J['kn.'+s][0]-J['hip.'+s][0])*.6,((J['kn.'+s][0]-J['hip.'+s][0])*.42,-.10*abs(J['kn.'+s][0]-J['hip.'+s][0])),3.*z))
    m=o.get('arms',1.);R_=A.p.J
    for s,x,k in (('n',1,0.),('f',-1,.5)):
        if 'sh.'+s not in R_ or A.p.d.get('arms')=='painted':continue
        up=-(-(12 if s=='n' else -8)-40*c*x*m);e=cos(t+k,.06+.25*down-.125);w=cos(t+k,.11+.25*down-.125);limb(J,'arm',s,R_,(up,up-14-24*(1-e)*m,up-20-28*(1-w)*m))
    use={'leg.'+s:src[s] for s in 'nf' if src[s]!=A.base}
    ex.update(use=use,push=push,twist=-.8*c,spin=.9*c,breath=.4*sin(t,0,2),yaw=.35*c,nod=.2*cos(t,.2,2),gaze=(.9,0),lids=blink(24,19)(t),flare=.2*cos(t,.2,2));return J,ex
def offer(A,t):
    """The palm stays where it is; the body breathes behind it."""
    b=sin(t,.05);w=sin(t,.0)
    J,ex=stand(A,shift=.30*w,sink=.05-.14*b,hip=1.6*w,chest=-1.2*sin(t,.06)+.4,neck=.8*sin(t,.12),head=1.2+2.2*sin(t,.16),breath=1.1*b,yaw=.35+.25*sin(t,.1),nod=.15*sin(t,.2),spin=.3*w,twist=.2*w,hold=('f',),gaze=(1.,.5*sin(t,.1)),lids=blink(12,8)(t))
    arms(A,J,(2.5*sin(t,.14),4*sin(t,.2),4*sin(t,.26)),None);return J,ex
def punch(A,t):
    """The arm straight ahead, pressing."""
    p=.5-.5*cos(t,.0);J,ex=stand(A,shift=.45+.35*p,sink=.12+.12*p,lean=4+2.2*p,hip=-1.5,chest=1.5*p,neck=-3-1.4*p,head=-2-1.6*sin(t,.12),breath=.8*sin(t,.1),yaw=.7,nod=.1,twist=.4+.3*p,gaze=(1.5,.2),feet=(0,0),lids=blink(12,10)(t))
    limb(J,'arm','f',A.p.J,(-92-2*p,-90-3*p,-92+3*p));move(J,('el.f','wr.f','ha.f'),(.12+.3*p)*A.k,0);arms(A,J,(14+4*p,22+7*p,18+8*p),None);return J,ex
def reaching(A,t):
    """Mid dance on her toes: the raised arm floats, the skirt swings on."""
    w=sin(t);b=sin(t,.1)
    J,ex=stand(A,shift=.42*w,sink=.12*cos(t,.05,2)-.05,hip=3.2*sin(t,.04),lean=.9*w,chest=-2.4*sin(t,.08),neck=1.4*sin(t,.14),head=3*sin(t,.18),breath=.9*b,yaw=.4*sin(t,.15),nod=.18*b,spin=.8*w,twist=.4*sin(t,.05),gaze=(1.2*sin(t,.05),-.6),feet=(0,4*w),lids=blink(12,4)(t))
    arms(A,J,(5*sin(t,.12),8*sin(t,.2),11*sin(t,.27)),(4*sin(t,.1),6.5*sin(t,.18),12*sin(t,.26)));return J,ex
def wind(A,t):
    """The curtsy: down and up again, the hands carry the hem."""
    d=.5-.5*cos(t,.0);l=.5-.5*cos(t,.1)
    J,ex=stand(A,shift=-.12*d,sink=.85*d-.1,hip=1.*sin(t),lean=-.6*d,chest=1.4*l,neck=1.8*l,head=2.8*(.5-.5*cos(t,.16))-1,breath=.8*sin(t,.55),nod=.45*l-.15,yaw=.15*sin(t,.1),flare=.55*d-.1)
    arms(A,J,(-3+7*d,-3+8*l,-2+7*l),(3-7*d,3-8*l,2-7*l));return J,ex
def crouch(A,t):
    """Low in the knees: the skirt settles round her shoes."""
    b=sin(t,.05);w=sin(t,.0)
    J,ex=stand(A,shift=.22*w,sink=2.15-.22*b,hip=1.4*w,lean=5.5,chest=2.5-1.*b,neck=-3.5,head=-3.5+1.6*sin(t,.15),breath=1.15*b,shrug=.12,yaw=.55+.3*sin(t,.1),nod=-.2,flare=1.05-.12*b,twist=.4,gaze=(1.3,.2),lids=blink(12,7)(t))
    arms(A,J,(16+2*sin(t,.12),9+4*sin(t,.18),6+4*sin(t,.24)),(-10+2*sin(t,.15),-24+3*sin(t,.2),-20+4*sin(t,.25)));return J,ex
def sneak(A,t):
    """On her toes, one heel up and then the other."""
    w=cos(t);J,ex=stand(A,shift=.45*w,sink=.30+.22*cos(t,.0,2),down=.72,hip=3.2*w,lean=5,chest=3-1.6*cos(t,.08),neck=-3,head=-2.6+1.6*cos(t,.15),yaw=.7*sin(t,.05),nod=.1,breath=.5*sin(t,.1,2),shrug=.22,gaze=(1.8*sin(t),0),feet=(20+15*sm(.5-w),20+15*sm(.5+w)),flare=.15,lids=blink(8,6)(t))
    arms(A,J,(10+3*w,-14+5*w,-18+6*w),(-14-3*w,-34-5*w,-30-6*w));return J,ex
def jump(A,t):
    """A leap for joy: up from the toes, the skirt opens on the way down, and she gives in the knees when she lands."""
    p=(t+.36)%1;air=.68   # the row starts near the top
    if p<air:h=4*(p/air)*(1-p/air);y=-4.*h*A.k;land=0.
    else:h=0.;land=math.sin(math.pi*(p-air)/(1-air));y=1.3*land*A.k
    v=(1-2*p/air) if p<air else 0.
    J=A.rest();ex=dict(breath=.3+.5*h,flare=(-.9*v-.1*land) if p<air else .7*(1-land)+.9*land,yaw=.3*sin(t),nod=-.35*h+.5*land,gaze=(.6,-1.*h),lids=.5 if land>.7 else 0,spin=.5*sin(t,.1),twist=.4*sin(t));names=list(J);move(J,names,0,y);turn(J,'chest',-3.*h+4*land);turn(J,'neck',2.5*land-1.*h);turn(J,'head',5*land-5*h)
    kick=1-h
    turn(J,'kn.n',-20*kick+8);turn(J,'kn.f',14*kick-6);turn(J,'an.n',-10*kick)
    if p>=air:
        low=max(J['to.n'][1],J['to.f'][1]);rest=A.p.J['to.n'][1]
    d=A.p.J['to.n'][1]-J['to.n'][1]
    if p>=air:reach(J,'leg','n',J['an.n']+np.array([0,d]),stretch=1.2);J['to.n']=J['to.n']+np.array([0,d])
    arms(A,J,(8*h-14*land,14*h-26*land,18*h-24*land),(-8*h+14*land,-12*h+24*land,-18*h+24*land));return J,ex
def air(A,t):
    """Falling: arms and legs work, hair, ribbons and hem stand up behind her."""
    w=sin(t);J=A.rest();ex=dict(breath=.5,yaw=.4*sin(t,.1),nod=.3,gaze=(1.2*w,1.6),spin=.7*w,twist=.6*sin(t,.4),flare=1.3+.35*sin(t,.1,2),wind=dict(ribbon=62+16*sin(t,.0,2),earring=70+25*sin(t,.2,2),sash=-24+14*sin(t,.1,2),bun=8+3*sin(t,.3,2),skirt=3*w),lids=0);around(J,'root',3*sin(t,.05),TOP);turn(J,'chest',-2*sin(t,.12));turn(J,'neck',2*sin(t,.2));turn(J,'head',3.4*sin(t,.25))
    turn(J,'kn.n',15*sin(t,.15)-4);turn(J,'kn.f',-17*sin(t,.15)+4);turn(J,'an.n',8*sin(t,.28));turn(J,'an.f',-8*sin(t,.28))
    arms(A,J,(13*sin(t,.05),20*sin(t,.13),24*sin(t,.2)),(13*sin(t,.45),19*sin(t,.53),24*sin(t,.6)));return J,ex
def land(A,t):
    """Played once when she comes down: knees and skirt take the weight, she comes up a little too far and settles."""
    k=[(0,.35),(.18,1.),(.52,-.24),(.80,.08),(1.,0.)];d=next(u+(v-u)*sm((t-a)/(b-a)) for (a,u),(b,v) in zip(k,k[1:]) if a<=t<=b+1e-9);l=max(0.,min(1.,t*1.0));late=next(u+(v-u)*sm((l-a)/(b-a)) for (a,u),(b,v) in zip([(0,.1),(.34,1.),(.70,-.2),(1.,0.)],[(.34,1.),(.70,-.2),(1.,0.)]) if a<=l<=b+1e-9)
    J,ex=stand(A,sink=2.4*d+.1,lean=4.*d,chest=5.*d,neck=2.*late,head=8.*late,nod=.8*late,breath=.2-.5*d,shrug=-.12*d,flare=1.1*max(0,1-3.2*t)+.8*max(0.,d),gaze=(.4,.9*max(0.,d)),lids=.5 if .1<t<.4 else 0)
    arms(A,J,(16*(1-late)*max(0.,1-1.4*t)+9*d,30*(1-t)*max(0.,1-1.4*t)+8*late,34*(1-t)*max(0.,1-t)),(-16*(1-late)*max(0.,1-1.4*t)-9*d,-30*(1-t)*max(0.,1-1.4*t)-8*late,-34*(1-t)*max(0.,1-t)));return J,ex
def row(painting,move,pictures=24,speed=12,loop=1,rope=False,seconds=None):
    """One row. painting: a name or a role (rope, floor, pull, ...). loop: 1 round and round, 0 from one end to the other
    (sway, aim), 2 once, from a fall (land), 3 an action: starts and ends at rest. seconds: how long a round takes for hair and
    cloth when the app sets the pace (climb, walk)."""
    return (painting,move,pictures,speed,loop,bool(rope),*((seconds,) if seconds else ()))
ROPE_=dict(rope=True)
MOVES=dict(hang=row('rope',hang,48,11,**ROPE_),sway=row('rope',sway,13,0,0,True),climb=row('climb',climb,24,0,1,True,.62),aim=row('rope',aim,10,0,0,True),greeting=row('rope',greeting,24,15,**ROPE_),cheer=row('rope',cheer,24,18,**ROPE_),worried=row('pull',worried,32,15,**ROPE_),music=row('rope',music,32,16,**ROPE_),
 work=row('rope',work,36,12,**ROPE_),eat=row('rope',eat,40,12,**ROPE_),nap=row('rope',nap,30,7,**ROPE_),drag=row('pull',drag,16,16),air=row('cheer',air,14,18),idle=row('floor',idle,44,11),land=row('floor',land,12,20,2),walk=row('step',walk,24,0,1,False,.62),
 **{'pose-cheer':row('cheer',jump,16,15),'pose-offer':row('offer',offer,12,8),'pose-reach':row('act',reaching,12,8),'pose-punch':row('offer',punch,12,10),'pose-wind':row('react',wind,12,10),'pose-crouch':row('floor',crouch,12,8),'pose-sneak':row('step',sneak,8,8)})
SMALL={'hang':(36,10),'greeting':(20,14),'cheer':(20,16),'worried':(20,12),'music':(24,13),'work':(28,11),'eat':(32,11),'nap':(20,6),'drag':(12,13),'air':(12,16),'idle':(36,10),'pose-cheer':(14,14),'pose-offer':(8,7),'pose-reach':(8,7),'pose-punch':(8,8),'pose-wind':(8,8),'pose-crouch':(8,7)}
OWN={}
def own(path):
    """The file moves.py beside a description, or nothing: ROWS, ACTS, PROPS, CYCLE."""
    f=(Path(path).parent/'moves.py').resolve()
    if f==Path(__file__).resolve() or not f.is_file():return None
    if f not in OWN:spec=importlib.util.spec_from_file_location('moves_of_'+f.parent.name.replace('-','_'),f);m=importlib.util.module_from_spec(spec);OWN[f]=m;spec.loader.exec_module(m)
    return OWN[f]
def table(d,mine=None):
    """The rows of one character: the common ones, then "rows" of the description (false leaves one out, or {"from": painting,
    "like": row whose movement is taken, "pictures": n, "speed": pictures a second}), then ROWS of its moves.py (None leaves one out)."""
    out=dict(MOVES)
    if d.get('timed'):   # a pack that brings its timed scenes along has room for fewer pictures
        for k,(n,fps) in SMALL.items():v=out[k];out[k]=(v[0],v[1],n,fps,*v[4:])
    every={**out,**{k:v for k,v in getattr(mine,'ROWS',{}).items() if v}}
    for name,o in d.get('rows',{}).items():
        if o is False:out.pop(name,None);continue
        base,fn,n,fps,*rest=every[o.get('like',name)];out[name]=(o.get('from',base),fn,o.get('pictures',n),o.get('speed',fps),*rest)
    for name,v in getattr(mine,'ROWS',{}).items():
        if v:out[name]=v
        else:out.pop(name,None)
    if d.get('face')=='still':   # a face that must stay as it was painted: it moves with the head, nothing in it does
        def still(fn):
            def f(A,t):J,ex=fn(A,t);return J,{**{k:v for k,v in ex.items() if k not in ('lids','mouth','gaze')},'yaw':0.,'nod':0.}
            return f
        out={k:(v[0],still(v[1]),*v[2:]) for k,v in out.items()}
    return out
