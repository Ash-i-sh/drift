"""Checks the weekly themes: every week of twenty years has one, festivals sit on their day, regions decide ties,
weather layers come and go, and every toy ends with the character back at home."""
import sys;sys.path.insert(0,'app');sys.path.insert(0,'build')
from film import Film,finish
from cast import Stage
import packs as P,random,datetime as dt,time
f=Film(size=(620,300));h=f.h;k=h.packs;bad=[];o=h.o;quick='--plan' in sys.argv
def check(ok,*text):
    if not ok:bad.append(text);print('FAIL',*text)
def on(y,m,d,home='',hour=12):
    o['region']=home or 'GB';o['season']='Automatic';o['seasonSkip']='';a=k.pick(dt.datetime(y,m,d,hour));return a.id if a else ''
all_=list(k.all.values());check(len(all_)==59,'themes',len(all_))
moves=[a for a in all_ if a.dates]
for home in ('GB','IN','CN','US','TH','SA','JP','BR','MX'):
    for y in range(2026,2046):
        rows=P.plan(all_,y,home);check(all(a for _,_,a in rows),'empty week',home,y);ids=[a.id for _,_,a in rows if a];check(len(ids)==len(set(ids)),'twice',home,y)
        o['region']=home;k.plans={}
        for a in moves:
            d=a.dates.get(y)
            if not d:continue
            now=k.week(d)[2];own=home in a.regions
            # Away from home a festival may have to give way to a neighbour, at home never to one from elsewhere.
            if now is not a:check(not own or home in now.regions or bool(now.start),'festival not on its day at home',home,y,a.id,d,'shows',now.id)
for (y,m,d),want in {(2026,2,14):'valentine',(2027,10,31):'halloween',(2027,10,30):'diwali',(2028,2,14):'valentine'}.items():check(on(y,m,d)==want,'own day',y,m,d,on(y,m,d))
for (y,m,d,home),want in {(2026,11,8,'IN'):'diwali',(2027,10,29,'IN'):'diwali',(2026,12,25,'GB'):'christmas',(2026,12,20,'IN'):'christmas',(2026,12,28,'US'):'countdown',(2027,1,1,'IN'):'new-year',(2027,2,6,'CN'):'lunar-new-year',(2027,3,22,'IN'):'holi',(2027,2,14,'GB'):'valentine',(2026,10,31,'US'):'halloween',(2026,11,2,'MX'):'day-of-the-dead',(2027,3,17,'IE'):'st-patrick',(2026,11,26,'US'):'thanksgiving',(2027,3,10,'SA'):'ramadan',(2027,1,14,'IN'):'pongal',(2026,12,14,'IN'):'winter-market'}.items():check(on(y,m,d,home)==want,'day',y,m,d,home,on(y,m,d,home),'wanted',want)
# Rain and night
o['season']='Automatic'
class Sky:weather=None
real=h.studio.weather
for code,day,hour,want in ((61,1,12,'rain'),(95,0,22,'rain'),(0,1,12,''),(0,0,22,'starlight'),(None,1,12,''),(None,1,21,'starlight')):
    h.studio.weather=dict(now=dict(weather_code=code,is_day=day,temperature_2m=20)) if code is not None else None;a=k.over(dt.datetime(2026,12,14,hour));check((a.id if a else '')==want,'layer',code,day,hour,a and a.id,'wanted',want)
h.studio.weather=dict(now=dict(weather_code=61,is_day=1));o['rainlook']=False;check(k.over(dt.datetime(2026,12,14,12)) is None,'rain off');o['rainlook']=True
o['season']='diwali';check(k.pick(dt.datetime(2026,5,5)).id=='diwali','pin');check(k.over(dt.datetime(2026,5,5)) is None,'layer while pinned');o['season']='Off';check(k.pick(dt.datetime(2026,5,5)) is None,'off');h.studio.weather=real
# Outfits
o['season']='christmas';k.refresh(True)
for v,want in (('With the theme',True),('None',False),('wizard',True),('diwali',True)):o['outfit']=v;check(bool(k.outfit)==want,'outfit',v)
o['outfit']='With the theme'
# Chill Mode. System quiet mode is independent of the setting being tested.
h.quiet=False
for v,full,want in (('Always',False,True),('Automatic',False,False),('Automatic',True,True),('Never',True,False)):o['chill']=v;h.full=full;check(bool(h.calm())==want,'chill',v,full,h.calm())
h.full=False;o['chill']='Automatic'
# Without theme effects nothing falls, and the theme stays.
f.i.show()
for name in ('desert-night','coffeehouse','rainy-rooftops'):
    a=k.all[name];check(bool(a.colors and a.hang and a.fall and a.art),'complete',name);o['season']=name;k.refresh(True)
    for on_ in (False,True):o['themeEffects']=on_;check(f.i.deco.fall is (a.fall if on_ else None) and k.now is a,'effects',name,on_)
o['season']='Off';k.refresh(True)
print('Plan and switching',len(bad),'problems')
if not quick:
    toys=[a for a in all_ if a.toy];who=sys.argv[1:] or ['moko','sundae','gloop','wisp','echo','snowman']
    for a in toys:
        k.trial=a;k.trialend=1e12;k.refresh(True)
        for name in who:
            for seed in (1,2):
                random.seed(seed);s=Stage(h,f.i,k.cast[name])
                for _ in range(150):s.advance(1/60)
                s.perform('theme');story=s.script;n=0
                while s.script is story and n<60*45:s.advance(1/60);n+=1
                for _ in range(60):s.advance(1/60)
                q=s.hero;check(q.mode=='rope' and not q.hidden and abs(s.len.v-s.want)<s.want*.6 and n<60*45,a.id,name,seed,q.mode,round(s.len.v),f'{n/60:.1f}s');s.deleteLater()
        print('ok  ',a.id,a.toy['do'],f'{n/60:.1f} s',flush=True)
f.close();print('FAILED' if bad else 'All good');finish(bool(bad))
