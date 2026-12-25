"""Lupe's own moves: she dances whatever she does. Built on the common moves of the tool."""
from moves import *
from clay import Clay
import moves as common
import pantry

# ---- her things --------------------------------------------------------------------------------------------------
def bread(n=0):
    """Pan de muerto: a round sweet loaf with a cross of dough on top, sugar all over."""
    c=Clay(8.4,7);c.ball(0,.85,3.3,1.95,(168,92,42),gloss=.03).ball(0,.25,3.15,2.05,(206,128,62),base=.4,up=.8,gloss=.05).grain((226,158,88),.5,.8,4,.05)
    for pts in ([(-2.8,.6),(-1.5,-.6),(0,-1.2)],[(2.8,.6),(1.5,-.6),(0,-1.2)],[(0,-1.2),(.15,.3),(.1,1.8)]):
        c.rod(pts,[.50,.36,.46],(224,152,82),base=1.0,gloss=.05)
        for x,y in pts[:1]:c.ball(x,y,.55,.5,(224,152,82),base=1.1,gloss=.05)
    c.ball(0,-1.3,.95,.85,(230,160,90),base=1.3,gloss=.06).grain((255,252,246),.95,.16,3,.10)
    for x,y,r in [(2.9,-.75,1.35),(1.15,-1.6,1.45)][:n]:
        for a in (85,135,185):c.cut(x+.55*r*math.cos(math.radians(a)),y+.55*r*math.sin(math.radians(a)),r*.62)
        c.cut(x,y,r)
    return c.done((0,1.1))
def maraca():
    """Held in the middle of its stick, the head up."""
    c=Clay(5.4,11);c.rod([(0,-.8),(0,4.3)],[.34,.42],(170,104,52),gloss=.5).ball(0,4.4,.52,.42,(150,86,40),gloss=.5).ball(0,-2.7,2.15,2.4,(238,96,44),gloss=.7);c.score([(-2.1,-2.3),(0,-1.85),(2.1,-2.3)],.36,.2,colour=(20,150,140)).score([(-1.95,-3.55),(0,-3.2),(1.95,-3.55)],.22,.2,colour=(252,214,92))
    for x in (-1.2,0,1.2):c.ball(x,-2.72+.12*(1-abs(x)),.28,.28,(255,236,170),base=2.3,up=.3)
    c.ball(0,-.55,.62,.36,(208,36,96),base=.5,gloss=.6);return c.done((0,1.9))
def sheet(n):
    """The sheet she paints on: a marigold that grows, in four steps."""
    def make():
        c=Clay(7.4,8);c.slab([(-3.1,-3.1),(3.1,-3.1),(3.1,3.2),(-3.1,3.2)],(128,78,44),.5,.3,gloss=.3).slab([(-2.7,-2.7),(2.7,-2.7),(2.7,2.8),(-2.7,2.8)],(255,248,230),.7,.12)
        if n>0:c.score([(.05,.2),(.1,1.2),(-.05,2.4)],.17,0,colour=(38,140,96)).slab([(0,1.7),(1.1,.95),(1.3,1.6)],(46,156,104),.8,.1)
        for k,(r,m,col) in enumerate(((1.62,11,(240,110,16)),(1.1,8,(252,146,24)),(.55,5,(255,186,60)))):
            if n>k:
                for i in range(m):a=TAU*i/m+k*.3;c.ball(r*.72*math.cos(a),-.75+r*.72*math.sin(a),r*.40,r*.40,col,base=.8+.12*k,up=.35,gloss=.15)
        if n>2:c.ball(0,-.75,.3,.3,(214,84,12),base=1.3)
        return c.done((0,-3.0))
    return make
PROPS={'brush-orange':lambda:pantry.brush((40,150,140),(250,140,24)),'bread':bread,'bread-1':lambda:bread(1),'bread-2':lambda:bread(2),'maraca':maraca,**{f'sheet-{i}':sheet(i) for i in range(4)}}

