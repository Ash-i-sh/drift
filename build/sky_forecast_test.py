"""The forecast by the hour that lights the lake: read from a saved answer of Open-Meteo, never from the network.

The numbers are a real answer for London, asked on 23 December 2026 at 18:00."""
import os,sys,json,copy;from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen';sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'app'))
from core import dt
import studio
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,(ascii(more) if not ok else ''),flush=True);bad.append(text) if not ok else None
day0=dt.datetime(2026,12,23)
HOURLY=dict(time=[(day0+dt.timedelta(hours=n)).strftime('%Y-%m-%dT%H:%M') for n in range(168)],
 temperature_2m=[6.1,6.3,6.5,6.7,7.1,7.3,7.6,8,8.6,9,9.5,10.2,10.7,11.3,11.7,11.8,11.5,11.3,11.6,11.8,11.8,11.9,11.9,11.9,11.8,11.6,11.3,11.1,10.9,10.6,10.2,9.7,9.3,9.2,9.8,10.5,11.5,12.2,12.1,12.2,12.3,12.3,12.4,12.4,12.6,12.8,12.8,12.6,12.5,12.2,12.2,12.2,12.3,12.2,12.4,12.5,12.5,12.6,12.9,13.3,13.7,14,13.9,14,13.3,13,12.5,12.2,12.1,12.1,12,12,12,11.9,11.8,11.6,11.5,11.3,11.2,11.2,11.4,11.5,11.7,12,11.9,11.4,10.6,9.9,9.3,8.8,8.4,8,7.7,7.4,7.1,6.9,6.7,6.6,6.6,6.6,6.5,6.5,6.4,6.1,5.9,5.7,5.9,6.2,6.5,6.9,7.3,7.6,7.6,7.4,7.4,7.5,7.7,8,8.4,8.9,9.2,9.3,9.2,9.1,9,8.8,8.7,8.7,8.7,8.8,9.2,9.8,10.3,10.7,11.1,11.3,11.2,10.9,10.5,10,9.4,9,9.5,9.3,9.1,9.1,9.2,9.4,9.6,9.7,9.9,10,10.2,10.3,10.5,10.5,10.5,10.4,10.2,10,9.7,9.3,9,8.7,8.2,7.8,7.3,6.9],
 weather_code=[2,3,3,3,3,51,3,3,3,1,0,3,1,3,3,3,3,3,3,3,2,3,3,3,3,1,3,3,3,3,0,3,2,1,3,3,3,3,51,51,3,3,51,51,3,3,3,3,1,3,3,3,3,3,3,3,3,3,3,3,2,3,3,3,3,3,2,3,3,3,3,3,3,51,51,51,3,3,3,3,3,3,51,51,51,53,53,53,2,1,0,0,1,2,2,1,1,51,51,51,3,2,1,1,0,0,0,0,0,0,0,0,1,2,3,3,3,3,3,3,3,3,2,2,2,2,2,2,2,2,1,1,1,1,2,2,2,1,0,1,2,3,2,2,3,51,51,51,51,51,51,51,51,51,51,51,51,1,1,2,2,2,2,2,2,2,1,1],
 is_day=[0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0],
 cloud_cover=[54,100,100,100,100,100,100,98,91,29,4,100,43,100,100,91,100,98,93,80,77,100,100,100,100,38,100,100,100,100,0,100,74,49,100,100,100,100,100,100,100,100,100,100,100,100,100,100,44,91,83,92,84,88,96,100,91,93,90,89,74,94,96,100,95,98,92,97,99,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,100,69,26,2,15,46,66,59,41,34,53,84,100,88,61,38,24,14,6,2,1,0,0,0,0,28,66,95,100,100,100,100,100,100,85,65,52,56,67,73,69,59,50,39,29,25,36,54,63,50,29,19,35,63,84,60,71,80,87,93,99,100,100,100,92,77,60,44,31,25,28,37,51,64,74,78,74,64,50,36,24],
 rain=[0,0,0,0,0,0.1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.3,0.1,0,0,0.1,0.2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.03,0.05,0.08,0,0,0,0,0,0,0.1,0.1,0.1,0,0,0,0,0,0,0.1,0.1,0.1,0.7,0.7,0.7,0,0,0,0,0,0,0,0,0,0.1,0.1,0.1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.1,0.1,0.1,0.1,0.1,0.1,0.3,0.3,0.3,0.3,0.3,0.3,0,0,0,0,0,0,0,0,0,0,0],
 showers=[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.2,1.3,0.3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.1,0.1,0.1,0.1,0.1],
 snowfall=[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
 wind_speed_10m=[8.6,9.4,8.6,9.7,11.2,13,13.7,12.6,12.2,9,10.4,11.9,14.8,14.8,14.8,17.3,16.6,17.3,18.7,19.4,16.6,15.1,16.6,18.4,19.8,18.7,14.8,13.3,14,14,11.2,11.2,10.4,12.2,13,13.3,13,15.1,16.2,17.3,14,14.4,14.4,14,14.8,15.8,14.4,13,14,12.6,13,13.3,14.8,12.2,13.7,12.2,12.2,13,12.2,15.5,16.2,15.8,15.1,13,11.1,12.4,13.7,15.1,15.5,15.8,16.2,16.2,16.6,16.9,17.3,18,18.7,19.8,20.9,22,23,24.1,25.6,26.6,27,25.9,24.1,22.3,20.5,18.4,17.3,17.3,18,18.4,18.4,17.6,17.3,16.9,16.2,15.5,14,11.9,10.4,9.7,9.4,9.4,9.7,10.4,10.8,10.8,10.4,10.4,11.2,11.9,13,14,14.8,15.5,15.1,14.4,14.4,15.5,17.3,18.4,18,16.9,15.8,15.5,15.5,15.5,16.2,17.3,18,18,17.6,17.3,16.6,15.8,15.5,15.5,15.5,15.5,15.8,15.8,15.8,15.5,15.1,14.8,14.4,14,14,14.4,15.1,16.2,16.9,17.6,18.4,18.7,18.7,19.1,18.7,18.7,18.4,17.6,16.9,15.8,14.8,14],
 wind_direction_10m=[238,236,218,224,216,228,228,226,236,234,248,254,246,238,240,242,238,250,250,256,246,240,242,250,256,256,252,246,242,244,244,246,238,228,228,232,240,236,240,238,238,232,238,244,236,242,244,238,240,232,228,234,234,234,228,228,222,224,230,228,232,234,236,234,229,224,224,218,219,219,218,216,215,214,213,212,214,216,218,217,217,216,217,217,218,234,251,267,260,252,245,245,245,245,247,249,251,247,243,239,245,252,258,260,262,264,265,267,268,260,253,245,239,232,226,230,234,238,240,242,244,249,254,259,257,256,254,252,250,248,248,247,247,250,252,255,254,252,251,248,246,243,240,237,234,235,236,237,237,238,239,239,240,240,240,241,241,242,243,244,244,245,246,246,246,247,247,247],
 relative_humidity_2m=[84,81,79,79,78,85,89,93,93,91,87,82,80,79,77,75,76,80,80,79,81,82,83,83,83,82,82,81,81,81,80,81,80,79,79,82,78,76,86,89,91,93,95,96,93,91,88,88,88,89,89,88,87,88,87,85,87,86,84,83,79,77,79,78,84,85,88,89,89,89,89,90,90,90,90,89,88,87,86,85,83,82,82,83,84,84,83,82,81,79,77,75,74,73,73,74,75,76,78,80,82,85,87,88,87,86,84,81,78,76,75,74,74,75,76,79,83,86,88,90,90,89,87,85,84,83,83,83,83,82,81,80,78,76,74,73,73,74,76,79,82,85,83,85,87,88,89,90,91,91,91,90,89,87,85,83,81,79,77,75,73,72,71,71,72,73,75,76],
)
ANSWER=dict(latitude=51.51147,longitude=-0.13078308,utc_offset_seconds=0,timezone='Europe/London',
 current={"time":"2026-12-23T18:00","interval":900,"temperature_2m":11.6,"apparent_temperature":8.4,"weather_code":3,"wind_speed_10m":18.7,"is_day":0},
 hourly=HOURLY,
 daily={"time":["2026-12-23","2026-12-24","2026-12-25","2026-12-26","2026-12-27","2026-12-28","2026-12-29"],"weather_code":[51,51,3,53,51,3,51],"temperature_2m_max":[11.9,12.8,14.0,12.0,9.2,11.3,10.5],"temperature_2m_min":[6.1,9.2,12.0,6.7,5.7,8.7,6.7],"precipitation_probability_max":[14,8,2,63,24,4,33]})
CITY=dict(results=[dict(name='London',latitude=51.50853,longitude=-0.12574,country_code='GB')])
asked=[]
def ask(answer,city=CITY,name='London'):
    """studio.weather with this answer in place of the network."""
    def lookup(host,path,params):asked.append((host,path,params));return copy.deepcopy(city if 'geocoding' in host else answer)
    asked.clear();studio.lookup=lookup;return studio.weather(name)
def but(**hourly):a=copy.deepcopy(ANSWER);a['hourly'].update(hourly);return a
at=lambda sky,day,hour:sky[(day-23)*24+hour]
w=ask(ANSWER);sky=w['sky'];H=ANSWER['hourly']

# One question for the city, one for everything about the weather.
check('two requests, one forecast',[a[:2] for a in asked]==[('geocoding-api.open-meteo.com','/v1/search'),('api.open-meteo.com','/v1/forecast')],asked)
p=asked[1][2];check('only the rounded place is sent',set(p)=={'latitude','longitude','current','hourly','daily','timezone','forecast_days'} and (p['latitude'],p['longitude'])==(51.51,-0.13),p)
check('it asks for all it reads',set(H)-{'time'}==set(p['hourly'].split(',')) and p['forecast_days']==7,p)

# What the notch showed before stays the same.
check('place and present weather',w['place']=='London, GB' and w['now']==ANSWER['current'],w['now'])
check('twelve hours from this hour on',[a['hour'] for a in w['hours']]==['18','19','20','21','22','23','00','01','02','03','04','05'],[a['hour'] for a in w['hours']])
check('with their values',w['hours'][0]==dict(hour='18',temp=11.6,code=3,day=0) and w['hours'][8]==dict(hour='02',temp=H['temperature_2m'][26],code=H['weather_code'][26],day=0),w['hours'][0])
check('five days',[a['day'].day for a in w['days']]==[23,24,25,26,27] and w['days'][0]==dict(day=dt.date(2026,12,23),code=51,high=11.9,low=6.1,rain=14),w['days'])
late=copy.deepcopy(ANSWER);late['current']['time']='2026-12-23T23:45';check('also just before midnight',[a['hour'] for a in ask(late)['hours']][:3]==['23','00','01'] and len(ask(late)['hours'])==12)

# The sky by the hour.
check('the place for the sun and the moon',(w['lat'],w['lon'])==(51.51,-0.13),(w['lat'],w['lon']))
check('seven days by the hour, without a gap',len(sky)==168 and all(b['t']-a['t']==3600 for a,b in zip(sky,sky[1:])),len(sky))
check('from midnight of today',sky[0]['t']==dt.datetime(2026,12,23,tzinfo=dt.timezone.utc).timestamp() and type(sky[0]['t']) is int,sky[0])
check('every row has the agreed names',all(list(a)==['t','cloud','rain','snow','wind','from','temp','wet'] for a in sky),sky[0])
check('and sensible values',all(0<=a['cloud']<=1 and 0<=a['wet']<=1 and a['rain']>=0 and a['snow']>=0 and 0<=a['wind']<40 and 0<=a['from']<360 and -60<a['temp']<60 for a in sky))
check('cloud and damp from 0 to 1, wind in metres a second',{k:at(sky,23,18)[k] for k in ('cloud','wind','from','temp','wet')}=={'cloud':.93,'wind':5.2,'from':250,'temp':11.6,'wet':.8},at(sky,23,18))
check('rain stands at the hour in which it falls',at(sky,23,4)['rain']==.1 and at(sky,23,5)['rain']==0,[a['rain'] for a in sky[:8]])
check('nothing is lost by that',abs(sum(a['rain'] for a in sky)-sum(H['rain'][1:])-sum(H['showers'][1:]))<.01)
check('it can be sent to the page',json.loads(json.dumps(sky))==sky and len(json.dumps(sky))<30000,len(json.dumps(sky)))

# Showers, snow, other places, gaps.
z=[0]*168;f=lambda **at_:[at_.get(f'h{n}',0) for n in range(168)]
s=ask(but(rain=f(h11=1.2),showers=f(h11=.5,h15=2),snowfall=f(h20=1.4)))['sky'];check('showers are rain, snow is not',(s[10]['rain'],s[14]['rain'],s[19]['rain'],s[19]['snow'],s[20]['snow'])==(1.7,2,0,1.4,0),s[10:21])
far=copy.deepcopy(ANSWER);far['utc_offset_seconds']=19800;check('half past the hour in India',ask(far)['sky'][0]['t']==1797964200,ask(far)['sky'][0])
far['utc_offset_seconds']=-18000;check('and behind Greenwich',ask(far)['sky'][0]['t']==1798002000,ask(far)['sky'][0])
gap=[None if n in (5,6) else v for n,v in enumerate(H['cloud_cover'])];s=ask(but(cloud_cover=gap))['sky'];check('an unknown hour is left out, not invented',len(s)==166 and s[5]['t']-s[4]['t']==3*3600,len(s))
s=ask(but(rain=[None]*168,showers=[None]*168,snowfall=[None]*168,wind_direction_10m=[None]*168))['sky'];check('no word about rain is no rain',len(s)==168 and not any(a['rain'] or a['snow'] for a in s) and all(a['from']==270 for a in s),s[0])
s=ask(but(wind_direction_10m=[360]*168,cloud_cover=[104]*168,relative_humidity_2m=[-1]*168))['sky'][0];check('values outside the range are kept inside',(s['from'],s['cloud'],s['wet'])==(0,1,0),s)
old=copy.deepcopy(ANSWER);[old['hourly'].pop(k) for k in ('cloud_cover','rain','showers','snowfall','wind_speed_10m','wind_direction_10m','relative_humidity_2m')];r=ask(old);check('without the new numbers the notch still has its weather',r['sky']==[] and len(r['hours'])==12 and len(r['days'])==5,r['sky'][:1])
try:ask(ANSWER,dict(generationtime_ms=1),'Nowhere');check('an unknown city is an error, as before',False)
except KeyError:check('an unknown city is an error, as before',len(asked)==1)
print('FAILED: '+', '.join(bad) if bad else 'all good');sys.exit(bool(bad))
