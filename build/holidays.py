"""The holidays of nine countries, worked out and written into app/holidays.json.

    python build/holidays.py 2026 2028       from the first year to the last
    python build/holidays.py                 this year and the two after it

The app reads {"IN":{"2026":[["2026-12-25","Christmas",1],...]}}: the day, its name, and 1 when the day is sure or 0 when
it may still move. Run it again before a release when the last year in the file comes near.

A day is either set by law or custom (fourth Thursday of November), hangs on Easter, or comes from the sun and the moon.
Only LISTED holds a date by hand, where a government chose another one. Two kinds are marked 0: days that wait until
someone has seen the new moon, and days a government names again every year. A day that is not kept everywhere says where;
those of a few German, Australian, American, Canadian, Indian or French regions only are left out.
Compared with the lists India and Singapore published for 2026 and 2027, see build/skyclock_test.py. To add a country,
write a function that gives (day, name, sure) for one year and put it into PLACES."""
import sys,json,math,datetime as dt
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path[:0]=[str(HERE),str(HERE.parent/'app')]
import skyclock as sky
from dates import easter,chinese,hindu,onam,find,solar,phase,moon,TILT,jd,day as local
OUT=HERE.parent/'app'/'holidays.json';D=dt.date;days=dt.timedelta;UTC=dt.timezone.utc
MON,TUE,WED,THU,FRI,SAT,SUN=range(7)
def nth(y,month,weekday,n):
    """The n-th Monday, or another day, of a month. Minus one is the last."""
    if n>0:a=D(y,month,1);return a+days((weekday-a.weekday())%7+7*(n-1))
    a=D(y+month//12,month%12+1,1)-days(1);return a-days((a.weekday()-weekday)%7)
def instead(rows,word,off=(SAT,SUN)):
    """The same days, and for each one on a weekend the next free working day."""
    taken={d for d,*_ in rows};out=[]
    for d,name,sure in rows:
        out.append((d,name,sure));e=d
        if d.weekday() not in off:continue
        while e.weekday() in off or e in taken:e+=days(1)
        name=name.replace(' (second day)','');taken.add(e);out.append((e,f'{name[:-1]} {word})' if name.endswith(')') else f'{name} ({word})',sure))
    return out
# India: the lunar day that runs at the hour custom looks at, in Indian time. Months count from the new moon, 1 is Chaitra.
def dawn(y,month,tithi):
    """The day on which a lunar day is running when the sun rises in Delhi. Minutes can decide."""
    up=sky.cross(hindu(y,month,tithi,6),28.61,77.21)+days(hours=5.5);return hindu(y,month,tithi,up.hour+up.minute/60)
def dussehra(y):
    """The tenth in the early afternoon. When that is so on two days, the one with the moon in Shravana."""
    d=hindu(y,7,10,14);t=jd(d.year,d.month,d.day,8.5);return d+days(phase(t+1)<120 and (moon(t)-TILT(t))%360<280)
def holi(y):
    """The day after the bonfire, which burns at dusk of the full moon day. Not in its first half, though, when the full moon still lasts for most of the next day."""
    d=hindu(y,12,15,18.5);at=lambda d,h:phase(jd(d.year,d.month,d.day,h-5.5))
    return d+days(2 if 168<=at(d,18.5)<174 and at(d+days(1),15.5)<180 else 1)
HINDU=dict(shivaratri=lambda y:hindu(y,11,29,24),holi=holi,ugadi=lambda y:dawn(y,1,1),navami=lambda y:hindu(y,1,9,12.3),mahavir=lambda y:dawn(y,1,13),buddha=lambda y:dawn(y,2,15),rakhi=lambda y:hindu(y,5,15,9),
 janmashtami=lambda y:dawn(y,5,23),ganesh=lambda y:hindu(y,6,4,12.3),onam=onam,dussehra=dussehra,diwali=lambda y:hindu(y,7,30,18.3),nanak=lambda y:dawn(y,8,15))
def makara(y):
    """The day the sun enters Makara, and Pongal: the almanacs of Tamil Nadu reckon the entry some hours later, so from the afternoon on it is the next day."""
    j=find(solar,270,jd(y,1,14),.9856);d=local(j,5.5);return d,d+days((j+5.5/24-.5)%1*24>14.6)
# Singapore: Deepavali is the morning before the new moon there, Vesak the full moon of the fourth Chinese month.
def deepavali(y):return hindu(y,7,29,4.3)
def vesak(y):return chinese(y,4,15)
# Islamic months. All dates are calculated; the real ones wait for the crescent.
MECCA=21.42,39.83;SINGAPORE=1.35,103.82
def hijri(q,month,d,where='AE'):
    """A day of an Islamic year. Mecca: a month begins after the first evening on which the sun sets after the new moon and before the moon.
    Singapore: after the first evening with the moon 3 degrees up and 6.4 from the sun. India: a day after Mecca, as a rule."""
    near=1+math.ceil(29.5*(month-1))+(q-1)*354+(3+11*q)//30+1948438.5
    new=sky.phase(round((near-1.5-2451550.1)/29.530588861));place=SINGAPORE if where=='SG' else MECCA;e=(new+days(hours=place[1]/15)).date()
    for e in (e,e+days(1),e+days(2)):
        down=sky.cross(e,*place,rising=False);m=sky.moon(down,*place)['height']
        if down>new and (m>-.833 if where!='SG' else m>=3 and apart(down)>=6.4):break
    return e+days(d+(where=='IN'))
def apart(t):
    a,b,_=sky.orbit(t);return math.degrees(math.acos(math.cos(math.radians(b))*math.cos(math.radians(a-sky.sun(t)[2]))))
def islamic(y,month,d,where):
    """Every time a day of the Islamic year falls into this year. Now and then that is twice."""
    q=int((y-622)*33/32);return [e for e in (hijri(q+k,month,d,where) for k in range(-1,4)) if e.year==y]
FITR,ADHA=(10,1),(12,10)
LISTED={('IN',ADHA,2026):D(2026,5,27)}   # The government's list was a day before the rule.
def moons(y,where,names):
    for name,(month,d) in names.items():
        for e in islamic(y,month,d,where):yield LISTED.get((where,(month,d),y),e),name,0
# The countries.
def IN(y):
    f={k:v(y) for k,v in HINDU.items()};makar,pongal=makara(y)
    yield from ((D(y,1,1),"New Year's Day",1),(D(y,1,26),'Republic Day',1),(easter(y)-days(2),'Good Friday',1),(D(y,4,14),'Ambedkar Jayanti',1),(D(y,4,14),'Tamil New Year',1),(D(y,5,1),'May Day',1),(D(y,8,15),'Independence Day',1),(D(y,10,2),'Gandhi Jayanti',1),(D(y,12,25),'Christmas',1))
    yield from ((pongal,'Pongal and Makar Sankranti',0),) if pongal==makar else ((makar,'Makar Sankranti',0),(pongal,'Pongal',0))
    for k,name in dict(shivaratri='Maha Shivaratri',holi='Holi',ugadi='Ugadi and Gudi Padwa',navami='Ram Navami',mahavir='Mahavir Jayanti',buddha='Buddha Purnima',rakhi='Raksha Bandhan',janmashtami='Janmashtami',ganesh='Ganesh Chaturthi',onam='Onam',dussehra='Dussehra',diwali='Diwali',nanak='Guru Nanak Jayanti').items():yield f[k],name,0
    yield from moons(y,'IN',{'Eid al-Fitr':FITR,'Eid al-Adha':ADHA,'Muharram':(1,10),'Milad-un-Nabi':(3,12)})
def US(y):
    yield from ((nth(y,1,MON,3),'Martin Luther King Jr. Day',1),(nth(y,2,MON,3),"Presidents' Day",1),(easter(y),'Easter Sunday',1),(nth(y,5,MON,-1),'Memorial Day',1),(nth(y,9,MON,1),'Labor Day',1),(nth(y,10,MON,2),'Columbus Day',1),(nth(y,11,THU,4),'Thanksgiving',1))
    for month,d,name in ((1,1,"New Year's Day"),(6,19,'Juneteenth'),(7,4,'Independence Day'),(11,11,'Veterans Day'),(12,25,'Christmas')):
        a=D(y,month,d);yield a,name,1
        if a.weekday()>FRI:yield a+days(1 if a.weekday()==SUN else -1),f'{name} (observed)',1
def GB(y):
    e=easter(y);word='substitute day';new=(D(y,1,1),"New Year's Day",1)
    for group in ([new],[(D(y,12,25),'Christmas',1),(D(y,12,26),'Boxing Day',1)]):yield from instead(group,word)
    yield from (r for r in instead([new,(D(y,1,2),'2 January (Scotland)',1)],word) if r[1][0]=='2')
    for a,name,part in ((D(y,3,17),"St Patrick's Day",'Northern Ireland'),(D(y,7,12),'Battle of the Boyne','Northern Ireland'),(D(y,11,30),"St Andrew's Day",'Scotland')):yield from instead([(a,f'{name} ({part})',1)],word)
    yield from ((e-days(2),'Good Friday',1),(e,'Easter Sunday',1),(e+days(1),'Easter Monday (not in Scotland)',1),(nth(y,5,MON,1),'Early May bank holiday',1),(nth(y,5,MON,-1),'Spring bank holiday',1),(nth(y,8,MON,1),'Summer bank holiday (Scotland)',1),(nth(y,8,MON,-1),'Summer bank holiday (not in Scotland)',1))
def DE(y):
    e=easter(y);return ((D(y,1,1),"New Year's Day",1),(D(y,1,6),'Epiphany (some states)',1),(e-days(2),'Good Friday',1),(e,'Easter Sunday',1),(e+days(1),'Easter Monday',1),(D(y,5,1),'Labour Day',1),(e+days(39),'Ascension Day',1),(e+days(50),'Whit Monday',1),(e+days(60),'Corpus Christi (some states)',1),
     (D(y,10,3),'German Unity Day',1),(D(y,10,31),'Reformation Day (some states)',1),(D(y,11,1),"All Saints' Day (some states)",1),(D(y,12,25),'Christmas',1),(D(y,12,26),'Second Day of Christmas',1))
def FR(y):
    e=easter(y);return ((D(y,1,1),"New Year's Day",1),(e,'Easter Sunday',1),(e+days(1),'Easter Monday',1),(D(y,5,1),'Labour Day',1),(D(y,5,8),'Victory in Europe Day',1),(e+days(39),'Ascension Day',1),(e+days(50),'Whit Monday',1),(D(y,7,14),'Bastille Day',1),(D(y,8,15),'Assumption Day',1),
     (D(y,11,1),"All Saints' Day",1),(D(y,11,11),'Armistice Day',1),(D(y,12,25),'Christmas',1))
def AU(y):
    e=easter(y)
    for group,word in (([(D(y,1,1),"New Year's Day",1)],'extra day'),([(D(y,1,26),'Australia Day',1)],'observed'),([(D(y,12,25),'Christmas',1),(D(y,12,26),'Boxing Day',1)],'extra day')):yield from instead(group,word)
    yield from ((e-days(2),'Good Friday',1),(e-days(1),'Easter Saturday (most states)',1),(e,'Easter Sunday',1),(e+days(1),'Easter Monday',1),(D(y,4,25),'Anzac Day',1),(nth(y,6,MON,2),"King's Birthday (most states)",1))
def CA(y):   # For a holiday on a weekend each employer picks the day, so there is nothing to print.
    e=easter(y);a=D(y,5,24);return ((D(y,1,1),"New Year's Day",1),(nth(y,2,MON,3),'Family Day (most provinces)',1),(e-days(2),'Good Friday',1),(e,'Easter Sunday',1),(e+days(1),'Easter Monday',1),(a-days(a.weekday()),'Victoria Day',1),(D(y,7,1),'Canada Day',1),(nth(y,8,MON,1),'Civic Holiday (most provinces)',1),
     (nth(y,9,MON,1),'Labour Day',1),(D(y,9,30),'National Day for Truth and Reconciliation',1),(nth(y,10,MON,2),'Thanksgiving',1),(D(y,11,11),'Remembrance Day',1),(D(y,12,25),'Christmas',1),(D(y,12,26),'Boxing Day',1))
def SG(y):
    new=chinese(y,1,1);return instead(sorted([(D(y,1,1),"New Year's Day",1),(new,'Chinese New Year',1),(new+days(1),'Chinese New Year (second day)',1),(easter(y)-days(2),'Good Friday',1),(D(y,5,1),'Labour Day',1),(vesak(y),'Vesak Day',0),(D(y,8,9),'National Day',1),(deepavali(y),'Deepavali',0),(D(y,12,25),'Christmas',1),
     *moons(y,'SG',{'Hari Raya Puasa':FITR,'Hari Raya Haji':ADHA})]),'observed',(SUN,))
def AE(y):   # The cabinet may move the second day off to the edge of a weekend.
    yield from ((D(y,1,1),"New Year's Day",1),(D(y,12,2),'National Day',1),(D(y,12,3),'National Day (second day)',0))
    yield from moons(y,'AE',{'Eid al-Fitr':FITR,'Eid al-Fitr (second day)':(10,2),'Eid al-Fitr (third day)':(10,3),'Arafat Day':(12,9),'Eid al-Adha':ADHA,'Eid al-Adha (second day)':(12,11),'Eid al-Adha (third day)':(12,12),'Islamic New Year':(1,1),"Prophet's Birthday":(3,12)})
PLACES=dict(IN=IN,US=US,GB=GB,DE=DE,FR=FR,AU=AU,CA=CA,SG=SG,AE=AE)
def table(first,last):
    """Everything as the app reads it. A day in lieu can lie in the year before its holiday, so each year looks one further."""
    return {c:{str(y):[[d.isoformat(),name,sure] for d,name,sure in sorted((r for z in (y,y+1) for r in f(z) if r[0].year==y),key=lambda r:r[0])] for y in range(first,last+1)} for c,f in PLACES.items()}
def text(data):
    """One line for each year of a country, so that a change can be read."""
    line=lambda rows:json.dumps(rows,ensure_ascii=False,separators=(',',':'))
    return '{\n'+',\n'.join(f'"{c}":{{\n'+',\n'.join(f'"{y}":{line(rows)}' for y,rows in v.items())+'}' for c,v in data.items())+'}\n'
if __name__=='__main__':
    a=[int(v) for v in sys.argv[1:3]] or [D.today().year,D.today().year+2];data=table(a[0],a[-1]);out=text(data);assert json.loads(out)==data;OUT.write_text(out,'utf-8',newline='\n')
    print(OUT,len(out),'bytes');[print(c,y,len(rows),'days,',sum(not r[2] for r in rows),'may move') for c,v in data.items() for y,rows in v.items()]