# ---- on the rope -------------------------------------------------------------------------------------------------
def hair_petals(ex,J,A,t,a,seed,n=9,reach_=8.):
    """A few petals shaken out of the flowers in her hair."""
    f=J['crown']*.55+J['head']*.45+np.array([-A.ahead*3.4,.4]);effect(ex,'back',fx.petals,at=(f[0],f[1]),t=t,seed=seed,n=n,aim=-90,spread=100,reach=reach_,fall=9.,once=True,life=.62,size=.8,start=.05) if t>a else None
def hang(A,t):
    """She hums: hips on every beat, and the skirt goes round after them."""
    v=common.hang_values(t);v['hip']+=5.5*sin(t,.05,4);v['spin']+=.45*sin(t,.09,4);v['legs']=(v['legs'][0]-5*sin(t,.10,4),v['legs'][1]-5.5*sin(t,.12,4));v['head']+=2.2*sin(t,.02,4);v['chest']-=2.2*sin(t,.05,4)
    J,ex=rope(A,**v,lids=blink(48,18,43)(t),mouth='hang');near_arm(A,J,ex,27+7*sin(t,.24)+5*sin(t,.08,4),30+9*sin(t,.32)+7*sin(t,.11,4),24+13*sin(t,.38)+9*sin(t,.14,4));return J,ex
def music(A,t):
    """Four beats with a maraca: hips, a kick on every beat, the maraca low, low, high, high."""
    J,ex=common.music(A,t);b=(t*4)%1;hit=math.exp(-5*b)*math.cos(TAU*2.2*b);high=keys([(0,0.),(.44,0.),(.54,1.,'back'),(.92,1.),(1.,0.,'in')],t);side=math.tanh(2.2*sin(t,.03))
    near_arm(A,J,ex,mix(46,102,high)+7*side+4*hit,mix(98,146,high)-20*hit,mix(112,150,high)-34*hit,'arm.half');thing(ex,'under:arm.'+A.free,'maraca',hand=A.free,angle=180-A.ahead*(18+8*hit),grip=.75);ex['mouth']='wave' if t>.5 else ex['mouth'];return J,ex
def work(A,t):
    """She paints a marigold: stroke by stroke it grows on the sheet, she leans back, tilts her head, and is delighted."""
    z=A.k;x=-A.ahead;look=keys([(0,0.),(.60,0.),(.68,1.,'back'),(.90,1.),(.98,0.)],t);n=0 if t<.06 or t>.955 else 1 if t<.24 else 2 if t<.42 else 3;q=(t*50/9)%1 if t<.60 else 0.;dab=math.sin(math.pi*q)*(1-look) if t<.6 else 0.;joy=bump(t,.70,.80)+bump(t,.80,.90);s=sin(t,.1)
    J,ex=rope(A,lean=2.*s-5*look,rise=.7*joy-.15*dab,hip=4*sin(t,.2)+8*sin(t,.02,5)*look,legs=(5*sin(t,.3)-9*look,6*sin(t,.35)+12*look),knees=(6*sin(t,.4),6*sin(t,.46)),tuck=(22-16*look,16-10*look),chest=4-9*look,neck=A.chin*(8-12*look),head=A.chin*(9-15*look)+(6*sin(t,.0,5))*look+1.2*dab,nod=1.*(1-look)-.2*look,yaw=-.45,breath=sin(t,.05,2)+look,gaze=(-1.4,1.9-1.2*look),lids=blink(36,14)(t) if look<.5 else 1 if .745<t<.80 else 0,mouth='wave' if look>.5 else 'listen',shrug=.2*look)
    c=J['chest'];pad=c+np.array([-5.6*x,1.9])*z+np.array([-.6*look*x,-.5*look])*z;side=rot(x*(6+2*s));k=[(-.9,-1.6),(.9,-1.9),(1.5,-.4),(.6,.6),(-1.,.4),(-1.5,-.8)][int(t*50/9)%6]
    tip=pad+side@np.array([k[0]*x,2.3+k[1]*.8])*z;rest=J['sh.'+A.free]+np.array([-6.8*x,-8.2])*z;to=(tip+np.array([1.9*x,-1.9-1.1*dab])*z)*(1-look)+rest*look
    for u in (-1,1):effect(ex,'over:body',fx.stroke,pts=[tuple(J['neck']+np.array([u*1.2,1.4])*z),tuple(pad+side@np.array([u*2.4,.1])*z)],width=.16,colour=(120,52,58))
    thing(ex,'over:body',f'sheet-{n}',at=tuple(pad),angle=x*(6+2*s)+4*sin(t,0,5)*look);m=lender(A,'arm.half',A.free);q_=A.of(m);J['el.'+A.free]=J['sh.'+A.free]+(q_['el.'+A.free]-q_['sh.'+A.free]);hand_to(A,J,A.free,to,mix(84,150,look),'down');ex.setdefault('use',{})['arm.'+A.free]=m
    thing(ex,'under:arm.'+A.free,'brush-orange',hand=A.free,angle=mix(180+40*x,180+18*x,look),grip=.8)
    if .69<t<.93:effect(ex,'front',fx.glint,at=tuple(pad+side@np.array([1.4*x,1.6])*z),size=2.2,t=(t-.69)/.24)
    return J,ex
