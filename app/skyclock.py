"""Sun and moon from the clock and two coordinates. No network and nothing but the standard library.

    where(t, lat, lon)      height and compass direction of the sun, in degrees
    cross(day, lat, lon)    when the sun passes a height on a day, None when it never does
    times(day, lat, lon)    sunrise, golden light, sunset and dusk of a day, on the local clock
    moon(t, lat, lon)       height, compass, how much of it is lit, whether it grows
    full(t)                 the next full moon

North is 0, east 90, south 180, west 270. South and west of Greenwich are negative. Every moment needs a time zone.
Heights are those of the middle of the disc as it stands, without the lift that air gives near the horizon; that lift is
in the -.833 of sunrise and sunset. The sun follows the short formulas NOAA publishes, the moon the main terms of Meeus
(Astronomical Algorithms, chapters 47 to 49). Checked against the US Naval Observatory: a minute, and a twentieth of a degree."""
import math,datetime as dt
UTC=dt.timezone.utc;R,G=math.radians,math.degrees;sin,cos=math.sin,math.cos;D=dt.timedelta
RISE,GOLD,DUSK=-.833,6,-6
def julian(t):
    if t.tzinfo is None:raise ValueError('a moment needs a time zone')
    return t.timestamp()/86400+2440587.5
def sun(t):
    """Declination of the sun, the equation of time in minutes, and its longitude."""
    c=(julian(t)-2451545)/36525
    l=(280.46646+c*(36000.76983+c*.0003032))%360;m=R(357.52911+c*(35999.05029-.0001537*c));e=.016708634-c*(.000042037+.0000001267*c);om=R(125.04-1934.136*c)
    lon=l+sin(m)*(1.914602-c*(.004817+.000014*c))+sin(2*m)*(.019993-.000101*c)+sin(3*m)*.000289-.00569-.00478*sin(om)
    tilt=R(23.4392911-c*(.0130042+c*.00000016)+.00256*cos(om));y=math.tan(tilt/2)**2;q=R(l)
    even=4*G(y*sin(2*q)-2*e*sin(m)+4*e*y*sin(m)*cos(2*q)-.5*y*y*sin(4*q)-1.25*e*e*sin(2*m))
    return G(math.asin(sin(tilt)*sin(R(lon)))),even,lon%360
def stands(hour,dec,lat):
    """Height and compass of something with this declination, so many degrees after it stood highest."""
    h,d,a=R(hour),R(dec),R(lat);up=sin(a)*sin(d)+cos(a)*cos(d)*cos(h)
    return G(math.asin(max(-1,min(1,up)))),G(math.atan2(-cos(d)*sin(h),sin(d)*cos(a)-cos(d)*cos(h)*sin(a)))%360
def where(t,lat,lon):
    """Height and compass direction of the sun."""
    dec,even,_=sun(t);u=t.astimezone(UTC);return stands((u.hour*60+u.minute+u.second/60+u.microsecond/6e7+even)/4+lon-180,dec,lat)
def midday(day,lon,near=None):
    """When the sun stands highest on a date, or, with a moment, the time nearest to that moment."""
    t=dt.datetime(day.year,day.month,day.day,12,tzinfo=UTC)-D(minutes=4*lon)
    if near:t+=D(round((near-t)/D(1)))   # Islands beyond the date line are a day ahead of their own sun.
    return t-D(minutes=sun(t)[1])
def cross(day,lat,lon,alt=RISE,rising=True,near=None):
    """The moment the sun passes a height, on the way up before its midday or on the way down after it. None when it never does."""
    a=midday(day,lon,near)-D(hours=12*rising);b=a+D(hours=12);over=lambda t:where(t,lat,lon)[0]-alt;x,y=over(a),over(b)
    if (x<0)==(y<0) or (x<0)!=rising:return None
    for _ in range(60):   # Between a moment below and one above, always where a straight line would cross.
        m=a+(b-a)*(x/(x-y));z=over(m)
        if abs(z)<1e-4:break
        if (z<0)!=(y<0):a,x=b,y
        else:x/=2
        b,y=m,z
    return m
def times(day,lat,lon,zone=None):
    """The turns of a day on the clock of a zone, or of this computer. In a far northern summer sunset can fall after midnight."""
    noon=dt.datetime(day.year,day.month,day.day,12);noon=noon.replace(tzinfo=zone) if zone else noon.astimezone()
    return {k:t and t.astimezone(zone) for k,alt,rising in (('up',RISE,True),('golden',GOLD,False),('down',RISE,False),('dark',DUSK,False)) for t in [cross(day,lat,lon,alt,rising,noon)]}
