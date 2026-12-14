"""Days of the festivals that move, worked out from the sun and the moon.

    python build/dates.py            print the table
Used by build/weeks.py, which writes the days into the themes. Local custom can differ by a day."""
import math,datetime as dt
from functools import lru_cache
R=math.radians;J0=2451545.0
def jd(y,m,d,h=0.):a=dt.date(y,m,d);return a.toordinal()+1721424.5+h/24
def day(j,zone):return dt.date.fromordinal(math.floor(j+zone/24-1721424.5))
def sun(j):
    """Apparent longitude of the sun in degrees."""
    t=(j-J0)/36525;m=R(357.52911+35999.05029*t);c=(1.914602-.004817*t)*math.sin(m)+(.019993-.000101*t)*math.sin(2*m)+.000289*math.sin(3*m)
    return (280.46646+36000.76983*t+.0003032*t*t+c-.00569-.00478*math.sin(R(125.04-1934.136*t)))%360
TERMS=((0,0,1,0,6288774),(2,0,-1,0,1274027),(2,0,0,0,658314),(0,0,2,0,213618),(0,1,0,0,-185116),(0,0,0,2,-114332),(2,0,-2,0,58793),(2,-1,-1,0,57066),(2,0,1,0,53322),(2,-1,0,0,45758),(0,1,-1,0,-40923),(1,0,0,0,-34720),(0,1,1,0,-30383),(2,0,0,-2,15327),(0,0,1,2,-12528),(0,0,1,-2,10980),(4,0,-1,0,10675),(0,0,3,0,10034),(4,0,-2,0,8548),(2,1,-1,0,-7888),(2,1,0,0,-6766),(1,0,-1,0,-5163),(1,1,0,0,4987),(2,-1,1,0,4036),(2,0,2,0,3994),(4,0,0,0,3861),(2,0,-3,0,3665))
def moon(j):
    t=(j-J0)/36525;l=218.3164477+481267.88123421*t-.0015786*t*t;d=R(297.8501921+445267.1114034*t-.0018819*t*t);m=R(357.5291092+35999.0502909*t);q=R(134.9633964+477198.8675055*t+.0087414*t*t);f=R(93.272095+483202.0175233*t-.0036539*t*t)
    return (l+sum(k*math.sin(a*d+b*m+c*q+e*f) for a,b,c,e,k in TERMS)/1e6-.00478*math.sin(R(125.04-1934.136*t)))%360
gap=lambda a:(a+180)%360-180
def find(fn,goal,j,speed):
    """Moment near j when fn passes goal degrees."""
    for _ in range(40):
        e=gap(goal-fn(j))
        if abs(e)<1e-6:break
        j+=e/speed
    return j
phase=lambda j:(moon(j)-sun(j))%360
TILT=lambda j:23.853+.013969*(j-J0)/365.25
solar=lambda j:(sun(j)-TILT(j))%360
@lru_cache(None)
def moons(y):
    """New moons from the November before to the January after."""
    j=find(phase,0,jd(y-1,11,1),12.19);out=[j]
    while out[-1]<jd(y+1,2,10):out.append(find(phase,0,out[-1]+29.53,12.19))
    return out
def chinese(y,month,d):
    z=8;a=moons(y)+[find(phase,0,moons(y)[-1]+29.53,12.19)];days=[day(j,z) for j in a]
    w0,w1=(day(find(sun,270,jd(k,12,21),.9856),z) for k in (y-1,y));s=max(k for k,v in enumerate(days) if v<=w0);e=max(k for k,v in enumerate(days) if v<=w1);leap=e-s==13;n=11;out={};done=False
    for k in range(s,e):
        a0,a1=days[k],days[k+1];has=any(a0<=day(find(sun,g,jd(y-1,12,21)+((g-270)%360)/.9856,.9856),z)<a1 for g in range(0,360,30))
        if k>s:
            if leap and not has and not done:done=True;continue
            n=n%12+1
        out[n]=a0
    return out[month]+dt.timedelta(d-1)
def hindu(y,month,tithi,hour):
    """Day on which a lunar day is running at an hour of Indian time. Month 1 is Chaitra, counted from new moon."""
    for a,b in zip(moons(y),moons(y)[1:]):
        s,e=int(solar(a)//30),int(solar(b)//30)
        if s==e:continue
        if (s+1)%12+1==month and day(a+15,5.5).year==y:
            for k in range(-1,32):
                j=day(a,5.5)+dt.timedelta(k);t=jd(j.year,j.month,j.day,hour-5.5)
                if a-.2<t and abs((t-a)/29.53*30-tithi)<4 and int(phase(t)//12)+1==tithi:return j
            return day(find(phase,tithi*12-6,a+tithi*.984,12.19),5.5)
def onam(y):
    """The star Shravana at sunrise while the sun is in Leo."""
    for hour in (1.,7.):
        out=[]
        for k in range(40):
            d=dt.date(y,8,15)+dt.timedelta(k);t=jd(d.year,d.month,d.day,hour)
            if 120<=solar(t)<150 and 280<=(moon(t)-TILT(t))%360<293.334:out.append(d)
        if out:return out[-1]
def easter(y):
    a=y%19;b,c=divmod(y,100);d,e=divmod(b,4);g=(8*b+13)//25;h=(19*a+b-d-g+15)%30;i,k=divmod(c,4);l=(32+2*e+2*i-h-k)%7;m=(a+11*h+22*l)//451;n=h+l-7*m+114;return dt.date(y,n//31,n%31+1)
def islamic(y,month,d):
    """Day in the arithmetic Islamic calendar, the first one in a year."""
    for q in range(int((y-622)*33/32)-2,int((y-622)*33/32)+4):
        j=d+math.ceil(29.5*(month-1))+(q-1)*354+(3+11*q)//30+1948438.5;v=dt.date.fromordinal(math.floor(j-1721424.5))
        if v.year==y:return v
def fourth(y):d=dt.date(y,11,1);return d+dt.timedelta((3-d.weekday())%7+21)
RULES=dict(
 lunar=lambda y:chinese(y,1,1),dragon=lambda y:chinese(y,5,5),autumn=lambda y:chinese(y,8,15),carnival=lambda y:easter(y)-dt.timedelta(47),
 holi=lambda y:hindu(y,12,15,18.5)+dt.timedelta(1),rakhi=lambda y:hindu(y,5,15,9),ganesh=lambda y:hindu(y,6,4,12.3),navratri=lambda y:hindu(y,7,1,8),dussehra=lambda y:hindu(y,7,10,14),diwali=lambda y:hindu(y,7,30,18.3),
 onam=onam,vesak=lambda y:hindu(y,2,15,9),krathong=lambda y:hindu(y,8,15,18),fitr=lambda y:islamic(y,10,1),adha=lambda y:islamic(y,12,10),thanks=fourth)
# Published days that differ from the plain rule.
FIX={('holi',2026):dt.date(2026,3,4)}
def table(years=range(2026,2046)):return {k:[d for y in years if (d:=FIX.get((k,y)) or f(y))] for k,f in RULES.items()}
if __name__=='__main__':
    for k,v in table(range(2025,2033)).items():print(f'{k:9}',*(d.strftime('%y-%m-%d') for d in v))