def cheer(A,t):
    J,ex=common.cheer(A,t);hair_petals(ex,J,A,(t-.10)%1,0,4,12,13.);return J,ex
def greeting(A,t):
    J,ex=common.greeting(A,t);ex['flare']=.8*bump(t,.12,.34)-.3*bump(t,.84,.96);return J,ex
def petals(A,t):
    """Looks up at her flowers, takes one out, shows it, breathes in with the whole body, blows it out of her hand, and looks after the petals."""
    s=A.free;z=A.k;f=A.ahead;up=acting([(0,dict(lean=0.,rise=0.,chest=0.,neck=0.,head=0.,yaw=.0,nod=0.,hip=0.,gx=0.,gy=0.,kick=0.,puff=0.)),
     (.07,dict(lean=1.5,rise=-.4,head=-4.,yaw=.75,nod=-.5,gx=2.,gy=-1.6,hip=3.)),(.15,dict(lean=-2.,rise=.3,head=-9.,yaw=.9,nod=-.55,gx=2.2,gy=-1.8,hip=-3.)),(.24,dict(lean=2.,rise=-.25,head=6.,hip=4.),'back'),
     (.33,dict(lean=1.,rise=.2,head=8.,yaw=-.35,nod=.35,gx=-1.7,gy=.9,neck=4.,hip=1.),'back'),(.43,dict(lean=1.,rise=.25,head=9.,yaw=-.3)),(.55,dict(lean=7.,rise=1.1,chest=8.,neck=-7.,head=-10.,nod=-.75,puff=1.,hip=-6.,gy=.2)),(.58,dict(lean=7.5,puff=1.)),
     (.63,dict(lean=-9.,rise=-.5,chest=-9.,neck=9.,head=11.,yaw=-.75,nod=.45,puff=-1.,hip=9.,kick=1.,gx=-2.,gy=.3),'out'),(.72,dict(lean=-7.5,chest=-7.,head=8.,puff=-.8,kick=.9)),(.82,dict(lean=-2.5,rise=.5,chest=-2.,neck=0.,head=-5.,yaw=-.7,nod=-.4,puff=.6,hip=-4.,kick=0.,gx=-2.1,gy=-1.),'back'),(.90,dict(lean=-1.,rise=.4,head=-4.,nod=-.35,hip=4.)),(1.,dict(lean=0.,rise=0.,chest=0.,neck=0.,head=0.,yaw=0.,nod=0.,hip=0.,gx=0.,gy=0.,kick=0.,puff=0.))],t)
    v=common.hang_values(0.);h=lambda n:A.chin*up[n]
    J,ex=rope(A,lean=v['lean']+up['lean'],rise=v['rise']+up['rise'],side=v['side'],hip=v['hip']+up['hip'],legs=(v['legs'][0]+13*up['kick']+5*sin(t,.1,3)*bump(t,.0,1.),v['legs'][1]-16*up['kick']+5*sin(t,.2,3)*bump(t,.0,1.)),knees=(v['knees'][0]-8*up['kick'],v['knees'][1]+20*up['kick']),tuck=(7*max(0,up['puff']),12*max(0,up['puff'])),chest=v['chest']-f*up['chest']*-1,neck=v['neck']+h('neck'),head=v['head']+h('head'),yaw=v['yaw']*(1-bump(t,-.5,1.5))+up['yaw'],nod=up['nod'],breath=1.6*up['puff'],shrug=.35*max(0,up['puff']),gaze=(up['gx'],up['gy']),
        lids=1 if .50<t<.575 else .5 if .475<t<.50 or .63<t<.70 else 1 if .285<t<.31 else 0,mouth='listen' if .46<t<.74 else 'wave' if t>=.74 and t<.95 or .24<t<.40 else 'hang',flare=.5*up['kick'])
    n=lender(A,'arm.half',s);q=A.of(n);ex.setdefault('use',{})['arm.'+s]=n
    flower=J['crown']*.45+J['head']*.55+np.array([-f*4.6,-.2])*z;m=mouth_at(A,J,ex);front=m+np.array([f*3.4,2.0])*z
    rest={};common.near_arm(A,rest:={k:w.copy() for k,w in J.items()},{},29+5.4*sin(0,.24),33+7.5*sin(0,.32),27+12*sin(0,.38));low=rest['wr.'+s]*.4+rest['ha.'+s]*.6
    show_=J['chest']+np.array([f*6.2,-3.6])*z;after=J['chest']+np.array([f*8.,-6.])*z
    k=lambda *r:keys(list(r),t);place=k((0,tuple(low)),(.05,tuple(low+np.array([0,.8]))),(.15,tuple(flower),'soft'),(.215,tuple(flower)),(.26,tuple(flower+np.array([-f*1.8,-2.2])),'out'),(.35,tuple(show_),'back'),(.43,tuple(show_)),(.52,tuple(front+np.array([0,.6]))),(.63,tuple(front)),(.72,tuple(front+np.array([f*.8,0]))),(.80,tuple(after),'back'),(.90,tuple(after+np.array([0,.5]))),(1.,tuple(low),'soft'))
    point=k((0,20.),(.05,14.),(.15,165.),(.24,165.),(.35,118.),(.52,96.),(.70,92.),(.80,128.),(.90,120.),(1.,20.));J['el.'+s]=J['sh.'+s]+(q['el.'+s]-q['sh.'+s]);J['wr.'+s]=J['el.'+s]+(q['wr.'+s]-q['el.'+s]);hand_to(A,J,s,np.array(place),point,None,1.14)
    if t<.06 or t>.955:near_arm(A,J,ex,29+5.4*sin(0,.24),33+7.5*sin(0,.32),27+12*sin(0,.38))
    if .20<t<.655:thing(ex,'over:arm.'+s,'marigold',hand=s,level=True,off=(f*.6*z,-1.3*z),angle=f*(10*sin(t,0,4)),size=keys([(.20,.5),(.25,1.15,'back'),(.30,1.),(.60,1.),(.655,.35,'in')],t))
    if t>.60:h_=J['ha.'+s];effect(ex,'front',fx.petals,at=(front[0]+f*1.4,front[1]-1.2*z),t=(t-.60)/.40,seed=11,n=26,aim=0 if f>0 else 180,spread=26,reach=15.*z,fall=7.,once=True,life=.80,start=.16,size=.95*z,flutter=1.6)
    if .615<t<.72:effect(ex,'front',fx.speed,at=(m[0]+f*1.2,m[1]+.3),aim=0 if f>0 else 180,length=6.*z,spread=2.6*z,n=4,seed=int(t*40),alpha=.55)
    return J,ex