# Four multiples of the moon's angles (from the sun, sun's own, moon's own, from the node), then longitude and distance.
FAR=((0,0,1,0,6288774,-20905355),(2,0,-1,0,1274027,-3699111),(2,0,0,0,658314,-2955968),(0,0,2,0,213618,-569925),(0,1,0,0,-185116,48888),(0,0,0,2,-114332,-3149),(2,0,-2,0,58793,246158),(2,-1,-1,0,57066,-152138),
 (2,0,1,0,53322,-170733),(2,-1,0,0,45758,-204586),(0,1,-1,0,-40923,-129620),(1,0,0,0,-34720,108743),(0,1,1,0,-30383,104755),(2,0,0,-2,15327,10321),(0,0,1,2,-12528,0),(0,0,1,-2,10980,79661),(4,0,-1,0,10675,-34782),(0,0,3,0,10034,-23210),
 (4,0,-2,0,8548,-21636),(2,1,-1,0,-7888,24208),(2,1,0,0,-6766,30824),(1,0,-1,0,-5163,-8379),(1,1,0,0,4987,-16675),(2,-1,1,0,4036,-12831),(2,0,2,0,3994,-10445),(4,0,0,0,3861,-11650),(2,0,-3,0,3665,14403),(0,1,-2,0,-2689,-7003),
 (2,0,-1,2,-2602,0),(2,-1,-2,0,2390,10056),(1,0,1,0,-2348,6322),(2,-2,0,0,2236,-9884))
SIDE=((0,0,0,1,5128122),(0,0,1,1,280602),(0,0,1,-1,277693),(2,0,0,-1,173237),(2,0,-1,1,55413),(2,0,-1,-1,46271),(2,0,0,1,32573),(0,0,2,1,17198),(2,0,1,-1,9266),(0,0,2,-1,8822),(2,-1,0,-1,8216),(2,0,-2,-1,4324),(2,0,1,1,4200),
 (2,1,0,-1,-3359),(2,-1,-1,1,2463),(2,-1,0,1,2211),(2,-1,-1,-1,2065),(0,1,-1,-1,-1870),(4,0,-1,-1,1828),(0,1,0,1,-1794),(0,0,0,3,-1749))
LAG=69   # Seconds the even time of the formulas is ahead of the clock, now and for some years.
def orbit(t):
    """Longitude and latitude of the moon, seen from the middle of the earth, and how far away it is in km."""
    c=(julian(t)+LAG/86400-2451545)/36525;l=218.3164477+c*(481267.88123421-c*.0015786)
    d,m,n,f=(R(v%360) for v in (297.8501921+c*(445267.1114034-c*.0018819),357.5291092+c*(35999.0502909-c*.0001536),134.9633964+c*(477198.8675055+c*.0087414),93.272095+c*(483202.0175233-c*.0036539)))
    e=1-c*(.002516+c*.0000074);far=[(a*d+b*m+g*n+h*f,e**abs(b),x,y) for a,b,g,h,x,y in FAR]
    return (l+sum(k*x*sin(w) for w,k,x,_ in far)/1e6)%360,sum(x*e**abs(b)*sin(a*d+b*m+g*n+h*f) for a,b,g,h,x in SIDE)/1e6,385000.56+sum(k*y*cos(w) for w,k,_,y in far)/1e3
def moon(t,lat,lon):
    """Where the moon stands from here, how much of it is lit (0 to 1), and whether it grows."""
    x,y,far=orbit(t);j=julian(t)-2451545;l,b,tilt=R(x),R(y),R(23.4392911-j*3.563e-7)
    dec=math.asin(sin(b)*cos(tilt)+cos(b)*sin(tilt)*sin(l));right=math.atan2(sin(l)*cos(tilt)-math.tan(b)*sin(tilt),cos(l))
    high,compass=stands(280.46061837+360.98564736629*j+lon-G(right),G(dec),lat)
    high=G(math.atan2(sin(R(high))-6371/far,cos(R(high))))   # We stand on the ground, not in the middle: up to a degree lower.
    ahead=(x-sun(t)[2])%360;apart=math.acos(max(-1,min(1,cos(b)*cos(R(ahead)))));au=149597870.7
    return dict(height=high,compass=compass,lit=(1+cos(math.atan2(au*sin(apart),far-au*cos(apart))))/2,growing=ahead<180)
def phase(k):
    """The moment of new moon number k, or with a half the full moon after it."""
    c=k/1236.85;j=2451550.09766+29.530588861*k+c*c*(.00015437-c*.00000015);e=1-c*(.002516+c*.0000074)
    m,n,f,o=(R(v) for v in (2.5534+29.1053567*k,201.5643+385.81693528*k+.0107582*c*c,160.7108+390.67050284*k-.0016118*c*c,124.7746-1.56375588*k))
    big=(-.4072,.17241,.01608,.01039,.00739,.00208) if k%1<.25 else (-.40614,.17302,.01614,.01043,.00734,.00209)
    j+=sum(x*sin(y) for x,y in zip((big[0],big[1]*e,*big[2:4],big[4]*e,-.00515*e,big[5]*e*e,-.00111,-.00057,.00056*e,-.00042,.00042*e,.00038*e,-.00024*e,-.00017),(n,m,2*n,2*f,n-m,n+m,2*m,n-2*f,n+2*f,2*n+m,3*n,m+2*f,m-2*f,2*n-m,o)))
    return dt.datetime.fromtimestamp((j-2440587.5)*86400-LAG,UTC)
def full(t):
    """The next full moon after a moment."""
    k=math.floor((julian(t)-2451550.1)/29.530588861)-.5
    while phase(k)<=t:k+=1
    return phase(k)
def guess(minutes):
    """A place for someone who named no city: a mild latitude, and the meridian of their clock (minutes ahead of UTC)."""
    return 20.0,minutes/4