# ---- on the floor ------------------------------------------------------------------------------------------------
def lift(A,J,s,up,ahead=0.,toe=0.):
    """A foot off the ground."""
    d=np.array([A.ahead*ahead,-up])*A.k;an,to=J['an.'+s]+d,J['to.'+s]+d;to=an+rot(toe*A.ahead)@(to-an);reach(J,'leg',s,an,side_bend=-A.ahead,stretch=1.3);J['to.'+s]=to
def idle(A,t):
    """She cannot stand still: hips on the beat, and the skirt answers."""
    v,w,l,b,tip=common.idle_values(t);v['hip']+=3.6*sin(t,.0,4);v['spin']+=.5*sin(t,.05,4);v['chest']-=1.8*sin(t,.03,4);v['head']+=2.*sin(t,.0,4);v['sink']+=.14*abs(sin(t,.0,4))
    J,ex=stand(A,**v,lids=blink(44,11,25)(t));late=curve([(.10,-1.),(.38,-.9),(.52,1.),(.92,.9)],t);k=sin(t,.08,4);arms(A,J,(4*l+1.5*b+7*tip+4*k,6*late+2.4*b+10*tip+7*k,6*sin(t,.2)+14*tip+10*k),(3.4*l-1.5*b-7*tip+4*k,5.4*late-2.4*b-10*tip+7*k,6*sin(t,.25)-14*tip+10*k));return J,ex
def clap(A,t):
    """Stamp, clap clap, the other foot, clap clap, then a jump of a stamp with both arms thrown up, held, and down again."""
    z=A.k;b=t*47/15;n=min(2,int(b));bar=b-n;last=n==2;foot='nfn'[n];x=A.ahead;edge=sm(t/.035)*(1-sm((t-.955)/.045))
    up=keys([(0,0.),(.14,1.,'out'),(.20,1.),(.267,0.,'in'),(1,0.)],bar);ring_=lambda at,f,w:math.exp(-f*(bar-at))*math.cos(TAU*w*(bar-at)) if bar>=at else 0.;hit=ring_(.267,9,3.2);claps=() if last else (.4667,.7333)
    c=max([max(0.,1-abs(bar-a)/.08)**.8 for a in claps],default=0.);knock=sum(ring_(a,10,3.5) for a in claps)
    open_=keys([(0,.0 if n==0 else .35),(.14,.65),(.267,1.,'out'),(.40,.9),(.4667,0.,'in'),(.48,0.),(.60,.8,'out'),(.667,.7),(.7333,0.,'in'),(.75,0.),(.87,.5,'out'),(1,.35)],bar);side=-1 if foot=='f' else 1
    ole=keys([(.10,0.),(.30,1.,'back'),(.78,1.),(1.05,0.,'soft')],bar) if last else 0.;proud=ring_(.30,4,1.6) if last else 0.
    J,ex=stand(A,shift=side*(-.9*up+.35*(1-up))*edge,sink=(.25+1.35*max(0,hit)-.75*up+.35*knock-.9*ole)*edge,hip=side*(9*up-7*hit)*edge+5*ole,lean=x*(-3.5*up+4*hit+2.*c-5*ole)*edge,chest=x*(-4*up+3.5*knock-5*ole+3*proud)*edge,neck=side*2*up,head=(side*8*up+x*5*hit+x*4*knock-x*8*ole+4*proud)*edge,yaw=.35*side*up+.3*ole,nod=(-.35*up+.7*max(0,hit)+.35*knock-.5*ole)*edge,breath=.6*up+1.2*ole,shrug=.22*c*edge+.2*ole,spin=side*(.9*up-1.5*hit)*edge+.8*proud,flare=(.5*up+.9*max(0,hit)+.5*max(0,proud))*edge,twist=side*.5*up,gaze=(1.2*side*up+.8*ole,-.5+1.1*up-.8*ole),lids=1 if .26<bar<.35 or last and .42<bar<.62 else 0)
    if up>.01:lift(A,J,foot,2.7*up,(.9 if foot=='n' else .2)*up,-20*up)
    ch=J['chest'];at=lambda u,v:ch+np.array([x*u,v])*z;m=at(4.0,1.0-1.*up);R_=A.p.J;rest={s:J['wr.'+s]*.4+J['ha.'+s]*.6 for s in 'nf'}
    for s,wide,high,gap,hand in (('n',at(-5.4,3.2),at(-8.4,-2.4),-.25,mix(112,24,open_)),('f',at(8.8,-1.2),at(9.0,-5.6),.25,mix(158,116,open_))):
        p=m+np.array([gap*x,0])*z;p=p+(wide-p)*open_;p=p+(high-p)*ole;p=rest[s]+(p-rest[s])*sm(edge);hand=mix(hand,-118 if s=='n' else 138,ole);J['el.'+s]=J['sh.'+s]+(R_['el.'+s]-R_['sh.'+s]);hand_to(A,J,s,p,mix(4,hand,sm(edge)),'down',1.12)
    ex['order']=['leg.f','leg.n','body','arm.f','arm.n','over']
    for a in claps:
        if -.001<bar-a<.13:effect(ex,'front',fx.shock,at=(m[0]+x*.4,m[1]-.8*z),t=(bar-a+.03)/.16,r=4.2*z,n=9,seed=n*3+int(a*9))
    if 0<bar-.267<.36:q=J['to.'+foot];effect(ex,'front',fx.dust,at=(q[0]-.8,A.d['foot']),t=(bar-.267)/.36,wide=(8. if last else 6.)*z,seed=n+3)
    return J,ex
def twirl(A,t):
    """Winds up against the turn, dips into the curtsy, whirls right round on her toes with her arms out, stops dead like the end of a
    dance while the skirt goes on, wraps round her and comes back, and lets go."""
    z=A.k;a,b,c,d=.11,.22,.50,.85
    if t<a:   # reaches for the skirt and winds up
        k=sm(t/a);J,ex=stand(A,shift=-.7*k,sink=1.2*k,hip=-6*k,lean=-3*k,chest=2*k,head=-7*k,yaw=-.8*k,nod=.3*k,twist=-.9*k,spin=-1.*k,gaze=(-1.8*k,.6*k));arms(A,J,(18*k,30*k,24*k),(-12*k,-22*k,-18*k));return J,ex
    if t<b:   # down in the curtsy, wound up as far as it goes
        B=A.on(A.role('react'));k=ease((t-a)/(b-a),'out');J,ex=stand(B,shift=-.7,sink=.5+1.7*k,hip=-5*k,lean=-3.*k,chest=2*k,head=-6*k,yaw=-.6*k,nod=.4*k,twist=-.9*k,spin=-1.5*k,flare=.25-.5*k);arms(B,J,(4*k,6*k,4*k),(-6*k,-8*k,-5*k));ex['painting']='react';return J,ex
    if t<c:
        q=(t-b)/(c-b);way=lambda q:360*keys([(0,.04),(.16,.14,'in'),(1.,1.,'lin')],q);eyes=lambda q:keys([(0,0.),(.22,16.),(.60,336.),(.80,360.,'out'),(1,360.)],q);deg=way(q);step=.075;blur_=lambda f:.8*max(0.,f(min(1,q+step/2))-f(max(0,q-step/2)));fly=sm(q/.4);up=math.sin(math.pi*min(1,q*1.15))
        J,ex=stand(A,sink=.7-2.3*sm(q/.25),shift=.5*math.sin(math.radians(deg)),lean=2.5*math.sin(math.radians(deg+60)),feet=(24*sm(q/.2),24*sm(q/.2)),breath=.8,flare=4.4*fly,wind=dict(ribbon=-46*fly,earring=-60*fly,bun=-5*fly,sash=-34*fly,skirt=-9*fly),lids=1 if .42<q<.6 else 0)
        ax=J['chest'][0];y=J['sh.n'][1]*.5+J['sh.f'][1]*.5;front=[];behind=[]
        for s,b0 in (('n',-90.),('f',90.)):
            g=b0+deg;p=lambda r,late,rise:np.array([ax+r*z*math.sin(math.radians(g-late)),y+rise*z+.20*r*z*math.cos(math.radians(g-late))])
            for j,r,late,rise in (('sh.',2.5,0,0.),('el.',5.6,6,.5),('wr.',9.0,14,-.5),('ha.',11.2,20,-1.3)):J[j+s]=p(r,late,rise)
            (front if math.cos(math.radians(g-10))>0 else behind).append('arm.'+s)
        legs=['leg.f','leg.n']
        if 90<deg<270:
            T=A.on(A.base+'~') if A.base[-1:]!='~' else A.on(A.base[:-1]);K={k:v+np.array([J['root'][0]-T.p.J['root'][0],J['to.n'][1]-T.p.J['to.n'][1]]) for k,v in T.p.J.items()}
            for s in 'nf':K['an.'+s]=K['to.'+s]+rot(-24)@(K['an.'+s]-K['to.'+s]);reach(K,'leg',s,K['an.'+s],stretch=1.3)
            ex['use']={'leg.'+s:(T.base,'leg.'+s,K) for s in 'nf'}
        ex['order']=legs+behind+['body']+front+['over'];ex['turn']=deg;ex['turn_low']=-46*fly;ex['turn_blur']=(blur_(way),blur_(eyes));ex['turn_head']=eyes(q)   # her eyes stay with you as long as they can: the head goes last and is home first
        effect(ex,'back',fx.petals,at=(J['crown'][0]-2.*z,J['crown'][1]+3*z),t=q*.55,seed=7,n=14,aim=-90,spread=175,reach=13.*z,fall=9.,once=True,life=.8,start=.3,size=.85*z);return J,ex
    if t<d:
        B=A.on(A.role('act'));q=(t-c)*46/16;w=math.exp(-2.6*q)*math.cos(TAU*1.25*q);v=math.exp(-2.6*q)*math.sin(TAU*1.25*q);k=ease(q/.18,'back');g=ease((t-(d-.085))/.085,'in')   # g: she lets go, the raised arm falls, and in that fall the painting changes
        J,ex=stand(B,sink=.9*w-.1+1.5*g,shift=.3*w+.4*g,hip=4*v,lean=-3.5*w-3*g,chest=-3*w,neck=2*w,head=-6*w+3*v,flare=.55*v+.35*w,spin=2.2*v,twist=.6*v,nod=-.3+.4*w,yaw=.35*k,breath=1.2-.8*q,gaze=(1.3,-.5),wind=dict(skirt=-26*w,ribbon=-40*w,earring=-50*w,sash=-30*w),lids=1 if .42<q<.66 else 0)
        arms(B,J,(-16*w+8*g,-24*w+10*g,-26*w+10*g),(14*w+42*g,22*w+42*g,24*w+30*g));ex['painting']='act'
        effect(ex,'back',fx.petals,at=(A.p.J['crown'][0]-2.*z,A.p.J['crown'][1]+1.7*z),t=.55+q*.45,seed=7,n=14,aim=-90,spread=175,reach=13.*z,fall=9.,once=True,life=.8,start=.3,size=.85*z);return J,ex
    k=ease((t-d)/(1-d),'back');w=1-k;J,ex=stand(A,shift=.6*w,sink=1.6*w,hip=5*w,lean=2*w,chest=-3*w,head=5*w,yaw=.4*w,nod=-.2*w,breath=.8*w,spin=1.2*w,flare=3.4*w,gaze=(1.*w,0));w=1-ease((t-d)/(1-d)*1.1);arms(A,J,(46*w,62*w,54*w),(-68*w,-88*w,-80*w));return J,ex

ROWS={'hang':row('rope',hang,48,11,rope=True),'music':row('rope',music,32,16,rope=True),'work':row('rope',work,50,12,rope=True),'cheer':row('rope',cheer,24,18,rope=True),'greeting':row('rope',greeting,24,15,rope=True),'idle':row('floor',idle,44,11),
 'act-petals':row('rope',petals,60,14,loop=3,rope=True),'act-twirl':row('floor',twirl,47,16,loop=3),'act-clap':row('floor',clap,48,16,loop=3)}
ACTS={'act-twirl':dict(title='Twirl',place='floor',times=1),'act-petals':dict(title='Blow marigold petals',place='rope',times=1),'act-clap':dict(title='Stamp and clap',place='floor',times=2)}
